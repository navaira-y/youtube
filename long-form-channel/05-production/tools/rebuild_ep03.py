from PIL import Image,ImageDraw,ImageFont
import math, subprocess, imageio_ffmpeg, os
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'ep03'; out=root/'output'; out.mkdir(exist_ok=True)
ff=imageio_ffmpeg.get_ffmpeg_exe(); W,H=960,540; fps=12
font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F=lambda n:ImageFont.truetype(font,n)
ink='#17263c'; cream='#fff0d1'; coral='#f36e61'; yellow='#ffd16b'; teal='#5ab9aa'
def txt(d,xy,s,size,fill=ink,anchor=None):d.text(xy,s,font=F(size),fill=fill,anchor=anchor,stroke_width=0)
def rr(d,box,r,fill,outline=ink,w=4):d.rounded_rectangle(box,r,fill=fill,outline=outline,width=w)
def char(d,x,y,scale,skin,shirt,hair,t,kind=0):
 s=scale
 def pt(a,b):return (int(x+a*s),int(y+b*s))
 def box(a,b,c,e):return (*pt(a,b),*pt(c,e))
 bob=math.sin(t*2.2+kind)*2*s; y+=bob
 for xx in [-20,20]:
  d.line([pt(xx,65),pt(xx+(math.sin(t*1.6+xx)*2),115)],fill=ink,width=int(12*s));d.ellipse(box(xx-13,106,xx+15,119),fill=cream,outline=ink,width=max(1,int(3*s)))
 rr(d,box(-38,-15,38,72),12,shirt,ink,max(1,int(4*s)))
 for side in [-1,1]:
  ang=math.sin(t*2.1+kind+side)*9
  d.line([pt(side*33,0),pt(side*(49+ang),40)],fill=ink,width=int(15*s)); d.line([pt(side*33,0),pt(side*(49+ang),40)],fill=skin,width=int(9*s));d.ellipse(box(side*(49+ang)-6,34,side*(49+ang)+6,46),fill=skin,outline=ink,width=2)
 d.ellipse(box(-51,-115,51,-14),fill=hair,outline=ink,width=max(1,int(4*s)))
 d.ellipse(box(-45,-105,45,-18),fill=skin,outline=ink,width=max(1,int(4*s)))
 if kind%2==0:
  d.polygon([pt(-44,-79),pt(-42,-103),pt(-19,-118),pt(-4,-105),pt(10,-122),pt(25,-104),pt(43,-98),pt(43,-76),pt(20,-91),pt(3,-96),pt(-10,-86)],fill=hair,outline=ink)
 else:
  d.pieslice(box(-46,-112,46,-26),180,345,fill=hair)
 for xx in [-17,17]:
  d.ellipse(box(xx-10,-76,xx+10,-55),fill='white',outline=ink,width=2);d.ellipse(box(xx-2,-70,xx+4,-62),fill=ink)
 mouth=4+abs(math.sin(t*8))*6
 d.ellipse(box(-9,-42-mouth/2,9,-42+mouth/2),fill=ink)
 d.line([pt(-28,-84),pt(-10,-87)],fill=ink,width=max(1,int(3*s)));d.line([pt(10,-87),pt(28,-84)],fill=ink,width=max(1,int(3*s)))
def background(kind):
 im=Image.new('RGB',(W,H),'#e9c99d');d=ImageDraw.Draw(im)
 d.rectangle((0,0,W,340),fill=['#d7ece5','#f2dfb8','#dfd5ee','#d0e6ee','#f3d5ce','#dbe6d5'][kind]);d.rectangle((0,340,W,H),fill='#cba882');d.line((0,340,W,340),fill=ink,width=6)
 rr(d,(35,57,300,255),8,'#98c4d4',ink,7);d.line((167,61,167,252),fill=ink,width=5);d.line((39,159,296,159),fill=ink,width=5)
 for x in range(50,290,35):
  h=30+(x*17)%75;d.rectangle((x,249-h,x+26,249),fill='#658997');
  for yy in range(259-h,241,16):d.rectangle((x+5,yy,x+9,yy+5),fill=yellow)
 rr(d,(690,282,925,364),8,'#e09b69');d.rectangle((709,363,726,437),fill=ink);d.rectangle((887,363,904,437),fill=ink)
 if kind==0:
  rr(d,(394,58,884,255),12,cream);txt(d,(422,75),'YOUR CALENDAR',28)
  for row in range(3):
   for col in range(5):rr(d,(420+col*86,120+row*39,490+col*86,148+row*39),5,[coral,teal,yellow,'#a997c7'][(row+col)%4],ink,2)
 elif kind==1:
  rr(d,(384,55,894,245),14,cream);txt(d,(420,82),'QUICK QUESTION',32);txt(d,(420,137),'1. Did you get my message?',20);txt(d,(420,177),'2. Actually, one more thing...',20)
 elif kind==2:
  rr(d,(425,65,832,260),12,'#f5f1e5');txt(d,(451,91),'PRINTER STATUS',27);txt(d,(451,148),'???',65,coral)
 elif kind==3:
  rr(d,(401,46,875,274),20,'#faf4df');txt(d,(433,70),'THE GROUP CHAT',27)
  for i,text in enumerate(['Running 5 mins late','No worries!','All good!','Thanks for transparency']):rr(d,(430+i%2*58,115+i*32,790+i%2*58,141+i*32),8,[teal,cream,cream,yellow][i],ink,2);txt(d,(442+i%2*58,120+i*32),text,14)
 elif kind==4:
  rr(d,(399,58,875,275),14,'#263d58');txt(d,(440,83),'CAMERA OFF',29,'white');d.ellipse((572,128,696,252),fill='#566c82');txt(d,(634,176),'?',54,'white','mm');d.ellipse((824,79,843,98),fill='#6bda98')
 else:
  rr(d,(519,33,777,325),18,'#e9f3e4');d.line((519,156,777,156),fill=ink,width=5);rr(d,(549,193,746,265),8,cream);txt(d,(565,210),'DO NOT EAT',20,coral);d.line((741,82,741,121),fill=ink,width=7);d.line((741,187,741,226),fill=ink,width=7)
 return im
bgs=[background(i) for i in range(6)]
sections=[(0,0,'THE CALENDAR ARCHITECT'),(76,1,'THE QUICK QUESTION'),(113,2,'THE HUMAN HELP DESK'),(151,3,'THE GROUP CHAT'),(185,4,'THE HYBRID GHOST'),(215,5,'THE OFFICE FRIDGE')]
lst=out/'audio-list.txt';lst.write_text(''.join("file '"+str((root/'vo'/f'{i:02d}.mp3').resolve())+"'\n" for i in (1,2,3)))
audio=out/'narration.m4a';subprocess.run([ff,'-y','-loglevel','error','-f','concat','-safe','0','-i',str(lst),'-c:a','aac','-b:a','96k',str(audio)],check=True)
duration=246.7; temp=out/'picture.mp4'
cmd=[ff,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for frame in range(int(duration*fps)):
 t=frame/fps
 index=max(i for i,(start,_,_) in enumerate(sections) if t>=start);start,kind,title=sections[index]
 im=bgs[kind].copy();d=ImageDraw.Draw(im)
 phase=int((t-start)//9)%3
 x1=[305,355,270][phase];x2=[656,645,715][phase]
 char(d,x1,363,1.13,'#d48a63','#496c9d','#292635',t,0)
 char(d,x2,376,0.91,['#f0bd91','#b87455','#e3ad85'][kind%3],['#d46964','#7c6b98','#4d9d8e'][kind%3],'#3a2e31',t+.5,kind+1)
 rr(d,(18,16,358,51),9,ink,ink,1);txt(d,(32,24),title,16,'white')
 if (t-start)%16<5:
  phrases=['QUICK SYNC!','ONE SMALL THING...','HAVE YOU TRIED...?','NO WORRIES!','SORRY, I WAS MUTED','WHO ATE MY LUNCH?']
  rr(d,(350,459,665,508),14,cream,ink,3);txt(d,(368,473),phrases[kind],16)
 p.stdin.write(im.tobytes())
p.stdin.close()
if p.wait()!=0:raise RuntimeError('video encoding failed')
final=out/'office_archetypes_draft.mp4';subprocess.run([ff,'-y','-loglevel','error','-i',str(temp),'-i',str(audio),'-c:v','copy','-c:a','copy','-shortest','-movflags','+faststart',str(final)],check=True);temp.unlink();print(final)
