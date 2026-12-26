import json,sys,re,collections
d=json.load(open(sys.argv[1]))
# channel totals: add the connector-side and IC-side halves of AC-coupled TX lanes
ch=collections.defaultdict(lambda:[collections.defaultdict(float),collections.defaultdict(float),False,''])
for r in d['pairs']:
    name=r['pair'][:-4] if r['pair'].endswith('_P_M') else r['pair'][:-2] if r['pair'].endswith('_P') else r['pair'][:-3]+'_USB2'
    c=ch[name]; c[2]|=r['open']; c[3]=r['kind']
    for side,k in ((0,'p_mm'),(1,'n_mm')):
        for key,v in r[k].items():
            if v is None: continue
            pad=key.split('>')[0].split('.')[1]
            tag = pad[0] if r['kind']=='USB2' else 'x'      # A/B orientation for D+/D-
            c[side][tag]+=v
for kind,lim in (('SS',0.127),('USB2',0.635)):
    rows=[]
    for n,c in sorted(ch.items()):
        if c[3]!=kind: continue
        sk={t:abs(c[0][t]-c[1][t]) for t in c[0] if t in c[1]}
        rows.append((n,c[2],max(sk.values()) if sk else None,{t:(round(c[0][t],3),round(c[1][t],3)) for t in sk}))
    ok=[x for x in rows if not x[1]]
    print(kind,'channels',len(rows),'fully measured',len(ok),'over0.12',sum(x[2]>0.12 for x in ok),f'over{lim}',sum(x[2]>lim for x in ok),'worst',round(max([x[2] for x in ok],default=0),3))
    for x in rows:
        if x[1] or x[2]>0.12: print('  ',x[0],'OPEN' if x[1] else '',x[2] and round(x[2],3),x[3])
