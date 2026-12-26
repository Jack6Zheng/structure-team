"""撰寫：◆CC 2026-12-25。高窄橫梁＋高外圈方案的尺寸掃描（上方只有 PU 發泡；橫梁寬上限 18 mm，避開 CO2 氣瓶）。
用法：run_with_mkl.py sweep2.py <輸出jsonl> <第幾份> <共幾份> <清單json>"""
import sys, os, json, math, importlib.util
here = os.path.dirname(os.path.abspath(sys.argv[0])); sp_ = importlib.util.spec_from_file_location('p3', os.path.join(here, 'plate3d.py')); P = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(P)
import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
def zones(H, BW, HA, PH, HR, WR, A, SW, HF=0., CW=14., WA=None, HS=None, PW=18., PL=39.):
    """H 槽座與橫梁高、BW 橫梁寬、HA/WA/PH 受力側外圈高/寬/半角、HR/WR 其餘外圈、A 斜撐到外圈的角度、SW/HS 斜撐寬/高、HF 扇形底板厚（0=無）、CW 正中連接寬"""
    WA = WA or WR; HS = HS or H; z = [(HR, P.ring(WR)), (H, P.bar(-46*P.RD, 46*P.RD, BW))]
    for s in (0, math.pi):
        a = P.DG+s; c = P.C[0] if s == 0 else P.C[1]; e = c/52; t = np.array([-e[1], e[0]]); r = math.radians
        z += [(H, P.stad(c, PL, PW)), (HA, P.ring(WA).intersection(P.sector(40, P.RO+4, a-r(PH), a+r(PH)))), (HS, P.bar(56*e, 80*e, CW))]
        for q in (-1, 1): b = a+q*r(A); z.append((HS, P.bar(49*e+q*(PL/2-6)*t, 80*np.array([math.cos(b), math.sin(b)]), SW)))
        if HF: z.append((HF, P.sector(50, P.RO, a-r(A), a+r(A))))
    return z+[(HR if HR < 5 else 4., Point(*w).buffer(7, 24)) for w in P.WIRE]+[(HR if HR < 5 else 4., P.bar(np.array(w)*.97, np.array(w)*1.25, 8)) for w in P.WIRE]
def evaluate(d, hf=2.0, hc=3.4, fr=4., tg=.2):
    hs, up = P.make(zones(**{k: v for k, v in d.items() if k != 'FR'}), d.get('FR', fr)); M = P.solid(hs, up, hf, hc); r = P.run('x', *M[:3], tg=tg); return dict(d, mass_g=round(M[3], 1), **{k: r[k] for k in ('vm_max', 'at', 'vm_999', 'disp', 'glue_area', 'tau_5deg', 'tau_peak', 'peel_5deg', 'peel_1mm', 'nodes')}), M, (hs, up)
if __name__ == '__main__':
    out, i, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    for d in json.load(open(sys.argv[4]))[i::n]:
        try: r = evaluate(d)[0]
        except Exception as e: r = dict(d, error=repr(e)[:160])
        open(out, 'a', encoding='utf-8').write(json.dumps(r, ensure_ascii=False)+'\n')
