from pathlib import Path
import numpy as np, json, struct
base=Path(__file__).resolve().parent/'CampusData'
src=json.loads((base/'terrainMesh.json').read_text(encoding='utf-8'))
v=np.array(src['positions'],dtype='<f4').reshape(-1,3);i=np.array(src['indices'],dtype='<u4').reshape(-1,3)
# Retain original +Y up and winding; the same glTF importer as the axis calibration converts coordinates.
n=np.zeros_like(v); cross=np.cross(v[i[:,1]]-v[i[:,0]],v[i[:,2]]-v[i[:,0]])
for k in range(3):np.add.at(n,i[:,k],cross)
nn=np.linalg.norm(n,axis=1); n[nn>0]/=nn[nn>0,None];n[nn<=0,1]=1
blob=bytearray();views=[]
for a,target in ((v,34962),(n,34962),(i,34963)):
 b=a.tobytes();views.append({'buffer':0,'byteOffset':len(blob),'byteLength':len(b),'target':target});blob.extend(b)
j={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'QF_AuthoredTerrainCollision'}],'meshes':[{'name':'QF_AuthoredTerrainCollision','primitives':[{'attributes':{'POSITION':0,'NORMAL':1},'indices':2,'mode':4}]}],'buffers':[{'byteLength':len(blob)}],'bufferViews':views,'accessors':[{'bufferView':0,'componentType':5126,'count':len(v),'type':'VEC3','min':v.min(0).tolist(),'max':v.max(0).tolist()},{'bufferView':1,'componentType':5126,'count':len(v),'type':'VEC3'},{'bufferView':2,'componentType':5125,'count':i.size,'type':'SCALAR'}]}
b=json.dumps(j,separators=(',',':')).encode();b+=b' '*(-len(b)%4);dest=base/'QF_AuthoredTerrainCollision.glb'
with dest.open('wb') as f:
 f.write(struct.pack('<III',0x46546c67,2,28+len(b)+len(blob)));f.write(struct.pack('<II',len(b),0x4e4f534a));f.write(b);f.write(struct.pack('<II',len(blob),0x004e4942));f.write(blob)
print(json.dumps({'vertices':len(v),'triangles':len(i),'bytes':dest.stat().st_size,'upward':int((cross[:,1]>0).sum()),'down':int((cross[:,1]<0).sum())}))
