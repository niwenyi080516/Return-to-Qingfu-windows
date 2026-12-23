from pathlib import Path
import unreal as u
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
s=(M/'roads_native.py').read_text(encoding='utf8').replace("'RoadsR2'","'FixturesR3'").replace('QFR_RoadNear','QFC_FacilityNear').replace('QFR_RoadFar','QFC_FacilityFar').replace("replace('QFR_M','QF_M')","replace('QFC_M','QF_M')").replace('len(skip)==40','len(skip)==34').replace('native_prototypes=40','native_prototypes=34').replace("'Roads'+str(level)","'Fixtures'+str(level)").replace("src='/Game/Qingfu/Maps/CampusDesktop_Blender_Hedgerows';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Roads'","src='/Game/Qingfu/Maps/CampusDesktop_Blender_Specimens';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Fixtures'").replace('roads_native_result.json','fixtures_native_result.json').replace('roads_native_error.txt','fixtures_native_error.txt')
exec(s)
