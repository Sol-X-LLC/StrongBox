"""2D quasi-TEM finite-difference Laplace solver on a graded tensor grid (um units).
Z0 = 1/(c0*sqrt(C*C_air)), eps_eff = C/C_air. Outer box grounded."""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.special import ellipk
EPS0=8.8541878128e-12; C0=299792458.0

def axis(bps, fine, coarse=60.0, g=1.18):
    """grid lines through every breakpoint; step = fine at breakpoints, growing geometrically"""
    bps=sorted(set(np.round(bps,4))); out=[bps[0]]
    for a,b in zip(bps[:-1],bps[1:]):
        L=b-a; half=[0.0]; s=fine
        while half[-1]<L/2: half.append(half[-1]+s); s=min(s*g,coarse)
        half=np.array(half)*(L/2)/half[-1]
        pts=np.concatenate([half, L-half[::-1][1:]])
        out+=list(a+pts[1:])
    return np.array(out)

def solve(x,y,diel,conds):
    """diel: list of (x0,x1,y0,y1,er), later overrides; conds: list of (x0,x1,y0,y1,V)"""
    nx,ny=len(x),len(y)
    xc=(x[1:]+x[:-1])/2; yc=(y[1:]+y[:-1])/2
    XC,YC=np.meshgrid(xc,yc,indexing='ij'); er=np.ones((nx-1,ny-1))
    for x0,x1,y0,y1,e in diel: er[(XC>x0)&(XC<x1)&(YC>y0)&(YC<y1)]=e
    dx=np.diff(x); dy=np.diff(y)
    def energy_matrix(er):
        idx=np.arange(nx*ny).reshape(nx,ny)
        # x-edges: conductance from the cells above and below
        gx=np.zeros((nx-1,ny)); gx[:,:-1]+=er*dy[None,:]/2; gx[:,1:]+=er*dy[None,:]/2; gx/=dx[:,None]
        gy=np.zeros((nx,ny-1)); gy[:-1,:]+=er*dx[:,None]/2; gy[1:,:]+=er*dx[:,None]/2; gy/=dy[None,:]
        i=np.concatenate([idx[:-1,:].ravel(),idx[:,:-1].ravel()])
        j=np.concatenate([idx[1:,:].ravel(),idx[:,1:].ravel()])
        g=np.concatenate([gx.ravel(),gy.ravel()])
        A=sparse.coo_matrix((np.concatenate([g,g,-g,-g]),(np.concatenate([i,j,i,j]),np.concatenate([i,j,j,i]))),shape=(nx*ny,)*2).tocsr()
        return A
    X,Y=np.meshgrid(x,y,indexing='ij')
    fixed=np.zeros((nx,ny),bool); V=np.zeros((nx,ny))
    fixed[0,:]=fixed[-1,:]=fixed[:,0]=fixed[:,-1]=True
    for x0,x1,y0,y1,v in conds:
        m=(X>=x0-1e-3)&(X<=x1+1e-3)&(Y>=y0-1e-3)&(Y<=y1+1e-3); fixed|=m; V[m]=v
    f=fixed.ravel(); u=V.ravel().copy(); free=np.where(~f)[0]; fx=np.where(f)[0]
    A=energy_matrix(er)
    u[free]=spsolve(A[free][:,free].tocsc(),-A[free][:,fx]@u[fx])
    return float(u@(A@u))*EPS0   # = sum C V^2  (F/m)

def line_params(x,y,diel,conds,ndrive):
    C=solve(x,y,diel,conds)/ndrive; Ca=solve(x,y,[],conds)/ndrive
    return 1/(C0*np.sqrt(C*Ca)), C/Ca

# ---- geometries. y=0 is the reference plane ----
def microstrip(w,h,t,er,s=None,mask=True,erm=3.5,tm=20.,tmc=15.,fine=2.0):
    W=max(2500.,8*h+2*w); top=h+1600
    if s is None: traces=[(-w/2,w/2,1.0)]
    else: traces=[(-s/2-w,-s/2,1.0),(s/2,s/2+w,-1.0)]
    xb=[-W,W]; yb=[0,h,h+t,top]
    diel=[(-W,W,0,h,er)]
    if mask:
        diel.append((-W,W,h,h+tm,erm)); yb+= [h+tm,h+t+tmc]
        for a,b,_ in traces:
            diel.append((a-tmc,b+tmc,h,h+t+tmc,erm)); xb+=[a-tmc,b+tmc]
    for a,b,_ in traces: xb+=[a,b]
    conds=[(a,b,h,h+t,v) for a,b,v in traces]
    return line_params(axis(xb,fine),axis(yb,fine),diel,conds,len(traces))

def stripline(w,h1,h2,t,er,s=None,fine=2.0):
    """h1 below trace, h2 = prepreg above trace bottom-to-plane minus nothing (plane at h1+t+h2)"""
    b=h1+t+h2; W=max(2000.,3*b+2*w)
    traces=[(-w/2,w/2,1.0)] if s is None else [(-s/2-w,-s/2,1.0),(s/2,s/2+w,-1.0)]
    xb=[-W,W]+[v for a,bb,_ in traces for v in (a,bb)]
    conds=[(a,bb,h1,h1+t,v) for a,bb,v in traces]
    return line_params(axis(xb,fine),axis([0,h1,h1+t,b],fine),[(-W,W,0,b,er)],conds,len(traces))

# ---- closed forms ----
def cohn_stripline(w,b,er):
    k=1/np.cosh(np.pi*w/(2*b)); kp=np.tanh(np.pi*w/(2*b))
    return 30*np.pi/np.sqrt(er)*ellipk(k*k)/ellipk(kp*kp)
def hammerstad(w,h,t,er):
    dw=(t/np.pi)*(1+np.log(2*h/t)) if w/h>=1/(2*np.pi) else (t/np.pi)*(1+np.log(4*np.pi*w/t))
    u=(w+dw)/h
    ee=(er+1)/2+(er-1)/2*(1+12/u)**-0.5 - (er-1)/4.6*(t/h)/np.sqrt(w/h)
    if u<=1: ee+= (er-1)/2*0.04*(1-u)**2; z=60/np.sqrt(ee)*np.log(8/u+u/4)
    else: z=120*np.pi/(np.sqrt(ee)*(u+1.393+0.667*np.log(u+1.444)))
    return z,ee
def ipc_ms(w,h,t,er): return 87/np.sqrt(er+1.41)*np.log(5.98*h/(0.8*w+t))
def ipc_ms_diff(z,s,h): return 2*z*(1-0.48*np.exp(-0.96*s/h))
def ipc_sl(w,b,t,er): return 60/np.sqrt(er)*np.log(1.9*b/(0.8*w+t))
def ipc_sl_diff(z,s,b): return 2*z*(1-0.347*np.exp(-2.9*s/b))
