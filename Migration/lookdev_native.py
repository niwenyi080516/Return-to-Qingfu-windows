from pathlib import Path
import unreal as u, os, runpy,json,traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
B=M/'LookdevR1'/'QFLookdev121'/'editor'
try:
 for f in ('author_materials.py','verify_native.py'):
  runpy.run_path(str(B/f),run_name='__main__')
 l=u.get_editor_subsystem(u.LevelEditorSubsystem);e=u.get_editor_subsystem(u.UnrealEditorSubsystem);al=u.EditorAssetLibrary
 src='/Game/Qingfu/Maps/CampusDesktop_Blender_Roads';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Daylight'
 assert not al.does_asset_exist(out) and l.load_level(src);assert u.EditorLoadingAndSavingUtils.save_map(e.get_editor_world(),out)
 os.environ['QF_LOOKDEV_MAP']=out;os.environ['QF_LOOKDEV_LIGHT']='0';os.environ['QF_LOOKDEV_BIND']='0'
 for f in ('bind_exact.py','physical_daylight.py'):runpy.run_path(str(B/f),run_name='__main__')
 # New PBR only in two explicitly authorized sports material slots; no global desaturation or tint.
 os.environ['QF_LOOKDEV_BIND']='1';runpy.run_path(str(B/'bind_exact.py'),run_name='__main__')
 os.environ['QF_LOOKDEV_LIGHT']='1';runpy.run_path(str(B/'physical_daylight.py'),run_name='__main__')
except Exception:(M/'lookdev_native_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
