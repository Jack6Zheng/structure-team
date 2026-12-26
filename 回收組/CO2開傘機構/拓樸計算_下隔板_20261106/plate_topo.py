"""2.5D topology optimisation of the lower bulkhead (6061, t=7 mm, disk R75).
Reissner-Mindlin Q4 plate, SIMP, density filter, OC. Out-of-plane load from
4 U-bolt legs (washer annulus r5-10, 2500 N each, total 10 kN).
Edge (r >= R-0.5h) simply supported = glue line (w = 0)."""
import sys, json, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spla

E, nu, t = 68.9e3, 0.33, 7.0          # MPa, mm
R, h = 75.0, float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
VF = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
import os
P, RMIN, ITERS = 3.0, float(os.environ.get("RMIN", 3.0)), int(os.environ.get("ITERS", 120))
LEGS = [(-46.67, -17.33), (46.67, 17.33), (17.33, 46.67), (-17.33, -46.67)]
WIRES = [(-39.0, 49.0), (39.0, -49.0)]
F_LEG = 2500.0

# ---------- element matrix (square h x h) ----------
Db = E*t**3/(12*(1-nu**2))*np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1-nu)/2]])
Ds = 5/6*E/(2*(1+nu))*t*np.eye(2)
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
KE = np.zeros((12, 12))
for a in (-g, g):
    for b in (-g, g):
        B = Bb(a, b); KE += B.T@Db@B*detJ
B = Bs(0, 0); KE += B.T@Ds@B*detJ*4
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
void = near(LEGS, 5.0, ec) | near(WIRES, 4.0, ec)
solid = ((r_e >= R-6.0) | near(LEGS, 13.0, ec) | near(WIRES, 7.0, ec)) & ~void
free = ~(void | solid)

# ---------- BCs & load ----------
r_n = np.hypot(nx, ny)
# boundary nodes: those on the outer staircase edge (belong to < 4 elements)
cnt = np.bincount(conn.ravel(), minlength=nn)
bnd = np.where((cnt < 4) & (r_n > R-3*h))[0]
fixed = 3*bnd
F = np.zeros(ndof)
for (px, py) in LEGS:
    d = np.hypot(nx-px, ny-py); sel = np.where((d >= 5.0) & (d <= 10.0))[0]
    F[3*sel] -= F_LEG/len(sel)
freedofs = np.setdiff1d(np.arange(ndof), fixed)

# ---------- filter ----------
from scipy.spatial import cKDTree
tree = cKDTree(ec); pairs = tree.query_pairs(RMIN, output_type='ndarray')
ii = np.concatenate([pairs[:, 0], pairs[:, 1], np.arange(ne)])
jj = np.concatenate([pairs[:, 1], pairs[:, 0], np.arange(ne)])
ww = RMIN - np.hypot(*(ec[ii]-ec[jj]).T)
H = sp.csr_matrix((ww, (ii, jj)), shape=(ne, ne)); Hs = np.asarray(H.sum(1)).ravel()

def solve(rho):
    sK = (KE.ravel()[None, :]*(1e-6+rho[:, None]**P*(1-1e-6))).ravel()
    K = sp.coo_matrix((sK, (iK, jK)), shape=(ndof, ndof)).tocsc()
    u = np.zeros(ndof)
    u[freedofs] = spla.spsolve(K[freedofs][:, freedofs], F[freedofs])
    return u, K

def stresses(u, rho):
    ue = u[edof]; kap = ue@B0.T; M = kap@Db.T
    s = 6*M/t**2; vm = np.sqrt(s[:, 0]**2 - s[:, 0]*s[:, 1] + s[:, 1]**2 + 3*s[:, 2]**2)
    return vm

def edge_load(u, K, nb=72):
    Rf = K@u - F; react = Rf[fixed]
    th = np.arctan2(ny[bnd], nx[bnd]); bins = ((th+np.pi)/(2*np.pi)*nb).astype(int) % nb
    q = np.bincount(bins, weights=react, minlength=nb)/(2*np.pi*R/nb)
    return q, react.sum()

if __name__ == '__main__':
    x = np.where(solid, 1.0, np.where(void, 0.0, VF))
    target = VF*free.sum() + solid.sum()
    for it in range(ITERS):
        xp = np.asarray(H@x).ravel()/Hs
        xp[solid] = 1; xp[void] = 0
        u, K = solve(xp)
        ce = np.einsum('ij,jk,ik->i', u[edof], KE, u[edof])
        c = ((1e-6+xp**P*(1-1e-6))*ce).sum()
        dc = -P*xp**(P-1)*ce; dv = np.ones(ne)
        dc = np.asarray(H@(dc/Hs)).ravel(); dv = np.asarray(H@(dv/Hs)).ravel()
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
    np.savez(f'/home/claude/topo/res_vf{VF:.2f}{os.environ.get('TAG','')}.npz', ec=ec, rho=xp, h=h, solid=solid, void=void)
    # quick evaluation of thresholded layout
    rb = (xp > 0.5).astype(float)
    u, K = solve(rb); vm = stresses(u, rb)
    q, tot = edge_load(u, K)
    area = rb.sum()*h*h
    print(json.dumps(dict(VF=VF, area_mm2=round(area), mass_g=round(area*t*2.70e-3, 1),
                          max_w_mm=round(float(-u[0::3].min()), 3),
                          vm_max=round(float(vm[rb > 0].max()), 1), vm_p99=round(float(np.percentile(vm[rb > 0], 99.5)), 1),
                          reac_total=round(float(tot), 1),
                          edge_q_max_N_per_mm=round(float(q.max()), 1), edge_q_mean=round(float(q.mean()), 1))))
