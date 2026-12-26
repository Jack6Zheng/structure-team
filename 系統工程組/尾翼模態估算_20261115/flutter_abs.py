import math, sys
sys.stdout.reconfigure(encoding="utf-8")
rho_s=1600; t=0.00313; Vmax=299.1; a0=340.3; V09=0.9*a0
cal=141.59/151.0   # ANSYS (2nd review) / open-source bending freq of current fin
fins={"現行 300/110/150":(0.30,0.11,0.15,151.0,368.0),"新 200/70/115":(0.20,0.07,0.115,281.0,755.0)}
print(f"freq calibration to 2nd-review ANSYS: x{cal:.3f} (torsion check {349.09/368:.3f})")
for name,(cr,ct,h,fb,ft) in fins.items():
    fb*=cal; ft*=cal
    c=cr-(cr-ct)*0.75; b=c/2
    for rho in (1.225,):
        mu=rho_s*t*c/(math.pi*rho*b*b)
        R=fb/ft
        Vp=b*2*math.pi*ft*math.sqrt(mu*(1-R*R)/3)     # Pines-type binary flutter, EA & CG at mid-chord, r_a^2=1/3
    # NACA TN4197, G of QI laminate
    G=50e9/(2*1.3); P=101325; S=0.5*(cr+ct)*h; AR=h*h/S; lam=ct/cr
    Vn=a0*math.sqrt(G/((1.337*AR**3*P*(lam+1))/(2*(AR+2)*(t/cr)**3)))
    print(f"{name}: bending {fb:.0f} Hz torsion {ft:.0f} Hz | mu {mu:.1f} | Pines-type Vf {Vp:.0f} m/s -> SF {Vp/Vmax:.2f} (vs 0.9M {Vp/V09:.2f}) | NACA TN4197 Vf {Vn:.0f} m/s -> SF {Vn/Vmax:.2f}")
