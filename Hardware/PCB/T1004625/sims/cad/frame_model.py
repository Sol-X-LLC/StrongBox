#!/usr/bin/env python3
"""Parametric StrongBox 12-member square-tube frame -> STEP (AP214) / STL, with STEP re-import check.
Joint convention (same as decoded .sc bodies): 4 Z columns run full height; 8 horizontal members BUTT
between columns. No solid overlap. Weld beads, holes, notches, mid-face cross members are NOT modelled.
Usage: python frame_model.py [outdir]"""
import csv,json,sys,os
import cadquery as cq
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
OUT=sys.argv[1] if len(sys.argv)>1 else '.'
RHO=7900.0  # kg/m3, 304L
def tube(axis,length,b,t,center):
    dims=[b,b,b]; dims[axis]=length; inner=[b-2*t]*3; inner[axis]=length
    return cq.Solid.makeBox(*dims,pnt=cq.Vector(*[c-d/2 for c,d in zip(center,dims)])).cut(
           cq.Solid.makeBox(*inner,pnt=cq.Vector(*[c-d/2 for c,d in zip(center,inner)])))
def members(Lx,Ly,Lz,b,t,overlap=False):
    L=(Lx,Ly,Lz); a=[(l-b)/2 for l in L]; out=[]
    for ax in range(3):
        o=[i for i in range(3) if i!=ax]
        length=L[ax] if (ax==2 or overlap) else L[ax]-2*b
        for s0 in (-1,1):
            for s1 in (-1,1):
                c=[0,0,0]; c[o[0]]=s0*a[o[0]]; c[o[1]]=s1*a[o[1]]
                out.append(tube(ax,length,b,t,c))
    return out
def props(shape):
    g=GProp_GProps(); BRepGProp.VolumeProperties_s(shape.wrapped,g)
    V=g.Mass(); c=g.CentreOfMass(); I=g.MatrixOfInertia()
    return V,(c.X(),c.Y(),c.Z()),[[I.Value(i,j) for j in (1,2,3)] for i in (1,2,3)]
CASES={ # label: (Lx,Ly,Lz, meaning)
 'cube304p8':(304.8,304.8,304.8,'brief ".sc param" cube; NOTE 304.8 is really the .sc INNER gap between columns'),
 'cube340p5':(340.5,340.5,340.5,'BASELINE: README ~34.05 cm cube / drawing height'),
 'sc_main':(504.8,504.8,609.6,'decoded main-branch .sc envelope (tube frame only)'),
 'sc_blazecad':(504.8,504.8,350.5,'Blaze-CAD branch params (column extrude 340.5 + 10 mm)'),
 'drawing':(404.0,404.0,340.5,'StrongBoxDesign.pdf 40.40 x 34.05 cm')}
EXPORT={('cube340p5',101.6,6.35),('cube304p8',100,6.35),('cube340p5',100,6.35),('sc_main',100,6.35)}
rows=[]
for label,(Lx,Ly,Lz,why) in CASES.items():
    for b in (100,101.6):
        for t in (3.175,4.775,6.35):
            ms=members(Lx,Ly,Lz,b,t); comp=cq.Compound.makeCompound(ms)
            V,com,I=props(comp); bb=comp.BoundingBox()
            over=sum(props(m)[0] for m in members(Lx,Ly,Lz,b,t,overlap=True))
            r=dict(case=label,meaning=why,section_mm=b,wall_mm=t,env_x=round(bb.xlen,3),env_y=round(bb.ylen,3),env_z=round(bb.zlen,3),
              volume_mm3=round(V,1),mass_kg=round(V*1e-9*RHO,3),com_mm=[round(v,4)+0.0 for v in com],
              Ixx_kgm2=round(I[0][0]*1e-15*RHO,4),Iyy_kgm2=round(I[1][1]*1e-15*RHO,4),Izz_kgm2=round(I[2][2]*1e-15*RHO,4),
              overlapping_solids_mass_kg=round(over*1e-9*RHO,3))
            for m in (13.9,27,50): r[f'payload_left_of_{m}kg']=round(m-r['mass_kg'],2)
            if (label,b,t) in EXPORT:
                stem=os.path.join(OUT,f'frame_{label}_b{b:g}_t{t:g}'.replace('.','p'))
                cq.exporters.export(comp,stem+'.step')
                back=cq.importers.importStep(stem+'.step').solids().vals()
                bc=cq.Compound.makeCompound(back); Vb=props(bc)[0]; bbb=bc.BoundingBox()
                r.update(step=os.path.basename(stem+'.step'),reimport_solids=len(back),reimport_volume_mm3=round(Vb,1),
                  reimport_env=[round(bbb.xlen,3),round(bbb.ylen,3),round(bbb.zlen,3)],reimport_rel_vol_err=abs(Vb-V)/V,
                  reimport_valid=all(s.isValid() for s in back))
                assert len(back)==12 and abs(Vb-V)/V<1e-6 and r['reimport_valid']
                cq.exporters.export(comp,stem+'.stl',tolerance=0.1)
            rows.append(r)
json.dump(rows,open(f'{OUT}/frame_cases.json','w'),indent=1)
keys=list(dict.fromkeys(k for r in rows for k in r))
with open(f'{OUT}/frame_cases.csv','w') as f:
    w=csv.DictWriter(f,keys); w.writeheader(); w.writerows(rows)
for r in rows:
    if r['section_mm']==101.6: print(r['case'],r['wall_mm'],r['mass_kg'],r['overlapping_solids_mass_kg'],r['Ixx_kgm2'],r['Izz_kgm2'],r.get('reimport_rel_vol_err',''))
