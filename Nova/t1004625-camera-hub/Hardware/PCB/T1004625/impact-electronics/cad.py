"""Board + connector envelope STEP (ASSUMED envelopes), mass table, envelope clash check."""
import cadquery as cq, csv, json, math
from params import *
res={}
with open("masses.csv","w") as fh:
    w=csv.writer(fh); w.writerow("board ref kind x_mm y_mm dx dy hz body_g_ASSUMED mated_extra_g_ASSUMED".split())
    for W,H in ((60,45),(120,90)):
        cs=layout(W,H)
        b=cq.Workplane("XY").box(W,H,T,centered=False).faces(">Z").workplane(origin=(0,0,T)).pushPoints(holes(W,H)).hole(HOLE_D)
        asm=cq.Assembly(name=f"T1004625_{W}x{H}_ASSUMED")
        asm.add(b,name="PCB",color=cq.Color(0.1,0.4,0.1))
        def box(x,y,dx,dy,z,hz): return cq.Workplane("XY").box(dx,dy,hz,centered=(True,True,False)).translate((x,y,z))
        for c in cs:
            asm.add(box(c["x"],c["y"],c["dx"],c["dy"],T,c["hz"]),name=c["ref"]+"_ASSUMED",color=cq.Color(0.6,0.6,0.6))
            w.writerow([f"{W}x{H}",c["ref"],c["kind"],round(c["x"],2),round(c["y"],2),c["dx"],c["dy"],c["hz"],c["m"],mated_mass(c)])
        # mating plug envelopes (12 x 25 x 7) beyond the connector outer face
        for c in cs:
            if c["kind"].startswith("usbc"):
                sx=c["x"]-c["dx"]/2-12.5 if c["kind"]=="usbc_in" else c["x"]+c["dx"]/2+12.5
                asm.add(box(sx,c["y"],25,min(12,9.2),T-1.0,7),name=c["ref"]+"_PLUG_ASSUMED",color=cq.Color(0.2,0.2,0.2))
        asm.save(f"T1004625_{W}x{H}_envelopes_ASSUMED.step")
        cl=[];
        for i,a in enumerate(cs):
            for bb in cs[i+1:]:
                ox=(a["dx"]+bb["dx"])/2-abs(a["x"]-bb["x"]); oy=(a["dy"]+bb["dy"])/2-abs(a["y"]-bb["y"])
                if ox>1e-6 and oy>1e-6: cl.append([a["ref"],bb["ref"],round(ox,2),round(oy,2)])
        hc=[]
        for hx,hy in holes(W,H):
            for c in cs:
                d=math.hypot(max(abs(hx-c["x"])-c["dx"]/2,0),max(abs(hy-c["y"])-c["dy"]/2,0))
                if d<R_WASHER: hc.append([c["ref"],(round(hx),round(hy)),round(d,2)])
        bare=W*H*T*RHO_NOM*1e6; parts=sum(c["m"] for c in cs)+MISC_G; mated=sum(mated_mass(c) for c in cs)
        ys=sorted(c["y"] for c in cs if c["kind"]=="usbc_out")
        res[f"{W}x{H}"]=dict(bare_board_g=bare,components_g=parts,populated_g=bare+parts,mated_plugs_stubs_g=mated,
            component_clashes=cl,washer_zone_clashes=hc,min_outport_pitch_mm=min(b-a for a,b in zip(ys,ys[1:])))
        imp=cq.importers.importStep(f"T1004625_{W}x{H}_envelopes_ASSUMED.step"); res[f"{W}x{H}"]["step_reimport_solids"]=len(imp.solids().vals())
json.dump(res,open("cad_results.json","w"),indent=1); print(json.dumps(res))
