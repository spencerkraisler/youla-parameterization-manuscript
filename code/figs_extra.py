"""Extra figures: hidden instability (Ch. 3), cost parabola (Ch. 9),
and the input-sensitivity factors for Doyle's example (Ch. 10).
Run from the repository root: python code/figs_extra.py"""
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from scipy import signal
from scipy.linalg import solve_continuous_are as care, solve_continuous_lyapunov as lyap

for f in ['regular', 'italic', 'bold', 'bolditalic']:
    fm.fontManager.addfont(f'/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrepagella-{f}.otf')
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['TeX Gyre Pagella'], 'mathtext.fontset': 'custom',
                     'mathtext.rm': 'TeX Gyre Pagella', 'mathtext.it': 'TeX Gyre Pagella:italic',
                     'mathtext.bf': 'TeX Gyre Pagella:bold', 'font.size': 9, 'axes.grid': True,
                     'grid.alpha': 0.4, 'lines.linewidth': 1.3, 'legend.fontsize': 8})

# ---------- Ch. 3: hidden instability. P = 1/(s-1), K = (s-1)/(s+1) ----------
t = np.linspace(0, 6, 600)
_, y_r = signal.step(signal.lti([1], [1, 2]), T=t)                       # T = 1/(s+2)
_, y_d = signal.step(signal.lti([0.01, 0.01], np.polymul([1, -1], [1, 2])), T=t)  # PS = (s+1)/((s-1)(s+2)), d = 0.01
fig, ax = plt.subplots(1, 2, figsize=(6.4, 2.3))
ax[0].plot(t, y_r); ax[0].set_title(r'unit step in $\mathbf{r}$')
ax[1].plot(t, y_d, color='C3'); ax[1].set_title(r'step of size $0.01$ in $\mathbf{d}$')
for a in ax: a.set_xlabel('$t$ (s)'); a.set_ylabel(r'$\mathbf{y}(t)$')
fig.tight_layout(); fig.savefig('figs/fig_hidden.pdf')

# ---------- Doyle's example, q = 100 ----------
A = np.array([[1., 1], [0, 1]]); B = np.array([[0.], [1]]); C = np.array([[1., 0]])
q = 100.0; Q = q*np.ones((2, 2)); W = Q
Pi = care(A, B, Q + 1e-13*np.eye(2), np.eye(1)); Sig = care(A.T, C.T, W + 1e-13*np.eye(2), np.eye(1))
F = B.T@Pi; L = Sig@C.T; AF = A - B@F; AL = A - L@C
tQS = np.trace(Q@Sig); tPL = np.trace(Pi@L@L.T); Jstar = tQS + tPL

def tf(Cm, Am, Bm, s, D=0.0):
    return np.array([(Cm@np.linalg.solve(si*np.eye(Am.shape[0]) - Am, Bm))[0, 0] + D for si in s])

# ---------- Ch. 9: cost parabola. Theta_1 = c/(s+1) ----------
c = np.sqrt(Jstar)                          # ||Theta_1||_2^2 = c^2/2 = J*/2
def cost(eps):
    th = eps*c                              # Theta = th/(s+1): realization (-1, 1, th, 0)
    Ak = np.block([[AL - B@F, -B*th], [-C, -np.ones((1, 1))]]); Bk = np.vstack([L, [[1.]]])
    Ck = np.hstack([-F, -th*np.ones((1, 1))])
    Acl = np.block([[A, B@Ck], [Bk@C, Ak]])
    Ws = np.sqrt(q/2)*np.ones((2, 2))
    Bw = np.block([[Ws, np.zeros((2, 1))], [np.zeros((3, 2)), Bk]])
    Cz = np.block([[Ws, np.zeros((2, 3))], [np.zeros((1, 2)), Ck]])
    return np.trace(Cz@lyap(Acl, -Bw@Bw.T)@Cz.T)
eps_f = np.linspace(-1, 1, 201); eps_p = np.linspace(-1, 1, 9)
Jp = np.array([cost(e) for e in eps_p])
print('max |lyap - formula| / J* =', np.max(np.abs(Jp - (Jstar + eps_p**2*c**2/2)))/Jstar)
fig, ax = plt.subplots(figsize=(6.4, 2.6))
ax.plot(eps_f, (Jstar + eps_f**2*c**2/2)/Jstar, label=r'$J_\star+\epsilon^2\|\Theta_1\|_2^2$')
ax.plot(eps_p, Jp/Jstar, 'o', ms=4, color='C3', label='closed-loop Lyapunov computation')
ax.axhline(1, color='k', ls='--', lw=1); ax.axhline(tQS/Jstar, color='k', ls=':', lw=1)
ax.text(-0.98, 0.97, r'$J_\star=\mathrm{tr}(Q\Sigma)+\mathrm{tr}(\Pi LVL^{\mathsf{T}})$', va='top')
ax.text(-0.98, tQS/Jstar + 0.02, r'$\mathrm{tr}(Q\Sigma)$', va='bottom')
ax.set_ylim(0, 1.6); ax.set_xlabel(r'$\epsilon$'); ax.set_ylabel(r'$J(K_{\epsilon\Theta_1})/J_\star$')
ax.legend(loc='lower right')
fig.tight_layout(); fig.savefig('figs/fig_cost_parabola.pdf')

# ---------- Ch. 10: |M|, |Y|, |S_i| ----------
wb = np.logspace(-3, 3, 2000); s = 1j*wb
M = 1 - tf(F, AF, B, s); Y = 1 + tf(F, AL, B, s)
fig, ax = plt.subplots(figsize=(6.4, 2.6))
ax.loglog(wb, abs(M), label=r'$|M(j\omega)|$ (LQR sensitivity)')
ax.loglog(wb, abs(Y), label=r'$|Y(j\omega)|$ (observer factor)')
ax.loglog(wb, abs(M*Y), 'k--', label=r'$|S_{\mathrm{i}}(j\omega)|=|M(j\omega)Y(j\omega)|$')
ax.axhline(1, color='0.5', lw=0.8)
ax.set_xlabel(r'$\omega$ (rad/s)'); ax.legend(loc='upper right'); ax.grid(True, which='both', alpha=0.3)
fig.tight_layout(); fig.savefig('figs/fig_sens_factors.pdf')
print('max|M| =', abs(M).max(), ' max|Y| =', abs(Y).max())
