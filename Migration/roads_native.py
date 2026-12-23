from pathlib import Path
import unreal as u,json,sys,runpy,math,collections,traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration';F=M/'RoadsR2';V=u.Vector
def main():
 ns={};exec((M/'siteworks_native.py').read_text(encoding='utf8').split('def main():')[0],ns);rt=ns['reader'];old=rt(M/'CampusGeometry');new=rt(F);AL=ns['AL'];LE=ns['LE'];AS=ns['AS'];MS=ns['MS']
 rep=json.loads((F/'facility-replacement.json').read_text(encoding='utf8'));skip=set(rep['skip_source_prototypes']);assert len(skip)==40
 q={};exec((M/'architect_ue_full.py').read_text(encoding='utf8').split('def save():')[0],q)
 lo={};hi={}
 for level,stem,target in [(0,'QFR_RoadNear',hi),(1,'QFR_RoadFar',lo)]:
  target.update(q['imp'](F/'assets'/(stem+'.glb'),'Roads'+str(level),set(new.prototypes)))
 assert set(lo)==set(hi)
 models={}
 for name in hi:
  a=u.load_asset(hi[name]);b=u.load_asset(lo[name]);a.modify();n=a.get_editor_property('nanite_settings')
  if n.get_editor_property('enabled'):n.set_editor_property('enabled',False);MS.set_nanite_settings(a,n,True)
  if MS.get_lod_count(a)<2:assert MS.set_lod_from_static_mesh(a,1,b,0,True)==1
  assert MS.set_lod_screen_sizes(a,[1,.075]);AL.save_loaded_asset(a,False);models[name]=a
 src='/Game/Qingfu/Maps/CampusDesktop_Blender_Hedgerows';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Roads';assert not AL.does_asset_exist(out) and LE.load_level(src)
 actors=list(AS.get_all_level_actors());done=0
 for target,mesh in models.items():
  orig=target.replace('QFR_M','QF_M');assert orig in skip
  arows=list(old.placements(orig));brows=list(new.placements(target));assert len(arows)==len(brows) and all(a['world_gltf_3x4']==b['world_gltf_3x4'] for a,b in zip(arows,brows))
  ct=0
  for a in actors:
   if a.get_actor_label().split('_Cell_')[0]!=orig:continue
   c=a.get_component_by_class(u.StaticMeshComponent);assert c.get_editor_property('static_mesh').get_name()==orig
   n=c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else 1
   a.modify();c.modify();c.set_static_mesh(mesh);c.set_collision_profile_name('NoCollision',True);a.set_actor_enable_collision(False);ct+=n
  assert ct==len(brows),(orig,ct,len(brows));done+=ct
 assert u.EditorLoadingAndSavingUtils.save_map(ns['ES'].get_editor_world(),out)
 (M/'roads_native_result.json').write_text(json.dumps(dict(map=out,native_prototypes=40,rows=done),indent=2),encoding='utf8')
try:main()
except Exception:(M/'roads_native_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
