"""鼻錐 M3 徑向螺栓檢核：自印 PA6-GF 肩部。撰寫：◆CC 2026-12-26。分析值，未實測。
安全係數以最差單倍衝擊力 2.245 kN 為分母（規範 4.2.3 要求 > 2），另列對兩倍載荷 4.50 kN 的比值。
材料：Bambu PA6-GF TDS V1.0，乾燥退火件拉伸 X-Y 75、層間 Z 27 MPa，密度 1.14。TDS 沒有孔壁承壓與吸濕值。
假設（EST）：承壓極限取 X-Y 拉伸強度；層間剪切取 Z 拉伸 / √3；列印方向為箭軸直立。
吸濕折減取 Polymaker PA6-GF TDS V5.1（70% RH 15 天）：X-Y 50.8/84.5、Z 44.4/61.4，屬他牌數據。
"""
import csv, math, sys
D, E_EDGE, F1, F2 = 3.0, 15.0, 2245.0, 4500.0
BOLT, SHELL = 1760.5, 3.0 * 2.0 * 300.0          # A2-70 單剪 N；箭身 GFRP 2 mm 孔壁 N（結構組 11-26 檢核）
XY, Z, KXY, KZ = 75.0, 27.0, 50.8 / 84.5, 44.4 / 61.4
rows = []
for t in (1.75, 3.0, 4.0, 4.5):
    for n in (6, 8, 10, 12):
        for wet in (0, 1):
            xy, z = XY * (KXY if wet else 1), Z * (KZ if wet else 1)
            net = math.pi * (149.5 - t) * t - n * 3.2 * t
            cap = {"螺栓單剪": n * BOLT, "箭身孔壁": n * SHELL, "肩部孔壁": n * D * t * xy,
                   "孔端撕裂": n * 2 * E_EDGE * t * z / math.sqrt(3), "層間淨斷面(Kt3)": net * z / 3}
            k = min(cap, key=cap.get)
            rows.append([t, n, "吸濕" if wet else "乾燥", *[round(v / F1, 2) for v in cap.values()], round(cap[k] / F2, 2), k,
                         "合格" if cap[k] / F1 > 2 else "不合格"])
head = ["肩部壁厚mm", "M3顆數", "狀態", "螺栓單剪", "箭身孔壁", "肩部孔壁", "孔端撕裂", "層間淨斷面Kt3", "對4.50kN最小", "控制", "判定"]
with open(sys.argv[1], "w", newline="", encoding="utf-8-sig") as f:
    csv.writer(f).writerows([head, *rows])
for r in rows: print(*r)
# 駐點溫度：35 °C 地面、最大速度 320 m/s（保守取海平面氣溫）
print("駐點溫度上限 °C", round(35 + 320 ** 2 / 2 / 1005, 1))
