from pathlib import Path
import json, subprocess,sys, shutil,time,os
P=Path(__file__).resolve().parents[1];M=P/'Migration'
archive=sys.argv[1] if len(sys.argv)>1 else 'Campus-FirstPlayable-Windows'
if archive not in ('Campus-FirstPlayable-Windows','Campus-Blender-Windows','Campus-Physical-Finish-Windows','Campus-Global-Windows'):raise RuntimeError('Unknown approved build')
base=P/'Builds'/archive/'Windows';exe=base/'ReturnToQingfuUE.exe';assert exe.exists()
proof=M/'Proof'/(archive+({'1':'-ShadowFinal','2':'-SurfaceFinal'}.get(os.environ.get('QF_FINAL_PROOF'),'')));proof.mkdir(exist_ok=True,parents=True)
routes=sys.argv[2:] if len(sys.argv)>2 else ['NorthPlaza','SouthTrack','NorthCourt','WestPassage','WestBuildings'];assert set(routes)<=set(['NorthPlaza','SouthTrack','NorthCourt','WestPassage','WestBuildings'])
report={}
for route in routes:
 guard=subprocess.run(['powershell','-NoProfile','-Command',"@(Get-CimInstance Win32_Process -Filter \"Name='ReturnToQingfuUE.exe'\" | Where-Object {$_.CommandLine -notmatch 'QingfuBench|QFCampusUXTest'}).Count"],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
 if guard.returncode!=0 or guard.stdout.strip()!='0': raise RuntimeError('User may be playing: leaving process untouched and stopping GPU measurement.')
 target=proof/route;target.mkdir(exist_ok=True)
 cmd=[str(exe),'-QingfuBench','-RenderOffScreen','-Unattended','-NoSplash','-NoP4','-NoSound','-windowed','-ForceRes','-ResX=1920','-ResY=1080','-NoVSync',
 '-ExecCmds=t.MaxFPS 0,r.VSync 0,t.IdleWhenNotForeground 0,r.DynamicRes.OperationMode 0,sg.ViewDistanceQuality 2,sg.AntiAliasingQuality 2,sg.ShadowQuality 2,sg.GlobalIlluminationQuality 2,sg.ReflectionQuality 2,sg.PostProcessQuality 2,sg.TextureQuality 2,sg.EffectsQuality 2,sg.FoliageQuality 2,sg.ShadingQuality 2,r.ScreenPercentage 100','-AbsLog='+str(target/'native.log')]
 if route!='NorthPlaza':cmd.append('-QingfuRoute='+route)
 begin=time.time()
 proc=subprocess.Popen(cmd,cwd=str(base),creationflags=subprocess.CREATE_NO_WINDOW)
 try:rc=proc.wait(timeout=170)
 except subprocess.TimeoutExpired:
  # Do not terminate an unrelated program or desktop. Keep exact PID and log for manual inspection.
  raise RuntimeError('timed out '+str(proc.pid)+' route '+route)
 assert rc==0,(route,rc)
 where=base/'ReturnToQingfuUE'/'Saved'/'QingfuQA'
 if route!='NorthPlaza':where=where/route
 j=json.loads((where/'native-route.json').read_text(encoding='utf8'));assert (where/'native-route.json').stat().st_mtime>=begin-2,(route,'stale result');assert j['viewport_width']==1920 and j['viewport_height']==1080
 for f in ('01-spawn.png','02-route.png','native-route.json'):shutil.copy2(where/f,target/f)
 from PIL import Image
 for stem in ('01-spawn','02-route'):
  im=Image.open(target/(stem+'.png')).convert('RGB');im.thumbnail((800,450));im.save(target/(stem+'.jpg'),quality=85)
 log=(target/'native.log').read_text(encoding='utf8',errors='replace')
 start_ok=route=='NorthPlaza' or ('QF_ROUTE_START '+route+' teleport OK') in log
 report[route]={k:v for k,v in j.items() if k!='sorted_frame_time_ms'}
 report[route]['valid_route_start']=start_ok
 if not start_ok:report[route]['excluded']='Did not reach named QA route; FPS must not be attributed to this place.'
 (proof/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(route,round(j['average_fps'],1),j['ended_on_walkable_ground'],flush=True)
