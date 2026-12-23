import unreal as u,struct,traceback,json
from pathlib import Path
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration';D=M/'PropProbe';D.mkdir(exist_ok=True)
def go():
 j=json.loads((M/'prop_shader_native_audit.json').read_text(encoding='utf8'));out={}
 for r in j['meshes'].values():
  n=r['mesh'].split('.')[-1]
  if n not in ['QF_M1803','QF_M1805','QF_M1806','QF_M2153']:continue
  sm=u.load_asset(r['mesh'])
  t=u.AssetExportTask();t.object=sm;t.filename=str(D/(n+'.fbx'));t.automated=True;t.prompt=False;t.replace_identical=True;t.exporter=u.StaticMeshExporterFBX();op=u.FbxExportOption();op.set_editor_property('ascii',True);op.set_editor_property('vertex_color',True);op.set_editor_property('level_of_detail',False);op.set_editor_property('collision',False);t.options=op;out[n]=bool(u.Exporter.run_asset_export_task(t))
  mat=u.load_asset(r['slots'][0][1]);lib=u.MaterialEditingLibrary;sw={}
  for k in lib.get_static_switch_parameter_names(mat):
   try:sw[str(k)]=lib.get_material_instance_static_switch_parameter_value(mat,k)
   except:pass
  out[n+'_switch']=sw
  out['asset_classes']=[k for k in dir(u) if ('MeshColor' in k or 'VertexColor' in k)]
 (D/'probe.json').write_text(json.dumps(out,indent=2),encoding='utf8')
try:go()
except:(D/'error.txt').write_text(traceback.format_exc(),encoding='utf8');raise
