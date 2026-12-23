# -*- coding: utf-8 -*-
from pathlib import Path
import sys,os,time,subprocess,json,traceback
M=Path(__file__).resolve().parent;P=M.parent;mode=sys.argv[1]
def save(x): (M/'physical_release_stage.json').write_text(json.dumps(x),encoding='utf8')
def check(file):
 x=M/file
 if not x.is_file():raise RuntimeError(str(x))
 return x
def run_script(n):
 py=Path(__file__).resolve().parent/n
 ue=Path('D:/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe')
 # Use short path for the project directory containing spaces in CLI -ExecutePythonScript.
 import ctypes
 buf=ctypes.create_unicode_buffer(8192);assert ctypes.windll.kernel32.GetShortPathNameW(str(py),buf,8192)>0
 script=buf.value.lower().replace('\\','/');log=str(M/(n.replace('.py','-native.log')))
 cp=subprocess.run([str(ue),str(P/'ReturnToQingfuUE.uproject'),'/Engine/Maps/Entry','-ExecutePythonScript='+script,'-RenderOffScreen','-Unattended','-NoSplash','-NoP4','-NoSound','-AbsLog='+log],cwd=P,creationflags=subprocess.CREATE_NO_WINDOW,timeout=900)
 assert cp.returncode==0,(n,cp.returncode);return True
def call(script,*args):
 cmd=[sys.executable,'-X','utf8',str(M/script),*args];r=subprocess.run(cmd,cwd=P,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0,cmd
def finish():
 if mode=='special':
  limit=time.time()+2400
  while not (M/'physical_finish_application.json').is_file():
   assert time.time()<limit,'base pass took unusually long'
   if (M/'physical_finish_error.txt').is_file():raise RuntimeError((M/'physical_finish_error.txt').read_text())
   time.sleep(5)
  time.sleep(15);save({'stage':'native:cloth+foliage'});run_script('finish_special_surfaces.py');check('physical_finish_special_report.json')
  save({'stage':'independent fresh UE load and material graph verification'});run_script('verify_physical_state.py');check('physical_finish_disk_verified.json');save({'stage':'serialized complete, ready to package'})
 elif mode=='pack':
  check('physical_finish_disk_verified.json')
  d=P/'Config/DefaultEngine.ini';s=d.read_text(encoding='utf-8-sig');old='GameDefaultMap=/Game/Qingfu/Maps/CampusDesktop_Blender_Final.CampusDesktop_Blender_Final';new='GameDefaultMap=/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish.CampusDesktop_Blender_PhysicalFinish'
  assert old in s or new in s
  if old in s:d.write_text(s.replace(old,new),encoding='utf8')
  save({'stage':'BuildCookRun Windows'});uat='D:/UE_5.9/Engine/Build/BatchFiles/RunUAT.bat'
  args=[uat,'BuildCookRun','-project='+str(P/'ReturnToQingfuUE.uproject'),'-noP4','-unattended','-utf8output','-platform=Win64','-clientconfig=Development','-build','-cook','-map=/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish','-stage','-pak','-iostore','-package','-archive','-archivedirectory='+str(P/'Builds/Campus-Physical-Finish-Windows'),'-UbtArgs=-MaxParallelActions=2 -CompilerVersion=14.50.35717']
  with (M/'package_physical_v2.log').open('w',encoding='utf8') as o:
   r=subprocess.run(args,cwd=P,stdout=o,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=3600)
  assert r.returncode==0,('UAT',r.returncode);save({'stage':'first actual packaged camera evidence'});call('run_material_photo.py','After','packaged');call('validate_physical_release.py');save({'stage':'packaged photos ready'})
 elif mode=='qa':
  save({'stage':'five fixed GPU routes'});call('run_packaged_qa.py','Campus-Physical-Finish-Windows');call('assemble_final_proof.py','--physical')
  save({'stage':'actual UI, sound and pause/exit'});call('run_native_ux_qa.py','--physical','--surface-final');save({'stage':'QA complete; desktop activation awaits visual signoff'})
try:finish()
except Exception as t:save({'stage':'blocked:'+mode,'error':traceback.format_exc()});raise
