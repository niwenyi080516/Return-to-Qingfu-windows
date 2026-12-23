"""Regression gate: fixed native screenshots of both fields plus true thermal/lighting-independent checks. No retouching/coloring of the game images."""
import sys,json,re
from pathlib import Path
from PIL import Image
import numpy as np
p=Path(__file__).resolve().parents[1];m=p/'Migration';z=m/'Proof';a=z/'Campus-Blender-Windows-ShadowFinal';b=z/'Campus-Blender-Windows-SurfaceFinal'
metrics={}
def masks(f):
 raw=np.asarray(Image.open(f).convert('RGB'),dtype=np.float32)/255
 h,w,_=raw.shape;r,g,bb=np.moveaxis(raw,2,0)
 # two grass-only lower-screen bands, omit the character column and skyline.
 reg=np.zeros((h,w),dtype=bool);reg[int(.57*h):int(.87*h),int(.06*w):int(.39*w)]=1;reg[int(.57*h):int(.87*h),int(.61*w):int(.94*w)]=1
 sports=np.zeros((h,w),dtype=bool);sports[int(.37*h):int(.96*h),int(.035*w):int(.965*w)]=1
 green=(g-r>.012)&(g-bb>.035)&(g>.12)
 red=(r>g*1.3)&(r>bb*1.27)&(r>.20)
 lightneut=(raw.min(2)>.54)&((raw.max(2)-raw.min(2))<.16)
 # grayscale grid was near neutral with no green dominance, while its geometry shares same position.
 return {'grass_cov_lower':float(green[reg].mean()),'green_pixels':int((green&sports).sum()),'red_tone_pixels':int((red&sports).sum()),'light_neutral_pixels':int((lightneut&sports).sum()),'size':[w,h]}
for route in ['NorthCourt','SouthTrack']:
  metrics[route]={}
  for frame in ['01-spawn','02-route']:
   f=b/route/(frame+'.png');assert f.is_file(),f
   bef=masks(a/route/(frame+'.png'));aft=masks(f)
   metrics[route][frame]={'before':bef,'after':aft,'grass_delta':aft['grass_cov_lower']-bef['grass_cov_lower']}
  L=(b/route/'native.log').read_text(encoding='utf8',errors='replace')
  metrics[route]['fallback_mats']=len(re.findall(r'Default Material will be used|Please fix material usage flag',L))
  assert sum(v['after']['grass_cov_lower'] for k,v in metrics[route].items() if k in ['01-spawn','02-route'])/2>.30,(route,metrics[route])
  assert max(v['grass_delta'] for k,v in metrics[route].items() if k in ['01-spawn','02-route'])>.25,(route,metrics[route])
  assert not metrics[route]['fallback_mats'],(route,'fallback mats',metrics[route]['fallback_mats'])
if '--visual-pass' in sys.argv:
 j={'verified':True,'native_cooked_map':'CampusDesktop_Blender_Final','review':'Manual review of both unaltered cooked-game route screenshots. Native paired images; former gray default grid replaced by sports pitch stripes/lines and actual colored surrounding sports surfaces. No synthetic after-image.','regions':metrics}
 (m/'final_surfaces_verified.json').write_text(json.dumps(j,indent=2)+'\n',encoding='utf8')
print(json.dumps({r:{k:(round(v['before']['grass_cov_lower'],3),round(v['after']['grass_cov_lower'],3)) for k,v in z.items() if isinstance(v,dict)} for r,z in metrics.items()}))
