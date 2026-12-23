# -*- coding: utf-8 -*-
import unreal as u,json,traceback,re,collections
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
R='/Game/Qingfu/PhysicalFinishV2';Map='/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish'
A=u.EditorAssetLibrary;E=u.MaterialEditingLibrary;L=u.get_editor_subsystem(u.LevelEditorSubsystem);AS=u.get_editor_subsystem(u.EditorActorSubsystem);P=u.MaterialProperty
def req(x,s):
 if not x: raise RuntimeError(str(s))
 return x
def node(m,k,x,y,**props):
 n=req(E.create_material_expression(m,getattr(u,'MaterialExpression'+k),x,y),k)
 for k,v in props.items():n.set_editor_property(k,v)
 return n
def link(a,aa,b,bb):req(E.connect_material_expressions(a,aa,b,bb),(aa,bb))
def out(a,aa,p):req(E.connect_material_property(a,aa,p),p)
def clone(src,dst):
 return u.load_asset(dst) if A.does_asset_exist(dst) else req(A.duplicate_asset(src.get_path_name(),dst),dst)
def cloth():
 dest=R+'/Characters';tpath=dest+'/QF_Uniform_Weave_DX'
 if not A.does_asset_exist(tpath):
  t=u.AssetImportTask()
  for k,b in dict(filename=str(M/'QF_Uniform_Weave_DX.png'),destination_path=dest,destination_name='QF_Uniform_Weave_DX',automated=True,replace_existing=False,save=False).items():t.set_editor_property(k,b)
  u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
 texture=req(u.load_asset(tpath),tpath);texture.set_editor_property('srgb',False);texture.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);texture.set_editor_property('flip_green_channel',False);req(A.save_loaded_asset(texture,False),tpath)
 rec={}
 for person in ['Player','Ni','Wang']:
  old='/Game/Qingfu/Characters/R2/'+person+'/M_QF_'+person+'_Uniform';src=req(u.load_asset(old),old)
  name='M_QF_Weave_'+person;mat=clone(src,dest+'/'+name)
  if str(A.get_metadata_tag(mat,'QFPhysical'))!='weave-v2':
   if isinstance(mat,u.MaterialInstanceConstant):
    raise RuntimeError('Uniform is MI, preserve parameters and use a material parent clone instead: '+old)
   req(isinstance(mat,u.Material),(old,type(mat)))
   al=req(E.get_material_property_input_node(mat,P.MP_BASE_COLOR),'original uniform pigment')
   # Knitted sports fabric repeat over the original UV atlas; mips flatten the subpixel weave at a distance.
   uv=node(mat,'TextureCoordinate',-980,720,u_tiling=86.,v_tiling=86.);s=node(mat,'TextureSample',-720,720,texture=texture,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL);link(uv,'',s,'UVs')
   oldN=E.get_material_property_input_node(mat,P.MP_NORMAL)
   if oldN:
    oldPin=str(E.get_material_property_input_node_output_name(mat,P.MP_NORMAL));oldPin='' if oldPin=='None' else oldPin
    fn=req(u.load_asset('/Engine/Functions/Engine_MaterialFunctions02/Utility/BlendAngleCorrectedNormals'),'Blended normal library')
    mix=node(mat,'MaterialFunctionCall',-440,700,material_function=fn);link(oldN,oldPin,mix,'BaseNormal');link(s,'RGB',mix,'AdditionalNormal');out(mix,'',P.MP_NORMAL)
   else:out(s,'RGB',P.MP_NORMAL)
   k=node(mat,'Constant',-490,960,r=.82);out(k,'',P.MP_ROUGHNESS);z=node(mat,'Constant',-490,1060,r=0.);out(z,'',P.MP_METALLIC)
   E.set_base_material_usage(mat,u.MaterialUsage.MATUSAGE_SKELETAL_MESH,True);E.recompile_material(mat);A.set_metadata_tag(mat,'QFPhysical','weave-v2');req(A.save_loaded_asset(mat,False),old)
  rec[person]=mat.get_path_name()
 return rec
def role(mesh):
 if 'Band' in mesh:return 'Paint'
 if 'WellPaved' in mesh:return 'Paver'
 if 'WellSoil' in mesh:return 'Soil'
 if any(s in mesh for s in ['Bole','Bough','Wood']):return 'Bark'
 if any(s in mesh for s in ['Botany_Flower','Meadow','Lawn','Crown','Rose','Shrub','Crabapple','Needles','Hedge']):return 'Foliage'
 return None
def special(src,typ):
 dest=R+'/Plants/'+src.get_name()+'_'+typ;m=clone(src,dest)
 if str(A.get_metadata_tag(m,'QFPhysical'))=='botany-v2':return m
 req(isinstance(m,u.Material),(m.get_name(),type(m)));a=req(E.get_material_property_input_node(m,P.MP_BASE_COLOR),'existing plant colors');pin=str(E.get_material_property_input_node_output_name(m,P.MP_BASE_COLOR));pin='' if pin=='None' else pin
 if typ=='Foliage':
  # Blend exposed leaves and interior/callused buds from the authored pigmentation, with no extra texture cost.
  v=node(m,'VertexColor',-880,690);d=node(m,'DotProduct',-640,700);wt=node(m,'Constant3Vector',-880,845,constant=u.LinearColor(.21,.72,.07,0));link(v,'RGB',d,'A');link(wt,'',d,'B')
  rough=node(m,'LinearInterpolate',-370,760,const_a=.79,const_b=.58);link(d,'',rough,'Alpha');out(rough,'',P.MP_ROUGHNESS)
  # Colored thin-leaf transmission; only apply to actual foliage faces, not timber or tree wells.
  if m.get_editor_property('blend_mode') in [u.BlendMode.BLEND_OPAQUE,u.BlendMode.BLEND_MASKED]:
   m.set_editor_property('two_sided',True);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
   tx=node(m,'Multiply',-260,1080,const_b=.14);link(a,pin,tx,'A');out(tx,'',P.MP_SUBSURFACE_COLOR)
 else:
  rough=node(m,'Constant',-350,760,r={'Paint':.58,'Bark':.91,'Paver':.84,'Soil':.96}[typ]);out(rough,'',P.MP_ROUGHNESS)
 for use in [u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES,u.MaterialUsage.MATUSAGE_NANITE]:E.set_base_material_usage(m,use,True)
 E.recompile_material(m);A.set_metadata_tag(m,'QFPhysical','botany-v2');req(A.save_loaded_asset(m,False),dest);return m
def go():
 assert (M/'physical_finish_application.json').is_file()
 req(L.load_level(Map),Map);report={'characters':{},'botany_components':{},'metallic_gloss_preserved':0};report['characters']=cloth()
 variants=json.loads((M/'world_finishes_plan.json').read_text(encoding='utf8'))['variants']
 for key,v in variants.items():
  if v['family']!='Mineral' or not v['normal'] or (v['originalRough']>=.52 and v['originalMetal']<.4):continue
  dest=R+'/MI/MI_Mineral_'+key
  if not A.does_asset_exist(dest):continue
  ob=u.load_asset(dest);E.set_material_instance_scalar_parameter_value(ob,'RoughnessFactor',v['originalRough']);E.set_material_instance_scalar_parameter_value(ob,'MetallicFactor',v['originalMetal']);E.update_material_instance(ob);req(A.save_loaded_asset(ob,False),dest);report['metallic_gloss_preserved']+=1
 used={};counts=collections.Counter()
 for actor in AS.get_all_level_actors():
  if actor.get_editor_property('hidden'):continue
  for c in actor.get_components_by_class(u.StaticMeshComponent):
   mesh=c.get_editor_property('static_mesh')
   if not mesh or not c.get_editor_property('visible') or c.get_editor_property('hidden_in_game'):continue
   typ=role(mesh.get_name())
   if not typ:continue
   for i,src in enumerate(c.get_materials()):
    if not src:continue
    q=src.get_path_name()
    if not (q.startswith('/Game/Qingfu/Blender/Plants/M_PlantVertexAlbedo') or q.startswith('/Game/Qingfu/Blender/Foliage/Shared/M_Leaf')):continue
    key=(q,typ)
    if key not in used:used[key]=special(src,typ)
    actor.modify();c.modify();c.set_material(i,used[key]);req(c.get_material(i)==used[key],mesh.get_name());counts[typ]+=1
 req(L.save_current_level(),Map);report['botany_components']=counts;report['botany_variants']=[v.get_path_name() for v in used.values()];(M/'physical_finish_special_report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
try:go()
except Exception:(M/'physical_special_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
