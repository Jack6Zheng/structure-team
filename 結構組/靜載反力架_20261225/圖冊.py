"""撰寫：◆CC 2026-12-25。產生 A3 圖冊 PDF。先 cad run 投影.py，再用專案 .venv 的 python 執行本檔。
尺寸取自 治具尺寸.py，投影取自 投影.json。"""
import json, math, os, subprocess
from pathlib import Path
from 治具尺寸 import *

HERE = Path(__file__).parent
V = json.loads((HERE / "投影.json").read_text(encoding="utf-8"))
OUT = HERE / "靜載反力架_設計圖冊_20261225.pdf"
TOTAL = 12
leg = (STRAP - 2 * SR) / 2
APEX = math.sqrt(leg**2 - SR**2) - (TL - DZ)
S0 = APEX + MAI; S1 = S0 + SCALE[2]; ZE = S1 + SHK + EYE; ENDZ = ZP + 16; OUT0 = ZP + PT
GY0 = 67.5 - 200                       # 擋板底，也是地面
n1 = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")


class Page:
    def __init__(s, no, title, code, scale, mat="", qty=""):
        s.e, s.no, s.title, s.code, s.scale, s.mat, s.qty = [], no, title, code, scale, mat, qty

    def add(s, x): s.e.append(x)
    def line(s, x1, y1, x2, y2, c="k"): s.add(f'<line class="{c}" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}"/>')
    def rect(s, x, y, w, h, c="k", r=0): s.add(f'<rect class="{c}" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r:.2f}"/>')
    def circ(s, x, y, r, c="k"): s.add(f'<circle class="{c}" cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}"/>')

    def text(s, x, y, t, size=3.2, a="start", c="", rot=0):
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ""
        s.add(f'<text class="{c}" x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{a}"{tr}>{t}</text>')

    def para(s, x, y, rows, size=3.2, lead=5):
        for i, r in enumerate(rows): s.text(x, y + i * lead, r, size)

    def poly(s, L, ox, oy, k, c):
        d = "".join("M" + "L".join(f"{ox + p[0] * k:.2f} {oy - p[1] * k:.2f}" for p in l) for l in L)
        s.add(f'<path class="{c}" d="{d}"/>')

    def arrow(s, x, y, dx, dy):
        n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
        s.add(f'<path class="ar" d="M{x:.2f} {y:.2f}L{x - 2.2 * dx - .45 * dy:.2f} {y - 2.2 * dy + .45 * dx:.2f}L{x - 2.2 * dx + .45 * dy:.2f} {y - 2.2 * dy - .45 * dx:.2f}Z"/>')

    def dh(s, x1, x2, yf, yd, t):
        """水平尺寸：yf 是圖形邊，yd 是尺寸線。"""
        x1, x2 = sorted((x1, x2)); g = 1 if yd > yf else -1
        for x in (x1, x2): s.line(x, yf + g, x, yd + 1.5 * g, "d")
        small = x2 - x1 < 9
        if small:
            s.line(x1 - 5, yd, x2 + 5, yd, "d"); s.arrow(x1, yd, 1, 0); s.arrow(x2, yd, -1, 0); s.text(x2 + 6, yd + 1.1, t, 3.2)
        else:
            s.line(x1, yd, x2, yd, "d"); s.arrow(x1, yd, -1, 0); s.arrow(x2, yd, 1, 0); s.text((x1 + x2) / 2, yd - 1, t, 3.2, "middle")

    def dv(s, y1, y2, xf, xd, t):
        y1, y2 = sorted((y1, y2)); g = 1 if xd > xf else -1
        for y in (y1, y2): s.line(xf + g, y, xd + 1.5 * g, y, "d")
        if y2 - y1 < 9:
            s.line(xd, y1 - 5, xd, y2 + 5, "d"); s.arrow(xd, y1, 0, 1); s.arrow(xd, y2, 0, -1); s.text(xd + 1.5, y2 + 5, t, 3.2)
        else:
            s.line(xd, y1, xd, y2, "d"); s.arrow(xd, y1, 0, -1); s.arrow(xd, y2, 0, 1); s.text(xd - 1, (y1 + y2) / 2, t, 3.2, "middle", rot=-90)

    def lead(s, x, y, tx, ty, t, a="start"):
        s.line(x, y, tx, ty, "d"); s.arrow(x, y, x - tx, y - ty)
        g = 1 if a == "start" else -1
        s.line(tx, ty, tx + 3 * g, ty, "d"); s.text(tx + 4 * g, ty + 1.1, t, 3.2, a)

    def ball(s, x, y, bx, by, n):
        s.line(x, y, bx, by, "d"); s.circ(x, y, .6, "dot"); s.circ(bx, by, 3.6, "ball"); s.text(bx, by + 1.25, str(n), 3.4, "middle", "b")

    def cm(s, x, y, r):
        s.line(x - r - 2, y, x + r + 2, y, "cl"); s.line(x, y - r - 2, x, y + r + 2, "cl")

    def html(s):
        t = []
        s2, s.e = s.e, t
        s.rect(10, 10, 400, 277, "fr")
        s.rect(230, 263, 180, 24, "fr")
        for x in (296, 340, 376): s.line(x, 263, x, 287, "fr2")
        s.line(296, 275, 410, 275, "fr2")
        s.text(233, 273, s.title, 5, c="b"); s.text(233, 282, "靜載反力架（最省版）　RAPTOR 結構組", 3)
        for x, y, k, v in ((298, 263, "圖號", s.code), (298, 275, "材料", s.mat), (342, 263, "比例", s.scale), (342, 275, "數量", s.qty),
                           (378, 263, "頁次", f"{s.no}／{TOTAL}"), (378, 275, "版次與日期", "B　2026-12-25")):
            s.text(x, y + 3.6, k, 2.4, c="m"); s.text(x, y + 9.4, v, 3.1)
        s.text(226, 285, "單位 mm　第三角法　未註公差 ISO 2768-m　設計圖，未製作、未試拉", 2.6, "end", "m")
        s.e = s2
        return '<svg viewBox="0 0 420 297">' + "".join(t + s2) + "</svg>"


def table(p, x, y, widths, rows, h=6.4, size=3):
    W = sum(widths); p.rect(x, y, W, h, "th")
    for r, row in enumerate(rows):
        yy = y + r * h
        if r and r % 2 == 0: p.rect(x, yy, W, h, "zb")
        p.line(x, yy + h, x + W, yy + h, "tl"); xx = x
        for w, c in zip(widths, row):
            p.text(xx + 1.6, yy + h / 2 + 1.1, c, size, c="thx" if r == 0 else ""); xx += w


# ── 1 總組立圖 ──
def p1():
    p = Page(1, "總組立圖", "SLF-00", "1:6", "見零件表", "1 座"); k = 1 / 6; ox = 72
    X = lambda z: ox + z * k
    oy = 88; p.text(26, 22, "上視圖", 4, c="b")
    p.poly(V["top"]["hid"], ox, oy, k, "h"); p.poly(V["top"]["vis"], ox, oy, k, "k")
    p.dh(X(-TL), X(0), oy - 77 * k, 28, n1(TL)); p.dh(X(Z1), X(Z2), oy - 195 * k, 40, f"柱 {n1(LC)}"); p.dh(X(0), X(ENDZ - 4), oy - 195 * k, 28, n1(ENDZ - 4))
    p.dv(oy - LB / 2 * k, oy + LB / 2 * k, X(0), 60, n1(LB))
    p.text(26, 146, "側視圖", 4, c="b"); oy = 196; Y = lambda y: oy - y * k
    p.poly(V["side"]["hid"], ox, oy, k, "h"); p.poly(V["side"]["vis"], ox, oy, k, "k")
    p.line(X(-300), Y(GY0), X(1400), Y(GY0), "gd")
    xe = ZE + 1 + SCRL
    p.dh(X(-TL), X(xe), Y(GY0) + 1, 230, f"全長約 {xe + TL:.0f}"); p.dv(Y(0), Y(GY0), X(-TL), 24, f"{n1(-GY0)}")
    p.dv(Y(267.5), Y(GY0), X(ENDZ), 304, "400")
    ox2 = 358; p.text(312, 22, "錨端視圖", 4, c="b"); oy = 82
    p.poly(V["anchor_end"]["vis"], ox2, oy, k, "k")
    p.dh(ox2 - 300 * k, ox2 + 300 * k, oy + 132 * k, 114, "600"); p.dh(ox2 - CX * k, ox2 + CX * k, oy - 62.5 * k, 32, n1(2 * CX)); p.dv(oy - CY * k, oy + CY * k, ox2 + CX * k, 402, n1(2 * CY))
    p.text(312, 146, "壓板端視圖", 4, c="b"); oy = 196
    p.poly(V["plate_end"]["vis"], ox2, oy, k, "k")
    p.lead(X(-150), 196 - 60 * k, 40, 168, "試片"); p.lead(X(560), 196 - 60 * k, 175, 160, "吊秤"); p.lead(X(OUT0 + 12), 196 - 12 * k, 276, 162, "轉這裡")
    p.text(16, 243, "技術要求", 3.8, c="b")
    p.para(16, 249, ["1. 使用上限 5.88 kN（600 kgf）。驗收載荷 4.50 kN（458.9 kgf），架子試拉 5.63 kN（574 kgf）。",
                     "2. 不焊接。四支 M12 牙條只把架子夾住，不承受拉力，鎖到不晃即可。",
                     "3. 四支柱長度差 0.5 以內，兩端平且垂直。組好後，管端與壓板之間塞尺 0.1 不可塞入。",
                     "4. 吊環螺帽額定 630 kgf 以上，卸扣 3.25 t，梅隆鎖 MBS 25 kN 以上，都要有標示。",
                     "5. 試片、吊秤、卸扣、梅隆鎖的外形是簡化的，不可量圖製作。"], 3, 4.8)
    return p


# ── 2 爆炸圖 ──
def iso(x, y, z):
    c = (.62, -.62, .48); n = math.sqrt(sum(a * a for a in c)); d = [a / n for a in c]
    r = (-d[1], d[0], 0); m = math.hypot(*r[:2]); r = [a / m for a in r]
    u = (d[1] * r[2] - d[2] * r[1], d[2] * r[0] - d[0] * r[2], d[0] * r[1] - d[1] * r[0])
    w = (x, -z, y)
    return sum(a * b for a, b in zip(w, r)), sum(a * b for a, b in zip(w, u))


def p2():
    p = Page(2, "爆炸圖", "SLF-00", "1:5.6", "見零件表", "1 座"); k = 1 / 5.6; ox, oy = 262, 108
    p.poly(V["explode"]["vis"], ox, oy, k, "k")
    def b(n, pt, dx, dy):
        a, c = iso(*pt); x, y = ox + a * k, oy - c * k; p.ball(x, y, x + dx, y + dy, n)
    zc = (S0 + S1) / 2
    b(20, (0, 77, -TL / 2 - 620), 4, -16); b(1, (-150, 100, -224), -8, -18); b(2, (-130, 87, -83), -10, -18); b(3, (-170, 87, 420), -12, -20)
    b(19, (28, 12, 60), 26, 34); b(18, (0, 11, APEX + 60), 30, 36); b(17, (0, 93, zc), 6, -48); b(16, (0, 25, S1 + 25), 44, 44)
    b(15, (18, 5, ZE + 10), 50, 52); b(12, (0, 10, ZE + 160), -6, -44); b(6, (225, -110, 250), 16, 16); b(5, (-250, 267, ZP + 236), -10, -10)
    b(4, (-20, 75, ZP + PT + 330), 6, -34); b(11, (-170, 80, ENDZ + 330), -18, -14); b(10, (170, 62, ENDZ + 385), 12, 20); b(14, (0, -18, OUT0 + 403), 2, 34); b(13, (0, -14, OUT0 + 480), -14, 22)
    b(8, (170, -62, 5), 22, 16)
    p.text(16, 22, "爆炸圖：零件沿拉力方向拉開，球號對照第 3 頁零件表", 4, c="b")
    p.para(16, 262, ["看不到的件：7 柱心塞（柱兩端內）、9 聯接螺母（柱內）。", "13 的四顆 M20 螺帽位置見第 4 頁。"], 3.2)
    return p


# ── 3 零件表 ──
def p3():
    p = Page(3, "零件表與下料圖", "SLF-00", "—", "", "")
    p.text(16, 20, "零件表", 4.4, c="b")
    R = [("件號", "名稱", "規格", "數量", "來源", "圖號"),
         ("1", "壓板", f"SS400，{n1(LB)} × {n1(PW)} × 12", "1", "買，雷切", "SLF-01"),
         ("2", "橫梁", f"方管 50 × 50 × 2.3，長 {n1(LB)}", "4", "買，鋸切鑽孔", "SLF-02"),
         ("3", "柱", f"方管 50 × 50 × 2.3，長 {n1(LC)}", "4", "買，鋸切", "SLF-03"),
         ("4", "錨板", f"SS400，{n1(AX)} × {n1(AY)} × 12", "1", "買，雷切", "SLF-04"),
         ("5", "擋板", "夾板，600 × 400 × 12", "1", "買或舊料", "SLF-05"),
         ("6", "墊木", "木料，450 × 90 × 45", "2", "買或舊料", "SLF-06"),
         ("7", "柱心塞", "PETG 列印，44.4 × 44.4 × 20", "8", "自印", "SLF-07"),
         ("8", "M12 牙條", "每組 1000 加 238 接成 1238", "4 組", "買 1 m 共 5 支", "本頁"),
         ("9", "M12 聯接螺母", "長 36，外徑小於 45", "4", "買", "—"),
         ("10", "M12 螺帽", "對邊 18", "8", "買", "—"),
         ("11", "方墊片", "40 × 40 × 4，孔 13", "4", "買或自製", "—"),
         ("12", "M20 牙條", f"8.8 級為佳，長 {n1(SCRL)}", "1", "買", "—"),
         ("13", "M20 螺帽", "8 級，對邊 30", "4", "買", "—"),
         ("14", "M20 平墊片", "外徑 36 以上，厚 3", "1", "買", "—"),
         ("15", "M20 吊環螺帽", "額定 630 kgf 以上，要有標示", "1", "買", "—"),
         ("16", "弓型卸扣", "5/8 吋，額定 3.25 t，要有標示", "1", "買", "—"),
         ("17", "吊秤", "DINO TY-100，1 t，感量 0.2 kg", "1", "買", "—"),
         ("18", "梅隆鎖", "內寬 26 以上，MBS 25 kN 以上，要有標示", "1", "買", "—"),
         ("19", "扁帶", f"1000 磅尼龍帶兩股，總長 {n1(STRAP)}", "1 組", "縫製", "SLF-08"),
         ("20", "試片", "玻纖管 Ø154 × 250，隔板已膠接", "1", "結構組", "—")]
    table(p, 16, 24, [12, 30, 74, 16, 44, 20], R, 6.6)
    x = 226; p.text(x, 20, "方管下料（50 × 50 × 2.3，6 m 一支）", 4.4, c="b")
    k = 170 / 6000; xx = x; y = 30
    for i in range(4): p.rect(xx, y, LC * k, 9, "k"); p.text(xx + LC * k / 2, y + 5.6, f"柱 {n1(LC)}", 3, "middle"); xx += (LC + 3) * k
    for i in range(4): p.rect(xx, y, LB * k, 9, "k"); p.text(xx + LB * k / 2, y + 5.6, "梁", 3, "middle"); xx += (LB + 3) * k
    p.rect(x, y, 170, 9, "h")
    p.text(x, y + 15, f"柱 4 × {n1(LC)} 加 梁 4 × {n1(LB)} 共 {4 * LC + 4 * LB:.0f}，8 道鋸縫各抓 3，剩約 {6000 - 4 * LC - 4 * LB - 24:.0f}。試拉用的 200 一段要另外找。", 3)
    p.text(x, 62, "M12 牙條下料（1 m，5 支）", 4.4, c="b"); k = 170 / 1000
    p.rect(x, 68, 170, 5, "k"); p.text(x + 85, 71.6, "1000，不切，4 支", 3, "middle")
    for i in range(4): p.rect(x + i * 240 * k, 78, 238 * k, 5, "k"); p.text(x + (i * 240 + 119) * k, 81.6, "238", 3, "middle")
    p.rect(x, 78, 170, 5, "h"); p.text(x, 89, "第 5 支切 4 段。切口倒角，讓螺帽旋得進去。", 3)
    p.text(x, 104, "強度摘要（手算，鋼材降伏取 245 MPa）", 4.4, c="b")
    table(p, x, 108, [58, 38, 38, 36], [("零件", "4.50 kN", "5.63 kN", "5.63 kN 安全係數"), ("兩端橫梁", "28.7 MPa", "35.8 MPa", "6.8"), ("錨板", "75.1 MPa", "93.9 MPa", "2.6"),
                                       ("M20 牙條", "18.4 MPa", "23.0 MPa", "28"), ("吊環螺帽（額定 630 kgf）", "459 kgf", "573 kgf", "額定的 91%"), ("柱挫屈（每支 282 kN）", "1.1 kN", "1.4 kN", "201")], 6.6)
    p.para(x, 156, ["鋼料規格：方管壁厚不可小於 2.3，鋼板不可薄於 12，一定要先試拉（第 11 頁）。",
                    "40 × 40 方管不能直接替換，要重算並改圖。", "有限元素分析結果見第 12 頁。"], 3, 5)
    return p


# ── 4 傳力串 ──
def p4():
    p = Page(4, "傳力串組立圖", "SLF-00", "1:5", "", "1 串"); k = 1 / 5; ox, oy = 72, 82; X = lambda z: ox + z * k
    p.text(16, 20, "上視圖（拿掉柱、橫梁、擋板）", 4, c="b")
    p.poly(V["string_top"]["hid"], ox, oy, k, "h"); p.poly(V["string_top"]["vis"], ox, oy, k, "k")
    p.line(X(-270), oy, X(1375), oy, "cl")
    st = [(-(TL - DZ), "隔板"), (0, "壓板面"), (APEX, "扁帶頂點"), (S0, "吊秤鉤"), (S1, "吊秤環"), (S1 + SHK, "吊環"), (ZE, ""), (ZP, "錨板")]
    for (a, _), (b, _) in zip(st, st[1:]): p.dh(X(a), X(b), oy + 40, 136 if b - a < 42 else 130, f"{b - a:.0f}")
    p.dh(X(-(TL - DZ)), X(ZP), oy + 40, 142, f"{ZP + TL - DZ:.0f}")
    for i, (z, zy, n, dx, dy) in enumerate([(-125, 77, 20, 4, -14), (6, 100, 1, 10, -12), (90, 30, 19, 8, -26), (APEX + 40, 6, 18, 0, -34), ((S0 + S1) / 2, 130, 17, 6, -12), (S1 + 22, 8, 16, 0, -36),
                                           (ZE - 20, 30, 15, 12, -30), (ZE + 30, 15, 13, 18, -26), (ZE + 180, 10, 12, 6, -34), (ZP - 10, 15, 13, -6, -28), (ZP + 6, 50, 4, 6, -22), (OUT0 + 16, 15, 13, 18, -24)]):
        p.ball(X(z), oy - zy * k, X(z) + dx, oy - zy * k + dy, n)
    p.text(16, 156, "詳圖 A：錨端螺帽（1:2）", 4, c="b"); k = .5; cx, cy = 70, 205; X = lambda z: cx + (z - ZP) * k; H = lambda v: v * k
    for sg in (-1, 1):
        y0 = cy - H(sg * CY) - H(25); p.rect(X(ZP - 50), y0, H(50), H(50), "k", 2); p.rect(X(ZP - 47.7), y0 + H(2.3), H(45.4), H(45.4), "h", 1)
    p.rect(X(ZP), cy - H(75), H(12), H(64), "ht"); p.rect(X(ZP), cy + H(11), H(12), H(64), "ht")
    p.rect(X(ZP - 90), cy - H(10), H(210), H(20), "k"); p.line(X(ZP - 100), cy, X(ZP + 130), cy, "cl")
    for a, w, hh in ((ZP - 19, 16, 34.6), (ZP + 12, 3, 36), (ZP + 15, 16, 34.6), (ZP + 31.2, 16, 34.6)): p.rect(X(a), cy - H(hh / 2), H(w), H(hh), "kw")
    p.lead(X(ZP - 11), cy + H(17), 40, 252, "跟隨螺帽，離錨板 5 以內", "start"); p.lead(X(ZP + 23), cy - H(17), 100, 170, "拉緊螺帽：在這裡加壓"); p.lead(X(ZP + 39), cy - H(17), 104, 180, "防鬆螺帽：到位後鎖上")
    p.lead(X(ZP + 13.5), cy + H(18), 92, 234, "平墊片，厚 3"); p.lead(X(ZP + 6), cy + H(60), 92, 242, "錨板，12"); p.lead(X(ZP + 100), cy + H(10), 132, 218, "M20 牙條，先上油")
    p.text(190, 156, "詳圖 B：吊環螺帽端（1:2）", 4, c="b"); cx = 235; X = lambda z: cx + (z - ZE) * k
    p.rect(X(ZE - 40), cy - H(32), H(40), H(64), "k", 7); p.rect(X(ZE - 40), cy - H(18), H(26), H(36), "k", 1); p.rect(X(ZE), cy - H(19), H(22), H(38), "k")
    p.rect(X(ZE), cy - H(10), H(22), H(20), "h"); p.rect(X(ZE + 22), cy - H(17.3), H(16), H(34.6), "kw"); p.rect(X(ZE + 38), cy - H(10), H(90), H(20), "k"); p.line(X(ZE - 60), cy, X(ZE + 140), cy, "cl")
    p.lead(X(ZE - 20), cy - H(32), 205, 178, "吊環螺帽，卸扣穿這裡", "start"); p.lead(X(ZE + 30), cy - H(17), 262, 186, "防鬆螺帽，鎖緊"); p.dh(X(ZE), X(ZE + 22), cy + H(19), 226, "全牙旋入")
    p.text(200, 240, "轉拉緊螺帽時，用鐵棒穿過吊環擋住，螺桿才不會跟著轉。", 3)
    p.para(320, 164, ["行程", f"DINO：吊環到橫梁內側約 {Z2 - ZE:.0f}，夠用。", f"JBS-1T（長 580）：約 {Z2 - ZE - 160:.0f}。", "尼龍扁帶拉緊會伸長，", "超過行程就退回，把扁帶改短。", "", "吊秤、卸扣、吊環長度是估計，", "實物到了要重量一次。"], 3.2, 5.4)
    return p


def holes(p, cx, cy, k, pts, r):
    for x, y in pts: p.circ(cx + x * k, cy - y * k, r * k); p.cm(cx + x * k, cy - y * k, r * k)


# ── 5 壓板 ──
def p5():
    p = Page(5, "壓板", "SLF-01", "1:2", "SS400，厚 12", "1"); k = .5; cx, cy = 150, 120; w, h = LB * k / 2, PW * k / 2
    p.rect(cx - w, cy - h, 2 * w, 2 * h); p.circ(cx, cy, HOLE * k / 2); p.cm(cx, cy, HOLE * k / 2); p.circ(cx, cy, TO * k / 2, "h")
    holes(p, cx, cy, k, [(a, b) for a in (-CX, CX) for b in (-CY, CY)], RODH / 2)
    p.dh(cx - w, cx + w, cy - h, 48, n1(LB)); p.dh(cx - CX * k, cx + CX * k, cy - CY * k, 58, n1(2 * CX)); p.dv(cy - h, cy + h, cx - w, 34, n1(PW)); p.dv(cy - CY * k, cy + CY * k, cx - CX * k, 44, n1(2 * CY))
    p.dh(cx - w, cx - CX * k, cy + h, 184, n1(LB / 2 - CX)); p.dv(cy + CY * k, cy + h, cx + w, 256, n1(PW / 2 - CY))
    p.lead(cx + CX * k + 2.3, cy - CY * k - 2.3, 262, 76, f"4 × Ø{n1(RODH)} 貫穿"); p.lead(cx + 23, cy - 23, 262, 90, f"Ø{n1(HOLE)} 貫穿，置中"); p.lead(cx + 34, cy + 18, 262, 146, f"Ø{n1(TO)} 畫線，不切：對正玻纖管用")
    p.rect(330, cy - h, PT * k, 2 * h, "k"); p.dh(330, 330 + PT * k, cy - h, 62, n1(PT)); p.text(333, 180, "側視", 3.2, "middle")
    p.para(16, 212, ["加工說明", "1. 雷切，或用 130 圓穴鋸加鑽孔。", "2. 頂玻纖管的那一面要平，不可有毛邊、熔渣。平面度 0.1 以內（在 Ø160 範圍）。", "3. 孔邊與四周去毛邊。Ø130 孔的內緣倒角 1，避免割到扁帶。", "4. 用奇異筆畫出 Ø154 的圓。"], 3.2, 6)
    return p


# ── 6 橫梁與柱 ──
def p6():
    p = Page(6, "橫梁與柱", "SLF-02／03", "1:2、1:5", "方管 50×50×2.3", "各 4"); k = .5; cx = 130; w = LB * k / 2; b = B * k / 2
    p.text(16, 22, "SLF-02 橫梁，4 支（1:2）", 4.2, c="b"); cy = 56
    p.rect(cx - w, cy - b, 2 * w, 2 * b)
    for g in (-1, 1): p.line(cx - w, cy + g * (b - T * k), cx + w, cy + g * (b - T * k), "h")
    holes(p, cx, cy, k, [(-CX, 0), (CX, 0)], RODH / 2)
    p.dh(cx - w, cx + w, cy - b, 30, n1(LB)); p.dh(cx - CX * k, cx + CX * k, cy - 4, 38, n1(2 * CX)); p.dh(cx - w, cx - CX * k, cy + b, 78, n1(LB / 2 - CX)); p.dv(cy - b, cy, cx + w, 238, "25")
    p.lead(cx + CX * k + 2.5, cy + 2.5, 244, 80, f"2 × Ø{n1(RODH)}，貫穿上下兩壁")
    sx = 330; p.rect(sx - b, cy - b, 2 * b, 2 * b, "k", 2); p.rect(sx - b + T * k, cy - b + T * k, 2 * b - 2 * T * k, 2 * b - 2 * T * k, "k", 1); p.dh(sx - b, sx + b, cy - b, 36, "50"); p.dv(cy - b, cy + b, sx + b, 352, "50"); p.text(sx, 76, "斷面，壁厚 2.3", 3.2, "middle")
    p.text(16, 112, "SLF-03 柱，4 支（1:5）", 4.2, c="b"); k = .2; cy = 142; w = LC * k / 2; b = B * k / 2; cx = 140
    p.rect(cx - w, cy - b, 2 * w, 2 * b)
    for g in (-1, 1): p.line(cx - w, cy + g * (b - T * k), cx + w, cy + g * (b - T * k), "h")
    p.dh(cx - w, cx + w, cy - b, 126, f"{n1(LC)}（四支互差 0.5 以內）"); p.dv(cy - b, cy + b, cx + w, 256, "50")
    p.lead(cx - w, cy + 2, 40, 162, "兩端面垂直度 0.3，去毛邊"); p.text(300, 143, "不鑽孔", 3.4)
    p.para(16, 188, ["加工說明", "1. 四支柱最好一次夾在一起鋸，長度才會一致。長度差太多，壓板會歪，膠層受力不均。",
                     "2. 橫梁的孔要從頂面一次鑽穿到底面，保持垂直。", "3. 橫梁的焊道不要朝向柱端，避免墊不平。",
                     "4. 下料順序見第 3 頁：一支 6 m 方管剛好夠，先切 1080 的四支。", "5. 裁切後噴漆或上油防鏽，柱端面不要噴。"], 3.2, 6)
    return p


# ── 7 錨板與柱心塞 ──
def p7():
    p = Page(7, "錨板與柱心塞", "SLF-04／07", "1:1", "見各圖", "1、8"); cx, cy = 100, 122
    p.text(16, 22, "SLF-04 錨板，1 片，SS400 厚 12", 4.2, c="b"); p.rect(cx - 50, cy - 75, 100, 150); p.circ(cx, cy, SCRH / 2); p.cm(cx, cy, 11)
    p.dh(cx - 50, cx + 50, cy - 75, 32, n1(AX)); p.dh(cx - 50, cx, cy - 75, 40, n1(AX / 2)); p.dv(cy - 75, cy + 75, cx - 50, 28, n1(AY)); p.dv(cy, cy + 75, cx - 50, 38, n1(AY / 2)); p.lead(cx + 8, cy - 8, 158, 96, f"Ø{n1(SCRH)} 貫穿，置中")
    p.rect(204, cy - 75, 12, 150); p.dh(204, 216, cy - 75, 40, n1(PT)); p.text(210, 204, "側視", 3.2, "middle")
    p.para(16, 216, ["1. 鋸切加鑽孔，四角倒圓 R3，邊緣去毛邊。", "2. 可以用更厚的板，不可薄於 12。孔不可偏心超過 1。"], 3.2, 6)
    p.text(236, 22, "SLF-07 柱心塞，8 個，PETG 列印", 4.2, c="b"); cx, cy = 290, 80; r = 22.2
    p.rect(cx - r, cy - r, 2 * r, 2 * r, "k", 4); p.circ(cx, cy, 6.25); p.cm(cx, cy, 6.25); p.dh(cx - r, cx + r, cy - r, 48, "44.4"); p.dv(cy - r, cy + r, cx - r, 258, "44.4"); p.lead(cx + 4.4, cy + 4.4, 322, 112, "Ø12.5 貫穿"); p.lead(cx + r - 1.2, cy - r + 1.2, 326, 52, "4 × R4")
    p.rect(360, cy - r, 20, 2 * r); p.dh(360, 380, cy - r, 48, "20"); p.text(370, 112, "側視", 3.2, "middle")
    p.para(236, 134, ["1. 塞在柱的兩端，讓 M12 牙條置中。不受力，填充 20% 即可。", "2. 先印一個試塞。方管內寬以實物為準：量到的內寬減 1。", "3. 塞子要沉入柱端面 1 以上，不可凸出來頂到橫梁。"], 3.2, 6)
    return p


# ── 8 擋板與墊木 ──
def p8():
    p = Page(8, "擋板與墊木", "SLF-05／06", "1:4", "夾板、木料", "1、2"); k = .25; cx = 120; by = 150; Y = lambda y: by - (y - GY0) * k
    p.text(16, 22, "SLF-05 擋板，1 片，夾板厚 12", 4.2, c="b"); p.rect(cx - 75, by - 100, 150, 100); aw, ah = AX + 10, AY + 10
    p.rect(cx - aw * k / 2, Y(ah / 2), aw * k, ah * k); p.line(cx, Y(ah / 2) - 4, cx, Y(-ah / 2) + 4, "cl")
    for a in (-CX, CX):
        for b in (-CY, CY): p.circ(cx + a * k, Y(b), RODH * k / 2); p.cm(cx + a * k, Y(b), 1.6)
    p.dh(cx - 75, cx + 75, by - 100, 34, "600"); p.dh(cx - CX * k, cx + CX * k, Y(CY), 44, n1(2 * CX)); p.dv(by - 100, by, cx - 75, 22, "400")
    p.dv(Y(CY), by, cx - CX * k, 32, n1(CY - GY0)); p.dv(Y(-CY), by, cx - CX * k, 40, n1(-CY - GY0)); p.dh(cx - aw * k / 2, cx + aw * k / 2, Y(-ah / 2), 162, n1(aw)); p.dv(Y(ah / 2), Y(-ah / 2), cx + aw * k / 2, 208, n1(ah)); p.dv(Y(-ah / 2), by, cx + aw * k / 2, 220, n1(-ah / 2 - GY0))
    p.lead(cx + CX * k + 1, Y(CY) - 1, 178, 62, f"4 × Ø{n1(RODH)}")
    p.text(250, 22, "SLF-06 墊木，2 塊（1:4）", 4.2, c="b"); p.rect(262, 60, 112.5, 22.5); p.dh(262, 374.5, 60, 50, "450"); p.dv(60, 82.5, 374.5, 388, "90"); p.rect(262, 104, 112.5, 11.25); p.dv(104, 115.25, 374.5, 388, "45")
    p.para(16, 186, ["說明", "1. 擋板鎖在錨端外側，夾在橫梁與方墊片之間，中間讓開錨板。它保護轉螺帽的人，不受拉力。", "2. 所有高度尺寸從擋板底邊量。底邊就是地面，跟墊木底面同高。",
                     "3. 墊木厚度若不是 45，擋板底邊跟著改：底邊到下排孔 = 墊木厚 + 25。", "4. 可以用 12 以上的舊夾板。不可用密集板或壓克力板。", "5. 吊秤底下另外墊軟木或泡棉，讓它跟拉力線同高，拉緊時可以滑動。"], 3.2, 6)
    return p


# ── 9 扁帶 ──
def p9():
    p = Page(9, "扁帶", "SLF-08", "示意", "1000 磅尼龍帶", "1 組，2 股"); y = 70; x0, x1 = 50, 350
    p.text(16, 22, "攤平圖（兩股一樣長，疊在一起用）", 4.2, c="b"); p.rect(x0, y - 6, x1 - x0, 12, "k", 6)
    for a, b in ((x0 + 3, x0 + 24), (x1 - 24, x1 - 3)): p.rect(a, y - 4, b - a, 8, "k", 4)
    for a in (x0 + 28, x1 - 58):
        for i in range(11): p.line(a + i * 3, y - 5, a + (i + 1) * 3 - (3 if i == 10 else 0), y + 5, "d")
    p.dh(x0 + 3, x1 - 3, y - 6, 46, f"{n1(STRAP)}（兩端環的受力點之間，兩股互差 3 以內）"); p.dv(y - 6, y + 6, x1, 364, n1(SW))
    p.lead(x0 + 14, y + 4, 60, 92, "環：四個環要能一起在梅隆鎖內放平"); p.lead(x0 + 45, y + 5, 130, 100, "縫線：跟飛行件同線、同針距、同長度"); p.lead(x1 - 14, y + 4, 300, 92, "另一端相同")
    p.text(16, 122, "使用狀態（上視，1:4）", 4.2, c="b"); k = .25; ox, cy = 110, 165; X = lambda z: ox + z * k
    p.rect(X(-TL), cy - 77 * k, TL * k, 154 * k); p.rect(X(-TL), cy - 75 * k, TL * k, 150 * k, "h"); p.rect(X(-207), cy - 75 * k, 7 * k, 150 * k, "k"); p.rect(X(0), cy - 100 * k, 12 * k, 35 * k, "ht"); p.rect(X(0), cy + 65 * k, 12 * k, 35 * k, "ht")
    for g in (-1, 1): p.line(X(-209), cy + g * SR * k, X(APEX), cy, "w")
    p.line(X(-210), cy - SR * k, X(-210), cy + SR * k, "w"); p.line(X(-270), cy, X(APEX + 40), cy, "cl")
    p.dh(X(-TL), X(-200), cy + 77 * k, 196, n1(DZ)); p.dh(X(-200), X(0), cy + 77 * k, 206, n1(TL - DZ)); p.dh(X(0), X(APEX), cy + 100 * k, 206, f"約 {APEX:.0f}"); p.dv(cy - SR * k, cy + SR * k, X(-TL), 38, n1(2 * SR))
    p.lead(X(150), cy - SR * k * (APEX - 150) / (APEX + 209), 170, 140, f"每側傾角 {math.degrees(math.asin(SR / leg)):.1f}°")
    p.para(236, 136, ["注意", "1. 等吊秤、卸扣到貨，實際排一次再縫。長度跟著改。", "2. 程序書原寫約 2.0 m，這裡改短，要請結構組同意。", "3. 用飛行件同一批帶子，不可用別的帶子代替。",
                      "4. 扁帶從隔板底面兜過，兩股都不可翻轉或扭到。", "5. 兩個扁帶槽的連線要跟橫梁平行（左右方向）。", "    轉錯 90°，扁帶會磨到橫梁的鋼邊。", "6. 扁帶碰得到鋼邊的地方先磨圓，再貼膠帶。", "7. 試拉用過的扁帶要檢查，有割痕或斷紗就換新的。"], 3.2, 6)
    return p


# ── 10 組裝 ──
def p10():
    p = Page(10, "組裝步驟", "SLF-00", "—", "", "")
    p.text(16, 22, "一、組架子", 4.6, c="b")
    p.para(16, 30, ["1. 核對尺寸：四支柱長度差 0.5 以內，壓板面平整。",
                    "2. 八個柱心塞塞進柱的兩端，沉入 1 以上。",
                    "3. 四支 M12 牙條各用聯接螺母接成 1238，兩邊各旋入 18。",
                    "    螺母位置在柱內，離壓板外側面 985。",
                    "4. 牙條從外往內依序穿：螺帽、壓板、壓板端橫梁、柱。",
                    "5. 另一端依序套：錨端橫梁、擋板、方墊片、螺帽。",
                    "6. 放在平地的墊木上，四支輪流鎖緊，鎖到不晃。",
                    "7. 量兩條對角線，差 2 以內。差太多就鬆開重鎖。",
                    "8. 錨板靠在錨端橫梁外側，放進擋板的開口。"], 3.4, 6.6)
    p.text(16, 104, "二、裝試片與傳力串", 4.6, c="b")
    p.para(16, 112, ["1. 玻纖管外面畫一條線，標出兩個扁帶槽的方向。",
                     "2. 扁帶兩股兜過隔板底面，四個帶頭從壓板的孔穿進架子。",
                     "3. 管端靠住壓板，對正 Ø154 的圓。扁帶槽連線轉到水平。",
                     "4. 管子下面墊泡棉，讓它自己站得住。",
                     "5. 帶頭全部套進梅隆鎖，鎖套旋緊。",
                     "6. 吊秤鉤掛梅隆鎖，安全舌片要彈回。吊秤 260 寬的那面放水平。",
                     "7. 吊秤環接卸扣，卸扣接吊環螺帽。卸扣銷鎖緊。",
                     "8. M20 牙條全牙旋進吊環螺帽，鎖上防鬆螺帽。",
                     "9. 牙條套上跟隨螺帽，穿過錨板，外側套平墊片與拉緊螺帽。",
                     "10. 用手轉到剛好拉直。吊秤底下墊到跟拉力線同高。"], 3.4, 6.6)
    p.text(222, 22, "三、開始拉之前要全部打勾", 4.6, c="b")
    for i, t in enumerate(["吊環螺帽、卸扣、梅隆鎖都看得到額定標示", "吊秤已吊掛已知重量核對，寫下讀值", "吊秤暫留功能已關，顯示即時讀值", "跟隨螺帽離錨板 5 以內", "扁帶沒有扭轉，沒有碰到鋼邊",
                           "管端與壓板之間，塞尺 0.1 塞不進去", "試片與吊秤已蓋防護罩或厚毯", "拉力線兩端 5 m 內，除了操作者沒有別人", "操作者戴護目鏡與手套，人在擋板外側的側邊", "架子已經試拉過（第 11 頁）"]):
        p.rect(222, 28 + i * 7.6, 4, 4, "k"); p.text(229, 31.3 + i * 7.6, t, 3.4)
    p.add('<image x="222" y="112" width="176" height="132" href="外形.png" preserveAspectRatio="xMidYMid meet"/>')
    p.text(310, 250, "組好的樣子。左前方是擋板與拉緊螺帽，右後方是試片。", 3, "middle", "m")
    return p


# ── 11 試拉與紀錄 ──
def p11():
    p = Page(11, "試拉、測試與紀錄", "SLF-00", "—", "", "")
    p.text(16, 22, "一、架子試拉（先做，不放試片）", 4.6, c="b")
    p.para(16, 30, ["1. 拿 50 × 50 方管一段，長 200，直立跨在壓板外側的 Ø130 孔上，代替試片。",
                    "2. 扁帶從方管左右兩側繞過，稜角墊厚布。其餘接法一樣。",
                    "3. 照右表逐級拉到 5.63 kN，停 60 秒。看變形、滑動、異音。",
                    "4. 降到 4.50 kN，停 60 秒，記錄讀值掉多少。這是扁帶自己鬆弛的量。",
                    "5. 這個量接近 5% 時，先重複拉三次再量。還是接近，就不能用 5% 判定膠層。"], 3.3, 6.4)
    p.text(16, 74, "二、正式測試", 4.6, c="b")
    p.para(16, 82, ["1. 每一級到位後停下來看，正常才拉下一級。一次只轉半圈（1.25）。",
                    "2. 每轉半圈，就把跟隨螺帽跟上去，保持離錨板 5 以內。",
                    "3. 到 4.50 kN 後鎖上防鬆螺帽，手離開，停 30 到 60 秒，每 10 秒記一次。",
                    "4. 慢慢退回，每秒不超過 0.5 kN。完全沒有力之後才能靠近試片。",
                    "5. 量四個方位的滑移，用 10 倍放大鏡看膠層。"], 3.3, 6.4)
    p.text(16, 126, "三、立刻停止的情況", 4.6, c="b")
    p.para(16, 134, ["讀值突然下降；聽到連續的爆裂聲；扁帶滑動或起毛；螺帽越轉越緊但讀值不動；", "吊環進到兩支橫梁之間；讀值超過 600 kgf。停下後先退力，不要靠近看。"], 3.3, 6.4)
    p.text(16, 156, "四、合格標準（全部符合）", 4.6, c="b")
    p.para(16, 164, ["載荷到 4.50 kN（458.9 kgf），持荷 30 秒以上，讀值下降小於 5%（不低於 436.0 kgf）。", "滑移小於 0.20。膠層無白化、微裂、剝離。隔板無變形，扁帶無割傷。"], 3.3, 6.4)
    p.text(16, 186, "五、操作者站位", 4.6, c="b")
    p.para(16, 194, ["隊長 2026-12-25 同意：操作者站在擋板外側的側邊轉螺帽，離拉力線不到 2 m。條件是擋板裝好、", "跟隨螺帽離錨板 5 以內、護目鏡與手套戴好。身體不可正對螺桿。其他人維持 5 m 外。", "測試程序的站位、吊秤、拉緊方式、扁帶長度要先改好，才能開始測試。"], 3.3, 6.4)
    x = 236; p.text(x, 22, "加載紀錄", 4.6, c="b")
    lv = [("預載", "0.50", "51.0", "30"), ("第一級", "1.50", "153.0", "20"), ("第二級", "2.50", "254.9", "20"), ("第三級", "3.50", "356.9", "20"), ("驗收", "4.50", "458.9", "30 到 60"), ("試拉專用", "5.63", "574.1", "60")]
    table(p, x, 26, [28, 22, 24, 24, 34, 34], [("級別", "kN", "kgf", "停留 秒", "實際讀值 kgf", "觀察")] + [r + ("", "") for r in lv], 8, 3.2)
    p.text(x, 92, "持荷讀值（kgf）", 4.6, c="b")
    table(p, x, 96, [30] + [19.4] * 7, [("秒", "0", "10", "20", "30", "40", "50", "60"), ("試拉 4.50 kN",) + ("",) * 7, ("正式",) + ("",) * 7], 8, 3.2)
    p.text(x, 130, "滑移：隔板到管端深度（mm）", 4.6, c="b")
    table(p, x, 134, [38, 32, 32, 32, 32], [("", "0°", "90°", "180°", "270°"), ("測試前", "", "", "", ""), ("測試後", "", "", "", ""), ("差（小於 0.20）", "", "", "", "")], 8, 3.2)
    p.text(x, 176, "基本資料與簽名", 4.6, c="b")
    table(p, x, 180, [42, 41, 42, 41], [("項目", "填寫", "項目", "填寫"), ("日期、溫度", "", "試片編號", ""), ("膠接完成時刻", "", "吊秤核對讀值", ""), ("操作者", "", "記錄者", ""), ("安全員", "", "隊長", "")], 8, 3.2)
    p.text(x, 230, "合格　□　　　不合格　□", 4.6)
    return p


# ── 12 應力分析 ──
def p12():
    p = Page(12, "應力分析", "SLF-00", "—", "降伏取 245 MPa", "")
    p.text(16, 22, "結論：架子可以承受驗收 4.50 kN 與試拉 5.63 kN，不會永久變形（分析值，未實測）", 4.6, c="b")
    for x, f, t in ((16, "應力圖_壓板端_5p63kN.png", "壓板端，5.63 kN，單位 MPa"), (214, "應力圖_錨端_5p63kN.png", "錨端，5.63 kN，單位 MPa")):
        p.add(f'<image x="{x}" y="28" width="150" height="112" href="{f}" preserveAspectRatio="xMidYMid meet"/>'); p.text(x + 60, 146, t, 3.2, "middle", "b")
    p.text(16, 156, "鋼材可降伏的計算（錨端，最不利的一端，網格 4 mm）", 4.2, c="b")
    table(p, 16, 160, [34, 38, 38, 44, 40], [("拉力 kN", "主體最高 MPa", "局部最高 MPa", "最大永久應變 %", "最大位移 mm"), ("4.50 驗收", "96", "146", "0", "0.12"), ("5.63 試拉", "120", "182", "0", "0.16"),
                                           ("9.81 吊秤滿量程", "200", "已到降伏", "0.002", "0.27"), ("15.0", "已到降伏", "已到降伏", "0.13", "0.42"), ("20.0", "已到降伏", "已到降伏", "0.48", "0.58")], 7)
    p.para(16, 210, ["主體最高：第 99.9 百分位的節點應力。局部最高在柱角壓住橫梁管壁的一小點，彈性計算時隨網格變大，", "所以用會降伏的鋼材模型判斷。算到 20 kN 仍穩定，沒有壓垮。", "壓板端在 5.63 kN：主體 90，局部 140。玻纖管端壓力的不均勻在 ±2% 左右。"], 3, 5)
    p.text(226, 156, "做法與限制", 4.2, c="b")
    p.para(226, 163, ["1. ANSYS，兩端各做四分之一模型。零件之間只能壓、可以分離，摩擦 0.2。", "2. 網格 8、5.5、4 mm 三種。位移、主體應力都穩定。",
                      "3. 降伏 245 MPa 是假設，一定要先試拉。", "4. 沒有分析：拉力線偏心、焊道、螺紋、衝擊。偏心 10 mm 時單邊約多 16%（手算）。",
                      "5. 柱的挫屈用手算，安全係數 200 以上。", "6. 吊環螺帽、卸扣、梅隆鎖、吊秤看額定標示，不在這個分析裡。", "7. 使用上限仍是 5.88 kN（600 kgf），由吊環螺帽決定，不是鋼架。", "8. 試片（隔板、膠層、扁帶）是被測的東西，不在這頁的保證範圍。"], 3.1, 5.8)
    return p


CSS = """@page{size:420mm 297mm;margin:0}body{margin:0}svg{width:420mm;height:297mm;display:block;page-break-after:always;break-after:page}
svg:last-child{page-break-after:auto;break-after:auto}text{font-family:'Microsoft JhengHei';fill:#12304D}
.k{fill:none;stroke:#111;stroke-width:.3;stroke-linejoin:round}.kw{fill:#fff;stroke:#111;stroke-width:.3}.h{fill:none;stroke:#8a97a5;stroke-width:.13;stroke-dasharray:1.2 .7}
.d{stroke:#1F4E79;stroke-width:.16;fill:none}.ar{fill:#1F4E79}.cl{stroke:#B3261E;stroke-width:.13;stroke-dasharray:5 1 1 1}.gd{stroke:#111;stroke-width:.5}
.fr{fill:none;stroke:#12304D;stroke-width:.5}.fr2{stroke:#12304D;stroke-width:.2}.ball{fill:#fff;stroke:#1F4E79;stroke-width:.3}.dot{fill:#1F4E79}
.b{font-weight:700}.m{fill:#5d6b7a}.r{font-weight:700;fill:#B3261E}.th{fill:#1F4E79}.thx{fill:#fff;font-weight:700}.zb{fill:#F1F5FA}.tl{stroke:#C9D6E4;stroke-width:.2}
.ht{fill:#dde6f0;stroke:#111;stroke-width:.3}.w{stroke:#b28a00;stroke-width:1}"""

if __name__ == "__main__":
    pages = [f() for f in (p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12)]
    h = HERE / "_圖冊.html"; tmp = HERE / "_圖冊.tmp.pdf"
    h.write_text(f'<!doctype html><meta charset="utf-8"><style>{CSS}</style>' + "".join(q.html() for q in pages), encoding="utf-8")
    subprocess.run([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={tmp}", h.as_uri()], check=True, capture_output=True, timeout=60)
    os.replace(tmp, OUT); h.unlink()
    print(OUT.name, OUT.stat().st_size)
