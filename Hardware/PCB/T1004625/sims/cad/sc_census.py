#!/usr/bin/env python3
"""CAD census: per-ref STEP/STL count, .sc params/extrudes, embedded STEP blob extraction.
Usage (from repo root): python -I sc_census.py <outdir> [ref ...]"""
import io,json,re,subprocess,sys,zipfile,hashlib
out=sys.argv[1]; refs=sys.argv[2:]
git=lambda *a: subprocess.run(['git',*a],capture_output=True,check=True).stdout
if not refs: refs=git('for-each-ref','--format=%(refname)','refs/heads','refs/remotes').decode().split()
res={'refs':{}, 'sc':{}}
for r in refs:
    files=git('ls-tree','-r','--name-only',r).decode().splitlines()
    res['refs'][r]={'commit':git('rev-parse',r).decode().strip(),
      'step_stl_iges':[f for f in files if re.search(r'\.(step|stp|stl|iges|igs)$',f,re.I)],
      'sc':[f for f in files if f.endswith('.sc')]}
    for f in res['refs'][r]['sc']:
        data=git('show',f'{r}:{f}'); h=hashlib.sha256(data).hexdigest()[:16]
        if h in res['sc']: res['sc'][h]['seen_at'].append(f'{r}:{f}'); continue
        z=zipfile.ZipFile(io.BytesIO(data)); d=json.loads(z.read('document.json'))
        e={'seen_at':[f'{r}:{f}'],'name':d['name'],'units':d['units'],'format':d['format'],
           'params':{p['name']:p['expr'] for p in d.get('params',[])},
           'extrudes':[{'name':x['name'],'op':x['operation'],'distance':x['extent'].get('distance'),'bodies':x.get('body_names')} for x in d['features'] if x['type']=='extrude'],
           'embedded':[]}
        for n in z.namelist():
            if n.lower().endswith(('.step','.stp')):
                blob=z.read(n); fn='embedded_thruster_part_NOT_FRAME.step'; open(f'{out}/{fn}','wb').write(blob)
                e['embedded'].append({'member':n,'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),'saved_as':fn,
                  'header':blob[:600].decode('latin1')})
        res['sc'][h]=e
json.dump(res,open(f'{out}/census.json','w'),indent=1)
for r,v in res['refs'].items(): print(r,v['commit'][:8],'step/stl:',len(v['step_stl_iges']),'sc:',len(v['sc']))
for h,v in res['sc'].items(): print(h,v['name'],v['units'],v['seen_at'][0],'embedded',[(x['bytes']) for x in v['embedded']])
