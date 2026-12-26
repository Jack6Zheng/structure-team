"""Simplify a chosen cutouts JSON into compact loops for drawing in Fusion (mm, assembly XY)."""
import sys, json
from shapely.geometry import Polygon
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src))
def simp(pts, tol=0.08):
    p = Polygon(pts).simplify(tol, preserve_topology=True)
    return [[round(x, 3), round(y, 3)] for x, y in list(p.exterior.coords)[:-1]]
out = dict(result=d['result'], t_mm=d['t_mm'], tweb_mm=d['tweb_mm'],
           holes=[simp(h) for h in d['holes']], slots=[simp(s, 0.02) for s in d['slots']],
           wires=[[-39.0, 49.0], [39.0, -49.0]], wire_r=4.0)
pk = []
for w in d.get('web_pockets', []):
    pk.append(simp(w, 0.08))
out['web_pocket_ext'] = pk
json.dump(out, open(dst, 'w'))
print('holes', [len(h) for h in out['holes']], 'slots', [len(s) for s in out['slots']], 'pocket', [len(p) for p in pk])
