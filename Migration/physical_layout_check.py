# -*- coding: utf-8 -*-
import hashlib,json,unreal as u
from collections import Counter
def world_signature():
 actors=u.get_editor_subsystem(u.EditorActorSubsystem);rows=[];total=0;collisions=0
 def vec(t):
  a=t.translation;b=t.rotation;c=t.scale3d
  return tuple(round(v,4)+0. for v in (a.x,a.y,a.z,b.x,b.y,b.z,b.w,c.x,c.y,c.z))
 for actor in actors.get_all_level_actors():
  collisions+=len(actor.get_components_by_class(u.BoxComponent))
  for c in actor.get_components_by_class(u.StaticMeshComponent):
   sm=c.get_editor_property('static_mesh')
   if not sm:continue
   n=c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else 0;total+=max(1,n)
   part=hashlib.sha256()
   if n:
    for i in range(n):
     tr=c.get_instance_transform(i,world_space=True);part.update(str(vec(tr)).encode('ascii'))
   else:part.update(str(vec(c.get_world_transform())).encode('ascii'))
   rows.append((actor.get_actor_label(),sm.get_path_name(),n,part.hexdigest()))
 digest=hashlib.sha256(json.dumps(sorted(rows),ensure_ascii=False,separators=(',',':')).encode('utf8')).hexdigest()
 return {'world_bounds_mesh_signature':digest,'mesh_components':len(rows),'mesh_placements':total,'box_colliders':collisions}
