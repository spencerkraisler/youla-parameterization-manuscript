import numpy as np
from scipy.linalg import solve_continuous_are as care, solve_continuous_lyapunov as lyap
from scipy.optimize import minimize
A=np.array([[1.,1],[0,1]]); B=np.array([[0.],[1]]); C=np.array([[1.,0]])
w=np.logspace(-3,3,3000)
def setup(q,sig):
    Q=q*np.ones((2,2)); W=sig*np.ones((2,2)); R=np.eye(1); V=np.eye(1)
    Pi=care(A,B,Q+1e-12*np.eye(2),R); Sig=care(A.T,C.T,W+1e-12*np.eye(2),V)
    F=B.T@Pi; L=Sig@C.T
    return Q,W,Pi,Sig,F,L
def loop(F,L,th):  # th = (a,b,c,d) Theta(s) = (a s + b)/(s^2 + c s + d), returns closed-loop K(s) as ss with u=-K y
    a,b,c,d=th
    At=np.array([[0,1],[-d,-c]]); Bt=np.array([[0],[1]]); Ct=np.array([[b,a]])
    # controller: xh' = (A-LC) xh + B u + L y ; xt' = At xt + Bt (y - C xh) ; u = -F xh - Ct xt
    Ak=np.block([[A-L@C-B@F, -B@Ct],[-Bt@C, At]]); Bk=np.vstack([L,Bt]); Ck=np.hstack([-F,-Ct])
    return Ak,Bk,Ck   # u = Ck x_k, x_k' = Ak x_k + Bk y
def Tinf(F,L,th):
    Ak,Bk,Ck=loop(F,L,th); I=np.eye
    vals=[]
    for wi in w:
        s=1j*wi; P=(C@np.linalg.inv(s*I(2)-A)@B)[0,0]; K=-(Ck@np.linalg.inv(s*I(4)-Ak)@Bk)[0,0]  # u=-K y
        Lg=P*K; vals.append(abs(Lg/(1+Lg)))
    return max(vals)
def cost(Q,W,F,L,th):
    Ak,Bk,Ck=loop(F,L,th)
    Acl=np.block([[A, B@Ck],[Bk@C, Ak]]); Bw=np.block([[np.linalg.cholesky(W+1e-12*np.eye(2)), np.zeros((2,1))],[np.zeros((4,2)), Bk]])
    if np.max(np.linalg.eigvals(Acl).real)>=-1e-9: return np.inf
    Cz=np.block([[np.linalg.cholesky(Q+1e-12*np.eye(2)).T, np.zeros((2,4))],[np.zeros((1,2)), Ck]])
    return np.trace(Cz@lyap(Acl,-Bw@Bw.T)@Cz.T)
def gm(F,L,th):  # exact gain margin interval of k in u = k*(controller output)
    Ak,Bk,Ck=loop(F,L,th); lo=hi=None
    ks=np.linspace(0,3,30001); st=[]
    for k in ks:
        Acl=np.block([[A, k*B@Ck],[Bk@C, Ak]]); st.append(np.max(np.linalg.eigvals(Acl).real)<0)
    st=np.array(st); i1=np.argmax(ks>=1)
    j=i1
    while j>0 and st[j-1]: j-=1
    l=i1
    while l<len(ks)-1 and st[l+1]: l+=1
    return ks[j],ks[l]
for q in [1,10,100]:
    Q,W,Pi,Sig,F,L=setup(q,q); J0=cost(Q,W,F,L,(0,0,1,1)); T0=Tinf(F,L,(0,0,1,1)); g=gm(F,L,(0,0,1,1))
    print(f"q=sig={q}: F={F.ravel()}, L={L.ravel()}, J*={J0:.3f}, ||T||inf={T0:.3f}, gain margin k in [{g[0]:.3f},{g[1]:.3f}]")

print("---- trade-off for q=sig=100")
Q,W,Pi,Sig,F,L=setup(100,100); J0=cost(Q,W,F,L,(0,0,1,1))
def obj(v,mu):
    a,b,lc,ld=v; th=(a,b,np.exp(lc),np.exp(ld)); J=cost(Q,W,F,L,th)
    if not np.isfinite(J): return 1e9
    return Tinf(F,L,th)+mu*(J/J0-1)
res=[]
x0=np.array([0.,0.,np.log(5),np.log(5)])
for mu in [100,10,1]:
    best=None
    for t in range(6):
        r=minimize(obj,x0+np.random.default_rng(t).normal(0,1,4),args=(mu,),method='Nelder-Mead',options={'maxiter':1500,'xatol':1e-6,'fatol':1e-6})
        if best is None or r.fun<best.fun: best=r
    a,b,lc,ld=best.x; th=(a,b,np.exp(lc),np.exp(ld)); J=cost(Q,W,F,L,th); T=Tinf(F,L,th); g=gm(F,L,th)
    res.append((mu,th,J/J0,T,g)); print(f"mu={mu}: Theta=({a:.3f}s+{b:.3f})/(s^2+{th[2]:.3f}s+{th[3]:.3f}), J/J*={J/J0:.4f}, ||T||={T:.2f}, GM=[{g[0]:.3f},{g[1]:.3f}]")
