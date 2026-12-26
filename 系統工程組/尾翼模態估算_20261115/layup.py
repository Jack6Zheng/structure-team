"""Classical laminate theory + anisotropic Kirchhoff plate (Morley) for fin layup study."""
import sys, numpy as np
from skfem import MeshTri, Basis, ElementTriMorley, BilinearForm, condense
from skfem.helpers import dd
from scipy.sparse.linalg import eigsh
E1, E2, G12, NU12, RHO, TPLY = 135e9, 10e9, 5.0e9, 0.30, 1600.0, 0.00313/26   # T300/epoxy UD

def qbar(theta_span_deg):
    """Reduced stiffness in FE frame (x = chord, y = span); ply angle measured from span (0 deg = span)."""
    nu21 = NU12*E2/E1; d = 1-NU12*nu21
    Q11, Q22, Q12, Q66 = E1/d, E2/d, NU12*E2/d, G12
    t = np.radians(theta_span_deg + 90.0)       # angle from x axis
    c, s = np.cos(t), np.sin(t)
    Qb = np.zeros((3,3))
    Qb[0,0] = Q11*c**4 + 2*(Q12+2*Q66)*s*s*c*c + Q22*s**4
    Qb[1,1] = Q11*s**4 + 2*(Q12+2*Q66)*s*s*c*c + Q22*c**4
    Qb[0,1] = Qb[1,0] = (Q11+Q22-4*Q66)*s*s*c*c + Q12*(s**4+c**4)
    Qb[2,2] = (Q11+Q22-2*Q12-2*Q66)*s*s*c*c + Q66*(s**4+c**4)
    Qb[0,2] = Qb[2,0] = (Q11-Q12-2*Q66)*s*c**3 + (Q12-Q22+2*Q66)*s**3*c
    Qb[1,2] = Qb[2,1] = (Q11-Q12-2*Q66)*s**3*c + (Q12-Q22+2*Q66)*s*c**3
    return Qb

def half_weights(n_half):
    """Bending weights for plies 1..n from the outer surface of a symmetric laminate (2 n plies)."""
    h = n_half*TPLY
    z = np.array([h - k*TPLY for k in range(n_half+1)])       # outer -> mid
    return 2.0/3.0*(z[:-1]**3 - z[1:]**3)                       # both halves

def Dmat(half):   # half: outer -> mid angles
    w = half_weights(len(half)); return sum(wk*qbar(a) for wk, a in zip(w, half))

class Fin:
    def __init__(self, cr, ct, h, sw, nref=6):
        m = MeshTri.init_tensor(np.linspace(0,1,2**nref+1), np.linspace(0,1,2**nref+1))
        xi, eta = m.p
        m = MeshTri(np.vstack([sw*xi + (cr+(ct-cr)*xi)*eta, h*xi]), m.t)
        self.m, self.h = m, h
        ib = Basis(m, ElementTriMorley()); self.ib = ib
        def k(u): H = dd(u); return [H[0,0], H[1,1], 2*H[0,1]]
        self.K = {}
        for (i,j) in [(0,0),(1,1),(0,1),(2,2),(0,2),(1,2)]:
            @BilinearForm
            def f(u, v, w, i=i, j=j):
                ku, kv = k(u), k(v)
                return ku[i]*kv[j] + (ku[j]*kv[i] if i != j else 0)
            self.K[(i,j)] = f.assemble(ib)
        @BilinearForm
        def mass(u, v, w): return u*v
        self.Mu = mass.assemble(ib)
        self.root = ib.get_dofs(lambda X: np.isclose(X[1], 0.0))
        px, py = m.p; tip = np.isclose(py, h)
        self.le = np.argmin(np.where(tip, px, np.inf)); self.te = np.argmax(np.where(tip, px, -np.inf))
    def Kof(self, D):
        return sum(D[i,j]*Kij for (i,j), Kij in self.K.items())
    def modes(self, D, t, k=4):
        K = self.Kof(D); M = RHO*t*self.Mu
        Kc, Mc, xI, I = condense(K, M, D=self.root)
        vals, vecs = eigsh(Kc, k=k, M=Mc, sigma=0.0, which="LM")
        o = np.argsort(vals); vals, vecs = vals[o], vecs[:, o]
        f = np.sqrt(np.abs(vals))/(2*np.pi); kinds = []; full = []
        for j in range(len(vals)):
            x = np.zeros(K.shape[0]); x[I] = vecs[:, j]; full.append(x)
            w = x[self.ib.nodal_dofs[0]]
            kinds.append("torsion" if w[self.le]*w[self.te] < 0 else "bending")
        return f, kinds, full
