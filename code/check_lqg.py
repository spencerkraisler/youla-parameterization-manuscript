import numpy as np
from scipy.linalg import solve_continuous_are as care, solve_continuous_lyapunov as lyap, sqrtm
rng=np.random.default_rng(11); n,m,p=4,2,3
A=rng.standard_normal((n,n)); B=rng.standard_normal((n,m)); C=rng.standard_normal((p,n))
Qh=rng.standard_normal((n,n)); Q=Qh@Qh.T; R=np.diag([1.0,2.0]); Wh=rng.standard_normal((n,n)); W=Wh@Wh.T; V=np.diag([0.5,1.0,2.0])
Pi=care(A,B,Q,R); Sig=care(A.T,C.T,W,V); F=np.linalg.solve(R,B.T@Pi); L=Sig@C.T@np.linalg.inv(V)
AF=A-B@F; AL=A-L@C; I=np.eye; Qs=np.real(sqrtm(Q)); Rs=np.real(sqrtm(R)); Ws=np.real(sqrtm(W)); Vs=np.real(sqrtm(V))
Jstar=np.trace(Q@Sig)+np.trace(Pi@L@V@L.T)
# Theta strictly proper, state space (At,Bt,Ct)
k=2; At=-np.diag([1.5,3.0]); Bt=rng.standard_normal((k,p)); Ct=rng.standard_normal((m,k))
# closed loop: plant x, observer xh, theta xt; u=-F xh - Ct xt ; eps = y - C xh ; y = C x + v
# x' = A x + B u + w ; xh' = A xh + B u + L eps ; xt' = At xt + Bt eps
Acl=np.block([[A, -B@F, -B@Ct],[L@C, A-B@F-L@C, -B@Ct],[Bt@C, -Bt@C, At]])
Bw=np.block([[Ws, np.zeros((n,p))],[np.zeros((n,n)), L@Vs],[np.zeros((k,n)), Bt@Vs]])
Cz=np.block([[Qs, np.zeros((n,n)), np.zeros((n,k))],[np.zeros((m,n)), -Rs@F, -Rs@Ct]])
assert np.all(np.linalg.eigvals(Acl).real<0)
J=np.trace(Cz@lyap(Acl,-Bw@Bw.T)@Cz.T)
# ||R^1/2 Theta V^1/2||^2
Gt=lyap(At,-Bt@V@Bt.T); dJ=np.trace(Rs@Ct@Gt@Ct.T@Rs)
print("J =",J,"  J* + ||R^1/2 Th V^1/2||^2 =",Jstar+dJ, " diff",J-Jstar-dJ)
# spectral identities at random s
H=np.vstack([Qs,-Rs@F]); Du=np.vstack([np.zeros((n,m)),Rs]); Gn=np.hstack([Ws,-L@Vs]); Dn=np.hstack([np.zeros((p,n)),Vs])
for s in [0.7j, 1.3+2j, -0.4+0.9j]:
    Phi=np.linalg.inv(s*I(n)-AF); Phit=np.linalg.inv(-s*I(n)-AF.T); Psi=np.linalg.inv(s*I(n)-AL); Psit=np.linalg.inv(-s*I(n)-AL.T)
    U=H@Phi@B+Du; Ut=(H@np.linalg.inv(-s*I(n)-AF)@B+Du).T
    E=C@Psi@Gn+Dn; Et=(C@np.linalg.inv(-s*I(n)-AL)@Gn+Dn).T
    print(abs(Ut@U-R).max(), abs(Ut@H@Phi-B.T@Phit@Pi).max(), abs(E@Et-V).max(), abs(Psi@Gn@Et-Sig@Psit@C.T).max())
    # Kalman equality
    PhiA=np.linalg.inv(s*I(n)-A); PhiAt=np.linalg.inv(-s*I(n)-A.T)
    lhs=(I(m)+F@np.linalg.inv(-s*I(n)-A)@B).T@R@(I(m)+F@PhiA@B); rhs=R+B.T@PhiAt@Q@PhiA@B
    print("  Kalman eq", abs(lhs-rhs).max())
