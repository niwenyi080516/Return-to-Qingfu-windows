from pathlib import Path
import json,collections,unreal as u,traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
def go():
 E=u.MaterialEditingLibrary;r=u.get_editor_subsystem(u.LevelEditorSubsystem);assert r.load_level('/Game/Qingfu/Maps/CampusDesktop_Blender_Final')
 A=u.get_editor_subsystem(u.EditorActorSubsystem);used={};mi={};near={};api={}
 for o in ['StaticMesh','StaticMeshEditorSubsystem','MeshDescription','StaticMeshDescription','GeometryScript_MeshVertexColorFunctions','GeometryScriptLibrary_MeshVertexColorFunctions','MaterialEditingLibrary']:
  cl=getattr(u,o,None);api[o]=[k for k in dir(cl) if any(x in k for x in ['color','vertex','description','input','source_model','parameter','usage'])] if cl else []
 for a in A.get_all_level_actors():
  if a.get_editor_property('hidden'):continue
  for c in a.get_components_by_class(u.StaticMeshComponent):
   mesh=c.get_editor_property('static_mesh')
   if not mesh or not c.get_editor_property('visible') or c.get_editor_property('hidden_in_game'):continue
   q=mesh.get_path_name()
   if q in used:continue
   row=dict(mesh=q,lods=mesh.get_num_lods(),label=a.get_actor_label(),source=str(mesh.get_editor_property('asset_import_data').get_first_filename()) if mesh.get_editor_property('asset_import_data') else '',slots=[])
   for slot in mesh.get_editor_property('static_materials'):
    mat=slot.get_editor_property('material_interface');mp=mat.get_path_name() if mat else None
    row['slots'].append([str(slot.get_editor_property('material_slot_name')),mp])
    if not mat or mp in mi:continue
    base=mat.get_base_material();rec={'base':base.get_path_name(),'inputs':{},'vectors':{},'scalars':{},'textures':{}}
    def walk(n,seen):
     if not n or n in seen:return
     seen.add(n)
     for k in E.get_inputs_for_material_expression(base,n):walk(k,seen)
    for k in ['BASE_COLOR','ROUGHNESS','METALLIC','NORMAL','OPACITY_MASK']:
     try:
      seen=set();walk(E.get_material_property_input_node(base,getattr(u.MaterialProperty,'MP_'+k)),seen)
      rec['inputs'][k]=[z.get_class().get_name() for z in seen]
     except Exception as e:rec['inputs'][k]=[str(e)]
    if isinstance(mat,u.MaterialInstanceConstant):
     for param in E.get_vector_parameter_names(mat):
      v=E.get_material_instance_vector_parameter_value(mat,param);rec['vectors'][str(param)]=[v.r,v.g,v.b,v.a]
     for param in E.get_scalar_parameter_names(mat):rec['scalars'][str(param)]=E.get_material_instance_scalar_parameter_value(mat,param)
     for param in E.get_texture_parameter_names(mat):
      t=E.get_material_instance_texture_parameter_value(mat,param);rec['textures'][str(param)]=t.get_path_name() if t else None
    mi[mp]=rec
   used[q]=row
 (M/'prop_shader_native_audit.json').write_text(json.dumps({'meshes':used,'materials':mi,'api':api},ensure_ascii=False),encoding='utf8')
try:go()
except:(M/'prop_shader_audit_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
