from pathlib import Path
import unreal as u,json,traceback,collections,gc,math
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
D=M/'UnderstoryR2'/'output';AL=u.EditorAssetLibrary;V=u.Vector;AS=u.get_editor_subsystem(u.EditorActorSubsystem);ES=u.get_editor_subsystem(u.UnrealEditorSubsystem);LE=u.get_editor_subsystem(u.LevelEditorSubsystem);MS=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);AT=u.AssetToolsHelpers.get_asset_tools();reg=u.AssetRegistryHelpers.get_asset_registry();lib=u.MaterialEditingLibrary
def mat():
 d='/Game/Qingfu/Blender/Plants'; n='M_PlantVertexAlbedo'
 if AL.does_asset_exist(d+'/'+n):return u.load_asset(d+'/'+n)
 AL.make_directory(d);m=AT.create_asset(n,d,u.Material,u.MaterialFactoryNew());m.set_editor_property('two_sided',True)
 vc=lib.create_material_expression(m,u.MaterialExpressionVertexColor,-250,-50);r=lib.create_material_expression(m,u.MaterialExpressionConstant,-250,110);r.set_editor_property('r',.86)
 lib.connect_material_property(vc,'RGB',u.MaterialProperty.MP_BASE_COLOR);lib.connect_material_property(r,'',u.MaterialProperty.MP_ROUGHNESS)
 lib.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES);lib.recompile_material(m);AL.save_loaded_asset(m,False);return m
def getmesh(f):
 folder='/Game/Qingfu/Blender/Plants/'+f.stem
 def get():return [a.get_asset() for a in reg.get_assets_by_path(folder,True) if str(a.asset_class_path.asset_name)=='StaticMesh']
 arr=get()
 if not arr:
  t=u.AssetImportTask()
  for k,v in dict(filename=str(f),destination_path=folder,automated=True,save=True,replace_existing=False).items():t.set_editor_property(k,v)
  AT.import_asset_tasks([t]);arr=get()
 if len(arr)!=1:raise ValueError((str(f),len(arr)))
 return arr[0]
def loaddcc(fs,mt,dist):
 lod=[]
 for f in fs:
  sm=getmesh(f); sm.modify();ns=sm.get_editor_property('nanite_settings')
  if ns.get_editor_property('enabled'):ns.set_editor_property('enabled',False);MS.set_nanite_settings(sm,ns,True)
  sm.set_material(0,mt);AL.save_loaded_asset(sm,True);lod.append(sm)
 sm=lod[0]
 for i in range(1,len(lod)):
  if MS.get_lod_count(sm)<=i:assert MS.set_lod_from_static_mesh(sm,i,lod[i],0,True)==i
  MS.set_lod_material_slot(sm,0,i,0)
 radius=sm.get_bounds().sphere_radius
 # Projected diameters based on actual object size and authored viewing distances; bounds may vary per instance.
 th=[1.]+[max(.0002,min(.85,radius/(100.*max(.1,d)))) for d in dist[:len(lod)-1]]
 for i in range(1,len(th)):th[i]=min(th[i],th[i-1]-.00001)
 assert MS.set_lod_screen_sizes(sm,th)
 assert MS.get_lod_count(sm)==len(lod);AL.save_loaded_asset(sm,True);return sm
def main():
 rows=json.loads((D/'aliases.json').read_text(encoding='utf8'))['aliases'];mt=mat();mods={}
 for r in rows:mods[r['original']]=loaddcc([D/f for f in r['lodFiles']],mt,r['renderGuideMeters'])
 src='/Game/Qingfu/Maps/CampusDesktop_BlenderArchitecture';out='/Game/Qingfu/Maps/CampusDesktop_BlenderBotany';assert not AL.does_asset_exist(out) and LE.load_level(src)
 actors=list(AS.get_all_level_actors());seen={}
 # 160 green triangles only: the two south-stair shrubs are not architectural stone (dual-source provenance check).
 import sys
 G=M/'CampusGeometry';sys.path.insert(0,str(G));from qf_instances import Campus
 source=Campus(G);k='QF_M1249';orig=next(source.placements(k));assert orig['node_id']==3696 and orig['source_instance']==-1
 aa=next(a for a in actors if a.get_actor_label()==k);cc=aa.get_component_by_class(u.StaticMeshComponent);aa.modify();cc.modify()
 mod=json.loads((M/'full_import_progress.json').read_text(encoding='utf8'))['packs']['QF_P08']['paths'][k]
 cc.set_static_mesh(u.load_asset(mod));aa.set_actor_transform(source.as_unreal_transform(orig),False,True);aa.set_actor_enable_collision(False);cc.set_collision_profile_name('NoCollision',True)
 assert cc.get_editor_property('static_mesh').get_name()==k
 for r in rows:
  name=r['original'];n=0
  for a in actors:
   if not a.get_actor_label().startswith(name+'_Cell_'):continue
   c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
   if c is None or c.get_editor_property('static_mesh').get_name()!=name:raise RuntimeError('Invalid original HISM '+name)
   old=c.get_instance_count();a.modify();c.modify();c.set_static_mesh(mods[name]);d=r['renderGuideMeters'][2]*100;c.set_cull_distances(round(.88*d),int(d));a.set_actor_enable_collision(False);c.set_collision_profile_name('NoCollision',True)
   if c.get_instance_count()!=old:raise RuntimeError('Placement lost')
   n+=old
  if n!=r['originalRows']:raise RuntimeError((name,n,r['originalRows']))
  seen[name]=n
 assert sum(seen.values())==57314 and u.EditorLoadingAndSavingUtils.save_map(ES.get_editor_world(),out)
 (M/'understory_native_result.json').write_text(json.dumps(dict(map=out,counts=seen),indent=2),encoding='utf8')
try:main()
except Exception:(M/'understory_native_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
