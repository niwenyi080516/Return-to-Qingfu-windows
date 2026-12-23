import json,unreal as u,traceback,os
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
def main():
 root='/Game/Qingfu/Characters/R2';L=u.EditorAssetLibrary;A=u.get_editor_subsystem(u.EditorActorSubsystem);s=u.load_asset(root+'/Player/SK_QF_Player_Skeleton');assert isinstance(s,u.Skeleton)
 out={'skeleton':s.get_path_name(),'models':{},'clips':{},'read_in_separate_ue_process':os.getpid()}
 for n in ('Player','Ni','Wang'):
  m=u.load_asset(root+'/'+n+'/SK_QF_'+n);assert isinstance(m,u.SkeletalMesh) and m.get_editor_property('skeleton')==s
  a=A.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector(0,0,0));c=a.get_component_by_class(u.SkeletalMeshComponent);c.set_skeletal_mesh_asset(m);bones=c.get_num_bones();assert bones==38,(n,bones)
  mats=c.get_materials();assert len(mats)>=3 and all(v and v.get_path_name().startswith('/Game/') for v in mats),(n,mats)
  tex=[str(x) for x in L.list_assets(root+'/'+n,recursive=True,include_folder=False) if isinstance(u.load_asset(x),u.Texture2D)];assert len(tex)>=2,(n,tex)
  out['models'][n]={'bones':bones,'materials':[v.get_path_name() for v in mats],'textures':tex};A.destroy_actor(a)
 for k in ['Idle','Walk','Run','Jump','Talk','Photo','Sit','HighFive','CrouchWalk']:
  a=u.load_asset(root+'/Player/A_QF_'+k);assert isinstance(a,u.AnimSequence) and a.get_editor_property('skeleton')==s and a.get_play_length()>.1
  out['clips'][k]=a.get_play_length()
 out['passed']=True;(M/'r2_fresh_disk_readback.json').write_text(json.dumps(out,indent=2),encoding='utf8')
try:main()
except Exception:(M/'r2_fresh_disk_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
