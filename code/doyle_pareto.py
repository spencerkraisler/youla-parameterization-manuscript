"""Convex cost/robustness trade-off for Doyle's example in Youla coordinates.

Theta(s) = sum_k theta_k phi_k(s), phi_k Laguerre (orthonormal in H2), so
||Theta||_2^2 = |theta|^2 and J(K_Theta) - J* = |theta|^2 (R = V = 1).
T(s) = N(s)(X(s) + Theta(s) Mt(s)) is affine in theta.
Basis: Takenaka-Malmquist (orthonormal) functions with real poles.
Problem: minimize ||T||_inf (on a grid) subject to |theta|^2 <= rho.
"""
import numpy as np, cvxpy as cp
from scipy.linalg import solve_continuous_are as care, solve_continuous_lyapunov as lyap
from scipy.signal import tf2ss

A = np.array([[1., 1], [0, 1]]); B = np.array([[0.], [1]]); C = np.array([[1., 0]])
q = 100.0
Q = q*np.ones((2, 2)); W = q*np.ones((2, 2))
Pi = care(A, B, Q + 1e-13*np.eye(2), np.eye(1)); Sig = care(A.T, C.T, W + 1e-13*np.eye(2), np.eye(1))
F = B.T@Pi; L = Sig@C.T
AF = A - B@F; AL = A - L@C
Jstar = np.trace(Q@Sig) + np.trace(Pi@L@L.T)

def resolvent(A0, s):
    return np.array([np.linalg.inv(si*np.eye(2) - A0) for si in s])

def factors(s):
    RF = resolvent(AF, s); RL = resolvent(AL, s)
    N = np.einsum('ij,wjk,kl->w', C, RF, B)                 # N = C (sI-A_F)^{-1} B
    X = np.einsum('ij,wjk,kl->w', F, RL, L)                 # X = F (sI-A_L)^{-1} L
    Mt = 1 - np.einsum('ij,wjk,kl->w', C, RL, L)            # Mt = I - C (sI-A_L)^{-1} L
    return N, X, Mt

# Takenaka-Malmquist basis: orthonormal in H2, real poles p_k
poles = np.logspace(-1.5, 2, 24); Nb = len(poles)
def laguerre(s):
    out = []; ap = np.ones_like(s)
    for p in poles:
        out.append(np.sqrt(2*p)/(s + p)*ap); ap = ap*(s - p)/(s + p)
    return np.array(out).T

w = np.logspace(-3, 4, 1500); s = 1j*w
N, X, Mt = factors(s); Phi = laguerre(s)
T0 = N*X; G = (N*Mt)[:, None]*Phi           # T = T0 + G theta

wd = np.logspace(-4, 5, 40000); sd = 1j*wd
Nd, Xd, Mtd = factors(sd); Phid = laguerre(sd)
def Tpeak(th): return np.abs(Nd*Xd + (Nd*Mtd)*(Phid@th)).max()

def theta_ss(th):
    # z_k' = -p_k z_k + u - 2 sum_{j<k} p_j z_j,  Theta = sum_k th_k sqrt(2 p_k) z_k
    At = -np.diag(poles) - 2*np.tril(np.ones((Nb, Nb)), -1)*poles[None, :]
    Bt = np.ones((Nb, 1)); Ct = (th*np.sqrt(2*poles)).reshape(1, -1)
    return At, Bt, Ct, np.zeros((1, 1))

def closed_loop(th, k=1.0):
    At, Bt, Ct, Dt = theta_ss(th)
    nt = At.shape[0]
    Ak = np.block([[AL - B@F, -B@Ct], [-Bt@C, At]]); Bk = np.vstack([L, Bt]); Ck = np.hstack([-F, -Ct])
    return np.block([[A, k*B@Ck], [Bk@C, Ak]]), Bk, Ck, nt

def cost(th):
    Acl, Bk, Ck, nt = closed_loop(th)
    if np.max(np.linalg.eigvals(Acl).real) > -1e-9: return np.inf
    Ws = np.sqrt(q/2)*np.ones((2, 2)); Qs = Ws
    Bw = np.block([[Ws, np.zeros((2, 1))], [np.zeros((2 + nt, 2)), Bk]])
    Cz = np.block([[Qs, np.zeros((2, 2 + nt))], [np.zeros((1, 2)), Ck]])
    return np.trace(Cz@lyap(Acl, -Bw@Bw.T)@Cz.T)

def gm(th):
    stab = lambda k: np.max(np.linalg.eigvals(closed_loop(th, k)[0]).real) < 0
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = (lo + hi)/2
        if stab(mid): hi = mid
        else: lo = mid
    kmin = hi; lo, hi = 1.0, 1e4
    if stab(hi): return kmin, np.inf
    for _ in range(60):
        mid = (lo + hi)/2
        if stab(mid): lo = mid
        else: hi = mid
    return kmin, lo

th = cp.Variable(Nb); t = cp.Variable()
rho = cp.Parameter(nonneg=True)
Tv = T0 + G@th
prob = cp.Problem(cp.Minimize(t), [cp.abs(Tv) <= t, cp.sum_squares(th) <= rho])

print(f"J* = {Jstar:.3f}, ||T0|| = {Tpeak(np.zeros(Nb)):.2f}, GM0 = {gm(np.zeros(Nb))}")
rows = [(0.0, 1.0, Tpeak(np.zeros(Nb)), *gm(np.zeros(Nb)))]
for frac in sorted(set(np.round(np.logspace(-3, np.log10(3), 22), 5)) | {0.01, 0.1, 0.2, 0.5, 1.0, 2.0}):
    rho.value = frac*Jstar
    try: prob.solve(solver=cp.CLARABEL)
    except cp.error.SolverError: prob.solve(solver=cp.SCS, eps=1e-7, max_iters=200000)
    v = th.value; Jc = cost(v); g = gm(v); Tp = Tpeak(v)
    print(f"rho/J*={frac:7.4f}: J/J* lyap={Jc/Jstar:.5f} formula={1+v@v/Jstar:.5f}  ||T||={Tp:.3f} (grid {prob.value:.3f})  GM=[{g[0]:.4f},{g[1]:.4f}]", flush=True)
    rows.append((frac, Jc/Jstar, Tp, *g))
np.save('code/doyle_pareto.npy', np.array(rows))

# ---- figure ----
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in ['regular','italic','bold','bolditalic']: fm.fontManager.addfont(f'/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrepagella-{f}.otf')
plt.rcParams.update({'font.family':'serif','font.serif':['TeX Gyre Pagella'],'mathtext.fontset':'custom','mathtext.rm':'TeX Gyre Pagella','mathtext.it':'TeX Gyre Pagella:italic','mathtext.bf':'TeX Gyre Pagella:bold','font.size':9,'axes.grid':True,'grid.alpha':0.4,'lines.linewidth':1.3,'legend.fontsize':8})
R = np.array(rows); x = R[:, 1]
fig, ax = plt.subplots(1, 2, figsize=(6.4, 2.6))
ax[0].semilogy(x, R[:, 2], 'o-', ms=3)
ax[0].axhline(1, color='k', ls=':', lw=1)
ax[0].set_xlabel(r'$J(K_\Theta)/J_\star$'); ax[0].set_ylabel(r'$\|T\|_\infty$')
ax[0].set_title('(a) cost versus robustness')
ax[1].plot(x, R[:, 3], 'o-', ms=3, label='exact gain margin')
ax[1].plot(x, R[:, 4], 'o-', ms=3, color='C0')
ax[1].plot(x, 1 - 1/R[:, 2], '--', color='C1', label=r'$1\pm 1/\|T\|_\infty$')
ax[1].plot(x, 1 + 1/R[:, 2], '--', color='C1')
ax[1].axhline(1, color='k', lw=0.6)
ax[1].set_xlabel(r'$J(K_\Theta)/J_\star$'); ax[1].set_ylabel('input gain $k$')
ax[1].set_title('(b) gain margin'); ax[1].legend(loc='lower left')
for a in ax: a.grid(True, which='both', alpha=0.3)
fig.tight_layout(); fig.savefig('figs/fig_doyle_pareto.pdf')
