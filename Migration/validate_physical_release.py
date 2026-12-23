# -*- coding: utf-8 -*-
from pathlib import Path
import json,re,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[1];M=P/'Migration';out=M/'Proof/PhysicalFinish';before=out/'Before';after=out/'After'
photo=sorted(x for x in after.glob('*.png') if x.name[:2].isdigit());assert len(photo)==8
beforelog=(before/'native-photo.log').read_text(encoding='utf8',errors='replace');afterlog=(after/'native-photo.log').read_text(encoding='utf8',errors='replace')
assert 'CampusDesktop_Blender_PhysicalFinish' in afterlog
flags='missing usage flag|Failed to compile Material|Failed to find Material|will be used in game|Cached lighting in Lumen and real-time sky capture lighting is going to be clipped'
suspect=[l[-1000:] for l in afterlog.splitlines() if re.search(flags,l,re.I)]
uses=sorted(set(re.findall(r'QF_PHYSICAL_UNIFORM (Ni|Wang|Player) slot=',afterlog)));assert 'Player' in uses and 'Ni' in uses and 'Wang' in uses,uses
report={'names':[],'material_or_exposure_warnings':suspect,'cloth_users':uses,'method':'Fixed camera, same fallback-free facility source/geometry and same physical sun, 1920x1080. RGB percentiles inside geometric center; not an absolute calibrated colorimeter.'}
def sat(a):
 mi=a.min(2);ma=a.max(2);return (ma-mi)/(ma+1)
for f in photo:
 b=np.array(Image.open(before/f.name).convert('RGB'),dtype='float32');a=np.array(Image.open(f).convert('RGB'),dtype='float32');assert b.shape==a.shape==(1080,1920,3);key=f.stem
 roi={'01-bench-bin':(.52,.32,.96,.70),'02-bin':(.25,.27,.65,.72),'03-lamp':(.426,.19,.47,.81)}.get(key,(.08,.08,.92,.92))
 x1,y1,x2,y2=(int(t*dim) for t,dim in zip(roi,[1920,1080,1920,1080]));one=b[y1:y2,x1:x2];two=a[y1:y2,x1:x2];s1=sat(one);s2=sat(two);diff=np.abs(two-one)
 report['names'].append(dict(name=key,roi=roi,mean_rgb_delta=float(diff.mean()),before_mean_rgb=one.mean((0,1)).round(2).tolist(),after_mean_rgb=two.mean((0,1)).round(2).tolist(),before_saturation=float(s1.mean()),after_saturation=float(s2.mean()),fraction_changed_over_12=float((diff.max(2)>12).mean()),before_srgb_dark_warm_wood_fraction=float(((one[:,:,0]-one[:,:,2]>24)&(one[:,:,0]-one[:,:,1]>11)).mean()),after_srgb_dark_warm_wood_fraction=float(((two[:,:,0]-two[:,:,2]>24)&(two[:,:,0]-two[:,:,1]>11)).mean())))
assert not suspect,suspect[:5]
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
for group,items in [('StreetFurniture',photo[:3]),('CampusSamples',photo[3:])]:
 w,h=660,371;canvas=Image.new('RGB',(w*2,len(items)*(h+29)+39),(24,26,26));d=ImageDraw.Draw(canvas);d.text((15,8),'v1 level | native UE -game',font=font);d.text((w+15,8),'Physical finishes | packaged Windows build',font=font)
 for i,f in enumerate(items):
  top=39+i*(h+29);d.text((16,top+2),f.stem,font=font)
  for col,root in enumerate((before,after)):canvas.paste(Image.open(root/f.name).convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(w*col,top+29))
 canvas.save(out/(group+'-BeforeAfter.jpg'),quality=92,optimize=True)
(out/'native-surface-comparison.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print('Verified 8 matched native views, true original uniform bindings on',uses,'. Inspect montage visually before installing.')
