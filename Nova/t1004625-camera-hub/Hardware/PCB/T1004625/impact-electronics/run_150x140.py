"""40 g static + modal screen, clearance and Steinberg for the routed 150x140 board (commit bc3d4b9)."""
import json, math, os, csv, numpy as np
import fea
from params import T, G, E_NOM
B=json.load(open("board_150x140.json")); W,H=150.0,140.0
assert B["edge"]==[0,0,W,H]
MH=[f for f in B["footprints"] if "MountingHole" in f["lib"]]; HOLES=[(f["x"],f["y"]) for f in MH]
def box(f): return f["court"] or f["pads"] or f["fab"]
def mass(f):   # g, ASSUMED by footprint family: (body, mated plug/harness stub)
    l=f["lib"]; r=f["ref"]
    if "USB_C" in l: return 1.0,10.5
    if "Micro-Fit" in l: return {"J9":(1.5,6.0),"J10":(6.0,12.0),"J11":(4.0,9.0)}[r]
    for k,m in (("VFBGA",0.12),("XAL4030",0.25),("XAL4020",0.15),("7343",0.45),("TSSOP",0.1),("D_SMB",0.1),("RNH0030",0.03),("VSON",0.03),
                ("Crystal",0.03),("SOT",0.015),("0805",0.02),("0603",0.006),("C_0402",0.0015),("R_0402",0.0007),("0201",0.0003)):
        if k in l: return m,0.0
    raise ValueError(l)
comps=[]
for f in B["footprints"]:
    if f in MH: continue
    b=box(f); m,mm=mass(f)
    comps.append(dict(ref=f["ref"],x=(b[0]+b[2])/2,y=(b[1]+b[3])/2,dx=b[2]-b[0],dy=b[3]-b[1],m=m,mated=mm,kind="bga" if "VFBGA" in f["lib"] else "o"))
fea.mated_mass=lambda c:c["mated"]; fea.MISC_G=2.0
# ---- clearance from real geometry
def dbox(p,b): return math.hypot(max(b[0]-p[0],0,p[0]-b[2]),max(b[1]-p[1],0,p[1]-b[3]))
def segmin(q,S):
    if not len(S): return 999.0
    a=S[:,:2]; d=S[:,2:4]-a; t=np.clip(((q-a)*d).sum(1)/np.maximum((d*d).sum(1),1e-12),0,1)
    return float((np.linalg.norm(q-a-t[:,None]*d,axis=1)-S[:,4]/2).min())
SO=np.array([s[:5] for s in B["segments"] if s[5] in("F.Cu","B.Cu")],float)
SI=np.array([s[:5] for s in B["segments"] if s[5] not in("F.Cu","B.Cu")],float)
VI=np.array(B["vias"],float)
FB=[(f["ref"],box(f)) for f in B["footprints"] if f not in MH]
def clear(p):
    q=np.array(p); 
    fp=min((dbox(p,b),r) for r,b in FB)
    via=float((np.hypot(*(VI[:,:2]-q).T)-VI[:,2]/2).min())
    outer=segmin(q,SO); inner=segmin(q,SI)
    edge=min(p[0],p[1],W-p[0],H-p[1])
    return dict(x=p[0],y=p[1],nearest_fp=fp[1],fp_gap_from_centre_mm=round(fp[0],2),via_edge_mm=round(via,2),outer_track_edge_mm=round(outer,2),inner_track_edge_mm=round(inner,2),board_edge_mm=round(edge,2))
# keep-out radius 3.45 = M3 footprint courtyard (6.9 dia); inner layers only need drill 1.6 + 0.3
def legal(c): return c["fp_gap_from_centre_mm"]>=3.7 and c["via_edge_mm"]>=3.45 and c["outer_track_edge_mm"]>=3.45 and c["inner_track_edge_mm"]>=1.9 and c["board_edge_mm"]>=3.99
def legal_nocopper(c): return c["fp_gap_from_centre_mm"]>=3.7 and c["board_edge_mm"]>=3.99
C=[(x,y,clear((x,y))) for x in np.arange(4,146.5,1.0).tolist() for y in np.arange(4,136.5,1.0).tolist()]
def nearest(t,pred):
    c=[(math.dist(t,(x,y)),x,y,d) for x,y,d in C if pred(d)]; return min(c) if c else None
def layout(targets,pred):
    out=list(HOLES); info=[]
    for t in targets:
        n=nearest(t,pred); out.append((n[1],n[2])); info.append(dict(target=t,pos=(n[1],n[2]),shift_mm=round(n[0],1),**{k:v for k,v in n[3].items() if k not in "xy"}))
    return out,info
T6=[(70,4),(70,136)]; T9=[(75,4),(4,70),(75,70),(146,70),(75,136)]
T12=[(x,y) for x in (4,52,99,146) for y in (4,70,136) if not (x in(4,146) and y in(4,136))]
LAY={"4_as_drawn":(HOLES,[])}
for nm,tg in (("6",T6),("9",T9),("12",T12)):
    LAY[nm+"_copper_clear"]=layout(tg,legal); LAY[nm+"_needs_reroute"]=layout(tg,legal_nocopper)
# ---- court overlaps between connectors and anything
ov=[]
for i,(r,a) in enumerate(FB):
    for s,b in FB[i+1:]:
        ox=min(a[2],b[2])-max(a[0],b[0]); oy=min(a[3],b[3])-max(a[1],b[1])
        if ox>0.02 and oy>0.02: ov.append([r,s,round(ox,2),round(oy,2)])
conn={f["ref"]:dict(court=box(f),overhang_mm=round(max(0,-box(f)[0],-box(f)[1],box(f)[2]-W,box(f)[3]-H),2),
      nearest_hole_gap_mm=round(min(dbox(h,box(f)) for h in HOLES),2)) for f in B["footprints"] if f["ref"].startswith("J")}
clr=dict(existing_holes=[dict(ref=f["ref"],**clear((f["x"],f["y"]))) for f in MH],courtyard_overlaps=ov,connectors=conn,
         layouts={k:dict(holes=v[0],added=v[1]) for k,v in LAY.items()})
json.dump(clr,open("clearance_150x140.json","w"),indent=1,default=float)
print("existing",clr["existing_holes"]); print("overlaps",len(ov),ov[:8]); print({k:v for k,v in conn.items()})
for k,v in LAY.items(): print(k,[(i["target"],i["pos"],i["shift_mm"]) for i in v[1]])
# ---- FEA
os.makedirs("work150",exist_ok=True); os.chdir("work150")
def run(name,hl,h,**kw):
    r=fea.run(name,W,H,h,hl=hl,comps=comps,**kw); g=r.get("g40_z"); r["tag"]=name
    print(name,kw.get("bc","washer"),h,r["nodes"],round(r["mass_g"],1),[round(q) for q in r["freq_Hz"][:4]],round(g["max_defl_mm"],4),round(g["comp"]["U1"]["ue"]),round(g["comp"]["U2"]["ue"]),round(g["reaction_max_per_hole_N"],1),flush=True)
    return r
out=dict(convergence=[],layouts=[],sens=[])
for bc in ("washer","point"):
    for h in (4,3,2,1.5,1.25): out["convergence"].append(run("4_as_drawn",HOLES,h,bc=bc))
for k,v in LAY.items():
    for bc in ("washer","point"):
        r=run(k,v[0],1.5,bc=bc); r["tag"]=k; out["layouts"].append(r)
for tag,kw in (("E14",dict(E=14000)),("E24",dict(E=24000)),("heatsink10g",dict(hs_g=10.0)),("no_plugs",dict(plugs=False)),("xyz",dict(loads=("x","y","z")))):
    r=run(tag,HOLES,1.5,**kw); r["tag"]=tag; out["sens"].append(r)
r=run("nz2",HOLES,2.0,nz=2); r["tag"]="nz2_check"; out["sens"].append(r)
os.chdir(".."); json.dump(out,open("fea_results_150x140.json","w"),indent=1)
# ---- Steinberg + random screen
st=[]
refs=[("U1",6,1.75),("U2",6,1.75),("J3",10.6,1.0),("J8",10.6,1.0),("J10",35,1.0),("J11",26,1.0)]
allr=out["layouts"]
for r in allr:
    q=r["g40_z"]; hl=LAY[r["tag"]][0]; f1=r["freq_Hz"][0]
    psd=0.16 if f1<=800 else 0.16*(800/f1)**2
    k3=3*math.sqrt(math.pi/2*f1*10*psd)/40
    for ref,L,c in refs:
        Bspan=140.0
        if len(hl)>4:   # also evaluate with B = distance between neighbouring mounts
            Bspan=float(np.median([min(math.dist(a,b) for b in hl if b!=a) for a in hl]))
        Z=lambda Bm:0.00022*(Bm/25.4)/(c*(T/25.4)*math.sqrt(L/25.4))*25.4
        st.append(dict(layout=r["tag"],bc=r["bc"],ref=ref,f1_Hz=round(f1,1),Z_allow_boardB_mm=Z(140.0),Z_allow_spanB_mm=Z(Bspan),span_mm=Bspan,
            board_max_defl40_mm=q["max_defl_mm"],comp_defl40_mm=q["comp"][ref]["defl_mm"],comp_ue40=q["comp"][ref]["ue"],
            random3sigma_board_defl_mm=q["max_defl_mm"]*k3,pass_40g=bool(q["max_defl_mm"]<=Z(Bspan)),pass_random=bool(q["max_defl_mm"]*k3<=Z(Bspan))))
with open("steinberg_150x140.csv","w") as fh:
    w=csv.DictWriter(fh,list(st[0])); w.writeheader(); w.writerows(st)
for s in st:
    if s["ref"]=="U1": print(s["layout"],s["bc"],round(s["Z_allow_boardB_mm"],3),round(s["Z_allow_spanB_mm"],3),round(s["board_max_defl40_mm"],3),round(s["random3sigma_board_defl_mm"],3),s["pass_40g"],s["pass_random"])
