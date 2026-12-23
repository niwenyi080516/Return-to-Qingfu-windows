import unreal as u,json,sys,time,traceback,gc
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
G=M/'CampusGeometry'
sys.path.insert(0,str(G))
from qf_instances import Campus
campus=Campus(G)
AL=u.EditorAssetLibrary
def save(data): (M/'full_import_progress.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
def import_one(src,dest,expect=None):
 existing=AL.list_assets(dest,recursive=True,include_folder=False) if AL.does_directory_exist(dest) else []
 def getnames(paths):
  reg=u.AssetRegistryHelpers.get_asset_registry()
  m={}
  for a in reg.get_assets_by_path(dest,recursive=True):
   if str(a.asset_class_path.asset_name)=='StaticMesh':m[str(a.asset_name)]=str(a.package_name)
  return m
 if existing:
  names=getnames(existing)
  if not (expect and set(names)==set(expect)):raise RuntimeError(f'Partial package {dest}: found {len(names)} first={list(names)[:6]}, expected {len(expect) if expect else None}; no overwrite')
  return names
 t=u.AssetImportTask()
 for k,val in dict(filename=str(src),destination_path=dest,automated=True,save=True,replace_existing=False).items():t.set_editor_property(k,val)
 u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
 names=getnames([])
 if expect and set(names)!=set(expect):raise RuntimeError(f'{src.name} mismatch {len(names)} vs {len(expect)}. Examples {list(names)[:6]}; missing {list(set(expect)-set(names))[:4]}')
 return names
def main():
 report={'source':campus.manifest['source_sha256'],'packs':{},'time':time.time()}
 for i in range(16):
  g=f'QF_P{i:02}';expected=[proto for proto,_ in campus.iter_pack(g)]
  dest='/Game/Qingfu/Full/Prototypes/'+g
  found=import_one(G/(g+'.glb'),dest,expected)
  report['packs'][g]={'count':len(found),'paths':found};save(report);u.log('QINGFU_FULL_PACK '+g+': '+str(len(found)))
  gc.collect();u.SystemLibrary.collect_garbage()
 t=import_one(M/'CampusData'/'QF_AuthoredTerrainCollision.glb','/Game/Qingfu/Full/Collision',['QF_AuthoredTerrainCollision'])
 report['terrain']=t;report['complete']=True;save(report)
try:main()
except Exception:(M/'full_import_error.txt').write_text(traceback.format_exc());raise
