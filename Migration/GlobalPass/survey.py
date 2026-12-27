"""Run the 30 authored cameras or benchmark north plaza at a specific quality."""
from pathlib import Path
import json,time,subprocess,shutil,sys
p=Path.cwd()
base=p/'Builds/Campus-Global-Windows/Windows'
mode=sys.argv[1]
assert mode in ('Survey','Low','Medium')
dest=Path(sys.argv[2]).resolve()/mode
dest.mkdir(parents=True,exist_ok=True)
saved=base/'ReturnToQingfuUE/Saved'
q={'Low':0,'Medium':1,'Survey':2}[mode]
keys='ViewDistance AntiAliasing Shadow GlobalIllumination Reflection PostProcess Texture Effects Foliage Shading'.split()
cmds=['t.MaxFPS '+('30' if mode=='Survey' else '0'),'r.VSync 0','t.IdleWhenNotForeground 0','r.DynamicRes.OperationMode 0']+['sg.'+k+'Quality '+str(q) for k in keys]+['r.ScreenPercentage 100']
args=[str(base/'ReturnToQingfuUE.exe'),'-RenderOffScreen','-Unattended','-NoSplash','-NoP4','-NoSound','-windowed','-ForceRes','-ResX=1920','-ResY=1080','-NoVSync','-ExecCmds='+','.join(cmds),'-AbsLog='+str(dest/'game.log')]
start=time.time()
if mode=='Survey':
 args+=['-QFMaterialPhoto','-QFSurvey','-QFPhotoSet=Proof']
else:args+=['-QingfuBench']
subprocess.run(args,cwd=base,check=True,timeout=220,creationflags=subprocess.CREATE_NO_WINDOW)
files=list((saved/'QFMaterialPhoto/Proof').glob('Survey-*.png')) if mode=='Survey' else [saved/'QingfuQA'/n for n in ['native-route.json','01-spawn.png','02-route.png']]
assert len(files)==(30 if mode=='Survey' else 3)
for f in files:
 assert f.stat().st_mtime>start-1
 shutil.copy2(f,dest/f.name)
