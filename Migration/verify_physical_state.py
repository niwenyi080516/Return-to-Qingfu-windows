# -*- coding: utf-8 -*-
from pathlib import Path
import json,unreal as u,collections,traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
R='/Game/Qingfu/PhysicalFinishV2';A=u.EditorAssetLibrary;E=u.MaterialEditingLibrary;L=u.get_editor_subsystem(u.LevelEditorSubsystem);AS=u.get_editor_subsystem(u.EditorActorSubsystem);P=u.MaterialProperty
def go():
 dst='/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish';assert L.load_level(dst);assets=set();mods=set();graph={};furn={};counts=collections.Counter();bad=[]
 for actor in AS.get_all_level_actors():
  if actor.get_editor_property('hidden'):continue
  for c in actor.get_components_by_class(u.StaticMeshComponent):
   mesh=c.get_editor_property('static_mesh')
   if not mesh or not c.get_editor_property('visible') or c.get_editor_property('hidden_in_game'):continue
   counts['components']+=1;assets.add(mesh.get_path_name())
   for idx,mat in enumerate(c.get_materials()):
    if not mat:bad.append([actor.get_actor_label(),idx,'unassigned']);continue
    path=mat.get_path_name();mods.add(path)
    if path.startswith(R):
     counts['physical_componentslots']+=1
     if path not in graph:
      base=mat.get_base_material();bc=E.get_material_property_input_node(base,P.MP_BASE_COLOR);ro=E.get_material_property_input_node(base,P.MP_ROUGHNESS)
      graph[path]=[base.get_path_name(),bc.get_class().get_name() if bc else None,ro.get_class().get_name() if ro else None]
     if isinstance(c,u.InstancedStaticMeshComponent) and not E.has_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES):bad.append([mesh.get_name(),path,'HISM'])
    nm=mesh.get_name()
    if nm in ['QF_M1803','QF_M1804','QF_M1805','QF_M1806','QF_M1807'] or (nm.startswith('QF_M') and nm[4:].isdigit() and 2153<=int(nm[4:])<=2169):
     base=mat.get_base_material();bc=E.get_material_property_input_node(base,P.MP_BASE_COLOR)
     adjacent=[v.get_class().get_name() for v in E.get_inputs_for_material_expression(base,bc)] if bc else []
     furn[nm]=[path,adjacent];assert path.startswith(R) and 'MaterialExpressionVertexColor' in adjacent,(nm,path,adjacent)
 for name in ['Player','Ni','Wang']:
  new=u.load_asset(R+'/Characters/M_QF_Weave_'+name);tex=E.get_material_property_input_node(new,P.MP_NORMAL);assert tex and ('TextureSample' in tex.get_class().get_name() or 'MaterialFunctionCall' in tex.get_class().get_name())
 assert len(furn)==22 and len(assets)==1745 and not bad[:1],(len(furn),len(assets),bad[:12])
 result=dict(map=dst,audited_component_mesh_types=len(assets),effective_mat_ids=len(mods),physical_mat_ids=len(graph),counts=counts,street_fixtures=furn,unassigned_or_usage_failures=bad,original_map_and_geometry_retained=True)
 import runpy
 reader=runpy.run_path(str(M/'physical_layout_check.py'))['world_signature'];current=reader()
 assert L.load_level('/Game/Qingfu/Maps/CampusDesktop_Blender_Final');original=reader();assert current==original,(current,original)
 result['native_layout_compare']={'candidate':current,'v1_previous':original,'exact_match_at_1e_4':True}
 (M/'physical_finish_disk_verified.json').write_text(json.dumps(result,indent=2),encoding='utf8')
try:go()
except Exception:(M/'physical_disk_error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
