"""Continuous cutout-animation demo. Requires Pillow, numpy and imageio-ffmpeg."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np, imageio_ffmpeg, subprocess, math, wave, os, sys
root=Path(__file__).resolve().parents[1]/'ep03'; src=root/'v3'; out=root/'output'; out.mkdir(exist_ok=True)
W,H=960,540;FPS=24; DURATION=float(os.environ.get('DEMO_SECONDS','120'))
ff=imageio_ffmpeg.get_ffmpeg_exe()
ls=src/'voice_list.txt';ls.write_text(''.join("file '"+str((src/('vo%02d.mp3'%i)).resolve())+"'\n" for i in (1,2)))
wav=src/'voice.wav';subprocess.run([ff,'-y','-loglevel','error','-f','concat','-safe','0','-i',str(ls),'-ar','24000','-ac','1','-c:a','pcm_s16le',str(wav)],check=True)
with wave.open(str(wav),'rb') as w: sample=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768

def keyed(filename, female=False):
 im=Image.open(filename).convert('RGBA'); arr=np.array(im); r,g,b=[arr[:,:,i].astype(float) for i in range(3)]
 # Remove the solid green backing without deleting clothing.
 strength=np.clip((g-np.maximum(r,b)-45)/90,0,1); arr[:,:,3]=(255*(1-strength)).astype('uint8');
 im=Image.fromarray(arr); size=im.size
 # Original image pixel-space arm masks. Each arm rotates about its shoulder.
 if female:
  polys=[[(607,190),(570,197),(525,275),(440,385),(437,448),(498,448),(560,371),(614,300)],[(752,190),(787,199),(840,276),(944,380),(948,447),(888,447),(821,372),(750,300)]];pivots=[(602,211),(773,211)]
 else:
  polys=[[(626,185),(599,188),(567,228),(515,301),(447,414),(446,456),(492,459),(556,371),(622,296)],[(744,185),(776,190),(809,230),(855,300),(925,415),(927,456),(880,457),(816,371),(748,296)]];pivots=[(608,218),(764,218)]
 arms=[];body=im.copy()
 for poly in polys:
  mask=Image.new('L',size); ImageDraw.Draw(mask).polygon(poly,fill=255)
  arm=Image.new('RGBA',size);arm.paste(im,(0,0),mask);arms.append(arm)
  aa=np.asarray(body.getchannel('A')).copy();aa[np.asarray(mask)>0]=0;body.putalpha(Image.fromarray(aa))
 # Crop before scaling for speed. Coordinates share a common canvas.
 box=(400,0,980,768);scale=.72
 target=(round((box[2]-box[0])*scale),round((box[3]-box[1])*scale))
 body=body.crop(box).resize(target,Image.Resampling.LANCZOS)
 arms=[a.crop(box).resize(target,Image.Resampling.LANCZOS) for a in arms]
 piv=[(int((x-box[0])*scale),int((y-box[1])*scale)) for x,y in pivots]
 return body,arms,piv,box,scale
male=keyed(src/'character.png');female=keyed(src/'coworker.png',True)
bgs={}
for name in ['office_bg','meeting_bg','forest_bg']:
 im=Image.open(src/(name+'.png')).convert('RGB');im=im.resize((W,H),Image.Resampling.LANCZOS);bgs[name]=im
font='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';f24=ImageFont.truetype(font,24);f32=ImageFont.truetype(font,32);f18=ImageFont.truetype(font,18)
def speech_level(t):
 i=int(t*24000); chunk=sample[max(0,i-300):i+300]
 if len(chunk)==0:return 0
 return min(1,float(np.sqrt(np.mean(chunk*chunk)))*16)
def smooth(a,b,u):
 u=max(0,min(1,u));u=u*u*(3-2*u);return a+(b-a)*u
def actor(canvas,rig,cx,bottom,t,voice=False,gesture=1,scale=1):
 body,arms,piv,box,sc=rig;rw,rh=body.size
 layer=Image.new('RGBA',(rw,rh));
 # Articulated arms swing independently; the narrator gestures on speech beats.
 a1=11+math.sin(t*2.4)*10*gesture + math.sin(t*0.7)*5
 a2=-11+math.sin(t*2.05+1.5)*12*gesture
 for arm,p,angle in [(arms[0],piv[0],a1),(arms[1],piv[1],a2)]:
  layer.alpha_composite(arm.rotate(angle,center=p,resample=Image.Resampling.BICUBIC))
 layer.alpha_composite(body)
 if voice:
  d=ImageDraw.Draw(layer); level=speech_level(t)
  # A small mouth shape over the illustrated mouth; driven by measured audio level.
  if level>.08:
   mx=int((686-box[0])*sc);my=int((132-box[1])*sc);wid=int((7+level*3)*sc);hh=max(1,int((1+level*6)*sc))
   d.ellipse((mx-wid,my-hh,mx+wid,my+hh),fill='#4b2422',outline='#241f20',width=1)
   if level>.48:d.line((mx-wid//2,my-hh//2,mx+wid//2,my-hh//2),fill='#f6dad0',width=1)
 # Small breathing bob, head/body tilt and camera-relative position.
 ang=math.sin(t*.75)*1.0+math.sin(t*2)*.35
 layer=layer.rotate(ang,resample=Image.Resampling.BICUBIC)
 if scale!=1:layer=layer.resize((int(rw*scale),int(rh*scale)),Image.Resampling.LANCZOS)
 x=int(cx-layer.width/2);y=int(bottom-layer.height+math.sin(t*2.5)*2)
 # Ground contact shadow
 d=ImageDraw.Draw(canvas);d.ellipse((int(cx-75*scale),int(bottom-18*scale),int(cx+75*scale),int(bottom+3*scale)),fill=(61,45,40,100))
 canvas.alpha_composite(layer,(x,y))
def card(canvas,x,y,w,h,text,fill='#ffefcb',font=f24):
 d=ImageDraw.Draw(canvas);d.rounded_rectangle((x+4,y+5,x+w+4,y+h+5),radius=11,fill='#354052');d.rounded_rectangle((x,y,x+w,y+h),radius=11,fill=fill,outline='#253340',width=3)
 bb=d.textbbox((0,0),text,font=font);d.text((x+(w-(bb[2]-bb[0]))/2,y+(h-(bb[3]-bb[1]))/2-bb[1]),text,font=font,fill='#26333c')
def shot(t):
 if t<36:return 'office_bg'
 if t<66:return 'meeting_bg'
 if t<72.3:return 'forest_bg'
 return 'office_bg'
def frame(t):
 scene=shot(t); canvas=bgs[scene].convert('RGBA')
 # Animate relative blocking continuously rather than freezing character poses.
 if t<20:
  actor(canvas,male,470+math.sin(t*.42)*12,575,t,True,1.3,1.04)
 elif t<36:
  actor(canvas,male,318+math.sin(t*.5)*8,575,t,True,1.0,.93)
  progress=smooth(1010,720,(t-20)/2.2); actor(canvas,female,progress+math.sin(t*.5)*6,550,t,False,1.2,.80)
 elif t<66:
  actor(canvas,male,340+math.sin(t*.4)*12,590,t,True,1.1,1.0)
  actor(canvas,female,720+math.sin(t*.5)*10,560,t,False,1.0,.80)
 elif t<72.3:
  actor(canvas,male,465,575,t,True,.9,1.03)
 else:
  actor(canvas,male,350+math.sin(t*.4)*9,580,t,True,1.1,1)
  if 75<t<105:
   cx=smooth(1030,715,(t-75)/1.5);cx=smooth(cx,1020,(t-102)/2);actor(canvas,female,cx,560,t,False,1.4,.82)
 # Simple animated foreground props support the spoken bit.
 if 1.0<t<5.0:card(canvas,553,65,322,60,'QUICK MEETING?', '#fff0bc',f24)
 if 9<t<13:card(canvas,590,70,245,55,'LUNCH?', '#ffd78a',f24)
 if 22<t<36:
  card(canvas,580,55,270,48,'YOUR CALENDAR','#fff0c4',f18)
  d=ImageDraw.Draw(canvas)
  for j in range(12):
   if t>23+j*.72:
    x=590+(j%4)*60;y=111+(j//4)*30;d.rounded_rectangle((x,y,x+50,y+20),radius=4,fill=['#f57c66','#6cc2ad','#e1aa5c'][j%3],outline='#29363c',width=2)
 if 39<t<49:
  for j,word in enumerate(['INTRO','CONTEXT','ALIGNMENT','NEXT STEPS']):
   if t>39+j*.7:card(canvas,35,55+j*48,240,39,word,'#fff0bc',f18)
 if 53<t<58:card(canvas,568,70,300,60,'TWO MINUTES?', '#ffdfae',f24)
 if 68<t<72:card(canvas,575,65,265,55,'OFFLINE?', '#fff0bc',f24)
 if 76<t<83:card(canvas,550,60,310,55,'QUICK QUESTION', '#fff0bc',f24)
 if 92<t<101:
  for j in range(4):
   if t>92+j*.65:
    y=int(60+j*60+3*math.sin(t*4+j));card(canvas,40+j*18,y,150,45,'?  ?  ?', '#fff0bc',f24)
 if t>119.6:
  canvas=Image.blend(canvas,Image.new('RGBA',(W,H),'#17263c'),min(1,(t-119.6)/.4))
 return canvas.convert('RGB')
if os.environ.get('CHECK_TIMES'):
 for t in (2,26,42,56,69,80,98,114):frame(t).save('/tmp/rig-%d.png'%t)
 sys.exit(0)
video=out/('rig_test.mp4' if DURATION<120 else 'office_animated_demo_2min.mp4'); silent=out/'rig_silent.mp4'
cmd=[ff,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','22','-pix_fmt','yuv420p',str(silent)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for i in range(int(DURATION*FPS)):p.stdin.write(frame(i/FPS).tobytes())
p.stdin.close()
if p.wait():raise RuntimeError('encoding failed')
subprocess.run([ff,'-y','-loglevel','error','-i',str(silent),'-i',str(wav),'-t',str(DURATION),'-af',f'afade=t=out:st={max(0,DURATION-.3)}:d=0.3','-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',str(video)],check=True);silent.unlink();print(video)
