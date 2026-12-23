from pathlib import Path
import json,re,collections,csv,hashlib
from inspect_colour_assets import read_glb,acc
import numpy as np
M=Path(__file__).resolve().parent
audit=json.loads((M/'prop_shader_native_audit.json').read_text(encoding='utf8'))
original=json.loads((M/'original_surface_colours.json').read_text(encoding='utf8'))
def norm(s):return re.sub('[^a-z0-9]','',s.lower())
def name(p):return p.split('.')[-1]
def classify(s,mt,rough):
 s=s.lower()
 for fam,words in [
 ('Glass',['glass','glazing','glazedpane','windowpane','transom','玻璃']),
 ('Opal',['lamp_opal','opal','lampdiffuser']),
 ('Wood',['oiled_ash','bench_oiled','wood','timber','bamboo','hardwood']),
 ('Bin',['recyclingbin','litterbin','dustbin']),
 ('Iron',['cast_iron','fluted_post','castiron','manhole','stageseatframe']),
 ('Alloy',['galvan','fasteners','stainless','alumin','alloy','steel','brass','brushed','metalroof','metaljoint']),
 ('Coating',['powder','enamel','handrail','coated','painted','metal','fence','bollard','frame','pole']),
 ('Brick',['brick','masonry','mortar','facade','outerwall','pilaster','sandstone','cladding','coping']),
 ('Asphalt',['asphalt','bitumen']),
 ('Rubber',['epdm','rubber','runoff','sportsurface']),
 ('Turf',['turf','pitch','fieldgrass']),
 ('Paver',['paving','paver','pavement','sidewalk','cobble','kerb','curb']),
 ('Mineral',['concrete','mineral','foundation','granite','aggregate','plaster','stone','stucco','pavers','cement','walkway']),
 ('Bark',['bark','bole','tree_trunk']),
 ('Plants',['petal','leaf','shrub','meadow','grass','flower','roses','hedge']),
 ('Graphic',['letter','label','printed','sign','marking','notice','symbol','plaque','typography']),
 ('Roof',['roof','tile','gutter','corrugated'])]:
  if any(w in s for w in words): return fam
 if mt>.69:return 'Alloy'
 return 'Source'
# Ranges apply only to scalar factors; existing detailed corrugated, glass, etc. roughness masks are preserved.
target={'Glass':(.10,.32,0.),'Opal':(.32,.57,0.),'Wood':(.46,.69,.08),'Iron':(.41,.65,.065),'Coating':(.39,.67,.07),'Alloy':(.22,.58,.055),'Bin':(.48,.71,.055),'Brick':(.76,.94,.095),'Asphalt':(.78,.95,.095),'Rubber':(.69,.93,.08),'Turf':(.72,.94,.06),'Paver':(.67,.92,.085),'Mineral':(.68,.94,.09),'Bark':(.74,.98,.09),'Plants':(.56,.87,.025),'Graphic':(.41,.79,.02),'Roof':(.38,.76,.075),'Source':(0.,1.,0.)}
glbcache={};plans={};variants={};issues=[];stats=collections.Counter()
for meshpath,entry in audit['meshes'].items():
 path=Path(entry['source']);nm=name(meshpath)
 if not path.is_file() or path.suffix.lower()!='.glb':stats['native specialty kept']+=1;continue
 if path not in glbcache:
  gd,b=read_glb(path); mm={v['name']:v for v in gd['meshes']};glbcache[path]=(gd,b,mm)
 g,b,meshes=glbcache[path];mesh=meshes.get(nm) or (next(iter(meshes.values())) if len(meshes)==1 else None)
 if not mesh:issues.append(('name',nm,path.name)); continue
 prim={}
 for x in mesh['primitives']:
  s=g['materials'][x['material']];pr=s.get('pbrMetallicRoughness',{}); col=x['attributes'].get('COLOR_0')
  varied=False
  if col is not None:
   colors=acc(g,b,col)[:,:3];varied=(np.min(colors)<.96)
  images=[]
  for e in [s.get('normalTexture'),pr.get('baseColorTexture'),pr.get('metallicRoughnessTexture')]:
   if e:
    tex=g['textures'][e['index']];im=g['images'][tex.get('source',0)];images.append(im.get('name',''))
  prim[norm(s['name'])]=(s,pr,varied,'TEXCOORD_0' in x['attributes'],images)
 rows=[];srcname=original[nm]['provenance'].split('|')[1].strip() if nm in original and '|' in original[nm]['provenance'] else ''
 for ix,(slot,mp) in enumerate(entry['slots']):
  if not mp or not audit['materials'].get(mp,{}).get('base','').startswith('/InterchangeAssets/gltf/'):continue
  v=prim.get(norm(slot)) or prim.get(norm(name(mp)))
  if not v and len(prim)==1:v=next(iter(prim.values()))
  if not v:
   # UE can append a numbered material name to a collision in the original bundle.
   matches=[v for k,v in prim.items() if norm(slot).startswith(k) and len(norm(slot))-len(k)<=2]
   if len(matches)==1:v=matches[0]
  if not v:issues.append(('slot',nm,ix,slot));continue
  s,pr,col,uv,images=v;me=pr.get('metallicFactor',1.0);ro=pr.get('roughnessFactor',1.0);bt='baseColorTexture' in pr;nr='normalTexture' in s;mr='metallicRoughnessTexture' in pr
  inf=classify(' '.join([s['name'],srcname,nm,*images]),me,ro)
  lo,hi,detail=target[inf]
  # Real normal or packed rough textures are retained at their authored amplitude to avoid existing microstructure twice.
  rr=ro if mr else min(max(ro,lo),hi)
  mtl=me
  if not mr and inf in ['Wood','Glass','Opal','Asphalt','Rubber','Turf','Mineral','Brick','Paver','Bark','Plants']:mtl=0.
  if not mr and inf in ['Coating','Bin']:mtl=min(me,.08)
  if inf in ['Iron','Alloy'] and (s['name'].lower().endswith('gold') or 'fasteners' in srcname.lower()):mtl=max(.68,me)
  # Layer subtle extra roughness response on otherwise untextured solids. Do not add cost on existing RM/detail maps.
  if mr:detail=0.
  if not col and abs(rr-ro)<.011 and abs(mtl-me)<.011 and detail==0:continue
  if col and bt: stats['textured-vertex original sampling retained']+=1
  k=(mp,bool(col),inf,round(rr,4),round(mtl,4),round(detail,3),bool(bt),bool(uv),bool(nr));h=hashlib.sha1(repr(k).encode()).hexdigest()[:13]
  variants[h]=dict(original=mp,vertex=bool(col),family=inf,rough=rr,metal=mtl,detail=detail,baseTexture=bt,uv=uv,normal=nr,originalRough=ro,originalMetal=me)
  rows.append((ix,h));stats['vertex-slots' if col else 'physical response slots']+=1
 if rows:plans[meshpath]=rows
out={'meshes':plans,'variants':variants,'stats':stats,'cases_skipped':issues,'audited_visible_asset_types':len(audit['meshes']),'source_glbs':len(glbcache)}
(M/'world_finishes_plan.json').write_text(json.dumps(out,separators=(',',':'),ensure_ascii=False),encoding='utf8')
print('planned meshes',len(plans),'variants',len(variants),'audited GLBs',len(glbcache),'stats',dict(stats),'unresolved',len(issues),issues[:6]);print('families',dict(collections.Counter(i['family'] for i in variants.values())));print('textured VC',sum(i['baseTexture'] and i['vertex'] for i in variants.values()))
