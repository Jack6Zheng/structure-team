"""撰寫：◆CC 2026-12-24。下隔板 3D 拓樸（高度圖，只准正面銑）。1/4 對稱，體素 1 mm，SIMP＋單調高度投影，OC 更新。
座標：X 沿兩槽連線，Y 沿槽長，Z=0 是板底（扁帶兜過的那面）。用法：python topo3d.py <輸出> <目標質量 g> [厚度上限 mm]
外緣徑向彈簧 100 N/mm3：由 2 mm 玻纖管壁的抗彎（圓柱殼 4 beta D＝5,210 N mm/mm/rad）換算，遠軟於膠層本身。
載荷 4.50 kN：每槽靠中心側下緣，向上 2250 N＋向中心 2250 N，帶寬 25 mm。外緣：DP490 膠層彈性支承（E 660、nu 0.38、膠厚 0.2 mm）。"""
import sys, os, time, numpy as np, scipy.sparse as sp, scipy.ndimage as ndi
from pypardiso import spsolve
out, M = sys.argv[1], float(sys.argv[2]); NZ = int(sys.argv[3]) if len(sys.argv) > 3 else 9
E, nu, R, N = 68900., .33, 75, 75; Eg, ng, tg = 660., .38, .2; kn = 100.; kt = Eg/2/(1+ng)/tg
def hexK():
    D = E/((1+nu)*(1-2*nu))*(np.diag([1-nu]*3+[(1-2*nu)/2]*3)+np.pad(nu*(np.ones((3, 3))-np.eye(3)), (0, 3)))
    c = np.array([(x, y, z) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); K = np.zeros((24, 24)); g = 1/3**.5
    for a in (-g, g):
        for b in (-g, g):
            for d in (-g, g):
                p = np.array([a, b, d]); dN = np.array([[c[i, j]*np.prod([1+c[i, k]*p[k] for k in range(3) if k != j])/8*2 for i in range(8)] for j in range(3)]); B = np.zeros((6, 24))
                for i in range(8):
                    x, y, z = dN[:, i]; B[:, 3*i:3*i+3] = [[x, 0, 0], [0, y, 0], [0, 0, z], [y, x, 0], [0, z, y], [z, 0, x]]
                K += B.T@D@B/8
    return K, c
K0, cc = hexK(); ii, jj = np.meshgrid(np.arange(N)+.5, np.arange(N)+.5, indexing='ij'); r = np.hypot(ii, jj); disk = r <= R
def stad(x, y, L, W): return np.hypot(np.maximum(abs(y)-(L-W)/2, 0), x) <= W/2
hole = stad(ii-52, jj, 27, 6); boss = np.hypot(ii-7.1, jj-62.2) <= 7; wire = np.hypot(ii-7.1, jj-62.2) <= 4
void = ~disk | hole | wire; ring = disk & (r >= R-3); pad = stad(ii-52, jj, 33, 12) & ~hole; Hmin = np.where(void, 0., np.where(ring | pad | boss, 3., 0.)); Hmax = np.where(void, 0., NZ)
nid = lambda i, j, k: (i*(N+1)+j)*(NZ+1)+k; I, J, Kz = [a.ravel() for a in np.meshgrid(np.arange(N), np.arange(N), np.arange(NZ), indexing='ij')]; act = ~void[I, J]; I, J, Kz = I[act], J[act], Kz[act]
con = np.stack([nid(I+(c[0] > 0), J+(c[1] > 0), Kz+(c[2] > 0)) for c in cc], 1); used, inv = np.unique(con, return_inverse=True); con = inv.reshape(con.shape); nn = len(used); X = np.stack([used//(NZ+1)//(N+1), used//(NZ+1) % (N+1), used % (NZ+1)], 1).astype(float)
ed = (3*con[:, :, None]+np.arange(3)).reshape(len(con), 24); KE = np.repeat(K0[None], len(con), 0)
# 外緣體素：朝外的面接膠層彈簧，面積按圓弧換算
for ax in (0, 1):
    nb = np.pad(disk, ((0, 1), (0, 1)))[I+(ax == 0), J+(ax == 1)] & True; e = np.where(~nb & (r[I, J] > R-2))[0]; f = np.where(cc[:, ax] > 0)[0]
    for q in e:
        d = np.array([ii[I[q], J[q]], jj[I[q], J[q]], 0]); d /= np.linalg.norm(d); A = d[ax]; S = kt*np.eye(3)+(kn-kt)*np.outer(d, d)     # 階梯面投影回圓弧
        for a in f: KE[q][3*a:3*a+3, 3*a:3*a+3] += S*A/4
iK = np.repeat(ed, 24, 1).ravel(); jK = np.tile(ed, (1, 24)).ravel(); fix = np.r_[3*np.where(X[:, 0] == 0)[0], 3*np.where(X[:, 1] == 0)[0]+1]; free = np.setdiff1d(np.arange(3*nn), fix)
F = np.zeros(3*nn)
for q in np.where((X[:, 0] == 49) & (X[:, 1] <= 12.5) & (X[:, 2] <= 2))[0]: w = .5 if X[q, 1] == 0 else 1; F[3*q] -= w; F[3*q+2] += w
F[0::3] *= 1125/abs(F[0::3].sum()); F[2::3] *= 1125/F[2::3].sum()
ker = np.array([[max(0, 3-np.hypot(a, b)) for b in range(-3, 4)] for a in range(-3, 4)]); flt = lambda a: ndi.convolve(a, ker, mode='reflect')/ker.sum()
sym = lambda a: a
H = np.clip(np.where(void, 0, 5.), Hmin, Hmax); tgt = M/2.7e-3/4; t0 = time.time(); Hc = None
for it in range(70):
    beta = 2.0 if it < 25 else 4.0 if it < 50 else 8.0; Hf = np.clip(flt(np.where(void, 0, H))/np.maximum(flt((~void).astype(float)), 1e-9), Hmin, Hmax); s = 1/(1+np.exp(-beta*(Hf[I, J]-Kz-.5))); s = np.where(Kz < Hmin[I, J]-.1, 1., s); p = 3
    rho = 1e-4+(1-1e-4)*s**p; A = sp.csr_matrix(((KE.reshape(len(KE), -1)*rho[:, None]).ravel(), (iK, jK)), shape=(3*nn, 3*nn))[free][:, free].tocsr(); A.sum_duplicates(); u = np.zeros(3*nn); u[free] = spsolve(A, F[free])
    ce = np.einsum('ni,nij,nj->n', u[ed], KE, u[ed]); ds = beta*s*(1-s); ds = np.where(Kz < Hmin[I, J]-.1, 0, ds); g = np.zeros((N, N)); v = np.zeros((N, N)); np.add.at(g, (I, J), p*s**(p-1)*ce*ds); np.add.at(v, (I, J), ds); g, v = flt(g), np.maximum(flt(v), 1e-9)
    lo, hi = 1e-12, 1e12; vol = lambda h: (lambda hf: np.where(Kz < Hmin[I, J]-.1, 1., 1/(1+np.exp(-beta*(hf[I, J]-Kz-.5)))).sum())(np.clip(flt(np.where(void, 0, h))/np.maximum(flt((~void).astype(float)), 1e-9), Hmin, Hmax))
    while hi/lo > 1.001:
        m = (lo*hi)**.5; Hn = np.clip((H+.3)*np.sqrt(np.maximum(g, 0)/v/m)-.3, np.maximum(H-1, Hmin), np.minimum(H+1, Hmax))
        if vol(Hn) > tgt: lo = m
        else: hi = m
    ch = abs(Hn-H).max(); H = Hn
    if it % 10 == 9 or it == 69: print(f'{M:.0f}g it {it+1} 順應性 {F@u:.1f} N mm 質量 {vol(H)*4*2.7e-3:.1f} g 位移 {abs(u[2::3]).max():.3f} mm 變化 {ch:.2f} {time.time()-t0:.0f}s', flush=True)
np.savez(os.path.join(out, f'topo_{M:.0f}g_h{NZ}.npz'), H=Hf, void=void)
