import unreal as u,json,traceback,collections,math
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration';F=M/'BolesR3'/'output';V=u.Vector
def main():
 ns={};exec((M/'understory_native.py').read_text(encoding='utf8').split('def main():')[0],ns)
 mt=ns['mat']();ms=ns['MS'];A=ns['AS'];LE=ns['LE'];AL=ns['AL']
 def rd(k):return json.loads((F/k).read_text(encoding='utf8'))
 groups=collections.defaultdict(list)
 for it in rd('prototypes.json'):groups[it['id']].append(it)
 models={};dist=rd('bole-manifest.json')['lodSuggestedMeters']
 for k,records in groups.items():
  ds=dist['bough' if ('Branch' in k or 'Bough' in k) else 'bole'];models[k]=ns['loaddcc']([F/r['file'] for r in sorted(records,key=lambda r:r['lod'])],mt,ds)
 base='/Game/Qingfu/Maps/CampusDesktop_BlenderBotany';out='/Game/Qingfu/Maps/CampusDesktop_BlenderTrees';assert not AL.does_asset_exist(out) and LE.load_level(base)
 skip=rd('bole-manifest.json')['sourceRemovedWhenReady'];old=[a for a in A.get_all_level_actors() if a.get_actor_label() in skip];assert len(old)==3
 buckets=collections.defaultdict(list);rows=rd('bole-instances.json');assert len(rows)==13477
 for r in rows:
  t=u.Transform();t.translation=V(*r['translation']);t.rotation=u.Quat(*r['rotation']);t.scale3d=V(*r['scale']);x,y,z=r['translation']
  buckets[(r['prototype'],int(math.floor(x/6000)),int(math.floor(y/6000)))].append(t)
 cls=u.load_class(None,'/Script/ReturnToQingfuUE.QingfuInstances');count=0
 for (n,x,y),trs in buckets.items():
  a=A.spawn_actor_from_class(cls,V(x*6000+3000,y*6000+3000,0));a.set_actor_label('QF_DCC_'+n+f'_{x}_{y}');a.modify();a.set_actor_enable_collision(False)
  c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent);c.modify();c.set_static_mesh(models[n]);c.set_collision_profile_name('NoCollision',True);c.add_instances(trs,False,True,False)
  end=5800 if ('Branch' in n or 'Bough' in n) else 16000;c.set_cull_distances(round(.9*end),end);assert c.get_instance_count()==len(trs);count+=len(trs)
 assert count==len(rows)
 for a in old:
  a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
  for c in a.get_components_by_class(u.StaticMeshComponent):c.modify();c.set_visibility(False,True);c.set_cast_shadow(False)
 assert u.EditorLoadingAndSavingUtils.save_map(ns['ES'].get_editor_world(),out)
 (M/'bole_native_result.json').write_text(json.dumps({'map':out,'rows':count,'groups':len(buckets),'native_assets':list(models),'disabled_original':skip},indent=2),encoding='utf8')
try:main()
except Exception:(M/'bole_native_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
