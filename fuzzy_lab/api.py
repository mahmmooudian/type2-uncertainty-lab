"""FastAPI application. All experiments run locally; no external telemetry."""
from pathlib import Path
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from .model import gaussian_bounds,FuzzyTSK
from .experiments import compare,generate,reducer_benchmark,simulate_control

app=FastAPI(title="Type-2 Uncertainty Lab",version="0.2.0",description="CPU-friendly fuzzy inference research workbench")
STATIC=Path(__file__).parent/"static"

class Settings(BaseModel):
    seed:int=Field(42,ge=0,le=2**32-1)
    terms:int=Field(3,ge=2,le=4)
    uncertainty:float=Field(.35,ge=0,le=1)
    slices:int=Field(5,ge=2,le=10)
    repeats:int=Field(3,ge=1,le=5)
    scenario:str="gaussian"
    X:list[list[float]]|None=None
    y:list[float]|None=None

class Probe(BaseModel):
    value:float=Field(.45,ge=0,le=1)
    uncertainty:float=Field(.35,ge=0,le=1)
    method:str="ekm"

class Control(BaseModel):
    seed:int=Field(42,ge=0,le=2**32-1)
    noise:float=Field(.1,ge=0,le=.5)
    uncertainty:float=Field(.35,ge=0,le=1)

@app.get("/",include_in_schema=False)
def home(): return FileResponse(STATIC/"index.html")
@app.get("/health")
def health():return {"status":"ok","version":app.version}
@app.post("/api/probe")
def probe(s:Probe):
    try:
        g=np.linspace(0,1,201); centers=[0,.5,1]; bands=[]
        for c in centers:
            l,u=gaussian_bounds(g,c,.25,s.uncertainty)
            nominal,_=gaussian_bounds(g,c,.25,0)
            bands.append({"center":c,"lower":l.tolist(),"upper":u.tolist(),"nominal":nominal.tolist()})
        X,y,_,_=generate(train=300,test=10)
        m=FuzzyTSK().fit(X,y)
        return {"grid":g.tolist(),"bands":bands,"inference":m.explain([s.value,.5],s.uncertainty,s.method)}
    except ValueError as e:raise HTTPException(422,str(e)) from e

@app.post("/api/benchmark")
def benchmark(s:Settings):
    try:
        if s.X is not None or s.y is not None:
            if s.X is None or s.y is None: raise ValueError("Both matrix X and target y are required")
            X,y=np.asarray(s.X,float),np.asarray(s.y,float)
            if X.ndim!=2 or len(X)!=len(y) or len(X)>800: raise ValueError("Use a rectangular table with 30–800 rows")
        else:
            xt,yt,xv,yv=generate(seed=s.seed,train=450,test=150)
            X,y=np.vstack((xt,xv)),np.r_[yt,yv]
        return compare(X,y,seed=s.seed,terms=s.terms,uncertainty=s.uncertainty,slices=s.slices,repeats=s.repeats,scenario=s.scenario)
    except ValueError as e:raise HTTPException(422,str(e)) from e

@app.get("/api/reducers")
def reducers():return reducer_benchmark(samples=80)

@app.post("/api/control")
def controller(s:Control):return simulate_control(seed=s.seed,noise=s.noise,uncertainty=s.uncertainty)

@app.get("/assets/{name}",include_in_schema=False)
def asset(name:str):
    if name not in ("app.js","style.css"):raise HTTPException(404)
    return FileResponse(STATIC/name)

from .timeseries import run_research, WIDTHS, SEED

class Research(BaseModel):
    seed:int=Field(SEED,ge=0,le=2**32-1)
    repeats:int=Field(3,ge=1,le=30)
    scenario:str="gaussian"
    series:list[float]|None=None

@app.post("/api/research")
def research(s:Research):
    try:return run_research(seed=s.seed,repeats=s.repeats,scenario=s.scenario,series=s.series)
    except ValueError as e:raise HTTPException(422,str(e)) from e

# Version 2 research endpoints.
import json
from .gt2 import alpha_centroid
from .certified_control import bounded_tracking

class AlphaProbe(BaseModel):
    value:float=Field(.45,ge=0,le=1)
    uncertainty:float=Field(.35,ge=0,le=1)
    planes:int=Field(33,ge=3,le=129)

class CertifiedControl(BaseModel):
    seed:int=Field(42,ge=0,le=2**32-1)
    noise_bound:float=Field(.1,ge=0,le=.5)
    disturbance_bound:float=Field(.02,ge=0,le=.2)
    uncertainty:float=Field(.35,ge=0,le=1)
    b:float=Field(.16,gt=0,lt=1)
    kmax:float=Field(1.2,ge=0,le=8)

@app.get("/api/v2/field")
def field_evidence():
    path=STATIC/"v2-results.json"
    if not path.exists():raise HTTPException(503,"Field evidence not packaged; run the documented study")
    return json.loads(path.read_text(encoding="utf-8"))

@app.post("/api/v2/alpha")
def alpha_probe(s:AlphaProbe):
    X,y,_,_=generate(train=300,test=10)
    m=FuzzyTSK().fit(X,y)
    x=np.array([[s.value,.5]])
    lo,hi=m._matrix(x,s.uncertainty); modal,_=m._matrix(x,0.)
    r=alpha_centroid(m.consequents,lo,modal,hi,s.planes)
    return {"alpha":r.alpha.tolist(),"left":r.left[0].tolist(),"right":r.right[0].tolist(),
            "centroid":float(r.crisp[0]),"area":float(r.area[0]),
            "support":[float(r.left[0,0]),float(r.right[0,0])],
            "core":float(r.left[0,-1]),"planes":s.planes}

@app.post("/api/v2/certified-control")
def certified_control(s:CertifiedControl):
    try:return bounded_tracking(**s.model_dump())
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
