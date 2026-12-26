"""Decode SolidCraft cache/preview.bin (SCMESH02) and report per-body bbox + mesh volume.
Layout inferred from the file (undocumented): 32-byte header (magic, u64 nPosValues, u64 nIdx,
u64 nNormalValues), float64 positions, uint32 indices, float64 normals; checked by exact record length. Usage: sc_mesh.py file.sc out.json"""
import zipfile,json,struct,sys
import numpy as np
z=zipfile.ZipFile(sys.argv[1]); meta=json.loads(z.read('cache/preview.json')); blob=z.read('cache/preview.bin')
out=[]
for m in meta['meshes']:
    b=blob[m['offset']:m['offset']+m['length']]
    assert b[:8]==b'SCMESH02'
    npos,nidx,nnrm=struct.unpack('<3Q',b[8:32])
    assert len(b)==32+8*npos+4*nidx+8*nnrm
    pos=np.frombuffer(b,'<f8',npos,32).reshape(-1,3); idx=np.frombuffer(b,'<u4',nidx,32+8*npos)
    assert idx.max()==len(pos)-1
    r={'body':m['name'],'nverts':len(pos),'bytes':len(b),'bbox_min':pos.min(0).round(3).tolist(),'bbox_max':pos.max(0).round(3).tolist()}
    T=pos[idx.reshape(-1,3)]
    r['volume_mm3']=float(np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2])).sum()/6)
    out.append(r)
allmin=np.min([r['bbox_min'] for r in out],0); allmax=np.max([r['bbox_max'] for r in out],0)
json.dump({'bodies':out,'bbox_min':allmin.tolist(),'bbox_max':allmax.tolist(),'sum_volume_mm3':sum(r.get('volume_mm3',0) for r in out)},open(sys.argv[2],'w'),indent=1)
for r in out: print(r['body'],r['nverts'],r['bytes'],[round(b-a,2) for a,b in zip(r['bbox_min'],r['bbox_max'])],r['bbox_min'],round(r.get('volume_mm3',0)))
print('ALL',allmin,allmax,allmax-allmin,sum(r.get('volume_mm3',0) for r in out))
if 'Body20' in {r['body'] for r in out}:   # StrongBoxDesign.sc: the 12 outer frame members
    names=['Body1','Body1 (2)','Body1 (3)','Body1 (4)','Body5','Body6','Body7','Body7 (2)','Body9','Body11 (2)','Body20','Body21']
    V=sum(r['volume_mm3'] for r in out if r['body'] in names)
    d=json.load(open(sys.argv[2])); d.update(outer12_volume_mm3=V,outer12_mass_kg_304L_7900=V*7900e-9,
        all_bodies_mass_kg_upper_bound=d['sum_volume_mm3']*7900e-9,note='all-body sum double counts overlapping bodies (e.g. Body7/Body11)')
    json.dump(d,open(sys.argv[2],'w'),indent=1); print('outer12 kg',V*7900e-9,'all',d['sum_volume_mm3']*7900e-9)
