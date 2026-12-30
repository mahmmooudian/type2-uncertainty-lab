"""Discrete centroid / center-of-sets type reduction.

All methods solve min/max of sum(w*y)/sum(w), for l <= w <= u.
The EKM implementation uses the enhanced switch initialization and incremental
changes to the numerator and denominator. Zero denominator is inadmissible.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Interval:
    left: float
    right: float
    iterations: int = 0

    @property
    def crisp(self):
        return (self.left + self.right) / 2

    @property
    def width(self):
        return self.right - self.left


def _prepare(y, lower, upper):
    y, l, u = (np.asarray(a, dtype=float) for a in (y, lower, upper))
    if y.ndim != 1 or y.shape != l.shape or y.shape != u.shape or not len(y):
        raise ValueError("Consequents and firing bounds must be nonempty vectors of equal length")
    if not all(np.isfinite(a).all() for a in (y,l,u)):
        raise ValueError("Inputs must be finite")
    if np.any(l < 0) or np.any(l > u) or np.any(u > 1):
        raise ValueError("Firing strengths must satisfy 0 <= lower <= upper <= 1")
    if not np.any(u > 0):
        raise ValueError("At least one rule must have positive upper firing strength")
    ix = np.argsort(y, kind="stable")
    # Scaling by the largest upper weight avoids underflow without changing the ratio.
    scale = u[ix].max()
    return y[ix], l[ix]/scale, u[ix]/scale


def _weighted(y,w):
    den = w.sum()
    return float(y @ w / den) if den > 0 else None


def _exact_side(y,l,u,left):
    """Independent enumeration of all N+1 switch positions; used as oracle."""
    values = []
    for k in range(len(y)+1):
        w = np.r_[u[:k],l[k:]] if left else np.r_[l[:k],u[k:]]
        val = _weighted(y,w)
        if val is not None:
            values.append(val)
    return (min if left else max)(values)


def reference(y, lower, upper):
    y,l,u = _prepare(y,lower,upper)
    return Interval(_exact_side(y,l,u,True),_exact_side(y,l,u,False))


def _km(y,l,u,left):
    z = _weighted(y,(l+u)/2)
    seen=set()
    for it in range(1,len(y)+3):
        k = np.searchsorted(y,z,side="right")
        if k in seen: return _exact_side(y,l,u,left),it
        seen.add(k)
        w = np.r_[u[:k],l[k:]] if left else np.r_[l[:k],u[k:]]
        v = _weighted(y,w)
        if v is None:
            return _exact_side(y,l,u,left),it
        if np.searchsorted(y,v,side="right") == k or np.isclose(v,z,rtol=1e-13,atol=1e-14):
            return v,it
        z = v
    return _exact_side(y,l,u,left),len(y)+2


def _ekm(y,l,u,left):
    n=len(y); k=int(np.clip(np.floor(n/(2.4 if left else 1.7)+0.5),0,n))
    w=np.r_[u[:k],l[k:]] if left else np.r_[l[:k],u[k:]]
    den=float(w.sum()); num=float(y@w)
    delta=(u-l) if left else (l-u)
    if den<=0:
        return _exact_side(y,l,u,left),1
    seen=set()
    for it in range(1,n+3):
        if k in seen: return _exact_side(y,l,u,left),it
        seen.add(k)
        z=num/den
        kp=int(np.searchsorted(y,z,side="right"))
        if kp==k:
            return float(z),it
        a,b=sorted((k,kp)); s=1 if kp>k else -1
        dw=delta[a:b]; den+=s*float(dw.sum()); num+=s*float(y[a:b]@dw)
        if den <= np.finfo(float).eps * n:
            # Very small masses may suffer from cancellation; recompute.
            exact_w=np.r_[u[:kp],l[kp:]] if left else np.r_[l[:kp],u[kp:]]
            den=float(exact_w.sum()); num=float(y@exact_w)
            if den<=0:
                return _exact_side(y,l,u,left),it
        nxt=num/den
        if np.isclose(z,nxt,rtol=1e-13,atol=1e-14):
            return float(nxt),it
        k=kp
    return _exact_side(y,l,u,left),n+2


def reduce_interval(y,lower,upper,method="ekm"):
    y,l,u=_prepare(y,lower,upper)
    if method not in ("km","ekm"):
        raise ValueError("method must be km or ekm")
    if np.array_equal(l,u):
        v=_weighted(y,l)
        return Interval(v,v,0)
    fn=_km if method=="km" else _ekm
    a,ia=fn(y,l,u,True)
    b,ib=fn(y,l,u,False)
    if a>b:
        if np.isclose(a,b,rtol=1e-12,atol=1e-12):
            a=b=(a+b)/2
        else:
            raise RuntimeError("Type reduction endpoints are reversed")
    return Interval(float(a),float(b),ia+ib)
