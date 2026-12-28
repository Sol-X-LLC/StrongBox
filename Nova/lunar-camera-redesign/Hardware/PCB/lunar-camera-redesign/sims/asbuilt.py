"""Coordinator re-run of the vibration and CIB thermal screens on the AS-BUILT geometry read from the .kicad_pcb
(outline, mounts, part positions). Same models and assumptions as mech/vib.py and thermal/board_thermal.py."""
import re, numpy as np
from math import pi, sqrt
def fps(path):
    s=open(path).read(); out={}
    for blk in s.split('\n\t(footprint ')[1:]:
        r=re.search(r'"Reference" "([^"]+)"',blk); a=re.search(r'\n\t\t\(at ([\d.-]+) ([\d.-]+)',blk)
        if r and a: out[r.group(1)]=(float(a.group(1))/1000,float(a.group(2))/1000)
    return out
cib=fps('../kicad/camera_interface_board/camera_interface_board.kicad_pcb')
head=fps('../kicad/camera_head/camera_head.kicad_pcb')
M=[v for k,v in cib.items() if re.fullmatch(r'H\d+',k)]; MH=[v for k,v in head.items() if re.fullmatch(r'H\d+',k)]
# vibration
ns={}; exec(open('../research/R-sims/board.py').read().split("# validation:")[0],ns)
solve,asd,st,g=ns['solve'],ns['asd'],ns['steinberg'],9.80665
def screen(label,a,b,h,mass,pts,L=0.035,amp=1.0,E=22e9):
    f,w=solve(a,b,h,mass,pts,E=E,N=12); f1=f[0]; Q=sqrt(f1); gr=sqrt(pi/2*f1*Q*asd(f1))*amp
    z=3*gr*g/(2*pi*f1)**2; za=st(max(a,b),h,L)
    print(f"  {label:48s} f1={f1:5.0f} Hz  {gr:5.1f} grms  margin {za/z:4.2f} {'PASS' if za/z>=1 else 'FAIL'}"); return za/z
print(f"== CIB as built 190x140x2.4 mm, {len(M)} mounts, GEVS qual")
for m in (0.35,0.55):
    screen(f"mass {m} kg, E 18 GPa",0.19,0.14,0.0024,m,M,E=18e9)
    screen(f"mass {m} kg, E 18 GPa, chassis amp x2",0.19,0.14,0.0024,m,M,E=18e9,amp=2.0)
worst=min(range(len(M)),key=lambda i:solve(0.19,0.14,0.0024,0.55,M[:i]+M[i+1:],E=18e9,N=12)[0][0])
screen(f"0.55 kg, one mount lost (worst, #{worst})",0.19,0.14,0.0024,0.55,M[:worst]+M[worst+1:],E=18e9)
print(f"== camera head as built 56x62x1.6 mm, {len(MH)} mounts")
screen("mass 0.04 kg",0.056,0.062,0.0016,0.04,MH,L=0.010); screen("mass 0.04 kg, amp x2",0.056,0.062,0.0016,0.04,MH,L=0.010,amp=2.0)
# thermal
src=open('thermal/board_thermal.py').read().split('print("== CIB')[0]
t={}; exec(src,t)
t['A'],t['B']=0.19,0.14; t['nx'],t['ny']=int(0.19/t['d']),int(0.14/t['d']); t['MOUNTS']=M
P={}
def put(n,ref,size,W,th):
    P[n]=(*cib[ref],size,W,th)
for r in ('U10','U20','U30'): put('UB954 '+r,r,0.0075,0.564,6.7)
for i,r in enumerate(('U41','U42','U43','U44','U45','U46')): put(f'switch {r}',r,0.005,0.08,15)
for i,r in enumerate(('J11','J12','J13','J14','J15','J16')): put(f'PoC {i+1}',r,0.008,0.15,20)
for r,W in (('U1',0.10),('U2',0.12),('J2',0.30)): 
    if r in cib: put(r,r,0.006,W,15)
for r in ('L1','L2','L3'): put('buck '+r,r,0.006,0.15,15)
t['PARTS']=P
print("== CIB thermal, as-built placement; chassis +70 C; limits Tj<=110, board<=105")
for n,kw in (("nominal",{}),("pessimistic (R 8 K/W, half copper, no radiation)",dict(kt=0.029,R_mount=8.0,h_rad=0.0))):
    res,tmax,W=t['solve'](70.0,**kw); w=max(res.items(),key=lambda kv:kv[1][1])
    print(f"  {n:50s} P={W:.2f} W board max {tmax:5.1f} C worst Tj {w[0]} {w[1][1]:5.1f} C {'PASS' if w[1][1]<=110 and tmax<=105 else 'FAIL'}")
