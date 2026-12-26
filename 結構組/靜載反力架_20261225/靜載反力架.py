"""撰寫：◆CC 2026-12-25。靜載反力架 3D 模型，最省版。用法：cad run 靜載反力架.py
灰色參考件（試片、吊秤、卸扣）只表示位置，外形是簡化的。"""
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


def cyl(r, h, at):
    return bd.Pos(*at) * bd.Cylinder(r, h)


def nut(af, h, bore, at):
    return bd.Pos(*at) * bd.extrude(bd.RegularPolygon(af / 2, 6, major_radius=False) - bd.Circle(bore), h / 2, both=True)


def tube(L):
    outer = bd.fillet(bd.Rectangle(B, B).vertices(), 4)
    inner = bd.fillet(bd.Rectangle(B - 2 * T, B - 2 * T).vertices(), 2)
    return bd.extrude(outer - inner, L / 2, both=True)


def beam_body():
    b = bd.Rot(0, 90, 0) * tube(LB)
    for x in (-CX, CX):
        b -= cyl(RODH / 2, 80, (x, 0, 0))
    return b


def end_plate_body():
    p = box(LB, PW, PT, (0, 0, 0)) - cyl(HOLE / 2, 50, (0, 0, 0))
    for x in (-CX, CX):
        for y in (-CY, CY):
            p -= cyl(RODH / 2, 50, (x, y, 0))
    return p


def link(a, b, w, inner, axis):
    """鏈環：內側受力點在 z=a 與 z=b，線徑 w，內寬 inner，環面在 axis-z 平面。"""
    L = b - a
    r = bd.RectangleRounded(inner + 2 * w, L + 2 * w, w + 4) - bd.RectangleRounded(inner, L, 2)
    q = bd.extrude(r, w / 2, both=True)
    q = bd.Rot(90, 0, 0) * q
    if axis == "y":
        q = bd.Rot(0, 0, 90) * q
    return bd.Pos(0, 0, (a + b) / 2) * q


@model
def 壓板():
    return tag(end_plate_body(), "壓板", PLATE)


@model
def 橫梁():
    return tag(beam_body(), "橫梁", STEEL)


@model
def 錨板():
    return tag(box(AX, AY, PT, (0, 0, 0)) - cyl(SCRH / 2, 50, (0, 0, 0)), "錨板", PLATE)


@model
def 靜載反力架():
    P = []
    add = lambda s, n, c: P.append(tag(s, n, c))
    add(bd.Pos(0, 0, PT / 2) * end_plate_body(), "壓板", PLATE)
    end = ZP + 12 + 4
    for j, y in enumerate((-CY, CY), 1):
        add(bd.Pos(0, y, PT + B / 2) * beam_body(), f"橫梁_壓板端_{j}", STEEL)
        add(bd.Pos(0, y, Z2 + B / 2) * beam_body(), f"橫梁_錨端_{j}", STEEL)
        for i, x in enumerate((-CX, CX), 1):
            k = f"{i}{j}"
            add(bd.Pos(x, y, (Z1 + Z2) / 2) * tube(LC), f"柱_{k}", STEEL)
            add(cyl(6, end + 30, (x, y, end / 2)), f"M12牙條_{k}", BOLT)
            add(nut(18, 10, 6, (x, y, -5)), f"M12螺帽_{k}a", BOLT)
            add(nut(18, 10, 6, (x, y, end + 5)), f"M12螺帽_{k}b", BOLT)
            add(box(40, 40, 4, (x, y, end - 2)) - cyl(6.5, 20, (x, y, end - 2)), f"方墊片_{k}", BOLT)
            add(nut(18, 36, 6, (x, y, 985)), f"M12聯接螺母_{k}", BOLT)
            for e, z in (("a", Z1 + 10), ("b", Z2 - 10)):
                add(bd.Pos(x, y, z) * bd.extrude(bd.RectangleRounded(44.4, 44.4, 4), 10, both=True) - cyl(6.25, 40, (x, y, z)), f"柱心塞_{k}{e}", PRINT)
    # 擋板：夾在錨端外側，中間讓開錨板
    g = box(600, 400, 12, (0, 67.5, ZP + 6)) - box(AX + 10, AY + 10, 40, (0, 0, ZP + 6))
    for x in (-CX, CX):
        for y in (-CY, CY):
            g -= cyl(6.5, 40, (x, y, ZP + 6))
    add(g, "擋板", WOOD)
    add(bd.Pos(0, 0, ZP + PT / 2) * box(AX, AY, PT, (0, 0, 0)) - cyl(SCRH / 2, 50, (0, 0, ZP)), "錨板", PLATE)
    # 傳力串
    leg = (STRAP - 2 * SR) / 2
    apex = sqrt(leg**2 - SR**2) - (TL - DZ)
    s0 = apex + MAI
    s1 = s0 + SCALE[2]
    ze = s1 + SHK + EYE
    out0 = ZP + PT
    add(cyl(SCR / 2, SCRL, (0, 0, ze + 1 + SCRL / 2)), "M20螺桿", BOLT)
    add(nut(30, 16, SCR / 2, (0, 0, ZP - 3 - 8)), "M20跟隨螺帽", BOLT)
    add(cyl(18, 3, (0, 0, out0 + 1.5)) - cyl(10.5, 20, (0, 0, out0)), "M20墊片", BOLT)
    add(nut(30, 16, SCR / 2, (0, 0, out0 + 3 + 8)), "M20拉緊螺帽", BOLT)
    add(nut(30, 16, SCR / 2, (0, 0, out0 + 3 + 16 + 8.2)), "M20防鬆螺帽", BOLT)
    for i, z in enumerate((250, 950), 1):
        add(box(450, 45, 90, (0, -CY - B / 2 - 22.5, z)), f"墊木_{i}", WOOD)
    # 參考件
    add(cyl(TO / 2, TL, (0, 0, -TL / 2)) - cyl(TI / 2, TL + 2, (0, 0, -TL / 2)), "參考_玻纖管", REF)
    d = cyl(TI / 2, 7, (0, 0, -(TL - DZ) - 3.5))
    for x in (-SR, SR):
        d -= box(6, 27, 30, (x, 0, -(TL - DZ)))
    add(d, "參考_下隔板", "#9fc3d8")
    for i, sx in enumerate((-1, 1), 1):
        a, b = bd.Vector(sx * SR, 0, -(TL - DZ) - 9), bd.Vector(sx * 4, 0, apex - 12)
        pl = bd.Plane(origin=a, x_dir=(0, 1, 0), z_dir=b - a)
        add(bd.extrude(pl * bd.Rectangle(SW, ST), (b - a).length), f"參考_扁帶_{i}", WEB)
    add(box(2 * SR + ST, SW, ST, (0, 0, -(TL - DZ) - 11.5)), "參考_扁帶_底", WEB)
    zc = (s0 + s1) / 2
    add(link(apex, s0, 10, 22, "y"), "參考_梅隆鎖", REF)
    add(box(SCALE[0], SCALE[1], 130, (0, 0, zc)), "參考_吊秤", REF)
    add(link(s0, zc - 83, 16, 40, "x"), "參考_吊秤鉤", REF)
    add(link(zc + 83, s1, 16, 44, "x"), "參考_吊秤環", REF)
    add(link(s1, s1 + SHK, 16, 34, "y"), "參考_卸扣", REF)
    e0 = s1 + SHK
    add(link(e0, ze - 14, 14, 36, "x"), "M20吊環螺帽_環", BOLT)
    add(cyl(19, 22, (0, 0, ze + 11)) - cyl(SCR / 2, 60, (0, 0, ze + 11)), "M20吊環螺帽_座", BOLT)
    add(nut(30, 16, SCR / 2, (0, 0, ze + 22 + 8)), "M20吊環防鬆螺帽", BOLT)
    lay = bd.Rot(90, 0, 0)      # 轉成橫躺：y 朝上，拉力沿水平
    c = bd.Compound(children=[tag(lay * q, q.label, q.color) for q in P])
    c.label = "靜載反力架"
    return c


if __name__ == "__main__":
    for m in (壓板, 橫梁, 錨板, 靜載反力架):
        m()
