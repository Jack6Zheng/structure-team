"""撰寫：◆CC 2026-12-25。五張加工圖，尺寸跟著模型走。用法：cad run 加工圖.py"""
from cad.eng_drawing import Sheet, eng_drawing
from 治具尺寸 import *
from 靜載反力架 import 壓板, 橫梁_壓板端, 橫梁_錨端, 錨端立柱, 滾輪夾板, 定位環

N = ["ALL DIMENSIONS IN mm.", "DEBURR ALL EDGES AND HOLES."]


def sheet(title, no, mat, notes, scale=.5, size="A3"):
    return Sheet(size, title=title, part_number=no, material=mat, revision="A", scale=scale,
                 general_tolerance="ISO 2768-m", notes=N + notes)


@eng_drawing(out="加工圖_1_壓板.pdf")
def d1():
    s = sheet("END PLATE", "SLF-01", "SS400 t12", ["QTY 1. LASER CUT.", "FACE TOUCHING TUBE: FLAT, NO BURR."], size="A2")
    t, *_ = s.three_views(壓板().shape, iso=True)
    z = PT / 2
    t.overall()
    t.hole((0, 0, z), HOLE, thru=True)
    t.hole((CX, CY, z), RODH, thru=True, count=4)
    t.hole((80, 21, z), 5.5, thru=True, count=4)
    t.dim((-CX, -CY, z), (CX, -CY, z))
    t.dim((-CX, -CY, z), (-CX, CY, z))
    t.dim((-80, 21, z), (80, 21, z))
    t.dim((80, -21, z), (80, 21, z))
    return s


def beam(s, part, anchor):
    t, f, *_ = s.three_views(part, iso=True, gap=60)
    t.overall()
    t.hole((CX, 0, B / 2), RODH, thru=True, count=2)
    t.dim((-CX, 0, B / 2), (CX, 0, B / 2))
    f.overall()
    if anchor:
        t.hole((VX, 0, B / 2), CLH, thru=True, count=2)
        t.dim((-VX, 0, B / 2), (VX, 0, B / 2))
    return s


@eng_drawing(out="加工圖_2_橫梁_壓板端.pdf")
def d2():
    return beam(sheet("BEAM, PLATE END", "SLF-02", "STKR400 50x50x2.3", ["QTY 2. SAW AND DRILL."]), 橫梁_壓板端().shape, False)


@eng_drawing(out="加工圖_3_橫梁_錨端.pdf")
def d3():
    return beam(sheet("BEAM, ANCHOR END", "SLF-03", "STKR400 50x50x2.3",
                      ["QTY 2. SAW AND DRILL."]), 橫梁_錨端().shape, True)


@eng_drawing(out="加工圖_4_滾輪夾板.pdf")
def d4():
    s = sheet("ROLLER SIDE PLATE", "SLF-04", "SS400 t8", ["QTY 2. LASER CUT."])
    t, *_ = s.three_views(滾輪夾板().shape, iso=True)
    t.overall()
    t.hole((0, YS / 2, YP / 2), 21, thru=True, count=2)
    t.dim((0, -YS / 2, YP / 2), (0, YS / 2, YP / 2))
    return s


@eng_drawing(out="加工圖_6_錨端立柱.pdf")
def d6():
    s = sheet("ANCHOR POST", "SLF-06", "STKR400 50x50x2.3",
              ["QTY 2. SAW AND DRILL.", "DRILL THE 17 HOLES WITH BOTH POSTS CLAMPED.",
               "SIDE 35 FROM THE 17 HOLES SITS ON THE BEAMS. MARK IT."])
    t, f, r, _ = s.three_views(錨端立柱().shape, iso=True, gap=45)
    t.overall()
    t.hole((0, CY, B / 2), CLH, thru=True, count=2)
    t.dim((0, -CY, B / 2), (0, CY, B / 2))
    z = VOFF - B / 2
    r.hole((B / 2, BY, z), BARH, thru=True, count=2)
    r.dim((B / 2, -BY, z), (B / 2, BY, z))
    r.dim((B / 2, VL / 2, -B / 2), (B / 2, BY, z), orientation="h")
    r.dim((B / 2, VL / 2, -B / 2), (B / 2, BY, z), orientation="v")
    r.overall()
    return s


@eng_drawing(out="加工圖_5_定位環.pdf")
def d5():
    s = sheet("TUBE LOCATOR RING", "SLF-05", "PETG, 3D PRINT", ["QTY 1. LOCATES THE TUBE ONLY, CARRIES NO LOAD."])
    t, *_ = s.three_views(定位環().shape, iso=True)
    t.overall()
    t.hole((0, 0, 6), TO + .8, thru=True)
    t.hole((80, 21, 6), 5.5, thru=True, count=4)
    t.dim((-80, 21, 6), (80, 21, 6))
    return s


if __name__ == "__main__":
    for d in (d1, d2, d3, d4, d5, d6):
        d()
