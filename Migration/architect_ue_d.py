from pathlib import Path
import unreal as u,json,sys,runpy,os,traceback
M=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()/'Migration'
s=(M/'architect_ue_full.py').read_text(encoding='utf8')
# Reuse the same one-source/one-render-primitive transaction for the independent D cohort.
s=s.replace("D=M/'ArchitectureA'/'output'", "D=M/'ArchitectureD'/'output'").replace("S='/Game/Qingfu/Maps/CampusDesktop_Blender';T='/Game/Qingfu/Maps/CampusDesktop_BlenderArchitecture'","S='/Game/Qingfu/Maps/CampusDesktop_BlenderFacilities';T='/Game/Qingfu/Maps/CampusDesktop_Blender_Exterior'")
s=s.replace("sections=['Shell','AdditionalRoof','Sculpt','Structure']","sections=['Exterior']").replace('==1144 and len(prepared)==907','==176 and len(prepared)==163').replace('architecture_progress.json','architecture_d_progress.json').replace('architecture_ue_error.txt','architecture_d_error.txt')
exec(s)
