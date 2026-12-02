import numpy as np
from scipy.signal import place_poles
rng=np.random.default_rng(3); n,m,p=4,2,3
A=rng.standard_normal((n,n)); B=rng.standard_normal((n,m)); C=rng.standard_normal((p,n))
F=place_poles(A,B,[-1,-2,-3,-4]).gain_matrix; L=place_poles(A.T,C.T,[-1.5,-2.5,-3.5,-4.5]).gain_matrix.T
AF=A-B@F; AL=A-L@C; I=np.eye; inv=np.linalg.inv
R=lambda Mx,s: inv(s*I(Mx.shape[0])-Mx)
# a stable Theta with state space (At,Bt,Ct)
At=np.diag([-2.,-5.]); Bt=rng.standard_normal((2,p)); Ct=rng.standard_normal((m,2))
Th=lambda s: Ct@R(At,s)@Bt
err={}
def up(k,v): err[k]=max(err.get(k,0),v)
for s in [0.4+1.3j,-0.3+2j,3.0,1j*0.7]:
    P=C@R(A,s)@B
    N=C@R(AF,s)@B; M=I(m)-F@R(AF,s)@B; Nt=C@R(AL,s)@B; Mt=I(p)-C@R(AL,s)@L
    X=F@R(AL,s)@L; Y=I(m)+F@R(AL,s)@B; Xt=F@R(AF,s)@L; Yt=I(p)+C@R(AF,s)@L
    T_=Th(s)
    K=(Xt+M@T_)@inv(Yt-N@T_)
    So=inv(I(p)+P@K); Si=inv(I(m)+K@P)
    up('So=(Yt-N Th)Mt',abs(So-(Yt-N@T_)@Mt).max())
    up('To=N(X+Th Mt)',abs(I(p)-So-N@(X+T_@Mt)).max())
    up('KSo=(Xt+M Th)Mt',abs(K@So-(Xt+M@T_)@Mt).max())
    up('PSi=N(Y-Th Nt)',abs(P@Si-N@(Y-T_@Nt)).max())
    up('Si=M(Y-Th Nt)',abs(Si-M@(Y-T_@Nt)).max())
    up('Ti=M(X+Th Mt)? no: Ti=I-Si',0)
    # observer form: xh' = A xh + B u + L(ym - C xh), u = -F xh + s_sign*Th*nu, nu=ym-C xh ; u = -K ym
    for sign in [+1,-1]:
        # build controller transfer ym -> u numerically: states xh (n), xt (2) for Theta driven by nu
        # nu = ym - C xh ; eta = Ct xt ; xt' = At xt + Bt nu ; u = -F xh + sign*eta
        # xh' = (A - L C) xh + B u + L ym
        Ac=np.block([[A-L@C-B@F + 0*A, sign*B@Ct],[-Bt@C, At]])
        Bc=np.vstack([L, Bt]); Cc=np.hstack([-F, sign*Ct])
        Kobs=-(Cc@R(Ac,s)@Bc)    # u = -Kobs ym
        up(f'observer sign {sign:+d}',abs(Kobs-K).max())
    # two-parameter: u = Cr r - Cy ym, [Cr Cy] = (Y - Th Nt)^{-1}[Thr, X + Th Mt]
    Thr=rng.standard_normal((m,p))/(s+1)
    Yl=Y-T_@Nt; Cr=inv(Yl)@Thr; Cy=inv(Yl)@(X+T_@Mt)
    up('Cy=K',abs(Cy-K).max())
    # r -> y map: y = P u, u = Cr r - Cy y  => y = (I + P Cy)^{-1} P Cr r
    Try=inv(I(p)+P@Cy)@P@Cr; Tru=Cr-Cy@Try
    up('r->y = N Thr',abs(Try-N@Thr).max()); up('r->u = M Thr',abs(Tru-M@Thr).max())
for k,v in err.items(): print(f'{k:28s} {v:.2e}')
# robustness identity (stable P0): Theta_new = Theta (I + Delta Theta)^{-1}
Pst=lambda s: np.array([[1/(s+1),2/(s+4)],[0.5/(s+2),1/(s+3)]]); D=lambda s: np.array([[0.3/(s+5),0],[0.1,0.2/(s+1)]])
mx=0
for s in [0.2+1j,2.0,-0.1+5j]:
    Th0=np.array([[1/(s+2),0.5],[0.2/(s+1),1/(s+4)]]); K=Th0@inv(I(2)-Pst(s)@Th0); P1=Pst(s)+D(s)
    mx=max(mx,abs(K@inv(I(2)+P1@K)-Th0@inv(I(2)+D(s)@Th0)).max())
print('robust identity',f'{mx:.2e}')
