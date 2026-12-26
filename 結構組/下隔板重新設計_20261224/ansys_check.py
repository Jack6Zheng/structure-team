"""撰寫：◆CC 2026-12-25。候選下隔板的獨立核對：ANSYS MAPDL，玻纖管用實體元素（E 18 GPa、nu 0.15），膠層用有剛度的黏著接觸。
管子下端（傳力往箭身）固定，上端自由。用法：python ansys_check.py <暫存> <new|old>"""
import sys, os, math, time, json, subprocess, importlib.util, numpy as np
here = os.path.dirname(os.path.abspath(sys.argv[0])); tmp, which = sys.argv[1:3]; sp_ = importlib.util.spec_from_file_location('s2', os.path.join(here, 'sweep2.py')); sys.argv[0] = os.path.join(here, 'sweep2.py'); S2 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(S2); P = S2.P
if which == 'new': hs, up = P.make(S2.zones(14., 10., 14., 50., 4., 3., 40., 5., 0., 6., PW=18.), 5.); M = P.solid(hs, up, 2.0, 3.4)
else: hs, up = P.make(P.current(), 2.); M = P.solid(hs, up, 1.8, 3.2, [(33.9, 52.8), (52.8, 33.9), (-33.9, -52.8), (-52.8, -33.9)])
X, T, F6, ms = M; R = 75.; r = np.hypot(X[:, 0], X[:, 1]); fw = np.zeros_like(X)
for q in F6:
    m = X[q].mean(0); c = P.C[0] if m[:2]@P.C[0] > 0 else P.C[1]; v = m[:2]-c; inn = -(v@(c/52)); t = v@P.TG
    if not (abs(t) <= 12.5 and inn > 1 and 1e-3 < m[2] < 2.999) or abs(math.hypot(np.linalg.norm(v-np.clip(t, -10.5, 10.5)*P.TG)-6, m[2]-3)-3) > .12: continue
    n = np.cross(X[q[1]]-X[q[0]], X[q[2]]-X[q[0]])/2; n = n if n[2] > 0 else -n; fw[q[3:]] += n/3
fw *= P.F/fw[:, 2].sum(); fw[:, :2] /= float((fw[:, :2]@(-P.C[0]/52))[(X[:, :2]@P.C[0]) > 0].sum()/(P.F/2)); rim = np.where(r > R-.05)[0]; kn, kt = P.Eg*(1-P.ng)/((1+P.ng)*(1-2*P.ng))/.2, P.Eg/2/(1+P.ng)/.2
wd = os.path.join(tmp, 'ac_'+which+time.strftime('_%H%M%S')); os.makedirs(wd); w = lambda n, L: open(os.path.join(wd, n), 'w').writelines(L); N = len(X); top = max(X[:, 2])
J = np.stack([X[T[:, i]]-X[T[:, 3]] for i in range(3)], 1); T = T[abs(np.linalg.det(J)) > 1e-3]
w('n.txt', (f'N,{i+1},{a[0]:.6f},{a[1]:.6f},{a[2]:.6f}\n' for i, a in enumerate(X))); w('e.txt', (f"EN,{i+1},{','.join(map(str, e[:8]+1))}\nEMORE,{e[8]+1},{e[9]+1}\n" for i, e in enumerate(T)))
w('b.txt', [f'F,{i+1},F{a},{fw[i, j]:.8g}\n' for i in np.where(abs(fw).max(1) > 1e-9)[0] for j, a in enumerate('XYZ')]+['NSEL,NONE\n']+[f'NSEL,A,NODE,,{i+1}\n' for i in rim]+['CM,RIM,NODE\nNSEL,ALL\n'])
nz = [*np.linspace(-55, -8, 9), *np.linspace(-6, top+6, int((top+12)/2)+1), *np.linspace(top+8, top+45, 8)]; na = 120; tb = []; idn = lambda k, a, q: 200000+k*(na*2)+(a % na)*2+q+1
for k, z in enumerate(nz): tb += [f'N,{idn(k, a, q)},{(75.0+.02, 77.02)[q]*math.cos(2*math.pi*a/na):.5f},{(75.0+.02, 77.02)[q]*math.sin(2*math.pi*a/na):.5f},{z:.4f}\n' for a in range(na) for q in (0, 1)]
tb += ['TYPE,2\nMAT,2\n']+[f'E,{idn(k,a,0)},{idn(k,a,1)},{idn(k,a+1,1)},{idn(k,a+1,0)},{idn(k+1,a,0)},{idn(k+1,a,1)},{idn(k+1,a+1,1)},{idn(k+1,a+1,0)}\n' for k in range(len(nz)-1) for a in range(na)]+[f'D,{idn(0,a,q)},ALL,0\n' for a in range(na) for q in (0, 1)]+['NSEL,NONE\n']+[f'NSEL,A,NODE,,{idn(k,a,0)}\n' for k in range(len(nz)) for a in range(na)]+['CM,TIN,NODE\nNSEL,ALL\n']; w('t.txt', tb)
w('in.dat', [f"""/BATCH
/NOPR
/NERR,200,99999999
/PREP7
SHPP,LSTET,ON
SHPP,WARN
ET,1,187
ET,2,185
KEYOPT,2,2,2
MP,EX,1,68900
MP,PRXY,1,0.33
MP,EX,2,18000
MP,PRXY,2,0.15
TYPE,1
MAT,1
/INPUT,n,txt
/INPUT,e,txt
/INPUT,t,txt
/INPUT,b,txt
ET,3,170
ET,4,174
KEYOPT,4,12,5
KEYOPT,4,2,1
KEYOPT,4,9,1
KEYOPT,4,10,0
MP,MU,3,0
R,4
RMODIF,4,3,-{kn:.4f},,-0.5
RMODIF,4,6,-0.5
RMODIF,4,12,-{kt:.4f}
MAT,3
REAL,4
CMSEL,S,RIM
ESEL,S,TYPE,,1
ESLN,R
TYPE,4
ESURF
CMSEL,S,TIN
ESEL,S,TYPE,,2
ESLN,R
TYPE,3
ESURF
ALLSEL
FINISH
/SOLU
EQSLV,SPARSE
SOLVE
FINISH
/POST1
SET,LAST
FSUM
ESEL,S,TYPE,,1
*DIM,V0,ARRAY,{N}
*VGET,V0(1),NODE,1,S,EQV
*DIM,V3,ARRAY,{N}
*VGET,V3(1),NODE,1,U,Z
*CFOPEN,res,csv
*VWRITE,V0(1),V3(1)
(E16.8,',',E16.8)
*CFCLOS
ESEL,S,TYPE,,4
ETABLE,TAU,CONT,STOT
ETABLE,PR,CONT,PRES
ETABLE,AREA,VOLU
*GET,NE_,ELEM,0,COUNT
*GET,E1,ELEM,0,NUM,MIN
*CFOPEN,glue,csv
*DO,I,1,NE_
*GET,A1,ELEM,E1,ETAB,TAU
*GET,A2,ELEM,E1,ETAB,PR
*VWRITE,CENTRX(E1),CENTRY(E1),CENTRZ(E1),A1,A2
(E14.6,',',E14.6,',',E14.6,',',E14.6,',',E14.6)
E1=ELNEXT(E1)
*ENDDO
*CFCLOS
FINISH
/EXIT,NOSAVE
"""]); t0 = time.time()
subprocess.run([os.path.join(os.environ['ANSYS261_DIR'], 'bin', 'winx64', 'ANSYS261.exe'), '-b', '-np', '4', '-dir', wd, '-j', 'ac', '-i', os.path.join(wd, 'in.dat'), '-o', os.path.join(wd, 'out.txt')], cwd=wd, timeout=3000)
el = np.linalg.norm(X[T[:, [0, 1, 2, 0, 1, 2]]]-X[T[:, [1, 2, 0, 3, 3, 3]]], axis=2); vol = abs(np.linalg.det(np.stack([X[T[:, i]]-X[T[:, 3]] for i in range(3)], 1)))/6; ql = 6*2**.5*vol/np.sqrt((el**2).mean(1))**3; gd = np.zeros(N, bool); gd[np.unique(T[ql > .12][:, :4])] = True; gd[np.unique(T[ql <= .12][:, :4])] = False
q = np.loadtxt(os.path.join(wd, 'res.csv'), delimiter=','); s = np.where(gd, q[:, 0], 0); i = int(np.argmax(s)); g = np.loadtxt(os.path.join(wd, 'glue.csv'), delimiter=','); b = (np.degrees(np.arctan2(g[:, 1], g[:, 0])) % 360//5).astype(int)
print('ANSYS', which, json.dumps(dict(nodes=N, mass_g=round(ms, 1), vm_max=round(float(s[i]), 1), at=' '.join(f'{v:.1f}' for v in X[i]), vm_999=round(float(np.percentile(s[s > 0], 99.9)), 1), disp=round(float(abs(q[:, 1]).max()), 3), tau_5deg=round(float(max(abs(g[b == k, 3]).mean() for k in np.unique(b))), 2), tau_p99=round(float(np.percentile(abs(g[:, 3]), 99)), 2), sec=round(time.time()-t0)), ensure_ascii=False), flush=True)
