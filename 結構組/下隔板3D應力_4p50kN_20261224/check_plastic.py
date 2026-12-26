"""撰寫：◆CC 2026-12-24。6061-T6 雙線性彈塑性（降伏 276 MPa，切線模數 700 MPa，EST），大變形；載荷逐步加到 13.5 kN 或不收斂為止。
沿用 check_tet.py 的 A 網格；外圓柱面全固定。用法同 check_tet.py。"""
import sys, os
here = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(here, 'check_tet.py'), encoding='utf-8').read(); s = s[:s.index("rows = []\nfor nm, hf, hc")]
s = s.replace("/INPUT,b,txt\\nFINISH\\n/SOLU\\nEQSLV,SPARSE\\nSOLVE\\nFINISH\\n/POST1\\nSET,LAST\\n",
 "/INPUT,b,txt\\nTB,BISO,1\\nTBDATA,1,276,700\\nFCUM,REPL\\nFINISH\\n/SOLU\\nNLGEOM,ON\\nEQSLV,SPARSE\\nAUTOTS,ON\\nOUTRES,ALL,LAST\\n*DO,I,1,12\\n*IF,I,GT,1,THEN\\nFSCALE,I/(I-1)\\n*ENDIF\\nTIME,I\\nNSUBST,4,100,2\\nNCNV,0\\nSOLVE\\n*ENDDO\\nFINISH\\n/POST1\\n")
s = s.replace("/INPUT,b,txt\\nTB", "/INPUT,b,txt\\nFSCALE,0.25\\nTB")                      # 第 1 步 1.125 kN，第 4 步 4.5 kN
i = s.index("*DIM,SV,ARRAY"); j = s.index('/EXIT,NOSAVE', i)
s = s[:i] + "*DIM,EP,ARRAY,{len(X)}\\n*DIM,DZ,ARRAY,{len(X)}\\n*CFOPEN,res,csv\\n*DO,I,1,12\\nSET,I,LAST\\n*GET,TT,ACTIVE,0,SET,TIME\\n*VGET,EP(1),NODE,1,EPPL,EQV\\n*VGET,DZ(1),NODE,1,U,Z\\n*VSCFUN,EM,MAX,EP(1)\\n*VSCFUN,DM,MAX,DZ(1)\\n*VWRITE,I,TT,EM,DM\\n(F6.1,',',F10.4,',',E14.6,',',E14.6)\\n*ENDDO\\n*CFCLOS\\nFINISH\\n" + s[j:]
k = s.index("    s = np.loadtxt(os.path.join(wd, 'res.csv'))"); s = s[:k] + "    r = np.loadtxt(os.path.join(wd, 'res.csv'), delimiter=','); return r, wd\n"
sys.argv[0] = os.path.join(here, 'check_tet.py'); __file__ = sys.argv[0]; exec(s)
M = solid(1.9, 6); r, wd = go('plastic', *M, 'wrap'); prev = -1; L = ['load_kN,max_plastic_strain_pct,max_uz_mm']
for a in r:
    if a[1] <= prev or abs(a[1]-a[0]) > 1e-3: break
    prev = a[1]; L.append(f'{a[1]*1.125:.3f},{a[2]*100:.3f},{a[3]:.3f}')
open(os.path.join(out, '彈塑性_載荷位移.csv'), 'w', encoding='utf-8').write('\n'.join(L)); print('\n'.join(L)); print(wd)
