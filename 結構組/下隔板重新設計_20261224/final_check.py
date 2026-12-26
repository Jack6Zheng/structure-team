"""撰寫：◆CC 2026-12-25。定案候選的穩健性檢查、STEP 與外形圖。用法：run_with_mkl.py final_check.py <輸出資料夾>"""
import sys, os, json, importlib.util
here = os.path.dirname(os.path.abspath(sys.argv[0])); sp_ = importlib.util.spec_from_file_location('s2', os.path.join(here, 'sweep2.py')); sys.argv[0] = os.path.join(here, 'sweep2.py'); S2 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(S2); P = S2.P; out = sys.argv[1]
B = dict(H=14., BW=10., HA=14., PH=50., HR=4., WR=3., A=40., SW=5., HF=0., CW=6., PW=18., FR=5.)
hs, up = P.make(S2.zones(**{k: v for k, v in B.items() if k != 'FR'}), B['FR'])
if len(sys.argv) > 2 and sys.argv[2] == 'draw':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; plt.rcParams['font.family'] = ['Microsoft JhengHei']; plt.rcParams['axes.unicode_minus'] = False
    fig, ax = plt.subplots(figsize=(8, 7)); col = {4.: '#cfe0ee', 14.: '#1f5f8b'}
    for h in hs:
        for g in P.geoms(up[h].intersection(P.disk).difference(P.slots).difference(P.wires)):
            from matplotlib.path import Path; from matplotlib.patches import PathPatch; import numpy as np
            v, c = [], []
            for r in [g.exterior, *g.interiors]: q = np.array(r.coords); v += list(q); c += [1]+[2]*(len(q)-2)+[79]
            ax.add_patch(PathPatch(Path(v, c), fc=col.get(h, '#999'), ec='k', lw=.5))
    for x in (-30, 30): ax.add_patch(plt.Circle((x, 0), 11, fc='none', ec='#c2410c', ls='--')); 
    ax.text(30, -16, 'CO2 氣瓶（上方）', color='#c2410c', ha='center', fontsize=9); [ax.plot([], [], 's', c=col[h], label=f'{h:.0f} mm 高', ms=12) for h in hs]; ax.legend(loc='upper left'); ax.set_xlim(-80, 80); ax.set_ylim(-80, 80); ax.set_aspect('equal'); ax.set_title('下隔板候選設計（由上往下看，單位 mm）'); fig.savefig(os.path.join(out, '候選設計外形.png'), dpi=110)
    import gmsh; w0 = gmsh.model.mesh.generate; gmsh.model.mesh.generate = lambda *a: (gmsh.write(os.path.join(out, '候選設計.step')), w0(*a)); M = P.solid(hs, up, 2.0, 3.4); print('STEP 質量', round(M[3], 1)); sys.exit()
def one(nm, hf=2., hc=3.4, tg=.2, et=18000., tube=True):
    P.ETUBE = et; M = P.solid(hs, up, hf, hc); r = P.run(nm, *M[:3], tg=tg, tube=tube); r['mass_g'] = round(M[3], 1); print(json.dumps(r, ensure_ascii=False), flush=True); open(os.path.join(out, '候選設計_檢查.jsonl'), 'a', encoding='utf-8').write(json.dumps(r, ensure_ascii=False)+'\n')
one('基準'); one('中網格', 1.6, 2.8); one('細網格', 1.35, 2.4); one('膠厚0.15', tg=.15); one('膠厚0.25', tg=.25); one('管模數10GPa', et=10000.); one('管模數30GPa', et=30000.); one('管壁剛性', tube=False)
