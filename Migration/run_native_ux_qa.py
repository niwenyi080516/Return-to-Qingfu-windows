from pathlib import Path
import subprocess,shutil,json,wave,math,time,sys,os
import numpy as np
from PIL import Image
p=Path(__file__).resolve().parents[1];m=p/'Migration';archive='Campus-Global-Windows' if '--global' in sys.argv else ('Campus-Physical-Finish-Windows' if '--physical' in sys.argv else 'Campus-Blender-Windows');b=p/'Builds'/archive/'Windows';mode=next((s for s in sys.argv if (s.startswith('--probe-') or s in ('--final','--surface-final'))),'');probe=bool(mode);proof=m/'Proof'/archive/({'--surface-final':'Gameplay-SurfaceFinal','--final':'Gameplay-Final','--probe-shadow-audio':'Gameplay-ShadowAudioProbe','--probe-cascades':'Gameplay-Cascades','--probe-coarservsm':'Gameplay-VSMHigh'}.get(mode,'Gameplay'));proof.mkdir(parents=True,exist_ok=True)
exe=b/'ReturnToQingfuUE.exe';assert exe.is_file()
start=time.time()
args=[str(exe),'-QFCampusUXTest','-RenderOffScreen','-Unattended','-NoP4','-NoSplash','-windowed','-ForceRes','-ResX=1920','-ResY=1080','-NoVSync','-ExecCmds=t.MaxFPS 60,r.VSync 0,t.IdleWhenNotForeground 0','-AbsLog='+str(proof/'native-gameplay.log')]
if mode in ('--final','--surface-final'):args+=['-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0']
if probe and mode not in ('--final','--surface-final'):args+=['-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=1.0','-ini:Engine:[SystemSettings]:r.Shadow.Virtual.NonNanite.IncludeInCoarsePages=0','-ini:Engine:[SystemSettings]:r.Shadow.Virtual.MarkCoarsePagesDirectional=0']
if mode=='--probe-cascades':args+=['-ini:Engine:[SystemSettings]:r.Shadow.Virtual.Enable=0']
if mode=='--probe-coarservsm':args+=['-ini:Engine:[SystemSettings]:r.Shadow.Virtual.ResolutionLodBiasDirectional=0.5','-ini:Engine:[SystemSettings]:r.Shadow.Virtual.ResolutionLodBiasDirectionalMoving=0.5']
proc=subprocess.Popen(args,cwd=b,creationflags=subprocess.CREATE_NO_WINDOW)
rc=proc.wait(timeout=150); assert rc==0,(proc.pid,rc)
out=b/'ReturnToQingfuUE'/'Saved'/'QingfuInteractionQA';j=out/'real-gameplay.json';assert j.is_file() and j.stat().st_mtime>start-2
for f in sorted(out.iterdir()):
 if f.is_file() and f.suffix.lower() in ('.wav','.png','.json') and f.stat().st_mtime>start-2:
  shutil.copy2(f,proof/f.name)
  if f.suffix.lower()=='.png':
   im=Image.open(f).convert('RGB');im.thumbnail((960,540));im.save(proof/(f.stem+'.jpg'),quality=88)
result=json.loads(j.read_text(encoding='utf8'))
for f in proof.glob('*.wav'):
 if f.stat().st_mtime<start-2:continue
 with wave.open(str(f),'rb') as w:
  d,c,n,sw=w.getframerate(),w.getnchannels(),w.getnframes(),w.getsampwidth();assert sw==2
  a=np.frombuffer(w.readframes(n),dtype='<i2').astype(np.float64)/32768.
  rms=np.sqrt(np.mean(a*a));pk=np.max(np.abs(a));span=int(d*c*.5);bins=[20*math.log10(max(1e-13,np.sqrt(np.mean(x*x)))) for i in range(0,len(a),span) if len(x:=a[i:i+span])>=span]
  result['actual_game_master_audio']={'channels':c,'sample_rate':d,'seconds':n/d,'rms_dbfs':20*math.log10(max(1e-13,rms)),'peak_dbfs':20*math.log10(max(1e-13,pk)),'half_second_rms_dbfs':bins,'not_microphone':True,'nonzero':bool(pk>1e-5),'sample_clips':int(np.sum(np.abs(a)>.9999))}
(proof/'checked-gameplay-audio.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in result.items() if k!='actual_game_master_audio'},ensure_ascii=True));print('audio',result.get('actual_game_master_audio',{}).get('peak_dbfs'))
