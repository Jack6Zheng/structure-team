"""撰寫：◆CC 2026-12-24。獨立核對：OpenCASCADE 實體（真 R3 圓角）＋四面體二次元素 SOLID187，外圓柱面全固定。
用法：python check_tet.py <param_design.py 資料夾> <暫存> <輸出> [quick]"""
import sys, os, math, json, time, subprocess, csv, numpy as np, gmsh
here = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(here, 'run_fea.py'), encoding='utf-8').read(); exec(src[:src.index('def slot(P)')])
from shapely.geometry.polygon import orient
def solid(hf, hc):
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ
    def ext(pg, h):
        L = []
        for r in [pg.exterior, *pg.interiors]:
            c = list(r.simplify(0.02).coords)[:-1]; P = [o.addPoint(x, y, 0) for x, y in c]; L.append(o.addCurveLoop([o.addLine(P[i], P[(i+1) % len(P)]) for i in range(len(P))]))
        return [v for v in o.extrude([(2, o.addPlaneSurface(L))], 0, 0, h) if v[0] == 3]
    # 整塊 7.2 mm 外形，再由正面銑口袋（銑刀外形往外超出 0.5 mm，避免共面碎片）
    st = [ns['stadium'](c, TG, 27, 6) for c in C]; fill = unary_union([body]+[q.buffer(0.02) for q in st])
    thin = body.difference(thick.buffer(0.002)).buffer(-0.05).buffer(0.55, join_style=2).difference(thick)
    s = ext(Polygon(fill.exterior, [i for i in fill.interiors if i.length > 5]), TMAX); pk = []
    for g in getattr(thin, 'geoms', [thin]):
        if g.area < 5: continue
        for v in ext(g, 10): o.translate([v], 0, 0, TT); pk.append(v)
    s, _ = o.cut(s, pk); s = [x for x in s if x[0] == 3]; cuts = []
    for c in C:
        e = TG*10.5; n = np.array([-TG[1], TG[0]])*3; q = [c-e-n, c+e-n, c+e, c+e+n, c-e+n, c-e]; P = [o.addPoint(*k, -1) for k in q]
        far = [o.addPoint(*(c+e+TG*3), -1), o.addPoint(*(c-e-TG*3), -1)]
        l = o.addCurveLoop([o.addLine(P[0], P[1]), o.addCircleArc(P[1], P[2], far[0]), o.addCircleArc(far[0], P[2], P[3]), o.addLine(P[3], P[4]), o.addCircleArc(P[4], P[5], far[1]), o.addCircleArc(far[1], P[5], P[0])])
        cuts += [x for x in o.extrude([(2, o.addPlaneSurface([l]))], 0, 0, 10) if x[0] == 3]
    s, _ = o.cut(s, cuts); o.synchronize(); ed = []
    for _, t in gmsh.model.getEntities(1):
        b = gmsh.model.getBoundingBox(1, t); m = np.array([(b[0]+b[3])/2, (b[1]+b[4])/2])
        if b[5] < 1e-3 and min(np.linalg.norm(m-c) for c in C) < 14.5 and o.getMass(1, t) > 3:
            mid = gmsh.model.getValue(1, t, [np.mean(gmsh.model.getParametrizationBounds(1, t))])[:2]; d = min(np.linalg.norm(mid-c-np.clip((mid-c)@TG, -10.5, 10.5)*TG) for c in C)
            if abs(d-3) < 0.02: ed.append(t)
    print('圓角邊', len(ed), '體積數', len(s)); s = o.fillet([x[1] for x in s], ed, [RF]); o.synchronize()
    print('質量 g', round(sum(o.getMass(3, x[1]) for x in s)*2.7e-3, 1)); f = gmsh.model.mesh.field; f.add('MathEval', 1)
    f.setString(1, 'F', f"Min({hc},{hf}+0.18*Max(0,Min({','.join(f'Sqrt((x-({c[0]}))^2+(y-({c[1]}))^2)' for c in C)})-15))"); f.setAsBackgroundMesh(1)
    for k in ('MeshSizeExtendFromBoundary', 'MeshSizeFromPoints'): gmsh.option.setNumber('Mesh.'+k, 0)
    hot = [(s_*x, s_*y) for s_ in (1, -1) for x, y in ((33.9, 52.8), (52.8, 33.9))]; f.add('MathEval', 2); f.setString(2, 'F', f"{0.45*hf}+0.25*Max(0,Min(Min({','.join(f'Sqrt((x-({a}))^2+(y-({b}))^2+(z-7.2)^2)' for a, b in hot[:2])}),Min({','.join(f'Sqrt((x-({a}))^2+(y-({b}))^2+(z-7.2)^2)' for a, b in hot[2:])}))-2.5)"); f.add('Min', 3); f.setNumbers(3, 'FieldsList', [1, 2]); f.setAsBackgroundMesh(3)
    gmsh.option.setNumber('Mesh.SecondOrderLinear', 1); gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    tg, x, _ = gmsh.model.mesh.getNodes(); idx = np.zeros(int(max(tg))+1, int); idx[tg.astype(int)] = np.arange(len(tg)); X = x.reshape(-1, 3)
    T = idx[gmsh.model.mesh.getElementsByType(11)[1].astype(int)].reshape(-1, 10); F6 = idx[gmsh.model.mesh.getElementsByType(9)[1].astype(int)].reshape(-1, 6); gmsh.finalize()
    return X, T[:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]], F6          # gmsh 與 ANSYS 的 9、10 節點順序相反
def go(tag, X, T, F6, load):
    fw = np.zeros_like(X)
    for q in F6:
        m = X[q].mean(0); c = C[0] if m[:2]@C[0] > 0 else C[1]; r = m[:2]-c; inn = -(r@(c/52)); t = r@TG
        if not (abs(t) <= 12.5 and inn > 1 and m[2] < 2.999 and m[2] > 1e-3): continue
        a = np.linalg.norm(r-np.clip(t, -10.5, 10.5)*TG); z = m[2]                                      # 圓角面：圓心在槽中心線外 6 mm、z=3
        if abs(math.hypot(a-6, z-3)-3) > 0.12: continue
        for L in ([1/6, 1/6, 2/3], [1/6, 2/3, 1/6], [2/3, 1/6, 1/6]):
            l1, l2, l3 = L; N = np.array([l1*(2*l1-1), l2*(2*l2-1), l3*(2*l3-1), 4*l1*l2, 4*l2*l3, 4*l3*l1])
            d1 = np.array([4*l1-1, 0, -(4*l3-1), 4*l2, -4*l2, 4*(l3-l1)]); d2 = np.array([0, 4*l2-1, -(4*l3-1), 4*l1, 4*(l3-l2), -4*l1])
            n = np.cross(d1@X[q], d2@X[q])/2; n = n if n[2] > 0 else -n; fw[q] += np.outer(N, n)/3
    p = 4500/fw[:, 2].sum(); fw *= p; fw[:, :2] /= float((fw[:, :2]@(-C[0]/52))[(X[:, :2]@C[0]) > 0].sum()/2250); hz = float((fw[:, :2]@(-C[0]/52))[(X[:, :2]@C[0]) > 0].sum()/2250); print('接觸壓力', round(p, 1), '水平/垂直', round(hz, 3))
    if load == 'vert': fw[:, :2] = 0
    wd = os.path.join(tmp, 'tet_'+tag+time.strftime('_%H%M%S')); os.makedirs(wd); w = lambda n, L: open(os.path.join(wd, n), 'w').writelines(L)
    w('n.txt', (f'N,{i+1},{a[0]:.6f},{a[1]:.6f},{a[2]:.6f}\n' for i, a in enumerate(X)))
    w('e.txt', (f"EN,{i+1},{','.join(map(str, e[:8]+1))}\nEMORE,{e[8]+1},{e[9]+1}\n" for i, e in enumerate(T)))
    r = np.hypot(X[:, 0], X[:, 1]); w('b.txt', [f'D,{i+1},ALL,0\n' for i in np.where(r > R-0.06)[0]]+[f'F,{i+1},F{a},{fw[i, j]:.8g}\n' for i in np.where(abs(fw).max(1) > 1e-9)[0] for j, a in enumerate('XYZ')])
    w('in.dat', [f"/BATCH\n/NOPR\n/PREP7\nET,1,187\nMP,EX,1,68900\nMP,PRXY,1,0.33\n/INPUT,n,txt\n/INPUT,e,txt\n/INPUT,b,txt\nFINISH\n/SOLU\nEQSLV,SPARSE\nSOLVE\nFINISH\n/POST1\nSET,LAST\n*DIM,SV,ARRAY,{len(X)}\n*VGET,SV(1),NODE,1,S,EQV\nFSUM\n*CFOPEN,res,csv\n*VWRITE,SV(1)\n(E16.8)\n*CFCLOS\nFINISH\n/EXIT,NOSAVE\n"])
    subprocess.run([os.path.join(os.environ['ANSYS261_DIR'], 'bin', 'winx64', 'ANSYS261.exe'), '-b', '-np', '2', '-dir', wd, '-j', 'tet', '-i', os.path.join(wd, 'in.dat'), '-o', os.path.join(wd, 'out.txt')], cwd=wd, timeout=1800)
    s = np.loadtxt(os.path.join(wd, 'res.csv')); top = np.argsort(-s); i = top[0]
    pk = [k for k in range(len(X)) if abs(X[k, 2]-TMAX) < 0.01 and min(abs(np.linalg.norm(X[k, :2])-43), 9) < 1]; row = dict(case='tet_'+tag, load=load, nodes=len(X), elements=len(T), vm_max=round(float(s[i]), 1), at=' '.join(f'{k:.1f}' for k in X[i]), vm_pad_inner_top=round(float(s[pk].max()), 1), vm_corner=round(float(s[[k for k in range(len(X)) if X[k, 2] > 3.5 and min(np.linalg.norm(abs(X[k, :2])-h) for h in (np.array([33.9, 52.8]), np.array([52.8, 33.9]))) < 3.5]].max()), 1), pct999=round(float(np.percentile(s[s > 0], 99.9)), 1))
    print(json.dumps(row, ensure_ascii=False), flush=True); return row
rows = []
for nm, hf, hc in [('A', 1.9, 6), ('B', 1.4, 6), ('C', 1.1, 7)]:
    M = solid(hf, hc); print(nm, '節點', len(M[0]), flush=True)
    if len(M[0]) > 127000: break
    for ld in ('wrap', 'vert'):
        rows.append(go(nm+'_'+ld, *M, ld))
        if len(sys.argv) > 4: sys.exit()
    with open(os.path.join(out, '核對_四面體.csv'), 'w', newline='', encoding='utf-8') as h: w = csv.DictWriter(h, rows[0].keys()); w.writeheader(); w.writerows(rows)
