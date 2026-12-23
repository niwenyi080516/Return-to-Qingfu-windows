from pathlib import Path
import json,unreal as u,math,collections,traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
def main():
 ns={};exec((M/'understory_native.py').read_text(encoding='utf8').split('def main():')[0],ns)
 AL=ns['AL'];AS=ns['AS'];LE=ns['LE'];ES=ns['ES'];mt=ns['mat']();F=M/'MeadowsR7'/'output';rd=lambda n:json.loads((F/n).read_text(encoding='utf8'))
 modelrows=rd('prototypes.json'); groups=collections.defaultdict(list)
 for r in modelrows:groups[r['prototype']].append(r)
 models={k:ns['loaddcc']([F/r['file'] for r in sorted(v,key=lambda r:r['lod'])],mt,[2,6,18]) for k,v in groups.items()};assert len(models)==2
 src='/Game/Qingfu/Maps/CampusDesktop_Blender_Landmarks';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Meadows';assert not AL.does_asset_exist(out) and LE.load_level(src)
 aa=AS.get_all_level_actors();old=[a for a in aa if a.get_actor_label() in ['QF_M0063','QF_M1658']];assert len(old)==2
 gs=collections.defaultdict(list);rows=rd('meadow-instances.json');assert len(rows)==1755;V=u.Vector
 for row in rows:
  t=u.Transform();t.translation=V(*row['translation']);t.rotation=u.Quat(*row['rotation']);t.scale3d=V(*row['scale']);gs[(row['prototype'],int(math.floor(t.translation.x/4500)),int(math.floor(t.translation.y/4500)))].append(t)
 cls=u.load_class(None,'/Script/ReturnToQingfuUE.QingfuInstances');ct=0
 for (k,x,y),trs in gs.items():
  a=AS.spawn_actor_from_class(cls,V(x*4500+2250,y*4500+2250,0));a.set_actor_label(k+f'_Cell_{x}_{y}');a.modify();a.set_actor_enable_collision(False);c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent);c.modify();c.set_static_mesh(models[k]);c.set_collision_profile_name('NoCollision',True);c.add_instances(trs,False,True,False);c.set_cull_distances(1500,1800);c.set_cast_shadow(False);assert c.get_instance_count()==len(trs);ct+=len(trs)
 assert ct==1755
 for a in old:
  a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
  for c in a.get_components_by_class(u.StaticMeshComponent):c.modify();c.set_visibility(False,True);c.set_cast_shadow(False)
 # Ground blades retain native normals, shadow reception, and grass/EPDM exclusion. They are too small to warrant 52k virtual shadow casters.
 tiny=0
 for a in aa:
  if a.get_actor_label().startswith(('QF_M2237_Cell_','QF_M2238_Cell_')):
   c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent);c.modify();c.set_cast_shadow(False);tiny+=c.get_instance_count()
 assert tiny==52426
 assert u.EditorLoadingAndSavingUtils.save_map(ES.get_editor_world(),out)
 (M/'meadow_native_result.json').write_text(json.dumps(dict(map=out,rows=ct,grass_shadowcaster_instances_avoided=tiny),indent=2),encoding='utf8')
try:main()
except Exception:(M/'meadow_native_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
