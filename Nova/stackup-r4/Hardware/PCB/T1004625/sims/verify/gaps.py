import re,sys,collections,math
t=open(sys.argv[1]).read()
nets=dict(re.findall(r'\n\t\(net (\d+) "([^"]*)"\)',t))
seg=collections.defaultdict(list)
for m in re.finditer(r'\n\t\(segment\b(.*?)\n\t\)',t,re.S):
    b=m[1]
    s=re.search(r'\(start ([-\d.]+) ([-\d.]+)',b);e=re.search(r'\(end ([-\d.]+) ([-\d.]+)',b)
    l=re.search(r'\(layer "([^"]+)"',b)[1];w=float(re.search(r'\(width ([\d.]+)',b)[1])
    n=re.search(r'\(net (?:(\d+)|"([^"]*)")',b);n=n[2] if n[2] is not None else nets[n[1]]
    seg[(n,l)].append((complex(float(s[1]),float(s[2])),complex(float(e[1]),float(e[2])),w))
def pairs():
    names={n for n,_ in seg}
    for n in names:
        for a,b in (('_P','_N'),('_DP','_DM')):
            if n.endswith(a) and n[:-len(a)]+b in names: yield n,n[:-len(a)]+b
hist=collections.defaultdict(float);tot=collections.defaultdict(float)
for p,n in pairs():
    for l in ('F.Cu','In2.Cu','In5.Cu','B.Cu'):
        for a,b,w in seg.get((p,l),[]):
            L=abs(b-a)
            if L<1e-6: continue
            u=(b-a)/L;N=max(1,int(L/0.05))
            for i in range(N):
                x=a+u*(i+.5)*L/N;best=None
                for c,d,w2 in seg.get((n,l),[]):
                    v=d-c;M=abs(v)
                    if M<1e-6 or abs((v/M*u.conjugate()).imag)>0.05: continue
                    k=((x-c)*v.conjugate()).real/M**2
                    if not 0<=k<=1: continue
                    g=abs(x-(c+k*v))-(w+w2)/2
                    if best is None or g<best: best=g
                tot[l]+=L/N
                if best is not None and best<0.5: hist[(l,w,round(best,2))]+=L/N
for l in tot:
    rows=sorted(((v,k) for k,v in hist.items() if k[0]==l),reverse=True)[:5]
    print(l,'P-conductor length mm',round(tot[l],1),'coupled mm',round(sum(v for k,v in hist.items() if k[0]==l),1),[(k[1],k[2],round(v,1)) for v,k in rows])
