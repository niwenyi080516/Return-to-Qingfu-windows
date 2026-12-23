from pathlib import Path
import unreal as u, json, runpy, traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
def main():
 ns={};exec((M/'foliage_ue.py').read_text(encoding='utf8').split('def main():')[0],ns)
 md={n:ns['importpart'](n)[0] for n in ('QF_Foliage_Crown0','QF_Foliage_Crown1')}
 for sm in md.values(): assert ns['ms'].get_lod_count(sm)==4
 rows=json.loads((M/'FoliageKit'/'foliage-instances.json').read_text(encoding='utf8'))
 out=ns['apply']('/Game/Qingfu/Maps/CampusDesktop','/Game/Qingfu/Maps/CampusDesktop_Blender',rows,md,False)
 (M/'foliage_full_result.json').write_text(json.dumps(out,indent=2),encoding='utf8')
try:main()
except Exception:(M/'foliage_full_error.txt').write_text(traceback.format_exc());raise
runpy.run_path(str(M/'fix_bound_motions.py'),run_name='__main__')
