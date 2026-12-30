"""Gaussian interval fuzzy sets; zero-order TSK regression and z-slice approximation."""
from dataclasses import dataclass
from itertools import product
import numpy as np
from .reduction import reduce_interval, Interval


def gaussian_bounds(x, center, sigma, uncertainty):
    """Exact membership envelope for mean in [c-u*sigma,c+u*sigma],
    and std. dev. in [sigma*(1-u/2),sigma*(1+u/2)]. Supports broadcasting."""
    if not 0 <= uncertainty <= 1 or np.any(np.asarray(sigma)<=0):
        raise ValueError("Invalid uncertainty or sigma")
    d=np.abs(np.asarray(x)-center)
    offset=uncertainty*sigma
    near=np.maximum(d-offset,0); far=d+offset
    low=np.exp(-0.5*(far/(sigma*(1-uncertainty/2)))**2)
    up=np.exp(-0.5*(near/(sigma*(1+uncertainty/2)))**2)
    return low,up


@dataclass
class FuzzyTSK:
    terms: int = 3
    ridge: float = 1e-3
    sigma: float = 0.32

    def _matrix(self,X,uncertainty):
        X=np.asarray(X,dtype=float)
        if X.ndim!=2 or X.shape[1]!=self.n_features or not np.isfinite(X).all():
            raise ValueError("X must be a finite matrix with the fitted number of variables")
        x=(X-self.offset)/self.scale
        # Clipping is explicit; extrapolation outside training support is not reliable.
        x=np.clip(x,0,1)
        low,up=gaussian_bounds(x[:,:,None],self.centers,self.sigma,uncertainty)
        lo=np.ones((len(X),len(self.rules))); hi=lo.copy()
        for d in range(self.n_features):
            lo*=low[:,d,self.rules[:,d]]
            hi*=up[:,d,self.rules[:,d]]
        return lo,hi

    def fit(self,X,y):
        X,y=np.asarray(X,float),np.asarray(y,float)
        if X.ndim!=2 or not (1<=X.shape[1]<=4) or y.shape!=(len(X),) or len(X)<5:
            raise ValueError("Need at least five observations, 1–4 features, and a vector target")
        if not (np.isfinite(X).all() and np.isfinite(y).all()) or not 2<=self.terms<=5:
            raise ValueError("Invalid data or terms")
        if self.terms**X.shape[1]>625:
            raise ValueError("Rule base exceeds 625 rules")
        if self.ridge<=0 or self.sigma<=0: raise ValueError("ridge and sigma must be positive")
        self.n_features=X.shape[1]
        self.offset=X.min(axis=0); span=np.ptp(X,axis=0); self.scale=np.where(span>0,span,1.)
        self.centers=np.linspace(0,1,self.terms)
        self.rules=np.asarray(list(product(range(self.terms),repeat=self.n_features)))
        w,_=self._matrix(X,0)
        phi=w/w.sum(axis=1,keepdims=True)
        # Shared consequents isolate the effect of uncertainty and type reduction.
        self.consequents=np.linalg.solve(phi.T@phi+self.ridge*np.eye(phi.shape[1]),phi.T@y)
        return self

    def predict(self,X,kind="it2",uncertainty=.3,method="ekm",slices=5):
        if not hasattr(self,"consequents"): raise ValueError("Fit the model before prediction")
        if not 0<=uncertainty<=1: raise ValueError("uncertainty must be in [0,1]")
        if kind=="t1":
            w,_=self._matrix(X,0); p=(w@self.consequents)/w.sum(axis=1)
            return p,p.copy(),p.copy(),0
        if kind=="it2":
            l,u=self._matrix(X,uncertainty)
            intervals=[reduce_interval(self.consequents,a,b,method) for a,b in zip(l,u)]
        elif kind=="gt2":
            if not 2<=slices<=16: raise ValueError("slices must be 2–16")
            # Nested z-level envelopes with maximum secondary grade at nominal MF.
            # z-weighted aggregation of endpoint estimates is a declared approximation,
            # not exact general type-2 type reduction.
            z=np.arange(1,slices+1)/slices
            left=np.zeros(len(X)); right=left.copy(); n=0
            for zi in z:
                l,u=self._matrix(X,uncertainty*(1-zi+1/slices))
                for i,(a,b) in enumerate(zip(l,u)):
                    iv=reduce_interval(self.consequents,a,b,method)
                    left[i]+=zi*iv.left;right[i]+=zi*iv.right;n+=iv.iterations
            left/=z.sum();right/=z.sum()
            return (left+right)/2,left,right,n
        else:
            raise ValueError("kind must be t1, it2 or gt2")
        a=np.array([i.left for i in intervals]); b=np.array([i.right for i in intervals])
        return (a+b)/2,a,b,sum(i.iterations for i in intervals)

    def explain(self,x,uncertainty=.3,method="ekm"):
        x=np.asarray(x,float).reshape(1,-1)
        l,u=self._matrix(x,uncertainty)
        iv=reduce_interval(self.consequents,l[0],u[0],method)
        return {"left":iv.left,"right":iv.right,"crisp":iv.crisp,"width":iv.width,
                "iterations":iv.iterations,
                "rules":[{"antecedents":r.tolist(),"lower":float(a),"upper":float(b),"consequent":float(c)}
                         for r,a,b,c in zip(self.rules,l[0],u[0],self.consequents)]}
