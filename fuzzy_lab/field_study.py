"""Chronological real-sensor evaluation with robust training and causal width gating.

All model choices are made on training/validation, interval expansion on a distinct
calibration partition, and the final measurements on disjoint test folds. The benchmark
targets the recorded readings, not an inaccessible latent ground-truth sensor signal.
"""
import argparse,csv,hashlib,json
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from .timeseries import LinearTSK
from .gt2 import tsk_alpha_predict
from .experiments import metrics

LAGS=(0,1,6,18)
GRID=(0.,.05,.1,.2,.4)
SCENARIOS=("gaussian","uniform","drift","impulse")
LEVELS=(.2,.4)
MODELS=("Persistence","Robust-AR","T1-clean","T1-robust","IT2-fixed",
        "IT2-gated","GT2-alpha")
SEED=20261230

def load_series(path):
    with open(path,newline="") as f:
        rows=list(csv.DictReader(f))
    x=np.array([float(r["value"]) if r["value"] else np.nan for r in rows])
    return x

def windowed(observed,truth):
    obs=np.asarray(observed,float);truth=np.asarray(truth,float)
    if obs.ndim!=1 or obs.shape!=truth.shape or len(obs)<20:raise ValueError("Invalid series")
    k=np.arange(18,len(obs)-1)
    trails=np.lib.stride_tricks.sliding_window_view(obs,19)[:-1]
    y=truth[k+1]
    mask=np.isfinite(trails).all(axis=1)&np.isfinite(y)
    trails=trails[mask]; y=y[mask]
    x=obs[k[mask,None]-np.array(LAGS)]
    rough=np.median(abs(np.diff(trails,n=2,axis=1)),axis=1)
    shift=abs(trails[:,-1]-np.median(trails,axis=1))
    return x,y,np.c_[rough,shift]

def perturb(x,scenario,level,scale,rng):
    if scenario=="clean":return x.copy()
    if scenario=="gaussian": n=rng.normal(size=len(x))
    elif scenario=="uniform":n=rng.uniform(-np.sqrt(3),np.sqrt(3),len(x))
    elif scenario=="drift":n=np.linspace(-1,1,len(x))+rng.normal(0,.15,len(x))
    elif scenario=="impulse":
        n=rng.normal(0,.15,len(x))
        n+=rng.choice([-1.,0.,1.],len(x),p=[.04,.92,.04])*3.5
    else:raise ValueError("Unknown scenario")
    return x+level*scale*n

def fold_slices(n):
    # Test blocks are non-overlapping: [70,80), [80,90), [90,100)%.
    for i,end in enumerate((50,60,70)):
        k=[0]+[(end+j)*n//100 for j in (0,10,20,30)]
        if i==2:k[-1]=n
        yield [slice(a,b) for a,b in zip(k,k[1:])]

def batches(part,scale,rng,scenarios=("gaussian","uniform"),repeats=1):
    yield "clean",0.,0,*windowed(part,part)
    for scenario in scenarios:
        for noise in LEVELS:
            for rep in range(repeats):
                yield scenario,noise,rep,*windowed(perturb(part,scenario,noise,scale,rng),part)

@dataclass
class Gate:
    grid:tuple=GRID
    def fit(self,features,losses):
        features=np.asarray(features);losses=np.asarray(losses)
        if len(features)!=len(losses) or losses.shape[1]!=len(self.grid):raise ValueError("Invalid gate training data")
        self.cuts=np.quantile(features,[1/3,2/3],axis=0).T
        self.global_losses=losses.mean(axis=0)
        self.fixed=float(self.grid[int(np.argmin(self.global_losses))])
        ix=self.cells(features);self.widths=np.full(9,self.fixed)
        # Shrink per-cell mean toward the global loss to reduce noisy selection.
        for cell in range(9):
            loc=losses[ix==cell]
            if len(loc):
                score=(loc.sum(axis=0)+100*self.global_losses)/(len(loc)+100)
                self.widths[cell]=self.grid[int(np.argmin(score))]
        return self
    def cells(self,features):
        return 3*np.searchsorted(self.cuts[0],features[:,0],side="right")+np.searchsorted(self.cuts[1],features[:,1],side="right")
    def choose(self,features):return self.widths[self.cells(features)]

def gated(model,x,feat,gate):
    z,v=model.prepare(x); widths=gate.choose(feat);p=np.empty(len(x));l=p.copy();u=p.copy()
    for w in np.unique(widths):
        m=widths==w
        p[m],l[m],u[m]=model.predict_prepared(z[m],v[m],float(w))
    return p,l,u

def finite_quantile(scores,alpha=.1):
    scores=np.asarray(scores,float)
    if len(scores)==0 or not np.isfinite(scores).all() or not 0<alpha<1:raise ValueError("Invalid calibration scores")
    idx=min(len(scores)-1,int(np.ceil((len(scores)+1)*(1-alpha)))-1)
    return float(np.sort(scores)[idx])

def interval_score(y,l,u,alpha=.1):
    return float(np.mean(u-l+2/alpha*(np.maximum(l-y,0)+np.maximum(y-u,0))))

def run_fold(parts,seed=SEED,repeats=10,planes=17):
    train,val,cal,test=parts
    scale=float(np.nanstd(train))
    if not np.isfinite(scale) or scale<=0:raise ValueError("Constant or invalid training series")
    rtr,rv,rc,rt=[np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(4)]
    X,y,_=windowed(train,train)
    clean=LinearTSK(ridge=.01).fit(X,y)
    # The robust T1 and all type-2 variants share the very same fitted coefficients.
    aug=[(X,y)]
    for scenario in ("gaussian","uniform"):
        for level in (.1,.3):
            a,b,_=windowed(perturb(train,scenario,level,scale,rtr),train);aug.append((a,b))
    rx=np.vstack([a for a,_ in aug]);ry=np.concatenate([b for _,b in aug])
    robust=LinearTSK(ridge=.01).fit(rx,ry)
    ar=np.linalg.lstsq(np.c_[np.ones(len(rx)),rx],ry,rcond=None)[0]
    feats=[];errors=[]
    for _,_,_,x,y,f in batches(val,scale,rv,repeats=2):
        z,v=robust.prepare(x)
        errs=np.column_stack([(robust.predict_prepared(z,v,w)[0]-y)**2 for w in GRID])
        feats.append(f);errors.append(errs)
    gate=Gate().fit(np.vstack(feats),np.vstack(errors))
    def predict(x,f):
        z,v=robust.prepare(x)
        base=robust.predict_prepared(z,v,0)
        p0=x[:,0];pa=np.c_[np.ones(len(x)),x]@ar
        g=gated(robust,x,f,gate)
        gt=tsk_alpha_predict(robust,x,gate.fixed,planes)
        return {"Persistence":(p0,p0,p0),"Robust-AR":(pa,pa,pa),
                "T1-clean":clean.predict(x),"T1-robust":base,
                "IT2-fixed":robust.predict_prepared(z,v,gate.fixed),
                "IT2-gated":g,"GT2-alpha":(gt.crisp,gt.left[:,0],gt.right[:,0])}
    # Independent calibration using only in-distribution perturbations.
    residuals={m:[] for m in MODELS}
    for _,_,_,x,y,f in batches(cal,scale,rc):
        for m,(p,l,u) in predict(x,f).items():
            residuals[m].append(np.maximum.reduce([l-y,y-u,np.zeros(len(y))]))
    q={m:finite_quantile(np.concatenate(residuals[m])) for m in MODELS}
    rows=[]
    for scenario,noise,rep,x,y,f in batches(test,scale,rt,SCENARIOS,repeats):
        for m,(p,l,u) in predict(x,f).items():
            a,b=l-q[m],u+q[m]
            rows.append({"scenario":scenario,"noise":noise,"repeat":rep,"model":m,
                         "n":len(y),**metrics(y,p,l,u),
                         "calibrated_coverage":float(np.mean((y>=a)&(y<=b))),
                         "calibrated_width":float(np.mean(b-a)),"interval_score":interval_score(y,a,b)})
    return rows,{"train_rows":len(X),"augmented_rows":len(rx),"validation_rows":sum(map(len,feats)),
                 "calibration_rows":len(np.concatenate(residuals[MODELS[0]])),
                 "test_rows":len(windowed(test,test)[1]),"fixed_width":gate.fixed,"gate_widths":gate.widths.tolist(),
                 "gate_thresholds":gate.cuts.tolist(),"calibration_expansion":q}

def summarize(rows):
    results=[]
    for key in sorted({(x["dataset"],x["scenario"],x["noise"],x["model"]) for x in rows}):
        rr=[r for r in rows if (r["dataset"],r["scenario"],r["noise"],r["model"])==key]
        item=dict(zip(("dataset","scenario","noise","model"),key))
        for k in ("rmse","mae","coverage","mean_width","calibrated_coverage","calibrated_width","interval_score"):
            item[k]=float(np.mean([r[k] for r in rr]))
        item["runs"]=len(rr)
        results.append(item)
    return results

def run_field(data:Path,repeats=10,planes=17,seed=SEED,datasets=("energy","beijing","bike")):
    if not 1<=repeats<=10 or not 2<=planes<=33:raise ValueError("Invalid experiment config")
    man=json.loads((data/"manifest.json").read_text())
    rows=[];folds=[]
    for name in datasets:
        path=data/(name+".csv")
        if hashlib.sha256(path.read_bytes()).hexdigest()!=man[name]["derived_sha256"]:raise ValueError("Dataset checksum mismatch: "+name)
        series=load_series(path)
        for i,slices in enumerate(fold_slices(len(series))):
            rs,meta=run_fold([series[s] for s in slices],seed+i,repeats,planes)
            rows.extend(dict(dataset=name,fold=i+1,**r) for r in rs)
            folds.append(dict(dataset=name,fold=i+1,partitions=[[s.start,s.stop] for s in slices],**meta))
            print(name,"fold",i+1,"completed",flush=True)
    return {"metadata":{"seed":seed,"repeats":repeats,"planes":planes,"lags":LAGS,"width_grid":GRID,"sources":{n:man[n] for n in datasets},
                 "calibration":"90% split-conformal-style expansion; empirical only under dependent, shifted time series",
                 "test":"Non-overlapping chronological test blocks; Gaussian/uniform in-distribution versus drift/impulse held out"},
            "summary":summarize(rows),"runs":rows,"folds":folds}

def paired_summary(rows):
    """Descriptive paired differences on identical noise and temporal blocks."""
    keys=("dataset","scenario","noise","fold","repeat")
    cases={}
    for r in rows:
        cases.setdefault(tuple(r[k] for k in keys),{})[r["model"]]=r
    out=[]
    for group in sorted({k[:3] for k in cases}):
        rr=[(k,v) for k,v in cases.items() if k[:3]==group]
        for base,candidate in (("T1-clean","T1-robust"),("T1-robust","IT2-fixed"),
                               ("T1-robust","IT2-gated"),("T1-robust","GT2-alpha")):
            pairs=[(k[3],v[base]["rmse"]-v[candidate]["rmse"]) for k,v in rr]
            fold_means=[float(np.mean([d for f,d in pairs if f==fold])) for fold in sorted({f for f,_ in pairs})]
            bm=float(np.mean([v[base]["rmse"] for _,v in rr]))
            mean=float(np.mean([d for _,d in pairs]))
            out.append(dict(zip(keys[:3],group))|{"baseline":base,"candidate":candidate,
                "mean_rmse_difference":mean,"relative_improvement_pct":100*mean/bm if bm>0 else None,
                "paired_wins":sum(d>0 for _,d in pairs),"paired_runs":len(pairs),
                "fold_mean_differences":fold_means,"fold_range":[min(fold_means),max(fold_means)]})
    return out

def write_evidence(result,out,package=None):
    out.mkdir(parents=True,exist_ok=True)
    result["paired"]=paired_summary(result["runs"])
    (out/"field.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    for name in ("summary","runs","paired"):
        with (out/(name+".csv")).open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(result[name][0]),lineterminator="\n");w.writeheader();w.writerows(result[name])
    if package is not None:
        package.write_text(json.dumps({k:result[k] for k in ("metadata","summary","folds","paired")},
                                      separators=(",",":"),allow_nan=False)+"\n")

def main():
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,default=Path("data"));p.add_argument("--out",type=Path,default=Path("results/v2"))
    p.add_argument("--repeats",type=int,default=10);p.add_argument("--planes",type=int,default=17);p.add_argument("--seed",type=int,default=SEED)
    p.add_argument("--package-evidence",type=Path)
    a=p.parse_args();result=run_field(a.data,a.repeats,a.planes,a.seed)
    write_evidence(result,a.out,a.package_evidence)
if __name__=="__main__":main()
