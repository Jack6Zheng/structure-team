"""Fully-stressed thickness design on a fixed cut-out layout, then quantise to 1 mm CNC steps.
Plate model as plate_wrap.py (CASE=loop). Rim band thickness per angle set by glue shear."""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import sys, os, json, numpy as np
src = sys.argv[1]; SIG_T = float(os.environ.get('SIGT', 195)); TAU_T = float(os.environ.get('TAUT', 9.0))
TMIN = float(os.environ.get('TMIN', 3.0)); TMAX = 7.0; RF = float(os.environ.get('FILLET', 3.0))
SIG_OK, TAU_OK = 221.0, 9.7
sys.argv = ['x', '1.0', '1.0']
import plate_wrap as T
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import contains_xy
from scipy import ndimage
d = json.load(open(src))
disk = Point(0, 0).buffer(T.R, 256)
voids = unary_union([Polygon(h) for h in d['holes']] + [Polygon(s) for s in d['slots']] +
                    [Point(x, y).buffer(4.0, 64) for x, y in [(-39, 49), (39, -49)]])
mat = disk.difference(voids)
rb = contains_xy(mat, T.ec[:, 0], T.ec[:, 1]).astype(float)
rb[T.void] = 0
r_e = np.hypot(T.ec[:, 0], T.ec[:, 1]); ring = r_e >= T.R - 6.0
th_e = np.arctan2(T.ec[:, 1], T.ec[:, 0])
rims = np.zeros(T.ne, bool)
for c, tg in T.SLOTS:
    rims |= T.slot_mask(T.ec, c, tg, T.SL + 2*T.MARG, T.SW + 2*T.MARG)
rims &= ~T.void
band = T.fillet_band(T.ec) if RF > 0 else np.zeros(T.ne, bool)
NB = 36
def set_te(te):
    tt = te.copy(); tt[band] = np.minimum(tt[band], TMAX - RF*(1-np.pi/4))
    T.te = tt
    T.KEl = (T.KEb.ravel()[None, :]*tt[:, None]**3 + T.KEs.ravel()[None, :]*tt[:, None])
def analyse(te):
    set_te(te); vm = None; qmax = None
    for Fv in T.FS:
        u, K = T.solve(rb, Fv); v = T.stresses(u, rb); q, tot = T.edge_load(u, K, nb=NB, Fv=Fv)
        vm = v if vm is None else np.maximum(vm, v); qmax = q if qmax is None else np.maximum(qmax, q)
    return vm, qmax
bins = ((th_e + np.pi)/(2*np.pi)*NB).astype(int) % NB
te = np.full(T.ne, TMAX)
for it in range(25):
    vm, q = analyse(te)
    new = te*np.clip(vm/SIG_T, 0.05, 4)**0.5
    new = np.clip(0.5*te + 0.5*new, TMIN, TMAX)
    glue_need = np.clip(q/TAU_T, TMIN, TMAX)                         # per angular bin
    rim_need = glue_need[bins]
    new[ring] = np.maximum(new[ring], rim_need[ring])
    # one thickness across the 6 mm rim band at each angle (machined as a rim step, not islands)
    for b in range(NB):
        m = ring & (bins == b) & (rb > 0)
        if m.any(): new[m] = new[m].max()
    new[rims] = TMAX
    if T.SYM:
        for mp in T.SYMMAPS:
            ok = mp >= 0; new[ok] = np.maximum(new[ok], new[mp[ok]])
    ch = np.abs(new - te)[rb > 0].max(); te = new
    if it % 5 == 0: print(f'it {it} max vm {vm[rb>0].max():.0f} tau {q.max()/te[ring&(rb>0)].min():.2f} change {ch:.2f}', flush=True)
    if ch < 0.02: break
# quantise: ceil to 1 mm, then grow thick regions by 3 mm (machinable steps, conservative)
n = int(round(2*T.R/T.h)); ix = np.round((T.ec[:, 0]+T.R-T.h/2)/T.h).astype(int); iy = np.round((T.ec[:, 1]+T.R-T.h/2)/T.h).astype(int)
g = np.zeros((n, n)); g[ix, iy] = np.where(rb > 0, np.ceil(te - 1e-6), 0)
k = int(os.environ.get('GROW', 3)); fp = (np.add.outer(np.arange(-k, k+1)**2, np.arange(-k, k+1)**2) <= k*k)
g = ndimage.grey_dilation(g, footprint=fp)
tq = np.clip(g[ix, iy], TMIN, TMAX); tq[rims] = TMAX
if T.SYM:
    for mp in T.SYMMAPS:
        ok = mp >= 0; tq[ok] = np.maximum(tq[ok], tq[mp[ok]])
vm, q = analyse(tq)
mass = (rb*tq).sum()*T.h**2*2.70e-3 - (band.astype(float)*rb*RF**2*(1-np.pi/4)/RF).sum()*T.h**2*2.70e-3*0
tau = max((q[b]/tq[ring & (bins == b) & (rb > 0)].min()) for b in range(NB) if (ring & (bins == b) & (rb > 0)).any())
levels = {int(L): round(float(((tq == L) & (rb > 0)).sum()*T.h**2)) for L in np.unique(tq[rb > 0])}
res = dict(src=src, SIGT=SIG_T, TAUT=TAU_T, TMIN=TMIN, GROW=k, mass_g=round(mass, 1), vm_max=round(float(vm[rb > 0].max()), 1),
           vm_p995=round(float(np.percentile(vm[rb > 0], 99.5)), 1), glue_tau_max=round(float(tau), 2), area_by_level_mm2=levels,
           ok=bool(vm[rb > 0].max() <= SIG_OK and tau <= TAU_OK))
print(json.dumps(res))
tag = os.environ.get('OUT', 'fsd')
np.savez(f'{tag}.npz', tq=tq, rb=rb, ec=T.ec)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['font.family'] = ['Microsoft JhengHei', 'sans-serif']
fig, ax = plt.subplots(1, 2, figsize=(12, 5.2))
m = rb > 0
s0 = ax[0].scatter(T.ec[m, 0], T.ec[m, 1], c=tq[m], s=1.2, cmap='viridis', vmin=TMIN, vmax=TMAX, marker='s')
plt.colorbar(s0, ax=ax[0], label='厚度 mm'); ax[0].set_aspect('equal'); ax[0].set_title(f'厚度分布（1 mm 一階）  {res["mass_g"]} g')
s1 = ax[1].scatter(T.ec[m, 0], T.ec[m, 1], c=vm[m], s=1.2, cmap='turbo', vmax=220, marker='s')
plt.colorbar(s1, ax=ax[1], label='von Mises MPa'); ax[1].set_aspect('equal')
ax[1].set_title(f'應力 最大 {res["vm_max"]} MPa、膠層 {res["glue_tau_max"]} MPa')
fig.tight_layout(); fig.savefig(f'{tag}.png', dpi=95)
