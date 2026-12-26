"""撰寫：◆CC 2026-12-25。三張加工圖，尺寸跟著模型走。用法：cad run 加工圖.py"""
from cad.eng_drawing import Sheet, eng_drawing
from 治具尺寸 import *
from 靜載反力架 import 壓板, 橫梁, 錨板


def sheet(title, no, mat, notes, size="A3"):
    return Sheet(size, title=title, part_number=no, material=mat, revision="B", scale=.5,
                 general_tolerance="ISO 2768-m", notes=["ALL DIMENSIONS IN mm.", "DEBURR ALL EDGES AND HOLES."] + notes)


@eng_drawing(out="加工圖_1_壓板.pdf")
def d1():
    s = sheet("END PLATE", "SLF-01", "SS400 t12", ["QTY 1. LASER CUT, OR HOLE SAW AND DRILL.", "FACE TOUCHING TUBE: FLAT, NO BURR."], "A2")
    t, *_ = s.three_views(壓板().shape, iso=True)
    z = PT / 2
    t.overall()
    t.hole((0, 0, z), HOLE, thru=True)
    t.hole((CX, CY, z), RODH, thru=True, count=4)
    t.dim((-CX, -CY, z), (CX, -CY, z))
    t.dim((-CX, -CY, z), (-CX, CY, z))
    return s


@eng_drawing(out="加工圖_2_橫梁.pdf")
def d2():
    s = sheet("BEAM", "SLF-02", "STKR400 50x50x2.3", ["QTY 4. SAW AND DRILL.", "ALSO CUT 4 POSTS, 1080 LONG, NO HOLES.",
                                                     "POSTS: ENDS SQUARE, LENGTHS WITHIN 0.5 OF EACH OTHER."])
    t, f, *_ = s.three_views(橫梁().shape, iso=True, gap=60)
    t.overall()
    t.hole((CX, 0, B / 2), RODH, thru=True, count=2)
    t.dim((-CX, 0, B / 2), (CX, 0, B / 2))
    return s


@eng_drawing(out="加工圖_3_錨板.pdf")
def d3():
    s = sheet("ANCHOR PLATE", "SLF-03", "SS400 t12", ["QTY 1. SAW AND DRILL.", "HOLE IS CENTRED."])
    t, *_ = s.three_views(錨板().shape, iso=True)
    t.overall()
    t.hole((0, 0, PT / 2), SCRH, thru=True)
    t.dim((-AX / 2, AY / 2, PT / 2), (0, 0, PT / 2), orientation="h")
    t.dim((-AX / 2, -AY / 2, PT / 2), (0, 0, PT / 2), orientation="v")
    return s


if __name__ == "__main__":
    for d in (d1, d2, d3):
        d()
