import sys
def inp(name, cr, ct, h, sw, half, pres):
    plies = half + half[::-1]           # bottom -> top, symmetric
    t = 0.00313/26
    L = [f"/TITLE,{name}", "/PREP7", "ET,1,SHELL181", "KEYOPT,1,3,2", "KEYOPT,1,8,2",
         "MP,EX,1,135e9", "MP,EY,1,10e9", "MP,EZ,1,10e9", "MP,PRXY,1,0.30", "MP,PRYZ,1,0.40", "MP,PRXZ,1,0.30",
         "MP,GXY,1,5.0e9", "MP,GYZ,1,3.6e9", "MP,GXZ,1,5.0e9", "MP,DENS,1,1600",
         "SECTYPE,1,SHELL"] + [f"SECDATA,{t:.6e},1,{a},3" for a in plies] + [
         "LOCAL,11,0,0,0,0,90",          # local x = global Y (span) -> ply 0 deg along span
         "CSYS,0",
         "K,1,0,0", f"K,2,{cr},0", f"K,3,{sw+ct},{h}", f"K,4,{sw},{h}", "A,1,2,3,4",
         "ESYS,11", "SECNUM,1", "ESIZE,0.003", "AMESH,ALL",
         "LSEL,S,LOC,Y,0", "NSLL,S,1", "D,ALL,ALL,0", "ALLSEL,ALL", "FINISH",
         "/SOLU", "ANTYPE,MODAL", "MODOPT,LANB,6", "MXPAND,6", "SOLVE", "FINISH",
         "/POST1", "*DIM,FRQ,ARRAY,6", "*DO,I,1,6", "*GET,FRQ(I),MODE,I,FREQ", "*ENDDO",
         f"*CFOPEN,{name}_freq,csv", "*VWRITE,FRQ(1)", "(F14.4)", "*CFCLOS",
         "SET,FIRST", "NSEL,S,LOC,Y,%g" % h, "*GET,NTIP,NODE,0,COUNT", "ALLSEL", "FINISH",
         "/SOLU", "ANTYPE,STATIC", f"SFA,1,,PRES,{pres}", "SOLVE", "FINISH",
         "/POST1", "SET,LAST", "NSORT,U,Z", "*GET,UZMAX,SORT,0,MAX", "*GET,UZMIN,SORT,0,MIN", "NUSORT",
         "*GET,NE,ELEM,0,COUNT", "*DIM,SX,ARRAY,NE", "*DIM,SY,ARRAY,NE", "*DIM,SXY,ARRAY,NE",
         "RSYS,LSYS", f"*CFOPEN,{name}_stress,csv",
         "*VWRITE,UZMAX,UZMIN", "(E14.6,',',E14.6)"]
    for k in range(1, 27):
        for pos in ("TOP", "BOT"):
            L += [f"LAYER,{k}", f"SHELL,{pos}", "ETABLE,EX_,S,X", "ETABLE,EY_,S,Y", "ETABLE,EXY_,S,XY",
                  "*VGET,SX(1),ELEM,1,ETAB,EX_", "*VGET,SY(1),ELEM,1,ETAB,EY_", "*VGET,SXY(1),ELEM,1,ETAB,EXY_",
                  f"*VWRITE,{k},{1 if pos=='TOP' else 0}", "('L',F4.0,',',F3.0)",
                  "*VWRITE,SX(1),SY(1),SXY(1)", "(E13.5,',',E13.5,',',E13.5)"]
    L += ["*CFCLOS", "FINISH", "/EXIT,NOSAVE"]
    open(f"{name}.inp", "w").write("\n".join(L) + "\n")
old2 = [0,45,90,-45]*3 + [0]
new  = [-45,45,-45,45,-45,45,0,0,0,90,0,90,90]
P = 11200.0      # Pa, max-q 50 kPa x CN 0.225 (5 deg AoA)
inp("val_old2", 0.30, 0.11, 0.15, 0.193, old2, P)
inp("new_old2", 0.20, 0.07, 0.115, 0.09, old2, P)
inp("new_new",  0.20, 0.07, 0.115, 0.09, new,  P)
print("written")
