from pathlib import Path
import subprocess,sys
p=Path.cwd()
proj=str(p/'ReturnToQingfuUE.uproject')
engine=Path('D:/UE_5.9/Engine/Build/BatchFiles')
stage=sys.argv[1]
if stage=='pack':
 args=[str(engine/'RunUAT.bat'),'BuildCookRun','-project='+proj,'-noP4','-unattended','-utf8output','-platform=Win64','-clientconfig=Development','-build','-cook','-map=/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish','-stage','-pak','-iostore','-package','-archive','-archivedirectory='+str(p/'Builds/Campus-Global-Windows'),'-UbtArgs=-MaxParallelActions=3 -CompilerVersion=14.50.35717']
else:
 args=[str(engine/'Build.bat'),'ReturnToQingfuUE'+('Editor' if stage=='editor' else ''),'Win64','Development','-Project='+proj,'-WaitMutex','-MaxParallelActions=3','-CompilerVersion=14.50.35717']
with (p/'Saved'/('global-'+stage+'.log')).open('w') as f:
 sys.exit(subprocess.call(args,cwd=p,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW))
