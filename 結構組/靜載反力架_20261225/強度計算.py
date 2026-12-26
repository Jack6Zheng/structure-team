"""撰寫：◆CC 2026-12-25。最省版手算。用專案 .venv 的 python 執行。"""
from math import pi, asin, degrees, sqrt
from 治具尺寸 import *
E, FY, F88 = 2.0e5, 245., 640.
I = (B**4-(B-2*T)**4)/12; A = B*B-(B-2*T)**2; Z = I/(B/2)
arc = degrees(asin((CY-B/2)/(TO/2-1)))*2; gap = 2*CY-B
for nm, P in (("驗收 4.50 kN", 4500.), ("試拉 5.63 kN", 5625.), ("吊秤滿量程 9.81 kN", 9810.)):
    print(f"\n== {nm}")
    def out(n, s, lim): print(f"  {n:<24}{s:7.1f} MPa  容許 {lim:.0f}  SF {lim/s:.2f}")
    out("兩端橫梁（當中央集中）", P/2*2*CX/4/Z, FY)
    out("壓板無支撐段（帶寬 40）", P*arc/360*gap/4/(40*PT**2/6), FY)
    out("錨板（跨距取梁中心，保守）", P*2*CY/4/((AX-SCRH)*PT**2/6), FY)
    out("M20 螺桿拉力（8.8 級）", P/245, F88)
    print(f"  吊環螺帽 {P/9.81:.0f} kgf，額定 630 kgf 時占 {P/9.81/630*100:.0f}%")
    cr = pi**2*E*I/LC**2; print(f"  柱 {P/4:.0f} N，挫屈 {cr:.0f} N，SF {cr/(P/4):.0f}")
    print(f"  螺帽扭矩約 {.2*.020*P:.0f} N·m（係數 0.2）；橫梁撓度 {P/2*(2*CX)**3/(48*E*I):.3f} mm")
leg = (STRAP-2*SR)/2; ap = sqrt(leg**2-SR**2)-(TL-DZ)
print(f"\n扁帶每側傾角 {degrees(asin(SR/leg)):.1f} 度，頂點 z {ap:.0f}")
for n, s in (("DINO", SCALE[2]), ("JBS", JBS)):
    e = ap+MAI+s+SHK+EYE; print(f"{n}：吊環螺帽 z {e:.0f}，到橫梁還有 {Z2-e:.0f} mm 拉緊行程")
print(f"方管 {4*LC+4*LB:.0f} mm，加鋸縫約 {4*LC+4*LB+8*3:.0f}；重 {(4*LC+4*LB)*A*7.85e-6:.1f} kg；鋼板 {((LB*PW-pi*HOLE**2/4)+AX*AY)*PT*7.85e-6:.1f} kg")
print(f"全長（含試片）約 {TL+ZP+PT+40:.0f} mm")
