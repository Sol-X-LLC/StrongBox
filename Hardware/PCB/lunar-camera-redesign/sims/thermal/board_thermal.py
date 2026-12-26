"""CIB 2-D board conduction (finite difference) with 12 mounts to chassis, vacuum (no convection); camera-head node model."""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
SIG=5.670e-8
A,B,d=0.150,0.100,0.0025
nx,ny=int(A/d),int(B/d)
MOUNTS=[(x,y) for x in (0.006,0.052,0.098,0.144) for y in (0.006,0.050,0.094)]
# name: (x, y, size m, W max, theta_jb K/W)
PARTS={}
for i,x in enumerate((0.030,0.075,0.120)): PARTS[f"UB954 #{i+1}"]=(x,0.030,0.0075,0.564,6.7)
PARTS.update({"MAX20089 #1":(0.045,0.070,0.005,0.25,15),"MAX20089 #2":(0.105,0.070,0.005,0.25,15),
 "TPS25940 eFuse":(0.015,0.075,0.004,0.12,15),"LM74800+FETs":(0.010,0.085,0.008,0.10,15),"LM61460 buck":(0.135,0.075,0.004,0.40,15),
 "CSI connector/misc":(0.075,0.085,0.030,0.50,0)})
for i in range(6): PARTS[f"PoC filter {i+1}"]=(0.015+0.024*i,0.012,0.008,0.15,20)
def solve(T_ch, kt=0.058, R_mount=2.0, h_rad=6.0, T_env=None, drop_mounts=(), scale=1.0):
    T_env=T_ch if T_env is None else T_env
    N=nx*ny; idx=np.arange(N).reshape(nx,ny)
    xc=(np.arange(nx)+.5)*d; yc=(np.arange(ny)+.5)*d; X,Y=np.meshgrid(xc,yc,indexing='ij')
    i=np.r_[idx[:-1,:].ravel(),idx[:,:-1].ravel()]; j=np.r_[idx[1:,:].ravel(),idx[:,1:].ravel()]; g=np.full(len(i),kt)
    M=sparse.coo_matrix((np.r_[g,g,-g,-g],(np.r_[i,j,i,j],np.r_[i,j,j,i])),shape=(N,N)).tocsr()
    diag=np.zeros(N); b=np.zeros(N); q=np.zeros(N)
    diag+=2*h_rad*d*d; b+=2*h_rad*d*d*T_env
    masks={}
    for name,(x,y,s,P,_) in PARTS.items():
        m=((abs(X-x)<=max(s,d)/2)&(abs(Y-y)<=max(s,d)/2)).ravel(); masks[name]=m; q[m]+=scale*P/m.sum()
    for k,(x,y) in enumerate(MOUNTS):
        if k in drop_mounts: continue
        m=(((X-x)**2+(Y-y)**2)<=0.0032**2).ravel(); diag[m]+=1/R_mount/m.sum(); b[m]+=T_ch/R_mount/m.sum()
    T=spsolve((M+sparse.diags(diag)).tocsc(),b+q)
    res={n:(T[m].max(), T[m].max()+scale*PARTS[n][3]*PARTS[n][4]) for n,m in masks.items()}
    return res, T.max(), q.sum()
print("== CIB, hot: chassis/mount seat +70 C (lane R TTP design limit). Limits: Tj <= 110 C (derated), ambient/board <= 105 C (UB954 rating) ==")
cases={"nominal (R_mount 2 K/W, radiation to 70 C)":dict(),
 "pessimistic (R 8 K/W, half copper, no radiation)":dict(kt=0.029,R_mount=8.0,h_rad=0.0),
 "pessimistic + Orin-side environment +15 K":dict(kt=0.029,R_mount=8.0,h_rad=6.0,T_env=85.0),
 "pessimistic + 2 mounts lost (next to buck)":dict(kt=0.029,R_mount=8.0,h_rad=0.0,drop_mounts=(10,11)),
 "no mounts conducting (radiation only)":dict(drop_mounts=tuple(range(12)))}
for n,kw in cases.items():
    res,tmax,P=solve(70.0,**kw)
    worst=max(res.items(),key=lambda kv:kv[1][1])
    print(f"{n:52s} P={P:.2f} W  board max {tmax:5.1f} C  worst Tj {worst[0]} {worst[1][1]:5.1f} C  UB954#2 Tj {res['UB954 #2'][1]:5.1f} C -> {'PASS' if worst[1][1]<=110 and tmax<=105 else 'FAIL'}")
res,_,_=solve(70.0,kt=0.029,R_mount=8.0,h_rad=0.0)
print("  per part (pessimistic):  " + ", ".join(f"{k} board {v[0]:.0f}/Tj {v[1]:.0f}" for k,v in res.items() if 'PoC' not in k))
res,tmax,_=solve(-35.0,scale=0.0); print(f"CIB cold start, chassis -35 C, unpowered: all parts -35 C vs -40 C rating -> PASS (5 K margin)")

print("\n== Camera head node (MLI 0.03 m2 eff 0.03, aperture 0.0012 m2 eps 0.8, as lane R). Tj = housing + P*R_bh(10 K/W) + Pic*theta_jb ==")
S=1361.; EPSM=0.95
def qnet(T,Tm,sun,Ts,G,rad,P):
    A_=0.03; Aap=0.0012; vf=0.5
    out=(0.03*A_+0.8*Aap+0.85*rad)*SIG*(T**4-vf*EPSM*Tm**4)+G*(T-Ts)
    return P+sun*S*(0.3*0.03*A_+0.5*Aap)-out
def eq(*a):
    lo,hi=20.,700.
    for _ in range(60):
        m=(lo+hi)/2; lo,hi=(m,hi) if qnet(m,*a)>0 else (lo,m)
    return lo-273.15
P=2.2
def tj(Th): return Th+P*10+0.41*10.9
for G,rad in ((0.05,0.0),(0.02,0.0),(0.05,0.005),(0.2,0.0)):
    print(f"-- mount G={G} W/K, extra radiator {rad} m2")
    for lbl,Tm,sun,Ts,hot in (("baseline hot: polar, grazing sun on lens, struct 330 K",200,1.,330,True),
                           ("baseline: polar shaded, struct 250 K",200,0.,250,False),
                           ("off-design: equator noon, sun on lens",394,1.,330,True)):
        T=eq(Tm,sun,Ts,G,rad,P)
        print(f"   {lbl:56s} housing {T:6.1f} C  953A Tj {tj(T):6.1f} C -> {'PASS' if tj(T)<=110 else 'FAIL'} (<=110)")
def trans(T0,Tm,sun,Ts,G,P,t=900,C=180.):
    T=T0+273.15
    for _ in range(t): T+=qnet(T,Tm,sun,Ts,G,0.0,P)/C
    return T-273.15
print("\n== Cold, descent transient 15 min over shadow (95 K surface, struct 250 K), C=180 J/K, P=1.5 W ==")
for G in (0.02,0.05,0.2):
    for T0 in (0,-20):
        T=trans(T0,95,0,250,G,1.5); print(f"   G={G}: start {T0} C -> {T:6.1f} C  {'PASS' if T>=-40 else 'FAIL'} (>=-40)")
print("\n== Cold steady (indefinite shadow, struct 150 K): power needed in head to hold -35 C, and PoC current at 10.5 V head ==")
for G in (0.02,0.05,0.2):
    lo,hi=0.,100.
    for _ in range(50):
        m=(lo+hi)/2; lo,hi=(m,hi) if eq(95,0,150,G,0,m)<-35 else (lo,m)
    i=lo/10.5; print(f"   G={G}: total {lo:5.1f} W = {i*1e3:4.0f} mA -> {'PASS' if i<=0.7*0.45 else 'FAIL'} vs 315 mA (70 % of 450 mA L1); unpowered-heater equilibrium {eq(95,0,150,G,0,1.5):.0f} C")

print("\n== Head debug loop: sweep radiator area / mount conductance (baseline hot, cold -35 C hold power, descent transient from -20 C) ==")
for G in (0.02,0.05):
    for rad in (0.001,0.002,0.003,0.004,0.005):
        T=eq(200,1.,330,G,rad,P); lo,hi=0.,100.
        for _ in range(50):
            m=(lo+hi)/2; lo,hi=(m,hi) if eq(95,0,150,G,rad,m)<-35 else (lo,m)
        x=253.15
        for _ in range(900): x+=qnet(x,95,0,250,G,rad,1.5)/180.
        ok=tj(T)<=110 and lo/10.5<=0.315 and x-273.15>=-40
        print(f"   G={G} rad={rad*1e4:3.0f} cm2: hot Tj {tj(T):6.1f} C, cold hold {lo:4.1f} W ({lo/10.5*1e3:4.0f} mA), descent end {x-273.15:6.1f} C -> {'PASS all' if ok else 'fail'}")
print("\n== Chosen head design: G=0.02 W/K, 30 cm2 radiator ==")
for lbl,Tm,sun,Ts in (("baseline hot polar",200,1.,330),("baseline shaded",200,0.,250),("off-design equator noon",394,1.,330)):
    T=eq(Tm,sun,Ts,0.02,0.003,P); print(f"   {lbl:26s} housing {T:6.1f} C, 953A Tj {tj(T):6.1f} C {'PASS' if tj(T)<=110 else 'FAIL'}")
