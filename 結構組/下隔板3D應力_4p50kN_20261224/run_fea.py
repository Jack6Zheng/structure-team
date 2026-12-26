"""撰寫：◆CC 2026-12-24。下隔板 7.2/3.0 mm、外圈 8 mm，4.50 kN，ANSYS MAPDL 3D 線彈性。
外形沿用 param_design.py 的 build()；槽下緣 R3 以節點映射做出。用法：python run_fea.py <param_design.py 資料夾> <暫存資料夾> <輸出資料夾>
邊界：clamp=外圓柱面全固定（同舊板模型）；glue=DP490 膠層彈性支承（E 660 MPa、nu 0.38、膠厚 0.3 mm，皆 EST），管壁視為剛性。
載荷：wrap=扁帶繞 R3 的均布壓力（向上＋向板中心）；vert=只取向上分量（同舊板模型）。"""
import sys, os, time, json, math, subprocess, csv, numpy as np, gmsh
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
src, tmp, out = sys.argv[1:4]
code = open(os.path.join(src, 'param_design.py'), encoding='utf-8').read()
R = 75.0; DG = math.radians(45); TMAX = 7.2; TT = 3.0; RF = 3.0; F = 4500.0
ns = dict(math=math, np=np, Point=Point, Polygon=Polygon, LineString=LineString, unary_union=unary_union, R=R, DG=DG)
exec(code[code.index('def sector'):code.index('def evaluate')], ns)
cf = json.load(open(os.path.join(src, 'clean_final.json'))); cf = cf if isinstance(cf, dict) else cf[0]
cf = cf.get('params', cf.get('p', cf)); print('舊定案參數', {k: v for k, v in cf.items() if not isinstance(v, (list, dict))})
p = dict(cf); p.update(WR=8.0, TT=TT, TF=2.0)   # TF=2：口袋交角 R2，與 CAD 相同（舊計算外形是尖角）
p.setdefault('NOOPEN', 1)
body, thick, holes = ns['build'](p)
mass = (thick.area*TMAX + (body.area-thick.area)*TT)*2.7e-3; print('質量 g（未扣圓角）', round(mass, 1))
C = [np.array([52*math.cos(DG+s), 52*math.sin(DG+s)]) for s in (0, math.pi)]; TG = np.array([-math.sin(DG), math.cos(DG)])
def slot(P):                                    # 到兩槽中心線段的最近距離與方向
    best = None
    for c in C:
        t = np.clip((P-c)@TG, -10.5, 10.5); v = P-(c+t[:, None]*TG); d = np.linalg.norm(v, axis=1); r = (d, v/np.maximum(d, 1e-9)[:, None], np.tile(c, (len(P), 1)))
        best = r if best is None else tuple(np.where((r[0] < best[0])[:, None] if a.ndim > 1 else r[0] < best[0], a, b) for a, b in zip(r, best))
    return best
def polys(g): return [g] if g.geom_type == 'Polygon' else [q for q in g.geoms if q.geom_type == 'Polygon' and q.area > 1e-3]
def mesh2d(hf, hc):
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); gmsh.model.add('m'); o = gmsh.model.occ
    from shapely.ops import linemerge, polygonize
    # 厚度台階線＝厚區邊界中不貼著外形的部分；端點貼回外形，兩區共用同一條線
    cut = thick.boundary.difference(body.boundary.buffer(0.03)); cut = linemerge(cut) if cut.geom_type != 'LineString' else cut
    cuts = [q for q in getattr(cut, 'geoms', [cut]) if q.length > 0.5]; rings = [body.exterior, *body.interiors]; brk = {i: [] for i in range(len(rings))}; new = []
    def size(q): return hf if min(q.distance(Point(*c)) for c in C) < 5 else 1.6*hf
    for q in cuts:
        n = max(2, int(math.ceil(q.length/size(q)))); xy = [q.interpolate(i/n, normalized=True).coords[0] for i in range(n+1)]
        for e_ in (0, -1):
            e0 = Point(xy[e_]); i = min(brk, key=lambda j: rings[j].distance(e0)); t = rings[i].project(e0); xy[e_] = rings[i].interpolate(t).coords[0]; brk[i].append((t, xy[e_]))
        new.append(xy)
    for i, q in enumerate(rings):
        L = q.length; bs = sorted(brk[i]) or [(0.0, q.coords[0])]
        for j, (t0, c0) in enumerate(bs):
            t1, c1 = bs[(j+1) % len(bs)]; ln_ = (t1-t0) % L or L; n = max(1 if len(brk[i]) else 12, int(math.ceil(ln_/size(q))))
            new.append([c0]+[q.interpolate((t0+ln_*k/n) % L).coords[0] for k in range(1, n)]+[c1])
    B = body; new = [LineString(q) for q in new]; print('台階線', len(cuts))
    faces = [q for q in polygonize(unary_union(new)) if B.buffer(0.05).contains(q.representative_point())]
    pid = {}
    def pt(xy):
        k = (round(xy[0], 4), round(xy[1], 4))
        if k not in pid: pid[k] = o.addPoint(xy[0], xy[1], 0)
        return pid[k]
    ln = {}
    def edge(a_, b_):
        i, j = pt(a_), pt(b_)
        if (j, i) in ln: return -ln[(j, i)]
        if (i, j) not in ln: ln[(i, j)] = o.addLine(i, j)
        return ln[(i, j)]
    for q in faces:
        if q.area < 0.05: continue
        o.addPlaneSurface([o.addCurveLoop([edge(k[i], k[i+1]) for i in range(len(k)-1)]) for k in [list(r_.coords) for r_ in [q.exterior, *q.interiors]]])
    o.synchronize()
    f = gmsh.model.mesh.field; f.add('MathEval', 1)
    e = []
    for c in C: e.append(f'Sqrt((x-({c[0]}))^2+(y-({c[1]}))^2)')
    f.setString(1, 'F', f'Min({hc},{hf}+0.18*Max(0,Min({e[0]},{e[1]})-15))'); f.setAsBackgroundMesh(1)
    gmsh.option.setNumber('Mesh.MeshSizeExtendFromBoundary', 0); gmsh.option.setNumber('Mesh.MeshSizeFromPoints', 0); gmsh.option.setNumber('Mesh.Algorithm', 6)
    gmsh.model.mesh.generate(2); gmsh.model.mesh.removeDuplicateNodes()
    tags, xyz, _ = gmsh.model.mesh.getNodes(); X = xyz.reshape(-1, 3)[:, :2]; idx = {t: i for i, t in enumerate(tags)}
    tri = np.array([idx[k] for k in gmsh.model.mesh.getElementsByType(2)[1]]).reshape(-1, 3); gmsh.finalize()
    used = np.unique(tri); re = -np.ones(len(X), int); re[used] = np.arange(len(used)); X = X[used]; tri = re[tri]
    a = X[tri]; u = a[:, 1]-a[:, 0]; q = a[:, 2]-a[:, 0]; s = u[:, 0]*q[:, 1]-u[:, 1]*q[:, 0]; tri[s < 0] = tri[s < 0][:, ::-1]
    tri = tri[np.abs(s) > 1e-6]; print('2D 三角形', len(tri), '面積/外形', round(float(np.abs(s).sum()/2/body.area), 4)); return X, tri
def build3d(hf, hc, n1, n2):
    X, tri = mesh2d(hf, hc); cen = X[tri].mean(1); th = thick.buffer(1e-3)
    isth = np.array([th.contains(Point(*c)) for c in cen])
    ang = np.linspace(0, math.pi/2, n1+1); z1 = RF*(1-np.cos(ang)); z = np.r_[z1, np.linspace(TT, TMAX, n2+1)[1:]]
    nodes = {}; xyz = []; meta = []
    def nid(key, pt, zz, m):
        if key not in nodes: nodes[key] = len(xyz)+1; xyz.append((pt[0], pt[1], zz)); meta.append(m)
        return nodes[key]
    el = []
    for k in range(len(z)-1):
        zm = RF*(1-math.cos((ang[k]+ang[k+1])/2)) if k < n1 else (z[k]+z[k+1])/2
        for e, t in enumerate(tri):
            if k >= n1 and not isth[e]: continue
            c = [nid(('c', i, k), X[i], z[k], 0) for i in t]; d = [nid(('c', i, k+1), X[i], z[k+1], 0) for i in t]
            mb = [nid(('m', *sorted((t[i], t[(i+1) % 3])), k), (X[t[i]]+X[t[(i+1) % 3]])/2, z[k], 0) for i in range(3)]
            mt = [nid(('m', *sorted((t[i], t[(i+1) % 3])), k+1), (X[t[i]]+X[t[(i+1) % 3]])/2, z[k+1], 0) for i in range(3)]
            v = [nid(('v', i, k), X[i], zm, 0) for i in t]; el.append((c, d, mb, mt, v, k, e))
    P = np.array(xyz); d, dr, cc = slot(P[:, :2]); edge = d-3.0
    c4 = math.cos(math.radians(4)); zz = np.minimum(P[:, 2], RF)*c4+RF*(1-c4); sh = RF-np.sqrt(np.maximum(0, RF**2-(RF-zz)**2)); w = np.clip(1-edge/5.5, 0, 1)
    P[:, :2] += dr*(sh*w)[:, None]
    # 載荷：槽靠中心側直線段的 R3 面，寬 25 mm 的帶在 21 mm 直段＋端弧；以直段與近直段承載
    G = [(-.7745966692, 5/9), (0, 8/9), (.7745966692, 5/9)]; fw = np.zeros_like(P)
    for c, dn, mb, mt, v, k, e in el:
        if k >= n1: continue
        for i in range(3):
            j = (i+1) % 3; q = [c[i]-1, c[j]-1, dn[j]-1, dn[i]-1, mb[i]-1, v[j]-1, mt[i]-1, v[i]-1]
            if abs(edge[q[0]]) > 0.03 or abs(edge[q[1]]) > 0.03: continue
            cxy = cc[q[0]]; mid = P[q].mean(0)[:2]
            if (mid-cxy)@(-cxy/52) < 1.0 or abs((mid-cxy)@TG) > 12.5: continue   # 帶寬 25 mm
            Q = P[q]
            for xi, wa in G:
                for et, wb in G:
                    a, b = xi, et
                    N = np.array([(1-a)*(1-b)*(-a-b-1), (1+a)*(1-b)*(a-b-1), (1+a)*(1+b)*(a+b-1), (1-a)*(1+b)*(-a+b-1), 2*(1-a*a)*(1-b), 2*(1+a)*(1-b*b), 2*(1-a*a)*(1+b), 2*(1-a)*(1-b*b)])/4
                    Na = np.array([(1-b)*(2*a+b), (1-b)*(2*a-b), (1+b)*(2*a+b), (1+b)*(2*a-b), -4*a*(1-b), 2*(1-b*b), -4*a*(1+b), -2*(1-b*b)])/4
                    Nb = np.array([(1-a)*(a+2*b), (1+a)*(2*b-a), (1+a)*(2*b+a), (1-a)*(2*b-a), -2*(1-a*a), -4*b*(1+a), 2*(1-a*a), -4*b*(1-a)])/4
                    n = np.cross(Na@Q, Nb@Q); n = n if n[2] > 0 else -n       # 壓力推向材料內：向上且向板中心
                    fw[q] += np.outer(N, n)*wa*wb
    s = F/fw[:, 2].sum(); fw *= s; fw[:, :2] /= float((fw[:, :2]@(-C[0]/52))[(P[:, :2]@C[0]) > 0].sum()/(F/2));   # 圓角末端留 4 度，水平合力校正為等於垂直合力
    print('接觸壓力 MPa', round(s, 1), '（應約 30）水平/垂直合力（單槽）', round(float((fw[:, :2]@(-C[0]/52))[(P[:, :2]@C[0]) > 0].sum()/(F/2)), 3))
    return X, tri, P, el, fw, edge, isth
def solve(tag, M, bc, load):
    X, tri, P, el, fw, edge, isth = M; wd = os.path.join(tmp, tag+time.strftime('_%H%M%S')); os.makedirs(wd, exist_ok=True); r = np.hypot(P[:, 0], P[:, 1])
    rim = np.where(r > R-0.06)[0]; f = fw.copy()
    if load == 'vert': f[:, :2] = 0
    ar = np.zeros(len(P)); rs = r > R-0.06
    for c, dn, mb, mt, v, k, e in el:                                             # 外緣面積依 N^2 分配到節點
        for i in range(3):
            j = (i+1) % 3; q = [c[i]-1, c[j]-1, dn[j]-1, dn[i]-1, mb[i]-1, v[j]-1, mt[i]-1, v[i]-1]
            if rs[q].all() and np.hypot(*P[q[4], :2]) > R-0.06: A = np.linalg.norm(P[q[1]]-P[q[0]])*abs(P[q[3], 2]-P[q[0], 2]); ar[q] += A*np.array([.04]*4+[.21]*4)
    with open(os.path.join(wd, 'nodes.txt'), 'w') as h: h.writelines(f'N,{i+1},{q[0]:.6f},{q[1]:.6f},{q[2]:.6f}\n' for i, q in enumerate(P))
    with open(os.path.join(wd, 'elems.txt'), 'w') as h:
        for c, d, mb, mt, v, k, e in el:                                          # SOLID186 楔形退化：K=L、O=P
            h.write(f'EN,{len(tri)*k+e+1},{c[0]},{c[1]},{c[2]},{c[2]},{d[0]},{d[1]},{d[2]},{d[2]}\n')
            h.write(f'EMORE,{mb[0]},{mb[1]},{c[2]},{mb[2]},{mt[0]},{mt[1]},{d[2]},{mt[2]}\nEMORE,{v[0]},{v[1]},{v[2]},{v[2]}\n')
    with open(os.path.join(wd, 'bc.txt'), 'w') as h:
        if bc == 'clamp': h.writelines(f'D,{i+1},ALL,0\n' for i in rim)
        else:
            Eg, ng, tg = 660., .38, .3; kn = Eg*(1-ng)/((1+ng)*(1-2*ng))/tg; kt = Eg/2/(1+ng)/tg; N0 = 200000; h.write('ET,11,14,,1\nET,12,14,,2\nET,13,14,,3\nCSYS,1\n')
            for i in rim:
                a_ = ar[i]; m = N0+i+1; h.write(f'NROTAT,{i+1}\nR,{10*(i+1)},{kn*a_:.6g}\nR,{10*(i+1)+1},{kt*a_:.6g}\nN,{m},{R},{math.degrees(math.atan2(P[i,1],P[i,0])):.6f},{P[i,2]:.6f}\nNROTAT,{m}\nD,{m},ALL,0\n')
                for t_, rr in ((11, 0), (12, 1), (13, 1)): h.write(f'TYPE,{t_}\nREAL,{10*(i+1)+rr}\nE,{i+1},{m}\n')
            h.write('CSYS,0\n')
        for i in np.where(np.abs(f).max(1) > 1e-9)[0]: h.write(''.join(f'F,{i+1},F{a},{f[i, j]:.8g}\n' for j, a in enumerate('XYZ')))
    with open(os.path.join(wd, 'rf.txt'), 'w') as h: h.writelines(f'*GET,RFV({i+1}),NODE,{i+1},RF,FZ\n' for i in rim)
    n = len(P)
    open(os.path.join(wd, 'in.dat'), 'w').write(f"""/BATCH
/NOPR
/NERR,200,99999999
/PREP7
ET,1,186
MP,EX,1,68900
MP,PRXY,1,0.33
/INPUT,nodes,txt
/INPUT,elems,txt
/INPUT,bc,txt
FINISH
/SOLU
ANTYPE,STATIC
EQSLV,SPARSE
SOLVE
FINISH
/POST1
SET,LAST
*DIM,SV,ARRAY,{n}
*DIM,DZV,ARRAY,{n}
*DIM,RFV,ARRAY,{n}
*VGET,SV(1),NODE,1,S,EQV
*VGET,DZV(1),NODE,1,U,Z
/INPUT,rf,txt
*CFOPEN,res,csv
*VWRITE,SV(1),DZV(1),RFV(1)
(E16.8,',',E16.8,',',E16.8)
*CFCLOS
FINISH
/EXIT,NOSAVE
""")
    exe = os.path.join(os.environ['ANSYS261_DIR'], 'bin', 'winx64', 'ANSYS261.exe')
    subprocess.run([exe, '-b', '-np', '4', '-dir', wd, '-j', 'fea', '-i', os.path.join(wd, 'in.dat'), '-o', os.path.join(wd, 'out.txt')], cwd=wd, timeout=3000)
    res = np.loadtxt(os.path.join(wd, 'res.csv'), delimiter=','); sv = res[:, 0]
    if bc == 'glue': res[:, 2] = 0; res[rim, 2] = -kt*ar[rim]*res[rim, 1]
    fil = (edge < 1.2) & (P[:, 2] <= RF+1e-6); step = np.array([thick.boundary.distance(Point(*q[:2])) < 0.6 for q in P]) & ~(edge < 1.2) & (abs(P[:, 2]-TT) < 0.8)
    rimz = r > R-1.5; oth = ~fil & ~step & ~rimz
    b = ((np.arctan2(P[:, 1], P[:, 0])+np.pi)/(2*np.pi)*36).astype(int) % 36; tau = 0
    for i in range(36):
        m = b == i; hgt = P[m & (r > R-0.06), 2].max(); tau = max(tau, abs(res[m, 2].sum())/(2*np.pi*R/36*hgt))
    row = dict(case=tag, bc=bc, load=load, nodes=n, elements=len(el), sum_reaction_N=round(float(res[:, 2].sum()), 1), vm_slot_fillet=round(float(sv[fil].max()), 1), vm_field=round(float(sv[oth].max()), 1),
               vm_pocket_step=round(float(sv[step].max()), 1), vm_rim=round(float(sv[rimz].max()), 1), uz_max_mm=round(float(abs(res[:, 1]).max()), 4), glue_tau_MPa=round(float(tau), 2))
    i = int(np.argmax(np.where(oth, sv, 0))); row['field_at'] = ' '.join(f'{x:.1f}' for x in P[i])
    print(json.dumps(row, ensure_ascii=False), flush=True); return row
rows = []
QUICK = len(sys.argv) > 4
for nm, cands in dict(coarse=[(1.9, 6, 3, 1)], medium=[(1.35, 6, 4, 2)], fine=[(h, 7, 5, 2) for h in (0.8, 0.9, 1.0, 1.1, 1.2)]).items():
    for a in cands:
        M = build3d(*a)
        if len(M[2]) < 121000: break
    print(nm, a, '節點', len(M[2]), flush=True)
    if len(M[2]) > 121000: print('超過學生版上限，略過'); continue
    for bc in ('clamp', 'glue'):
        for ld in ('wrap', 'vert'):
            try: rows.append(solve(f'{nm}_{bc}_{ld}', M, bc, ld))
            except Exception as ex: print('失敗', nm, bc, ld, repr(ex)[:300], flush=True)
            if QUICK: sys.exit()
            if rows:
                with open(os.path.join(out, '結果.csv'), 'w', newline='', encoding='utf-8') as h: w = csv.DictWriter(h, rows[0].keys()); w.writeheader(); w.writerows(rows)
