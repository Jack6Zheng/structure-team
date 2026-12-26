import sys, os, json, math
sys.path.insert(0, sys.argv[1]); os.chdir(sys.argv[1])
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager
for f in ("Microsoft JhengHei","Microsoft YaHei","SimHei"):
    if any(f in x.name for x in font_manager.fontManager.ttflist): plt.rcParams["font.family"]=f; break
plt.rcParams["axes.unicode_minus"]=False
out=sys.argv[2]
exec(open("surrogate.py",encoding="utf-8").read().split("def resid")[0])
p=json.load(open("surrogate_params.json"))
# Fig A planform
fig,ax=plt.subplots(figsize=(8,4.2))
def fin(cr,ct,h,sw,te_end,**k):
    x0=te_end-cr; xs=[x0,te_end,x0+sw+ct,x0+sw,x0]; ys=[0,0,h,h,0]; ax.plot([v*1000 for v in xs],[v*1000 for v in ys],**k)
fin(.30,.11,.15,.193,0.003,color="gray",ls="--",lw=1.5,label="二審 300/110/150，後掠 193")
fin(.20,.07,.115,.09,0.0,color="tab:green",lw=2.5,label="新 200/70/115，後掠 90")
ax.fill_between([-320,20],[-12,-12],[0,0],color="0.85"); ax.text(-150,-8,"發動機段箭身（翼根往內嵌入 12 mm）",ha="center",fontsize=9)
ax.axvline(0,color="k",lw=1); ax.text(3,140,"箭尾",fontsize=9)
ax.set_xlabel("沿箭身軸向 (mm，0 = 箭尾)"); ax.set_ylabel("翼展 (mm)"); ax.set_aspect("equal"); ax.legend(loc="upper left",fontsize=9); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(f"{out}/fig_planform.png",dpi=160); plt.close(fig)
# Fig B exhaustive scatter (26 plies, root>=200)
def vf(cr,ct,h,t):
    S=0.5*(cr+ct)*h; AR=h*h/S; return math.sqrt((AR+2)*(t/cr)**3/(AR**3*(ct/cr+1)))
V0=vf(.3,.11,.15,.00313); m_,s_,ok_=[],[],[]
for cr in np.arange(0.20,0.3001,0.01):
  for ct in np.arange(0.03,cr+1e-9,0.01):
    for h in np.arange(0.08,0.2001,0.01):
      for sw in np.arange(0,cr-ct+1e-9,0.02):
        cp,cg,mf=model(p,dict(cr=cr,ct=ct,h=h,sw=sw,t=.00313)); st=(cp-cg)/D
        m_.append(mf*1000); s_.append(st); ok_.append(vf(cr,ct,h,.00313)/V0>=1)
m_,s_,ok_=map(np.array,(m_,s_,ok_))
fig,ax=plt.subplots(figsize=(8,4.5))
ax.scatter(m_[~ok_],s_[~ok_],s=3,c="0.75",label="顫振相對裕度 < 1")
ax.scatter(m_[ok_],s_[ok_],s=3,c="tab:blue",label="顫振相對裕度 >= 1")
ax.axhspan(2.3,4.0,color="tab:green",alpha=.08); ax.axhline(2.0,color="r",ls="--",lw=1); ax.text(700,2.03,"規則 8.2.1.2 下限 2.0",color="r",fontsize=9,ha="right")
ax.plot(649,3.13,"ks",ms=8,label="二審尾翼 649 g、3.13"); ax.plot(338,2.30,"*",color="tab:green",ms=16,mec="k",label="採用 338 g、2.30")
ax.set_xlabel("4 片尾翼重量 (g)"); ax.set_ylabel("靜穩定度（倍箭徑，0.3 馬赫）"); ax.set_xlim(150,720); ax.set_ylim(0.5,5); ax.legend(fontsize=8,loc="lower right"); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(f"{out}/fig_exhaustive.png",dpi=160); plt.close(fig)
# Fig C layups
lay={"二審 [(0/45/90/-45)3/0]s":[0,45,90,-45]*3+[0],"採用 [(-45/45)3/03/90/0/902]s":[-45,45,-45,45,-45,45,0,0,0,90,0,90,90]}
col={0:"tab:red",45:"tab:blue",-45:"tab:cyan",90:"tab:orange"}
fig,axs=plt.subplots(1,2,figsize=(8,5),sharey=True)
for ax,(name,half) in zip(axs,lay.items()):
    full=half+half[::-1]
    for i,a in enumerate(full):
        ax.barh(i,1,color=col[a],edgecolor="k",lw=.3); ax.text(.5,i,f"{a}°",ha="center",va="center",fontsize=7)
    ax.set_title(name,fontsize=10); ax.set_xticks([]); ax.axhline(12.5,color="k",lw=1.5)
axs[0].set_yticks(range(26)); axs[0].set_yticklabels([f"{i+1}" for i in range(26)],fontsize=7); axs[0].set_ylabel("層號（1 = 一側外表面，粗線 = 對稱中面）")
fig.tight_layout(); fig.savefig(f"{out}/fig_layup.png",dpi=160); plt.close(fig)
print("figs ok")
