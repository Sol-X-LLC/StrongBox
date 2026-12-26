"""Plate screen for CIB and camera head. Rayleigh-Ritz plate on point supports (same formulation as lanes/R-sims/board.py, re-run for this geometry)."""
import numpy as np
from math import pi, sqrt
src=open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'../../research/R-sims/board.py')).read()
ns={}; exec(src.split("# validation:")[0],ns)   # functions only
solve,asd,st,g=ns['solve'],ns['asd'],ns['steinberg'],9.80665
f,_=solve(0.1,0.1,0.002,0.05,[(0,0),(0.1,0),(0,0.1),(0.1,0.1)],nu=0.3)
D=22e9*0.002**3/(12*(1-0.09)); print(f"validation corner-supported square lambda {f[0]*2*pi*0.01*sqrt(0.05/0.01/D):.2f} (lit 7.12)")
MOUNTS=[(x,y) for x in (0.006,0.052,0.098,0.144) for y in (0.006,0.050,0.094)]   # as thermal model
A,B,h=0.150,0.100,0.0024
def screen(label,mass,pts,L=0.035,amp=1.0,Qm=None,E=22e9,a=A,b=B,hh=h,N=10):
    f,w=solve(a,b,hh,mass,pts,E=E,N=N); f1=f[0]; Q=Qm or sqrt(f1)
    gr=sqrt(pi/2*f1*Q*asd(f1))*amp; z=3*gr*g/(2*pi*f1)**2; za=st(max(a,b),hh,L)
    print(f"  {label:50s} f1={f1:5.0f} Hz  40g sag {w*1e3:.3f} mm  Q={Q:4.1f}  {gr:5.1f} grms  Z3s {z*1e3:.3f} mm / allow {za*1e3:.3f}  margin {za/z:4.2f} {'PASS' if za/z>=1 else 'FAIL'}")
    return za/z,f1
print("\n== CIB 150x100x2.4, 12 mounts; GEVS qual 14.1 grms")
screen("nominal 0.25 kg",0.25,MOUNTS); screen("heavy 0.40 kg",0.40,MOUNTS); screen("0.40 kg, E=18 GPa (hot FR-4)",0.40,MOUNTS,E=18e9)
screen("0.40 kg, chassis amplification x2",0.40,MOUNTS,amp=2.0)
for n,drop in (("one",1),("two",2)):
    import itertools
    worst=None
    for c in itertools.combinations(range(12),drop):
        pts=[p for i,p in enumerate(MOUNTS) if i not in c]; f,_=solve(A,B,h,0.40,pts,E=18e9)
        if worst is None or f[0]<worst[0]: worst=(f[0],c,pts)
    screen(f"{n} mount(s) lost, worst case {[MOUNTS[i] for i in worst[1]]}"[:50],0.40,worst[2],E=18e9)
for nn in (12,14): screen(f"convergence N={nn}, 0.40 kg",0.40,MOUNTS,N=nn)
print("\n== camera head PCB 40x40x1.6, 4 screws (3 mm inset), 0.03 kg")
p=[(x,y) for x in (0.003,0.037) for y in (0.003,0.037)]
screen("nominal",0.03,p,L=0.010,a=0.04,b=0.04,hh=0.0016)
m=0.15
print("\n== camera head assembly 0.15 kg (assumed) on 4x G10 standoffs OD6/ID3.2 x 10 mm + Ti M3 screws")
I=pi/64*(0.006**4-0.0032**4); k=4*12*18e9*I/0.01**3; print(f"  lateral mode {sqrt(k/m)/(2*pi):.0f} Hz (fixed-guided, rigid bracket)")
F=m*40*g; M=F*0.025; print(f"  40 g lateral: {F:.0f} N vs friction 0.2 x 4 x 800 N preload = 640 N -> PASS; overturning screw tension {M/(2*0.03):.0f} N each << preload PASS; standoff compression {800/(pi/4*(6**2-3.2**2)):.0f} MPa vs G10 ~400 MPa PASS (creep not modelled)")
G=4*(0.5*pi/4*(0.006**2-0.0032**2))/0.010+4*6.7*5.0e-6/0.012
print(f"  thermal conductance of this mount {G:.3f} W/K (G10 0.5 W/mK, Ti 6.7) vs 0.02 W/K used in thermal model")
print("\n== CIB mounts and 100 mph")
for gg in (40,1000,1600):
    m=0.40; print(f"  {gg:5d} g: board inertial load {m*gg*g/1000:.2f} kN, {m*gg*g/12:.0f} N per mount; static sag {solve(A,B,h,0.40,MOUNTS)[1]*gg/40*1e3:.2f} mm (linear); 0.15 kg head {0.15*gg*g:.0f} N")
for s in (0.1,0.5,2.55): print(f"  44.7 m/s stopped in {s*1e3:.0f} mm (constant) -> {44.7**2/(2*s*g):.0f} g")

print("\n== Debug loop: mount layouts (0.40 kg, E=18 GPa)")
import itertools
def grid(nxm,nym): return [(x,y) for x in np.linspace(0.006,0.144,nxm) for y in np.linspace(0.006,0.094,nym)]
twins=[(0.006,0.022),(0.144,0.022),(0.006,0.078),(0.144,0.078)]
for label,pts in (("15 mounts 5x3",grid(5,3)),("16 mounts 4x4",grid(4,4)),("12 + 4 twins beside corners",MOUNTS+twins),("20 mounts 5x4",grid(5,4))):
    screen(label+", amp x2",0.40,pts,amp=2.0,E=18e9)
    worst=min(((solve(A,B,h,0.40,pts[:i]+pts[i+1:],E=18e9)[0][0],i) for i in range(len(pts))))
    screen(label+f", lost ({pts[worst[1]][0]*1e3:.0f},{pts[worst[1]][1]*1e3:.0f}) amp x1",0.40,pts[:worst[1]]+pts[worst[1]+1:],E=18e9)
