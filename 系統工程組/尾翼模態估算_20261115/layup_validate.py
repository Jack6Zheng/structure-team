import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8")
from layup import *
half2nd = [0,45,90,-45]*3 + [0]          # 2nd review: [(0/45/90/-45)3/0]s
D = Dmat(half2nd); t = 26*TPLY
print("D (N·m) FE frame x=chord y=span:\n", np.round(D,2))
fin = Fin(0.30, 0.11, 0.15, 0.193)
f, k, _ = fin.modes(D, t)
print("2nd-review fin, 2nd-review layup:", " | ".join(f"{a:.1f} Hz {b}" for a,b in zip(f,k)))
print("ANSYS ACP (2nd review): 141.59 Hz bending, 349.09 Hz torsion")
