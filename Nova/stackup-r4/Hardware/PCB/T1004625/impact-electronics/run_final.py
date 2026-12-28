"""40 g static + modal screen, clearance and Steinberg for the routed 150x140 board (commit 55e3753)."""
import json, math, os, csv, numpy as np
import fea
from params import T, G, E_NOM
B=json.load(open("board_final.json")); W,H=150.0,140.0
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
side={f["ref"]:f["side"] for f in B["footprints"]}
ov=[]
for i,(r,a) in enumerate(FB):
    for s,b in FB[i+1:]:
        if side[r]==side[s] and min(a[2],b[2])-max(a[0],b[0])>0.02 and min(a[3],b[3])-max(a[1],b[1])>0.02: ov.append([r,s])
holes_clr=[dict(ref=f["ref"],**clear((f["x"],f["y"]))) for f in MH]
conn={f["ref"]:round(min(dbox(h,box(f)) for h in HOLES),2) for f in B["footprints"] if f["ref"].startswith("J")}
json.dump(dict(holes=holes_clr,same_side_court_overlaps=ov,connector_gap_to_nearest_hole_mm=conn),open("clearance_final.json","w"),indent=1,default=float)
for h in holes_clr: print(h)
print("overlaps",ov[:10],len(ov)); print(conn)
os.makedirs("workf",exist_ok=True); os.chdir("workf")
d=sorted(min(math.dist(a,b) for b in HOLES if b!=a) for a in HOLES); span=d[len(d)//2]
def Zb(Bm,L=6,c=1.75): return 0.00022*(Bm/25.4)/(c*(T/25.4)*math.sqrt(L/25.4))*25.4
out=dict(mounts=len(HOLES),holes=HOLES,span_mm=span,Z_board_mm=Zb(140),Z_span_mm=Zb(span),runs=[])
def run(tag,h,bc="washer",**kw):
    r=fea.run("f",W,H,h,hl=HOLES,comps=comps,bc=bc,**kw); g=r["g40_z"]; r["tag"]=tag
    psd=0.16 if r["freq_Hz"][0]<=800 else 0.16*(800/r["freq_Hz"][0])**2
    r["random3s_defl_mm"]=g["max_defl_mm"]*3*math.sqrt(math.pi/2*r["freq_Hz"][0]*10*psd)/40
    out["runs"].append(r); json.dump(out,open("../fea_results_final.json","w"),indent=1)
    c=g["comp"]; worst=max(c,key=lambda k:c[k]["defl_mm"]); pk=max(c,key=lambda k:c[k]["ue"])
    print(tag,bc,h,r["nodes"],round(r["mass_g"],1),[round(q) for q in r["freq_Hz"][:3]],"defl",round(g["max_defl_mm"],4),worst,"U1/U2",round(c["U1"]["ue"]),round(c["U2"]["ue"]),
      "peak_ue",pk,round(c[pk]["ue"]),"N",round(g["reaction_max_per_hole_N"],1),"rand",round(r["random3s_defl_mm"],3),flush=True)
print("span",span,"Z",out["Z_board_mm"],out["Z_span_mm"])
for bc in ("washer","point"): run("nominal",1.5,bc)
for bc in ("washer","point"):
    for h in (3,2,1.25): run("conv",h,bc)
for tag,kw in (("E14",dict(E=14000)),("E24",dict(E=24000)),("heatsink10g",dict(hs_g=10.0))): run(tag,1.5,**kw)
print("DONE")
