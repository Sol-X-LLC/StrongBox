"""Shared inputs. Units mm, g. Positions = footprint origins in the KiCad PCB (60x45); envelopes/masses ASSUMED."""
T=1.6                                  # board thickness, sourced (PCB stackup)
E_NOM=19500.0; NU=0.2                  # MPa: RO4003C tensile modulus 19650/19450 (Rogers sheet); NU ASSUMED; RO4450F taken equal (ASSUMED)
RHO_NOM=2.30e-9                        # t/mm3 smeared board density ASSUMED (laminate 1.79 g/cc sourced + ~60% copper fill)
HOLE_D=3.2; EDGE=3.0; R_WASHER=3.0     # holes/inset from PCB file; 6 mm clamp disc ASSUMED (M3)
G=9806.65
# ref, x, y (60x45 PCB), dx, dy, hz, mass_g, kind
def _c(ref,x,y,dx,dy,hz,m,kind): return dict(ref=ref,x=x,y=y,dx=dx,dy=dy,hz=hz,m=m,kind=kind)
COMPS=[_c("U1",24,12,6,6,1.2,0.12,"bga"),_c("U2",24,33,6,6,1.2,0.12,"bga")]
COMPS+=[_c(f"J{i}",7,y,10,9.2,4.0,2.5,"usbc_in") for i,y in ((1,12),(2,33))]
COMPS+=[_c(r,52,y,10,9.2,4.0,2.5,"usbc_out") for r,y in (("J3",6),("J4",15),("J5",24),("J6",30),("J7",38),("J8",42))]
COMPS+=[_c("J9",7,42,13,11,13,4.0,"megafit"),_c("J10",24,22,22,7,9,4.5,"datamate")]
COMPS+=[_c(f"U{i}",x,y,3,3,0.9,0.06,"qfn") for i,x,y in ((3,12,42),(4,20,42),(5,32,42),(6,40,6))]
COMPS+=[_c(f"C{i}",45,y,6.6,6.6,6.0,0.35,"ecap") for i,y in zip(range(9,15),(6,15,24,30,38,42))]
COMPS+=[_c(f"C{i}",x,y,1.6,0.8,0.9,0.006,"mlcc") for i,x,y in ((1,19,8),(2,29,8),(3,19,16),(4,29,16),(5,19,29),(6,29,29),(7,19,37),(8,29,37))]
COMPS+=[_c("Y1",24,5,3.2,2.5,0.8,0.03,"xtal"),_c("Y2",24,26,3.2,2.5,0.8,0.03,"xtal")]
MISC_G=3.0                             # unplaced BOM passives/ESD/buffers etc, smeared, ASSUMED
PLUG_G=8.0; CABLE_G_STUB=2.5           # mating screw-lock plug; unsupported cable stub (~50 mm) ASSUMED
MF_PLUG_G=6.0; MF_WIRE_G=4.0; DM_PLUG_G=6.0; CABLE_1M_G=50.0

def layout(W,H):
    """60x45 as drawn; larger boards: edge connectors keep edge offset, everything else scales. ASSUMED."""
    out=[]
    for c in COMPS:
        d=dict(c)
        if c["kind"]=="usbc_out": d["x"]=W-(60-c["x"])
        elif c["kind"] not in ("usbc_in",) and c["ref"]!="J9": d["x"]=c["x"]*W/60
        d["y"]=c["y"]*H/45
        out.append(d)
    return out
def holes(W,H,extra=None):
    h=[(EDGE,EDGE),(W-EDGE,EDGE),(EDGE,H-EDGE),(W-EDGE,H-EDGE)]
    if extra=="six": h+=[(W/2,EDGE),(W/2,H-EDGE)]
    if extra=="five": h+=[(W/2,H/2)]
    if extra=="nine": h=[(x,y) for x in (EDGE,W/2,W-EDGE) for y in (EDGE,H/2,H-EDGE)]
    return h
def mated_mass(c):
    return {"usbc_in":PLUG_G+CABLE_G_STUB,"usbc_out":PLUG_G+CABLE_G_STUB,"megafit":MF_PLUG_G+MF_WIRE_G,"datamate":DM_PLUG_G}.get(c["kind"],0.0)
