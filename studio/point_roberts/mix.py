#!/usr/bin/env python3
"""Mix the approved Michigan-reference performance. No time stretch, pause gate or pitch shift."""
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np
from pocketsphinx import Decoder

DIR = Path(__file__).resolve().parents[2] / 'videos/02-point-roberts'
FF = os.environ.get('FFMPEG') or shutil.which('ffmpeg') or 'ffmpeg'
SR, FPS, BPM = 48000, 30, 102
EDIT = json.loads((DIR/'edit.json').read_text())


def ff(args, data=None):
    return subprocess.run([FF,'-nostdin','-hide_banner','-y','-v','error','-threads','1','-filter_threads','1',*args],
                          input=data, stdout=subprocess.PIPE, check=True).stdout


def words(text):
    return re.findall("[a-z]+(?:'[a-z]+)?",text.lower().replace('’',"'"))


def align(dec, x, groups, origin):
    phrases=[words(g[-1]) for g in groups]; expected=sum(phrases,[])
    pcm=ff(['-f','f32le','-ar',str(SR),'-ac','1','-i','-','-ar','16000','-f','s16le','-'],x.astype('<f4').tobytes())
    dec.set_align_text(' '.join(expected));dec.start_utt();dec.process_raw(pcm,False,True);dec.end_utt()
    got=[s for s in dec.seg() if not s.word.startswith('<')]
    if [s.word.split('(')[0] for s in got]!=expected:raise ValueError(f'Check alignment: {expected}')
    i=0; result=[]
    for g,phrase in zip(groups,phrases):
        a,b=got[i],got[i+len(phrase)-1];i+=len(phrase)
        result.append(dict(key=g[0],text=g[1],start=round(origin+a.start_frame/100,4),end=round(origin+(b.end_frame+1)/100,4)))
    return result


def foley(voice,scenes):
    n=len(voice); stems={g['key']:g for s in scenes for g in s['groups']}; q={k:v['start'] for k,v in stems.items()}
    fx=np.zeros((n,2),np.float32); music=np.zeros_like(fx);rng=np.random.default_rng(1846)
    def put(dst,sec,s,g,p=.5):
        i=round(sec*SR);a=max(i,0);b=min(n,i+len(s))
        if b>a:dst[a:b]+=s[a-i:b-i,None]*g*np.array([np.sqrt(1-p),np.sqrt(p)])
    def t(d):return np.arange(max(2,round(SR*d)))/SR
    def thump(f=92,d=.16):
        z=t(d);return np.minimum(1,z/.002)*(np.sin(2*np.pi*(f*z+.8*(1-np.exp(-32*z))))*np.exp(-29*z)+rng.normal(0,.28,len(z))*np.exp(-115*z))
    def brush(d,rough=1):
        z=t(d); noise=np.convolve(rng.standard_normal(len(z)),np.ones(10)/5,'same'); env=np.sin(np.pi*z/d)**1.2
        return noise*env*(.47+.53*np.abs(np.sin(2*np.pi*(37*z+rough*8*z*z))))
    def string(hz,d):
        z=t(d);return (np.sin(2*np.pi*hz*z)+.39*np.sin(4*np.pi*hz*z)*np.exp(-9*z)+.18*np.sin(6*np.pi*hz*z))*np.exp(-7*z)*np.minimum(1,z/.004)
    def reed():
        z=t(.21);f=244+91*np.sin(np.pi*z/.21)-30*z/.21;ph=2*np.pi*np.cumsum(f)/SR
        return np.sin(np.pi*z/.21)**.8*(.38*np.sin(ph)+.51*np.sin(2*ph)+.31*np.sin(4*ph)+.13*np.sin(7*ph))
    # Air in the first sentence. A little pizzicato under the journey, never a continuous sell.
    beat=60/BPM
    for i in range(math.ceil(n/SR/beat)):
        sec=q['point']+i*beat
        if sec>=n/SR or sec>=q['teacher']:break
        if q['great']<sec<q['year']+.35 or q['american']-.2<sec<q['first']:continue
        if i%4 in (0,3):put(music,sec,string([98,123.47,110,82.41][(i//4)%4],.57),.066,.46)
        if i%8 in (2,7):put(music,sec+beat*.085,string([246.94,293.66][i%2],.37),.038,.62)
    # The prop, not the cut, makes the noise.
    put(fx,.05,brush(.16),.15);put(fx,.18,thump(74),.18)
    put(fx,q['late'],brush(.32),.14,.61);put(fx,q['bold']+.03,thump(370,.07),.10,.61)
    put(fx,q['look']-.15,brush(.24),.19,.42);put(fx,q['across'],brush(.47),.11,.42)
    put(fx,q['great']+.16,brush(.22),.12,.35)
    put(fx,stems['duck']['end']+.04,reed(),.20,.59)
    put(fx,q['year']+.14,thump(149),.26,.54);put(fx,q['drew'],brush(q['parallel']+.33-q['drew']),.082,.58)
    put(fx,q['american']+.09,thump(83),.16,.46)
    # A nervous 124 BPM heartbeat belongs only to the dash to class. Stop it dead at customs.
    for j in range(7):
        sec=q['bus']+.14+j*60/124
        put(fx,sec,thump(61,.14),.092);put(fx,sec+.115,thump(78,.095),.059)
    put(fx,q['two']+.14,thump(415,.06),.075,.66)
    # These four gate cues share their offsets with the bus path in map.mjs.
    for j,sec in enumerate([q['enter']+.06,q['back']+.35,q['reverse']+.13,q['four']-.14]):
        put(fx,sec,thump(270,.095),.18,.38+.22*(j%2));put(fx,sec+.09,string(560+j*40,.13),.082)
    z=t(.69);bell=(np.sin(2*np.pi*751*z)+.5*np.sin(2*np.pi*1180*z)+.22*np.sin(2*np.pi*1792*z))*np.exp(-5*z)*np.minimum(1,z/.004)
    put(fx,q['bell']+.18,bell,.18,.6)
    put(fx,q['show']+.02,brush(.27),.16,.40)
    for j in range(6):
        sec=q['sure']+.14+j*.152;put(fx,sec,brush(.15,j+1),.16+j*.008,.3+j*.072);put(fx,sec+.12,thump(135+j*13,.06),.093)
    put(fx,q['got']+.38,thump(65,.29),.26,.56);put(fx,q['short']-.12,brush(.35),.14)
    # Scene-based rests plus mild dialogue ducking; leave the actual read untouched.
    w=480;env=np.sqrt(np.mean(np.pad(voice,(0,-n%w)).reshape(-1,w)**2,axis=1))
    duck=1-.35*np.clip(np.convolve(env,np.ones(12)/12,'same')/.12,0,1)
    music*=np.interp(np.arange(n)/w,np.arange(len(duck)),duck)[:,None]
    out=voice[:,None]+fx+music;out[:144]*=np.linspace(0,1,144)[:,None];out[-240:]*=np.linspace(1,0,240)[:,None]
    return out


def stamp(t):
    ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def main():
    dec=Decoder(samprate=16000,loglevel='ERROR');scenes=[];chunks=[];pos=0
    for item in EDIT:
        raw=ff(['-i',str(DIR/'vo'/(item['take']+'.flac')),'-af','highpass=f=60','-ar',str(SR),'-ac','1','-f','f32le','-'])
        x=np.frombuffer(raw,'<f4');gap=round(item['gap']*SR);a=pos/SR;pos+=len(x)+gap
        scenes.append(dict(id=item['scene'],start=round(a,4),end=round(pos/SR,4),groups=align(dec,x,item['groups'],a)))
        chunks.extend([x,np.zeros(gap,np.float32)])
    v=np.concatenate(chunks);nf=math.ceil(len(v)/(SR//FPS));v=np.pad(v,(0,nf*(SR//FPS)-len(v)));scenes[-1]['end']=nf/FPS
    mix=foley(v,scenes);mix*=min(1,.95/max(.01,float(np.max(np.abs(mix)))))
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp=Path(tmpdir)/'mix.wav'
        with wave.open(str(tmp),'wb') as out:
            out.setparams((2,2,SR,0,'NONE','not compressed'));out.writeframes((mix*32767).astype('<i2').tobytes())
        base='loudnorm=I=-15.5:TP=-1.8:LRA=9'
        report=subprocess.run([FF,'-nostdin','-hide_banner','-threads','1','-filter_threads','1','-i',str(tmp),'-af',base+':print_format=json','-f','null','-'],capture_output=True,text=True,check=True).stderr
        m,_=json.JSONDecoder().raw_decode(report[report.rindex('{'):]);keys={'measured_I':'input_i','measured_TP':'input_tp','measured_LRA':'input_lra','measured_thresh':'input_thresh','offset':'target_offset'}
        ln=base+':linear=true:'+':'.join(f'{k}={m[v]}' for k,v in keys.items())
        ff(['-i',str(tmp),'-af',ln,'-ar',str(SR),'-c:a','libmp3lame','-b:a','256k','-threads','1',str(DIR/'audio_final.mp3')])
    (DIR/'timeline.json').write_text(json.dumps(dict(fps=FPS,frames=nf,bpm=BPM,scenes=scenes),indent=2)+'\n')
    groups=[g for s in scenes for g in s['groups']];sub=[]
    for i,g in enumerate(groups):
        limit=groups[i+1]['start'] if i+1<len(groups) else nf/FPS;end=min(g['end']+.11,limit)
        sub.append(f"{i+1}\n{stamp(g['start'])} --> {stamp(end)}\n{g['text']}\n")
    (DIR/'captions.srt').write_text('\n'.join(sub));print(f'{nf} frames · {nf/FPS:.3f}s')
    for s in scenes:print(s['id'],s['start'],s['end'],[(g['key'],g['start']) for g in s['groups']])


if __name__=='__main__': main()
