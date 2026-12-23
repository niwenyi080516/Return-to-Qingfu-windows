from pathlib import Path
import unreal as u,json,re,collections,traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
A=u.EditorAssetLibrary; E=u.MaterialEditingLibrary; levels=u.get_editor_subsystem(u.LevelEditorSubsystem);actors=u.get_editor_subsystem(u.EditorActorSubsystem)
I=u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES;N=u.MaterialUsage.MATUSAGE_NANITE
def go():
 needs=collections.defaultdict(set); hits={};approach={'NorthSports':(-16100,-5200,165),'SouthSports':(-12600,18000,20)}; nearby={k:[] for k in approach}
 for f in (M/'Proof'/'Campus-Blender-Windows-ShadowFinal').glob('*/native.log'):
  for path,flag in re.findall(r'Material (\S+) missing usage flag (\w+)!',f.read_text(encoding='utf8',errors='replace')):
   if path.startswith('/Game/') and flag in ('InstancedStaticMeshes','Nanite'):needs[path].add(flag);hits[path]=True
 assert levels.load_level('/Game/Qingfu/Maps/CampusDesktop_Blender_Final')
 for actor in actors.get_all_level_actors():
  for c in actor.get_components_by_class(u.StaticMeshComponent):
   mesh=c.get_editor_property('static_mesh')
   if not mesh:continue
   hidden=actor.get_editor_property('hidden') or not c.get_editor_property('visible') or c.get_editor_property('hidden_in_game')
   ins=isinstance(c,u.InstancedStaticMeshComponent);nan=mesh.get_editor_property('nanite_settings').get_editor_property('enabled')
   mats=c.get_materials()
   if not hidden:
    org,ext=actor.get_actor_bounds(False)
    for label,(x,y,z) in approach.items():
     if abs(x-org.x)<ext.x+75 and abs(y-org.y)<ext.y+75 and org.z-ext.z<z+150 and org.z+ext.z>z-150:
      nearby[label].append({'actor':actor.get_actor_label(),'mesh':mesh.get_name(),'center':[round(org.x),round(org.y),round(org.z)],'extent':[round(ext.x),round(ext.y),round(ext.z)],'mats':[mm.get_path_name() if mm else None for mm in mats]})
   if not ins and not nan:continue
   for mat in mats:
    if not mat:continue
    path=mat.get_path_name()
    if not path.startswith('/Game/'):continue
    if ins:needs[path].add('InstancedStaticMeshes')
    if nan:needs[path].add('Nanite')
 (M/'surfaces_native_bounds.json').write_text(json.dumps(nearby,indent=2),encoding='utf8')
 data={'flagged_in_packaged_log':len(hits),'audited_game_materials':len(needs),'changed':[],'readback_errors':[]}
 for path,flags in sorted(needs.items()):
  mat=u.load_asset(path)
  if not mat:raise ValueError('Could not load '+path)
  changed=[]
  for f in sorted(flags):
   en={'InstancedStaticMeshes':I,'Nanite':N}[f]
   if E.has_material_usage(mat,en) and path not in hits:continue
   mat.modify()
   if isinstance(mat,u.MaterialInstanceConstant):E.set_material_usage_override(mat,en,True,True)
   elif isinstance(mat,u.Material):E.set_base_material_usage(mat,en,True)
   else:raise ValueError(str(type(mat)))
   changed.append(f)
  if changed:
   if isinstance(mat,u.Material):E.recompile_material(mat)
   elif isinstance(mat,u.MaterialInstanceConstant):E.update_material_instance(mat)
   assert A.save_loaded_asset(mat,False),path
   data['changed'].append([path,changed])
   for f in changed:
    if not E.has_material_usage(mat,{'InstancedStaticMeshes':I,'Nanite':N}[f]):data['readback_errors'].append((path,f))
 (M/'cooked_material_repairs.json').write_text(json.dumps(data,indent=2),encoding='utf8');assert not data['readback_errors']
try:go()
except Exception:(M/'cooked_materials_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
