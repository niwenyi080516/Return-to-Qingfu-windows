import unreal as u,json,traceback
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
AL=u.EditorAssetLibrary;R=u.AssetRegistryHelpers.get_asset_registry()
def clsassets(path,typ):
 return {str(x.asset_name):str(x.package_name) for x in R.get_assets_by_path(path,recursive=True) if str(x.asset_class_path.asset_name)==typ}
def do(src,dest,skel=None,anim=False):
 src=Path(src);name=src.stem;target=dest+'/'+name
 if AL.does_asset_exist(target):return u.load_asset(target)
 AL.make_directory(dest)
 o=u.FbxImportUI()
 o.set_editor_property('automated_import_should_detect_type',False)
 o.set_editor_property('original_import_type',u.FBXImportType.FBXIT_ANIMATION if anim else u.FBXImportType.FBXIT_SKELETAL_MESH)
 o.set_editor_property('mesh_type_to_import',u.FBXImportType.FBXIT_ANIMATION if anim else u.FBXImportType.FBXIT_SKELETAL_MESH)
 o.set_editor_property('import_as_skeletal',True)
 o.set_editor_property('import_mesh',not anim);o.set_editor_property('import_animations',anim)
 o.set_editor_property('import_materials',not anim);o.set_editor_property('import_textures',not anim)
 if skel:o.set_editor_property('skeleton',skel)
 if not anim:
  opt=o.get_editor_property('skeletal_mesh_import_data')
  opt.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
  if hasattr(opt,'vertex_color_import_option'):opt.set_editor_property('vertex_color_import_option',u.VertexColorImportOption.REPLACE)
 t=u.AssetImportTask()
 for k,v in dict(filename=str(src),destination_path=dest,destination_name=name,automated=True,save=True,replace_existing=False,options=o).items():t.set_editor_property(k,v)
 if hasattr(u,'FbxFactory'):t.set_editor_property('factory',u.FbxFactory())
 u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
 if AL.does_asset_exist(target):return u.load_asset(target)
 wanted='AnimSequence' if anim else 'SkeletalMesh';matches=[x.get_path_name().split('.')[0] for x in t.get_objects() if x.get_class().get_name()==wanted]
 if len(matches)==1 and AL.rename_asset(matches[0],target):return u.load_asset(target)
 raise RuntimeError(str((src,target,clsassets(dest,wanted))))
def main():
 world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
 u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
 d='/Game/Qingfu/Characters/Player';f=M/'PlayerKit'/'FBX';mesh=do(f/'SK_QF_Player.fbx',d)
 if not isinstance(mesh,u.SkeletalMesh):raise RuntimeError(f'Wrong class: {mesh.get_class().get_name()}')
 skel=mesh.get_editor_property('skeleton')
 out={'player':mesh.get_path_name(),'skeleton':skel.get_path_name(),'materials':[str(x.get_editor_property('material_slot_name')) for x in mesh.get_editor_property('materials')],'animations':{}}
 for s in ('Idle','Walk','Run','Jump'):
  n='A_QF_'+s;anim=do(f/(n+'.fbx'),d,skel,True)
  if not isinstance(anim,u.AnimSequence) or anim.get_editor_property('skeleton')!=skel:raise RuntimeError('Clip skeleton mismatch')
  if anim.get_play_length()<.15:raise RuntimeError('Clip too short '+n)
  out['animations'][n]={'path':anim.get_path_name(),'seconds':anim.get_play_length()}
 if (M/'InteractionKit').is_dir():
  for src in sorted((M/'InteractionKit').rglob('A_QF_*.fbx')):
   anim=do(src,d,skel,True)
   if not isinstance(anim,u.AnimSequence) or anim.get_editor_property('skeleton')!=skel:raise RuntimeError('Additional clip skeleton mismatch')
   out['animations'][src.stem]={'path':anim.get_path_name(),'seconds':anim.get_play_length()}
 if (M/'NPCKit').is_dir():
  for who in ('Ni','Wang'):
   n='SK_QF_'+who;src=next((M/'NPCKit').rglob(n+'.fbx'));m=do(src,'/Game/Qingfu/Characters/'+who,skel)
   if m.get_editor_property('skeleton')!=skel:raise RuntimeError('NPC skeleton mismatch')
   out[n]=m.get_path_name()
 AL.save_directory('/Game/Qingfu/Characters',recursive=True,only_if_is_dirty=True)
 (M/'skeletal_ue_result.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
try:main()
except Exception:(M/'skeletal_ue_error.txt').write_text(traceback.format_exc());raise
