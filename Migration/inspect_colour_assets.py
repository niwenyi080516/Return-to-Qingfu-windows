from pathlib import Path
import struct,json,collections,csv,sys,fractions
import numpy as np
M=Path(__file__).resolve().parent
def read_glb(f):
 d=f.read_bytes();n=struct.unpack_from('<I',d,12)[0];return json.loads(d[20:20+n]),memoryview(d)[28+n:]
def acc(doc,b,i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];c=a['componentType'];t={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[c];k={'VEC4':4,'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']];dtype=np.dtype(t);out=np.ndarray((a['count'],k),dtype=dtype,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dtype.itemsize*k),dtype.itemsize)).astype(float)
 if a.get('normalized') and c!=5126:out/=np.iinfo(dtype).max
 return out
def getmat(g,p):
 m=g['materials'][p.get('material',0)];return m,m.get('pbrMetallicRoughness',{})
if __name__=='__main__':
 cov={r['prototype']:r for r in csv.DictReader((M/'CoverageR2/prototypes.csv').open(encoding='utf-8-sig'))}
 cat={}
 for path in sorted((M/'CampusGeometry').glob('QF_P*.glb')):
  g,b=read_glb(path)
  for mesh in g['meshes']:
   n=mesh['name'];vc=[]
   for idx,pr in enumerate(mesh['primitives']):
    mat,par=getmat(g,pr);at=pr['attributes'];data={'material':mat['name'],'factor':par.get('baseColorFactor',[1,1,1,1]),'metal':par.get('metallicFactor',1),'rough':par.get('roughnessFactor',1),'has_base_tex':'baseColorTexture'in par,'vertex_color':'COLOR_0' in at,'uv':'TEXCOORD_0' in at}
    if 'COLOR_0' in at:
     c=acc(g,b,at['COLOR_0'])[:,:3];data.update(min=c.min(axis=0).round(5).tolist(),max=c.max(axis=0).round(5).tolist(),mean=c.mean(axis=0).round(5).tolist())
    vc.append(data)
   cat[n]={'provenance':cov[n]['source_evidence'],'group':cov[n]['exclusive_group'],'primitive':vc}
 (M/'original_surface_colours.json').write_text(json.dumps(cat,ensure_ascii=False),encoding='utf8')
 for i in [1803,1804,1805,1806,1807,2153,2154,2155]:print(i,cat[f'QF_M{i:04}']['primitive'])
 print('retained colour count',sum('retained'in a['group'] and any(pr['vertex_color']for pr in a['primitive']) for a in cat.values()),'all',sum(any(pr['vertex_color'] for pr in a['primitive']) for a in cat.values()))
