"""Lay out recorded dialogue and create a timing map for the animation."""
import os, wave, json, subprocess, math
from pathlib import Path
import numpy as np
import imageio_ffmpeg
P=Path(__file__).resolve().parents[1];(P/'output').mkdir(exist_ok=True);ff=imageio_ffmpeg.get_ffmpeg_exe();rate=24000;dur=120
starts=[0.4,13,26,37,50,62,77,90];mix=np.zeros(rate*dur,dtype=np.float32);levels=[]
for i,start in enumerate(starts):
 wav=P/'audio'/f'work{i+1:02}.wav';subprocess.run([ff,'-y','-v','error','-i',str(P/'audio'/f'{i+1:02}.mp3'),'-ar',str(rate),'-ac','1','-c:a','pcm_s16le',str(wav)],check=True)
 with wave.open(str(wav),'rb') as f:a=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(np.float32)/32768
 first=int(start*rate);mix[first:first+len(a)]+=a*.8
 vals=[min(1,float(np.sqrt(np.mean(a[j:j+2000]**2)))*12) for j in range(0,len(a),2000) if len(a[j:j+2000])]
 levels.append({'start':start,'end':start+len(a)/rate,'speaker':'man' if i%2==0 else 'woman','levels':vals});wav.unlink()
# Light procedural percussive accents: no copyrighted music or samples.
for t in [11.8,23.2,36.1,48.6,60.3,74.5,88.2,103.6,109.0,114.5]:
 n=int(rate*.16);x=np.arange(n)/rate; env=np.exp(-x*25);sound=.07*np.sin(2*np.pi*(480-150*x)*x)*env; i=int(t*rate);mix[i:i+n]+=sound
mix=np.clip(mix,-.97,.97);samples=(mix*32767).astype('<i2')
with wave.open(str(P/'output'/'dialogue_mix.wav'),'wb') as f:f.setparams((1,2,rate,len(samples),'NONE','not compressed'));f.writeframes(samples.tobytes())
(P/'motion'/'timing.json').write_text(json.dumps({'fps':12,'duration':dur,'lines':levels},separators=(',',':')))
print('dialogue ends',levels[-1]['end'])
