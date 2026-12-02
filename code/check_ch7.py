import numpy as np
from scipy.integrate import quad
# Bode integral for SISO running plant with Theta=-4 (K strictly proper, relative degree of L = 2)
S=lambda w: abs(((1j*w-1)/(1j*w+1))*((1j*w+7)/(1j*w+1)+4*(2-1j*w)/(1j*w+1)**2))
val=quad(lambda w: np.log(S(w)),0,np.inf,limit=2000)[0]; print("Bode integral =",val," pi =",np.pi)
# peaks of S and T for Theta=-4
w=np.logspace(-3,4,200001); s=1j*w
N=(2-s)/(s+1)**2; M=(s-1)/(s+1); Y=(s+7)/(s+1); th=-4
print("||S||=",np.abs(M*(Y-N*th)).max(),"||T||=",np.abs(N*(4+M*th)).max())
# robustness identities (MIMO, random proper rational evaluated pointwise)
rng=np.random.default_rng(5); I=np.eye
for s0 in [0.3+1j,2.0]:
    P=rng.standard_normal((3,2))+1j*rng.standard_normal((3,2)); K=rng.standard_normal((2,3)); D=0.3*rng.standard_normal((3,2)); Dm=0.2*rng.standard_normal((3,3))
    L=lambda P_: np.block([[I(3),P_],[-K,I(2)]]); H=np.linalg.inv(L(P))
    E=np.block([[np.zeros((3,3)),D],[np.zeros((2,3)),np.zeros((2,2))]])
    print("additive",abs(np.linalg.inv(L(P+D))-np.linalg.inv(I(5)+H@E)@H).max())
    Em=np.block([[np.zeros((3,3)),Dm@P],[np.zeros((2,3)),np.zeros((2,2))]])
    print("multiplicative",abs(np.linalg.inv(L(P+Dm@P))-H@np.linalg.inv(I(5)+Em@H)).max())
    So=np.linalg.inv(I(3)+P@K); To=I(3)-So
    print(" (I+EmH) block check",abs((I(5)+Em@H)[:3,:3]-(I(3)+Dm@To)).max())
