"""Turn a quantised thickness map into nested 2.5D pocket polygons (top side, 1 mm per step),
enforce a 3 mm cutter, re-analyse with the plate model, and write pockets for Fusion."""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import sys, os, json, numpy as np
fsd_npz, cut_json, out = sys.argv[1], sys.argv[2], sys.argv[3]
RF = float(os.environ.get('FILLET', 3.0)); TMAX = 7.0; RT = 1.6; NB = 36
sys.argv = ['x', '1.0', '1.0']
import plate_wrap as T
from shapely.geometry import Polygon, Point, MultiPolygon
from shapely.ops import unary_union
from shapely import contains_xy
from scipy import ndimage
from skimage import measure
d = json.load(open(cut_json))
disk = Point(0, 0).buffer(T.R, 256)
voids = unary_union([Polygon(h) for h in d['holes']] + [Polygon(s) for s in d['slots']] +
                    [Point(x, y).buffer(4.0, 64) for x, y in [(-39, 49), (39, -49)]])
mat = disk.difference(voids)
rb = contains_xy(mat, T.ec[:, 0], T.ec[:, 1]).astype(float); rb[T.void] = 0
rimpoly = unary_union([T_ for T_ in []])
import math
def stadium(c, tg, L, W):
    from shapely.geometry import LineString
    e = np.array(tg)*(L-W)/2; c = np.array(c)
    return LineString([tuple(c-e), tuple(c+e)]).buffer(W/2, 32)
rimpoly = unary_union([stadium(c, tg, T.SL+2*T.MARG, T.SW+2*T.MARG) for c, tg in T.SLOTS])
band = T.fillet_band(T.ec)
r_e = np.hypot(T.ec[:, 0], T.ec[:, 1]); ring = r_e >= T.R-6.0
bins = ((np.arctan2(T.ec[:, 1], T.ec[:, 0]) + np.pi)/(2*np.pi)*NB).astype(int) % NB
tq = np.load(fsd_npz)['tq']
n = int(round(2*T.R/T.h)); ix = np.round((T.ec[:, 0]+T.R-T.h/2)/T.h).astype(int); iy = np.round((T.ec[:, 1]+T.R-T.h/2)/T.h).astype(int)
xs = np.linspace(-T.R+T.h/2, T.R-T.h/2, n)
def mask_to_poly(mask):
    g = np.zeros((n, n)); g[ix, iy] = mask.astype(float)
    g = ndimage.zoom(ndimage.gaussian_filter(g, 0.6), 4, order=1)
    xx = np.linspace(xs[0], xs[-1], g.shape[0])
    polys = []
    for c in measure.find_contours(np.pad(g, 1), 0.5):
        c = c - 1
        pts = np.c_[np.interp(c[:, 0], np.arange(len(xx)), xx), np.interp(c[:, 1], np.arange(len(xx)), xx)]
        if len(pts) > 3: polys.append(Polygon(pts).buffer(0))
    # even-odd fill: contours of holes inside regions toggle
    region = None
    for p in sorted(polys, key=lambda p: -p.area):
        region = p if region is None else region.symmetric_difference(p)
    return region if region is not None else Polygon()
pockets = {}; prev = mat.difference(rimpoly)
for L in (6, 5, 4, 3):                       # pocket down to thickness L (depth 7-L), nested
    m = (tq <= L) & (rb > 0)
    pk = mask_to_poly(m).intersection(prev)
    pk = pk.buffer(-RT, 32).buffer(RT, 32)                       # every inner corner reachable by the 3 mm cutter
    pk = pk.intersection(prev)
    parts = [q for q in getattr(pk, 'geoms', [pk]) if q.area >= 25 and q.geom_type == 'Polygon']
    pk = unary_union(parts) if parts else Polygon()
    pockets[L] = pk; prev = pk
# re-rasterise the machined thickness and analyse
te = np.full(T.ne, TMAX)
for L, pk in pockets.items():
    if not pk.is_empty: te[contains_xy(pk, T.ec[:, 0], T.ec[:, 1]) & (rb > 0)] = np.minimum(te[contains_xy(pk, T.ec[:, 0], T.ec[:, 1]) & (rb > 0)], L)
tt = te.copy(); tt[band] = np.minimum(tt[band], TMAX - RF*(1-np.pi/4))
T.te = tt; T.KEl = (T.KEb.ravel()[None, :]*tt[:, None]**3 + T.KEs.ravel()[None, :]*tt[:, None])
vm = None; q = None
for Fv in T.FS:
    u, K = T.solve(rb, Fv); v = T.stresses(u, rb); qq, tot = T.edge_load(u, K, nb=NB, Fv=Fv)
    vm = v if vm is None else np.maximum(vm, v); q = qq if q is None else np.maximum(q, qq)
tau = max(q[b]/te[ring & (bins == b) & (rb > 0)].min() for b in range(NB) if (ring & (bins == b) & (rb > 0)).any())
area_mat = mat.area
vol = TMAX*area_mat - sum(pk.area for pk in pockets.values())          # each nested pocket removes 1 mm
mass = vol*2.70e-3
res = dict(mass_g=round(mass, 1), vm_max=round(float(vm[rb > 0].max()), 1), vm_p995=round(float(np.percentile(vm[rb > 0], 99.5)), 1),
           glue_tau_max=round(float(tau), 2), pocket_area_mm2={L: round(pk.area) for L, pk in pockets.items()},
           ok=bool(vm[rb > 0].max() <= 221 and tau <= 9.7))
print(json.dumps(res))
def rings(p):
    out = []
    for g in getattr(p, 'geoms', [p]):
        if g.is_empty: continue
        g = g.simplify(0.05, preserve_topology=True)
        out.append(dict(ext=[[round(x, 3), round(y, 3)] for x, y in list(g.exterior.coords)[:-1]],
                        holes=[[[round(x, 3), round(y, 3)] for x, y in list(h.coords)[:-1]] for h in g.interiors], area=round(g.area, 2)))
    return out
json.dump(dict(result=res, pockets={str(L): rings(pk) for L, pk in pockets.items()}), open(out, 'w'))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['font.family'] = ['Microsoft JhengHei', 'sans-serif']
fig, ax = plt.subplots(1, 2, figsize=(12, 5.2))
cols = {7: '#3b528b', 6: '#21918c', 5: '#5ec962', 4: '#b5de2b', 3: '#fde725'}
def fillpoly(a, g, color):
    from matplotlib.path import Path; from matplotlib.patches import PathPatch
    verts, codes = [], []
    for ringc in [g.exterior] + list(g.interiors):
        xy = np.asarray(ringc.coords); verts += xy.tolist(); codes += [Path.MOVETO] + [Path.LINETO]*(len(xy)-2) + [Path.CLOSEPOLY]
    a.add_patch(PathPatch(Path(verts, codes), fc=color, ec='k', lw=0.3))
for g in getattr(mat, 'geoms', [mat]): fillpoly(ax[0], g, cols[7])
for L in (6, 5, 4, 3):
    pk = pockets[L]
    for g in getattr(pk, 'geoms', [pk]):
        if not g.is_empty: fillpoly(ax[0], g, cols[L])
ax[0].set_xlim(-80, 80); ax[0].set_ylim(-80, 80)
for L, c in cols.items(): ax[0].plot([], [], 's', color=c, label=f'{L} mm')
ax[0].legend(loc='upper right', fontsize=8); ax[0].set_aspect('equal'); ax[0].set_title(f'2.5D 階梯口袋（正面銑）  {res["mass_g"]} g')
m = rb > 0
s1 = ax[1].scatter(T.ec[m, 0], T.ec[m, 1], c=vm[m], s=1.2, cmap='turbo', vmax=220, marker='s')
plt.colorbar(s1, ax=ax[1], label='von Mises MPa'); ax[1].set_aspect('equal')
ax[1].set_title(f'應力 最大 {res["vm_max"]} MPa、膠層 {res["glue_tau_max"]} MPa')
fig.tight_layout(); fig.savefig(out.replace('.json', '.png'), dpi=95)
