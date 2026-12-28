import json,sys,collections,glob
d=sys.argv[1]
print(open(d+'/version.txt').read().strip())
e=json.load(open(d+'/erc.json'))
v=[x for s in e['sheets'] for x in s['violations']]
print('ERC',len(v),dict(collections.Counter((x['severity'],x['type']) for x in v)))
for f in ('drc','drc_refill'):
    r=json.load(open(f'{d}/{f}.json'))
    for k in ('violations','unconnected_items','schematic_parity'):
        x=r.get(k,[]); print(f,k,len(x),dict(collections.Counter((i['severity'],i['type']) for i in x)))
    print(f,'ignored',[i.get('key') for i in r.get('ignored_checks',[])])
for f in ('skew.txt','vbus_r.txt','verify.txt'): print('--',f); print(open(f'{d}/{f}').read()[-2500:])
