#!/usr/bin/env python3
"""100 mph stopping kinematics, energy-absorption, squash/buckling and PCB load hand calculations.
Analytic only; no explicit dynamics. Usage: python impact.py [outdir]"""
import csv,json,sys,math
OUT=sys.argv[1] if len(sys.argv)>1 else '.'
g=9.81; v=100*0.44704; E=193e9; NU=.29; FY=215e6; SU=505e6; S0=(FY+SU)/2; RHO=7900
def sec(b,t):
    bi=b-2*t; return b*b-bi*bi,(b**4-bi**4)/12,(b**3-bi**3)/4
def frame_mass(L,b,t): return sec(b,t)[0]*RHO*(4*L+8*(L-2*b))
masses={'drawing_13.9':13.9,'doc_27':27.0,'thruster_doc_50':50.0}
for t in (.003175,.004775,.00635): masses[f'frame_only_340p5_101p6x{t*1e3:g}']=round(frame_mass(.3405,.1016,t),2)
masses['frame_only_sc_main_100x6.35']=92.72
def write(name,rows):
    with open(f'{OUT}/{name}','w') as f:
        w=csv.DictWriter(f,rows[0].keys()); w.writeheader(); w.writerows(rows)
stop=[]
for s in (.003,.01,.03,.05,.1,.2,.3048,.3405,.61,1.0,2.55):
    avg=v*v/(2*s*g); T=2*s/v   # symmetric pulses: s = v*T/2, T = 2s/v
    for name,m in masses.items():
        stop.append(dict(stroke_m=s,duration_ms=T*1e3,avg_g=avg,peak_g_constant=avg,peak_g_halfsine=avg*math.pi/2,
          peak_g_triangular=avg*2,mass_case=name,mass_kg=m,KE_kJ=.5*m*v*v/1e3,avg_force_kN=m*avg*g/1e3,
          peak_force_halfsine_kN=m*avg*g*math.pi/2/1e3,peak_force_triangular_kN=m*avg*g*2/1e3))
write('stopping_table.csv',stop)
strokes={k:v*v/(2*40*g)*f for k,f in (('40g_average',1),('40g_peak_halfsine',math.pi/2),('40g_peak_triangular',2),('40g_peak_constant',1))}
cap=[]; L=.3405; b=.1016
for t in (.003175,.004775,.00635):
    A,I,Zp=sec(b,t); Ps=A*FY; l=L-2*b; Mp=Zp*FY
    flat=b-2*t; plate=4*math.pi**2*E/(12*(1-NU**2))*(t/flat)**2
    Pcr_euler=math.pi**2*E*I/(L*L)
    M0=S0*t*t/4; Pm=38.12*M0*((b-t)/t)**(1/3)   # Wierzbicki-Abramowicz mean progressive-crush force
    elastic=(FY**2/(2*E))*4*A*L
    row=dict(wall_mm=t*1e3,area_mm2=A*1e6,squash_1col_kN=Ps/1e3,squash_4col_kN=4*Ps/1e3,euler_K1_kN=Pcr_euler/1e3,
      plate_buckling_MPa=plate/1e6,local_buckles_before_yield=plate<FY,mean_crush_1col_kN=Pm/1e3,elastic_energy_4col_J=elastic,
      plastic_Mp_kNm=Mp/1e3)
    for d in (.003,.010):
        k=f'{d*1e3:g}mm'
        row[f'axial_work_4col_squash_{k}_kJ']=4*Ps*d/1e3
        row[f'bend_work_4members_{k}_kJ']=4*8*Mp*d/l/1e3 if l>0 else None
        row[f'bend_work_8members_{k}_kJ']=8*8*Mp*d/l/1e3 if l>0 else None
    cap.append(row)
write('capacity_340p5_101p6.csv',cap)
need=[]
for name,m in masses.items():
    KE=.5*m*v*v
    for s in (.003,.01):
        need.append(dict(mass_case=name,mass_kg=m,KE_kJ=KE/1e3,frame_stroke_m=s,required_avg_force_kN=KE/s/1e3,avg_g=v*v/(2*s*g)))
write('required_crush_force.csv',need)
# Regolith: penetration resistance modelled as constant bearing pressure q (ASSUMED range, not measured lunar data).
reg=[]
for name,m in masses.items():
    KE=.5*m*v*v
    for q in (30e3,100e3,300e3,1e6):
        for an,A in (('full_face_0.3405',.3405**2),('tube_ends_4x101.6',4*.1016**2)):
            F=q*A; d=KE/F
            reg.append(dict(mass_case=name,q_kPa=q/1e3,bearing_area=an,force_kN=F/1e3,penetration_needed_m=d,avg_g=v*v/(2*d*g)))
write('regolith.csv',reg)
# PCB
area=.060*.045; cu=(2*.035+6*.018)*1e-3; diel=1.6e-3-cu
bare=area*(cu*8960+diel*1850); allow=0.040; mb=bare+allow
pcb=dict(bare_board_g=bare*1e3,component_allowance_g=allow*1e3,total_g=mb*1e3,assumption='100% copper on all 8 layers (upper bound), dielectric 1850 kg/m3, 40 g components incl. connectors; cable loads excluded',
  loads=[dict(g=a,total_N=mb*a*g,per_mount_of_4_N=mb*a*g/4) for a in (40,v*v/(2*.3405*g),v*v/(2*.05*g),v*v/(2*.01*g))])
# out-of-plane: simply-supported strip along 60 mm with total mass, first-mode frequency and static deflection
Eb=14e9; I=.045*(1.6e-3)**3/12; l=.060
k=384*Eb*I/(5*l**3); pcb['strip_model']=dict(E_GPa=Eb/1e9,defl_40g_mm=mb*40*g/k*1e3,f1_Hz=math.pi/2*math.sqrt(Eb*I/(mb/l*l**4)),note='simply supported strip, crude')
json.dump(dict(v_ms=v,strokes_m=strokes,t40g_avg_ms=v/(40*g)*1e3,pcb=pcb,masses_kg=masses,flow_stress_MPa=S0/1e6),open(f'{OUT}/summary.json','w'),indent=1)
print(json.dumps(json.load(open(f'{OUT}/summary.json')),indent=1))
for r in cap: print({a:(round(c,1) if isinstance(c,float) else c) for a,c in r.items()})
for r in need: print(r['mass_case'],r['frame_stroke_m'],round(r['required_avg_force_kN']),round(r['avg_g']))
for r in reg:
    if r['mass_case']=='doc_27': print(r['q_kPa'],r['bearing_area'],round(r['penetration_needed_m'],2),round(r['avg_g']))
