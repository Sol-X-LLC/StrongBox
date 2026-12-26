import re,sys,collections
exec(open(sys.argv[2]).read().split('hist=collections')[0].replace('sys.argv[1]','sys.argv[1]'))
hist=collections.defaultdict(float)
names={n for n,_ in seg}
for (n,l),v in seg.items():
    if re.search(r'(_P|_N|_P_M|_N_M)$',n) and not n.startswith('XTL'): k='SS'
    elif re.search(r'_D[PM]$',n): k='USB2'
    else: continue
    for a,b,w in v:
        mate=n.replace('_DP','_DM') if n.endswith('_DP') else n.replace('_DM','_DP') if n.endswith('_DM') else None
        if mate is None:
            mate=n[:-4]+('_N_M' if n.endswith('_P_M') else '_P_M') if n.endswith('_M') and n[-4] =='_' else n[:-2]+('_N' if n.endswith('_P') else '_P')
        L=abs(b-a)
        if L<1e-6: continue
        u=(b-a)/L;N=max(1,int(L/0.05))
        for i in range(N):
            x=a+u*(i+.5)*L/N;best=None
            for c,d,w2 in seg.get((mate,l),[]):
                v_=d-c;M=abs(v_)
                if M<1e-6 or abs((v_/M*u.conjugate()).imag)>0.05: continue
                q=((x-c)*v_.conjugate()).real/M**2
                if not 0<=q<=1: continue
                g=abs(x-(c+q*v_))-(w+w2)/2
                if best is None or g<best: best=g
            gap=round(best,2) if best is not None and best<0.3 else 'uncoupled'
            hist[(k,l,w,gap)]+=L/N
for k in ('SS','USB2'):
    tot=sum(v for q,v in hist.items() if q[0]==k)
    nom=sum(v for q,v in hist.items() if q[0]==k and ((q[1] in('F.Cu','B.Cu') and q[2]==0.14 and q[3]!='uncoupled' and abs(q[3]-.11)<=.011) or (q[1] in('In2.Cu','In5.Cu') and q[2]==0.11 and q[3]!='uncoupled' and abs(q[3]-.13)<=.011)))
    print(k,'conductor mm',round(tot),'at solved 90-ohm geometry',round(nom),f'({100*nom/tot:.0f}%)')
    by=collections.defaultdict(float)
    for q,v in hist.items():
        if q[0]==k: by[q[1:]]+=v
    for q,v in sorted(by.items(),key=lambda x:-x[1])[:14]: print('   ',q,round(v,1))
