from pathlib import Path
import runpy,unreal as u,traceback,json,gc,time
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
steps=[('specimen_native.py','specimen_native_result.json'),('fixtures_native.py','fixtures_native_result.json'),('architect_e_native.py','architecture_e_progress.json'),('meadow_native.py','meadow_native_result.json'),('grade_native.py','grade_native_result.json')]
result={'started':time.time(),'done':[]}
def save(): (M/'final_blender_native_progress.json').write_text(json.dumps(result,indent=2),encoding='utf8')
for name,artifact in steps:
 try:
  result['current']=name;save();p=M/artifact if artifact else None
  confirmed=(p is not None and p.exists() and json.loads(p.read_text(encoding='utf8')).get('completed',True))
  if not confirmed:runpy.run_path(str(M/name),run_name='__main__')
  result['done'].append(name);save();gc.collect();u.SystemLibrary.collect_garbage()
 except Exception:
  result['blocked']=name;result['error']=traceback.format_exc();save();raise
result['complete']=True;save()

