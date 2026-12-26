"""Kirchhoff plate modal analysis of a trapezoidal fin (Morley triangles, scikit-fem).
Root edge (y=0) clamped. Equivalent isotropic plate for a quasi-isotropic laminate."""
import sys, json, numpy as np
from skfem import MeshTri, Basis, ElementTriMorley, BilinearForm, condense
from skfem.helpers import dd, ddot, trace, eye
from scipy.sparse.linalg import eigsh
sys.stdout.reconfigure(encoding="utf-8")

def modes(cr, ct, h, sw, t, E, nu, rho, nref=5, k=6, rect=False):
    m = MeshTri.init_tensor(np.linspace(0,1,2**nref+1), np.linspace(0,1,2**nref+1))
    xi, eta = m.p          # xi: span 0..1, eta: chord 0..1
    y = h*xi                                     # spanwise coordinate
    x = sw*xi + (cr + (ct-cr)*xi)*eta            # chordwise coordinate (LE at eta=0)
    m = MeshTri(np.vstack([x, y]), m.t)
    D = E*t**3/(12*(1-nu**2))
    @BilinearForm
    def stiff(u, v, w):
        def C(T): return D*((1-nu)*T + nu*eye(trace(T), 2))
        return ddot(C(dd(u)), dd(v))
    @BilinearForm
    def mass(u, v, w): return rho*t*u*v
    ib = Basis(m, ElementTriMorley())
    K = stiff.assemble(ib); M = mass.assemble(ib)
    root = ib.get_dofs(lambda X: np.isclose(X[1], 0.0))
    Kc, Mc, xI, I = condense(K, M, D=root)
    vals, vecs = eigsh(Kc, k=k, M=Mc, sigma=0.0, which="LM")
    order = np.argsort(vals); vals = vals[order]; vecs = vecs[:, order]
    freqs = np.sqrt(np.abs(vals))/(2*np.pi)
    # classify: tip leading/trailing edge vertex displacement
    nd = ib.nodal_dofs[0]
    px, py = m.p
    tip = np.isclose(py, h)
    le = np.argmin(np.where(tip, px, np.inf)); te = np.argmax(np.where(tip, px, -np.inf))
    kinds = []
    for j in range(len(vals)):
        full = np.zeros(K.shape[0]); full[I] = vecs[:, j]
        w = full[nd]
        wle, wte = w[le], w[te]
        # count sign changes of mid-chord displacement along span (bending order)
        kinds.append("torsion" if wle*wte < 0 else "bending")
    return freqs, kinds

if __name__ == "__main__":
    E, nu, rho = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
    for spec in sys.argv[4:]:
        name, cr, ct, h, sw, t = spec.split(",")
        f, kd = modes(float(cr), float(ct), float(h), float(sw), float(t), E, nu, rho)
        print(name, " | ".join(f"{fi:7.1f} Hz {k}" for fi, k in zip(f, kd)))
