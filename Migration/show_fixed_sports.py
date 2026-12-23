# -*- coding: utf-8 -*-
"""Image board only from unmodified packaged-game screenshots."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
p=Path(__file__).resolve().parent; before=p/'Proof/Campus-Blender-Windows-ShadowFinal';now=p/'Proof/Campus-Blender-Windows-SurfaceFinal'
f=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
c=Image.new('RGB',(1280,767),(24,28,30));d=ImageDraw.Draw(c)
for col,title in enumerate(['修复前 · 程序包出现灰色棋盘格','修复后 · 同机位原生实机画面']):d.text((col*640+12,8),title,font=f,fill='white')
for row,route in enumerate(['NorthCourt','SouthTrack']):
 for col,root in enumerate([before,now]):
  pic=Image.open(root/route/'02-route.png').convert('RGB').resize((640,360),Image.Resampling.LANCZOS);c.paste(pic,(col*640,45+row*360))
c.save(now/'sports-before-after.jpg',quality=87,optimize=True)
r=Image.new('RGB',(1080,681),(27,32,32));t=ImageDraw.Draw(r)
for i,(route,name) in enumerate([('NorthCourt','北区运动场'),('SouthTrack','南区田径场'),('NorthPlaza','北区广场'),('WestPassage','地下通道')]):
 pic=Image.open(now/route/'02-route.png').convert('RGB').resize((540,304),Image.Resampling.LANCZOS);x=(i%2)*540;y=(i//2)*340;r.paste(pic,(x,y));t.text((x+13,y+306),name,font=f,fill='white')
r.save(now/'native-campus-tour.jpg',quality=87,optimize=True)
