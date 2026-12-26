import sys, json, numpy as np
sys.argv=['x','1.0',sys.argv[1] if len(sys.argv)>1 else '1.0']
import plate_topo as T
from shapely.geometry import Polygon
from shapely import vectorized
v = Polygon(json.load(open('gd_loops.json')))
rb = (~vectorized.contains(v, T.ec[:,0], T.ec[:,1])).astype(float)
rb[T.void]=0
u,K=T.solve(rb); vm=T.stresses(u,rb); q,tot=T.edge_load(u,K,nb=36)
area=(rb.sum())*T.h**2
print(dict(h=T.h, mass_est=round(area*7*2.7e-3,1), max_w=round(float(-u[0::3].min()),3), vm_max=round(float(vm[rb>0].max()),1), vm_p995=round(float(np.percentile(vm[rb>0],99.5)),1), glue_tau=round(float(q.max()/7),2)))
