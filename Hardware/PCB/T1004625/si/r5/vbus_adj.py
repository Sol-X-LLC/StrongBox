"""integrator: narrow/nudge VBUS_J4 and VBUS_J7 next to DS4_HTX/DS5_HTX/DS8_HTX. usage: vbus_adj.py routes.json"""
import json,sys
p=sys.argv[1];raw=open(p).read();r=json.loads(raw)
assert json.dumps(r)==raw.rstrip('\n'),'format'
n=lambda v:int(round(v*1e6))
def seg(net,a,b,w=0.6): return ['F.Cu',net,n(a[0]),n(a[1]),n(b[0]),n(b[1]),n(w)]
def swap(net,a,b,new):
    i=r['tracks'].index(seg(net,a,b)); r['tracks'][i:i+1]=[seg(*s) for s in new]
J='VBUS_J7'
swap(J,(83.8,97),(90.8,104),[(J,(83.8,97),(83.85,96.95),0.4),(J,(83.85,96.95),(90.9,104),0.4)])
swap(J,(90.8,104),(123.5,104),[(J,(90.9,104),(92,104),0.4),(J,(92,104),(123.5,104),0.6)])
J='VBUS_J4'
swap(J,(83.8,38.6),(82.6,38.6),[(J,(83.88,38.6),(82.6,38.6),0.25)])
swap(J,(85.4,37),(83.8,38.6),[(J,(85.4,37.08),(83.88,38.6),0.4)])
swap(J,(85.4,37),(87.9,37),[(J,(85.4,37.08),(87.9,37.08),0.4)])
swap(J,(87.9,37),(88.6,37.7),[(J,(87.9,37.08),(88.52,37.7),0.4)])
swap(J,(88.6,37.7),(123.5,37.7),[(J,(88.52,37.7),(123.5,37.7),0.6)])
open(p,'w').write(json.dumps(r)+('\n' if raw.endswith('\n') else ''))
