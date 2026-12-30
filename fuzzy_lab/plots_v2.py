"""Generate repository figures from measured artifacts; requires matplotlib."""
import argparse,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .certified_control import bounded_tracking

def make(results,out):
    r=json.loads((results/"field.json").read_text())
    v=json.loads((results/"verification.json").read_text())
    out.mkdir(exist_ok=True,parents=True)
    colors=["#2474ac","#149d85","#d09028"]
    plt.rcParams.update({"font.size":10,"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.2})
    scenarios=["gaussian","uniform","drift","impulse"]
    fig,axes=plt.subplots(1,3,figsize=(15,5.1),sharey=True,layout="constrained")
    pairs=[("T1-clean","T1-robust"),("T1-robust","IT2-gated"),("T1-robust","GT2-alpha")]
    for ax,d in zip(axes,("energy","beijing","bike")):
        x=np.arange(len(scenarios))
        for j,(base,can) in enumerate(pairs):
            y=[next(a["relative_improvement_pct"] for a in r["paired"] if a["dataset"]==d and a["scenario"]==s and a["noise"]==.4 and a["baseline"]==base and a["candidate"]==can) for s in scenarios]
            ax.bar(x+(j-1)*.25,y,width=.23,color=colors[j],label=can+" vs "+base)
        ax.axhline(0,color="#304355",linewidth=1);ax.set_xticks(x,scenarios,rotation=20)
        ax.set_title({"energy":"Appliance energy","beijing":"PM2.5","bike":"Bike rentals"}[d],fontweight="bold")
    axes[0].set_ylabel("Relative paired RMSE improvement (%)")
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="outside lower center",ncol=3,frameon=False)
    fig.suptitle("Noise robustness at 40% of training-series standard deviation\nThree disjoint temporal folds × ten paired repetitions per condition",fontweight="bold")
    fig.savefig(out/"field-ablation.png",dpi=160);plt.close(fig)

    fig,axes=plt.subplots(1,2,figsize=(12,4.6),layout="constrained")
    a=v["alpha_convergence"];x=[z["planes"] for z in a]
    axes[0].loglog(x,[z["mean_abs_error"] for z in a],"o-",label="Mean",color=colors[0])
    axes[0].loglog(x,[z["max_abs_error"] for z in a],"s-",label="Maximum",color=colors[1])
    axes[0].set(xlabel="α planes",ylabel="Absolute centroid error",title="500 randomized examples vs 257-plane reference")
    axes[0].legend(frameon=False)
    c=bounded_tracking(seed=42)
    for i,curve in enumerate(c["curves"]):axes[1].plot(curve["error"],color=colors[i],label=curve["model"]+" error")
    axes[1].plot(c["curves"][0]["bound"],"--",color="#d09028",label="Analytic envelope (both)")
    axes[1].set(xlabel="Step",ylabel="Absolute tracking error",title="Conditional scalar contraction certificate")
    axes[1].legend(frameon=False)
    fig.savefig(out/"gt2-control.png",dpi=160);plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--results",type=Path,default=Path("results/v2"));p.add_argument("--out",type=Path,default=Path("docs/assets"));a=p.parse_args()
    make(a.results,a.out)
