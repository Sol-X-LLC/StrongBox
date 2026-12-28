"""Add copper-clear mounts one at a time next to the most-deflected part, starting from the 9-mount set."""
src=open("run_150x140.py").read().split("# ---- FEA")[0]; exec(src)
os.makedirs("work150",exist_ok=True); os.chdir("work150")
hl=list(LAY["9_copper_clear"][0]); out=[]
ctr={c["ref"]:(c["x"],c["y"]) for c in comps}
for step in range(7):
    res={}
    for bc in ("washer","point"):
        r=fea.run("g",W,H,1.5,hl=hl,comps=comps,bc=bc); res[bc]=r
    q=res["washer"]["g40_z"]["comp"]; worst=max(q,key=lambda k:q[k]["defl_mm"])
    out.append(dict(mounts=len(hl),holes=list(hl),worst_part=worst,worst_at=ctr[worst],
        **{f"{b}_{k}":v for b,r in res.items() for k,v in (("f1_Hz",r["freq_Hz"][0]),("max_defl_mm",r["g40_z"]["max_defl_mm"]),
           ("U1_ue",r["g40_z"]["comp"]["U1"]["ue"]),("U2_ue",r["g40_z"]["comp"]["U2"]["ue"]),("max_screw_N",r["g40_z"]["reaction_max_per_hole_N"]))}))
    print({k:v for k,v in out[-1].items() if k!="holes"},flush=True)
    # next mount: legal point nearest the worst part, at least 12 mm from existing mounts
    n=nearest(ctr[worst],lambda d:legal(d) and min(math.dist((d["x"],d["y"]),h) for h in hl)>=12)
    out[-1]["next"]=(n[1],n[2]); hl=hl+[(n[1],n[2])]
    json.dump(out,open("../greedy_150x140.json","w"),indent=1)
