import unreal as u,json,math,collections,traceback
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration';F=M/'HedgesR4'/'output';V=u.Vector
def main():
 ns={};exec((M/'understory_native.py').read_text(encoding='utf8').split('def main():')[0],ns);AL=ns['AL'];LE=ns['LE'];AS=ns['AS'];ES=ns['ES'];mt=u.load_asset('/Game/Qingfu/Blender/Foliage/Shared/M_LeafSolid_InstanceRGB');assert mt
 rd=lambda f:json.loads((F/f).read_text(encoding='utf8'))
 defs=collections.defaultdict(list);models={}
 for r in rd('prototypes.json'):defs[r['id']].append(r)
 for n,v in defs.items():models[n]=ns['loaddcc']([F/r['file'] for r in sorted(v,key=lambda r:r['lod'])],mt,[4,10,25,80])
 src='/Game/Qingfu/Maps/CampusDesktop_Blender_Exterior';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Hedgerows';assert not AL.does_asset_exist(out) and LE.load_level(src)
 skip=set(rd('shrub-manifest.json')['sourceRemovedWhenReady']); old=[a for a in AS.get_all_level_actors() if a.get_actor_label().split('_Cell_')[0] in skip];assert {a.get_actor_label().split('_Cell_')[0] for a in old}==skip
 gs=collections.defaultdict(list);rows=rd('shrub-instances.json');assert len(rows)==4039 and len(set(r['site'] for r in rows))>=3295
 for r in rows:
  t=u.Transform();t.translation=V(*r['translation']);t.rotation=u.Quat(*r['rotation']);t.scale3d=V(*r['scale']);gs[(r['prototype'],int(math.floor(t.translation.x/5000)),int(math.floor(t.translation.y/5000)))].append((t,r['rgba']))
 cls=u.load_class(None,'/Script/ReturnToQingfuUE.QingfuInstances');ct=0
 for (n,x,y),rr in gs.items():
  a=AS.spawn_actor_from_class(cls,V(x*5000+2500,y*5000+2500,0));a.set_actor_label(n+f'_Cell_{x}_{y}');a.modify();a.set_actor_enable_collision(False)
  c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent);c.modify();c.set_static_mesh(models[n]);c.set_collision_profile_name('NoCollision',True)
  c.set_num_custom_data_floats(4) if hasattr(c,'set_num_custom_data_floats') else c.set_editor_property('num_custom_data_floats',4)
  c.add_instances([t for t,col in rr],False,True,False);c.set_cull_distances(7200,8000)
  for i,(t,col) in enumerate(rr):
   for j,v in enumerate(col):c.set_custom_data_value(i,j,v,i==len(rr)-1 and j==3)
  assert c.get_instance_count()==len(rr);ct+=len(rr)
 assert ct==4039
 for a in old:
  a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
  for c in a.get_components_by_class(u.StaticMeshComponent):c.modify();c.set_visibility(False,True);c.set_cast_shadow(False)
 assert u.EditorLoadingAndSavingUtils.save_map(ES.get_editor_world(),out)
 (M/'hedgerows_native_result.json').write_text(json.dumps({'map':out,'rows':ct,'disabled_original':sorted(skip)},indent=2),encoding='utf8')
try:main()
except Exception:(M/'hedgerows_native_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
