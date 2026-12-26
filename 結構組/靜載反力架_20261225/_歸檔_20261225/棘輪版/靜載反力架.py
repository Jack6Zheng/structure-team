"""撰寫：◆CC 2026-12-25。靜載反力架 3D 模型。用法：cad run 靜載反力架.py
灰色參考件（試片、吊秤、卸扣、綁帶）只表示位置，外形是簡化的。"""
from math import sqrt
import build123d as bd
from cad import model
from 治具尺寸 import *

STEEL, PLATE, BOLT, PRINT, WOOD, REF, WEB = "#5b7fa6", "#c0563b", "#8a8f96", "#e0a030", "#c9a26b", "#b9bec4", "#d9b400"


def tag(s, label, color):
    s.label, s.color = label, color
    return s


def box(x, y, z, at):
    return bd.Pos(*at) * bd.Box(x, y, z)


def cyl(r, h, at, axis="z"):
    c = bd.Cylinder(r, h)
    c = {"z": c, "x": bd.Rot(0, 90, 0) * c, "y": bd.Rot(90, 0, 0) * c}[axis]
    return bd.Pos(*at) * c


def tube(L):
    outer = bd.fillet(bd.Rectangle(B, B).vertices(), 4)
    inner = bd.fillet(bd.Rectangle(B - 2 * T, B - 2 * T).vertices(), 2)
    return bd.extrude(outer - inner, L / 2, both=True)


def beam_body(anchor):
    b = bd.Rot(0, 90, 0) * tube(LB)
    for x in (-CX, CX):
        b -= cyl(RODH / 2, 80, (x, 0, 0))
    if anchor:
        for x in (-VX, VX):
            b -= cyl(CLH / 2, 80, (x, 0, 0))
    return b


def post_body():
    """錨端立柱：沿 y，貼在兩支錨端橫梁外側。-z 面貼橫梁。"""
    b = bd.Rot(90, 0, 0) * tube(VL)
    for y in (-BY, BY):
        b -= cyl(BARH / 2, 80, (0, y, VOFF - B / 2), "x")
    for y in (-CY, CY):
        b -= cyl(CLH / 2, 80, (0, y, 0))
    return b


def end_plate_body():
    p = box(LB, PW, PT, (0, 0, 0)) - cyl(HOLE / 2, 50, (0, 0, 0))
    for x in (-CX, CX):
        for y in (-CY, CY):
            p -= cyl(RODH / 2, 50, (x, y, 0))
    for x in (-80, 80):
        for y in (-21, 21):
            p -= cyl(2.75, 50, (x, y, 0))
    return p


def locator_body():
    r = cyl(88, 12, (0, 0, 0)) - cyl(TO / 2 + .4, 30, (0, 0, 0))
    for x in (-80, 80):
        for y in (-21, 21):
            r -= cyl(2.75, 30, (x, y, 0))
    return r


def side_plate_body():
    p = bd.extrude(bd.RectangleRounded(YW, YL, 10), YP / 2, both=True)
    for y in (-YS / 2, YS / 2):
        p -= cyl(10.5, 30, (0, y, 0))
    return p


@model
def 壓板():
    return tag(end_plate_body(), "壓板", PLATE)


@model
def 橫梁_壓板端():
    return tag(beam_body(False), "橫梁_壓板端", STEEL)


@model
def 橫梁_錨端():
    return tag(beam_body(True), "橫梁_錨端", STEEL)


@model
def 錨端立柱():
    return tag(post_body(), "錨端立柱", STEEL)


@model
def 滾輪夾板():
    return tag(side_plate_body(), "滾輪夾板", PLATE)


@model
def 定位環():
    return tag(locator_body(), "定位環", PRINT)


def strap_leg(sx, za, zb):
    """扁帶單側：從隔板槽 (sx*52) 到頂點。"""
    a, b = bd.Vector(sx * SR, 0, za), bd.Vector(sx * 6, 0, zb)
    d = b - a
    pl = bd.Plane(origin=a, x_dir=(0, 1, 0), z_dir=d)
    return bd.extrude(pl * bd.Rectangle(SW, ST), d.length)


@model
def 靜載反力架():
    P = []
    add = lambda s, n, c: P.append(tag(s, n, c))
    add(bd.Pos(0, 0, PT / 2) * end_plate_body(), "壓板", PLATE)
    add(bd.Pos(0, 0, -6) * locator_body(), "定位環", PRINT)
    for j, y in enumerate((-CY, CY), 1):
        add(bd.Pos(0, y, PT + B / 2) * beam_body(False), f"橫梁_壓板端_{j}", STEEL)
        add(bd.Pos(0, y, Z2 + B / 2) * beam_body(True), f"橫梁_錨端_{j}", STEEL)
        for i, x in enumerate((-CX, CX), 1):
            k = f"{i}{j}"
            add(bd.Pos(x, y, (Z1 + Z2) / 2) * tube(LC), f"柱_{k}", STEEL)
            add(cyl(ROD / 2, Z2 + B + 40, (x, y, (Z2 + B) / 2)), f"M12牙條_{k}", BOLT)
            for e, z in (("a", -10 / 2), ("b", Z2 + B + 4 + 5)):
                n = bd.Pos(x, y, z) * bd.extrude(bd.RegularPolygon(11, 6) - bd.Circle(6), 5, both=True)
                add(n, f"M12螺帽_{k}{e}", BOLT)
            add(box(40, 40, 4, (x, y, Z2 + B + 2)) - cyl(6.5, 20, (x, y, Z2 + B + 2)), f"方墊片_{k}", BOLT)
            for e, z in (("a", Z1 + 10), ("b", Z2 - 10)):
                add(bd.Pos(x, y, z) * bd.extrude(bd.RectangleRounded(44.4, 44.4, 4), 10, both=True) - cyl(6.25, 40, (x, y, z)), f"柱心塞_{k}{e}", PRINT)
    for i, y in enumerate((-BY, BY), 1):
        add(cyl(BAR / 2, BARL, (0, y, ZA), "x"), f"M16錨桿_{i}", BOLT)
    for i, x in enumerate((-VX, VX), 1):
        add(bd.Pos(x, 0, Z2 + B * 1.5) * post_body(), f"錨端立柱_{i}", STEEL)
        for j, y in enumerate((-CY, CY), 1):
            add(cyl(4, 125, (x, y, Z2 + B)), f"M8螺栓_{i}{j}", BOLT)
    # 傳力串
    leg = (STRAP - 2 * SR) / 2
    apex = sqrt(leg**2 - SR**2) - (TL - DZ)
    zs, zr = apex + 80 + SCALE[2] + 60, apex + 80 + SCALE[2] + 60 + YS
    for i, x in enumerate((-(YG + YP) / 2, (YG + YP) / 2), 1):
        add(bd.Pos(x, 0, (zs + zr) / 2) * bd.Rot(0, 0, 90) * bd.Rot(90, 0, 0) * side_plate_body(), f"滾輪夾板_{i}", PLATE)
    for n, z in (("卸扣端", zs), ("滾輪", zr)):
        add(cyl(10, 100, (0, 0, z), "x"), f"M20螺栓_{n}", BOLT)
        add(cyl(SO / 2, YG - 1, (0, 0, z), "x") - cyl(SI / 2, 90, (0, 0, z), "x"), f"套管_{n}", BOLT)
    # 腳座、托架、護板
    for i, z in enumerate((500, 2050), 1):
        add(box(600, 100, 100, (0, -CY - B / 2 - 50, z)), f"木腳_{i}", WOOD)
    floor = -CY - B / 2 - 100
    zc = apex + 80 + SCALE[2] / 2
    h = -SCALE[1] / 2 - floor
    add(box(240, h, 400, (0, floor + h / 2, zc)), "吊秤托木", WOOD)
    zg = zc + SCALE[2] / 2 + 160      # 護板可滑動，離吊秤 150 mm 以上
    g = box(700, 500, 12, (0, floor + 250, zg)) - box(130, 130, 40, (0, 0, zg))
    for x in (-CX, CX):
        for y in (-CY, CY):
            g -= box(B + 4, B + 4, 40, (x, y, zg))
    up, lo = g & box(900, 600, 40, (0, 300, zg)), g & box(900, 600, 40, (0, -300, zg))
    add(up, "護板_上", WOOD)
    add(lo, "護板_下", WOOD)
    # 參考件
    add(cyl(TO / 2, TL, (0, 0, -TL / 2)) - cyl(TI / 2, TL + 2, (0, 0, -TL / 2)), "參考_玻纖管", REF)
    d = cyl(TI / 2, 7, (0, 0, -(TL - DZ) - 3.5))
    for x in (-SR, SR):
        d -= box(6, 27, 30, (x, 0, -(TL - DZ)))
    add(d, "參考_下隔板", "#9fc3d8")
    for i, sx in enumerate((-1, 1), 1):
        add(strap_leg(sx, -(TL - DZ) - 9, apex), f"參考_扁帶_{i}", WEB)
    add(box(2 * SR + ST, SW, ST, (0, 0, -(TL - DZ) - 11)), "參考_扁帶_底", WEB)
    add(cyl(5, 78, (0, 0, apex + 40)), "參考_梅隆鎖", REF)
    add(box(SCALE[0], SCALE[1], 210, (0, 0, zc)), "參考_吊秤", REF)
    add(cyl(20, 180, (0, 0, zc - 196)), "參考_吊秤鉤", REF)
    add(cyl(20, 180, (0, 0, zc + 196)), "參考_吊秤環", REF)
    add(cyl(8, 40, (0, 0, zs - 38)), "參考_卸扣", REF)
    for i, sx in enumerate((-1, 1), 1):
        a, b = bd.Vector(0, sx * (SO / 2 + 2), zr), bd.Vector(0, sx * (BY - 8 - 6), ZA - 104)
        pl = bd.Plane(origin=a, x_dir=(1, 0, 0), z_dir=b - a)
        add(bd.extrude(pl * bd.Rectangle(50, 3), (b - a).length), f"參考_綁帶_{i}", WEB)
        # 雙 J 鉤：鉤身走內側，鉤尖朝外繞過錨桿（EST，線徑 11）
        for k, x in enumerate((-19, 19), 1):
            y0 = sx * (BY - 8 - 6)
            hook = box(11, 11, 100, (x, y0, ZA - 50)) + (
                cyl(19.5, 11, (x, sx * BY, ZA), "x") - cyl(8.5, 30, (x, sx * BY, ZA), "x")
                - box(30, 60, 40, (x, sx * BY, ZA - 20)))
            hook += box(11, 11, 20, (x, sx * (BY + 14), ZA - 10))
            add(hook, f"參考_J鉤_{i}{k}", REF)
    sweep = cyl(HR, HW, (0, 45, HZ), "x") & box(200, 400, 2 * HR + 2, (0, 45 + 200, HZ))
    add(sweep, "參考_把手掃掠", "#f2a0a0")
    lay = bd.Rot(90, 0, 0)      # 轉成橫躺：y 朝上，拉力沿水平
    c = bd.Compound(children=[tag(lay * q, q.label, q.color) for q in P])
    c.label = "靜載反力架"
    return c


if __name__ == "__main__":
    for m in (壓板, 橫梁_壓板端, 橫梁_錨端, 錨端立柱, 滾輪夾板, 定位環, 靜載反力架):
        m()
