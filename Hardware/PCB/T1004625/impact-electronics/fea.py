import numpy as np, subprocess, os, re, json, sys, csv
from params import *

def grid(L,h,must):
    pts=sorted(set([0.0,L]+[float(m) for m in must]))
    out=[0.0]
    for a,b in zip(pts[:-1],pts[1:]):
        n=max(1,int(np.ceil((b-a)/h-1e-9)))
        out+=list(np.linspace(a,b,n+1)[1:])
    return np.array(out)

def mesh(xs,ys,t,nz):
    zs=np.linspace(0,t,nz+1)
    def mid(a): r=np.empty(2*len(a)-1); r[0::2]=a; r[1::2]=(a[1:]+a[:-1])/2; return r
    X,Y,Z=mid(xs),mid(ys),mid(zs)
    ids={}; nodes=[]
    def nid(i,j,k):
        key=(i,j,k)
        if key not in ids:
            ids[key]=len(nodes)+1; nodes.append((X[i],Y[j],Z[k]))
        return ids[key]
    off=[(0,0,0),(2,0,0),(2,2,0),(0,2,0),(0,0,2),(2,0,2),(2,2,2),(0,2,2),
         (1,0,0),(2,1,0),(1,2,0),(0,1,0),(1,0,2),(2,1,2),(1,2,2),(0,1,2),
         (0,0,1),(2,0,1),(2,2,1),(0,2,1)]
    els=[];cen=[];area=[]
    for k in range(nz):
        for j in range(len(ys)-1):
            for i in range(len(xs)-1):
                els.append([nid(2*i+a,2*j+b,2*k+c) for a,b,c in off])
                cen.append(((xs[i]+xs[i+1])/2,(ys[j]+ys[j+1])/2))
                area.append((xs[i+1]-xs[i])*(ys[j+1]-ys[j]))
    return np.array(nodes),els,np.array(cen),np.array(area)

def parse_frd(path):
    blocks=[];cur=None
    with open(path) as f:
        for l in f:
            if l.startswith(" -4"): cur={"name":l.split()[1],"data":{}}; blocks.append(cur)
            elif l.startswith(" -1") and cur is not None:
                n=int(l[3:13]); cur["data"][n]=[float(l[13+12*i:25+12*i]) for i in range((len(l.rstrip("\n"))-13)//12)]
            elif l.startswith(" -3"): cur=None
    return blocks

def run(name,W,H,h,bc="washer",nz=1,extra=None,plugs=True,E=E_NOM,rho=RHO_NOM,hs_g=0.0,loads=("z",),comps=None,hl=None,t=T,nu=NU,keep=False,point_only=(),spring=None):
    # spring: {(x,y): k N/mm} supports in z only (compliant edge grips); other hl points are fixed
    spring=spring or {}
    comps=layout(W,H) if comps is None else comps
    hl=holes(W,H,extra) if hl is None else hl
    xs=grid(W,h,[p[0] for p in hl]); ys=grid(H,h,[p[1] for p in hl])
    N,els,cen,area=mesh(xs,ys,t,nz)
    ne=len(els)
    mass=rho*area*(t/nz)           # tonne per element
    def add(sel,g): mass[sel]+=g*1e-6*area[sel]/area[sel].sum()
    for c in comps:
        g=c["m"]+(mated_mass(c) if plugs else 0)+(hs_g if c["kind"]=="bga" else 0)
        sel=(abs(cen[:,0]-c["x"])<=c["dx"]/2)&(abs(cen[:,1]-c["y"])<=c["dy"]/2)
        if not sel.any():
            d=(cen[:,0]-c["x"])**2+(cen[:,1]-c["y"])**2; sel=d<=d.min()+1e-9
        add(sel,g)
    if comps: add(np.ones(ne,bool),MISC_G)
    dens=mass/(area*(t/nz))
    keys=np.array([float(f"{d:.4g}") for d in dens])
    x,y,z=N.T
    hsets=[]
    for (hx,hy) in hl:
        r=np.hypot(x-hx,y-hy)
        if bc=="washer" and (hx,hy) not in point_only: s=np.where(r<=R_WASHER+1e-6)[0]+1
        else: s=np.where(r<1e-6)[0]+1
        hsets.append(s)
    assert all(p in hl for p in spring)
    with open(name+".inp","w") as f:
        f.write("*NODE,NSET=NALL\n"+"".join(f"{i+1},{p[0]:.6f},{p[1]:.6f},{p[2]:.6f}\n" for i,p in enumerate(N)))
        um=sorted(set(keys))
        for m,u in enumerate(um):
            f.write(f"*ELEMENT,TYPE=C3D20R,ELSET=E{m}\n")
            for e in np.where(keys==u)[0]:
                n=els[e]; f.write(f"{e+1},"+",".join(map(str,n[:10]))+",\n"+",".join(map(str,n[10:]))+"\n")
        f.write("*ELSET,ELSET=EALL\n"+",\n".join(f"E{m}" for m in range(len(um)))+"\n")
        for m,u in enumerate(um):
            f.write(f"*MATERIAL,NAME=M{m}\n*ELASTIC\n{E},{nu}\n*DENSITY\n{u}\n*SOLID SECTION,ELSET=E{m},MATERIAL=M{m}\n")
        def nset(nm,s): f.write(f"*NSET,NSET={nm}\n"+"".join(f"{n},\n" for n in s))
        if bc in ("washer","point"):
            for i,s in enumerate(hsets):
                if hl[i] in spring: continue
                nset(f"H{i}",s); f.write(f"*BOUNDARY\nH{i},1,3\n")
            eid=ne
            for i,s in enumerate(hsets):
                if hl[i] not in spring: continue
                f.write(f"*ELEMENT,TYPE=SPRING1,ELSET=K{i}\n"+"".join(f"{eid+j+1},{n}\n" for j,n in enumerate(s)))
                f.write(f"*SPRING,ELSET=K{i}\n3\n{spring[hl[i]]/len(s):.6e}\n"); eid+=len(s)
        else:  # validation supports on mid-surface
            mid=abs(z-t/2)<1e-6
            corner=((abs(x)<1e-6)|(abs(x-W)<1e-6))&((abs(y)<1e-6)|(abs(y-H)<1e-6))&mid
            edge=((abs(x)<1e-6)|(abs(x-W)<1e-6)|(abs(y)<1e-6)|(abs(y-H)<1e-6))&mid
            sup=np.where(edge if bc=="ss_edges" else corner)[0]+1
            nset("SUP",sup); f.write("*BOUNDARY\nSUP,3,3\n")
            c=np.where(corner)[0]+1
            at=lambda px,py: int([n for n in c if abs(x[n-1]-px)<1e-6 and abs(y[n-1]-py)<1e-6][0])
            f.write(f"*BOUNDARY\n{at(0,0)},1,2\n{at(W,0)},2,2\n")
        f.write("*STEP\n*FREQUENCY\n8\n*NODE FILE\nU\n*END STEP\n")
        if bc in ("washer","point"):
            for d in loads:
                v={"x":"1,0,0","y":"0,1,0","z":"0,0,-1"}[d]
                f.write(f"*STEP\n*STATIC\n*DLOAD,OP=NEW\nEALL,GRAV,{40*G},{v}\n*NODE FILE\nU\n*EL FILE\nS,E\n")
                for i in range(len(hl)):
                    if hl[i] not in spring: f.write(f"*NODE PRINT,NSET=H{i},TOTALS=ONLY\nRF\n")
                f.write("*END STEP\n")
    env=dict(os.environ,OMP_NUM_THREADS=os.environ.get("CCX_THREADS","2"))
    p=subprocess.run(["ccx","-i",name],capture_output=True,text=True,env=env)
    dat=open(name+".dat").read()
    if "*ERROR" in p.stdout or p.returncode: raise RuntimeError(p.stdout[-3000:])
    # frequencies
    sec=dat.split("E I G E N V A L U E   O U T P U T")[1].split("P A R T I C")[0]
    freqs=[float(m.split()[3]) for m in re.findall(r"^\s+\d+\s+[-0-9.E+]+\s+[-0-9.E+]+\s+[-0-9.E+]+\s+[-0-9.E+]+\s*$",sec,re.M)]
    res=dict(name=name,W=W,H=H,h=h,bc=bc,nz=nz,mounts=len(hl),plugs=plugs,E=E,rho=rho,hs_g=hs_g,nodes=len(N),elements=ne,
             mass_g=float(mass.sum()*1e6),freq_Hz=freqs)
    if bc in ("washer","point"):
        frd=parse_frd(name+".frd")
        U=[b for b in frd if b["name"]=="DISP"][-len(loads):]
        S=[b for b in frd if b["name"]=="STRESS"]; Ee=[b for b in frd if b["name"].startswith("TOSTRAIN") or b["name"]=="STRAIN"]
        rf=re.findall(r"total force \(fx,fy,fz\) for set (\w+) and time\s+[-0-9.E+]+\s*\n\s*\n\s*([-0-9.E+]+)\s+([-0-9.E+]+)\s+([-0-9.E+]+)",dat)
        clamp=np.min([np.hypot(x-hx,y-hy) for hx,hy in hl],axis=0)
        far=clamp>R_WASHER+2.0
        def arr(b,k): a=np.zeros((len(N),k)); [a.__setitem__(n-1,v[:k]) for n,v in b["data"].items()]; return a
        for i,d in enumerate(loads):
            u=arr(U[i],3); s=arr(S[i],6); e=arr(Ee[i],6)
            sx,sy,sz,sxy,syz,szx=s.T
            vm=np.sqrt(0.5*((sx-sy)**2+(sy-sz)**2+(sz-sx)**2)+3*(sxy**2+syz**2+szx**2))
            M=np.array([[e[:,0],e[:,3],e[:,5]],[e[:,3],e[:,1],e[:,4]],[e[:,5],e[:,4],e[:,2]]]).transpose(2,0,1)
            ep=np.abs(np.linalg.eigvalsh(M)).max(axis=1)*1e6
            nfix=sum(p not in spring for p in hl)
            R=np.array([[float(a) for a in r[1:]] for r in rf[i*nfix:(i+1)*nfix]])
            Fs={p:float(spring[p]*np.mean(np.abs(u[hsets[j]-1,2]))) for j,p in enumerate(hl) if p in spring}
            mag=np.linalg.norm(u,axis=1)
            cr={}
            for c in comps:
                m=(abs(x-c["x"])<=c["dx"]/2+1e-6)&(abs(y-c["y"])<=c["dy"]/2+1e-6)&(abs(z-t)<1e-6)
                if m.any(): cr[c["ref"]]=dict(defl_mm=float(mag[m].max()),ue=float(ep[m].max()))
            res[f"g40_{d}"]=dict(max_defl_mm=float(mag.max()),vm_max_MPa=float(vm.max()),vm_p99_MPa=float(np.percentile(vm,99)),
                vm_max_away_from_clamp_MPa=float(vm[far].max()),ue_max_away_from_clamp=float(ep[far].max()),
                reaction_sum_N=[float(a) for a in R.sum(0)],reaction_max_per_hole_N=float(np.linalg.norm(R,axis=1).max()),
                expected_N=float(mass.sum()*40*G),comp=cr,spring_force_max_N=max(Fs.values(),default=0.0),
                defl_at=[float(a) for a in N[int(mag.argmax()),:2]])
    if not keep:
        for ext in (".frd",".dat",".inp",".sta",".cvg",".12d",".eig"):
            if os.path.exists(name+ext): os.remove(name+ext)
    return res
