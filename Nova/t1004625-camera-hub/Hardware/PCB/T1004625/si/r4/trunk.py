"""D+ trunk dive (2 through vias, barrel 1.113 mm each) on the first clear long segment of the common hub trunk"""
import sys, math, json; sys.path.insert(0,'work'); import rlib, dive
NM=1e6

def find(R,B,net,to):
    segs=[t for t in R.r['tracks'] if t[1]==net and t[0] in to]
    segs=[t for t in segs if math.hypot(t[4]-t[2],t[5]-t[3])>1.6*NM and 12*NM<min(t[2],t[4]) and max(t[2],t[4])<141.5*NM]
    segs.sort(key=lambda t:-math.hypot(t[4]-t[2],t[5]-t[3]))
    for t in segs:
        layer=t[0];p0=(t[2]/NM,t[3]/NM);p1=(t[4]/NM,t[5]/NM);w=t[6]/NM
        L=math.dist(p0,p1);ux,uy=(p1[0]-p0[0])/L,(p1[1]-p0[1])/L;nx,ny=-uy,ux
        def at(s,o): return (round(p0[0]+ux*s+nx*o,4),round(p0[1]+uy*s+ny*o,4))
        for o in (0,0.12,-0.12,0.14,-0.14,0.16,-0.16,0.2,-0.2,0.25,-0.25,0.3,-0.3):
            s=0.25
            while s<L-1.05-2*abs(o):
                j=abs(o); a,b=at(s+j,o),at(s+j+0.8,o); q0,q1=at(s,0),at(s+2*j+0.8,0)
                loc=dive.local(B,*a,2.5)
                f=[(layer,*p0,*q0,w)]+([(layer,*q0,*a,w),(layer,*b,*q1,w)] if j else [])+[(layer,*q1,*p1,w)]
                if dive.clean(loc,net,[],[a,b]) and dive.clean(loc,net,[(to[layer],*a,*b,w)]+f[1:-1],[]):
                    return dict(track=t,f=f,dive=(to[layer],a,b,w),vias=[a,b],added=round(2*j*(math.sqrt(2)-1),3))
                s+=0.2
    return None

def bump(R,B,net,j=0.12):
    """length-only 45-degree bulge of offset j on a clean trunk spot: adds 2j(sqrt2-1) mm"""
    segs=[t for t in R.r['tracks'] if t[1]==net and t[0] in ('In2.Cu','B.Cu') and math.hypot(t[4]-t[2],t[5]-t[3])>4*NM]
    segs.sort(key=lambda t:-math.hypot(t[4]-t[2],t[5]-t[3]))
    for t in segs:
        layer=t[0];p0=(t[2]/NM,t[3]/NM);p1=(t[4]/NM,t[5]/NM);w=t[6]/NM
        L=math.dist(p0,p1);ux,uy=(p1[0]-p0[0])/L,(p1[1]-p0[1])/L;nx,ny=-uy,ux
        def at(s,o): return (round(p0[0]+ux*s+nx*o,4),round(p0[1]+uy*s+ny*o,4))
        for o in (j,-j):
            s=0.5
            while s<L-2.0:
                pts=[p0,at(s,0),at(s+j,o),at(s+j+0.6,o),at(s+2*j+0.6,0),p1]
                f=[(layer,*a,*b,w) for a,b in zip(pts,pts[1:])]
                if dive.clean(dive.local(B,*pts[2],2.5),net,f[1:-1],[]): return dict(track=t,f=f)
                s+=0.3
    return None
