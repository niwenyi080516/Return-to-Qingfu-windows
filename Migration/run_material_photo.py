from pathlib import Path
import subprocess,sys,json,time,shutil
from PIL import Image
p=Path(__file__).resolve().parents[1];m=p/'Migration';label=sys.argv[1];assert label in ['Before','After','Proof'];tag=sys.argv[2] if len(sys.argv)>2 else 'editor'
map='/Game/Qingfu/Maps/CampusDesktop_Blender_Final' if label=='Before' else '/Game/Qingfu/Maps/CampusDesktop_Blender_PhysicalFinish'
if tag=='editor':
 exe=Path('D:/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe');args=[str(exe),str(p/'ReturnToQingfuUE.uproject'),map,'-game'];saved=p/'Saved'
else:
 archive=sys.argv[3] if len(sys.argv)>3 else 'Campus-Physical-Finish-Windows'
 b=p/'Builds'/archive/'Windows';exe=b/'ReturnToQingfuUE.exe';args=[str(exe)];saved=b/'ReturnToQingfuUE/Saved'
out=m/'Proof'/(('Global' if (len(sys.argv)>3 and sys.argv[3]=='Campus-Global-Windows') else 'PhysicalFinish'))/label;out.mkdir(parents=True,exist_ok=True);start=time.time()
args+=['-QFMaterialPhoto','-QFPhotoSet='+label,'-RenderOffScreen','-Unattended','-NoP4','-NoSplash','-NoSound','-windowed','-ForceRes','-ResX=1920','-ResY=1080','-ExecCmds=t.MaxFPS 30,t.IdleWhenNotForeground 0,r.ScreenPercentage 100','-AbsLog='+str(out/'native-photo.log')]
rc=subprocess.run(args,cwd=p if tag=='editor' else b,timeout=210,creationflags=subprocess.CREATE_NO_WINDOW).returncode;assert rc==0,rc
raw=saved/'QFMaterialPhoto'/label
files=[x for x in raw.glob('*.png') if x.stat().st_mtime>start-4];assert len(files)==8,(raw,len(files))
for f in files:
 shutil.copy2(f,out/f.name);im=Image.open(f).convert('RGB');im.thumbnail((960,540));im.save(out/(f.stem+'.jpg'),quality=89)
print(label,tag,len(files))
