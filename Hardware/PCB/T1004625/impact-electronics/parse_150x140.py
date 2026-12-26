"""Read-only parse of the .kicad_pcb: outline, holes, footprint courtyard boxes -> board_150x140.json"""
import re, sys, json, math, collections
s=open(sys.argv[1]).read()
tok=re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+',s)
st=[[]]
for t in tok:
    if t=="(": st.append([])
    elif t==")": x=st.pop(); st[-1].append(x)
    else: st[-1].append(t.strip('"') if t.startswith('"') else t)
pcb=st[0][0]
kids=lambda n,k:[c for c in n if isinstance(c,list) and c and c[0]==k]
one=lambda n,k:(kids(n,k) or [None])[0]
xy=lambda n:(float(n[1]),float(n[2]))
def pts_of(g):
    t=g[0].split("_",1)[1]
    if t in("line","rect"):
        a,b=xy(one(g,"start")),xy(one(g,"end")); return [a,b,(a[0],b[1]),(b[0],a[1])] if t=="rect" else [a,b]
    if t=="circle":
        c,e=xy(one(g,"center")),xy(one(g,"end")); r=math.dist(c,e); return [(c[0]-r,c[1]-r),(c[0]+r,c[1]+r),(c[0]-r,c[1]+r),(c[0]+r,c[1]-r)]
    if t=="arc": return [xy(one(g,k)) for k in("start","mid","end") if one(g,k)]
    if t=="poly": return [xy(p) for p in kids(one(g,"pts"),"xy")]
    return []
edge=[]
for g in pcb:
    if isinstance(g,list) and g and g[0].startswith("gr_") and one(g,"layer") and one(g,"layer")[1]=="Edge.Cuts": edge+=pts_of(g)
fps=[]
for f in kids(pcb,"footprint"):
    at=one(f,"at"); X,Y=float(at[1]),float(at[2]); a=math.radians(float(at[3]) if len(at)>3 else 0)
    tr=lambda p:(X+p[0]*math.cos(a)+p[1]*math.sin(a), Y-p[0]*math.sin(a)+p[1]*math.cos(a))
    props={p[1]:p[2] for p in kids(f,"property")}
    court=[];fab=[];pads=[];drill=[];th=0
    for g in f:
        if not(isinstance(g,list) and g): continue
        if g[0].startswith("fp_") and g[0]!="fp_text" and one(g,"layer"):
            L=one(g,"layer")[1]
            if L.endswith("CrtYd"): court+=[tr(p) for p in pts_of(g)]
            elif L.endswith("Fab"): fab+=[tr(p) for p in pts_of(g)]
        if g[0]=="pad":
            pa=one(g,"at"); sz=one(g,"size"); c=(float(pa[1]),float(pa[2])); ang=float(pa[3]) if len(pa)>3 else 0
            hx,hy=float(sz[1])/2,float(sz[2])/2
            rel=math.radians(ang)   # pad angle is absolute in the file
            ex=abs(hx*math.cos(rel))+abs(hy*math.sin(rel)); ey=abs(hx*math.sin(rel))+abs(hy*math.cos(rel))
            px,py=tr(c); pads+=[(px-ex,py-ey),(px+ex,py+ey)]
            if g[2] in("thru_hole","np_thru_hole"): th+=1; drill.append((px,py,float([v for v in one(g,"drill")[1:] if isinstance(v,str) and v!="oval"][0])))
    bb=lambda P:[min(p[0] for p in P),min(p[1] for p in P),max(p[0] for p in P),max(p[1] for p in P)] if P else None
    fps.append(dict(ref=props.get("Reference"),value=props.get("Value"),lib=f[1],side=one(f,"layer")[1],x=X,y=Y,rot=math.degrees(a),
        court=bb(court),fab=bb(fab),pads=bb(pads),th_pads=th,drills=drill))
E=[min(p[0] for p in edge),min(p[1] for p in edge),max(p[0] for p in edge),max(p[1] for p in edge)]
json.dump(dict(edge=E,footprints=fps),open(sys.argv[2],"w"),indent=0)
print("edge",E,"n",len(fps))
c=collections.Counter(f["lib"] for f in fps)
for k,v in c.most_common(): print(v,k)
def sz(b): return None if not b else (round(b[2]-b[0],2),round(b[3]-b[1],2))
for f in fps:
    if f["ref"][0] in "JUHYL" or "Hole" in f["lib"] or f["ref"].startswith(("MH","F")):
        print(f["ref"],f["value"][:40],f["lib"].split(":")[-1][:45],f["side"],round(f["x"],2),round(f["y"],2),round(f["rot"]),"court",sz(f["court"]),"pads",sz(f["pads"]),f["th_pads"])
d=json.load(open(sys.argv[2]))
d["segments"]=[[*xy(one(g,"start")),*xy(one(g,"end")),float(one(g,"width")[1]),one(g,"layer")[1]] for k in("segment","arc") for g in kids(pcb,k)]
d["vias"]=[[*xy(one(g,"at")),float(one(g,"size")[1])] for g in kids(pcb,"via")]
d["commit"]="bc3d4b9"
json.dump(d,open(sys.argv[2],"w"))
print("segments",len(d["segments"]),"vias",len(d["vias"]))
