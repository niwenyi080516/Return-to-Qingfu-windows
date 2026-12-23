import unreal as u,json,re,traceback
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration';E=u.MaterialEditingLibrary;AL=u.EditorAssetLibrary
I=u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES;N=u.MaterialUsage.MATUSAGE_NANITE
def go():
 flagged=set()
 for f in [*(M/'Proof'/'Campus-Blender-Windows-ShadowFinal').glob('*/native.log'),M/'Proof'/'Campus-Blender-Windows'/'Gameplay-Final'/'native-gameplay.log']:
  flagged.update(re.findall(r'Please fix material usage flag (\w+) on (/Game/\S+)',f.read_text(encoding='utf8',errors='replace')))
 assert len(flagged)>50
 changed=[]
 for kind,path in sorted(flagged):
  assert path.startswith('/Game/') and kind in ('InstancedStaticMeshes','Nanite')
  en=I if kind=='InstancedStaticMeshes' else N
  mat=u.load_asset(path);assert mat,path;mat.modify()
  if isinstance(mat,u.MaterialInstanceConstant):E.set_material_usage_override(mat,en,True,True);E.update_material_instance(mat)
  elif isinstance(mat,u.Material):E.set_base_material_usage(mat,en,True);E.recompile_material(mat)
  else:raise RuntimeError(path)
  assert E.has_material_usage(mat,en),path;assert AL.save_loaded_asset(mat,False),path
  changed.append((path,kind))
 (M/'cooked_smu_repairs.json').write_text(json.dumps({'updated_transient_editor_only_flags':len(changed),'explicitly_saved':changed},indent=2),encoding='utf8')
try:go()
except Exception:(M/'cooked_smus_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
