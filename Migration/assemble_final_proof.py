from pathlib import Path
import json,re,sys,statistics
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parents[1];m=p/'Migration';proof=m/'Proof'/('Campus-Physical-Finish-Windows' if '--physical' in sys.argv else 'Campus-Blender-Windows-SurfaceFinal' if '--final' in sys.argv else 'Campus-Blender-Windows');old=m/'Proof'/'Campus-FirstPlayable-Windows'
names=['NorthPlaza','NorthCourt','WestBuildings','SouthTrack','WestPassage']; rows={}
for k in names:
 f=proof/k/'native-route.json';log=proof/k/'native.log'
 if not f.exists() or not log.is_file():continue
 j=json.loads(f.read_text(encoding='utf8'));s=log.read_text(encoding='utf8',errors='replace')
 ok=k=='NorthPlaza' or 'QF_ROUTE_START '+k+' teleport OK' in s
 valid_avatar=('/Characters/R2/' in j.get('visible_skeletal_mesh','') and j.get('skeleton_bones')==38)
 attr={n:j.get(n) for n in ('map','gpu','route','visible_skeletal_mesh','skeleton_bones','viewport_width','viewport_height','samples','sample_seconds','average_fps','median_frame_ms','p95_frame_ms','p99_frame_ms','median_gpu_ms','p95_gpu_ms','walking_horizontal_cm','jump_rise_cm','ended_on_walkable_ground','start_location_cm','end_location_cm')}
 attr['valid_route_start']=ok;attr['valid_final_rig']=valid_avatar;attr['shadow_queue_warnings']=len(re.findall(r'Non-Nanite Marking Job Queue overflow',s));attr['sampled_high']=True
 if not ok:attr['excluded']='Did not reach named route'
 rows[k]=attr
(proof/'verified-routes.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
print([(k,round(r['average_fps'],1),round(r['p95_frame_ms'],1),r.get('median_gpu_ms'),r['valid_route_start']) for k,r in rows.items()])
# Matched camera angles use identical route spawn for north sites and west buildings, not relocated SouthTrack/WestPassage.
cam=[k for k in ['NorthPlaza','NorthCourt','WestBuildings'] if (old/k/'01-spawn.png').is_file() and (proof/k/'01-spawn.png').is_file()]
if cam:
 w,h=620,349;canvas=Image.new('RGB',(w*2,50+(h+35)*len(cam)),(18,23,30));d=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
 d.text((16,14),'First desktop build',font=font);d.text((w+16,14),'Blender campus build | same camera',font=font)
 for i,k in enumerate(cam):
  y=50+i*(h+35);d.text((16,y+3),k,font=font)
  for col,f in enumerate((old/k/'01-spawn.png',proof/k/'01-spawn.png')):
   im=Image.open(f).convert('RGB').resize((w,h),Image.Resampling.LANCZOS);canvas.paste(im,(col*w,y+35))
 canvas.save(proof/'01-same-camera-before-after.jpg',quality=88,optimize=True)
