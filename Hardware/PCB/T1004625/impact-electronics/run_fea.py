import json, numpy as np, csv
from fea import *
os.makedirs("work",exist_ok=True); os.chdir("work")
out={"validation":[],"convergence":[],"cases":[],"sens":[]}
# code verification: 100x100x1.6 plate, nu=0.3
a=100.0; E=E_NOM; nu=0.3; D=E*T**3/(12*(1-nu**2)); base=np.sqrt(D/(RHO_NOM*T))
for bc,an in (("ss_edges",np.pi/2*2/a**2*base),("ss_corners",7.12/(2*np.pi*a**2)*base)):
    for h in (10,5,2.5):
        r=run("val",a,a,h,bc=bc,nz=2,comps=[],hl=[(0,0),(a,0),(0,a),(a,a)],nu=nu)
        f=[q for q in r["freq_Hz"] if q>5][0]
        out["validation"].append(dict(bc=bc,h=h,fea_Hz=f,analytic_Hz=float(an),err_pct=float(100*(f-an)/an))); print(out["validation"][-1],flush=True)
for W,H,hs_list in ((60,45,(3,2,1.5,1,0.75)),(120,90,(5,3,2,1.5,1))):
    for bc in ("washer","point"):
        for h in hs_list:
            r=run("c",W,H,h,bc=bc); out["convergence"].append(r)
            g=r["g40_z"]; print(W,bc,h,r["nodes"],round(r["freq_Hz"][0],1),round(g["max_defl_mm"],4),round(g["vm_p99_MPa"],2),round(g["ue_max_away_from_clamp"],1),round(g["reaction_sum_N"][2],3),round(g["expected_N"],3),flush=True)
    r=run("c3",W,H,hs_list[2],nz=3); r["tag"]="nz3_check"; out["convergence"].append(r); print("nz3",r["freq_Hz"][0],r["g40_z"]["max_defl_mm"],flush=True)
    hf=1.0 if W==60 else 1.5
    for tag,kw in (("plugs_xyz",dict(loads=("x","y","z"))),("no_plugs",dict(plugs=False)),("heatsink10g",dict(hs_g=10.0)),
                   ("five_mounts",dict(extra="five")),("six_mounts",dict(extra="six")),("nine_mounts",dict(extra="nine"))):
        r=run("k",W,H,hf,**kw); r["tag"]=tag; out["cases"].append(r); g=r["g40_z"]
        print(W,tag,round(r["mass_g"],1),[round(q) for q in r["freq_Hz"][:4]],round(g["max_defl_mm"],4),round(g["ue_max_away_from_clamp"],1),round(g["reaction_max_per_hole_N"],2),flush=True)
    for tag,kw in (("E14",dict(E=14000)),("E24",dict(E=24000)),("rho1.9",dict(rho=1.9e-9)),("rho2.6",dict(rho=2.6e-9))):
        r=run("s",W,H,hf,**kw); r["tag"]=tag; out["sens"].append(r); print(W,tag,r["freq_Hz"][0],r["g40_z"]["max_defl_mm"],flush=True)
json.dump(out,open("../fea_results.json","w"),indent=1)
