"""Blender 5.3, centimetre R2 bind meshes. Refine only the existing uniform section."""
from pathlib import Path
import bpy, json, math, collections
from mathutils import Vector
from math import exp,sin
root=Path(__file__).resolve().parents[2]
out=root/'Saved/Clothing'
out.mkdir(parents=True,exist_ok=True)
report={}
def gaussian(t):
 return exp(-t*t)
def ripple(d,w):
 return gaussian(d/w)-.65*gaussian((d+w*1.55)/w)
def sculpt(x,y,z):
 # Shared displacement field at UV splits. +X faces forward.
 a=abs(y)
 s=1 if y>0 else -1
 if 7<z<67:
  limb=a-9.2
  axis=Vector((x,limb*s,0)).normalized()
  if abs(limb)>10:return Vector()
  cuff=(ripple(z-14-.26*x+.14*limb,1.35)+.65*ripple(z-19+.31*x+.22*limb,1.95))
  back=gaussian((x+5)/5)
  pleat=ripple(z-43+.32*limb,1.8)+.76*ripple(z-49-.24*limb,1.58)
  shin=gaussian((z-34)/12)*gaussian((limb-2)/3.2)*gaussian((x-5)/5)
  return axis*(.36*cuff+.39*back*pleat+.25*shin)
 if 90<z<143:
  if a>17:
   axis=Vector((x,(a-21)*s,0)).normalized()
   elbow=gaussian((x-4)/5)
   crease=ripple(z-110-.38*x+.1*a,1.7)+.72*ripple(z-115+.23*x-.14*a,1.65)
   return axis*(.34*elbow*crease+.27*gaussian((z-135)/5.8)*gaussian((a-24)/4.))
  if x<0:
   tension=ripple(z-99-.34*a,1.7)+.57*ripple(z-106+.23*a,1.25)
   shoulder=gaussian((z-129+.42*a)/4)*gaussian((a-10)/6)
   return Vector((-(.42*tension+.32*shoulder)*gaussian((x+9)/6),0,0))
 if 3.5<z<8 and x>5 and 4<a<15:
  return Vector((0,0,-.13*ripple(x-10-.18*(a-9),.82)*gaussian((z-6.5)/1.25)))
 return Vector()
for role in ['Player','Ni','Wang']:
 bpy.ops.wm.open_mainfile(filepath=str(root/f'Migration/PeopleR2Source/Blender/QF_{role}_R2.blend'))
 obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
 rig=obj.find_armature()
 mesh=obj.data
 slot=next(i for i,m in enumerate(mesh.materials) if m.name.endswith('_Uniform'))
 protected=set()
 for p in mesh.polygons:
  if p.material_index!=slot:protected.update(p.vertices)
 original=[v.co.copy() for v in mesh.vertices]
 assert len(rig.data.bones)==38 and mesh.uv_layers.active
 previous=[p.normal.copy() for p in mesh.polygons]
 delta={}
 for v in mesh.vertices:
  if v.index in protected:continue
  d=sculpt(*v.co)
  if d.length>.008:
   delta[v.index]=d
   v.co+=d
 # Back off locally on thin folds before export.
 for it in range(15):
  mesh.update()
  bad={i for p,n in zip(mesh.polygons,previous) if n.length>.9 and p.normal.dot(n)<.80 for i in p.vertices if i in delta}
  if not bad:break
  for i in bad:
   delta[i]*=.45
   mesh.vertices[i].co=original[i]+delta[i]
 assert not bad and all(original[i]==mesh.vertices[i].co for i in protected)
 assert len(delta)>250 and max(v.length for v in delta.values())<.65
 report[role]=dict(vertices=len(original),triangles=len(mesh.polygons),protected_vertices=len(protected),moved=sum(v.length>.008 for v in delta.values()),max_cm=max(v.length for v in delta.values()),bones=len(rig.data.bones),slots=[m.name for m in mesh.materials])
 bpy.context.preferences.filepaths.save_version=0
 bpy.ops.wm.save_as_mainfile(filepath=str(out/(role+'.blend')),compress=True)
 bpy.ops.object.select_all(action='DESELECT')
 rig.select_set(True);obj.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.ops.export_scene.fbx(filepath=str(out/('SK_Fold_'+role+'.fbx')),use_selection=True,add_leaf_bones=False,axis_forward='-Y',axis_up='Z',use_armature_deform_only=False,apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',use_mesh_modifiers=False,mesh_smooth_type='FACE',path_mode='STRIP',embed_textures=False,bake_anim=False)
 bpy.ops.export_scene.gltf(filepath=str(out/(role+'.glb')),use_selection=True,export_format='GLB',export_animations=False,export_yup=True)
 (out/'audit.json').write_text(json.dumps(report,indent=2))
