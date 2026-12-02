import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
for f in ['regular','italic','bold','bolditalic']: fm.fontManager.addfont(f'/usr/share/texmf/fonts/opentype/public/tex-gyre/texgyrepagella-{f}.otf')
plt.rcParams.update({'font.family':'serif','font.serif':['TeX Gyre Pagella'],'mathtext.fontset':'custom','mathtext.rm':'TeX Gyre Pagella','mathtext.it':'TeX Gyre Pagella:italic','mathtext.bf':'TeX Gyre Pagella:bold','font.size':9,
                     'axes.grid':True,'grid.alpha':0.4,'lines.linewidth':1.3,'legend.fontsize':8})
w=np.logspace(-2,3,3000); s=1j*w; FIG='/home/claude/youla/figs/'
# ---- Fig 4.1: stable plant, IMC parameter
P=(2-s)/((s+1)*(s+3))
fig,ax=plt.subplots(1,2,figsize=(6.3,2.5))
for lam,ls in [(0.1,'-'),(0.5,'--'),(2.0,':')]:
    Th=(s+1)*(s+3)/((s+2)*(lam*s+1)); T=P*Th; Sx=1-T
    ax[0].loglog(w,np.abs(T),'k'+ls,label=rf'$\lambda={lam}$'); ax[0].loglog(w,np.abs(Sx),ls,color='tab:blue')
    ax[1].loglog(w,1/np.abs(Th),'k'+ls,label=rf'$\lambda={lam}$')
ax[0].set_title(r'$|T(j\omega)|$ (black), $|S(j\omega)|$ (blue)'); ax[1].set_title(r'$1/|\Theta(j\omega)|$')
for a in ax: a.set_xlabel(r'$\omega$ (rad/s)'); a.grid(True,which='both',alpha=0.3)
ax[1].legend(loc='lower left'); fig.tight_layout(); fig.savefig(FIG+'fig_stable_plant.pdf')
# ---- Fig 6.1: gang of four for the running SISO plant
Pn=(2-s)/(s+1)**2; Md=(s-1)/(s+1); X=4.0; Y=(s+7)/(s+1)
a,b,c,d,e=72.31,-957.94,1358.76,-2555.38,36.68
designs=[(0*s,r'$\Theta=0$','-'),(6/(s+1),r'$\Theta=6/(s+1)$','--'),(a+b/(s+c)+d/(s+e),r'$\Theta=\Theta_\star$',':')]
fig,ax=plt.subplots(2,2,figsize=(6.3,4.4),sharex=True)
names=[r'$|S|$',r'$|T|$',r'$|PS|$',r'$|KS|$']
for th,lab,ls in designs:
    maps=[Md*(Y-Pn*th), Pn*(X+Md*th), Pn*(Y-Pn*th), Md*(X+Md*th)]
    for k,Gm in enumerate(maps): ax.flat[k].loglog(w,np.abs(Gm),'k'+ls,label=lab)
    print(lab,'peak |S| =',np.abs(maps[0]).max(),' peak |T| =',np.abs(maps[1]).max())
ax.flat[0].axhline(3,color='tab:red',lw=0.9); ax.flat[0].text(1.5e-2,3.4,r'bound $3$',color='tab:red')
for k,a_ in enumerate(ax.flat): a_.set_title(names[k]); a_.grid(True,which='both',alpha=0.3)
for a_ in ax[1]: a_.set_xlabel(r'$\omega$ (rad/s)')
ax.flat[1].legend(loc='lower left'); fig.tight_layout(); fig.savefig(FIG+'fig_gang_siso.pdf')
