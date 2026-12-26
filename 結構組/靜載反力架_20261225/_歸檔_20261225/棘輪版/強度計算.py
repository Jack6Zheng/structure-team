"""撰寫：◆CC 2026-12-25。靜載反力架手算。用法：專案 .venv 的 python 強度計算.py"""
from math import pi, asin, degrees, exp, sqrt
from 治具尺寸 import *
E, FY, F88 = 2.0e5, 245., 640.          # 一般結構鋼 STKR400／SS400、8.8 級螺桿
I = (B**4-(B-2*T)**4)/12; A = B*B-(B-2*T)**2; Z = I/(B/2)
root = lambda d, p: pi*(d-1.2269*p)**3/32
mu = .15; r = exp(-mu*pi)
arc = degrees(asin((CY-B/2)/(TO/2-1)))*2   # 管端每側沒有橫梁支撐的角度
gap = 2*CY-B
print(f"方管 {B:.0f}x{B:.0f}x{T}: A {A:.0f} mm2, I {I:.3g} mm4, Z {Z:.0f} mm3")
for nm, P in (("驗收 4.50 kN", 4500.), ("架子試拉 5.63 kN", 5625.), ("吊秤滿量程 9.81 kN", 9810.)):
    print(f"\n== {nm}")
    def out(n, s, lim): print(f"  {n:<26}{s:7.1f} MPa  容許 {lim:.0f}  SF {lim/s:.2f}")
    out("壓板端橫梁（當中央集中）", P/2*2*CX/4/Z, FY)
    p = P*arc/360; b = 40.
    out("壓板無支撐段（帶寬 40）", p*gap/4/(b*PT**2/6), FY)
    Th = P/(1+r)                          # 棘輪側單股，套管不轉的最壞情況
    R1 = (Th*(CY+BY)+(P-Th)*(CY-BY))/(2*CY)   # 受力較大的一支橫梁
    Zn = (I-2*CLH*T*((B-T)/2)**2)/(B/2)       # 扣掉 M8 孔
    out("錨端橫梁（扣孔）", R1/2*(CX-VX)/Zn, FY)
    out("錨端立柱（扣孔）", Th/2*(CY-BY)/Zn, FY)
    out("M16 錨桿（牙底）", Th*((2*VX-B)/4-50/8)/root(16, 2), F88)
    out("錨桿孔壁承壓", Th/2/(2*BAR*T), FY)
    out("M20 滾輪螺栓（牙底）", (P*(YG+YP)/4-P*50/8)/root(20, 2.5), F88)
    out("M20 卸扣端螺栓（牙底）", (P*(YG+YP)/4-P*16/8)/root(20, 2.5), F88)
    out("夾板淨斷面", P/(2*(YW-21)*YP), FY)
    pc = R1/2; cr = pi**2*E*I/LC**2
    print(f"  柱：最大一支 {pc:.0f} N，挫屈 {cr:.0f} N，SF {cr/pc:.0f}")
    print(f"  棘輪側單股 {P/2:.0f} N（無摩擦）到 {Th:.0f} N（摩擦 0.15，{Th/9.81:.0f} kgf）")
    db = P/2*(2*CX)**3/(48*E*I); dp = p*gap**3/(48*E*b*PT**3/12)
    print(f"  撓度：橫梁中央 {db:.3f} mm；壓板無支撐段多 {dp:.4f} mm；管子自身壓縮 {P*(TL-DZ)/(18000*pi*(TO**2-TI**2)/4):.3f} mm")
leg = (STRAP-2*SR)/2; ap = sqrt(leg**2-SR**2)
print(f"\n扁帶 {STRAP:.0f} mm：頂點離隔板 {ap:.0f} mm，每側傾角 {degrees(asin(SR/leg)):.1f} 度")
z = ap-(TL-DZ); s = z+80+SCALE[2]+60+YS
print(f"頂點 z {z:.0f}；滾輪中心 z {s:.0f}；錨桿 z {ZA:.0f}；棘輪可用長度 {ZA-s:.0f} mm")
bar = 2*LC+2*LB+VL; print(f"方管每支 6 m 切 2 柱 2 梁 1 立柱共 {bar:.0f} mm，要 2 支；鋼管重 {2*bar*A*7.85e-6:.1f} kg，壓板 {(LB*PW-pi*HOLE**2/4)*PT*7.85e-6:.1f} kg")
