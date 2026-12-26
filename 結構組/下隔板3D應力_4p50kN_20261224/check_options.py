"""撰寫：◆CC 2026-12-24。改法比較：厚區厚度與口袋交角半徑，用 check_tet.py 的 A 網格、外圓柱面全固定、4.50 kN。
用法：python check_options.py <param_design.py 資料夾> <暫存> <輸出> <厚度> <交角R>"""
import sys, os
T_, F_ = sys.argv[4:6]; sys.argv = sys.argv[:4]; here = os.path.dirname(os.path.abspath(__file__)); __file__ = os.path.join(here, 'check_tet.py')
s = open(__file__, encoding='utf-8').read(); s = s[:s.index("rows = []\nfor nm, hf, hc")]
s = s.replace("exec(src[:src.index('def slot(P)')])", f"src = src.replace('TMAX = 7.2', 'TMAX = {T_}').replace('TF=2.0', 'TF={F_}'); exec(src[:src.index('def slot(P)')])").replace('+(z-7.2)^2', f'+(z-{T_})^2')
exec(s); M = solid(1.9, 6)
for ld in ('wrap', 'vert'): r = go(f't{T_}_R{F_}_{ld}', *M, ld); open(os.path.join(tmp, 'opt.csv'), 'a').write(f"{T_},{F_},{ld},{mass:.1f},{r['vm_max']},{r['vm_pad_inner_top']},{r['at']}\n")
