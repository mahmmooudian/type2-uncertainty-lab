"""Analytically bounded scalar tracking experiment, not a physical certification."""
import numpy as np
from .model import gaussian_bounds
from .reduction import reduce_interval


def contraction_certificate(b=.16,kmax=1.2,noise_bound=.1,disturbance_bound=.02):
    if not all(np.isfinite([b,kmax,noise_bound,disturbance_bound])) or not 0<b<1 or kmax<0 or min(noise_bound,disturbance_bound)<0:
        raise ValueError("Invalid plant/gain/disturbance bounds")
    rho=max(abs(1-b),abs(1-b-b*kmax))
    q=b*kmax*noise_bound+disturbance_bound
    return {"b":b,"kmax":kmax,"rho":rho,"stable":rho<1,"input_bound":q,
            "ultimate_bound":q/(1-rho) if rho<1 else None,
            "inequality":"|e[k+1]| <= rho |e[k]| + b Kmax |n[k]| + |d[k]| + |r[k+1]-r[k]|"}


def bounded_tracking(seed=42,noise_bound=.1,disturbance_bound=.02,uncertainty=.35,steps=180,b=.16,kmax=1.2):
    if not 0<=uncertainty<=1 or not 3<=steps<=5000: raise ValueError("Invalid simulation parameters")
    cert=contraction_certificate(b,kmax,noise_bound,disturbance_bound)
    if not cert["stable"]:raise ValueError("Gain family cannot be certified for this plant")
    rng=np.random.default_rng(seed)
    n=rng.uniform(-noise_bound,noise_bound,steps)
    d=rng.uniform(-disturbance_bound,disturbance_bound,steps)
    ref=np.r_[np.full(steps//3,.4),np.full(steps//3,.75),np.full(steps-2*(steps//3),.55)]
    centers=np.linspace(0,1,5); gains=np.linspace(.15*kmax,kmax,5)
    curves=[]
    for kind in ("T1","IT2"):
        x=.15; error=abs(ref[0]-x); envelope=error; states=[]; errors=[]; bounds=[]; commands=[]; used=[]
        for i,r in enumerate(ref):
            e=r-x; measured=e-n[i]
            l,h=gaussian_bounds(np.clip(abs(measured),0,1),centers,.25,0 if kind=="T1" else uncertainty)
            K=reduce_interval(gains,l,h,"ekm").crisp
            u=float(np.clip(r+K*measured,0,1))
            nxt=float(np.clip((1-b)*x+b*u+d[i],0,1))
            nr=ref[min(i+1,steps-1)]
            envelope=cert["rho"]*envelope+cert["input_bound"]+abs(nr-r)
            err=abs(nr-nxt)
            states.append(nxt); errors.append(err); bounds.append(envelope);commands.append(u);used.append(K);x=nxt
        curves.append({"model":kind,"state":states,"error":errors,"bound":bounds,"command":commands,"gain":used,
            "rmse":float(np.sqrt(np.mean((ref-np.array(states))**2))),
            "max_bound_violation":float(max(0,np.max(np.array(errors)-bounds)))})
    return {"certificate":cert,"reference":ref.tolist(),"curves":curves}
