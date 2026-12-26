"""撰寫：◆CC 2026-12-24。下隔板 3D 驗證引擎：分區高度 → OpenCASCADE 實體（槽下緣 R3）→ 四面體二次元素 → PARDISO 線彈性求解（列式同 ANSYS SOLID187，已對過）。
載荷 4.50 kN，扁帶繞槽邊均布壓力（向上＋向中心）。外緣 DP490：E 660、nu 0.38、膠厚 0.2 mm（程序書 0.15 至 0.25），箭體管壁用圓柱殼彈性。"""
import shapely, os, math, json, time, numpy as np, gmsh, scipy.sparse as sp
from pypardiso import spsolve
from shapely.geometry import Point, Polygon, LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
ETUBE = 18000.      # 玻纖管模數 MPa，EST
R, DG, RF, F = 75., math.radians(45), 3., 4500.; Eg, ng = 660., .38
C = [np.array([52*math.cos(DG+s), 52*math.sin(DG+s)]) for s in (0, math.pi)]; TG = np.array([-math.sin(DG), math.cos(DG)]); RD = np.array([math.cos(DG), math.sin(DG)]); WIRE = [(-39, 49), (39, -49)]
def stad(c, L, W, d=TG): e = d*(L-W)/2; return LineString([tuple(np.array(c)-e), tuple(np.array(c)+e)]).buffer(W/2, 24)
def sector(r0, r1, a0, a1, n=48):
    a = np.linspace(a0, a1, n); return Polygon(list(zip(r1*np.cos(a), r1*np.sin(a)))+list(zip(r0*np.cos(a[::-1]), r0*np.sin(a[::-1]))))
def bar(p, q, w): return LineString([p, q]).buffer(w/2, cap_style=2)
disk = Point(0, 0).buffer(R, 45); slots = unary_union([stad(c, 27, 6) for c in C]); wires = unary_union([Point(*w).buffer(4, 24) for w in WIRE])
RO = R+8      # 外形先做到圓外，最後才裁成 R75，外緣不會被圓角處理動到
def ring(w): return Point(0, 0).buffer(RO, 45).difference(Point(0, 0).buffer(R-w, 45))
def smooth(g, r): return g.buffer(r, 24).buffer(-2*r, 24).buffer(r, 24)
def geoms(g): return [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > 1.]
def make(zones, fr=4., rc=2.):
    """zones: [(高度, 多邊形)]，重疊取高。回傳各高度以上的外形（凹角 fr、凸角 rc）。"""
    hs = sorted({h for h, _ in zones}); up = {}
    for h in hs: g = unary_union([p for k, p in zones if k >= h]); up[h] = g.buffer(fr, 24).buffer(-fr-rc, 24).buffer(rc, 24)
    for a, b in zip(hs[::-1][1:], hs[::-1]): up[a] = up[a].union(up[b])
    return hs, up
def mass(hs, up): return sum((up[h].intersection(disk).difference(slots).difference(wires)).area*(h-l) for h, l in zip(hs, [0]+hs[:-1]))*2.7e-3
def solid(hs, up, hf, hc, hot=()):
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ
    def ext(pg, z, h):
        L = []
        for r_ in [pg.exterior, *pg.interiors]:
            if Polygon(r_).area < 1: continue
            c = list(shapely.remove_repeated_points(r_.simplify(.02), .9).coords)[:-1]; P = [o.addPoint(x, y, z) for x, y in c]; L.append(o.addCurveLoop([o.addLine(P[i], P[(i+1) % len(P)]) for i in range(len(P))]))
        return [v for v in o.extrude([(2, o.addPlaneSurface(L))], 0, 0, h) if v[0] == 3]
    base = up[hs[0]].intersection(disk).difference(wires); s = ext(Polygon(base.exterior, [i for i in base.interiors if Polygon(i).area > 5]), 0, hs[-1]); big = Point(0, 0).buffer(R+4, 45)
    for h, nx in zip(hs[:-1], hs[1:]):
        b2 = up[hs[0]].intersection(disk); led = b2.difference(up[nx]).buffer(-.35, 24).buffer(.35, 24).intersection(b2)      # 寬度小於 0.7 mm 的台階是兩條弧離散誤差，不銑
        for g in geoms(led.buffer(1.5, 24).difference(b2.difference(led)).buffer(-.004).buffer(.004)):
            s, _ = o.cut(s, ext(g, h, (nx-h) if nx != hs[-1] else nx-h+1)); s = [x for x in s if x[0] == 3]
    cuts = []
    for c in C:
        e = TG*10.5; n = np.array([-TG[1], TG[0]])*3; P = [o.addPoint(*k, -1) for k in (c-e-n, c+e-n, c+e, c+e+n, c-e+n, c-e)]; f = [o.addPoint(*(c+e+TG*3), -1), o.addPoint(*(c-e-TG*3), -1)]
        l = o.addCurveLoop([o.addLine(P[0], P[1]), o.addCircleArc(P[1], P[2], f[0]), o.addCircleArc(f[0], P[2], P[3]), o.addLine(P[3], P[4]), o.addCircleArc(P[4], P[5], f[1]), o.addCircleArc(f[1], P[5], P[0])]); cuts += [x for x in o.extrude([(2, o.addPlaneSurface([l]))], 0, 0, 25) if x[0] == 3]
    s, _ = o.cut(s, cuts); o.synchronize(); ed = []
    for _, t in gmsh.model.getEntities(1):
        b = gmsh.model.getBoundingBox(1, t)
        if b[5] < 1e-3 and o.getMass(1, t) > 3:
            m = gmsh.model.getValue(1, t, [np.mean(gmsh.model.getParametrizationBounds(1, t))])[:2]; d = min(np.linalg.norm(m-c-np.clip((m-c)@TG, -10.5, 10.5)*TG) for c in C)
            if abs(d-3) < .02: ed.append(t)
    s = o.fillet([x[1] for x in s if x[0] == 3], ed, [RF]); o.synchronize(); ms = sum(o.getMass(3, x[1]) for x in s)*2.7e-3; fl = gmsh.model.mesh.field
    fl.add('MathEval', 1); fl.setString(1, 'F', f"Min({hc},{hf}+0.18*Max(0,Min({','.join(f'Sqrt((x-({c[0]}))^2+(y-({c[1]}))^2)' for c in C)})-17))"); ids = [1]
    for i, (x, y) in enumerate(hot): fl.add('MathEval', 10+i); fl.setString(10+i, 'F', f'{.45*hf}+0.25*Max(0,Sqrt((x-({x}))^2+(y-({y}))^2)-2.5)'); ids.append(10+i)
    fl.add('Min', 9); fl.setNumbers(9, 'FieldsList', ids); fl.setAsBackgroundMesh(9)
    for k in ('MeshSizeExtendFromBoundary', 'MeshSizeFromPoints'): gmsh.option.setNumber('Mesh.'+k, 0)
    gmsh.option.setNumber('Mesh.SecondOrderLinear', 1); gmsh.model.mesh.generate(3); gmsh.model.mesh.optimize('Netgen'); q_ = gmsh.model.mesh.getElementQualities(gmsh.model.mesh.getElementsByType(4)[0], 'minSICN'); print('網格品質最小', round(min(q_), 4), '小於 0.02 的', int((np.array(q_) < .02).sum()), '/', len(q_), flush=True); gmsh.model.mesh.setOrder(2); tg, x, _ = gmsh.model.mesh.getNodes(); ix = np.zeros(int(max(tg))+1, int); ix[tg.astype(int)] = np.arange(len(tg)); X = x.reshape(-1, 3)
    T = ix[gmsh.model.mesh.getElementsByType(11)[1].astype(int)].reshape(-1, 10)[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]; F6 = ix[gmsh.model.mesh.getElementsByType(9)[1].astype(int)].reshape(-1, 6); gmsh.finalize(); return X, T, F6, ms
def run(tag, X, T, F6, tmp=None, tg=.2, tube=True):
    fw = np.zeros_like(X); r = np.hypot(X[:, 0], X[:, 1]); ar = np.zeros(len(X)); rim = []
    for q in F6:
        m = X[q].mean(0)
        if (r[q[:3]] > R-.05).all(): a = np.linalg.norm(np.cross(X[q[1]]-X[q[0]], X[q[2]]-X[q[0]]))/2; ar[q[3:]] += a/3; continue
        c = C[0] if m[:2]@C[0] > 0 else C[1]; v = m[:2]-c; inn = -(v@(c/52)); t = v@TG
        if not (abs(t) <= 12.5 and inn > 1 and 1e-3 < m[2] < 2.999) or abs(math.hypot(np.linalg.norm(v-np.clip(t, -10.5, 10.5)*TG)-6, m[2]-3)-3) > .12: continue
        n = np.cross(X[q[1]]-X[q[0]], X[q[2]]-X[q[0]])/2; n = n if n[2] > 0 else -n; fw[q[3:]] += n/3
    fw *= F/fw[:, 2].sum(); fw[:, :2] /= float((fw[:, :2]@(-C[0]/52))[(X[:, :2]@C[0]) > 0].sum()/(F/2)); kn, kt = Eg*(1-ng)/((1+ng)*(1-2*ng))/tg, Eg/2/(1+ng)/tg; rim = np.where(ar > 0)[0]
    # 直邊二次四面體：應變在元素內線性，4 點積分即精確。與 ANSYS SOLID187 相同列式
    E, nu = 68900., .33; Dm = E/((1+nu)*(1-2*nu))*(np.diag([1-nu]*3+[(1-2*nu)/2]*3)+np.pad(nu*(np.ones((3, 3))-np.eye(3)), (0, 3))); P = X[T[:, :4]]; J = np.stack([P[:, i]-P[:, 3] for i in range(3)], 1); det = np.linalg.det(J); ok = abs(det) > 1e-7; T, P, J, det = T[ok], P[ok], J[ok], det[ok]
    Ji = np.linalg.inv(J); gL = np.zeros((len(T), 4, 3)); gL[:, :3] = np.transpose(Ji, (0, 2, 1)); gL[:, 3] = -gL[:, :3].sum(1); mid = [(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]
    def Bm(L):
        dN = np.zeros((len(T), 10, 3))
        for i in range(4): dN[:, i] = (4*L[i]-1)*gL[:, i]
        for k, (i, j) in enumerate(mid): dN[:, 4+k] = 4*(L[i]*gL[:, j]+L[j]*gL[:, i])
        B = np.zeros((len(T), 6, 30)); x, y, z = dN[:, :, 0], dN[:, :, 1], dN[:, :, 2]
        B[:, 0, 0::3] = x; B[:, 1, 1::3] = y; B[:, 2, 2::3] = z; B[:, 3, 0::3] = y; B[:, 3, 1::3] = x; B[:, 4, 1::3] = z; B[:, 4, 2::3] = y; B[:, 5, 0::3] = z; B[:, 5, 2::3] = x; return B
    K = 0; g1, g2 = .5854101966, .1381966011
    for i in range(4): L = np.full(4, g2); L[i] = g1; B = Bm(L); K = K+np.einsum('nki,kl,nlj->nij', B, Dm, B)*(abs(det)/24)[:, None, None]
    ed = (3*T[:, :, None]+np.arange(3)).reshape(len(T), 30); n3 = 3*len(X); d = X[rim]/r[rim, None]*[1, 1, 0]; S_ = kt*np.eye(3)[None]+(kn-kt)*np.einsum('ni,nj->nij', d, d); S_ = S_*ar[rim][:, None, None]; er = 3*rim[:, None]+np.arange(3); dead = np.setdiff1d(np.arange(len(X)), np.unique(T))
    ii = np.r_[np.repeat(ed, 30, 1).ravel(), np.repeat(er, 3, 1).ravel()]; jj = np.r_[np.tile(ed, (1, 30)).ravel(), np.tile(er, (1, 3)).ravel()]; NS = 72 if tube else 0; nt = n3+2*NS; A_ = sp.csr_matrix((np.r_[K.ravel(), S_.ravel()], (ii, jj)), shape=(nt, nt))
    if tube:      # 玻纖管壁彈性：長圓柱殼受環狀徑向力與彎矩（E 18 GPa、nu 0.15、壁厚 2、中面半徑 76），每 5 度一段，自由度＝徑向位移 w、轉角 phi
        Dt = ETUBE*8/12/(1-.15**2); bt = (3*(1-.15**2)/(76*2)**2)**.25; La = 2*np.pi*R/NS; sec = (np.degrees(np.arctan2(X[rim, 1], X[rim, 0])) % 360/360*NS).astype(int) % NS; zc = X[:, 2].max()/2; k_ = kn*ar[rim]
        G = sp.csr_matrix((np.r_[np.ones(len(rim)), X[rim, 2]-zc], (np.r_[np.arange(len(rim)), np.arange(len(rim))], np.r_[n3+2*sec, n3+2*sec+1])), shape=(len(rim), nt)); Q = sp.csr_matrix((d.ravel(), (np.repeat(np.arange(len(rim)), 3), er.ravel())), shape=(len(rim), nt)); W_ = sp.diags(k_)
        A_ = A_-Q.T@W_@G-G.T@W_@Q+G.T@W_@G+sp.csr_matrix((np.r_[np.full(NS, 8*bt**3*Dt*La), np.full(NS, 4*bt*Dt*La)], (np.r_[n3+2*np.arange(NS), n3+2*np.arange(NS)+1],)*2), shape=(nt, nt)); A_ = A_.tocsr()
    if len(dead): A_ = A_+sp.csr_matrix((np.ones(3*len(dead)), ((3*dead[:, None]+np.arange(3)).ravel(),)*2), shape=(nt, nt))
    U_ = spsolve(A_.tocsr(), np.r_[fw.ravel(), np.zeros(nt-n3)]); rel = G@U_ if tube else 0; U = U_[:n3].reshape(-1, 3); sg = np.zeros((len(X), 6)); ct = np.zeros(len(X)); ue = U[T].reshape(len(T), 30)
    el = np.stack([np.linalg.norm(P[:, i]-P[:, j], axis=1) for i, j in mid], 1); ql = 6*np.sqrt(2)*abs(det)/6/np.sqrt((el**2).mean(1))**3*1.0; wt = np.where(ql > .12, abs(det), 1e-9*abs(det)+1e-15)      # 只用品質合格的元素、按體積加權平均到節點
    for k in range(10):
        L = np.zeros(4)
        if k < 4: L[k] = 1
        else: L[list(mid[k-4])] = .5
        np.add.at(sg, T[:, k], np.einsum('kl,nlj,nj->nk', Dm, Bm(L), ue)*wt[:, None]); np.add.at(ct, T[:, k], wt)
    q = sg/np.maximum(ct, 1e-30)[:, None]; gd = np.zeros(len(X), bool); gd[np.unique(T[ql > .12])] = True; sv = np.sqrt(.5*((q[:, 0]-q[:, 1])**2+(q[:, 1]-q[:, 2])**2+(q[:, 2]-q[:, 0])**2)+3*(q[:, 3]**2+q[:, 4]**2+q[:, 5]**2)); sv = np.where(gd, sv, 0); i = int(np.argmax(sv)); e_t = np.stack([-d[:, 1], d[:, 0], 0*d[:, 0]], 1); u = np.stack([(U[rim]*d).sum(1)-rel, (U[rim]*e_t).sum(1), U[rim, 2]], 1); q = np.c_[sv, U]; A = ar[rim]; th = np.degrees(np.arctan2(X[rim, 1], X[rim, 0])) % 360; tz, tt, sn = kt*u[:, 2], kt*u[:, 1], kn*u[:, 0]; tau = np.hypot(tz, tt); vm = np.sqrt(sn**2*0+3*tau**2)
    bn = (th//5).astype(int); avg = lambda s: max(abs((s[bn == k]*A[bn == k]).sum()/A[bn == k].sum()) for k in range(72) if A[bn == k].sum() > 1); full = [(s[bn == k]*A[bn == k]).sum()/A[bn == k].sum() for s in (sn,) for k in range(72) if A[bn == k].sum() > 1]
    k = np.argmin(abs(np.degrees(np.arctan2(X[:, 1], X[:, 0])) % 360-0)); hs_ = X[rim, 2]; ln = bn*100+np.minimum((hs_/1.).astype(int), 20); loc = np.array([np.abs((sn[ln == k]*A[ln == k]).sum()/A[ln == k].sum()) for k in np.unique(ln) if A[ln == k].sum() > 2]); return dict(case=tag, peel_1mm=round(float(loc.max()), 1), nodes=len(X), vm_max=round(float(sv[i]), 1), at=' '.join(f'{v:.1f}' for v in X[i]), vm_999=round(float(np.percentile(sv[sv > 0], 99.9)), 1), disp=round(float(abs(q[:, 3]).max()), 3), glue_force_N=round(float((tz*A).sum()), 0), glue_area=round(float(A.sum())), tau_mean=round(float(F/A.sum()), 2), tau_5deg=round(float(avg(tau)), 2), tau_peak=round(float(np.percentile(np.repeat(tau, np.maximum(1, (A*20).astype(int))), 99)), 2), peel_5deg=round(float(max(full)), 2), peel_p99=round(float(np.percentile(np.repeat(sn, np.maximum(1, (A*20).astype(int))), 99)), 2))
def current(fr=2.):
    z = [(3., ring(8))]
    for s in (0, math.pi):
        a = DG+s; c = C[0] if s == 0 else C[1]; th, ph, tc = map(math.radians, (35, 40, 12)); z += [(3., sector(46, RO, a-th, a+th)), (7.2, stad(c, 39, 18)), (7.2, sector(67, RO, a-ph, a+ph)), (7.2, sector(52, 67.5, a-tc, a+tc))]
    return z+[(3., Point(*w).buffer(7, 24)) for w in WIRE]
if __name__ == '__main__':
    import sys
    KC = float(sys.argv[1]) if len(sys.argv) > 1 else .2      # 膠厚；給 0.0001 等於外緣固定，用來對 ANSYS
    hs, up = make(current(), 2.); M = solid(hs, up, 1.8, 3.2, [(33.9, 52.8), (52.8, 33.9), (-33.9, -52.8), (-52.8, -33.9)]); print('現行設計 質量', round(M[3], 1), json.dumps(run('now', *M[:3], tg=KC, tube=KC > .01), ensure_ascii=False))
