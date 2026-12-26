"""撰寫：◆CC 2026-12-25。雷切用 2D 外形與 3D 列印件。用法：cad run 加工檔.py"""
import build123d as bd
from cad import model
from 治具尺寸 import *


@model
def 雷切_壓板():
    s = bd.Rectangle(LB, PW) - bd.Circle(HOLE / 2)
    for x in (-CX, CX):
        for y in (-CY, CY):
            s -= bd.Pos(x, y) * bd.Circle(RODH / 2)
    return s


@model
def 雷切_錨板():
    return bd.Rectangle(AX, AY) - bd.Circle(SCRH / 2)


@model
def 列印_柱心塞():
    s = bd.extrude(bd.RectangleRounded(44.4, 44.4, 4) - bd.Circle(6.25), 20)
    s.label = "柱心塞"
    return s


if __name__ == "__main__":
    雷切_壓板().export("加工檔/壓板_SS400_12mm_1片.dxf")
    雷切_錨板().export("加工檔/錨板_SS400_12mm_1片.dxf")
    列印_柱心塞().export("加工檔/柱心塞_PETG_8個.stl")
