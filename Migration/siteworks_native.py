from pathlib import Path
import unreal as u,json,sys,traceback,collections,math,struct,importlib.util
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration';F=M/'SiteworksR1';V=u.Vector;AS=u.get_editor_subsystem(u.EditorActorSubsystem);ES=u.get_editor_subsystem(u.UnrealEditorSubsystem);LE=u.get_editor_subsystem(u.LevelEditorSubsystem);MS=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);AL=u.EditorAssetLibrary;AT=u.AssetToolsHelpers.get_asset_tools();REG=u.AssetRegistryHelpers.get_asset_registry()
def read(fn):return json.loads((F/fn).read_text(encoding='utf8'))
def reader(path):
 spec=importlib.util.spec_from_file_location('qf_source_read_'+path.name,str(path/'qf_instances.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m.Campus(path)
def assets(folder,kind):return {str(a.asset_name):str(a.package_name) for a in REG.get_assets_by_path(folder,True) if str(a.asset_class_path.asset_name)==kind}
def imp(stem):
 folder='/Game/Qingfu/Blender/Siteworks/'+stem
 if not assets(folder,'StaticMesh'):
  t=u.AssetImportTask()
  for k,v in dict(filename=str(F/'assets'/(stem+'.glb')),destination_path=folder,automated=True,save=True,replace_existing=False).items():t.set_editor_property(k,v)
  AT.import_asset_tasks([t])
 return assets(folder,'StaticMesh'),assets(folder,'Texture2D')
def glbdata():
 d=(F/'assets'/'QFS_FacilityNear.glb').read_bytes();j=json.loads(d[20:20+struct.unpack_from('<I',d,12)[0]]);return {m['name']:m for m in j['materials']}
def curbmat(spec,tex):
 folder='/Game/Qingfu/Blender/Siteworks/Shared';name='M_Tint_'+spec['name']
 if AL.does_asset_exist(folder+'/'+name):return u.load_asset(folder+'/'+name)
 AL.make_directory(folder);mt=AT.create_asset(name,folder,u.Material,u.MaterialFactoryNew());mt.set_editor_property('two_sided',True);lib=u.MaterialEditingLibrary
 def ex(k,x,y):return lib.create_material_expression(mt,k,x,y)
 def edge(a,ao,b,bi):lib.connect_material_expressions(a,ao,b,bi)
 def prop(a,ao,b):lib.connect_material_property(a,ao,b)
 col=ex(u.MaterialExpressionConstant3Vector,-400,-180);col.set_editor_property('constant',u.LinearColor(*spec['pbrMetallicRoughness']['baseColorFactor']))
 per=ex(u.MaterialExpressionPerInstanceCustomData,-600,0);per.set_editor_property('data_index',0);per.set_editor_property('const_default_value',1.)
 it=ex(u.MaterialExpressionVertexInterpolator,-400,0);edge(per,'',it,'')
 mul=ex(u.MaterialExpressionMultiply,-120,-80);edge(it,'',mul,'A');edge(col,'',mul,'B');prop(mul,'',u.MaterialProperty.MP_BASE_COLOR)
 for key,norm in [('Stone_Normal',True),('Stone_ORM',False)]:
  path=next((v for k,v in tex.items() if key.lower() in k.lower()),None)
  if not path:raise RuntimeError('Unresolved curb '+key+' '+str(list(tex)))
  tx=ex(u.MaterialExpressionTextureSample,-420,220 if norm else 480);tx.set_editor_property('texture',u.load_asset(path))
  if norm:tx.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_NORMAL);prop(tx,'RGB',u.MaterialProperty.MP_NORMAL)
  else:
   # glTF rough/metal textures are linear. Reuse original imported UE compression settings.
   texture=u.load_asset(path)
   if texture.get_editor_property('compression_settings')==u.TextureCompressionSettings.TC_MASKS:tx.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_MASKS)
   elif not texture.get_editor_property('srgb'):tx.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
   prop(tx,'G',u.MaterialProperty.MP_ROUGHNESS)
 lib.set_material_usage(mt,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES);lib.recompile_material(mt);AL.save_loaded_asset(mt,False);return mt
def main():
 src='/Game/Qingfu/Maps/CampusDesktop_BlenderTrees';out='/Game/Qingfu/Maps/CampusDesktop_BlenderFacilities'
 new=reader(F);old=reader(M/'CampusGeometry');rep=read('facility-replacement.json');skip=set(rep['skip_source_prototypes']);expect={(k,r['node_id'],r['source_instance']) for k in skip for r in old.placements(k)}
 target={(k,i) for k in new.prototypes for i,r in enumerate(new.placements(k))};done=set();covered=set()
 for k,node,i,targets in rep['source_to_target']:
  assert (k,node,i) not in done;done.add((k,node,i));covered.update((a,b) for a,b in targets)
 assert done==expect and len(done)==10998 and target==covered and len(target)==11002
 hi,tx=imp('QFS_FacilityNear');lo,txlo=imp('QFS_FacilityFar')
 assert set(hi)==set(new.prototypes)==set(lo)
 matspec=glbdata();models={}
 for n,pp in hi.items():
  mesh=u.load_asset(pp);mesh.modify();far=u.load_asset(lo[n]);ns=mesh.get_editor_property('nanite_settings')
  if ns.get_editor_property('enabled'):ns.set_editor_property('enabled',False);MS.set_nanite_settings(mesh,ns,True)
  if MS.get_lod_count(mesh)<2:assert MS.set_lod_from_static_mesh(mesh,1,far,0,True)==1
  assert MS.set_lod_screen_sizes(mesh,[1,.1]);models[n]=mesh
  if n=='QFS_Curb':
   for i,slot in enumerate(mesh.get_editor_property('static_materials')):
    sn=str(slot.get_editor_property('material_slot_name'));m=next((k for k in matspec if k in sn and 'Curb_' in k),None)
    if m:mesh.set_material(i,curbmat(matspec[m],tx))
   assert len(mesh.get_editor_property('static_materials'))>=3
  AL.save_loaded_asset(mesh,True)
 assert not AL.does_asset_exist(out) and LE.load_level(src)
 oldactors=[a for a in AS.get_all_level_actors() if a.get_actor_label().split('_Cell_')[0] in skip];orig=0
 for a in oldactors:
  c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent);orig+=c.get_instance_count() if c else 1
 assert orig==len(done)
 cls=u.load_class(None,'/Script/ReturnToQingfuUE.QingfuInstances');ct=0
 for n in new.prototypes:
  buckets=collections.defaultdict(list)
  for r in new.placements(n):
   t=new.as_unreal_transform(r);p=t.translation;buckets[(int(math.floor(p.x/6000)),int(math.floor(p.y/6000)))].append((t,r['rgba'][0]))
  for (x,y),rr in buckets.items():
   a=AS.spawn_actor_from_class(cls,V(x*6000+3000,y*6000+3000,0));a.set_actor_label(n+f'_Cell_{x}_{y}');a.modify();a.set_actor_enable_collision(False)
   c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent);c.modify();c.set_static_mesh(models[n]);c.set_collision_profile_name('NoCollision',True)
   if n=='QFS_Curb':c.set_num_custom_data_floats(1) if hasattr(c,'set_num_custom_data_floats') else c.set_editor_property('num_custom_data_floats',1)
   c.add_instances([t for t,col in rr],False,True,False)
   if n=='QFS_Curb':
    for i,(t,col) in enumerate(rr):c.set_custom_data_value(i,0,col,i==len(rr)-1)
   assert c.get_instance_count()==len(rr);ct+=len(rr)
 assert ct==11002
 for a in oldactors:
  a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
  for c in a.get_components_by_class(u.StaticMeshComponent):c.modify();c.set_visibility(False,True);c.set_cast_shadow(False)
 assert u.EditorLoadingAndSavingUtils.save_map(ES.get_editor_world(),out)
 (M/'siteworks_native_result.json').write_text(json.dumps({'map':out,'source_rows':orig,'new_rows':ct,'original_prototypes':len(skip),'new_prototypes':len(models)},indent=2),encoding='utf8')
try:main()
except Exception:(M/'siteworks_native_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
