import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
"""Turn a SIMP density field into CNC-able 2.5D cut-outs (shapely), check with plate FE,
and write the hole outlines (mm) to JSON for drawing in Fusion."""
import sys, json, numpy as np
tag = sys.argv[1]; RC = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
sys.argv = ['x', '1.0', '1.0']
import plate_wrap as T
from scipy import ndimage
from skimage import measure
from shapely.geometry import Polygon, Point, MultiPolygon
from shapely.ops import unary_union
from shapely import vectorized
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

h = T.h; n = int(round(2*T.R/h)); RT = 1.6          # cutter radius (3 mm tool + margin)
ix = np.round((T.ec[:, 0]+T.R-h/2)/h).astype(int); iy = np.round((T.ec[:, 1]+T.R-h/2)/h).astype(int)
rho = np.load(f'res_vf{tag}.npz')['rho']
g = np.zeros((n, n)); g[ix, iy] = rho
g = ndimage.zoom(ndimage.gaussian_filter(g, 0.7), 4, order=1)     # smooth + upsample
xs = np.linspace(-T.R+h/2, T.R-h/2, g.shape[0])
cs = measure.find_contours(g, 0.5)
polys = []
for c in cs:
    if len(c) < 8: continue
    pts = np.c_[np.interp(c[:, 0], np.arange(len(xs)), xs), np.interp(c[:, 1], np.arange(len(xs)), xs)]
    p = Polygon(pts).buffer(0)
    if p.area > 4: polys.append(p)
disk = Point(0, 0).buffer(T.R, 256)
# void regions = closed contours of low density lying inside the disk
voids = []
for p in polys:
    c = p.representative_point()
    xi = np.argmin(abs(xs-c.x)); yi = np.argmin(abs(xs-c.y))
    if g[xi, yi] < 0.5: voids.append(p)
void = unary_union(voids).intersection(disk)
from shapely.geometry import LineString
from shapely import affinity
def stadium(c, nv, L, W): 
    e = np.array(nv)*(L-W)/2; return LineString([tuple(np.array(c)-e), tuple(np.array(c)+e)]).buffer(W/2, 32)
SLOTP = [stadium(c, nv, T.SL, T.SW) for c, nv in T.SLOTS]
def brpoly(k, grow):
    p, q, d, nv = T.BR[k]; Lb = np.linalg.norm(q-p)
    pts = [p+d*(T.SW/2-grow)+nv*(T.SL/2+grow), p+d*(Lb-T.SW/2+grow)+nv*(T.SL/2+grow),
           p+d*(Lb-T.SW/2+grow)-nv*(T.SL/2+grow), p+d*(T.SW/2-grow)-nv*(T.SL/2+grow)]
    return Polygon([tuple(x) for x in pts])
keep = unary_union([Point(0, 0).buffer(T.R, 256).difference(Point(0, 0).buffer(T.R-6.0, 256))] +
                   [stadium(c, nv, T.SL+2*T.MARG, T.SW+2*T.MARG) for c, nv in T.SLOTS] +
                   [brpoly(k, T.MARG) for k in range(len(T.BR))] + [Point(x, y).buffer(7.0, 64) for x, y in T.WIRES])
void = void.buffer(RC, 32).buffer(-RC, 32)             # drop material slivers thinner than 2*RC
void = void.difference(keep.buffer(0.01))
void = void.buffer(-RT, 32).buffer(RT, 32)             # every void corner reachable by the cutter
import os
OFF=float(os.environ.get('OFF',0))
if OFF: void = void.buffer(-OFF, 32).buffer(-RT,32).buffer(RT,32)
void = MultiPolygon([q for q in getattr(void, 'geoms', [void]) if q.area > 15])
mat = disk.difference(void).difference(unary_union(SLOTP))
# rasterise for FE check
rb = vectorized.contains(mat, T.ec[:, 0], T.ec[:, 1]).astype(float)
rb[T.void] = 0; rb[T.solid] = 1
vm = None; q = None
for Fv in T.FS:
    u, K = T.solve(rb, Fv); v = T.stresses(u, rb); qq, tot = T.edge_load(u, K, nb=36, Fv=Fv)
    vm = v if vm is None else np.maximum(vm, v); q = qq if q is None else np.maximum(q, qq)
area_true = mat.area - sum(np.pi*16 for _ in T.WIRES)
keep_mat = mat.intersection(keep); web_mat = mat.difference(keep)
mass_true = (keep_mat.area - sum(np.pi*16 for _ in T.WIRES))*T.t*2.70e-3 + web_mat.area*T.TWEB*2.70e-3
res = dict(tag=tag, RC=RC, OFF=OFF, n_cutouts=len(void.geoms), mass_g=round(mass_true, 1), t=T.t, tweb=T.TWEB,
           max_w_mm=round(float(-u[0::3].min()), 3), vm_max=round(float(vm[rb > 0].max()), 1),
           vm_p995=round(float(np.percentile(vm[rb > 0], 99.5)), 1),
           glue_q_max=round(float(q.max()), 1), glue_tau_max_MPa=round(float(q.max()/T.t), 2))
print(json.dumps(res))
holes = [[[round(x, 3), round(y, 3)] for x, y in list(p.exterior.coords)[:-1]] for p in void.geoms]
slots = [[[round(x, 3), round(y, 3)] for x, y in list(p.exterior.coords)[:-1]] for p in SLOTP]
keep_out = [[[round(x, 3), round(y, 3)] for x, y in list(p.exterior.coords)[:-1]] for p in getattr(web_mat, 'geoms', [web_mat])] if not web_mat.is_empty else []
json.dump(dict(result=res, holes=holes, slots=slots, web_pockets=keep_out, t_mm=T.t, tweb_mm=T.TWEB), open(f'cutouts_vf{tag}_o{OFF}.json', 'w'))
fig, ax = plt.subplots(1, 2, figsize=(11, 5))
for p in void.geoms: ax[0].fill(*p.exterior.xy, color='white', ec='k', lw=0.5)
ax[0].add_patch(plt.Circle((0, 0), 75, color='0.6', zorder=-1)); ax[0].set_xlim(-80, 80); ax[0].set_ylim(-80, 80)
for sp_ in SLOTP: ax[0].fill(*sp_.exterior.xy, color='white', ec='r', lw=0.5)
for x, y in T.WIRES: ax[0].add_patch(plt.Circle((x, y), 4, color='white'))
ax[0].set_aspect('equal'); ax[0].set_title(f'VF {tag}: {res["mass_g"]} g, {res["n_cutouts"]} cut-outs')
sc = ax[1].scatter(T.ec[rb > 0, 0], T.ec[rb > 0, 1], c=vm[rb > 0], s=1, cmap='turbo', vmax=200)
plt.colorbar(sc, ax=ax[1], label='von Mises MPa'); ax[1].set_aspect('equal')
ax[1].set_title(f'max {res["vm_max"]} / p99.5 {res["vm_p995"]} MPa, glue tau {res["glue_tau_max_MPa"]} MPa')
fig.savefig(f'geom_vf{tag}_o{OFF}.png', dpi=90)
