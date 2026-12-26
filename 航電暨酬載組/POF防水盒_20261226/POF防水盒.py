"""POF 板防水盒初稿。撰寫：◆CC 2026-12-26。未試印、未浸水。
座標：Z 為火箭軸向，盒底（封閉端）Z=0，開口朝 +Z（朝尾端）；X 為板寬 67 mm 方向；Y 為板厚方向。
檢查：cad model dfm "$ID" --process printing --technology fdm --material petg
"""
import build123d as bd
from cad import model

# 量自 POF_Payload_EasyEDA_20261221.step
BOARD_L, BOARD_W, BOARD_T = 113.0, 67.0, 1.6
BELOW = 2.1          # 板底插件腳露出
AFBR_FACE = 112.7    # 光口面到板左緣
# 估計，拿到實物要量
XT30_STACK = 20.6    # 板面到對插後 XT30 尾端（線對線對插全長 20.1 ± 0.5）
WIRE_BEND = 7.0      # 電源線在 XT30 尾端轉彎
PLUG_OUT = 17.0      # HFBR-4531Z 露出光口的長度，插頭全長 29.97
# 盒子
WALL, FLOOR, GAP = 2.5, 3.0, 1.0
TRAY_T, STAND = 2.4, 3.0
FL, FL_T, CAP_T, RAMP = 9.0, 8.0, 5.0, 13.0
IN_W = BOARD_W + 2 * GAP + 1.0
IN_H = GAP + TRAY_T + STAND + BOARD_T + XT30_STACK + WIRE_BEND
IN_L = 1.5 + AFBR_FACE + PLUG_OUT
SLEEVE_L = FLOOR + IN_L
TOTAL_L = SLEEVE_L + CAP_T
OUT_W, OUT_H = IN_W + 2 * WALL, IN_H + 2 * WALL
FL_W, FL_H = IN_W + 2 * (WALL + FL), IN_H + 2 * (WALL + FL)
CORD, GROOVE_D, GROOVE_W = 2.0, 1.5, 2.6   # 2 mm 矽膠條，壓縮 25%
BOARD_BOT = -IN_H / 2 + GAP + TRAY_T + STAND
Z0 = FLOOR + 1.5
HOLES = ((4.65, 4.65), (4.65, 62.35), (85.85, 62.35), (59.2, 4.65))
AFBR_X = (55.0, 36.0)

def rbox(w, h, l, r, z=0.0):
    return bd.Pos(0, 0, z) * bd.extrude(bd.RectangleRounded(w, h, r), l)

def bolts():
    x, y = FL_W / 2 - 4.0, FL_H / 2 - 4.0
    return [(sx * x, sy * y) for sx in (-1, 1) for sy in (-1, 1)] + \
           [(0, y), (0, -y), (x, 0), (-x, 0), (x / 2, y), (-x / 2, y), (x / 2, -y), (-x / 2, -y)]

def bx(v):   # 板座標 y（0 到 67）轉盒子 X
    return v - BOARD_W / 2

@model
def pof_sleeve():
    b = rbox(OUT_W, OUT_H, SLEEVE_L, 5)
    b += rbox(FL_W, FL_H, FL_T, 5, SLEEVE_L - FL_T)
    # 法蘭下方 45 度過渡，直立列印不用支撐
    lo = bd.Plane.XY.offset(SLEEVE_L - FL_T - RAMP) * bd.RectangleRounded(OUT_W, OUT_H, 5)
    hi = bd.Plane.XY.offset(SLEEVE_L - FL_T) * bd.RectangleRounded(FL_W, FL_H, 5)
    b += bd.loft([lo, hi])
    b -= rbox(IN_W, IN_H, IN_L + 1, 1.0, FLOOR)
    c = 2.7  # 溝槽中心到內壁
    ring = bd.RectangleRounded(IN_W + 2 * c + GROOVE_W, IN_H + 2 * c + GROOVE_W, 1.0 + c + GROOVE_W / 2) - \
        bd.RectangleRounded(IN_W + 2 * c - GROOVE_W, IN_H + 2 * c - GROOVE_W, 1.0 + c - GROOVE_W / 2)
    b -= bd.Pos(0, 0, SLEEVE_L - GROOVE_D) * bd.extrude(ring, GROOVE_D)
    for x, y in bolts():   # M3 熱熔螺母
        b -= bd.Pos(x, y, SLEEVE_L - 3.0) * bd.Cylinder(2.0, 6.0)
    ty = -IN_H / 2 + GAP + TRAY_T + 0.3   # 托盤上方的壓條，限制托盤上下晃動
    for s in (-1, 1):
        b += bd.Pos(s * (IN_W / 2 - 0.35), ty + 1.0, FLOOR + (IN_L - 10) / 2) * bd.Box(1.7, 2.0, IN_L - 10)
    b.label = "sleeve"; b.color = "#5f8fb8"
    return b

@model
def pof_cap():
    b = rbox(FL_W, FL_H, CAP_T, 5, SLEEVE_L)
    for x, y in bolts():
        b -= bd.Pos(x, y, SLEEVE_L + CAP_T / 2) * bd.Cylinder(1.7, CAP_T)
    yf = BOARD_BOT + BOARD_T + 6.0
    for v in AFBR_X:       # 光纖孔，每路 TX、RX 各一條
        for d in (-3.5, 3.5):
            b -= bd.Pos(bx(v) + d, yf, SLEEVE_L + CAP_T / 2) * bd.Cylinder(1.5, CAP_T)
    b -= bd.Pos(-22, 6, SLEEVE_L + CAP_T / 2) * bd.Cylinder(3.0, CAP_T)   # 電池線
    b -= bd.Pos(-22, -6, SLEEVE_L + CAP_T / 2) * bd.Cylinder(2.0, CAP_T)  # 開關線
    b.label = "cap"; b.color = "#c98b4a"
    return b

@model
def pof_tray():
    y = -IN_H / 2 + GAP
    b = bd.Pos(0, y + TRAY_T / 2, FLOOR + 0.3 + (IN_L - 0.6) / 2) * bd.Box(IN_W - 0.6, TRAY_T, IN_L - 0.6)
    for l, w in HOLES:
        post = bd.Pos(bx(w), y + TRAY_T + STAND / 2, Z0 + l) * bd.Rot(90, 0, 0) * bd.Cylinder(3.0, STAND)
        hole = bd.Pos(bx(w), y + (TRAY_T + STAND) / 2, Z0 + l) * bd.Rot(90, 0, 0) * bd.Cylinder(1.25, TRAY_T + STAND)
        b = b + post - hole
    b.label = "tray"; b.color = "#8aa66b"
    return b

def refs():
    top = BOARD_BOT + BOARD_T
    def blk(l0, l1, w0, w1, h0, h1, name, col):
        s = bd.Pos(bx((w0 + w1) / 2), top + (h0 + h1) / 2, Z0 + (l0 + l1) / 2) * bd.Box(w1 - w0, h1 - h0, l1 - l0)
        s.label = name; s.color = col; return s
    return [blk(0, 113, 0, 67, -BOARD_T, 0, "board", "#2f7d4f"),
            blk(91.2, 112.7, 47.1, 63.0, 0, 12, "AFBR_A", "#222222"),
            blk(91.2, 112.7, 28.1, 44.0, 0, 12, "AFBR_B", "#222222"),
            blk(112.7, 112.7 + PLUG_OUT, 48, 62, 2, 10, "plug_A", "#777777"),
            blk(112.7, 112.7 + PLUG_OUT, 29, 43, 2, 10, "plug_B", "#777777"),
            blk(93.4, 119.0, 6.5, 24.5, 0, 3.2, "ESP32", "#b8b8b8"),
            blk(9.9, 20.1, 1.9, 7.1, 0, XT30_STACK, "XT30", "#e0b020")]

@model
def pof_box_assembly():
    return bd.Compound(label="pof_box", children=[pof_sleeve().shape, pof_cap().shape, pof_tray().shape] + refs())

# 艙內擺法提案（Y 朝 GPS 側）：GPS 盒與電池盒沿用結構組外廓
POF_Y, BAT_Y, GPS_Y = -8.0, -44.5, 41.0

@model
def bay_layout():
    parts = []
    for name, h in (("sleeve", pof_sleeve()), ("cap", pof_cap())):
        s = bd.Pos(0, POF_Y, 0) * h.shape
        s.label = name; parts.append(s)
    g = bd.Pos(0, GPS_Y, 65) * bd.Box(70, 38, 130); g.label = "gps_box"; g.color = "#d9c27a"
    k = bd.Pos(0, BAT_Y, 45) * bd.Box(50, 30, 90); k.label = "battery_box"; k.color = "#b86b6b"
    tube = bd.extrude(bd.Circle(77) - bd.Circle(75), 150); tube.label = "tube"; tube.color = "#dddddd"
    return bd.Compound(label="bay", children=parts + [g, k, tube])

if __name__ == "__main__":
    from math import hypot
    pof_sleeve(); pof_cap(); pof_tray(); pof_box_assembly(); bay_layout()
    print(f"內部 {IN_W:.1f} x {IN_H:.1f} x {IN_L:.1f}；套筒外 {OUT_W:.1f} x {OUT_H:.1f}；法蘭 {FL_W:.1f} x {FL_H:.1f}；全長 {TOTAL_L:.1f}")
    print(f"法蘭角到箭軸 {hypot(FL_W/2, FL_H/2):.1f}（未扣圓角，盒子置中時；上限 75）")
