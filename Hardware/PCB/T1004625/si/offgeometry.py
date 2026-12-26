import json,fd2d
ms=lambda w,s:fd2d.richardson(lambda h:fd2d.microstrip(w,s,h),(0.002,0.001,0.0005))['extrapolated']
sl=lambda w,s:fd2d.richardson(lambda h:fd2d.stripline(w,s,h,er1=3.55),(0.002,0.001,0.0005))['extrapolated']
r={}
for name,f,w,s in (('outer_0.10_uncoupled',ms,.10,1.0),('outer_0.14_uncoupled',ms,.14,1.0),('outer_0.14_gap0.26',ms,.14,.26),('outer_0.10_gap0.11',ms,.10,.11),
                   ('inner_0.10_uncoupled',sl,.10,1.0),('inner_0.11_uncoupled',sl,.11,1.0),('inner_0.10_gap0.10',sl,.10,.10)):
    r[name]=f(w,s);print(name,r[name],flush=True)
json.dump(r,open('results/offgeometry_fd2d.json','w'),indent=1)
