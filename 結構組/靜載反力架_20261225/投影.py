"""撰寫：◆CC 2026-12-25。把 3D 模型投影成線條，給 圖冊.py 用。用法：cad run 投影.py"""
import json
from pathlib import Path
import build123d as bd
from 靜載反力架 import 靜載反力架
from 治具尺寸 import *


def explode(n):
    """爆炸圖沿拉力軸的位移。"""
    for k, d in (("參考_玻纖管", -620), ("參考_下隔板", -330), ("壓板", -230), ("橫梁_壓板端", -120), ("參考_扁帶", -330 + 330),
                 ("方墊片", 330), ("擋板", 230), ("錨板", 330), ("橫梁_錨端", 110), ("M20跟隨螺帽", 60), ("M20墊片", 400), ("M20拉緊", 430), ("M20防鬆", 460)):
        if n.startswith(k):
            return d
    if n.startswith("M12螺帽"):
        return -330 if n.endswith("a") else 380
    return 0


def lines(shape, cam, up, at=(0, 0, 0)):
    vis, hid = shape.project_to_viewport(cam, viewport_up=up, look_at=at)
    def pts(e):
        n = 2 if e.geom_type == bd.GeomType.LINE else max(6, min(40, int(e.length / 3)))
        return [[round(p.X, 2), round(p.Y, 2)] for p in (e.position_at(i / (n - 1)) for i in range(n))]
    return dict(vis=[pts(e) for e in vis], hid=[pts(e) for e in hid])


if __name__ == "__main__":
    a = 靜載反力架().shape
    out = {}
    F = 1e5
    # 模型已轉成橫躺：世界 -y 是拉力 z，世界 z 是高度
    out["top"] = lines(a, (0, 0, F), (1, 0, 0))
    out["side"] = lines(a, (-F, 0, 0), (0, 0, 1))
    out["plate_end"] = lines(a, (0, F, 0), (0, 0, 1))
    out["anchor_end"] = lines(a, (0, -F, 0), (0, 0, 1))
    core = bd.Compound(children=[c.moved(bd.Location()) for c in a.children
                                 if not c.label.startswith(("柱", "橫梁", "M12", "方墊片", "墊木", "擋板"))])
    out["string_top"] = lines(core, (0, 0, F), (1, 0, 0))
    ex = bd.Compound(children=[c.moved(bd.Location((0, -explode(c.label), 0))) for c in a.children])
    out["explode"] = lines(ex, (F * .62, -F * .62, F * .48), (0, 0, 1))
    Path(__file__).with_name("投影.json").write_text(json.dumps(out), encoding="utf-8")
    for k, v in out.items():
        q = [p for l in v["vis"] for p in l]
        print(k, len(v["vis"]), len(v["hid"]), [round(f(p[i] for p in q)) for i in (0, 1) for f in (min, max)])
