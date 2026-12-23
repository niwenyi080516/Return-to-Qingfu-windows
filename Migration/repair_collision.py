import unreal as u, json
from pathlib import Path
p=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))/'Migration'
actor=u.get_editor_subsystem(u.EditorActorSubsystem); lv=u.get_editor_subsystem(u.LevelEditorSubsystem)
visual=0; proxy=0
for a in actor.get_all_level_actors():
 n=a.get_actor_label(); c=a.get_component_by_class(u.StaticMeshComponent)
 if not c:continue
 if n.startswith('QF_Surface_'):
  a.modify();c.modify();a.set_actor_enable_collision(False);c.set_collision_profile_name('NoCollision',True); c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);visual+=1
 elif n.startswith(('QF_Collision_','QF_OriginalCollision_','QF_PilotOnlyBoundary_')):
  a.modify();c.modify();a.set_actor_enable_collision(True);c.set_collision_profile_name('BlockAll',True);proxy+=1
if (visual,proxy)!=(86,87):raise RuntimeError(f'Unexpected visual and collision count: {visual},{proxy}')
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Qingfu/Maps/NorthPlazaPlayable'):raise RuntimeError('Did not save separate playable map')
(p/'collision_repair.json').write_text(json.dumps({'visual_mesh_actors_without_collision':visual,'collision_actor_count':proxy,'reason':'Unreal serialized generated static mesh actors with BlockAll profile; disabled collision on actor and asset component, authored persistent profile.'}),encoding='utf-8')
