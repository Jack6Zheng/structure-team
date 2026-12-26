下隔板自算拓樸（2026-11-06）
- plate_topo.py：Mindlin 板有限元素 + SIMP（10 kN，4 支 U 型螺栓腳各 2.5 kN，周邊簡支＝膠層）。用法：RMIN=5 TAG=r5 python3 plate_topo.py 0.40 1.0
- geometry.py：密度場轉 CNC 可銑 2.5D 挖空（⌀3 刀具），OFF=1.5 為定案（223 g）
- evaluate.py / eval_gd.py：同一模型比較實心、自算、Fusion 衍生式設計（115 g）
- cutouts_vf0.40r5_o1.5.json：定案挖空 10 孔輪廓（mm，組裝座標）
- geom_vf0.40r5_o1.5.png：外形與應力分布
結果（板模型，僅供相對比較）：223 g、p99.5 159 MPa、局部最大 221 MPa、膠層最大剪應力約 9.7 MPa。
需 Fusion 3D 靜力分析與 10 kN 膠黏試片驗證。
