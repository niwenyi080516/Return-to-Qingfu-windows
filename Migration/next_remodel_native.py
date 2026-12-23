from pathlib import Path
import runpy,unreal as u,traceback,json,gc,time
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
steps=[('r2_chars_native.py','r2_native_import.json'),('understory_native.py','understory_native_result.json'),('bole_native.py','bole_native_result.json'),('siteworks_native.py','siteworks_native_result.json'),('architect_ue_d.py','architecture_d_progress.json'),('hedgerows_native.py','hedgerows_native_result.json'),('roads_native.py','roads_native_result.json'),('lookdev_native.py',None)]
result={'started':time.time(),'done':[]}
def save(): (M/'full_remodel_native_progress.json').write_text(json.dumps(result,indent=2),encoding='utf8')
for name,artifact in steps:
 try:
  result['current']=name;save();p=M/artifact if artifact else None
  confirmed=(p is not None and p.exists() and json.loads(p.read_text(encoding='utf8')).get('completed',True))
  if not confirmed:runpy.run_path(str(M/name),run_name='__main__')
  result['done'].append(name);save();gc.collect();u.SystemLibrary.collect_garbage()
 except Exception:
  result['blocked']=name;result['error']=traceback.format_exc();save();raise
result['complete']=True;save()
