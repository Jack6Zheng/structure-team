"""Post-process SIMP results: threshold, enforce 3 mm cutter (open/close r=1.6),
re-attach preserved regions, and re-analyse binary layout with the plate FE."""
import sys, json, numpy as np
sys.argv = ['x', '1.0', '1.0']
import plate_topo as T
from scipy import ndimage
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

h = T.h; n = int(round(2*T.R/h))
ix = np.round((T.ec[:, 0]+T.R-h/2)/h).astype(int); iy = np.round((T.ec[:, 1]+T.R-h/2)/h).astype(int)

def to_grid(v):
    g = np.zeros((n, n)); g[ix, iy] = v; return g
def from_grid(g): return g[ix, iy]
inside = to_grid(np.ones(T.ne)) > 0
disk = lambda r: (lambda k: (np.add.outer(k**2, k**2) <= (r/h)**2))(np.arange(-int(np.ceil(r/h)), int(np.ceil(r/h))+1))

def clean(rho, thr=0.5, rtool=1.6):
    g = to_grid(rho) > thr
    g = ndimage.binary_closing(g, disk(rtool))      # fill slots narrower than the cutter
    g = ndimage.binary_opening(g, disk(rtool))      # remove features thinner than the cutter (approx.)
    g &= inside
    s = to_grid(T.solid.astype(float)) > 0; v = to_grid(T.void.astype(float)) > 0
    g = (g | s) & ~v
    lab, nl = ndimage.label(g)                      # keep only the part connected to the ring
    ring_lab = np.bincount(lab[s & (lab > 0)]).argmax()
    g = lab == ring_lab
    return from_grid(g.astype(float))

def analyse(rb):
    u, K = T.solve(rb); vm = T.stresses(u, rb)
    q, tot = T.edge_load(u, K, nb=36)
    area = rb.sum()*h*h
    return dict(mass_g=round(area*T.t*2.70e-3, 1), max_w_mm=round(float(-u[0::3].min()), 3),
                vm_max=round(float(vm[rb > 0].max()), 1), vm_p995=round(float(np.percentile(vm[rb > 0], 99.5)), 1),
                glue_q_max=round(float(q.max()), 1), glue_q_mean=round(float(q.mean()), 1),
                glue_tau_max_MPa=round(float(q.max()/T.t), 2)), vm, q

out = {}
for tag in sys_tags if (sys_tags := []) else ['1.00', '0.45', '0.30']:
    d = np.load(f'res_vf{tag}.npz')
    rb = clean(d['rho']) if tag != '1.00' else np.ones(T.ne)
    res, vm, q = analyse(rb)
    out[tag] = res; print(tag, json.dumps(res), flush=True)
    np.save(f'bin_vf{tag}.npy', rb)
    fig, ax = plt.subplots(1, 2, figsize=(11, 5))
    ax[0].imshow(to_grid(rb).T, origin='lower', extent=[-75, 75, -75, 75], cmap='Greys')
    ax[0].set_title(f'VF {tag}: {res["mass_g"]} g')
    sc = ax[1].scatter(T.ec[rb > 0, 0], T.ec[rb > 0, 1], c=vm[rb > 0], s=1, cmap='turbo', vmax=200)
    plt.colorbar(sc, ax=ax[1], label='von Mises MPa'); ax[1].set_aspect('equal')
    ax[1].set_title(f'max {res["vm_max"]} MPa, glue tau max {res["glue_tau_max_MPa"]} MPa')
    fig.savefig(f'vf{tag}.png', dpi=90); plt.close(fig)
json.dump(out, open('summary.json', 'w'), indent=1)
