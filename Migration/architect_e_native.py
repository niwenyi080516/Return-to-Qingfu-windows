from pathlib import Path
import unreal as u,json
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
s=(M/'architect_ue_full.py').read_text(encoding='utf8').replace("D=M/'ArchitectureA'/'output'","D=M/'ArchitectureE'/'output'").replace("S='/Game/Qingfu/Maps/CampusDesktop_Blender';T='/Game/Qingfu/Maps/CampusDesktop_BlenderArchitecture'","S='/Game/Qingfu/Maps/CampusDesktop_Blender_Fixtures';T='/Game/Qingfu/Maps/CampusDesktop_Blender_Landmarks'").replace("sections=['Shell','AdditionalRoof','Sculpt','Structure']","sections=['AccessLandmarks']").replace('==1144 and len(prepared)==907','==113 and len(prepared)==110').replace('architecture_progress.json','architecture_e_progress.json').replace('architecture_ue_error.txt','architecture_e_error.txt')
# A subset are frozen dynamic source nodes that are render-only fallback until runtime controller owns same actor.
exec(s)
