"""find a via-dive site on a D+ F.Cu segment that clears all foreign copper on every layer"""
import math, json, rlib
NM = 1e6
def load(R):
    B = dict(sha='x', segs=[dict(x1=t[2]/NM, y1=t[3]/NM, x2=t[4]/NM, y2=t[5]/NM, w=t[6]/NM, layer=t[0], net=t[1]) for t in R.r['tracks']],
             vias=[dict(x=v[1]/NM, y=v[2]/NM, size=v[3]/NM, drill=v[4]/NM, net=v[0]) for v in R.r['vias']], pads=[])
    for p in json.load(open(__file__.rsplit('/', 1)[0] + '/pads.json')):
        B['pads'].append(dict(ref=p['ref'], num=p['num'], net=p['net'], x=(p['x0']+p['x1'])/2, y=(p['y0']+p['y1'])/2, sx=p['x1']-p['x0'], sy=p['y1']-p['y0'], rot=0,
                              layers=['*.Cu'] if p['th'] else (['F.Cu'] if p['f'] else ['B.Cu'])))
    return B
def local(B, x, y, r=3):
    return dict(pads=[p for p in B['pads'] if abs(p['x']-x) < r+2+p['sx']/2 and abs(p['y']-y) < r+2+p['sy']/2],
                segs=[s for s in B['segs'] if not (min(s['x1'], s['x2']) > x+r or max(s['x1'], s['x2']) < x-r or min(s['y1'], s['y2']) > y+r or max(s['y1'], s['y2']) < y-r)],
                vias=[v for v in B['vias'] if abs(v['x']-x) < r and abs(v['y']-y) < r])
MIN = 0.093
def clean(L, net, tracks, vias):
    NT = [[l, net, round(a*NM), round(b*NM), round(c*NM), round(d*NM), round(w*NM)] for l, a, b, c, d, w in tracks]
    NV = [[net, round(x*NM), round(y*NM), 400000, 200000] for x, y in vias]
    # own-net vias must also keep hole spacing
    return not [i for i in rlib.check(L, NT, NV, minc=MIN, report=MIN) if i[0] < MIN - 1e-6]
def sites(B, net):
    out = []
    for s in B['segs']:
        if s['net'] != net or s['layer'] != 'F.Cu': continue
        dx, dy = s['x2']-s['x1'], s['y2']-s['y1']; Ls = math.hypot(dx, dy)
        if Ls < 0.9: continue
        ux, uy = dx/Ls, dy/Ls; nx, ny = -uy, ux
        L = local(B, (s['x1']+s['x2'])/2, (s['y1']+s['y2'])/2, Ls/2+2)
        def at(t, o): return (round(s['x1']+ux*t+nx*o, 4), round(s['y1']+uy*t+ny*o, 4))
        offs = sorted([i*0.025 for i in range(-6, 7)], key=abs)
        step = 0.05
        ts = [i*step for i in range(int(Ls/step)+1)]
        ok = {}
        for o in offs:
            j = abs(o)
            for t in ts:
                if t < j+0.05 or t > Ls-j-0.05: continue
                v = at(t, o)
                if clean(L, net, [], [v]): ok.setdefault(o, []).append(t)
            if o not in ok: continue
            for t1 in ok[o]:
                for t2 in ok[o]:
                    if not 0.65 <= t2-t1 <= 3.0: continue
                    a, b = at(t1, o), at(t2, o)
                    p0, p1 = (s['x1'], s['y1']), (s['x2'], s['y2'])
                    if o == 0:
                        f = [('F.Cu', *p0, *a, s['w']), ('F.Cu', *b, *p1, s['w'])]
                    else:
                        c, d = at(t1-j, 0), at(t2+j, 0)
                        f = [('F.Cu', *p0, *c, s['w']), ('F.Cu', *c, *a, s['w']), ('F.Cu', *b, *d, s['w']), ('F.Cu', *d, *p1, s['w'])]
                    if clean(L, net, f + [('B.Cu', *a, *b, s['w'])], [a, b]):
                        return dict(seg=(s['x1'], s['y1'], s['x2'], s['y2'], s['w']), offset=o, vias=[a, b], f=f, added_mm=round(4*j*(math.sqrt(2)-1), 3))
    return None
