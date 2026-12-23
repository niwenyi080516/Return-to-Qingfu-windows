# -*- coding: utf-8 -*-
from pathlib import Path
import json,unreal as u,traceback,collections,hashlib
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
A=u.EditorAssetLibrary;E=u.MaterialEditingLibrary; L=u.get_editor_subsystem(u.LevelEditorSubsystem); AS=u.get_editor_subsystem(u.EditorActorSubsystem)
R='/Game/Qingfu/PhysicalFinishV2'; SRC='/Game/Qingfu/Maps/CampusDesktop_Blender_Final';DST='/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish'
plan=json.loads((M/'world_finishes_plan.json').read_text(encoding='utf8'));catalog=json.loads((M/'LookdevR1/QFLookdev121/palette.json').read_text())
traits={'Iron':'Cast','Coating':'Powder','Alloy':'Cast','Wood':'Timber','Bin':'Powder','Brick':'Brick','Asphalt':'Asphalt','Paver':'Paver','Roof':'Ceramic','Mineral':'Mineral','Bark':'Bark','Rubber':'EPDM'}
own={};mats={};counts=collections.Counter();families=collections.Counter(); examples={};created=0
def record(key,obj): (M/key).write_text(json.dumps(obj,indent=2,ensure_ascii=False,default=str),encoding='utf8')
def req(v,key):
 if not v:raise RuntimeError(str(key))
 return v
def node(m,k,x,y,**kv):
 n=req(E.create_material_expression(m,getattr(u,'MaterialExpression'+k),x,y),k)
 for a,v in kv.items(): n.set_editor_property(a,v)
 return n
def link(a,aa,b,bb):req(E.connect_material_expressions(a,aa,b,bb),(a,aa,b,bb))
def output(x,o,p):req(E.connect_material_property(x,o,p),p)
def shader(src,vc,grain):
 old=src.get_path_name(); key=(old,vc,grain)
 if key in own:return own[key]
 if not vc and not grain:return src
 nm=src.get_name();sfx=('V' if vc else 'S')+('G' if grain else 'P'); dest=R+'/Masters/'+nm+'_'+sfx
 if A.does_asset_exist(dest):ret=u.load_asset(dest)
 else:
  ret=req(A.duplicate_asset(old,dest),dest)
 if str(A.get_metadata_tag(ret,'QFPhysical'))=='v2b':own[key]=ret;return ret
 if isinstance(src,u.MaterialInstanceConstant):
  up=src.get_editor_property('parent');req(up,old);E.set_material_instance_parent(ret,shader(up,vc,grain));E.update_material_instance(ret)
 else:
  pp=u.MaterialProperty
  if vc:
   v=node(ret,'VertexColor',-1300,-1230); fg=node(ret,'VectorParameter',-1300,-1450,parameter_name='BaseColorFactor',default_value=u.LinearColor(1,1,1,1));z=node(ret,'Multiply',-930,-1340);link(v,'RGB',z,'A');link(fg,'RGB',z,'B');output(z,'',pp.MP_BASE_COLOR)
  if grain:
   inp=req(E.get_material_property_input_node(ret,pp.MP_ROUGHNESS),'existing Roughness output');outname=str(E.get_material_property_input_node_output_name(ret,pp.MP_ROUGHNESS));outname='' if outname=='None' else outname
   wp=node(ret,'WorldPosition',-1760,1200);pro=[]
   for i,tup in enumerate([(1,0,.43),(0,1,.76)]):
    t=node(ret,'Constant3Vector',-1750,1400+i*170,constant=u.LinearColor(*tup,1));d=node(ret,'DotProduct',-1490,1300+i*160);link(wp,'',d,'A');link(t,'',d,'B');pro.append(d)
   uv=node(ret,'AppendVector',-1270,1370);link(pro[0],'',uv,'A');link(pro[1],'',uv,'B')
   scale=node(ret,'ScalarParameter',-1240,1560,parameter_name='QF_InvCm',default_value=.025)
   uv2=node(ret,'Multiply',-1020,1350);link(uv,'',uv2,'A');link(scale,'',uv2,'B')
   t0=req(u.load_asset('/Game/QF_Lookdev121_v1/Tiles/T_Timber_Masks'),'Timber tile');t=node(ret,'TextureSampleParameter2D',-810,1280,parameter_name='QF_Grain',texture=t0,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS);link(uv2,'',t,'UVs')
   mu=node(ret,'ScalarParameter',-830,1550,parameter_name='QF_Mean',default_value=.64);sub=node(ret,'Subtract',-560,1330);link(t,'G',sub,'A');link(mu,'',sub,'B')
   amp=node(ret,'ScalarParameter',-570,1510,parameter_name='QF_Response',default_value=.7);sc=node(ret,'Multiply',-360,1320);link(sub,'',sc,'A');link(amp,'',sc,'B')
   total=node(ret,'Add',-130,1300);link(inp,outname,total,'A');link(sc,'',total,'B');s=node(ret,'Saturate',55,1280);link(total,'',s,'');output(s,'',pp.MP_ROUGHNESS)
  for use in [u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES,u.MaterialUsage.MATUSAGE_NANITE]:E.set_base_material_usage(ret,use,True)
  E.recompile_material(ret)
 A.set_metadata_tag(ret,'QFPhysical','v2b');req(A.save_loaded_asset(ret,False),dest);own[key]=ret;return ret
def instance(key):
 global created
 if key in mats:return mats[key]
 v=plan['variants'][key];src=u.load_asset(v['original']);fam=v['family'];kind=traits.get(fam);vc=v['vertex'];grain=bool(v['detail'] and kind and (fam!='Mineral' or not v['normal']))
 if vc:req(not v['baseTexture'],'texture+vertex requires original image')
 dest=R+'/MI/MI_'+fam+'_'+key
 if A.does_asset_exist(dest):q=u.load_asset(dest)
 else:q=req(A.duplicate_asset(src.get_path_name(),dest),dest)
 if str(A.get_metadata_tag(q,'QFPhysical'))!='v2b':
  parent=src.get_editor_property('parent')
  if vc or grain:E.set_material_instance_parent(q,shader(parent,vc,grain))
  rough=v['rough'];metal=v['metal']
  if v['originalMetal']>.48 and fam not in ['Glass','Wood','Opal','Asphalt','Rubber','Coating','Bin','Plants']:metal=max(metal,v['originalMetal'])
  for a,b in [('RoughnessFactor',rough),('MetallicFactor',metal)]:req(E.set_material_instance_scalar_parameter_value(q,a,b),dest+a)
  if grain:
   info=catalog[kind];tex=req(u.load_asset('/Game/QF_Lookdev121_v1/Tiles/'+info['masks']),kind);req(E.set_material_instance_texture_parameter_value(q,'QF_Grain',tex),dest+' texture')
   for a,b in [('QF_InvCm',1/info['period_cm'][0]),('QF_Mean',info['roughness_mean']),('QF_Response',.8 if fam in ['Wood','Mineral','Brick','Asphalt'] else .48)]:req(E.set_material_instance_scalar_parameter_value(q,a,b),a)
  for use in [u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES,u.MaterialUsage.MATUSAGE_NANITE]:E.set_material_usage_override(q,use,True,True)
  E.update_material_instance(q);A.set_metadata_tag(q,'QFPhysical','v2b');req(A.save_loaded_asset(q,False),dest);created+=1
 mats[key]=q
 return q
def go():
 req(L.load_level(SRC),SRC);req(L.save_current_level_as(DST) if hasattr(L,'save_current_level_as') else u.EditorLoadingAndSavingUtils.save_map(u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(),DST),DST)
 req(L.load_level(DST),DST)
 for actor in AS.get_all_level_actors():
  if actor.get_editor_property('hidden'):continue
  for c in actor.get_components_by_class(u.StaticMeshComponent):
   mesh=c.get_editor_property('static_mesh')
   if not mesh or not c.get_editor_property('visible') or c.get_editor_property('hidden_in_game'):continue
   counts['audited_components']+=1
   for slot,key in plan['meshes'].get(mesh.get_path_name(),[]):
    v=plan['variants'][key];old=c.get_material(slot)
    if not old or old.get_path_name()!=v['original']:counts['preserved_component_overrides']+=1;continue
    mat=instance(key);actor.modify();c.modify();c.set_material(slot,mat);req(c.get_material(slot)==mat,c.get_name())
    counts['applied_slots']+=1;families[v['family']]+=1
    if v['vertex']:counts['vertex_slots']+=1
    if mesh.get_name() in ['QF_M1803','QF_M1804','QF_M1805','QF_M1806','QF_M1807','QF_M2156']:examples[mesh.get_name()]=[actor.get_actor_label(),mat.get_path_name()]
  if counts['audited_components']%60==0:record('physical_finish_progress.json',[counts,len(mats),len(own)])
 req(len(examples)==6,examples);req(L.save_current_level(),DST)
 record('physical_finish_application.json',dict(map=DST,counts=counts,families=families,createdOrResumedVariants=len(mats),authoredMasters=len(own),examples=examples))
try: go()
except Exception: (M/'physical_finish_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
