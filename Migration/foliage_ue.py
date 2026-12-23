import unreal as u,json,math,gc,traceback,collections,re
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'; F=M/'FoliageKit'
AL=u.EditorAssetLibrary;lib=u.MaterialEditingLibrary;ms=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);reg=u.AssetRegistryHelpers.get_asset_registry();assets=u.AssetToolsHelpers.get_asset_tools()
levels=u.get_editor_subsystem(u.LevelEditorSubsystem); A=u.get_editor_subsystem(u.EditorActorSubsystem);E=u.get_editor_subsystem(u.UnrealEditorSubsystem)
V=u.Vector;dest='/Game/Qingfu/Blender/Foliage'; matfolder=dest+'/Shared'
def inspect_assets(path,cls):
 return {str(a.asset_name):str(a.package_name) for a in reg.get_assets_by_path(path,recursive=True) if str(a.asset_class_path.asset_name)==cls}
def importpart(name):
 folder=dest+'/'+name
 found=inspect_assets(folder,'StaticMesh')
 if not found:
  task=u.AssetImportTask()
  for k,val in dict(filename=str(F/(name+'.glb')),destination_path=folder,automated=True,save=True,replace_existing=False).items():task.set_editor_property(k,val)
  assets.import_asset_tasks([task]);found=inspect_assets(folder,'StaticMesh')
 if len(found)!=1:raise RuntimeError(f'{name} returned {found}')
 return u.load_asset(next(iter(found.values()))),inspect_assets(folder,'Texture2D')
def mkmat(name,tx=None):
 path=matfolder+'/'+name
 if AL.does_asset_exist(path):return u.load_asset(path)
 AL.make_directory(matfolder);m=assets.create_asset(name,matfolder,u.Material,u.MaterialFactoryNew())
 m.set_editor_property('two_sided',True)
 def ex(c,x,y):return lib.create_material_expression(m,c,x,y)
 def edge(a,ao,b,bi):lib.connect_material_expressions(a,ao,b,bi)
 def prop(a,ao,b):lib.connect_material_property(a,ao,b)
 tcs=[]
 for i in range(3):
  per=ex(u.MaterialExpressionPerInstanceCustomData,-1010,i*105)
  per.set_editor_property('data_index',i);per.set_editor_property('const_default_value',1.)
  tcs.append(per)
 xy=ex(u.MaterialExpressionAppendVector,-800,60);edge(tcs[0],'',xy,'A');edge(tcs[1],'',xy,'B')
 rgb=ex(u.MaterialExpressionAppendVector,-580,90);edge(xy,'',rgb,'A');edge(tcs[2],'',rgb,'B')
 interp=ex(u.MaterialExpressionVertexInterpolator,-400,90);edge(rgb,'',interp,'')
 mul=ex(u.MaterialExpressionMultiply,-130,0);edge(interp,'',mul,'B')
 if tx:
  m.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED);m.set_editor_property('opacity_mask_clip_value',.29)
  col=ex(u.MaterialExpressionTextureSample,-730,-280);col.set_editor_property('texture',u.load_asset(tx[0]))
  normal=ex(u.MaterialExpressionTextureSample,-470,350);normal.set_editor_property('texture',u.load_asset(tx[1]));normal.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
  prop(col,'A',u.MaterialProperty.MP_OPACITY_MASK);prop(normal,'RGB',u.MaterialProperty.MP_NORMAL);edge(col,'RGB',mul,'A')
 else:
  vc=ex(u.MaterialExpressionVertexColor,-550,-170);edge(vc,'RGB',mul,'A')
 prop(mul,'',u.MaterialProperty.MP_BASE_COLOR)
 r=ex(u.MaterialExpressionConstant,-150,230);r.set_editor_property('r',.91);prop(r,'',u.MaterialProperty.MP_ROUGHNESS)
 if hasattr(lib,'set_material_usage'):lib.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
 lib.recompile_material(m);AL.save_loaded_asset(m,False);return m
def meshes():
 near=mkmat('M_LeafSolid_InstanceRGB');result={}
 for k in range(2):
  base=f'QF_Foliage_Crown{k}'; lod=[]
  for i in range(4):
   m,tex=importpart(base+(f'_LOD{i}' if i else ''));m.modify()
   ns=m.get_editor_property('nanite_settings')
   if ns.get_editor_property('enabled'):ns.set_editor_property('enabled',False);ms.set_nanite_settings(m,ns,True)
   if i<2:mt=near
   else:
    col=next((v for n,v in tex.items() if 'color' in n.lower()),None)
    norm=next((v for n,v in tex.items() if 'normal' in n.lower()),None)
    if not col or not norm:raise RuntimeError(f'Missing mapped textures: {tex}')
    mt=mkmat(f'M_LeafMasked{k}_InstanceRGB',(col,norm))
   m.set_material(0,mt);AL.save_loaded_asset(m,False);lod.append(m)
  # Copy actual authored LOD geometry; source LOD2-3 use masked textures. No overlapping independent distance actors.
  for i in range(1,4):
   if ms.get_lod_count(lod[0])<=i:
    got=ms.set_lod_from_static_mesh(lod[0],i,lod[i],0,True)
    if got!=i:raise RuntimeError(f'Could not set LOD {i}: {got}')
  lod[0].modify();lod[0].set_material(0,near)
  slots=lod[0].get_editor_property('static_materials')
  masked=mkmat(f'M_LeafMasked{k}_InstanceRGB')
  mi=next((i for i,m in enumerate(slots) if m.get_editor_property('material_interface')==masked),None)
  if mi is None:
   item=u.StaticMaterial();item.set_editor_property('material_interface',masked);item.set_editor_property('material_slot_name','MaskedLeaves');slots.append(item);lod[0].set_editor_property('static_materials',slots);mi=len(slots)-1
  for i in range(4):ms.set_lod_material_slot(lod[0],0 if i<2 else mi,i,0)
  if not ms.set_lod_screen_sizes(lod[0],[1.0,.18,.055,.018]):raise RuntimeError('Screen size gate')
  if ms.get_lod_count(lod[0])!=4:raise RuntimeError('Not four LODs')
  AL.save_loaded_asset(lod[0],False);result[base]=lod[0]
 return result
def apply(worldpath,output,allrows,model,pilot):
 if AL.does_asset_exist(output):raise RuntimeError('Refuse to overwrite '+output)
 if not levels.load_level(worldpath):raise RuntimeError('Could not load '+worldpath)
 selected=set(json.loads((F/'north-plaza-pilot.json').read_text(encoding='utf8'))['oldProxyAabbIntersects']) if pilot else None
 rows=[r for i,r in enumerate(allrows) if selected is None or i in selected]
 expected=88 if pilot else 5863
 if len(rows)!=expected:raise RuntimeError('Wrong number of replacement rows')
 labelset={'QF_Surface_478','QF_Surface_504','QF_Surface_505'} if pilot else {'QF_M1758','QF_M1801','QF_M1802'}
 sources=[a for a in A.get_all_level_actors() if a.get_actor_label() in labelset]
 if len(sources)!=(2 if pilot else 3):
  # Pilot does not include the old poplar offsite, so only surface 504 and 505 exist.
  if not (pilot and {s.get_actor_label() for s in sources}=={'QF_Surface_478','QF_Surface_504','QF_Surface_505'}):raise RuntimeError('Unexpected crown source actors: '+str([s.get_actor_label() for s in sources]))
 groups=collections.defaultdict(list)
 for r in rows:
  t=u.Transform();xx,yy,zz=r['translation'];yy+=5950 if pilot else 0
  t.translation=V(xx,yy,zz);t.rotation=u.Quat(*r['rotation']);t.scale3d=V(*r['scale'])
  groups[(r['prototype'],int(math.floor(xx/5000)),int(math.floor(yy/5000)))].append((t,r['rgba']))
 cls=u.load_class(None,'/Script/ReturnToQingfuUE.QingfuInstances')
 for (n,x,y),rr in groups.items():
  a=A.spawn_actor_from_class(cls,V(x*5000+2500,y*5000+2500,0));a.set_actor_label(f'QF_BLD_Leaf_{n}_{x}_{y}');a.modify();a.set_actor_enable_collision(False)
  c=a.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent);c.modify();c.set_static_mesh(model[n]);c.set_collision_profile_name('NoCollision',True)
  if hasattr(c,'set_num_custom_data_floats'):c.set_num_custom_data_floats(4)
  else:c.set_editor_property('num_custom_data_floats',4)
  c.add_instances([t for t,col in rr],False,True,False)
  for i,(t,col) in enumerate(rr):
   for channel,cc in enumerate(col):c.set_custom_data_value(i,channel,cc,i==len(rr)-1 and channel==3)
  if c.get_instance_count()!=len(rr):raise RuntimeError('Not all foliage instances placed')
 # Hide only after the exact replacement rows validate.
 for a in sources:
  a.modify();a.set_actor_hidden_in_game(True);a.set_actor_enable_collision(False)
  for c in a.get_components_by_class(u.StaticMeshComponent):c.modify();c.set_visibility(False,True);c.set_cast_shadow(False)
 if not u.EditorLoadingAndSavingUtils.save_map(E.get_editor_world(),output):raise RuntimeError('Cannot create '+output)
 return {'map':output,'rows':len(rows),'native_batches':len(groups),'old_proxies_hidden':[s.get_actor_label() for s in sources]}
def main():
 md=meshes();rows=json.loads((F/'foliage-instances.json').read_text(encoding='utf8'))
 rep={'pilot':apply('/Game/Qingfu/Maps/NorthPlazaPlayable','/Game/Qingfu/Maps/NorthPlazaFoliage',rows,md,True)}
 (M/'foliage_ue_pilot.json').write_text(json.dumps(rep,indent=2),encoding='utf8')
 # Full-map pass is separate: run only after the pilot draw and instance/colour checks.
try:main()
except Exception:(M/'foliage_ue_error.txt').write_text(traceback.format_exc());raise
