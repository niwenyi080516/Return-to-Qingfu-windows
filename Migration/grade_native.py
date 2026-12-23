from pathlib import Path
import unreal as u
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
s=(M/'roads_native.py').read_text(encoding='utf8').replace("'RoadsR2'","'GradeR4'").replace('QFR_RoadNear','QFD_FacilityNear').replace('QFR_RoadFar','QFD_FacilityFar').replace("replace('QFR_M','QF_M')","replace('QFD_M','QF_M')").replace('len(skip)==40','len(skip)==63').replace('native_prototypes=40','native_prototypes=63').replace("'Roads'+str(level)","'Grade'+str(level)").replace("src='/Game/Qingfu/Maps/CampusDesktop_Blender_Hedgerows';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Roads'","src='/Game/Qingfu/Maps/CampusDesktop_Blender_Meadows';out='/Game/Qingfu/Maps/CampusDesktop_Blender_Final'").replace('roads_native_result.json','grade_native_result.json').replace('roads_native_error.txt','grade_native_error.txt')
exec(s)

