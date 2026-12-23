from pathlib import Path
import unreal as u, traceback,json,runpy,os
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
def main():
 d={};exec((M/'import_students.py').read_text(encoding='utf8').split('def main():')[0],d)
 w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();u.SystemLibrary.execute_console_command(w,'Interchange.FeatureFlags.Import.FBX 0')
 f=M/'PeopleR2'/'FBX';root='/Game/Qingfu/Characters/R2';player=d['do'](f/'SK_QF_Player.fbx',root+'/Player');sk=player.get_editor_property('skeleton');out={'player':player.get_path_name(),'skeleton':sk.get_path_name(),'npcs':{},'clips':{}}
 for n in ('Ni','Wang'):
  mesh=d['do'](f/('SK_QF_'+n+'.fbx'),root+'/'+n,sk);assert mesh.get_editor_property('skeleton')==sk
  out['npcs'][n]=mesh.get_path_name()
 for src in sorted(f.glob('A_QF_*.fbx')):
  a=d['do'](src,root+'/Player',sk,True);assert a.get_editor_property('skeleton')==sk and a.get_play_length()>.1;out['clips'][src.stem]=a.get_play_length()
 assert len(out['clips'])==9
 assert u.EditorAssetLibrary.save_loaded_asset(sk,False); assert u.EditorAssetLibrary.save_directory(root,recursive=True,only_if_is_dirty=False)
 assert (M.parent/'Content/Qingfu/Characters/R2/Player/SK_QF_Player_Skeleton.uasset').is_file()
 (M/'r2_native_import.json').write_text(json.dumps(out,indent=2),encoding='utf8')
try:main()
except Exception:(M/'r2_native_import_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
