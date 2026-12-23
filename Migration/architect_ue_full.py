# Original layout and physics are never edited; operate on separate derived scene.
import unreal as u, json, sys, gc, collections, traceback, time, re
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
D=M/'ArchitectureA'/'output';S='/Game/Qingfu/Maps/CampusDesktop_Blender';T='/Game/Qingfu/Maps/CampusDesktop_BlenderArchitecture'
sys.path.insert(0,str(M/'CampusGeometry'));from qf_instances import Campus
camp=Campus(M/'CampusGeometry');AL=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();reg=u.AssetRegistryHelpers.get_asset_registry();MS=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);LE=u.get_editor_subsystem(u.LevelEditorSubsystem);AS=u.get_editor_subsystem(u.EditorActorSubsystem);ES=u.get_editor_subsystem(u.UnrealEditorSubsystem);V=u.Vector
def getdir(folder):
 return {str(a.asset_name):str(a.package_name) for a in reg.get_assets_by_path(folder,recursive=True) if str(a.asset_class_path.asset_name)=='StaticMesh'}
def imp(file,tag,exp):
 file=Path(file);folder='/Game/Qingfu/Blender/Architecture/'+tag+'/'+file.stem
 found=getdir(folder)
 if not found:
  task=u.AssetImportTask()
  for k,val in dict(filename=str(file),destination_path=folder,automated=True,save=True,replace_existing=False).items():task.set_editor_property(k,val)
  AT.import_asset_tasks([task]);found=getdir(folder)
 if set(exp)!=set(found):raise RuntimeError(f'Wrong package {file.stem} expected {len(exp)} got {len(found)}: missing {list(set(exp)-set(found))[:5]} extra {list(set(found)-set(exp))[:5]}')
 return found
def save(): (M/'architecture_progress.json').write_text(json.dumps(report,indent=2),encoding='utf8')
report={'packs':{},'placed':{},'map':T,'completed':False}
def main():
 sections=['Shell','AdditionalRoof','Sculpt','Structure'];byId={};prepared={};seen=set()
 for sec in sections:
  both=[]
  for lod in (0,1):
   f=D/f'lod{lod}';rows=json.loads((f/('replacement-'+sec+'.json')).read_text(encoding='utf8'));both.append(rows)
   packs=collections.defaultdict(set)
   for r in rows:packs[r['pack']].add(r['asset'])
   for name,names in packs.items():
    byId.update(imp(f/name,'LOD'+str(lod),names));report['packs'][name]=len(names);save();gc.collect();u.SystemLibrary.collect_garbage()
  lod1={(r['sourcePrototype'],r['sourceNode'],r['sourceInstance']):r for r in both[1]}
  for r in both[0]:
   key=(r['sourcePrototype'],r['sourceNode'],r['sourceInstance']); assert key not in seen;seen.add(key)
   cr=list(camp.placements(key[0])); assert len(cr)==1 and (cr[0]['node_id'],cr[0]['source_instance'])==key[1:]
   if r['asset'] in prepared:continue
   f=lod1[key]
   for k in ('translation','rotation','scale'):assert max(abs(a-b) for a,b in zip(r[k],f[k]))<.1
   hi=u.load_asset(byId[r['asset']]);lo=u.load_asset(byId[f['asset']]);hi.modify()
   # Source LOD1 is a real Blender mesh, not a guessed automatic reduction.
   n=hi.get_editor_property('nanite_settings')
   if n.get_editor_property('enabled'):n.set_editor_property('enabled',False);MS.set_nanite_settings(hi,n,True)
   if MS.get_lod_count(hi)<2:
    if MS.set_lod_from_static_mesh(hi,1,lo,0,True)!=1:raise RuntimeError('LOD1: '+r['asset'])
   if not MS.set_lod_screen_sizes(hi,[1.,.08]):raise RuntimeError('LOD screen '+r['asset'])
   assert MS.get_lod_count(hi)==2
   AL.save_loaded_asset(hi,True);prepared[r['asset']]=byId[r['asset']]
  gc.collect();u.SystemLibrary.collect_garbage()
 if AL.does_asset_exist(T):raise RuntimeError('Refuse overwrite '+T)
 if not LE.load_level(S):raise RuntimeError('Missing '+S)
 actors={a.get_actor_label():a for a in AS.get_all_level_actors()}
 for sec in sections:
  rows=json.loads((D/'lod0'/('replacement-'+sec+'.json')).read_text(encoding='utf8'))
  for r in rows:
   a=actors[r['sourcePrototype']];a.modify();c=a.get_component_by_class(u.StaticMeshComponent);c.modify()
   if c.get_editor_property('static_mesh').get_name()!=r['sourcePrototype']:raise RuntimeError('Old drawable differs '+r['sourcePrototype'])
   new=u.load_asset(prepared[r['asset']]);t=u.Transform();t.translation=V(*r['translation']);t.rotation=u.Quat(*r['rotation']);t.scale3d=V(*r['scale'])
   c.set_static_mesh(new);a.set_actor_transform(t,False,True);a.set_actor_enable_collision(False);c.set_collision_profile_name('NoCollision',True)
   if c.get_editor_property('static_mesh')!=new or a.get_actor_location().distance(t.translation)>.2:raise RuntimeError('Native transform check '+r['asset'])
  report['placed'][sec]=len(rows);save()
 assert sum(report['placed'].values())==1144 and len(prepared)==907
 if not u.EditorLoadingAndSavingUtils.save_map(ES.get_editor_world(),T):raise RuntimeError('Save failed')
 report['completed']=True;report['blender_meshes']=len(prepared);save()
try:main()
except Exception:(M/'architecture_ue_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
