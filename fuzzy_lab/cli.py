import argparse,csv,json
from pathlib import Path
import numpy as np
from .experiments import generate,compare,reducer_benchmark,simulate_control

def main():
    p=argparse.ArgumentParser(description="Reproduce the Type-2 fuzzy lab experiments")
    p.add_argument("--out",type=Path,default=Path("results"))
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--uncertainty",type=float,default=.35)
    p.add_argument("--scenario",choices=["gaussian","uniform","drift"],default="gaussian")
    a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    X,y,Xt,yt=generate(a.seed,450,150)
    result=compare(np.vstack((X,Xt)),np.r_[y,yt],seed=a.seed,repeats=a.repeats,uncertainty=a.uncertainty,scenario=a.scenario)
    reducers=reducer_benchmark(a.seed); control=simulate_control(a.seed,uncertainty=a.uncertainty)
    for name,rows in [("benchmark",result["summary"]),("runs",result["runs"]),("reducers",reducers)]:
        with (a.out/(name+".csv")).open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    for name,data in [("benchmark",result),("control",control)]:
        (a.out/(name+".json")).write_text(json.dumps(data,indent=2,allow_nan=False),encoding="utf-8")
    print(f"Saved {len(result['runs'])} paired model runs and {len(reducers)} reducer comparisons in {a.out}")
if __name__=="__main__":main()
