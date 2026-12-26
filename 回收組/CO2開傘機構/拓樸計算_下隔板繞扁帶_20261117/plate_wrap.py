import sys as _s, os as _o; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
"""2.5D topology optimisation of the lower bulkhead (6061, t=7 mm, disk R75).
Reissner-Mindlin Q4 plate, SIMP, density filter, OC. Out-of-plane load from
4 U-bolt legs (washer annulus r5-10, 2500 N each, total 10 kN).
Edge (r >= R-0.5h) simply supported = glue line (w = 0)."""
import sys, json, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spla

import os
E, nu, t = 68.9e3, 0.33, float(os.environ.get('T', 7.0))          # MPa, mm
R, h = 75.0, float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
VF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
import os
P, RMIN, ITERS = 3.0, float(os.environ.get("RMIN", 3.0)), int(os.environ.get("ITERS", 120))
LEGS = [(-46.67, -17.33), (46.67, 17.33), (17.33, 46.67), (-17.33, -46.67)]
WIRES = [(-39.0, 49.0), (39.0, -49.0)]
F_LEG = float(os.environ.get('FLEG', 2500.0))
CASE = os.environ.get('CASE', 'sym')   # sym: 4 legs share; single: one U-bolt (2 legs) at a time

# ---------- element matrix (square h x h) ----------
Db1 = E/(12*(1-nu**2))*np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1-nu)/2]])
Ds1 = 5/6*E/(2*(1+nu))*np.eye(2)
Db = Db1*t**3; Ds = Ds1*t
xi_n = np.array([-1, 1, 1, -1]); eta_n = np.array([-1, -1, 1, 1])
def shape(xi, eta):
    N = 0.25*(1+xi*xi_n)*(1+eta*eta_n)
    dNx = 0.25*xi_n*(1+eta*eta_n)*(2/h); dNy = 0.25*eta_n*(1+xi*xi_n)*(2/h)
    return N, dNx, dNy
def Bb(xi, eta):
    N, dx, dy = shape(xi, eta); B = np.zeros((3, 12))
    for i in range(4):  # dofs: w, phx, phy
        B[0, 3*i+1] = dx[i]; B[1, 3*i+2] = dy[i]
        B[2, 3*i+1] = dy[i]; B[2, 3*i+2] = dx[i]
    return B
def Bs(xi, eta):
    N, dx, dy = shape(xi, eta); B = np.zeros((2, 12))
    for i in range(4):
        B[0, 3*i] = dx[i]; B[0, 3*i+1] = N[i]
        B[1, 3*i] = dy[i]; B[1, 3*i+2] = N[i]
    return B
detJ = (h/2)**2; g = 1/np.sqrt(3)
KEb = np.zeros((12, 12))
for a in (-g, g):
    for b in (-g, g):
        B = Bb(a, b); KEb += B.T@Db1@B*detJ
B = Bs(0, 0); KEs = B.T@Ds1@B*detJ*4
KE = KEb*t**3 + KEs*t
B0 = Bb(0, 0)

# ---------- mesh ----------
n = int(round(2*R/h)); xs = -R + h*np.arange(n+1)
X, Y = np.meshgrid(xs, xs, indexing='ij')
nid = np.arange((n+1)**2).reshape(n+1, n+1)
ec = []; conn = []
for i in range(n):
    for j in range(n):
        cx, cy = xs[i]+h/2, xs[j]+h/2
        if np.hypot(cx, cy) <= R:
            ec.append((cx, cy)); conn.append([nid[i, j], nid[i+1, j], nid[i+1, j+1], nid[i, j+1]])
ec = np.array(ec); conn = np.array(conn); ne = len(ec)
used = np.unique(conn); remap = -np.ones((n+1)**2, int); remap[used] = np.arange(len(used))
conn = remap[conn]; nx = X.ravel()[used]; ny = Y.ravel()[used]; nn = len(used); ndof = 3*nn
edof = np.zeros((ne, 12), int)
for k in range(4):
    for d in range(3): edof[:, 3*k+d] = 3*conn[:, k]+d
iK = np.kron(edof, np.ones((12, 1), int)).ravel(); jK = np.kron(edof, np.ones((1, 12), int)).ravel()

# ---------- regions ----------
r_e = np.hypot(ec[:, 0], ec[:, 1])
def near(pts, rad, xy):
    m = np.zeros(len(xy), bool)
    for (px, py) in pts: m |= np.hypot(xy[:, 0]-px, xy[:, 1]-py) <= rad
    return m
SL, SW, MARG = float(os.environ.get('SLOTL', 27.0)), float(os.environ.get('SLOTW', 6.0)), float(os.environ.get('MARG', 4.0))
PAIRS = [(0, 3), (1, 2)]                       # legs of U-bolt 1 and U-bolt 2 -> one bridge each
LOOP = os.environ.get('CASE', '') == 'loop'
RS = float(os.environ.get('RSLOT', 52.0))         # loop mode: one slot pair on the 45 deg diagonal at radius RS
def slot_mask(xy, c, nvec, L, W):
    d = xy - np.array(c); a = d@nvec; b = d@np.array([nvec[1], -nvec[0]])
    a = np.clip(np.abs(a) - (L-W)/2, 0, None)   # stadium: straight part L-W, round ends radius W/2
    return np.hypot(a, b) <= W/2
SLOTS, BR = [], []
if LOOP:
    dg = np.array([1.0, 1.0])/np.sqrt(2); tg = np.array([-dg[1], dg[0]])
    SLOTS = [(tuple(RS*dg), tg), (tuple(-RS*dg), tg)]
for i, j in ([] if LOOP else PAIRS):
    p, q = np.array(LEGS[i]), np.array(LEGS[j]); dvec = (q-p)/np.linalg.norm(q-p); nvec = np.array([-dvec[1], dvec[0]])
    SLOTS += [(tuple(p), nvec), (tuple(q), nvec)]; BR.append((p, q, dvec, nvec))
def br_mask(xy, k, grow=0.0):
    p, q, dvec, nvec = BR[k]; d = xy - p; a = d@dvec; b = d@nvec; Lb = np.linalg.norm(q-p)
    return (a >= SW/2-grow) & (a <= Lb-SW/2+grow) & (np.abs(b) <= SL/2+grow)
void = np.zeros(len(ec), bool)
for c, nv in SLOTS: void |= slot_mask(ec, c, nv, SL, SW)
void |= near(WIRES, 4.0, ec)
keep = np.zeros(len(ec), bool)
for c, nv in SLOTS: keep |= slot_mask(ec, c, nv, SL+2*MARG, SW+2*MARG)
for k in range(len(BR)): keep |= br_mask(ec, k, MARG)
solid = ((r_e >= R-6.0) | keep | near(WIRES, 7.0, ec)) & ~void
free = ~(void | solid)
TWEB = float(os.environ.get('TWEB', t))
te = np.where(solid, t, TWEB)                    # keep zones (ring, bridges, slot rims, bosses) at full t
RF = float(os.environ.get('FILLET', 0.0))        # R of the inner bottom slot edge (webbing turn)
def fillet_band(xy):
    m = np.zeros(len(xy), bool)
    for c, tg_ in SLOTS:
        c = np.array(c); rad = -c/np.linalg.norm(c); d = xy - c
        a = d@rad; b = d@tg_
        m |= (a >= SW/2) & (a <= SW/2+RF) & (np.abs(b) <= (SL-SW)/2)
    return m
if RF > 0:
    te = te.copy(); te[fillet_band(ec)] = t - RF*(1-np.pi/4)   # mean thickness left in the rounded band
KEl = (KEb.ravel()[None, :]*te[:, None]**3 + KEs.ravel()[None, :]*te[:, None])   # ne x 144

# ---------- BCs & load ----------
r_n = np.hypot(nx, ny)
# boundary nodes: those on the outer staircase edge (belong to < 4 elements)
cnt = np.bincount(conn.ravel(), minlength=nn)
bnd = np.where((cnt < 4) & (r_n > R-3*h))[0]
fixed = 3*bnd
def bridge_load(k, f):
    Fv = np.zeros(ndof); p, q, dvec, nvec = BR[k]; xy = np.c_[nx, ny]
    sel = np.where(br_mask(xy, k) & (np.abs((xy-p)@nvec) <= 12.5))[0]   # 25 mm webbing contact
    Fv[3*sel] -= f/len(sel); return Fv
def leg_load(idx, f):
    Fv = np.zeros(ndof)
    for k in idx:
        px, py = LEGS[k]; d = np.hypot(nx-px, ny-py); sel = np.where((d >= 5.0) & (d <= 10.0))[0]
        Fv[3*sel] -= f/len(sel)
    return Fv
FTOT = float(os.environ.get('FTOT', 3700.0))
def loop_load(f):
    # webbing turns at the inner (centre-side) edge of each slot: F/2 per slot, spread over 25 mm of edge
    Fv = np.zeros(ndof); xy = np.c_[nx, ny]
    for c, tg in SLOTS:
        c = np.array(c); rad = -c/np.linalg.norm(c)                 # unit vector toward the plate centre
        d = xy - c; a = d@rad; b = d@tg
        a0 = SW/2 + (RF*(1-np.cos(np.pi/4)) if RF > 0 else 0.0)        # resultant of contact on the arc
        sel = np.where((a >= a0) & (a <= a0+2.0) & (np.abs(b) <= 12.5))[0]
        Fv[3*sel] -= (f/2)/len(sel)
    return Fv
if CASE == 'loop': FS = [loop_load(FTOT)]
elif CASE == 'wrap': FS = [bridge_load(0, FTOT), bridge_load(1, FTOT)]
elif CASE == 'sym': FS = [leg_load([0, 1, 2, 3], F_LEG)]
else: FS = [leg_load([0, 3], 2*F_LEG), leg_load([1, 2], 2*F_LEG)]
F = FS[0]
freedofs = np.setdiff1d(np.arange(ndof), fixed)

# ---------- symmetry (D2 about the webbing diagonal y=x and y=-x) ----------
SYM = os.environ.get('SYM', '0') == '1'
_gi = np.round((ec[:, 0]+R-h/2)/h).astype(int); _gj = np.round((ec[:, 1]+R-h/2)/h).astype(int)
_lut = -np.ones((n, n), int); _lut[_gi, _gj] = np.arange(ne)
SYMMAPS = [_lut[_gj, _gi], _lut[n-1-_gj, n-1-_gi], _lut[n-1-_gi, n-1-_gj]]
def symavg(v):
    acc = v.copy(); cnt = np.ones(ne)
    for mp in SYMMAPS:
        ok = mp >= 0; acc[ok] += v[mp[ok]]; cnt[ok] += 1
    return acc/cnt
# ---------- filter ----------
from scipy.spatial import cKDTree
tree = cKDTree(ec); pairs = tree.query_pairs(RMIN, output_type='ndarray')
ii = np.concatenate([pairs[:, 0], pairs[:, 1], np.arange(ne)])
jj = np.concatenate([pairs[:, 1], pairs[:, 0], np.arange(ne)])
ww = RMIN - np.hypot(*(ec[ii]-ec[jj]).T)
H = sp.csr_matrix((ww, (ii, jj)), shape=(ne, ne)); Hs = np.asarray(H.sum(1)).ravel()

def solve(rho, Fv=None):
    Fv = F if Fv is None else Fv
    sK = (KEl*(1e-6+rho[:, None]**P*(1-1e-6))).ravel()
    K = sp.coo_matrix((sK, (iK, jK)), shape=(ndof, ndof)).tocsc()
    u = np.zeros(ndof)
    u[freedofs] = spla.spsolve(K[freedofs][:, freedofs], Fv[freedofs])
    return u, K

def stresses(u, rho):
    ue = u[edof]; kap = ue@B0.T; M = (kap@Db1.T)*te[:, None]**3
    s = 6*M/te[:, None]**2; vm = np.sqrt(s[:, 0]**2 - s[:, 0]*s[:, 1] + s[:, 1]**2 + 3*s[:, 2]**2)
    return vm

def edge_load(u, K, nb=72, Fv=None):
    Fv = F if Fv is None else Fv
    Rf = K@u - Fv; react = Rf[fixed]
    th = np.arctan2(ny[bnd], nx[bnd]); bins = ((th+np.pi)/(2*np.pi)*nb).astype(int) % nb
    q = np.bincount(bins, weights=react, minlength=nb)/(2*np.pi*R/nb)
    return q, react.sum()

if __name__ == '__main__':
    x = np.where(solid, 1.0, np.where(void, 0.0, VF))
    WB = os.environ.get('WBOSS_FREE', '0') == '1'
    target = VF*free.sum() + solid.sum()
    for it in range(ITERS):
        xp = np.asarray(H@x).ravel()/Hs
        xp[solid] = 1; xp[void] = 0
        ce = 0
        for Fv in FS:
            u, K = solve(xp, Fv)
            ue_ = u[edof]; ce = ce + np.einsum('ij,ij->i', ue_, np.einsum('ijk,ik->ij', KEl.reshape(-1, 12, 12), ue_))
        c = ((1e-6+xp**P*(1-1e-6))*ce).sum()
        dc = -P*xp**(P-1)*ce; dv = np.ones(ne)
        dc = np.asarray(H@(dc/Hs)).ravel(); dv = np.asarray(H@(dv/Hs)).ravel()
        if SYM: dc = symavg(dc); dv = symavg(dv)
        l1, l2, mv = 0, 1e12, 0.15
        while (l2-l1)/(l1+l2+1e-30) > 1e-4:
            lm = 0.5*(l1+l2)
            xn = np.clip(x*np.sqrt(np.maximum(-dc, 1e-30)/dv/lm), np.maximum(0, x-mv), np.minimum(1, x+mv))
            xn[solid] = 1; xn[void] = 0
            if xn.sum() > target: l1 = lm
            else: l2 = lm
        ch = np.abs(xn-x).max(); x = xn
        if it % 10 == 0 or ch < 0.005:
            print(f'it {it} c {c:.1f} vol {x.mean():.3f} ch {ch:.3f}', flush=True)
        if ch < 0.005 and it > 30: break
    xp = np.asarray(H@x).ravel()/Hs; xp[solid] = 1; xp[void] = 0
    np.savez(f'res_vf{VF:.2f}{os.environ.get("TAG","")}.npz', ec=ec, rho=xp, h=h, solid=solid, void=void)
    print('saved')
