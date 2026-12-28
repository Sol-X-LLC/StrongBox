#!/usr/bin/env python3
"""3D solid (C3D10) CalculiX cross-check of the beam model, baseline 340.5 mm cube / 101.6 mm tube.
Members are fragmented into one conformal (ideal full-penetration bonded) body; no weld geometry, linear elastic.
Density is scaled so total mass = 50 kg. Usage: python solid_ccx.py <cad_dir(for frame_model)> <outdir>"""
import sys,os,json,subprocess,re
import numpy as np, gmsh
sys.path.insert(0,os.path.abspath(sys.argv[1])); sys.argv,OUT=sys.argv[:1],sys.argv[2]
import cadquery as cq, frame_model as fm   # frame_model regenerates its outputs on import (into cwd)
L,b,M=340.5,101.6,50.0; G=9810.0; rows=[]
def mesh(t,h):
    ms=fm.members(L,L,L,b,t); step=f'/tmp/s_{t}.step'; cq.exporters.export(cq.Compound.makeCompound(ms),step)
    gmsh.initialize(); gmsh.option.setNumber('General.Verbosity',1)
    v=gmsh.model.occ.importShapes(step); gmsh.model.occ.fragment(v,[]); gmsh.model.occ.synchronize()
    for k,x in (('Mesh.MeshSizeMax',h),('Mesh.MeshSizeMin',h/2),('Mesh.Algorithm3D',10),('General.NumThreads',4)): gmsh.option.setNumber(k,x)
    gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    tags,co,_=gmsh.model.mesh.getNodes(); co=co.reshape(-1,3)
    types,etags,enodes=gmsh.model.mesh.getElements(3); i=list(types).index(11); conn=enodes[i].reshape(-1,10)
    gmsh.finalize()
    used=np.unique(conn); look=np.zeros(int(tags.max())+1,int); look[tags]=np.arange(len(tags))
    return used,co[look[used]],np.searchsorted(used,conn)[:,[0,1,2,3,4,5,6,7,9,8]]
def case(t,h,kind):
    used,X,conn=mesh(t,h)
    P=X[conn[:,:4]]; vol=np.abs(np.einsum('ij,ij->i',P[:,1]-P[:,0],np.cross(P[:,2]-P[:,0],P[:,3]-P[:,0]))).sum()/6
    rho=M*1e-3/vol   # t/mm3
    if kind=='Z_face': d=np.array([0,0,-1.]); fix=np.where(X[:,2]<-L/2+1e-3)[0]
    else:  # diagonal load into corner (-,-,-): fix the surface nodes within 15 mm of that corner
        d=-np.ones(3)/3**.5; fix=np.where(np.linalg.norm(X+L/2,axis=1)<15)[0]
    name=f'/tmp/c_{kind}_{t}_{h}'
    with open(name+'.inp','w') as f:
        f.write('*NODE,NSET=NALL\n'); f.writelines(f'{i+1},{x:.6f},{y:.6f},{z:.6f}\n' for i,(x,y,z) in enumerate(X))
        f.write('*ELEMENT,TYPE=C3D10,ELSET=EALL\n'); f.writelines(f'{i+1},'+','.join(str(n+1) for n in c)+'\n' for i,c in enumerate(conn))
        f.write('*NSET,NSET=FIX\n'); f.writelines(f'{i+1},\n' for i in fix)
        f.write(f'*MATERIAL,NAME=S\n*ELASTIC\n193000,0.29\n*DENSITY\n{rho:.10e}\n*SOLID SECTION,ELSET=EALL,MATERIAL=S\n')
        f.write(f'*BOUNDARY\nFIX,1,3\n*STEP\n*STATIC\n*DLOAD\nEALL,GRAV,{40*G},{d[0]},{d[1]},{d[2]}\n')
        f.write('*NODE PRINT,NSET=NALL\nU\n*NODE PRINT,NSET=FIX,TOTALS=ONLY\nRF\n*EL PRINT,ELSET=EALL\nS\n*END STEP\n')
    r=subprocess.run(['ccx','-i',name],capture_output=True,text=True,env={**os.environ,'OMP_NUM_THREADS':'4'})
    txt=open(name+'.dat').read(); print('ccx rc',r.returncode,(r.stdout+r.stderr)[-600:]) if 'Job finished' not in r.stdout else None; assert 'Job finished' in r.stdout
    sec=None; U=0; vm=[]; rf=None
    for line in txt.splitlines():
        if 'displacements' in line: sec='u'
        elif 'total force' in line: sec='r'
        elif 'stresses' in line: sec='s'
        else:
            p=line.split()
            if not p: continue
            if sec=='u' and len(p)==4: U=max(U,np.linalg.norm([float(v) for v in p[1:]]))
            elif sec=='r' and len(p)==3: rf=[float(v) for v in p]
            elif sec=='s' and len(p)>=8:
                sx,sy,sz,xy,xz,yz=[float(v) for v in p[2:8]]
                vm.append(np.sqrt(.5*((sx-sy)**2+(sy-sz)**2+(sz-sx)**2)+3*(xy*xy+xz*xz+yz*yz)))
    vm=np.array(vm); res=dict(case=kind,wall_mm=t,mesh_h_mm=h,nodes=len(X),tets=len(conn),volume_mm3=round(float(vol),0),
        reaction_N=[round(v,1) for v in rf],applied_N=M*40*9.81,max_defl_mm=float(U),vm_p99_MPa=float(np.percentile(vm,99)),
        vm_p999_MPa=float(np.percentile(vm,99.9)),vm_peak_MPa_mesh_dependent=float(vm.max()),n_fixed=len(fix))
    print(res,flush=True); rows.append(res); json.dump(rows,open(f'{OUT}/solid_ccx.json','w'),indent=1)
    for e in os.listdir('/tmp'):
        if e.startswith(os.path.basename(name)): os.remove('/tmp/'+e)
for t in ([float(os.environ['T1'])] if 'T1' in os.environ else (3.175,6.35)):
    for kind in ('Z_face','diag_corner'):
        for h in (14.0,10.0,8.0): case(t,h,kind)
