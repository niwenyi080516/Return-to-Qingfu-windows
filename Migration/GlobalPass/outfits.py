"""Import Blender bind meshes only. Preserve production skeleton, physics, slots and textures."""
from pathlib import Path
import unreal as u,json
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
src=root/'Saved/Clothing'
A=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()

u.SystemLibrary.execute_console_command(u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(),'Interchange.FeatureFlags.Import.FBX 0')
report={}
for role in ['Player','Ni','Wang']:
 folder='/Game/Qingfu/Characters/R2/'+role
 old=u.load_asset(folder+'/SK_QF_'+role)
 sk=old.get_editor_property('skeleton')
 name='SK_Fold_'+role
 path=folder+'/'+name
 if not A.does_asset_exist(path):
  o=u.FbxImportUI()
  for k,v in dict(automated_import_should_detect_type=False,original_import_type=u.FBXImportType.FBXIT_SKELETAL_MESH,mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,import_as_skeletal=True,import_mesh=True,import_animations=False,import_materials=False,import_textures=False,create_physics_asset=False,skeleton=sk).items():o.set_editor_property(k,v)
  data=o.get_editor_property('skeletal_mesh_import_data')
  data.set_editor_property('normal_import_method',u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
  t=u.AssetImportTask()
  for k,v in dict(filename=str(src/(name+'.fbx')),destination_path=folder,destination_name=name,automated=True,save=False,replace_existing=False,options=o,factory=u.FbxFactory()).items():t.set_editor_property(k,v)
  tools.import_asset_tasks([t])
  mesh=next(x for x in t.get_objects() if isinstance(x,u.SkeletalMesh))
 else:mesh=u.load_asset(path)
 assert mesh.get_path_name().split('.')[0]==path and mesh.get_editor_property('skeleton')==sk
 def slots(m):return [str(s.get_editor_property('imported_material_slot_name')) for s in m.get_editor_property('materials')]
 assert slots(old)==slots(mesh),(slots(old),slots(mesh))
 mesh.set_editor_property('materials',old.get_editor_property('materials'))
 mesh.set_editor_property('physics_asset',old.get_editor_property('physics_asset'))
 a=old.get_bounds();b=mesh.get_bounds()
 assert (a.origin-b.origin).length()<1 and (a.box_extent-b.box_extent).length()<1,(a,b)
 assert A.save_loaded_asset(mesh,False)
 report[role]=dict(asset=path,slots=slots(mesh),skeleton=sk.get_path_name(),bounds=str(b.box_extent))
 (src/'import.json').write_text(json.dumps(report,indent=2))
