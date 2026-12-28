# loop 2: thicker stripline dielectric, fab class w +-15um, h +-8%, er 3.9..4.1; report worst case
from fieldsolver import *
from scipy.optimize import brentq
import itertools
ER=4.0;T1=43.;TI=35.;H1=200.;HA=250.;HB=250.
def sol(f,t): return brentq(lambda w:f(w)-t,60,900,xtol=0.2)
w1=sol(lambda w:microstrip(w,H1,T1,ER)[0],50); ws=sol(lambda w:stripline(w,HA,HB,TI,ER)[0],50)
S=200.
wm=sol(lambda w:2*microstrip(w,H1,T1,ER,s=S)[0],100); wd=sol(lambda w:2*stripline(w,HA,HB,TI,ER,s=S)[0],100)
print(f"widths: SE ms {w1:.0f}, SE sl {ws:.0f}, diff ms {wm:.0f}/{S:.0f}, diff sl {wd:.0f}/{S:.0f} um")
for name,nom,fn in (("SE microstrip",50,lambda d,k,e:microstrip(w1+d,H1*k,T1,e)[0]),
   ("SE stripline",50,lambda d,k,e:stripline(ws+d,HA*k,HB*k,TI,e)[0]),
   ("diff microstrip",100,lambda d,k,e:2*microstrip(wm+d,H1*k,T1,e,s=S-d)[0]),
   ("diff stripline",100,lambda d,k,e:2*stripline(wd+d,HA*k,HB*k,TI,e,s=S-d)[0])):
    v=[fn(dw,kh,er) for dw,kh,er in itertools.product((-15,15),(0.92,1.08),(3.9,4.1))]
    sw=(fn(15,1,ER)-fn(-15,1,ER))/2; sh=(fn(0,1.08,ER)-fn(0,.92,ER))/2; se=(fn(0,1,4.1)-fn(0,1,3.9))/2
    rss=(sw*sw+sh*sh+se*se)**.5/nom*100; lo,hi=min(v),max(v); wc=max(hi/nom-1,1-lo/nom)*100
    print(f"{name}: worst {lo:.1f}..{hi:.1f} ({wc:.1f}%)  RSS {rss:.1f}%  {'PASS' if wc<=10 else 'FAIL'} worst-case vs +-10%")
