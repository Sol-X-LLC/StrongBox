#!/usr/bin/env python3
"""Linear-static 3D Timoshenko beam-frame FEA of the 12-member StrongBox tube frame under 40 g.
Beam centreline model: joints are rigid points; joint stress concentration, local wall deformation,
welds, contact/lift-off and plasticity are NOT captured. Usage: python frame_fea.py [outdir]"""
import csv,json,sys,itertools
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
OUT=sys.argv[1] if len(sys.argv)>1 else '.'
E,NU,RHO,FY=193e9,0.29,7900.0,215e6; G=E/(2*(1+NU)); KAPPA=0.44; G0=9.81; ACC=40*G0
def section(b,t):
    bi=b-2*t; A=b*b-bi*bi; I=(b**4-bi**4)/12; J=t*(b-t)**3
    return dict(b=b,t=t,A=A,I=I,J=J,Zp=(b**3-bi**3)/4,Am=(b-t)**2)
def kelem(p0,p1,s):
    d=p1-p0; L=np.linalg.norm(d); x=d/L; ref=np.array([0,0,1.]) if abs(x[2])<0.9 else np.array([0,1.,0])
    y=np.cross(ref,x); y/=np.linalg.norm(y); z=np.cross(x,y); R=np.vstack([x,y,z]); T=np.zeros((12,12))
    for i in range(4): T[3*i:3*i+3,3*i:3*i+3]=R
    k=np.zeros((12,12))
    def add(idx,m): k[np.ix_(idx,idx)]+=m
    pm=np.array([[1,-1],[-1,1]])
    add([0,6],E*s['A']/L*pm); add([3,9],G*s['J']/L*pm)
    phi=12*E*s['I']/(KAPPA*G*s['A']*L*L); c=E*s['I']/((1+phi)*L**3)
    m=c*np.array([[12,6*L,-12,6*L],[6*L,(4+phi)*L*L,-6*L,(2-phi)*L*L],[-12,-6*L,12,-6*L],[6*L,(2-phi)*L*L,-6*L,(4+phi)*L*L]])
    add([1,5,7,11],m)
    S=np.diag([1,-1,1,-1]); add([2,4,8,10],S@m@S)
    return k,T,L
def eq_load(T,L,w_global):
    w=T[:3,:3]@w_global; f=np.zeros(12)
    f[[0,6]]=w[0]*L/2; f[[1,7]]=w[1]*L/2; f[[2,8]]=w[2]*L/2
    f[5]=w[1]*L*L/12; f[11]=-f[5]; f[4]=-w[2]*L*L/12; f[10]=-f[4]
    return f
def solve(nodes,elems,s,fixed,w=None,point=None):
    n=len(nodes)*6; R=[];C=[];V=[]; F=np.zeros(n); data=[]
    for i,j in elems:
        k,T,L=kelem(nodes[i],nodes[j],s); kg=T.T@k@T; dof=np.r_[6*i:6*i+6,6*j:6*j+6]
        R+=list(np.repeat(dof,12)); C+=list(np.tile(dof,12)); V+=list(kg.ravel())
        fl=eq_load(T,L,w) if w is not None else np.zeros(12); F[dof]+=T.T@fl; data.append((k,T,dof,fl))
    for d,v in (point or {}).items(): F[d]+=v
    K=sp.csr_matrix((V,(R,C)),shape=(n,n)); free=np.setdiff1d(np.arange(n),sorted(fixed)); u=np.zeros(n)
    u[free]=spsolve(K[free][:,free].tocsc(),F[free])
    react=K@u-F
    return u,react,F,data
def stresses(data,u,s):
    smax=0; vm=0; Nmin=0
    for k,T,dof,fl in data:
        q=k@(T@u[dof])-fl
        for o in (0,6):
            N,Mx,My,Mz=q[o],q[o+3],q[o+4],q[o+5]
            sig=abs(N)/s['A']+(abs(My)+abs(Mz))*(s['b']/2)/s['I']; tau=abs(Mx)/(2*s['Am']*s['t'])
            smax=max(smax,sig); vm=max(vm,np.hypot(sig,3**0.5*tau))
    return smax,vm
def validate():
    s=section(0.1,0.00635); L=1.0; P=1000.0; out=[]
    for n in (1,2,4,8):
        nodes=np.array([[L*i/n,0,0] for i in range(n+1)]); el=[(i,i+1) for i in range(n)]; fix=range(6)
        u,*_=solve(nodes,el,s,set(fix),point={6*n+2:P}); ex=P*L**3/(3*E*s['I'])+P*L/(KAPPA*G*s['A'])
        out.append(('cantilever_tip',n,u[6*n+2],ex))
        u,*_=solve(nodes,el,s,set(fix),w=np.array([0,0,P])); ex=P*L**4/(8*E*s['I'])+P*L*L/(2*KAPPA*G*s['A'])
        out.append(('cantilever_uniform',n,u[6*n+2],ex))
        u,*_=solve(nodes,el,s,set(fix),point={6*n:P}); out.append(('axial',n,u[6*n],P*L/(E*s['A'])))
    res=[dict(case=c,n=n,fea=float(a),analytic=float(b),rel_err=float(abs(a/b-1))) for c,n,a,b in out]
    assert max(r['rel_err'] for r in res)<1e-8
    return res
def frame(L,b,n):
    a=(np.broadcast_to(np.asarray(L,float),(3,))-b)/2; nodes=[]; idx={}; elems=[]
    def node(p):
        key=tuple(np.round(p,9))
        if key not in idx: idx[key]=len(nodes); nodes.append(np.array(p,float))
        return idx[key]
    for ax in range(3):
        o=[i for i in range(3) if i!=ax]
        for s0,s1 in itertools.product((-1,1),repeat=2):
            p=np.zeros(3); p[o[0]]=s0*a[o[0]]; p[o[1]]=s1*a[o[1]]; chain=[]
            for i in range(n+1):
                q=p.copy(); q[ax]=-a[ax]+2*a[ax]*i/n; chain.append(node(q))
            elems+=list(zip(chain[:-1],chain[1:]))
    return np.array(nodes),elems,a
def supports(nodes,a,direction,kind):
    a=np.broadcast_to(a,(3,)); on=lambda p: np.allclose(np.abs(p),a)
    corners=[i for i,p in enumerate(nodes) if on(p)]
    if direction=='diag' and kind=='corner':
        c=[i for i in corners if np.allclose(nodes[i],a)][0]; return set(range(6*c,6*c+6))
    ax={'+X':0,'+Y':1,'+Z':2,'diag':0}[direction]
    fc=[i for i in corners if nodes[i][ax]>0]; fix={6*i+k for i in fc for k in range(3)}
    if kind=='face': fix|={6*i+ax for i,p in enumerate(nodes) if abs(p[ax]-a[ax])<1e-9}
    return fix
def run(L,b,t,M,direction,kind,n=8):
    s=section(b,t); nodes,elems,a=frame(L,b,n)
    d=np.array({'+X':[1,0,0],'+Y':[0,1,0],'+Z':[0,0,1],'diag':[1,1,1]}[direction],float); d/=np.linalg.norm(d)
    mu=M/(8*a.sum())   # total mass smeared along centrelines (self-weight + payload)
    fix=supports(nodes,a,direction,kind)
    u,R,F,data=solve(nodes,elems,s,fix,w=mu*ACC*d)
    rn={}
    for i in fix:
        if i%6<3: rn.setdefault(i//6,np.zeros(3))[i%6]=R[i]
    tot=sum(rn.values())
    assert np.linalg.norm(tot+M*ACC*d)<1e-6*M*ACC, 'reaction balance'
    smax,vm=stresses(data,u,s)
    return dict(envelope_mm='x'.join(f'{v*1e3:g}' for v in np.broadcast_to(L,(3,))),section_mm=b*1e3,wall_mm=t*1e3,total_mass_kg=M,direction=direction,support=kind,
        total_load_kN=M*ACC/1e3,max_reaction_kN=max(np.linalg.norm(v) for v in rn.values())/1e3,n_support_nodes=len(rn),
        max_defl_mm=float(np.linalg.norm(u.reshape(-1,6)[:,:3],axis=1).max()*1e3),max_fibre_MPa=smax/1e6,max_vm_MPa=vm/1e6,util_215=vm/FY)
if __name__=='__main__':
    json.dump(validate(),open(f'{OUT}/validation.json','w'),indent=1)
    conv=[dict(n=n,**run(.3405,.1016,.003175,50,d,k,n)) for d,k in (('+Z','corner'),('diag','corner'),('+X','face')) for n in (1,2,4,8,16,32)]
    json.dump(conv,open(f'{OUT}/convergence.json','w'),indent=1)
    rows=[]
    for L,b,t,M in itertools.product((.3048,.3405,(.5048,.5048,.6096)),(.100,.1016),(.003175,.004775,.00635),(13.9,27,50)):
        for d in ('+X','+Y','+Z','diag'):
            for k in ('face','corner'):
                r=run(L,b,t,M,d,k); l=np.broadcast_to(L,(3,)); fm=section(b,t)['A']*RHO*4*(l[2]+l[0]-2*b+l[1]-2*b)
                r['frame_mass_kg']=round(float(fm),2)
                r['mass_case_below_frame_mass']=bool(M<fm)
                rows.append(r)
    with open(f'{OUT}/static_40g.csv','w') as f:
        w=csv.DictWriter(f,rows[0].keys()); w.writeheader(); w.writerows(rows)
    print('validation max rel err',max(r['rel_err'] for r in validate()))
    for c in conv: print(c['direction'],c['support'],c['n'],round(c['max_defl_mm'],6),round(c['max_vm_MPa'],4))
    for d in ('+X','+Z','diag'):
      for k in ('face','corner'):
        r=[r for r in rows if r['envelope_mm']=='340.5x340.5x340.5' and r['section_mm']==101.6 and r['total_mass_kg']==50 and r['direction']==d and r['support']==k]
        for x in r: print(d,k,x['wall_mm'],{q:round(x[q],4) for q in ('max_reaction_kN','max_defl_mm','max_vm_MPa','util_215')})
    w=max(rows,key=lambda r:r['util_215']); print('worst',w)
