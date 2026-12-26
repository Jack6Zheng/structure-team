# -*- coding: utf-8 -*-
"""回收組 剪力銷、傘系、浮力核算（只用標準函式庫）。

撰寫：◆CC 2026-12-22
用法：python 回收組_剪力銷與傘系核算_20261222.py
輸出同時寫到同資料夾的 .txt。輸入出處寫在各行註解；EST 為估計或假設。
"""
import math
import os

G = 9.807
out = []


def p(s=""):
    out.append(s)
    print(s)


def isa_T(z):
    return 288.15 - 0.0065 * z


def isa_p(z):
    return 101325.0 * (isa_T(z) / 288.15) ** 5.25588


def isa_rho(z):
    return isa_p(z) / (287.053 * isa_T(z))


# ---------- 1 傘系 ----------
CD = 0.72                              # 假設值，無獨立出處
S_D = math.pi / 4 * 1.10 ** 2          # 阻力傘 1.10 m（2026-12-21 決定）
S_D_OLD = 2.12                         # 舊阻力傘 1.643 m
S_M = 6.05                             # 主傘 2.775 m
M_LAND = 27.915 - 9.0                  # V9 起飛減推進劑
M_LAND_HI = 27.915 * 1.03 - 9.0        # 起飛 +3%


def vt(m, s, z):
    return math.sqrt(2 * m * G / (isa_rho(z) * CD * s))


p("1 傘系（Cd 0.72，ISA）")
p(f"  阻力傘面積 {S_D:.4f} m2；開傘質量 {M_LAND:.3f} kg，+3% 為 {M_LAND_HI:.3f} kg")
for z in (3000, 2500, 350, 300, 0):
    p(f"  只有阻力傘 z={z:4d} m：{vt(M_LAND, S_D, z):.1f} m/s，+3% {vt(M_LAND_HI, S_D, z):.1f} m/s")
p(f"  兩傘合計 z=0：{vt(M_LAND, S_D + S_M, 0):.2f} m/s，+3% {vt(M_LAND_HI, S_D + S_M, 0):.2f} m/s")
p(f"  只有主傘 z=0：{vt(M_LAND, S_M, 0):.2f} m/s")


def cx(v, z, s):
    return 1.7 * 0.5 * isa_rho(z) * v * v * CD * s / 1000


for v, tag in ((21.3, "V9"), (21.8, "+3%")):
    f = cx(v, 300, S_M)
    p(f"  主傘 {tag} 相對空速 {v} m/s：{f:.2f} kN，2 倍 {2 * f:.2f} kN（模擬 4.02／4.20）")
v_max = math.sqrt(2.20e3 / (1.7 * 0.5 * isa_rho(300) * CD * S_M))
p(f"  主傘 2 倍剛好 4.40 kN 時的相對空速 {v_max:.1f} m/s")
p(f"  主傘 Cd 固定 0.72，阻力傘 Cd 低於 {CD * (21.3 / v_max) ** 2:.3f}（V9）或 {CD * (21.8 / v_max) ** 2:.3f}（+3%）就超過 4.40 kN")
for f0, lab in ((4.02, 'V9'), (4.20, '+3%')):
    p(f"  阻力傘 Cd 0.65（計時器掃描下限）、主傘 Cd 0.72，{lab}：主傘 2 倍約 {f0 * CD / 0.65:.2f} kN")
v_dmax = math.sqrt(2.20e3 / (1.7 * 0.5 * isa_rho(3000) * CD * S_D))
p(f"  阻力傘 2 倍剛好 4.40 kN 時的相對空速（3,000 m）{v_dmax:.1f} m/s")
p(f"  1.10 m 傘重按面積換算 {656 * S_D / S_D_OLD:.0f} g（EST，舊傘 656 g 為換算值，待實秤）")

# ---------- 2 剪力銷下限 ----------
D_IN = 0.150                           # 內徑，加壓空間直徑上限 150 mm
A = math.pi / 4 * D_IN ** 2
p()
p("2 剪力銷總剪斷力下限")
p(f"  受壓面積 {A * 1e4:.1f} cm2；起飛時密封（CO2 子空間不開孔）")
CASES = ((3071, "C-10 舊輸入"), (3163.1, "V9 無風"), (3214.9, "V9 最高（順風 4 m/s）"))
for z, tag in CASES:
    f = (isa_p(0) - isa_p(z)) * A
    p(f"  壓差力 {tag} {z:.0f} m：{(isa_p(0) - isa_p(z)) / 1000:.1f} kPa，{f:.0f} N，1.5 倍 {1.5 * f / 1000:.2f} kN")
F_AP = (isa_p(0) - isa_p(3214.9)) * A

M_FWD = 3.68                           # 鼻錐＋航電＋CO2 機構，結構組浮力計算 L109
CD_BODY = 0.538                        # FMEA v1 E21 校正值
A_BODY = math.pi / 4 * 0.154 ** 2
z_bo, v_bo = 1415.9, 236.7             # 燃畢高度與速度，飛行模擬重跑紀錄 L114
D_bo = 0.5 * isa_rho(z_bo) * v_bo ** 2 * CD_BODY * A_BODY
F_dr_bo = D_bo / M_LAND * M_FWD
F_p_bo = (isa_p(0) - isa_p(z_bo)) * A
v_mx, z_mx = 308.4, 712.8              # 最大速度（起飛 -3%）與其高度；此時推力仍在，只當上界
D_mx = 0.5 * isa_rho(z_mx) * v_mx ** 2 * CD_BODY * A_BODY
F_dr_mx = D_mx / M_LAND * M_FWD
p(f"  阻力分離力（忽略前段自身阻力，偏大）：燃畢 {F_dr_bo:.0f} N；最大速度上界 {F_dr_mx:.0f} N")
p(f"  工況甲 燃畢：壓差 {F_p_bo:.0f} + 分離 {F_dr_bo:.0f} = {F_p_bo + F_dr_bo:.0f} N，1.5 倍 {1.5 * (F_p_bo + F_dr_bo) / 1000:.2f} kN")
p(f"  工況乙 最高點：只有壓差 {F_AP:.0f} N，1.5 倍 {1.5 * F_AP / 1000:.2f} kN")
F_SUM = F_AP + F_dr_mx
p(f"  工況丙 兩個峰值相加（ICD IF-M-09 寫法）：{F_SUM:.0f} N，1.5 倍 {1.5 * F_SUM / 1000:.2f} kN")
F_LOW = 1.05e3
p(f"  採用下限 {F_LOW / 1000:.2f} kN（工況丙取上）")

# ---------- 3 上限 ----------
p()
p("3 上限（16 g CO2，0.364 mol，220 K，理想氣體，未計漏氣）")
N_CO2 = 16.0 / 44.01


def f_co2(vol_l, t=220.0):
    return N_CO2 * 8.314 * t / (vol_l / 1000) * A


for v in (2.0, 2.65, 3.5, 5.0, 8.0):
    p(f"  加壓空間 {v:.2f} L：推力 {f_co2(v) / 1000:.2f} kN，剪斷力上限 {f_co2(v) / 1500:.2f} kN")
F_HIGH = 2.95e3                        # 需求 REC.10 現值；上列 2.65 L 算得 2.96，取 2.95

# ---------- 4 銷數 ----------
D3, D4 = 2.387, 3.141                  # ISO 外螺紋小徑 mm
A3, A4 = math.pi / 4 * D3 ** 2, math.pi / 4 * D4 ** 2
D440 = 0.0813 * 25.4                   # 4-40 UNC 小徑
TAU_440 = 50 * 4.44822 / 2 / (math.pi / 4 * D440 ** 2)   # 廠商雙剪 50 lb 換單剪
p()
p("4 銷數（單剪，剪在螺紋小徑）")
p(f"  M3 小徑面積 {A3:.2f} mm2；M4 {A4:.2f} mm2；4-40 尼龍螺絲資料反推 tau {TAU_440:.0f} MPa")
TAUS = (TAU_440, 45.0, 65.0)
p("  每支 M3：" + "、".join(f"tau {t:.0f} 為 {t * A3:.0f} N" for t in TAUS))
p("  每支 M4：" + "、".join(f"tau {t:.0f} 為 {t * A4:.0f} N" for t in TAUS))
for name, a, ns in (("M3", A3, (4, 5, 6, 8, 10)), ("M4", A4, (3, 4, 5, 6))):
    for n in ns:
        f = [n * t * a / 1000 for t in TAUS]
        ok45 = f[1] * 1000 >= F_LOW and f[2] * 1000 <= F_HIGH
        ok33 = f[0] * 1000 >= F_LOW and f[2] * 1000 <= F_HIGH
        vmax = f_co2(1.0) / (1.5 * f[2] * 1000)
        p(f"  {name} x{n:2d}：{f[0]:.2f}／{f[1]:.2f}／{f[2]:.2f} kN；"
          f"tau 45-65 {'過' if ok45 else '不過'}；tau 33-65 {'過' if ok33 else '不過'}；"
          f"容積須 <= {vmax:.2f} L")

p()
p("5 由實測定支數：每支（平均-3s）>= 下限/n，每支（平均+3s）<= 上限/n")
for n in (4, 5, 6, 8, 10):
    p(f"  n={n:2d}：下限 {F_LOW / n:.0f} N（{F_LOW / n / G:.1f} kgf），上限 {F_HIGH / n:.0f} N（{F_HIGH / n / G:.1f} kgf）")
p(f"  整圈總剪斷 {F_LOW / G:.0f} 至 {F_HIGH / G:.0f} kgf")

# ---------- 6 浮力 ----------
p()
p("6 浮力")
VT = 21.75                             # 結構組浮力計算 2026-12-18 版，酬載艙不密封
p(f"  排水 {VT:.2f} L，浮力 {VT * 1.025:.2f} kgf；著水 {M_LAND:.3f} kg，淨浮力 {VT * 1.025 - M_LAND:+.2f} kgf")
for tag, req in (("官方 V9", M_LAND / 1.025), ("A 案", 19.017 / 1.025), ("設計值", 19.6)):
    p(f"  對{tag} {req:.2f} L：餘 {VT - req:+.2f} L（{(VT / req - 1) * 100:+.1f}%）")

# ---------- 7 熔斷元件電氣（EST） ----------
p()
p("7 鎳鉻 80 30 AWG 熱線（EST，待 VP-08 實測）")
RHO = 1.09e-6
d30 = 0.2546e-3
r_m = RHO / (math.pi / 4 * d30 ** 2)
for L in (20, 30, 40):
    r = r_m * L / 1000
    p(f"  長 {L} mm：{r:.2f} ohm；" + "、".join(f"{i:.1f} A 為 {i * i * r:.1f} W／{i * r:.1f} V" for i in (1.5, 2.0, 2.5)))

with open(os.path.splitext(os.path.abspath(__file__))[0] + ".txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out) + "\n")
