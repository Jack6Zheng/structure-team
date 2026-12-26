"""Clean parametric bulkhead (arcs/fillets only), checked with the plate model.
Params: WR ring width, TH lobe half-angle (deg), RIN lobe inner radius, PH thick-rim half-angle (deg),
TT thin thickness, FR fillet radius, PADL/PADW slot pad size."""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import sys, os, json, math, numpy as np
sys.argv = ['x', '1.0', '1.0']
os.environ.setdefault('CASE', 'loop'); os.environ.setdefault('FILLET', '3')
import plate_wrap as T
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from shapely import contains_xy
R = 75.0; DG = math.radians(45); NB = 36; TMAX = 7.0; RF = 3.0
r_e = np.hypot(T.ec[:, 0], T.ec[:, 1]); ring_e = r_e >= R-6.0
bins = ((np.arctan2(T.ec[:, 1], T.ec[:, 0]) + np.pi)/(2*np.pi)*NB).astype(int) % NB
band = T.fillet_band(T.ec)
def sector(r0, r1, a0, a1, n=64):
    a = np.linspace(a0, a1, n)
    return Polygon(list(zip(r1*np.cos(a), r1*np.sin(a))) + list(zip(r0*np.cos(a[::-1]), r0*np.sin(a[::-1]))))
def stadium(c, tg, L, W):
    e = np.array(tg)*(L-W)/2; c = np.array(c)
    return LineString([tuple(c-e), tuple(c+e)]).buffer(W/2, 32)
def build(p):
    WR, TH, RIN, PH, FR, PADL, PADW = p['WR'], math.radians(p['TH']), p['RIN'], math.radians(p['PH']), p['FR'], p['PADL'], p['PADW']
    disk = Point(0, 0).buffer(R, 256)
    ring = disk.difference(Point(0, 0).buffer(R-WR, 256))
    lobes, pads, thick = [], [], []
    for s in (0, math.pi):
        a = DG + s
        c = (52*math.cos(a), 52*math.sin(a)); tg = (-math.sin(a), math.cos(a))
        pad = stadium(c, tg, PADL, PADW); pads.append(pad)
        lobes.append(unary_union([pad, sector(RIN, R, a-TH, a+TH)]))
        thick.append(unary_union([pad, sector(R-WR, R, a-PH, a+PH)]))
    bosses = [Point(x, y).buffer(7.0, 64) for x, y in [(-39, 49), (39, -49)]]
    body = unary_union([ring] + lobes + bosses)
    body = body.buffer(FR, 64).buffer(-FR, 64).intersection(disk)          # concave fillets R=FR everywhere
    RC = p.get('RC', 4.0)
    body = body.buffer(-RC, 64).buffer(RC, 64)                             # convex corners rounded R=RC
    if p.get('THICK') == 'conn':                                            # pad + rim sector + radial connector, exactly as drawn in CAD
        thick = []
        for s_ in (0, math.pi):
            a = DG + s_; c = (52*math.cos(a), 52*math.sin(a)); tg = (-math.sin(a), math.cos(a))
            TC = math.radians(p['TC'])
            thick += [stadium(c, tg, PADL, PADW), sector(R-WR, R, a-PH, a+PH), sector(52.0, R-WR+0.5, a-TC, a+TC)]
    if p.get('THICK') == 'lobe':
        thick = [l.buffer(FR, 64).buffer(-FR, 64) for l in lobes] + [sector(R-WR, R, DG+s-math.radians(p['PH']), DG+s+math.radians(p['PH'])) for s in (0, math.pi)]
    holes = unary_union([stadium((52*math.cos(DG+s), 52*math.sin(DG+s)), (-math.sin(DG+s), math.cos(DG+s)), 27, 6) for s in (0, math.pi)] +
                        [Point(x, y).buffer(4.0, 64) for x, y in [(-39, 49), (39, -49)]])
    body = body.difference(holes)
    thickz = unary_union(thick).buffer(p.get('TF', 4.0), 64).buffer(-p.get('TF', 4.0), 64).intersection(body)
    thin = body.difference(thickz)
    if not p.get('NOOPEN'): thin = thin.buffer(-2.0, 64).buffer(2.0, 64)   # 3 mm pocket: every inner corner >= R2 (3 mm cutter)
    thickz = body.difference(thin)
    return body, thickz, holes
def evaluate(p):
    body, thickz, holes = build(p)
    rb = contains_xy(body, T.ec[:, 0], T.ec[:, 1]).astype(float); rb[T.void] = 0
    te = np.where(contains_xy(thickz, T.ec[:, 0], T.ec[:, 1]), TMAX, p['TT'])
    tt = te.copy(); tt[band] = np.minimum(tt[band], TMAX - RF*(1-np.pi/4))
    T.te = tt; T.KEl = (T.KEb.ravel()[None, :]*tt[:, None]**3 + T.KEs.ravel()[None, :]*tt[:, None])
    vm = None; q = None
    for Fv in T.FS:
        u, K = T.solve(rb, Fv); v = T.stresses(u, rb); qq, tot = T.edge_load(u, K, nb=NB, Fv=Fv)
        vm = v if vm is None else np.maximum(vm, v); q = qq if q is None else np.maximum(q, qq)
    tau = max(q[b]/te[ring_e & (bins == b) & (rb > 0)].min() for b in range(NB) if (ring_e & (bins == b) & (rb > 0)).any())
    mass = (thickz.area*TMAX + (body.area - thickz.area)*p['TT'])*2.70e-3
    return dict(p, mass_g=round(mass, 1), vm_max=round(float(vm[rb > 0].max()), 1), vm_p995=round(float(np.percentile(vm[rb > 0], 99.5)), 1),
                tau=round(float(tau), 2), ok=bool(vm[rb > 0].max() <= 221 and tau <= 9.7)), (body, thickz, vm, rb)
if __name__ == '__main__':
    import itertools
    out = []
    grid = dict(WR=[6, 8], TH=[25, 35], RIN=[40, 46], PH=[35, 50], TT=[3, 4], FR=[8], PADL=[39], PADW=[18])
    keys = list(grid)
    for vals in itertools.product(*grid.values()):
        p = dict(zip(keys, vals)); r, _ = evaluate(p); out.append(r)
        print(json.dumps(r), flush=True)
    json.dump(out, open('param_sweep.json', 'w'))
