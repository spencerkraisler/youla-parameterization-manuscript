import numpy as np
from scipy.optimize import minimize
w=np.logspace(-3,3,4000); s=1j*w
Pn=(2-s)/(s+1)**2; Md=(s-1)/(s+1); Y=(s+7)/(s+1)
def S(th): return Md*(Y-Pn*th)
def obj(v):
    a,b,c,d,e=v; th=a+b/(s+abs(c)+1e-3)+d/(s+abs(e)+1e-3); return np.abs(S(th)).max()
best=None
for seed in range(40):
    rng=np.random.default_rng(seed); x0=rng.normal(0,5,5)
    r=minimize(obj,x0,method='Nelder-Mead',options={'maxiter':6000,'xatol':1e-8,'fatol':1e-10})
    if best is None or r.fun<best.fun: best=r
print(best.fun, best.x)
