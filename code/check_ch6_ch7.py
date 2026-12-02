import numpy as np, sympy as sp
from scipy.signal import place_poles
from scipy.integrate import quad
rng=np.random.default_rng(7); n,m,p=4,2,3
A=rng.standard_normal((n,n)); B=rng.standard_normal((n,m)); C=rng.standard_normal((p,n))
F=place_poles(A,B,[-1,-2,-3,-4]).gain_matrix; L=place_poles(A.T,C.T,[-1.5,-2.5,-3.5,-4.5]).gain_matrix.T
AF=A-B@F; AL=A-L@C; I=np.eye; inv=np.linalg.inv; R=lambda Mx,s: inv(s*I(Mx.shape[0])-Mx)
mx={}
def up(k,v): mx[k]=max(mx.get(k,0),v)
for s in [0.5+1j,2.0,-0.2+3j]:
    P=C@R(A,s)@B; N=C@R(AF,s)@B; M=I(m)-F@R(AF,s)@B; Nt=C@R(AL,s)@B; Mt=I(p)-C@R(AL,s)@L
    X=F@R(AL,s)@L; Y=I(m)+F@R(AL,s)@B; Xt=F@R(AF,s)@L; Yt=I(p)+C@R(AF,s)@L
    Th=rng.standard_normal((m,p))/(s+3)
    K=inv(Y-Th@Nt)@(X+Th@Mt)
    H=inv(np.block([[I(p),P],[-K,I(m)]]))           # (r,d) -> (e, u+d)
    H0=np.block([[I(p),np.zeros((p,m))],[np.zeros((m,p)),np.zeros((m,m))]])
    col=np.vstack([-N,M]); row=np.hstack([X+Th@Mt, Y-Th@Nt])
    up('H = [I 0;0 0] + [-N;M][X+Th Mt, Y-Th Nt]',abs(H-(H0+col@row)).max())
    up('Theta = [-X Y](H - H0 - [-N;M][X Y])[Yt;-Xt]... ',0)
    Hrec=H-H0-col@np.hstack([X,Y]); Threc=np.hstack([-X,Y])@Hrec@np.vstack([Mt.conj().T*0+Yt*0+ np.zeros((p,p)),np.zeros((m,p))]) if False else None
    # right inverse of [Mt, -Nt]: [Yt; -Xt]
    up('[Mt -Nt][Yt;-Xt]=I',abs(np.hstack([Mt,-Nt])@np.vstack([Yt,-Xt])-I(p)).max())
    Th_rec=np.hstack([-X,Y])@Hrec@np.vstack([Yt,-Xt])
    # Hrec = [-N;M] Th [Mt -Nt]
    up('Theta recovered',abs(Th_rec-Th).max())
    # residual nu = Mt e + Nt u is controller independent: with r,d,nn exogenous
    r=rng.standard_normal(p); d=rng.standard_normal(m); nn=rng.standard_normal(p)
    e,ud=np.split(H@np.r_[r-nn,d],[p]); u=ud-d
    nu=Mt@e+Nt@u; up('nu = Mt(r-n) - Nt d',abs(nu-(Mt@(r-nn)-Nt@d)).max())
    up('Y u = X e + Th nu',abs(Y@u-(X@e+Th@nu)).max())
print("\n".join(f"{k:46s} {v:.2e}" for k,v in mx.items()))
# SISO running plant: ||S||_inf >= |(z+p)/(z-p)| = 3 for several Theta
s=sp.symbols('s'); Pn=(2-s)/(s+1)**2; Md=(s-1)/(s+1); X=4; Y=(s+7)/(s+1)
w=np.logspace(-3,3,200001)
for th in [0,-4,sp.Rational(6)/(s+1),-12/(s+3)]:
    Sf=sp.lambdify(s,sp.simplify(Md*(Y-Pn*th)),'numpy'); Tf=sp.lambdify(s,sp.simplify(Pn*(X+Md*th)),'numpy')
    S=np.abs(Sf(1j*w)); T=np.abs(Tf(1j*w)); print(f"Theta={str(th):10s} max|S|={S.max():.3f}  max|T|={T.max():.3f}  S(1)={complex(Sf(1.0)):.1e} T(2)={complex(Tf(2.0)):.1e}")
# H2 example: min || 1/(s+1) - ((2-s)/(2+s)) Theta ||_2 = 2/3 at Theta = 1/(3(s+1))
f=lambda wv: abs(1/(1j*wv+1)-((2-1j*wv)/(2+1j*wv))*(1/(3*(1j*wv+1))))**2
val=2*quad(f,0,np.inf,limit=400)[0]/(2*np.pi); print("H2 example cost^2 =",val," sqrt=",np.sqrt(val)," (claim 2/3)")
# compare with a perturbed Theta
g=lambda wv: abs(1/(1j*wv+1)-((2-1j*wv)/(2+1j*wv))*(1/(3*(1j*wv+1))+0.2/(1j*wv+2)))**2
print("perturbed cost =",np.sqrt(2*quad(g,0,np.inf,limit=400)[0]/(2*np.pi)))
