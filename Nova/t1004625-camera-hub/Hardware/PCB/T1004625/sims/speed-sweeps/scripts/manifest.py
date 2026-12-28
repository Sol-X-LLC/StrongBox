import csv,hashlib,json,glob,os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
S='0a57eddfd9f8c9672a59fb7cb7ddda50e236f809'; B='Hardware/PCB/T1004625/sims/si/results/runs_json/'
SOLVER='openEMS v0.37.0 (974294b) CSXCAD 0.7.0 EndCriteria=1e-5 band 0.1-7.5GHz/149pt'
sc=sha('out/ckpt/fdtd_msl.py')+sha('out/ckpt/si_common.py')
def key(d): return hashlib.sha256((sc+json.dumps({k:d[k] for k in('w','gap','mode','res','mask')},sort_keys=True)+SOLVER).encode()).hexdigest()
rows=[]
def row(case,k,status,src,note,srcwall=''):
    rows.append(dict(case=case,key=k,status=status,source=src,note=note,source_run_wall_s=srcwall,wall_saved_s_measured=''))
masked={'as_routed_odd_L1_mask','lane_c_rec_odd_L1_mask','w032_g020_odd_L1_mask'}
bare={(0.32,0.17),(0.36,0.24),(0.28,0.17),(0.28,0.27),(0.32,0.2)}
for f in sorted(glob.glob('out/res/ck_runs/*.json')):
    d=json.load(open(f)); n=os.path.basename(f)[:-5]
    if n in masked: row(n,key(d),'REUSED',S+':'+B+n+'.json','used as L1 masked grid point',round(d['wall_s'],1))
    elif not d.get('mask') and (round(d['w'],2),round(d['gap'],2)) in bare and d['mode']=='odd' and d['level']=='L1':
        row(n,key(d),'REUSED',S+':'+B+n+'.json','bare value for measured mask factor',round(d['wall_s'],1))
for f in sorted(glob.glob('out/res/sigrid/*/out/*.json')+glob.glob('out/res/siconv/*/out/*.json')):
    d=json.load(open(f)); row(d['id'],key(d),'RERUN','this run','no prior result with this key')
for f in glob.glob('out/res/spot/*.json'):
    d=json.load(open(f)); row(d['id'],key(d),'RERUN','this run','deliberate reproduction check of checkpoint w0.28_g0.27_odd_L1 (-0.005% Z)')
th=sha('out/ckpt/thermal_fv.py')+sha('out/code/src/th_sweep.py')
for f in sorted(glob.glob('out/res/th/*/out/timing_*.json')):
    d=json.load(open(f)); row('thermal '+d['shard'],hashlib.sha256((th+d['shard']+'numpy2.5.5 scipy1.18.1 pyamg5.4.1 ccx2.20').encode()).hexdigest(),'RERUN','this run','new driver th_sweep.py, key differs from checkpoint study.py')
ng=sha('out/code/src/ng.py')
for f in sorted(glob.glob('out/res/ng/*/out/*.json')):
    d=json.load(open(f))
    if isinstance(d,dict) and 'kind' in d: row('ngspice '+d['id'],hashlib.sha256((ng+d['id']+'ngspice-39 reltol1e-4 abstol1e-10 vntol1e-6').encode()).hexdigest(),'RERUN','this run','no ngspice checkpoint exists')
w=csv.DictWriter(open('out/cache-manifest.csv','w',newline=''),rows[0].keys()); w.writeheader(); w.writerows(rows)
import collections; print(collections.Counter(r['status'] for r in rows))
