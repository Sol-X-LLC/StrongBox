"""Local post-processing (stdlib only): side-aware courtyard overlaps, span Steinberg for greedy layouts, shock response, clearance of final mounts."""
import json, math
B=json.load(open("board_150x140.json")); C=json.load(open("clearance_150x140.json")); g=json.load(open("greedy_150x140.json")); F=json.load(open("fea_results_150x140.json"))
side={f["ref"]:f["side"] for f in B["footprints"]}
same=[o for o in C["courtyard_overlaps"] if side[o[0]]==side[o[1]]]
out=dict(overlaps_all=len(C["courtyard_overlaps"]),overlaps_same_side=len(same),overlaps_same_side_list=same,sides={s:list(side.values()).count(s) for s in set(side.values())})
def k3(f): psd=0.16 if f<=800 else 0.16*(800/f)**2; return 3*math.sqrt(math.pi/2*f*10*psd)/40
def dbox(p,b): return math.hypot(max(b[0]-p[0],0,p[0]-b[2]),max(b[1]-p[1],0,p[1]-b[3]))
def Zbga(span): return 0.00022*(span/25.4)/(1.75*(1.6/25.4)*math.sqrt(6/25.4))*25.4
out["mount_sets"]=[]
for o in g:
    h=o["holes"]; d=sorted(min(math.dist(a,b) for b in h if b!=a) for a in h); span=d[len(d)//2]
    out["mount_sets"].append(dict(mounts=o["mounts"],span_mm=span,Z_span=Zbga(span),Z_board=Zbga(140),**{b+"_rand3s_mm":o[b+"_max_defl_mm"]*k3(o[b+"_f1_Hz"]) for b in("washer","point")}))
rec=[o for o in g if o["mounts"]==11][0]
fb=[(f["ref"],f["court"] or f["pads"] or f["fab"]) for f in B["footprints"] if "MountingHole" not in f["lib"]]
def segd(p,s):
    ax,ay,bx,by=s[:4]; dx,dy=bx-ax,by-ay; t=max(0,min(1,((p[0]-ax)*dx+(p[1]-ay)*dy)/max(dx*dx+dy*dy,1e-12))); return math.hypot(p[0]-ax-t*dx,p[1]-ay-t*dy)-s[4]/2
out["recommended_11"]=[dict(x=h[0],y=h[1],fp_gap=min((round(dbox(h,b),2),r) for r,b in fb),via_edge=round(min(math.dist(h,v[:2])-v[2]/2 for v in B["vias"]),2),
    outer_track=round(min(segd(h,s) for s in B["segments"] if s[5] in("F.Cu","B.Cu")),2),inner_track=round(min(segd(h,s) for s in B["segments"] if s[5] not in("F.Cu","B.Cu")),2)) for h in rec["holes"]]
def srs(f,A,T,Q=10):
    wn=2*math.pi*f; z=1/(2*Q); dt=min(1/f,T)/400; y=v=pk=0.0
    for i in range(int((T+4/f)/dt)):
        a=A*math.sin(math.pi*i*dt/T) if i*dt<T else 0
        v+=dt*(a-2*z*wn*v-wn*wn*y); y+=dt*v; pk=max(pk,abs(y)*wn*wn)
    return pk
asd=[r for r in F["layouts"] if r["tag"]=="4_as_drawn" and r["bc"]=="washer"][0]
out["shock"]=[]
for name,f1,d,ue in (("4_as_drawn",asd["freq_Hz"][0],asd["g40_z"]["max_defl_mm"],max(asd["g40_z"]["comp"][u]["ue"] for u in("U1","U2"))),
                    ("11_mounts",rec["washer_f1_Hz"],rec["washer_max_defl_mm"],max(rec["washer_U1_ue"],rec["washer_U2_ue"]))):
    for s in (.1,.3):
        V=44.704; T=2*s/V; eq=srs(f1,math.pi*V*V/(4*s)/9.80665,T)
        out["shock"].append(dict(layout=name,stroke_mm=s*1000,equiv_g=eq,defl_mm=d*eq/40,bga_ue=ue*eq/40))
q=asd["g40_z"]["comp"]; out["conn_comp_as_drawn"]={k:q[k] for k in ("J1","J2","J3","J4","J5","J6","J7","J8","J9","J10","J11","U1","U2")}
json.dump(out,open("post_150x140.json","w"),indent=1)
print(json.dumps({k:v for k,v in out.items() if k!="overlaps_same_side_list"})); print(same[:10]); print([(o["mounts"],o["holes"][-2:]) for o in g if o["mounts"]==11])
