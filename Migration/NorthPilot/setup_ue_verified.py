"""UE5 editor Python. Run only in independent ReturnToQingfuUE project.
Imports campus pilot, empirically checks coordinate system, creates separate level.
Not yet executed in UE; validate actual engine API and runtime when online.
"""
from pathlib import Path
import json, math, traceback
import unreal as u
ROOT=Path(__file__).resolve().parent
DATA=json.loads((ROOT/'pilot_collision_source.json').read_text(encoding='utf-8'))
REPORT=json.loads((ROOT/'Qingfu_Pilot.json').read_text(encoding='utf-8'))
MAP='/Game/Qingfu/Maps/NorthPlazaPilot'
DEST='/Game/Qingfu/Pilot/Visual'
AXIS='/Game/Qingfu/Pilot/Calibration'
def v(x,y,z):return u.Vector(float(x),float(y),float(z))
def tup(a):return [float(a.x),float(a.y),float(a.z)]
def add(a,b):return v(a.x+b.x,a.y+b.y,a.z+b.z)
def sub(a,b):return v(a.x-b.x,a.y-b.y,a.z-b.z)
def scale(a,s):return v(a.x*s,a.y*s,a.z*s)
def length(a):return math.sqrt(sum(q*q for q in tup(a)))
def import_meshes(name,folder,expected):
 assets=u.EditorAssetLibrary.list_assets(folder,recursive=True,include_folder=False) if u.EditorAssetLibrary.does_directory_exist(folder) else []
 current=[u.load_asset(p) for p in assets]; meshes=[o for o in current if isinstance(o,u.StaticMesh)]
 if len(meshes)==expected:return meshes
 if assets:raise RuntimeError(f'Partial prior import in {folder}; inspect and repair instead of overwriting')
 task=u.AssetImportTask()
 for key,val in {'filename':str(ROOT/name),'destination_path':folder,'automated':True,'save':True,'replace_existing':False}.items():task.set_editor_property(key,val)
 u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
 meshes=[o for o in task.get_objects() if isinstance(o,u.StaticMesh)]
 if len(meshes)!=expected:
  meshes=[o for p in u.EditorAssetLibrary.list_assets(folder,recursive=True,include_folder=False) if isinstance((o:=u.load_asset(p)),u.StaticMesh)]
 if len(meshes)!=expected:raise RuntimeError(f'{name}: expected {expected} separate meshes, got {len(meshes)}; check Interchange combine-mesh settings')
 return meshes
def center(mesh):
 b=mesh.get_bounding_box(); return scale(add(b.min,b.max),.5)
def run():
 assert str(u.Paths.get_project_file_path()).lower().endswith('returntoqingfuue.uproject'),'Wrong project'
 if u.EditorAssetLibrary.does_asset_exist(MAP):raise RuntimeError('Pilot map already exists; do not overwrite')
 axis=import_meshes('Qingfu_AxisCalibration.glb',AXIS,4)
 all_axis={m.get_name():center(m) for m in axis}
 def at(s):
  matching=[p for n,p in all_axis.items() if ('QF_Axis'+s).lower() in n.lower()]
  if len(matching)!=1:raise RuntimeError(f'Calibration name {s} not unique: {list(all_axis)}')
  return matching[0]
 origin=at('Origin'); bx,by,bz=[sub(at(s),origin) for s in 'XYZ']
 for basis in [bx,by,bz]:
  if not 99<length(basis)<101:raise RuntimeError(f'Unexpected metre scale or baked pivots {tup(basis)}')
 if not 99<by.z<101:raise RuntimeError('Expected Z-up after import')
 def point(x,y,z):return add(origin,add(scale(bx,x),add(scale(by,y),scale(bz,z))))
 def size(w,h,d):return [abs(bx.x)*w+abs(by.x)*h+abs(bz.x)*d,abs(bx.y)*w+abs(by.y)*h+abs(bz.y)*d,abs(bx.z)*w+abs(by.z)*h+abs(bz.z)*d]
 visual=import_meshes('Qingfu_Pilot.glb',DEST,REPORT['mesh_count'])
 meshbounds=[m.get_bounding_box() for m in visual]
 low=[min(tup(b.min)[i] for b in meshbounds) for i in range(3)]; high=[max(tup(b.max)[i] for b in meshbounds) for i in range(3)]
 expected=size(60,REPORT['local_bounds_m'][1][1]-REPORT['local_bounds_m'][0][1],65)
 if any(abs((high[i]-low[i])-expected[i])>25 for i in range(3)):raise RuntimeError(f'Visual bounds differ: {low} / {high}, expected {expected}')
 levels=u.get_editor_subsystem(u.LevelEditorSubsystem);actors=u.get_editor_subsystem(u.EditorActorSubsystem)
 u.EditorAssetLibrary.make_directory('/Game/Qingfu/Maps')
 if not levels.new_level(MAP):raise RuntimeError('Could not create level')
 # Native third-person template GameMode is set by the project configuration.
 def spawn(cls,loc,rot=u.Rotator(0,0,0),label=''):
  actor=actors.spawn_actor_from_class(cls,loc,rot)
  if not actor:raise RuntimeError(f'Could not spawn {cls}')
  if label:actor.set_actor_label(label)
  return actor
 for mesh in visual:
  actor=actors.spawn_actor_from_object(mesh,v(0,0,0));actor.set_actor_label(mesh.get_name())
  comp=actor.get_component_by_class(u.StaticMeshComponent)
  comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
 cube=u.load_asset('/Engine/BasicShapes/Cube.Cube')
 def box(label,x,y,z,w,h,d):
  actor=actors.spawn_actor_from_object(cube,point(x,y,z));actor.set_actor_label(label)
  dims=size(w,h,d)
  actor.set_actor_scale3d(v(*(max(n,.1)/100 for n in dims)))
  comp=actor.get_component_by_class(u.StaticMeshComponent)
  comp.set_collision_profile_name('BlockAll')
  comp.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
  actor.set_actor_hidden_in_game(True)
  comp.set_cast_shadow(False)
  comp.set_visibility(False,True)
  return actor
 cx,_,cz=REPORT['local_origin_world_m'];xmin,zmin,xmax,zmax=DATA['bounds']
 assert set(k for row in DATA['floors'] for k in row)=={0},'Pilot floor is not flat'
 box('QF_Collision_Floor',0,-.25,0,xmax-xmin,.5,zmax-zmin)
 count=0
 for i,b in enumerate(DATA['blocks']):
  l=max(xmin,b['x']-b['w']/2);r=min(xmax,b['x']+b['w']/2)
  n=max(zmin,b['z']-b['d']/2);s=min(zmax,b['z']+b['d']/2)
  if l>=r or n>=s or b['top']<=b['bottom']:continue
  box(f'QF_OriginalCollision_{i:03}',(l+r)/2-cx,(b['top']+b['bottom'])/2,(n+s)/2-cz,r-l,b['top']-b['bottom'],s-n);count+=1
 # Temporary invisible pilot boundaries. These are not new school structures.
 for label,x,z,w,d in [('West',-30.3,0,.6,66.2),('East',30.3,0,.6,66.2),('North',0,-32.8,61.2,.6),('South',0,32.8,61.2,.6)]:box('QF_PilotOnlyBoundary_'+label,x,2,z,w,4,d)
 s=DATA['spawn'];look=scale(bz,-1);yaw=math.degrees(math.atan2(look.y,look.x))
 spawn(u.PlayerStart,point(s['x']-cx,s['y']+1.02,s['z']-cz),u.Rotator(0,0,yaw),'QF_Pilot_PlayerStart')
 sun=spawn(u.DirectionalLight,v(0,0,1000),u.Rotator(0,-42,-35),'QF_Sun')
 light=sun.get_component_by_class(u.DirectionalLightComponent);light.set_editor_property('intensity',75000.0);light.set_editor_property('atmosphere_sun_light',True);light.set_mobility(u.ComponentMobility.MOVABLE)
 sky=spawn(u.SkyLight,v(0,0,100),label='QF_SkyLight');skyc=sky.get_component_by_class(u.SkyLightComponent);skyc.set_mobility(u.ComponentMobility.MOVABLE);skyc.set_editor_property('real_time_capture',True)
 spawn(u.SkyAtmosphere,v(0,0,0),label='QF_SkyAtmosphere')
 spawn(u.ExponentialHeightFog,v(0,0,0),label='QF_AerialPerspective')
 levels.save_current_level()
 u.EditorAssetLibrary.save_directory('/Game/Qingfu',recursive=True,only_if_is_dirty=True)
 result={'map':MAP,'visual_meshes':len(visual),'original_collision_boxes':count,'axis_origin_cm':tup(origin),'basis_cm_per_m':[tup(bx),tup(by),tup(bz)],'bounds_cm':[low,high],'player_start_cm':tup(point(s['x']-cx,s['y']+1.02,s['z']-cz)),'status':'assets and level created; playtest and GPU benchmark still required'}
 (ROOT/'ue_pilot_result.json').write_text(json.dumps(result,indent=2));u.log('QF_PILOT_RESULT '+json.dumps(result))
try:run()
except Exception:
 (ROOT/'ue_pilot_error.txt').write_text(traceback.format_exc());raise