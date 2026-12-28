import pcbnew,sys,json,collections,hashlib
a=pcbnew.LoadBoard(sys.argv[1]); b=pcbnew.LoadBoard(sys.argv[2])
M=pcbnew.ToMM
def P(v): return (v.x,v.y)
def items(bd):
    tr=collections.Counter(); via=collections.Counter(); pad=collections.Counter(); fp=collections.Counter(); zn=collections.Counter(); dr=collections.Counter(); padnet={}; 
    for t in bd.GetTracks():
        if t.GetClass()=="PCB_VIA":
            via[(t.GetNetname(),P(t.GetPosition()),t.GetWidth(pcbnew.F_Cu),t.GetDrillValue(),t.TopLayer(),t.BottomLayer(),int(t.GetViaType()))]+=1
        else:
            s,e=sorted([P(t.GetStart()),P(t.GetEnd())])
            mid=P(t.GetMid()) if t.GetClass()=="PCB_ARC" else None
            tr[(t.GetNetname(),bd.GetLayerName(t.GetLayer()),s,e,t.GetWidth(),mid)]+=1
    for f in bd.GetFootprints():
        ref=f.GetReference()
        fp[(ref,str(f.GetFPIDAsString()),P(f.GetPosition()),f.GetOrientationDegrees(),f.IsFlipped(),f.GetValue())]+=1
        for p in f.Pads():
            pad[(ref,p.GetNumber(),p.GetNetname(),P(p.GetPosition()),P(p.GetSize()),P(p.GetDrillSize()),int(p.GetAttribute()),tuple(p.GetLayerSet().Seq()),int(p.GetShape()))]+=1
            padnet.setdefault((ref,p.GetNumber()),set()).add(p.GetNetname())
        for g in f.GraphicalItems():
            bb=g.GetBoundingBox(); dr[("fp",ref,g.GetClass(),g.GetLayer(),P(bb.GetPosition()),P(bb.GetSize()))]+=1
    for g in bd.GetDrawings():
        bb=g.GetBoundingBox(); dr[("board",g.GetClass(),g.GetLayer(),P(bb.GetPosition()),P(bb.GetSize()),g.GetText() if hasattr(g,"GetText") else "")]+=1
    for z in bd.Zones():
        o=z.Outline(); pts=[]
        for i in range(o.OutlineCount()):
            c=o.Outline(i); pts.append(tuple(P(c.CPoint(k)) for k in range(c.PointCount())))
        zn[(z.GetNetname(),tuple(z.GetLayerSet().Seq()),z.GetIsRuleArea(),z.GetAssignedPriority(),tuple(pts))]+=1
    return dict(tracks=tr,vias=via,pads=pad,footprints=fp,zones=zn,drawings=dr),padnet,bd
A,na,_=items(a); B,nb,_=items(b)
out={}
for k in A:
    rem=A[k]-B[k]; add=B[k]-A[k]
    r={"base":sum(A[k].values()),"cand":sum(B[k].values()),"removed":sum(rem.values()),"added":sum(add.values())}
    def key(x):
        if k in("tracks",): return f"{x[0]} {x[1]} w={M(x[4])}"
        if k=="vias": return f"{x[0]}"
        if k=="pads": return f"{x[0]} pad {x[1]} {x[2]} drill={M(x[5][0])} size={M(x[4][0])}"
        return str(x[:2])
    r["removed_by"]=dict(collections.Counter(key(x) for x in rem.elements()))
    r["added_by"]=dict(collections.Counter(key(x) for x in add.elements()))
    if k=="tracks":
        g=lambda c:collections.Counter((x[0],x[1],x[2],x[3],x[5]) for x in c.elements())
        r["geometry_without_width_removed"]=sum((g(rem)-g(add)).values()); r["geometry_without_width_added"]=sum((g(add)-g(rem)).values())
        r["changed_nets"]=sorted({x[0] for x in rem}|{x[0] for x in add})
        r["ss_nets_total"]=sorted({x[0] for x in A[k] if any(s in x[0] for s in ("_HTX","_HRX"))})
        r["ss_segments_identical"]={"base":sum(v for x,v in A[k].items() if x[0] in r["ss_nets_total"]),"differing":sum(v for x,v in (rem+add).items() if x[0] in r["ss_nets_total"])}
    out[k]=r
out["pad_net_map"]={"base_pads":len(na),"cand_pads":len(nb),"keys_differing":len(set(na)^set(nb)),"net_differs":sum(1 for k in set(na)&set(nb) if na[k]!=nb[k])}
ns=lambda bd:{str(n) for n in bd.GetNetsByName().asdict()}
out["nets"]={"base":len(ns(a)),"cand":len(ns(b)),"symmetric_difference":sorted(ns(a)^ns(b))}
# stored zone fills: XOR per zone/layer, and distance to pair copper
def fills(bd):
    d={}
    for z in bd.Zones():
        if z.GetIsRuleArea(): continue
        for l in z.GetLayerSet().Seq():
            d.setdefault((z.GetNetname(),bd.GetLayerName(l)),pcbnew.SHAPE_POLY_SET()).Append(z.GetFilledPolysList(l))
    return d
fa,fb=fills(a),fills(b)
hubs={f.GetReference():P(f.GetPosition()) for f in a.GetFootprints() if f.GetReference() in("U1","U2")}
out["hubs_mm"]={k:(M(v[0]),M(v[1])) for k,v in hubs.items()}
zd={}
for k in sorted(set(fa)|set(fb)):
    x=pcbnew.SHAPE_POLY_SET(fa.get(k,pcbnew.SHAPE_POLY_SET())); y=pcbnew.SHAPE_POLY_SET(fb.get(k,pcbnew.SHAPE_POLY_SET()))
    x1=pcbnew.SHAPE_POLY_SET(x); x1.BooleanSubtract(y); y1=pcbnew.SHAPE_POLY_SET(y); y1.BooleanSubtract(x)
    boxes=[]; area=0
    for s in (x1,y1):
        for i in range(s.OutlineCount()):
            c=s.Outline(i); ar=abs(c.Area())/1e12
            if ar<1e-4: continue
            bb=c.BBox(); area+=ar
            cx,cy=bb.GetCenter().x,bb.GetCenter().y
            far=max(min(max(abs(px-h[0]),abs(py-h[1])) for h in hubs.values()) for px,py in ((bb.GetLeft(),bb.GetTop()),(bb.GetRight(),bb.GetBottom())))
            boxes.append(M(far))
    if area>0: zd[f"{k[0]}@{k[1]}"]={"xor_area_mm2":round(area,3),"pieces":len(boxes),"max_half_extent_from_hub_mm":round(max(boxes),3)}
out["zone_fill_xor"]=zd
json.dump(out,sys.stdout,indent=1,default=str)
