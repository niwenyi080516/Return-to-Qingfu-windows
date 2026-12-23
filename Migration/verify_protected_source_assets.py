# -*- coding: utf-8 -*-
from pathlib import Path
import subprocess,hashlib,json
P=Path(__file__).resolve().parents[1];M=P/'Migration';tag='campus-blender-windows-v1'
groups=['Content/Qingfu/Characters/R2','Content/CampusData','Content/Qingfu/Maps/CampusDesktop_Blender_Final.umap','Content/Qingfu/Audio']
out={}
for q in groups:
 parts=subprocess.check_output(['git','ls-tree','-r','-z',tag,'--',q],cwd=P).split(b'\0'); rows=[]
 for l in parts:
  if not l:continue
  h,k=l.split(b'\t',1);mode,obj,oid=h.split();name=k.decode('utf8');b=(P/name).read_bytes();sha=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();assert sha==oid.decode(),name
  rows.append((name,len(b),sha))
 assert rows,q;out[q]={'files':len(rows),'byte_for_byte_against_tag':True,'index_sha256':hashlib.sha256(json.dumps(rows).encode()).hexdigest()}
(M/'physical-protected-asset-check.json').write_text(json.dumps({'compared_against':tag,'groups':out},indent=2),encoding='utf8');print([(k,v['files']) for k,v in out.items()])
