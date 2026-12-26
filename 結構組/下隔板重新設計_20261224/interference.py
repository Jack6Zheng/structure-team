"""撰寫：◆CC 2026-12-25。新隔板干涉檢查：零件位置取自 Fusion「釋放機構_下隔板繞扁帶_20261117」量測，板底 z=13.1 mm。用法：run_with_mkl.py interference.py"""
import sys, os, importlib.util
here = os.path.dirname(os.path.abspath(sys.argv[0])); sp_ = importlib.util.spec_from_file_location('s2', os.path.join(here, 'sweep2.py')); sys.argv[0] = os.path.join(here, 'sweep2.py'); S2 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(S2); P = S2.P
from shapely.geometry import Point
hs, up = P.make(S2.zones(14., 10., 14., 50., 4., 3., 40., 5., 0., 6., PW=18.), 5.)
for h in hs:
    g = up[h].intersection(P.disk).difference(P.slots).difference(P.wires)
    for x in (-30, 30): print(f'{h:.0f} mm 高的區域（頂面 z={13.1+h:.1f}）到 CO2 氣瓶 x={x}（瓶底 z=21.1）水平間隙 {g.distance(Point(x, 0).buffer(11)):.1f} mm')
for n, w in (('BROWN', (-38.3, 50.3)), ('RED', (-39, 49)), ('ORANGE', (-39.7, 47.7))): print('伺服線', n, '到板', round(up[hs[0]].difference(P.wires).distance(Point(*w).buffer(.6)), 1), 'mm')
