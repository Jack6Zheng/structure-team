import sys, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")
from finmodal import modes
# cantilever square plate a=b, clamped one edge: Leissa CFFF  lambda = w a^2 sqrt(rho h / D) = 3.492, 8.525, 21.43
a=0.2; t=0.002; E=70e9; nu=0.3; rho=2700
D=E*t**3/(12*(1-nu**2))
for nref in (4,5,6):
    f,k = modes(a, a, a, 0.0, t, E, nu, rho, nref=nref, k=4)
    lam = 2*np.pi*f*a*a*np.sqrt(rho*t/D)
    print("nref",nref,"lambda",np.round(lam,3),k)
print("Leissa CFFF nu=0.3: 3.471 8.507 21.29 27.20 (approx)")
