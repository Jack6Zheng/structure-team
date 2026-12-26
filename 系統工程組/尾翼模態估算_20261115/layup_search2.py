import sys, os, json, math, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding="utf-8")
from layup import *
from scipy.sparse.linalg import eigsh
ANG = [0, 45, 90, -45]
counts = {0:4, 45:3, 90:3, -45:3}
def perms(c, n):
    if n == 0: yield (); return
    for a in ANG:
        if c[a]:
            c[a] -= 1
            for rest in perms(c, n-1): yield (a,) + rest
            c[a] += 1
t0=time.time()
P = np.array(list(perms(dict(counts), 13)), dtype=np.int16)
print("half-stack permutations:", len(P), f"({time.time()-t0:.1f}s)")
def maxrun(row):
    full = list(row) + list(row[::-1]); best = run = 1
    for a, b in zip(full, full[1:]):
        run = run+1 if a == b else 1; best = max(best, run)
    return best
runs = np.array([maxrun(r) for r in P])
keep = runs <= 4
print("with <=4 contiguous same-angle plies:", keep.sum())
P = P[keep]
w = half_weights(13); Q = {a: qbar(a) for a in ANG}
D = np.zeros((len(P),3,3))
for k in range(13):
    for a in ANG:
        D[P[:,k]==a] += w[k]*Q[a]
fin = Fin(0.20, 0.07, 0.115, 0.09); t = 26*TPLY
ref = [0,45,90,-45]*3 + [0]
Dref = Dmat(ref)
f, kinds, vecs = fin.modes(Dref, t)
ib_ = next(i for i,k in enumerate(kinds) if k=="bending"); it_ = next(i for i,k in enumerate(kinds) if k=="torsion")
M = RHO*t*fin.Mu
def coef(x):
    m = x @ (M @ x); return {ij: (x @ (Kij @ x))/m for ij, Kij in fin.K.items()}
cb, ct = coef(vecs[ib_]), coef(vecs[it_])
def w2(c):
    return sum(c[(i,j)]*D[:,i,j] for (i,j) in c)
wb2, wt2 = w2(cb), w2(ct)
score = np.sqrt(wt2)*np.sqrt(np.clip(1-wb2/wt2, 0, None))    # Pines-type flutter ∝ w_t sqrt(1-(w_b/w_t)^2)
ref_score = math.sqrt(sum(ct[ij]*Dref[ij] for ij in ct))*math.sqrt(1-sum(cb[ij]*Dref[ij] for ij in cb)/sum(ct[ij]*Dref[ij] for ij in ct))
cpl = np.maximum(np.abs(D[:,0,2]), np.abs(D[:,1,2]))
print("reference |D16|,|D26| max: %.2f" % max(abs(Dref[0,2]),abs(Dref[1,2])))
ok = cpl <= max(abs(Dref[0,2]),abs(Dref[1,2])) + 1e-9
print("sequences with bend-twist coupling <= reference:", ok.sum())
score = np.where(ok, score, -1)
order = np.argsort(-score)
print(f"reference (2nd review layup) Rayleigh: bending {math.sqrt(sum(cb[ij]*Dref[ij] for ij in cb))/2/math.pi:.0f} Hz torsion {math.sqrt(sum(ct[ij]*Dref[ij] for ij in ct))/2/math.pi:.0f} Hz")
top = order[:40]
res = []
for idx in top:
    half = [int(a) for a in P[idx]]
    f, kinds, _ = fin.modes(D[idx], t)
    fb = next(fi for fi,k in zip(f,kinds) if k=="bending"); ft = next(fi for fi,k in zip(f,kinds) if k=="torsion")
    res.append((ft*math.sqrt(1-(fb/ft)**2), half, fb, ft))
fr, kr, _ = fin.modes(Dref, t)
fbr = next(fi for fi,k in zip(fr,kr) if k=="bending"); ftr = next(fi for fi,k in zip(fr,kr) if k=="torsion")
base = ftr*math.sqrt(1-(fbr/ftr)**2)
res.sort(key=lambda r: -r[0])
print(f"\nexact FE, new fin 200/70/115: 2nd-review layup bending {fbr:.0f} Hz torsion {ftr:.0f} Hz (flutter index 1.00)")
for r in res[:10]:
    print(f"D16 {Dmat(r[1])[0,2]:+.2f} D26 {Dmat(r[1])[1,2]:+.2f} | flutter x{r[0]/base:.3f} | bending {r[2]:.0f} torsion {r[3]:.0f} Hz | half (outer->mid) {r[1]}")
json.dump({"base":[fbr,ftr],"top":[[r[0]/base, r[1], r[2], r[3]] for r in res[:20]]}, open("layup_top_lowcoupling.json","w"))
