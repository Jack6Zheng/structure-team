"""撰寫：◆CC 2026-12-25。新下隔板尺寸掃描：中央橫梁＋槽座＋兩側扇形＋薄外圈。用法：run_with_mkl.py sweep.py <輸出csv> <第幾份> <共幾份> [清單檔]"""
import sys, os, json, math, itertools, importlib.util, traceback
here = os.path.dirname(os.path.abspath(sys.argv[0])); sp_ = importlib.util.spec_from_file_location('p3', os.path.join(here, 'plate3d.py')); P = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(P)
from shapely.geometry import Point
def zones(H, BW, TH, HF, HR=3., WR=6., HB=None, W2=None, RI=50.):
    """H 槽座高、BW/HB 橫梁寬/高、TH 扇形半角、HF 扇形高、RI 扇形內半徑、HR/WR 其餘外圈高/寬"""
    HB = HB or H; z = [(HR, P.ring(WR)), (HB, P.bar(-46*P.RD, 46*P.RD, BW))]
    for s in (0, math.pi):
        a = P.DG+s; c = P.C[0] if s == 0 else P.C[1]; z += [(H, P.stad(c, 39, 18)), (HF, P.sector(RI, P.RO, a-math.radians(TH), a+math.radians(TH)))]
    return z+[(HR, Point(*w).buffer(7, 24)) for w in P.WIRE]
def evaluate(d, hf=2.0, hc=3.6, fr=5.):
    hs, up = P.make(zones(**d), fr); M = P.solid(hs, up, hf, hc); r = P.run('x', *M[:3]); return dict(d, mass_g=round(M[3], 1), **{k: r[k] for k in ('vm_max', 'at', 'vm_999', 'disp', 'glue_area', 'tau_5deg', 'tau_peak', 'peel_5deg', 'peel_1mm', 'nodes')}), M, (hs, up)
if __name__ == '__main__':
    out, i, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); L = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else [dict(H=h, BW=b, TH=t, HF=f*h) for h, b, t, f in itertools.product((8., 9., 10.), (16., 28., 40.), (28., 42.), (1., .6))]
    for d in L[i::n]:
        try: r = evaluate(d)[0]
        except Exception as e: r = dict(d, error=repr(e)[:120])
        open(out, 'a', encoding='utf-8').write(json.dumps(r, ensure_ascii=False)+'\n')
