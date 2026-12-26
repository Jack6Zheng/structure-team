import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import os, sys, json, time, numpy as np
sys.argv=['x','1.0','1.0']
import plate_wrap as T
t0=time.time()
rb=np.where(T.void,0.0,1.0)
out=[]
for Fv in T.FS:
    u,K=T.solve(rb,Fv); vm=T.stresses(u,rb); q,tot=T.edge_load(u,K,nb=36,Fv=Fv)
    out.append((float(vm[rb>0].max()), float(np.percentile(vm[rb>0],99.5)), float(q.max()/T.t), float(-u[0::3].min()), float(tot)))
mass=(rb*T.te).sum()*T.h**2*2.7e-3
print(json.dumps(dict(t=T.t, tweb=T.TWEB, mass_g=round(mass,1), vm_max=round(max(o[0] for o in out),1), vm_p995=round(max(o[1] for o in out),1),
  tau=round(max(o[2] for o in out),2), w=round(max(o[3] for o in out),3), react=round(out[0][4],0), nsolid=int(T.solid.sum()), nvoid=int(T.void.sum()), sec=round(time.time()-t0,1))))
