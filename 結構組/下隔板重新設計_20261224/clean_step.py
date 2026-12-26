"""撰寫：◆CC 2026-12-25。把候選設計重做成真圓弧的 STEP（原 STEP 是小平面拼成）。先把外形多邊形還原成直線與圓弧，再擠出、合併、倒角。
用法：uv run --no-project --with gmsh,numpy,shapely,scipy python clean_step.py <輸出.step> [板底 z mm，Fusion 組合檔用 13.1]"""
import sys, os, math, types, importlib.util, numpy as np
sys.modules["pypardiso"] = types.SimpleNamespace(spsolve=None)      # 只畫圖，不求解
here = os.path.dirname(os.path.abspath(sys.argv[0])); sp_ = importlib.util.spec_from_file_location('s2', os.path.join(here, 'sweep2.py')); sys.argv[0] = os.path.join(here, 'sweep2.py'); S2 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(S2); P = S2.P
import shapely, gmsh
from shapely.geometry import Polygon, Point
hs, up = P.make(S2.zones(H=14., BW=10., HA=14., PH=50., HR=4., WR=3., A=40., SW=5., HF=0., CW=6., PW=18.), 5.)
def circ(a, b, c):
    A = np.array([b-a, c-a])*2; r = np.array([b@b-a@a, c@c-a@a]); 
    if abs(np.linalg.det(A)) < 1e-9: return None
    o = np.linalg.solve(A, r); return o, np.linalg.norm(a-o)
def segs(ring, tol=.004):
    p = np.array(shapely.remove_repeated_points(ring, .02).coords)[:-1]; n = len(p); L = np.linalg.norm(np.roll(p, -1, 0)-p, axis=1); k = int(np.argmax(L)); p = np.roll(p, -(k+1), 0); p = np.vstack([p, p[0]]); out = []; i = 0
    while i < n:
        j = i+1; best = None
        if i+3 <= n:
            e = i+3
            while e <= n:
                f = circ(p[i], p[(i+e)//2], p[e])
                if not f or f[1] > 90 or abs(np.linalg.norm(p[i:e+1]-f[0], axis=1)-f[1]).max() > tol or np.linalg.norm(np.diff(p[i:e+1], axis=0), axis=1).max() > max(.6*f[1], .3) or (e-i > 3 and np.linalg.norm(np.diff(p[i:e+1], axis=0), axis=1).max() > 12*np.median(np.linalg.norm(np.diff(p[i:e+1], axis=0), axis=1))): break
                best = (e, f); e += 1
        if best: j = best[0]; out.append(('A', p[i], p[(i+j)//2], p[j], best[1][1]))
        else: out.append(('L', p[i], p[j]))
        i = j
    return out
gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ; nA = nL = 0
def loop(ring):
    global nA, nL
    S = segs(ring); pt = [o.addPoint(*s[1], 0) for s in S]; c = []
    for i, s in enumerate(S):
        a, b = pt[i], pt[(i+1) % len(S)]
        if s[0] == 'A': m = o.addPoint(*s[2], 0); c.append(o.addCircleArc(a, m, b, center=False)); nA += 1
        else: c.append(o.addLine(a, b)); nL += 1
    return o.addCurveLoop(c)
def ext(pg, h):
    R = [pg.exterior]+[i for i in pg.interiors if Polygon(i).area > 5]; return [v for v in o.extrude([(2, o.addPlaneSurface([loop(r) for r in R]))], 0, 0, h) if v[0] == 3]
V = []
for h in hs:
    for g in P.geoms(up[h]): V += ext(g, h)
s, _ = o.fuse(V[:1], V[1:]) if len(V) > 1 else (V, 0)
s, _ = o.intersect(s, [(3, o.addCylinder(0, 0, -1, 0, 0, 30, P.R))]); cut = [(3, o.addCylinder(*w, -1, 0, 0, 30, 4)) for w in P.WIRE]
for c in P.C:
    a = math.degrees(math.atan2(P.TG[1], P.TG[0])); b = o.addBox(-10.5, -3, -1, 21, 6, 30); q = [(3, b), (3, o.addCylinder(-10.5, 0, -1, 0, 0, 30, 3)), (3, o.addCylinder(10.5, 0, -1, 0, 0, 30, 3))]; f, _ = o.fuse(q[:1], q[1:]); o.rotate(f, 0, 0, 0, 0, 0, 1, math.radians(a)); o.translate(f, c[0], c[1], 0); cut += f
s, _ = o.cut(s, cut); s, _ = o.fuse(s[:1], s[1:]) if len(s) > 1 else (s, 0); o.removeAllDuplicates() if len(s) > 1 else None; o.synchronize(); ed = []
for _, t in gmsh.model.getEntities(1):
    b = gmsh.model.getBoundingBox(1, t)
    if b[5] < 1e-3 and b[2] > -1e-3:
        lo, hi = gmsh.model.getParametrizationBounds(1, t); m = np.array(gmsh.model.getValue(1, t, [(lo[0]+hi[0])/2])[:2]); d = min(np.linalg.norm(m-c-np.clip((m-c)@P.TG, -10.5, 10.5)*P.TG) for c in P.C)
        if abs(d-3) < .02: ed.append(t)
print('體', len(s), '圓弧', nA, '直線', nL, '槽邊', len(ed), '倒角前 g', round(sum(o.getMass(3, x[1]) for x in s)*2.7e-3, 2))
s = o.fillet([x[1] for x in s], ed, [3.]); o.synchronize(); 
print('倒角後 g', round(sum(o.getMass(3, x[1]) for x in s)*2.7e-3, 2), '面數', len(gmsh.model.getEntities(2)), '最短邊', sorted(round(o.getMass(1, t), 3) for _, t in gmsh.model.getEntities(1))[:12], '邊界', [round(v, 2) for v in gmsh.model.getBoundingBox(3, s[0][1])]); o.translate(s, 0, 0, float(sys.argv[2]) if len(sys.argv) > 2 else 0); o.synchronize()
for k in (2, 1, 0): o.remove([(k, t) for _, t in gmsh.model.getEntities(k) if not len(gmsh.model.getAdjacencies(k, t)[0])]); o.synchronize()      # 清掉作圖殘留的線與點
gmsh.write(sys.argv[1]); gmsh.finalize()
