"""把 V11 重跑的落點組併回 V10 的 5,000 組，並檢查沒重跑的組會不會翻盤。撰寫：◆CC 2026-12-26。
用法：python 合併落點.py <重跑結果夾> <V10 落點夾> <輸出夾>。V10 與 V11 用同一組亂數。"""
import csv, glob, sys
new, old, out = sys.argv[1:4]
for tag, src, dst in (("heavy", old + "/落點全部.csv", "落點_28.5kg.csv"), ("light", old + "/最輕27.15kg/落點全部.csv", "落點_最輕27.31kg.csv")):
    rows = list(csv.DictReader(open(src, encoding="utf-8-sig")))
    re = {}
    for f in glob.glob(f"{new}/mc_{tag}_*.csv"):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            assert "ERROR" not in (r["profile"] or ""), r
            re[r["id"]] = r
    band = 40 if tag == "heavy" else 80
    lay = {r["id"]: r for r in rows if r["wind_set"] == "layer"}
    near = {i for i, r in lay.items() if abs(float(r["edge_m"])) < band}
    d = [max(abs(float(re[i][k]) - float(lay[i][k])) for k in ("east_m", "north_m")) for i in re]
    de = [abs(float(re[i]["edge_m"]) - float(lay[i]["edge_m"])) for i in re]
    flip = [i for i in re if re[i]["in_zone"] != lay[i]["in_zone"]]
    print(tag, "重跑", len(re), "邊界帶", len(near), "缺", len(near - set(re)), "座標差最大", round(max(d), 1), "邊距差最大", round(max(de), 1), "翻盤", len(flip))
    print("  最高點差", round(max(abs(float(re[i]["apogee_m"]) - float(lay[i]["apogee_m"])) for i in re), 1))
    m = [re.get(r["id"], r) if r["wind_set"] == "layer" else r for r in rows]
    L = [r for r in m if r["wind_set"] == "layer"]; o = [r for r in L if r["in_zone"] == "false"]
    e = sorted(-float(r["edge_m"]) for r in o)
    print("  出界", len(o), f"{len(o)/len(L):.2%}", "中位", e[len(e) // 2], "最遠", e[-1], "西側", sum(float(r["east_m"]) < 0 for r in o),
          "著水最大", max(float(r["ground_v_mps"]) for r in o), "最高點<3000", f"{sum(float(r['apogee_m']) < 3000 for r in L)/len(L):.1%}")
    F = [r for r in m if r["wind_set"] == "flat"]; print("  全高度同風速出界", sum(r["in_zone"] == "false" for r in F), "（V10 資料，未重跑）")
    if tag == "heavy":
        with open(f"{out}/{dst}", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(m)
