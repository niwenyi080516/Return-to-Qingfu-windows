import unreal as u,json,runpy,collections,hashlib
from pathlib import Path
root=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
level='/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish'
assert u.EditorLoadingAndSavingUtils.load_map(level)
actors=u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
doc=runpy.run_path(str(root/'Migration/physical_layout_check.py'))['world_signature']()
counts=collections.Counter()
grid=collections.Counter()
coll=[]
types=set()
missing=[]
for a in actors:
 if isinstance(a,u.DirectionalLight):
  c=a.get_component_by_class(u.DirectionalLightComponent)
  doc['sun']={p:str(c.get_editor_property(p)) for p in ['intensity','contact_shadow_length','contact_shadow_length_in_ws','light_source_angle']}
 for c in a.get_components_by_class(u.PrimitiveComponent):
  if c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION:
   t=c.get_world_transform().translation
   coll.append([a.get_actor_label(),c.get_name(),str(c.get_collision_profile_name()),str(c.get_collision_enabled()),[round(t.x,2),round(t.y,2),round(t.z,2)]])
  if not isinstance(c,u.StaticMeshComponent):continue
  m=c.get_editor_property('static_mesh')
  if not m or a.get_editor_property('hidden') or not c.get_editor_property('visible') or c.get_editor_property('hidden_in_game'):continue
  types.add(m.get_path_name())
  for i,v in enumerate(c.get_materials()):
   if not v:missing.append([m.get_name(),i]);continue
   counts[v.get_base_material().get_path_name()]+=1
   if 'Track' in m.get_name() or 'Road' in m.get_name() or 'Facade' in m.get_name() or 'Shell' in m.get_name():grid[v.get_path_name()]+=1
doc.update(materials=counts,road_track_building=grid,missing=missing,unique_visible_meshes=len(types),collision_count=len(coll),profiles=collections.Counter(x[2] for x in coll),collision_signature=hashlib.sha256(json.dumps(sorted(coll)).encode()).hexdigest())
(root/'Saved'/('audit-'+('post' if (root/'Saved/audit-pre.json').exists() else 'pre')+'.json')).write_text(json.dumps(doc,indent=2))

