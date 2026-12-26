from fieldsolver import *
from scipy.optimize import brentq
print("== validation: zero-thickness symmetric stripline vs exact Cohn conformal map (er=4.0, b=465um) ==")
for w in (100,200,400):
    ex=cohn_stripline(w,465,4.0); res=[]
    for fine in (4.0,2.0,1.0):
        b=465.; W=2500; x=axis([-W,-w/2,w/2,W],fine); y=axis([0,b/2,b],fine)
        z,_=line_params(x,y,[(-W,W,0,b,4.0)],[(-w/2,w/2,b/2,b/2,1.0)],1); res.append(z)
    rich=2*res[2]-res[1]
    print(f"w={w}: exact {ex:.3f}  fine=4/2/1um {res[0]:.3f} {res[1]:.3f} {res[2]:.3f}  err@2um {100*(res[1]/ex-1):+.2f}%  Richardson {100*(rich/ex-1):+.2f}%")
ER=4.0; T1=43.; TI=35.; H1=200.; HA=200.; HB=230.
def w50(f): return brentq(lambda w:f(w)-50,60,900,xtol=0.2)
def fmt(v): return f"{v:.1f}"
print("\n== 50 ohm single-ended ==")
w=w50(lambda w:microstrip(w,H1,T1,ER)[0]); z,ee=microstrip(w,H1,T1,ER)
zf,_=microstrip(w,H1,T1,ER,fine=1.0)
znm,eenm=microstrip(w,H1,T1,ER,mask=False); hz,hee=hammerstad(w,H1,T1,ER)
print(f"L1 microstrip w={w:.0f}um Z={z:.2f} (fine=1um {zf:.2f}) eeff={ee:.3f} | no mask solver {znm:.2f}  Hammerstad {hz:.2f} ({100*(hz/znm-1):+.1f}%)  IPC-2141 {ipc_ms(w,H1,T1,ER):.2f} ({100*(ipc_ms(w,H1,T1,ER)/znm-1):+.1f}%)")
ws=w50(lambda w:stripline(w,HA,HB,TI,ER)[0]); z,ee=stripline(ws,HA,HB,TI,ER)
b=HA+TI+HB
print(f"L3 stripline w={ws:.0f}um Z={z:.2f} eeff={ee:.3f} | IPC-2141 (centred approx) {ipc_sl(ws,b,TI,ER):.2f} ({100*(ipc_sl(ws,b,TI,ER)/z-1):+.1f}%)")
print("\n== 100 ohm differential ==")
def pair(kind,s):
    if kind=='ms': return lambda w:2*microstrip(w,H1,T1,ER,s=s)[0]
    return lambda w:2*stripline(w,HA,HB,TI,ER,s=s)[0]
res={}
for kind,s in (('ms',200.),('sl',200.)):
    f=pair(kind,s); w=brentq(lambda w:f(w)-100,60,700,xtol=0.2); res[kind]=(w,s)
    if kind=='ms':
        znm=2*microstrip(w,H1,T1,ER,s=s,mask=False)[0]; z1=ipc_ms_diff(hammerstad(w,H1,T1,ER)[0],s,H1)
        ee=microstrip(w,H1,T1,ER,s=s)[1]
        print(f"L1 edge-coupled microstrip w={w:.0f} s={s:.0f} Zdiff={f(w):.2f} eeff_odd={ee:.3f} | fine=1um {2*microstrip(w,H1,T1,ER,s=s,fine=1.0)[0]:.2f} | no mask {znm:.2f}  Hammerstad+IPC coupling {z1:.2f} ({100*(z1/znm-1):+.1f}%)")
    else:
        z1=ipc_sl_diff(ipc_sl(w,b,TI,ER),s,b); ee=stripline(w,HA,HB,TI,ER,s=s)[1]
        print(f"L3 edge-coupled stripline w={w:.0f} s={s:.0f} Zdiff={f(w):.2f} eeff={ee:.3f} | IPC {z1:.2f} ({100*(z1/f(w)-1):+.1f}%)")
print("\n== tolerance corners (w +-20um, h +-10%, er 3.8..4.2) ==")
import itertools
def corners(fn):
    v=[fn(dw,kh,er) for dw,kh,er in itertools.product((-20,20),(0.9,1.1),(3.8,4.2))]; return min(v),max(v)
wm,_=res['ms']; ws2,_=res['sl']; w1=w50(lambda w:microstrip(w,H1,T1,ER)[0])
for name,nom,fn in (("SE microstrip",50,lambda d,k,e:microstrip(w1+d,H1*k,T1,e)[0]),
   ("SE stripline",50,lambda d,k,e:stripline(ws+d,HA*k,HB*k,TI,e)[0]),
   ("diff microstrip",100,lambda d,k,e:2*microstrip(wm+d,H1*k,T1,e,s=200-d)[0]),
   ("diff stripline",100,lambda d,k,e:2*stripline(ws2+d,HA*k,HB*k,TI,e,s=200-d)[0])):
    lo,hi=corners(fn); print(f"{name}: {lo:.1f} .. {hi:.1f}  ({100*(lo/nom-1):+.1f}% / {100*(hi/nom-1):+.1f}%)  {'PASS' if max(hi/nom-1,1-lo/nom)<=0.10 else 'FAIL'} vs +-10%")
