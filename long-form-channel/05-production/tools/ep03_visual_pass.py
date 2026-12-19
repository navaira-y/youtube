"""Two-minute motion-comic editorial pass; requires Pillow and imageio-ffmpeg."""
from PIL import Image,ImageDraw,ImageFont
import imageio_ffmpeg, subprocess, math, os
from pathlib import Path
base=Path(__file__).resolve().parents[1]/'ep03'; art=base/'v2'; output=base/'output'; output.mkdir(exist_ok=True)
W,H=960,540; FPS=12
font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
shots=[
(0,'host',''),(3.1,'host','LYING.'),(5.15,'host','NOT MALICIOUSLY.'),(7.35,'calendar',''),(11,'lunch','LUNCH?'),(15,'host','WELCOME TO THE OFFICE'),(20.8,'host',''),(23.1,'calendar','THE CALENDAR ARCHITECT'),(27.7,'schedule',''),(30.2,'schedule',''),(35.98,'calendar',''),(39.75,'calendar','15 MINUTES'),(42.58,'hostage',''),(48.28,'hostage','HOSTAGE SITUATION'),(51.95,'host',''),(55.3,'calendar','TWO MINUTES BACK'),(60.58,'lunch',''),(65.33,'host',''),(68.65,'forest','OFFLINE?'),(72.18,'forest','STAKEHOLDERS'),(76.02,'interrupt','QUICK QUESTION'),(79.56,'interrupt',''),(84.75,'phone',''),(88.99,'phone','JUST NOW.'),(92.6,'phone',''),(95.46,'questions',''),(98.56,'questions',''),(102.44,'questions',''),(105.76,'questions',''),(109.94,'printer',''),(114,'printer','THE HUMAN HELP DESK'),(118,'host','')]
frames={name:Image.open(art/(name+'.png')).convert('RGB') for _,name,_ in shots}
# 16:9 conform, separate crop for every cut to create an editorial grammar.
for k,im in frames.items():
 w,h=im.size; ratio=16/9
 if w/h>ratio:
  nw=round(h*ratio);im=im.crop(((w-nw)//2,0,(w+nw)//2,h))
 else:
  nh=round(w/ratio);im=im.crop((0,(h-nh)//2,w,(h+nh)//2))
 frames[k]=im.resize((1152,648),Image.Resampling.LANCZOS)
fnt=ImageFont.truetype(font,36);small=ImageFont.truetype(font,18)
ff=imageio_ffmpeg.get_ffmpeg_exe();temp=output/'visual-pass-silent.mp4'
cmd=[ff,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p',str(temp)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for i in range(120*FPS):
 t=i/FPS; n=max(j for j,s in enumerate(shots) if s[0]<=t); start,name,label=shots[n]; end=shots[n+1][0] if n+1<len(shots) else 120
 u=min(1,(t-start)/(end-start));im=frames[name]
 # Gentle directional push, with an alternating crop angle at each cut.
 x=int(12+(n*53)%95 + (15*u if n%2 else -8*u)); y=int(12+(n*29)%65 + 8*u)
 x=max(0,min(192,x));y=max(0,min(108,y))
 out=im.crop((x,y,x+W,y+H));d=ImageDraw.Draw(out)
 # Pop-in captions emphasize the punchline, rather than repeating full narration.
 if label and t-start>0.14:
  bb=d.textbbox((0,0),label,font=fnt,stroke_width=2);tw=bb[2]-bb[0]
  bx=max(20,(W-tw-52)//2);by=H-92
  d.rounded_rectangle((bx+4,by+5,bx+tw+56,by+60),radius=12,fill='#15223c')
  d.rounded_rectangle((bx,by,bx+tw+52,by+55),radius=12,fill='#ffe8ac',outline='#15223c',width=4)
  d.text((bx+26,by+6),label,font=fnt,fill='#15223c')
 if i>=119*FPS:
  alpha=int(255*(t-119));overlay=Image.new('RGB',(W,H),'#17263c');out=Image.blend(out,overlay,max(0,min(1,alpha/255)))
 p.stdin.write(out.tobytes())
p.stdin.close()
if p.wait():raise RuntimeError('video encoder failed')
final=output/'office_visual_pass_2min.mp4'
subprocess.run([ff,'-y','-loglevel','error','-i',str(temp),'-i',str(output/'narration.m4a'),'-t','120','-af','afade=t=out:st=119:d=1','-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',str(final)],check=True)
temp.unlink();print(final)
