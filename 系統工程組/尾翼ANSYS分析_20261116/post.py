import sys, math
sys.stdout.reconfigure(encoding="utf-8")
Xt, Xc, Yt, Yc, S = 1500e6, 1500e6, 40e6, 246e6, 68e6     # T300/5208 typical
F1, F2 = 1/Xt-1/Xc, 1/Yt-1/Yc; F11, F22, F66 = 1/(Xt*Xc), 1/(Yt*Yc), 1/S**2; F12 = -0.5*math.sqrt(F11*F22)
def tw(s1, s2, t):
    a = F11*s1*s1 + F22*s2*s2 + F66*t*t + 2*F12*s1*s2; b = F1*s1 + F2*s2
    return (-b + math.sqrt(b*b + 4*a)) / (2*a) if a > 0 else float("inf")   # strength ratio R (load factor to failure)
cal_b, cal_t = 141.59/162.2846, 349.09/367.8128
def flutter(fb, ft, cr, ct):
    c = cr - (cr-ct)*0.75; b = c/2; mu = 1600*0.00313*c/(math.pi*1.225*b*b)
    return b*2*math.pi*ft*math.sqrt(mu*(1-(fb/ft)**2)/3)
cases = {"val_old2": ("二審尾翼＋二審鋪層", .30, .11), "new_old2": ("新尾翼＋二審鋪層", .20, .07), "new_new": ("新尾翼＋新鋪層", .20, .07)}
for j, (name, cr, ct) in cases.items():
    f = [float(x) for x in open(f"{j}_freq.csv").read().split()]
    lines = open(f"{j}_stress.csv").read().splitlines()
    uz = max(abs(float(v)) for v in lines[0].split(","))
    Rmin, where = float("inf"), None; layer = None; smax = 0
    for ln in lines[1:]:
        if ln.startswith("L"):
            k, pos = ln[1:].split(","); layer = (int(float(k)), "上" if float(pos) else "下"); continue
        s1, s2, t = (float(v) for v in ln.split(","))
        r = tw(s1, s2, t); smax = max(smax, abs(s1))
        if r < Rmin: Rmin, where = r, (layer, s1/1e6, s2/1e6, t/1e6)
    fb, ft = f[0]*cal_b, f[1]*cal_t
    V = flutter(fb, ft, cr, ct)
    print(f"{name}: 原始 {f[0]:.1f}/{f[1]:.1f} Hz → 校正 {fb:.0f}/{ft:.0f} Hz | 顫振 {V:.0f} m/s SF {V/299.1:.2f} | 翼梢位移 {uz*1000:.2f} mm | "
          f"Tsai-Wu 強度比 {Rmin:.1f}（第 {where[0][0]} 層{where[0][1]}面，σ1 {where[1]:.0f} σ2 {where[2]:.1f} τ12 {where[3]:.1f} MPa）| 纖維向最大 {smax/1e6:.0f} MPa")
