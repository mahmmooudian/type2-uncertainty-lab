"""Full published experiment CLI, including the independent test extension."""
import argparse,csv,json
from pathlib import Path
from .timeseries import run_research,SEED
from .experiments import reducer_benchmark

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("results"))
    p.add_argument("--seed",type=int,default=SEED)
    p.add_argument("--repeats",type=int,default=30)
    p.add_argument("--scenario",choices=["gaussian","uniform","drift"],default="gaussian")
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    r=run_research(a.seed,a.repeats,scenario=a.scenario)
    reducers=reducer_benchmark(a.seed,samples=200)
    for name in ("validation","validation_runs","test","test_runs","paired","selected_widths","adaptive_diagnostics","adaptive_calibration"):
        rows=r[name]
        with (a.out/(name+".csv")).open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    with (a.out/"reducers.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=reducers[0].keys());w.writeheader();w.writerows(reducers)
    (a.out/"research.json").write_text(json.dumps(r,allow_nan=False,indent=2),encoding="utf-8")
    print(f"Completed {len(r['validation_runs'])} validation runs, {len(r['test_runs'])} held-out model runs, in {r['metadata']['elapsed_seconds']:.2f} seconds")
if __name__=="__main__":main()
