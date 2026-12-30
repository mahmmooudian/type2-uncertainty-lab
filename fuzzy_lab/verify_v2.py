"""Reproducible alpha-resolution and sector-certificate numerical experiments."""
import argparse,json
from pathlib import Path
import numpy as np
from .gt2 import alpha_centroid
from .certified_control import bounded_tracking

def verify(cases=500,control_seeds=25,seed=20261230):
    if not 1<=cases<=5000 or not 1<=control_seeds<=100:raise ValueError("Invalid run count")
    rng=np.random.default_rng(seed)
    v=rng.normal(size=(cases,16));lo=rng.uniform(0,.3,(cases,16))
    hi=lo+rng.uniform(.01,.65,(cases,16));m=lo+(hi-lo)*rng.uniform(.1,.9,(cases,16))
    ref=alpha_centroid(v,lo,m,hi,257)
    convergence=[]
    for planes in (9,17,33,65,129):
        r=alpha_centroid(v,lo,m,hi,planes);e=abs(r.crisp-ref.crisp)
        convergence.append({"planes":planes,"cases":cases,"mean_abs_error":float(e.mean()),"max_abs_error":float(e.max()),
          "reference_planes":257,"max_nesting_violation":float(max(0.,-np.diff(r.left,axis=1).min(),np.diff(r.right,axis=1).max()))})
    controls=[]
    for k in range(control_seeds):
        r=bounded_tracking(seed=k)
        controls.extend({"seed":k,"model":c["model"],"steps":len(c["state"]),"rmse":c["rmse"],
                         "max_bound_violation":c["max_bound_violation"]} for c in r["curves"])
    if any(v["max_bound_violation"]>1e-12 for v in controls):raise AssertionError("Analytic envelope violated")
    return {"alpha_convergence":convergence,"control_certificate":r["certificate"],"control_runs":controls}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--cases",type=int,default=500)
    p.add_argument("--control-seeds",type=int,default=25);p.add_argument("--seed",type=int,default=20261230)
    p.add_argument("--out",type=Path,default=Path("results/v2/verification.json"))
    a=p.parse_args();r=verify(a.cases,a.control_seeds,a.seed)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print("Alpha convergence and bounded-control experiments complete")
