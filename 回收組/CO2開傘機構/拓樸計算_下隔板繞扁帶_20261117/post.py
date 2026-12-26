"""Remove unloaded peninsulas (e.g. stubs off the wire bosses) from a SIMP result, then save as a new tag."""
import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import sys, os, numpy as np
src, dst, VMIN = sys.argv[1], sys.argv[2], float(sys.argv[3])
sys.argv = ['x', '1.0', '1.0']
import plate_wrap as T
d = np.load(f'res_vf{src}.npz'); rho = d['rho'].copy()
for it in range(6):
    rb = (rho > 0.5).astype(float); rb[T.void] = 0; rb[T.solid] = 1
    vm = None
    for Fv in T.FS:
        u, K = T.solve(rb, Fv); v = T.stresses(u, rb); vm = v if vm is None else np.maximum(vm, v)
    kill = (rb > 0) & T.free & (vm < VMIN)
    print('pass', it, 'remove', int(kill.sum()))
    if not kill.any(): break
    rho[kill] = 0.0
np.savez(f'res_vf{dst}.npz', ec=d['ec'], rho=rho, h=d['h'], solid=d['solid'], void=d['void'])
