import unreal as u,json,traceback
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
def main():
 ns={};exec((M/'understory_native.py').read_text(encoding='utf8').split('def main():')[0],ns);AL=ns['AL'];AS=ns['AS'];LE=ns['LE'];ES=ns['ES'];mt=ns['mat']();models={}
 for family,dist in [('SpecimensR5',[10,28,70,160]),('RosesR6',[4,11,27,75])]:
  p=M/family/'output'
  for r in json.loads((p/'aliases.json').read_text(encoding='utf8'))['aliases']:
   models[r['original']]=(ns['loaddcc']([p/n for n in r['lodFiles']],mt,dist),r.get('originalRows',r.get('expectedRows')),dist[-1])
 src='/Game/Qingfu/Maps/CampusDesktop_Blender_Daylight';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Specimens';assert not AL.does_asset_exist(out) and LE.load_level(src)
 aa=AS.get_all_level_actors();summary={}
 for orig,(sm,expected,last) in models.items():
  n=0
  for a in aa:
   if a.get_actor_label().split('_Cell_')[0]!=orig:continue
   a.modify();c=a.get_component_by_class(u.StaticMeshComponent);c.modify()
   assert c.get_editor_property('static_mesh').get_name()==orig
   count=c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else 1;c.set_static_mesh(sm);a.set_actor_enable_collision(False);c.set_collision_profile_name('NoCollision',True)
   if isinstance(c,u.InstancedStaticMeshComponent):c.set_cull_distances(round(last*90),round(last*100))
   n+=count
  assert n==expected,(orig,n,expected);summary[orig]=n
 assert len(summary)==9 and u.EditorLoadingAndSavingUtils.save_map(ES.get_editor_world(),out)
 (M/'specimen_native_result.json').write_text(json.dumps(dict(map=out,counts=summary),indent=2),encoding='utf8')
try:main()
except Exception:(M/'specimen_native_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
