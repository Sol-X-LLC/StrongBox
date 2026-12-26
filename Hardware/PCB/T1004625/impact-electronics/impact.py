"""Lumped drop/impact model at 44.7 m/s, plus load/Steinberg/hand-calc post-processing. Run after run_fea.py."""
import json, csv, numpy as np
from params import *
g0=9.80665; V=44.704
F=json.load(open("fea_results.json"))
out={"V":V,"ideal":[], "speed_for_40g":{}, "isolator":[], "energy":[], "srs":[], "steinberg":[], "random":[], "hand":[], "connectors":[], "bga":[], "screws":[]}
for s in (.025,.1,.3,V**2/(2*40*g0)):
    a=V**2/(2*s)/g0
    out["ideal"].append(dict(total_stroke_mm=s*1000,g_constant=a,g_halfsine_peak=a*np.pi/2,g_linear_spring_peak=2*a,dur_constant_ms=2*s/V*1000))
for s in (.025,.1,.3):
    out["speed_for_40g"][f"{int(s*1000)}mm"]=float(np.sqrt(2*40*g0*s))
# 2-DOF: vehicle decelerates uniformly over sv; box on spring-damper with +/-si travel and stiff end stop
fn=np.logspace(0,np.log10(1000),121); w=2*np.pi*fn
def sim(sv,si,zeta,dt=5e-6,fstop=1000.0,T=0.25):
    ab=V**2/(2*sv); tb=V/ab; ws=2*np.pi*fstop
    z=np.zeros_like(w); v=np.zeros_like(w); peak=np.zeros_like(w); zmax=np.zeros_like(w)
    for i in range(int(T/dt)):
        base=-ab if i*dt<tb else 0.0
        stop=ws**2*np.sign(z)*np.maximum(np.abs(z)-si,0)
        f=2*zeta*w*v+w*w*z+stop
        v+=dt*(-base-f); z+=dt*v
        peak=np.maximum(peak,np.abs(f)); zmax=np.maximum(zmax,np.abs(z))
    return peak/g0,zmax
for sv in (0.003,0.010,0.230):
    for si in (0.025,0.1,0.3):
        for zeta in (0.1,0.3):
            p,zm=sim(sv,si,zeta); k=int(np.argmin(p))
            r=dict(vehicle_stop_mm=sv*1000,isolator_travel_mm=si*1000,zeta=zeta,best_fn_Hz=float(fn[k]),min_peak_g=float(p[k]),travel_used_mm=float(zm[k]*1000),
                   rigid_mount_g_vehicle=V**2/(2*sv)/g0,total_stroke_bound_g=V**2/(2*(sv+si))/g0)
            out["isolator"].append(r); print(r,flush=True)
# time-step check on one case
p1,_=sim(0.010,0.1,0.1); p2,_=sim(0.010,0.1,0.1,dt=2.5e-6); out["dt_check_pct"]=float(100*(p1.min()-p2.min())/p2.min())
for m in (0.25,0.5,1.0,2.0):
    e=0.5*m*V*V
    for s in (.025,.1,.3,V**2/(2*40*g0)):
        fc=e/s
        out["energy"].append(dict(box_kg=m,stroke_mm=s*1000,KE_J=e,const_crush_force_N=fc,g=fc/m/g0,honeycomb_area_cm2_at_1MPa=fc/1e6*1e4))
# board shock response to half-sine pulses (Q=10)
def srs(f,A,T,Q=10):
    wn=2*np.pi*f; z=1/(2*Q); dt=min(1/f,T)/400; y=v=0.0; pk=0
    for i in range(int((T+4/f)/dt)):
        a=A*np.sin(np.pi*i*dt/T) if i*dt<T else 0
        v+=dt*(a-2*z*wn*v-wn*wn*y); y+=dt*v; pk=max(pk,abs(y)*wn*wn)
    return pk
base={r["W"]:r for r in F["cases"] if r["tag"]=="plugs_xyz"}
for W,r in base.items():
    f1=r["freq_Hz"][0]; q=r["g40_z"]
    B=W/25.4
    for ref,L,c in (("U1",6,1.75),("U2",6,1.75),("C9",6.6,1.0),("J6",10,1.0),("J10",22,1.0)):
        Z=0.00022*B/(c*(T/25.4)*1.0*np.sqrt(L/25.4))*25.4
        d=q["comp"][ref]["defl_mm"]
        out["steinberg"].append(dict(W=W,ref=ref,c=c,r=1.0,Z_allow_mm=float(Z),board_max_defl_40g_mm=q["max_defl_mm"],margin_board_max_40g=float(Z/q["max_defl_mm"]-1),g_at_Z_allow=float(40*Z/q["max_defl_mm"]),comp_defl_40g_mm=d))
    psd=0.16 if f1<=800 else 0.16*(800/f1)**2
    grms=np.sqrt(np.pi/2*f1*10*psd); d3=q["max_defl_mm"]*3*grms/40
    out["random"].append(dict(W=W,fn_Hz=f1,PSD_g2_Hz=float(psd),resp_grms=float(grms),three_sigma_g=float(3*grms),three_sigma_defl_mm=float(d3),
        bga_ue_3sigma=float(q["comp"]["U1"]["ue"]*3*grms/40),Z_allow_bga_mm=[s for s in out["steinberg"] if s["W"]==W and s["ref"]=="U1"][0]["Z_allow_mm"]))
    for s in (.025,.1,.3,V**2/(2*40*g0)):
        T_=2*s/V; A=np.pi*V**2/(4*s)/g0; eq=float(srs(f1,A,T_))
        uu=max(q["comp"]["U1"]["ue"],q["comp"]["U2"]["ue"])
        out["srs"].append(dict(W=W,stroke_mm=s*1000,pulse_peak_g=float(A),pulse_ms=T_*1000,board_fn_Hz=f1,board_equiv_static_g=eq,
            linear_extrap_defl_mm=q["max_defl_mm"]*eq/40,linear_extrap_bga_ue=uu*eq/40,linear_valid=bool(q["max_defl_mm"]*eq/40<T/2)))
    # hand calcs
    H=45 if W==60 else 90; a=max(W,H)-2*EDGE; D=E_NOM*T**3/(12*(1-NU**2)); m=r["mass_g"]*1e-6; mpp=m/(W*H)
    bare=RHO_NOM*T
    for label,mm in (("smeared_total_mass",mpp),("bare_board",bare)):
        fsq=7.12/(2*np.pi*a*a)*np.sqrt(D/mm); fbm=np.pi/(2*a*a)*np.sqrt(D/mm)
        wstrip=5*(mm*40*G)*a**4/(384*D)
        out["hand"].append(dict(W=W,mass=label,span_mm=a,f_corner_square_Hz=float(fsq),f_beam_strip_Hz=float(fbm),strip_defl_40g_mm=float(wstrip)))
    # screw reactions
    for tag in [c for c in F["cases"] if c["W"]==W and c["tag"] in ("plugs_xyz","nine_mounts")]:
        rr=tag["g40_z"]["reaction_max_per_hole_N"]
        out["screws"].append(dict(W=W,case=tag["tag"],max_per_hole_N={str(gg):rr*gg/40 for gg in (40,340,1019,4077)}))
# connectors: inertial loads. lever arm / pad-row spacing ASSUMED
LEV={"usbc":(12.0,7.0),"megafit":(8.0,7.0),"datamate":(5.0,5.0)}
items=[("USB-C screwlock (body+plug+50mm cable)",2.5+PLUG_G+CABLE_G_STUB,"usbc"),("USB-C, 1 m cable unclamped (worst)",2.5+PLUG_G+CABLE_1M_G,"usbc"),
       ("Mega-Fit J9 header+housing+wires",4.0+MF_PLUG_G+MF_WIRE_G,"megafit"),("Datamate J10 header+plug",4.5+DM_PLUG_G,"datamate")]
for n,m,k in items:
    lev,d=LEV[k]
    for gg in (40,340,1019,4077):
        f=m*1e-3*gg*g0
        out["connectors"].append(dict(item=n,mass_g=m,g=gg,inertial_N=f,moment_Nm=f*lev/1000,pad_row_couple_N=f*lev/d))
for n,m,h in (("BGA bare",0.12,0.6),("BGA + 10 g heatsink",10.12,5.0)):
    for gg in (40,340,1019,4077):
        f=m*1e-3*gg*g0
        out["bga"].append(dict(item=n,g=gg,force_N=f,per_ball_axial_mN=f/100*1000,corner_row_per_ball_mN_inplane_moment=f*h/(5.0*10)*1000))
json.dump(out,open("impact_results.json","w"),indent=1)
for k in ("ideal","speed_for_40g","srs","steinberg","random","hand","connectors","bga","screws","dt_check_pct"):
    print(k,json.dumps(out[k],default=float))
for k in ("isolator","energy","connectors","srs"):
    with open(k+".csv","w") as fh:
        c=csv.DictWriter(fh,list(out[k][0])); c.writeheader(); c.writerows(out[k])
