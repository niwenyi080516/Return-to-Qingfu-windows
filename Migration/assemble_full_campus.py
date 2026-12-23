import unreal as u, json, math, gc, time, collections, sys, traceback
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
G=M/'CampusGeometry'; D=M/'CampusData';sys.path.insert(0,str(G))
from qf_instances import Campus
campus=Campus(G);AL=u.EditorAssetLibrary;v=u.Vector; ident=u.Rotator(0,0,0)
actors=u.get_editor_subsystem(u.EditorActorSubsystem);levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
meshsub=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);lib=u.MaterialEditingLibrary
MAP='/Game/Qingfu/Maps/CampusDesktop'
def get(file):return json.loads((D/file).read_text(encoding='utf-8'))
def write(file,data):(M/file).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
def spawn(cls,pos,rot,label):
 a=actors.spawn_actor_from_class(cls,pos,rot);a.set_actor_label(label);a.modify();return a
def meshactor(mesh,t,label,collision=False,hidden=False):
 a=actors.spawn_actor_from_object(mesh,t.translation,t.rotation.rotator());a.set_actor_label(label);a.modify()
 a.set_actor_transform(t,False,True);a.set_actor_enable_collision(collision)
 c=a.get_component_by_class(u.StaticMeshComponent);c.modify();c.set_collision_profile_name('BlockAll' if collision else 'NoCollision',True)
 if hidden:a.set_actor_hidden_in_game(True);c.set_visibility(False,True);c.set_cast_shadow(False)
 return a
def trs(x,y,z,sx=1,sy=1,sz=1):
 t=u.Transform();t.translation=v(x,y,z);t.scale3d=v(sx,sy,sz);return t
def cluster(compcls,mesh,rows,name,collision=False,custommat=None):
 first=rows[0][0].translation
 wx=int(math.floor(first.x/6000.0))*6000+3000;wy=int(math.floor(first.y/6000.0))*6000+3000
 a=spawn(compcls,v(wx,wy,0),ident,name);c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent);c.modify()
 c.set_static_mesh(mesh)
 a.set_actor_enable_collision(collision);c.set_collision_profile_name('BlockAll' if collision else 'NoCollision',True)
 if collision:a.set_actor_hidden_in_game(True);c.set_visibility(False,True);c.set_cast_shadow(False)
 if custommat:
  c.set_material(0,custommat)
  if hasattr(c,'set_num_custom_data_floats'):c.set_num_custom_data_floats(1)
  else:c.set_editor_property('num_custom_data_floats',1)
 c.add_instances([t for t,_ in rows],False,True,False)
 if custommat:
  for i,(_,color) in enumerate(rows): c.set_custom_data_value(i,0,float(color),i==len(rows)-1)
 if c.get_instance_count()!=len(rows):raise RuntimeError(f'Instance count mismatch for {name}')
 return a
def make_curb():
 name='M_CurbVertexAndInstance';folder='/Game/Qingfu/Full/Shared'
 if AL.does_asset_exist(folder+'/'+name):return u.load_asset(folder+'/'+name)
 AL.make_directory(folder);m=u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,u.Material,u.MaterialFactoryNew())
 vc=lib.create_material_expression(m,u.MaterialExpressionVertexColor,-520,-80)
 inst=lib.create_material_expression(m,u.MaterialExpressionPerInstanceCustomData,-650,120)
 inst.set_editor_property('data_index',0);inst.set_editor_property('const_default_value',1.0)
 interp=lib.create_material_expression(m,u.MaterialExpressionVertexInterpolator,-410,140);lib.connect_material_expressions(inst,'',interp,'')
 mult=lib.create_material_expression(m,u.MaterialExpressionMultiply,-180,-40)
 lib.connect_material_expressions(vc,'RGB',mult,'A');lib.connect_material_expressions(interp,'',mult,'B')
 lib.connect_material_property(mult,'',u.MaterialProperty.MP_BASE_COLOR)
 rough=lib.create_material_expression(m,u.MaterialExpressionConstant,-180,200);rough.set_editor_property('r',.96)
 lib.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
 if hasattr(lib,'set_material_usage'):lib.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
 lib.recompile_material(m);AL.save_loaded_asset(m,False);return m
def main():
 imp=json.loads((M/'full_import_progress.json').read_text(encoding='utf-8'))
 if not imp.get('complete'):raise RuntimeError('Wait for complete import')
 if AL.does_asset_exist(MAP):raise RuntimeError('Existing campus map; do not overwrite')
 terrain=u.load_asset(imp['terrain']['QF_AuthoredTerrainCollision'])
 ns=terrain.get_editor_property('nanite_settings')
 if ns.get_editor_property('enabled'):
  ns.set_editor_property('enabled',False);meshsub.set_nanite_settings(terrain,ns,True)
 bs=terrain.get_editor_property('body_setup');bs.modify();bs.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);bs.set_editor_property('double_sided_geometry',True);AL.save_loaded_asset(terrain,False)
 curb=make_curb()
 # Use transient editing world first and save a separate map only after everything is present.
 if not levels.new_level('/Game/Qingfu/Maps/CampusAssemblyCheckpoint'):raise RuntimeError('No independent assembly level')
 cls=u.load_class(None,'/Script/ReturnToQingfuUE.QingfuInstances')
 if not cls:raise RuntimeError('Missing verified native HISM class')
 counts={'static_actors':0,'hism_actors':0,'placements':0,'curb_tints':0,'prototype_count':0}
 for pack,rec in sorted(imp['packs'].items()):
  for proto,it in campus.iter_pack(pack):
   mesh=u.load_asset(rec['paths'][proto]); groups=collections.defaultdict(list); seq=list(it)
   counts['prototype_count']+=1
   for r in seq:
    if r['singular'] or r['nontrs']:raise RuntimeError('Nonrepresentable '+proto)
    t=campus.as_unreal_transform(r);key=(int(math.floor(t.translation.x/6000)),int(math.floor(t.translation.y/6000)),r['mirror']);groups[key].append((t,r['rgba'][0] if r['has_color'] else None))
   if sum(len(x) for x in groups.values())!=len(seq):raise RuntimeError('Placement grouping')
   if len(seq)==1:
    meshactor(mesh,next(iter(groups.values()))[0][0],proto);counts['static_actors']+=1
   else:
    for (x,y,mirror),rr in groups.items():
     cluster(cls,mesh,rr,f'{proto}_Cell_{x}_{y}',False,curb if proto=='QF_M2239' else None);counts['hism_actors']+=1
   counts['placements']+=len(seq)
   if proto=='QF_M2239':counts['curb_tints']=len(seq)
  write('full_assembly_progress.json',dict(**counts,pack=pack));u.log('QINGFU_ASSEMBLY '+pack+' '+str(counts))
 cube=u.load_asset('/Engine/BasicShapes/Cube.Cube')
 coll=get('blocks.json')+[get('npc.json')['extraStaticRuntimeCollider']]
 spatial=collections.defaultdict(list)
 for b in coll:
  h=b['top']-b['bottom']
  if h<=0 or b['w']<=0 or b['d']<=0:raise RuntimeError('Degenerate source collision')
  t=trs(b['x']*100,b['z']*100,(b['top']+b['bottom'])*50,b['w'],b['d'],h)
  spatial[(int(math.floor(b['x']/60)),int(math.floor(b['z']/60)))].append((t,None))
 for (x,y),rr in spatial.items():cluster(cls,cube,rr,f'QF_SolidCell_{x}_{y}',True)
 meshactor(terrain,trs(0,0,0),'QF_AuthoredGradeRampsTunnels',True,True)
 start=get('spawn.json');spawn(u.PlayerStart,v(start['x']*100,start['z']*100,start['y']*100+105),u.Rotator(0,0,math.degrees(start['heading'])-90),'QF_OriginalPlayerStart')
 sun=spawn(u.DirectionalLight,v(0,0,1000),u.Rotator(0,-42,-35),'QF_Sun');lc=sun.get_component_by_class(u.DirectionalLightComponent);lc.set_mobility(u.ComponentMobility.MOVABLE);lc.set_editor_property('intensity',75000.);lc.set_editor_property('atmosphere_sun_light',True)
 sky=spawn(u.SkyLight,v(0,0,100),ident,'QF_SkyLight');sc=sky.get_component_by_class(u.SkyLightComponent);sc.set_mobility(u.ComponentMobility.MOVABLE);sc.set_editor_property('real_time_capture',True)
 spawn(u.SkyAtmosphere,v(0,0,0),ident,'QF_Atmosphere'); spawn(u.ExponentialHeightFog,v(0,0,0),ident,'QF_DistanceHaze')
 if counts['placements']!=85580 or counts['prototype_count']!=2240 or counts['curb_tints']!=10573:raise RuntimeError('All-campus counts mismatch')
 w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
 if not u.EditorLoadingAndSavingUtils.save_map(w,MAP):raise RuntimeError('Campus map save unsuccessful')
 counts.update({'map':MAP,'static_plus_fixed_npc_boxes':len(coll),'terrain_triangles':41505,'source':imp['source'],'note':'base native full-campus map; native gameplay/visual route tests required'})
 write('full_assembly_result.json',counts);u.log('QINGFU_CAMPUS_SAVED '+str(counts))
try:main()
except Exception:(M/'full_assembly_error.txt').write_text(traceback.format_exc());raise
