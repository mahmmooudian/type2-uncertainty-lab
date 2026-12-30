"""Reproducible, paired synthetic benchmarks for uncertainty management."""
from time import perf_counter
import numpy as np
from .model import FuzzyTSK, gaussian_bounds
from .reduction import reduce_interval, reference


def target(x):
    return 0.6*np.sin(np.pi*x[:,0]) + 0.35*x[:,1]**2 + 0.25*x[:,0]*x[:,1] + 0.15*np.sin(2*np.pi*x[:,1])


def generate(seed=42,train=600,test=180):
    rng=np.random.default_rng(seed)
    x=rng.uniform(0,1,(train+test,2)); y=target(x)
    return x[:train],y[:train],x[train:],y[train:]


def metrics(y,p,l,u):
    y,p,l,u=map(np.asarray,(y,p,l,u))
    return {"rmse":float(np.sqrt(np.mean((y-p)**2))),"mae":float(np.mean(abs(y-p))),
            "bias":float(np.mean(p-y)),"mean_width":float(np.mean(u-l)),
            "coverage":float(np.mean((y>=l)&(y<=u)))}


def compare(X,y,*,seed=42,terms=3,uncertainty=.35,noise_levels=(0,.1,.2,.3,.4),slices=5,scenario="gaussian",repeats=3):
    X,y=np.asarray(X,float),np.asarray(y,float)
    if len(X)<30 or len(X)>10000: raise ValueError("Use 30–10,000 rows")
    if len(noise_levels)>11 or any(not 0<=v<=.8 for v in noise_levels): raise ValueError("Noise must be 0–80%")
    if not 1<=repeats<=10: raise ValueError("repeats must be 1–10")
    rng=np.random.default_rng(seed)
    idx=rng.permutation(len(X)); n=int(.75*len(X))
    tr,te=idx[:n],idx[n:]
    model=FuzzyTSK(terms=terms).fit(X[tr],y[tr])
    scale=model.scale
    rows=[]; examples=[]
    for noise in noise_levels:
        for rep in range(repeats):
            # The same perturbed test rows are given to each method.
            if scenario=="gaussian":
                perturb=rng.normal(size=X[te].shape)
            elif scenario=="uniform":
                perturb=rng.uniform(-np.sqrt(3),np.sqrt(3),size=X[te].shape)
            elif scenario=="drift":
                perturb=np.linspace(-1,1,len(te))[:,None]*np.ones((1,X.shape[1]))
                perturb+=rng.normal(0,.15,size=perturb.shape)
            else: raise ValueError("Unknown noise scenario")
            noisy=X[te]+noise*scale*perturb
            for kind,method in [("t1","ekm"),("it2","km"),("it2","ekm"),("gt2","ekm")]:
                start=perf_counter(); p,l,u,it=model.predict(noisy,kind,uncertainty,method,slices)
                elapsed=perf_counter()-start
                label={"t1":"T1","it2":"IT2-"+method.upper(),"gt2":"GT2-zSlices"}[kind]
                rows.append(dict(noise=noise,repeat=rep,model=label,**metrics(y[te],p,l,u),
                                 elapsed_ms=elapsed*1000,iterations=int(it)))
                if rep==0 and noise==noise_levels[-1]:
                    examples.append({"model":label,"actual":y[te][:80].tolist(),"predicted":p[:80].tolist(),
                                     "lower":l[:80].tolist(),"upper":u[:80].tolist()})
    summary=[]
    for noise in noise_levels:
        for label in ("T1","IT2-KM","IT2-EKM","GT2-zSlices"):
            group=[r for r in rows if r["model"]==label and r["noise"]==noise]
            row={"noise":noise,"model":label}
            for key in ("rmse","mae","bias","mean_width","coverage","elapsed_ms","iterations"):
                vals=[r[key] for r in group]; row[key]=float(np.mean(vals)); row[key+"_std"]=float(np.std(vals))
            summary.append(row)
    return {"summary":summary,"runs":rows,"examples":examples,"metadata":{
        "seed":seed,"repeats":repeats,"train":n,"test":len(te),"terms":terms,"rules":len(model.rules),
        "uncertainty":uncertainty,"noise_scenario":scenario,"slices":slices,
        "split":"75/25 randomized IID; fit scaling and consequents only to training rows",
        "warning":"FOU intervals are fuzzy possibility bounds, not statistically calibrated confidence intervals."}}


def reducer_benchmark(seed=42, sizes=(9,27,81,243), samples=100):
    rng=np.random.default_rng(seed); rows=[]
    for n in sizes:
        cases=[]
        for _ in range(samples):
            x=rng.normal(size=n); low=rng.uniform(0,.7,n); up=low+(1-low)*rng.random(n)
            cases.append((x,low,up))
        times={}; ivs={}
        for method in ("km","ekm"):
            start=perf_counter()
            ivs[method]=[reduce_interval(*c,method) for c in cases]
            times[method]=(perf_counter()-start)*1000
        errors=[max(abs(a.left-b.left),abs(a.right-b.right)) for a,b in zip(ivs["km"],ivs["ekm"])]
        oracle_error=max(max(abs(a.left-reference(*c).left),abs(a.right-reference(*c).right)) for a,c in zip(ivs["ekm"][:5],cases[:5]))
        rows.append({"rules":n,"cases":samples,"km_ms":times["km"],"ekm_ms":times["ekm"],
                     "speedup":times["km"]/times["ekm"],"km_iterations":float(np.mean([i.iterations for i in ivs["km"]])),
                     "ekm_iterations":float(np.mean([i.iterations for i in ivs["ekm"]])),
                     "max_endpoint_error":max(errors),"oracle_max_error":oracle_error})
    return rows


def simulate_control(seed=42,noise=.1,uncertainty=.35,steps=120):
    """Illustrative first-order dimensionless plant; not a physical controller certification."""
    rng=np.random.default_rng(seed); disturbances=rng.normal(0,.02,steps); errors=rng.normal(0,noise,steps)
    ref=np.r_[np.full(steps//3,.4),np.full(steps//3,.75),np.full(steps-2*(steps//3),.55)]
    curves=[]
    # Five fixed singleton actuator corrections with Gaussian antecedents over normalized error.
    center=np.linspace(-1,1,5); actions=np.array([-.65,-.30,0,.30,.65])
    for name in ("T1","IT2-KM","IT2-EKM"):
        x=.15; u=.15; states=[]; cmds=[]; widths=[]
        for k,r in enumerate(ref):
            error=float(np.clip(r-x-errors[k],-1,1))
            delta=0 if name=="T1" else uncertainty
            l,h=gaussian_bounds(error,center,.36,delta)
            iv=reduce_interval(actions,l,h,"km" if name.endswith("KM") else "ekm")
            u=float(np.clip(r+iv.crisp,0,1))
            x=float(np.clip(x+.16*(u-x)+disturbances[k],0,1))
            states.append(x);cmds.append(u);widths.append(iv.width)
        err=ref-np.array(states)
        curves.append({"model":name,"state":states,"action":cmds,"width":widths,
                       "rmse":float(np.sqrt(np.mean(err**2))),"mae":float(np.mean(abs(err))),
                       "control_variation":float(np.sum(abs(np.diff(cmds))))})
    return {"reference":ref.tolist(),"curves":curves,"seed":seed,"noise":noise,
            "note":"Synthetic bounded first-order plant. Results do not prove Lyapunov stability or robustness of a real plant."}
