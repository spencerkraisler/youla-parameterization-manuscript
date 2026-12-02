import numpy as np
from scipy.linalg import solve_continuous_are as care, solve_continuous_lyapunov as lyap
from scipy.signal import ss2tf
from scipy.optimize import minimize
A=np.array([[1.,1],[0,1]]); B=np.array([[0.],[1]]); C=np.array([[1.,0]])
w=np.logspace(-3,4,4000); s=1j*w
Pnum,Pden=ss2tf(A,B,C,np.zeros((1,1))); Pjw=np.polyval(Pnum[0],s)/np.polyval(Pden,s)
def setup(q):
    Q=q*np.ones((2,2)); W=q*np.ones((2,2))
    Pi=care(A,B,Q+1e-13*np.eye(2),np.eye(1)); Sig=care(A.T,C.T,W+1e-13*np.eye(2),np.eye(1))
    return Q,W,Pi,Sig,B.T@Pi,Sig@C.T
def ctrl(F,L,th):
    a,b,c,d=th; At=np.array([[0,1],[-d,-c]]); Bt=np.array([[0],[1.]]); Ct=np.array([[b,a]])
    Ak=np.block([[A-L@C-B@F,-B@Ct],[-Bt@C,At]]); Bk=np.vstack([L,Bt]); Ck=np.hstack([-F,-Ct])
    return Ak,Bk,Ck
def Tpeak(F,L,th):
    Ak,Bk,Ck=ctrl(F,L,th); num,den=ss2tf(Ak,Bk,Ck,np.zeros((1,1)))
    K=-np.polyval(num[0],s)/np.polyval(den,s); Lg=Pjw*K; return np.abs(Lg/(1+Lg)).max()
def cost(Q,W,F,L,th):
    Ak,Bk,Ck=ctrl(F,L,th); Acl=np.block([[A,B@Ck],[Bk@C,Ak]])
    if np.max(np.linalg.eigvals(Acl).real)>-1e-9: return np.inf
    Ws=np.sqrt(W[0,0]/2)*np.ones((2,2)); Qs=np.sqrt(Q[0,0]/2)*np.ones((2,2))
    Bw=np.block([[Ws,np.zeros((2,1))],[np.zeros((4,2)),Bk]]); Cz=np.block([[Qs,np.zeros((2,4))],[np.zeros((1,2)),Ck]])
    return np.trace(Cz@lyap(Acl,-Bw@Bw.T)@Cz.T)
def gm(F,L,th):
    Ak,Bk,Ck=ctrl(F,L,th); f=lambda k: np.max(np.linalg.eigvals(np.block([[A,k*B@Ck],[Bk@C,Ak]])).real)<0
    lo,hi=0.0,1.0
    for _ in range(50):
        mid=(lo+hi)/2; (hi:=mid) if f(mid) else (lo:=mid)
    kmin=hi; lo,hi=1.0,1e3
    if f(hi): return kmin,np.inf
    for _ in range(60):
        mid=(lo+hi)/2; (lo:=mid) if f(mid) else (hi:=mid)
    return kmin,lo
rows=[]
for q in [1,10,100]:
    Q,W,Pi,Sig,F,L=setup(q); th0=(0,0,1,1); J0=cost(Q,W,F,L,th0)
    Jform=np.trace(Q@Sig)+np.trace(Pi@L@L.T)
    g=gm(F,L,th0); rows.append((q,J0,Tpeak(F,L,th0),g)); print(f"q={q}: J*={J0:.3f} (formula {Jform:.3f}), ||T||={Tpeak(F,L,th0):.2f}, GM=[{g[0]:.4f},{g[1]:.4f}], F={F.ravel()}, L={L.ravel()}")
# The cost/robustness trade-off is computed by the convex program in doyle_pareto.py.
