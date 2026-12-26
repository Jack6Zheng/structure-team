import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
from finmodal import modes
E, nu, rho = 50e9, 0.30, 1600.0     # quasi-isotropic T300/epoxy, equivalent isotropic plate
fins = [("現行 300/110/150 掠193 26層", .30,.11,.15,.193,.00313),
        ("新 200/70/115 掠90 26層",     .20,.07,.115,.09,.00313),
        ("候選 200/50/120 掠50 26層",   .20,.05,.12,.05,.00313),
        ("候選 200/70/115 掠80 20層",   .20,.07,.115,.08,.002408),
        ("K 220/80/130 26層",           .22,.08,.13,.14,.00313),
        ("I 240/80/120 26層",           .24,.08,.12,.16,.00313)]
rows=[]
for name,cr,ct,h,sw,t in fins:
    f,k = modes(cr,ct,h,sw,t,E,nu,rho,nref=6,k=4)
    fb = next(fi for fi,ki in zip(f,k) if ki=="bending")
    ft = next(fi for fi,ki in zip(f,k) if ki=="torsion")
    cm = 0.5*(cr+ct)
    rows.append((name,fb,ft,ft/fb,ft*cm))
base = rows[0][4]
for name,fb,ft,r,p in rows:
    print(f"{name:28s} 1st bending {fb:6.0f} Hz | 1st torsion {ft:6.0f} Hz | torsion/bending {r:4.2f} | flutter proxy x{p/base:4.2f}")
