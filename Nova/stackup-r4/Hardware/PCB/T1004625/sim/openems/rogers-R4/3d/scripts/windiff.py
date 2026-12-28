import pcbnew, sys, hashlib
W={'J1':(5.4,17.4,35.2,42.0),'VIA':(18.6,30.4,34.9,38.3),'XT':(84.3,126.7,37.9,43.6)}
def items(p):
    b=pcbnew.LoadBoard(p); o={k:set() for k in W}; t=pcbnew.ToMM
    def inbox(bb,w): return not (t(bb.GetRight())<w[0] or t(bb.GetLeft())>w[1] or t(bb.GetBottom())<w[2] or t(bb.GetTop())>w[3])
    objs=[]
    for x in b.GetTracks():
        s,e=x.GetStart(),x.GetEnd()
        objs.append((x.GetBoundingBox(),(x.GetClass(),x.GetNetname(),s.x,s.y,e.x,e.y,x.GetWidth(pcbnew.F_Cu) if x.GetClass()=='PCB_VIA' else x.GetWidth(),0 if x.GetClass()=='PCB_VIA' else x.GetLayer())))
    for f in b.GetFootprints():
        for a in f.Pads(): objs.append((a.GetBoundingBox(),('PAD',a.GetNetname(),a.GetPosition().x,a.GetPosition().y,a.GetDrillSize().x)))
    for bb,k in objs:
        for n,w in W.items():
            if inbox(bb,w): o[n].add(k)
    return o
a,c=items(sys.argv[1]),items(sys.argv[2])
for n in W:
    r,s=a[n]-c[n],c[n]-a[n]
    print(n,'base',len(a[n]),'cand',len(c[n]),'removed',len(r),'added',len(s))
    for tag,d in (('-',r),('+',s)):
        for k in sorted(d,key=str)[:8]: print('  ',tag,k)
