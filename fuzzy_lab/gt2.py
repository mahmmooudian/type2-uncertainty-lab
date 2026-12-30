"""Convex secondary membership GT2 center-of-sets with alpha-plane reduction.

The minimum t-norm combines independent rule firing grades. At a fixed alpha,
each continuous interval of firing strengths is feasible; exact IT2 reduction
therefore gives that alpha-cut of the output fuzzy set. Numerical integration
over alpha, not weighted endpoint averaging, defuzzifies that set.
"""
from dataclasses import dataclass
from itertools import product
import numpy as np
from .timeseries import batch_reduce


@dataclass(frozen=True)
class AlphaCentroid:
    alpha: np.ndarray
    left: np.ndarray
    right: np.ndarray
    crisp: np.ndarray
    area: np.ndarray


def alpha_centroid(values, lower, modal, upper, planes=33):
    """Triangular secondary firing grades, with exact endpoints per alpha.

    Inputs are rows of rule consequents and the lower/modal/upper firing
    strengths of their secondary triangular membership functions.
    """
    v, lo, m, hi = map(lambda x: np.atleast_2d(np.asarray(x,float)),
                       (values,lower,modal,upper))
    if (v.ndim!=2 or not (v.shape==lo.shape==m.shape==hi.shape) or
        not all(np.isfinite(x).all() for x in (v,lo,m,hi)) or
        (lo<0).any() or (lo>m).any() or (m>hi).any() or (hi>1).any() or
        (m.max(axis=1)<=0).any() or not 2<=planes<=257):
        raise ValueError("Invalid secondary firing membership or plane count")
    alpha=np.linspace(0,1,planes)
    left,right=[],[]
    for a in alpha:
        l=(1-a)*lo+a*m; u=(1-a)*hi+a*m
        x,y=batch_reduce(v,l,u)
        left.append(x);right.append(y)
    L,R=np.array(left).T,np.array(right).T
    # Layer-cake integral: area = integral(alpha-cut length);
    # first moment = integral(length * midpoint). Stable for nearby endpoints.
    width=np.maximum(R-L,0)
    integrate=getattr(np,"trapezoid",None) or np.trapz
    area=integrate(width,x=alpha,axis=1)
    moment=integrate(width*(L+R)/2,x=alpha,axis=1)
    crisp=(L[:,-1]+R[:,-1])/2
    np.divide(moment,area,out=crisp,where=area>1e-14)
    return AlphaCentroid(alpha,L,R,crisp,area)


def discrete_oracle(values, lower, modal, upper, alpha, grid=31):
    """Small exhaustive embedded-set grid; validates continuous-cut enclosure.

    This finite grid samples feasible continuous intervals, and uses the
    min-secondary-grade extension principle. For <= 5 rules only.
    """
    v,lo,m,hi=map(lambda x:np.asarray(x,float),(values,lower,modal,upper))
    if not 1<=len(v)<=5 or grid<2 or grid**len(v)>2_000_000 or not 0<=alpha<=1:
        raise ValueError("Oracle size or alpha outside supported range")
    if not (v.shape==lo.shape==m.shape==hi.shape) or not np.all((0<=lo)&(lo<=m)&(m<=hi)&(hi<=1)):
        raise ValueError("Invalid oracle memberships")
    a=lo+alpha*(m-lo); b=hi-alpha*(hi-m)
    bounds=[]
    for w in product(*(np.linspace(l,u,grid) for l,u in zip(a,b))):
        s=sum(w)
        if s>0: bounds.append(float(np.dot(v,w)/s))
    if not bounds: raise ValueError("Zero firing mass")
    return min(bounds),max(bounds)


def tsk_alpha_predict(model, X, width=.2, planes=17):
    """GT2 firing triangles derived from the fitted mean-uncertainty TSK.

    The same nominal normalized Gaussian weights are used at every alpha;
    all three bounds share one log scaling, preserving secondary geometry.
    This defines a convex triangular secondary rule-firing model, not an
    unrestricted non-convex general type-2 inference implementation.
    """
    if not 0<=width<=1: raise ValueError("Invalid width")
    z,v=model.prepare(X)
    d=np.abs(z[:,None,:]-model.rules[None,:,:])
    loglo=(-.5*((d+width)/model.sigma)**2).sum(axis=2)
    logm=(-.5*(d/model.sigma)**2).sum(axis=2)
    loghi=(-.5*(np.maximum(d-width,0)/model.sigma)**2).sum(axis=2)
    scale=loghi.max(axis=1,keepdims=True)
    return alpha_centroid(v,np.exp(loglo-scale),np.exp(logm-scale),
                          np.exp(loghi-scale),planes)
