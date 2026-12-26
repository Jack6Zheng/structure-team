"""撰寫：◆CC 2026-12-25。靜載反力架有限元素分析，ANSYS MAPDL。
兩端各做四分之一對稱模型。零件之間是可分離的接觸（摩擦 0.2），不黏死。
A：玻纖管 → 壓板 → 橫梁 → 柱（到柱長一半）。B：M20 墊片 → 錨板 → 橫梁 → 柱。
用法：python 有限元素分析.py <A|B> <網格 mm> [塑性]
塑性：鋼材降伏 245 MPa，硬化 1000 MPa（EST），大變形開啟，加到 20 kN。   結果附加到 有限元素_結果.jsonl"""
import json, math, os, subprocess, sys, time
from pathlib import Path
from 治具尺寸 import *

case, h = sys.argv[1], float(sys.argv[2])
PLAST = len(sys.argv) > 3
LOADS = (4500., 5625., 9810., 15000., 20000.) if PLAST else (4500., 5625., 9810.)
wd = Path('D:/ANSYS_work/20261225/reaction_frame/%s_%g%s_%s' % (case, h, 'p' if PLAST else '', time.strftime('%H%M%S'))); wd.mkdir(parents=True)
RO, RI = 4., 1.7
TBL, NLG = ('TB,BISO,1\nTBDATA,1,245,1000', 'ON') if PLAST else ('', 'OFF')
ZM = Z1 + LC / 2


def rrect(x1, x2, y1, y2, r):
    """目前工作平面上的圓角矩形面積，存成元件 RR。"""
    c = [f"RECTNG,{x1 + r},{x2 - r},{y1},{y2}", f"RECTNG,{x1},{x2},{y1 + r},{y2 - r}"]
    c += [f"CYL4,{x},{y},{r}" for x in (x1 + r, x2 - r) for y in (y1 + r, y2 - r)]
    return "\n".join(c) + "\nAADD,ALL"


def hollow(name, x1, x2, y1, y2, ext):
    """空心圓角方管，沿 ext 擠出。"""
    return f"""ASEL,NONE
{rrect(x1, x2, y1, y2, RO)}
CM,AO,AREA
ASEL,NONE
{rrect(x1 + T, x2 - T, y1 + T, y2 - T, RI)}
CM,AI,AREA
CMSEL,S,AO
CMSEL,A,AI
ASBA,AO,AI
VSEL,NONE
VEXT,ALL,,,{ext}
CM,{name},VOLU
"""


q = "0,90"
plate = f"""VSEL,NONE
ASEL,NONE
BLOCK,0,{LB / 2},0,{PW / 2},0,{PT}
CM,V1,VOLU
VSEL,NONE
CYL4,0,0,{HOLE / 2},,,,{PT}
CYL4,{CX},{CY},{RODH / 2},,,,{PT}
CM,V2,VOLU
CMSEL,A,V1
VSBV,V1,V2
CM,PLA,VOLU
VSEL,NONE
CYL4,0,0,{TI / 2},0,{TO / 2},90,{-(TL - DZ)}
CM,DRV,VOLU
""" if case == "A" else f"""VSEL,NONE
ASEL,NONE
BLOCK,0,{AX / 2},0,{AY / 2},0,{PT}
CM,V1,VOLU
VSEL,NONE
CYL4,0,0,18,,,,{PT}
CM,V2,VOLU
CMSEL,A,V1
VSBV,V1,V2
CM,V3,VOLU
VSEL,NONE
CYL4,0,0,{SCRH / 2},0,18,90,{PT}
CMSEL,A,V3
VGLUE,ALL
CM,PLA,VOLU
"""
# 載荷面積
area = math.pi / 4 * ((TO / 2)**2 - (TI / 2)**2) if case == "A" else math.pi / 4 * (18**2 - (SCRH / 2)**2)


def pair(n, cbody, tbody, z):
    """接觸：cbody 與 tbody 在 z 面。"""
    return f"""MAT,3
REAL,{n}
CMSEL,S,{cbody}
ASLV,S
ASEL,R,LOC,Z,{z}
NSLA,S,1
CMSEL,S,{cbody}
ESLV,S
ESLN,R
TYPE,4
ESURF
ALLSEL
CMSEL,S,{tbody}
ASLV,S
ASEL,R,LOC,Z,{z}
NSLA,S,1
CMSEL,S,{tbody}
ESLV,S
ESLN,R
TYPE,3
ESURF
ALLSEL
"""


bodies = ["PLA", "BEAM", "COL"] + (["DRV"] if case == "A" else [])
size = dict(PLA=max(h, 4), BEAM=h, COL=h * 2, DRV=h)
apdl = f"""/BATCH
/NOPR
/NERR,200,99999999
/PREP7
ET,1,187
MP,EX,1,200000
MP,PRXY,1,0.3
{TBL}
MP,EX,2,18000
MP,PRXY,2,0.15
MP,MU,3,0.2
ET,3,170
ET,4,174
KEYOPT,4,10,2
KEYOPT,4,9,1
KEYOPT,4,5,1
{plate}
WPCSYS,-1,0
WPROTA,,,90
{hollow("BM0", -(PT + B), -PT, CY - B / 2, CY + B / 2, f"{LB / 2},0,0")}
WPCSYS,-1,0
VSEL,NONE
CYL4,{CX},{CY},{RODH / 2},,,,{PT + B + 10}
CM,V4,VOLU
CMSEL,A,BM0
VSBV,BM0,V4
CM,BEAM,VOLU
WPOFFS,0,0,{Z1}
{hollow("COL", CX - B / 2, CX + B / 2, CY - B / 2, CY + B / 2, f"0,0,{ZM - Z1}")}
WPCSYS,-1,0
ALLSEL
MSHAPE,1,3D
MSHKEY,0
TYPE,1
""" + "".join(f"CMSEL,S,{b}\nASLV,S\nMAT,{2 if b == 'DRV' else 1}\nREAL,1\nESIZE,{size[b]}\nVMESH,{b}\nALLSEL\n" for b in bodies)
apdl += pair(11, "BEAM", "PLA", PT) + pair(12, "COL", "BEAM", Z1)
if case == "A": apdl += pair(13, "DRV", "PLA", 0)
apdl += f"""NSEL,S,LOC,X,0
D,ALL,UX,0
NSEL,S,LOC,Y,0
D,ALL,UY,0
NSEL,S,LOC,Z,{ZM}
D,ALL,ALL,0
ALLSEL
CMSEL,S,{'DRV' if case == 'A' else 'PLA'}
ASLV,S
ASEL,R,LOC,Z,{-(TL - DZ) if case == 'A' else 0}
{'' if case == 'A' else 'CSYS,1' + chr(10) + 'ASEL,R,LOC,X,11,18' + chr(10) + 'CSYS,0'}
CM,LA,AREA
ASUM
*GET,LAREA,AREA,0,AREA
ALLSEL
FINISH
/SOLU
ANTYPE,STATIC
NLGEOM,{NLG}
AUTOTS,ON
NSUBST,4,100,2
OUTRES,ALL,LAST
EQSLV,SPARSE
""" + "".join(f"TIME,{i + 1}\nSFA,LA,1,PRES,{P / 4}/LAREA\nSOLVE\n" for i, P in enumerate(LOADS)) + "FINISH\n/POST1\n*CFOPEN,info,csv\n*VWRITE,LAREA\n(E16.8)\n*CFCLOS\n"
for i in range(len(LOADS)):
    apdl += f"SET,{i + 1},LAST\nALLSEL\nFSUM\n*GET,FZ,FSUM,0,ITEM,FZ\n"
    for b in bodies:
        apdl += f"""CMSEL,S,{b}
ESLV,S
NSLE,S
*GET,NN,NODE,0,COUNT
*GET,NMX,NODE,0,NUM,MAX
*DEL,MK,,NOPR
*DEL,A1,,NOPR
*DIM,MK,ARRAY,NMX
*DIM,A1,ARRAY,NMX,7
*VGET,A1(1,7),NODE,1,EPPL,EQV
*VGET,MK(1),NODE,1,NSEL
*VGET,A1(1,1),NODE,1,LOC,X
*VGET,A1(1,2),NODE,1,LOC,Y
*VGET,A1(1,3),NODE,1,LOC,Z
*VGET,A1(1,4),NODE,1,S,EQV
*VGET,A1(1,5),NODE,1,U,Z
*VGET,A1(1,6),NODE,1,S,Z
*VMASK,MK(1)
*CFOPEN,r{i}_{b},csv
*VMASK,MK(1)
*VWRITE,A1(1,1),A1(1,2),A1(1,3),A1(1,4),A1(1,5),A1(1,6),A1(1,7)
(E14.6,',',E14.6,',',E14.6,',',E14.6,',',E14.6,',',E14.6,',',E14.6)
*CFCLOS
ALLSEL
"""
apdl += """/SHOW,PNG
/RGB,INDEX,100,100,100,0
/RGB,INDEX,0,0,0,15
/VIEW,1,-1,-0.8,-1
/ANG,1
SET,2,LAST
CMSEL,S,PLA
CMSEL,A,BEAM
CMSEL,A,COL
ESLV,S
ESEL,R,TYPE,,1
NSEL,S,LOC,Z,-1,200
ESLN,R,1
PLNSOL,S,EQV
/SHOW,CLOSE
FINISH
/EXIT,NOSAVE
"""
(wd / "in.dat").write_text(apdl); t0 = time.time()
subprocess.run([os.path.join(os.environ["ANSYS261_DIR"], "bin", "winx64", "ANSYS261.exe"), "-b", "-np", "4", "-dir", str(wd), "-j", "f", "-i", str(wd / "in.dat"), "-o", str(wd / "out.txt")], cwd=wd, timeout=1800)
out = (wd / "out.txt").read_text(errors="ignore"); err = "".join(p.read_text(errors="ignore") for p in wd.glob("f*.err"))
print(wd, "錯誤", err.count("*** ERROR"), "秒", round(time.time() - t0))
if err.count("*** ERROR"): print(err[err.index("*** ERROR"):][:900])
rd = lambda p: [[float(v) for v in l.split(",")] for l in p.read_text().splitlines() if l.strip()]
with open("有限元素_結果.jsonl", "a", encoding="utf-8") as f:
    for i, P in enumerate(LOADS):
        r = dict(case=case, h=h, 塑性=PLAST, P=P, area=rd(wd / "info.csv")[0][0], area_ref=round(area, 2), nodes=0)
        for b in bodies:
            a = rd(wd / f"r{i}_{b}.csv"); r["nodes"] += len(a); a = [v for v in a if v[3] > 0]; s = sorted(a, key=lambda v: v[3]); m = s[-1]
            r[b] = dict(vm=round(m[3], 1), at=[round(v, 1) for v in m[:3]], p999=round(s[int(len(s) * .999)][3], 1), eppl=round(max(v[6] for v in a) * 100, 4), uz=[round(min(v[4] for v in a), 3), round(max(v[4] for v in a), 3)])
            if b == "DRV":
                bins = [[] for _ in range(9)]
                for v in a:
                    if -60 < v[2] < -40: bins[min(8, int(math.degrees(math.atan2(v[1], v[0])) / 10))].append(v[5])
                r["tube_sz"] = [round(sum(k) / len(k), 2) for k in bins]
        f.write(json.dumps(r, ensure_ascii=False) + "\n"); print(json.dumps(r, ensure_ascii=False))
