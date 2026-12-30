"""Chronological Mackey–Glass replication and held-out extension of the supplied paper.

The original program and seed schedule were not supplied: this is an independent
reimplementation with explicitly documented parameters, not a byte-for-byte reproduction.
"""
from dataclasses import dataclass
from itertools import product
from time import perf_counter
import numpy as np
from .reduction import reduce_interval
from .experiments import metrics

NOISES=(0,.05,.1,.2,.3,.4)
WIDTHS=(0,.025,.05,.075,.1,.15,.2,.25,.3,.4,.5)
SEED=20261219


def mackey_glass(n=6000,dt=.1,tau=17,beta=.2,gamma=.1,power=10,x0=1.2):
    """Fixed-step RK4 with linearly interpolated delayed history; sample at integer time."""
    per=int(round(1/dt)); delay=int(round(tau/dt))
    if n<1 or dt<=0 or not np.isclose(per*dt,1) or not np.isclose(delay*dt,tau) or delay<2:
        raise ValueError("Invalid discrete time or delay")
    total=(n-1)*per; a=np.empty(total+1); a[0]=x0
    def lag(q):
        if q<0:return 0.
        i=int(q); r=q-i
        if r==0:return a[i]
        return a[i]*(1-r)+a[i+1]*r
    def f(x,d):return beta*d/(1+d**power)-gamma*x
    for i in range(total):
        v=a[i]; d0=lag(i-delay); dhalf=lag(i+.5-delay); d1=lag(i+1-delay)
        k1=f(v,d0); k2=f(v+.5*dt*k1,dhalf); k3=f(v+.5*dt*k2,dhalf); k4=f(v+dt*k3,d1)
        a[i+1]=v+dt*(k1+2*k2+2*k3+k4)/6
    return a[::per]


def windows(observations,truth=None,lags=(0,6,12,18),horizon=1):
    obs=np.asarray(observations,float); y=obs if truth is None else np.asarray(truth,float)
    if obs.ndim!=1 or obs.shape!=y.shape or not np.isfinite(obs).all() or not np.isfinite(y).all():raise ValueError("Invalid series")
    k=np.arange(max(lags),len(obs)-horizon)
    return obs[k[:,None]-np.array(lags)],y[k+horizon]


def batch_reduce(values,lower,upper):
    """Exact switch enumeration vectorized over examples; independent of KM/EKM."""
    v,l,u=map(lambda x:np.asarray(x,float),(values,lower,upper))
    if v.ndim!=2 or v.shape!=l.shape or v.shape!=u.shape or v.shape[1]==0:
        raise ValueError("Invalid batch")
    if not (np.isfinite(v).all() and np.isfinite(l).all() and np.isfinite(u).all()) or np.any(l<0) or np.any(l>u) or np.any(u>1) or np.any(u.max(axis=1)<=0):
        raise ValueError("Invalid firing weights")
    ix=np.argsort(v,axis=1,kind="stable")
    v=np.take_along_axis(v,ix,axis=1);l=np.take_along_axis(l,ix,axis=1);u=np.take_along_axis(u,ix,axis=1)
    scale=u.max(axis=1,keepdims=True)
    l=l/scale;u=u/scale
    # Positive prefix/suffix cumulative sums avoid subtracting nearly equal masses.
    def prefix(a):return np.c_[np.zeros(len(a)),np.cumsum(a,axis=1)]
    def suffix(a):return np.c_[np.cumsum(a[:,::-1],axis=1)[:,::-1],np.zeros(len(a))]
    def ratio(a,b,left):
        den=prefix(a)+suffix(b);num=prefix(a*v)+suffix(b*v)
        result=np.full_like(den,np.inf if left else -np.inf)
        np.divide(num,den,out=result,where=den>0)
        return result.min(axis=1) if left else result.max(axis=1)
    return ratio(u,l,True),ratio(l,u,False)


@dataclass
class LinearTSK:
    sigma:float=1.
    ridge:float=1e-4

    def fit(self,X,y):
        X,y=np.asarray(X,float),np.asarray(y,float)
        if X.ndim!=2 or X.shape[1]!=4 or y.shape!=(len(X),) or len(X)<100:
            raise ValueError("Need at least 100 rows and four lagged features")
        if not (np.isfinite(X).all() and np.isfinite(y).all()) or self.sigma<=0 or self.ridge<=0:
            raise ValueError("Invalid data or hyperparameters")
        self.mean=X.mean(axis=0);std=X.std(axis=0)
        if np.any(std==0):raise ValueError("Constant lag feature")
        self.std=std;self.rules=np.array(list(product([-1.,1.],repeat=4)))
        z=self.normalize(X)
        w,_=self.bounds(z,0);w=w/w.sum(axis=1,keepdims=True)
        a=np.c_[np.ones(len(z)),z]
        design=(w[:,:,None]*a[:,None,:]).reshape(len(z),-1)
        # Ridge augmented QR; never solve normal equations on this ill-conditioned basis.
        d=np.vstack((design,np.sqrt(self.ridge)*np.eye(design.shape[1])))
        q,r=np.linalg.qr(d,mode="reduced")
        self.coefficients=np.linalg.solve(r,q.T@np.r_[y,np.zeros(design.shape[1])]).reshape(16,5)
        return self

    def normalize(self,X):return (np.asarray(X,float)-self.mean)/self.std

    def bounds(self,z,width):
        if not 0<=width<=1:raise ValueError("width must be in [0,1]")
        d=abs(np.asarray(z,float)[:,None,:]-self.rules[None,:,:])
        lo=(-.5*((d+width)/self.sigma)**2).sum(axis=2)
        hi=(-.5*(np.maximum(d-width,0)/self.sigma)**2).sum(axis=2)
        scale=hi.max(axis=1,keepdims=True)
        return np.exp(lo-scale),np.exp(hi-scale)

    def prepare(self,X):
        z=self.normalize(X); v=np.c_[np.ones(len(z)),z]@self.coefficients.T
        return z,v

    def predict_prepared(self,z,v,width=0,method="exact"):
        l,u=self.bounds(z,width)
        if width==0:
            p=(l*v).sum(axis=1)/l.sum(axis=1)
            return p,p.copy(),p.copy()
        if method=="exact":
            a,b=batch_reduce(v,l,u)
        elif method in ("km","ekm"):
            iv=[reduce_interval(w,a,b,method) for w,a,b in zip(v,l,u)]
            a=np.array([i.left for i in iv]);b=np.array([i.right for i in iv])
        else:raise ValueError("Invalid reducer")
        return (a+b)/2,a,b

    def predict(self,X,width=0,method="exact"):
        return self.predict_prepared(*self.prepare(X),width,method)


def _corrupt(series,noise,std,rng,scenario):
    if scenario=="gaussian": n=rng.normal(size=len(series))
    elif scenario=="uniform": n=rng.uniform(-np.sqrt(3),np.sqrt(3),len(series))
    elif scenario=="drift": n=np.linspace(-1,1,len(series))+rng.normal(0,.15,len(series))
    else:raise ValueError("Invalid noise scenario")
    return series+noise*std*n


def causal_roughness(observations):
    """Median absolute second difference in trailing 19 samples, aligned to windows.
    Uses only readings up to the prediction time, not the target or future inputs.
    """
    trail=np.lib.stride_tricks.sliding_window_view(np.asarray(observations,float),19)[:-1]
    return np.median(np.abs(np.diff(trail,n=2,axis=1)),axis=1)


@dataclass
class AdaptiveWidth:
    """A validation-calibrated, causal sensor roughness proxy, not a noise oracle."""
    levels: tuple=NOISES

    def fit(self, scores, best):
        self.prototypes=np.maximum.accumulate([float(np.median(np.concatenate(scores[n]))) for n in self.levels])
        self.widths=np.array([best[n] for n in self.levels])
        return self

    def choose(self, roughness):
        score=np.asarray(roughness,float)
        i=np.abs(score[:,None]-self.prototypes[None,:]).argmin(axis=1)
        return self.widths[i], np.asarray(self.levels)[i]


def _mean_rows(rows,keys):
    out=[]
    for group in sorted({tuple(r[k] for k in keys) for r in rows}):
        rr=[r for r in rows if tuple(r[k] for k in keys)==group]
        item=dict(zip(keys,group))
        for k in ("rmse","mae","bias","coverage","mean_width"):
            v=[r[k] for r in rr];item[k]=float(np.mean(v));item[k+"_std"]=float(np.std(v,ddof=1)) if len(v)>1 else 0.
        out.append(item)
    return out


def _paired(test_rows,seed):
    """CI on paired repetition differences, conditional on one fixed test trajectory."""
    rng=np.random.default_rng(seed);result=[]
    for noise in NOISES:
        d=[]
        reps=sorted({r["repeat"] for r in test_rows if r["noise"]==noise})
        for rep in reps:
            rr={r["model"]:r["rmse"] for r in test_rows if r["noise"]==noise and r["repeat"]==rep}
            d.append(rr["T1"]-rr["IT2-tuned"])
        d=np.array(d);ci=None
        if len(d)>1:ci=np.quantile(rng.choice(d,(3000,len(d)),replace=True).mean(axis=1),[.025,.975]).tolist()
        result.append({"noise":noise,"mean_rmse_difference":float(d.mean()),"ci95":ci,
                       "wins":int((d>0).sum()),"repeats":len(d)})
    return result


def run_research(seed=SEED,repeats=30,widths=WIDTHS,scenario="gaussian",series=None):
    """Fit on train, choose one width per known noise level on validation, evaluate test once.
    No window crosses a split. Test perturbations use a separate RNG stream.
    """
    if not 1<=repeats<=30 or len(widths)>21 or any(not 0<=w<=1 for w in widths):
        raise ValueError("Invalid repeats or width grid")
    if series is None:
        raw=mackey_glass(); train,val,test=raw[1000:4000],raw[4000:5000],raw[5000:6000]; source="Mackey–Glass synthetic"
    else:
        raw=np.asarray(series,float)
        if raw.ndim!=1 or len(raw)<600 or len(raw)>10000 or not np.isfinite(raw).all():raise ValueError("Upload 600–10,000 finite observations")
        n=len(raw);a=int(.6*n);b=int(.8*n);train,val,test=raw[:a],raw[a:b],raw[b:];source="User-provided chronological series"
    X,y=windows(train);model=LinearTSK().fit(X,y)
    sigma=float(train.std())
    linear=np.linalg.lstsq(np.c_[np.ones(len(X)),X],y,rcond=None)[0]
    rows=[];test_rows=[];examples=[]; calibration={n:[] for n in NOISES}; adaptive_errors=[]
    sv,st=np.random.SeedSequence(seed).spawn(2)
    def cases(part,stream):
        rng=np.random.default_rng(stream)
        for noise in NOISES:
            for rep in range(1 if noise==0 else repeats):
                obs=_corrupt(part,noise,sigma,rng,scenario);x,truth=windows(obs,part)
                yield noise,rep,x,truth,causal_roughness(obs)
    t0=perf_counter()
    for noise,rep,x,truth,rough in cases(val,sv):
        calibration[noise].append(rough)
        z,v=model.prepare(x)
        for width in widths:
            p,l,u=model.predict_prepared(z,v,width)
            rows.append(dict(noise=noise,width=width,repeat=rep,**metrics(truth,p,l,u)))
    summary=_mean_rows(rows,("noise","width"))
    best={noise:min((r for r in summary if r["noise"]==noise),key=lambda r:(r["rmse"],r["width"]))["width"] for noise in NOISES}
    # Width selection is frozen before accessing test. Tuned is noise-oracle; adaptive uses past readings only.
    adaptive=AdaptiveWidth().fit(calibration,best)
    for noise,rep,x,truth,rough in cases(test,st):
        z,v=model.prepare(x)
        predictions=[("Persistence",x[:,0],x[:,0],x[:,0])]
        p=np.c_[np.ones(len(x)),x]@linear;predictions.append(("Linear",p,p,p))
        for name,width in (("T1",0.),("IT2-fixed",.1),("IT2-tuned",best[noise])):
            predictions.append((name,*model.predict_prepared(z,v,width)))
        chosen,est=adaptive.choose(rough)
        ap=np.empty(len(truth));al=ap.copy();au=ap.copy()
        for width in np.unique(chosen):
            mask=chosen==width
            ap[mask],al[mask],au[mask]=model.predict_prepared(z[mask],v[mask],float(width))
        predictions.append(("IT2-adaptive",ap,al,au))
        adaptive_errors.append({"noise":noise,"repeat":rep,"noise_estimate_mae":float(np.mean(abs(est-noise))),"mean_selected_width":float(np.mean(chosen))})
        for name,p,l,u in predictions:
            test_rows.append(dict(noise=noise,repeat=rep,model=name,**metrics(truth,p,l,u)))
            if rep==0 and noise==.4 and name in ("T1","IT2-tuned","IT2-adaptive"):
                examples.append({"model":name,"actual":truth[:120].tolist(),"predicted":p[:120].tolist(),
                                 "lower":l[:120].tolist(),"upper":u[:120].tolist()})
    return {"validation":summary,"validation_runs":rows,"test":_mean_rows(test_rows,("noise","model")),
            "test_runs":test_rows,"paired":_paired(test_rows,seed),"examples":examples,
            "selected_widths":[{"noise":n,"width":w} for n,w in best.items()],
            "adaptive_diagnostics":adaptive_errors,"adaptive_calibration":[{"noise":n,"roughness":float(p),"width":float(w)} for n,p,w in zip(NOISES,adaptive.prototypes,adaptive.widths)],
            "metadata":{"source":source,"seed":seed,"repeats":repeats,"scenario":scenario,"width_grid":list(widths),
                        "train_windows":len(X),"validation_windows":len(windows(val)[0]),"test_windows":len(windows(test)[0]),
                        "train_std":sigma,"train_samples":len(train),"validation_samples":len(val),"test_samples":len(test),
                        "rules":16,"coefficients":80,"sigma":model.sigma,"ridge":model.ridge,"elapsed_seconds":perf_counter()-t0,
                        "selection":"Minimum mean validation RMSE per known noise level; adaptive roughness mapping learned from validation and frozen before independent test",
                        "warning":"Empirical membership interval coverage is not a probability confidence level. Paired CI is conditional on one fixed series and random sensor perturbations."}}
