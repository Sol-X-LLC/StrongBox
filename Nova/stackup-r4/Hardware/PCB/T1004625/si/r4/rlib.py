#!/usr/bin/env python3
"""Route-edit helpers for routes.json (Fable improvement lane). mm in, integer nm out. No router: every edit is explicit."""
import json, math, pickle, copy
NM=1_000_000
def nm(v): return int(round(v*NM))
class R:
    def __init__(s,path):
        s.r=json.load(open(path)); s.log=[]; s.new_tracks=[]; s.new_vias=[]
    def rm_tracks(s,net,layer=None,bbox=None,expect=None):
        keep=[];n=0
        for t in s.r['tracks']:
            hit = t[1]==net and (layer is None or t[0]==layer)
            if hit and bbox:
                x0,x1,y0,y1=bbox
                hit = all(x0<=x/NM<=x1 for x in (t[2],t[4])) and all(y0<=y/NM<=y1 for y in (t[3],t[5]))
            if hit: n+=1
            else: keep.append(t)
        s.r['tracks']=keep; s.log.append(('rm_tracks',net,layer,bbox,n))
        if expect is not None: assert n==expect,(net,layer,bbox,n,expect)
        return n
    def rm_via(s,net,x,y):
        k=[v for v in s.r['vias'] if not (v[0]==net and abs(v[1]-nm(x))<2000 and abs(v[2]-nm(y))<2000)]
        assert len(k)==len(s.r['vias'])-1,(net,x,y,len(s.r['vias'])-len(k)); s.r['vias']=k; s.log.append(('rm_via',net,x,y))
    def poly(s,layer,net,pts,w):
        for a,b in zip(pts,pts[1:]):
            if math.hypot(a[0]-b[0],a[1]-b[1])<1e-7: continue
            t=[layer,net,nm(a[0]),nm(a[1]),nm(b[0]),nm(b[1]),nm(w)]; s.r['tracks'].append(t); s.new_tracks.append(t)
        s.log.append(('poly',layer,net,pts,w))
    def via(s,net,x,y,dia=0.4,drill=0.2):
        v=[net,nm(x),nm(y),nm(dia),nm(drill)]; s.r['vias'].append(v); s.new_vias.append(v); s.log.append(('via',net,x,y))
    def save(s,path):
        # keep original ordering convention: tracks sorted as file was (sorted by layer, net, coords) - check and preserve
        json.dump(s.r,open(path,'w'))
def plen(pts): return sum(math.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(pts,pts[1:]))
def to_board(base_pkl,routes,out_pkl):
    B=pickle.load(open(base_pkl,'rb')); r=routes if isinstance(routes,dict) else json.load(open(routes))
    B['segs']=[dict(x1=t[2]/NM,y1=t[3]/NM,x2=t[4]/NM,y2=t[5]/NM,w=t[6]/NM,layer=t[0],net=t[1]) for t in r['tracks']]
    B['vias']=[dict(x=v[1]/NM,y=v[2]/NM,size=v[3]/NM,drill=v[4]/NM,layers=['F.Cu','B.Cu'],net=v[0],type=[]) for v in r['vias']]
    B['sha']='routes-derived:'+B['sha'][:8]
    pickle.dump(B,open(out_pkl,'wb')); return B
# ---------- local clearance check (approximation of KiCad DRC; the sandbox DRC is the authority) ----------
def _pp(px,py,x1,y1,x2,y2):
    dx,dy=x2-x1,y2-y1; L2=dx*dx+dy*dy
    t=0 if L2==0 else max(0,min(1,((px-x1)*dx+(py-y1)*dy)/L2)); return math.hypot(px-x1-t*dx,py-y1-t*dy)
def _ss(a,b):
    def ccw(A,B,C): return (C[1]-A[1])*(B[0]-A[0])-(B[1]-A[1])*(C[0]-A[0])
    A,Bp,C,D=(a[0],a[1]),(a[2],a[3]),(b[0],b[1]),(b[2],b[3])
    if ccw(A,Bp,C)*ccw(A,Bp,D)<0 and ccw(C,D,A)*ccw(C,D,Bp)<0: return 0.0
    return min(_pp(a[0],a[1],*b),_pp(a[2],a[3],*b),_pp(b[0],b[1],*a),_pp(b[2],b[3],*a))
def _rect_seg(p,seg):
    # distance from segment to axis-aligned rect (pad, rot multiples of 90), sampled
    sx,sy=p['sx'],p['sy']
    if round(p['rot'])%180==90: sx,sy=sy,sx
    x0,x1,y0,y1=p['x']-sx/2,p['x']+sx/2,p['y']-sy/2,p['y']+sy/2
    n=max(2,int(math.hypot(seg[2]-seg[0],seg[3]-seg[1])/0.01)+1); best=9
    for i in range(n+1):
        x=seg[0]+(seg[2]-seg[0])*i/n; y=seg[1]+(seg[3]-seg[1])*i/n
        dx=max(x0-x,0,x-x1); dy=max(y0-y,0,y-y1); best=min(best,math.hypot(dx,dy))
    return best
def _mate(n):
    import re
    if n.endswith('_DP'): return n[:-1]+'M'
    if n.endswith('_DM'): return n[:-1]+'P'
    m=re.match(r'(.*_)([PN])(_M)?$',n)
    return (m.group(1)+{'P':'N','N':'P'}[m.group(2)]+(m.group(3) or '')) if m else None
def check(B,new_tracks,new_vias,minc=0.09,report=0.13):
    """returns list of (clearance, description) under `report`, flags < minc"""
    out=[]
    NT=[dict(layer=t[0],net=t[1],s=(t[2]/NM,t[3]/NM,t[4]/NM,t[5]/NM),w=t[6]/NM) for t in new_tracks]
    NV=[dict(net=v[0],x=v[1]/NM,y=v[2]/NM,r=v[3]/NM/2,d=v[4]/NM) for v in new_vias]
    for t in NT:
        s=t['s']; bx0,bx1=min(s[0],s[2])-1,max(s[0],s[2])+1; by0,by1=min(s[1],s[3])-1,max(s[1],s[3])+1
        for o in B['segs']:
            if o['net']==t['net'] or o['layer']!=t['layer']: continue
            mate=(o['net']==_mate(t['net']))
            if max(o['x1'],o['x2'])<bx0 or min(o['x1'],o['x2'])>bx1 or max(o['y1'],o['y2'])<by0 or min(o['y1'],o['y2'])>by1: continue
            c=_ss(s,(o['x1'],o['y1'],o['x2'],o['y2']))-t['w']/2-o['w']/2
            if c<(0.105 if mate else report): out.append((c,'track %s %s (%.3f,%.3f)-(%.3f,%.3f) vs track %s (%.3f,%.3f)-(%.3f,%.3f)'%(t['layer'],t['net'],*s,o['net'],o['x1'],o['y1'],o['x2'],o['y2'])))
        for v in B['vias']:
            if v['net']==t['net'] or not (bx0<=v['x']<=bx1 and by0<=v['y']<=by1): continue
            c=_pp(v['x'],v['y'],*s)-t['w']/2-v['size']/2
            if c<report: out.append((c,'track %s %s (%.3f,%.3f)-(%.3f,%.3f) vs via %s (%.3f,%.3f)'%(t['layer'],t['net'],*s,v['net'],v['x'],v['y'])))
        for p in B['pads']:
            if p['net']==t['net'] or p['x']+p['sx']/2<bx0 or p['x']-p['sx']/2>bx1 or p['y']+p['sy']/2<by0 or p['y']-p['sy']/2>by1: continue
            if not any(l in (t['layer'],'*.Cu') for l in p['layers']): continue
            c=_rect_seg(p,s)-t['w']/2
            if c<report: out.append((c,'track %s %s (%.3f,%.3f)-(%.3f,%.3f) vs pad %s.%s %s'%(t['layer'],t['net'],*s,p['ref'],p['num'],p['net'])))
    for v in NV:
        for o in B['segs']:
            if o['net']==v['net'] or o['layer'] not in ('F.Cu','In2.Cu','In5.Cu','B.Cu','In1.Cu','In3.Cu','In4.Cu','In6.Cu'): continue
            if min(o['x1'],o['x2'])>v['x']+1 or max(o['x1'],o['x2'])<v['x']-1 or min(o['y1'],o['y2'])>v['y']+1 or max(o['y1'],o['y2'])<v['y']-1: continue
            c=_pp(v['x'],v['y'],o['x1'],o['y1'],o['x2'],o['y2'])-v['r']-o['w']/2
            if c<report: out.append((c,'via %s (%.3f,%.3f) vs track %s %s (%.3f,%.3f)-(%.3f,%.3f)'%(v['net'],v['x'],v['y'],o['layer'],o['net'],o['x1'],o['y1'],o['x2'],o['y2'])))
        for o in B['vias']:
            if (abs(o['x']-v['x'])<1e-6 and abs(o['y']-v['y'])<1e-6): continue
            dd=math.hypot(o['x']-v['x'],o['y']-v['y'])
            if o['net']!=v['net']:
                c=dd-v['r']-o['size']/2
                if c<report: out.append((c,'via %s (%.3f,%.3f) vs via %s (%.3f,%.3f)'%(v['net'],v['x'],v['y'],o['net'],o['x'],o['y'])))
            h=dd-v['d']/2-o['drill']/2
            if h<0.2: out.append((h-0.2+minc,'HOLE via %s (%.3f,%.3f) vs via %s (%.3f,%.3f) hole gap %.3f'%(v['net'],v['x'],v['y'],o['net'],o['x'],o['y'],h)))
        for p in B['pads']:
            if p['net']==v['net'] or abs(p['x']-v['x'])>p['sx']/2+2 or abs(p['y']-v['y'])>p['sy']/2+2: continue
            c=_rect_seg(p,(v['x'],v['y'],v['x'],v['y']))-v['r']
            if c<report: out.append((c,'via %s (%.3f,%.3f) vs pad %s.%s %s [%s]'%(v['net'],v['x'],v['y'],p['ref'],p['num'],p['net'],','.join(p['layers']))))
    out.sort(); return out
def _rm_path(s,layer,net,pts):
    for a,b in zip(pts,pts[1:]):
        A=(nm(a[0]),nm(a[1])); Bq=(nm(b[0]),nm(b[1])); hit=None
        for i,t in enumerate(s.r['tracks']):
            if t[0]==layer and t[1]==net:
                p=(t[2],t[3]); q=(t[4],t[5])
                if (abs(p[0]-A[0])<150 and abs(p[1]-A[1])<150 and abs(q[0]-Bq[0])<150 and abs(q[1]-Bq[1])<150) or (abs(q[0]-A[0])<150 and abs(q[1]-A[1])<150 and abs(p[0]-Bq[0])<150 and abs(p[1]-Bq[1])<150): hit=i;break
        assert hit is not None,('rm_path: no segment',layer,net,a,b)
        s.r['tracks'].pop(hit)
    s.log.append(('rm_path',layer,net,pts))
R.rm_path=_rm_path
