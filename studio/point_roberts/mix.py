#!/usr/bin/env python3
"""Rebuild the frame edit, timed captions, and stereo master from the selected VO.
Needs Python 3, numpy, pocketsphinx, and FFmpeg with libmp3lame. No network.
"""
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
SR, FPS, BPM = 48000, 30, 124
EDIT = json.loads((DIR/'edit.json').read_text())


def ff(args, data=None):
    return subprocess.run([FF, '-nostdin', '-y', '-hide_banner', '-v', 'error', '-threads', '1',
                           '-filter_threads', '1', *args], input=data, stdout=subprocess.PIPE, check=True).stdout


def raw_ff(x, args):
    return ff(['-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', *args], x.astype('<f4').tobytes())


def tighten(x):
    """Only remove the middle of long quiet intervals. Keep breath, attack and release."""
    w = SR//100
    frames = np.pad(x, (0, -len(x) % w)).reshape(-1, w)
    active = np.sqrt(np.mean(frames**2, axis=1)) > .0068
    # Breath and isolated consonants are protected by a short margin.
    active = np.convolve(active.astype(int), np.ones(5), mode='same') > 0
    ix = np.flatnonzero(active)
    if not len(ix):
        raise ValueError('Empty voice take')
    lo, hi = max(0, ix[0]-1), min(len(frames), ix[-1]+5)
    quiet = np.flatnonzero(~active[lo:hi]) + lo
    runs = np.split(quiet, np.flatnonzero(np.diff(quiet) > 1)+1)
    cuts = [(a[0]+7, a[-1]-10) for a in runs if len(a) > 26]
    start, pieces = lo*w, []
    for a, b in cuts:
        pieces.append(x[start:a*w]); start = b*w
    y = np.concatenate([*pieces, x[start:hi*w]]).copy()
    y[:240] *= np.linspace(0, 1, 240); y[-240:] *= np.linspace(1, 0, 240)
    return y


def words(text):
    return re.findall("[a-z]+(?:'[a-z]+)?", text.lower().replace('’', "'"))


def timing(dec, sig, scene, origin):
    phrases = [words(group[-1]) for group in scene['groups']]
    transcript = sum(phrases, [])
    pcm = raw_ff(sig, ['-ar', '16000', '-ac', '1', '-f', 's16le', '-'])
    dec.set_align_text(' '.join(transcript)); dec.start_utt(); dec.process_raw(pcm, False, True); dec.end_utt()
    aligned = [s for s in dec.seg() if not s.word.startswith('<')]
    if [s.word.split('(')[0] for s in aligned] != transcript:
        raise RuntimeError('Alignment failed: ' + scene['take'])
    groups, i = [], 0
    for entry, phrase in zip(scene['groups'], phrases):
        a, b = aligned[i], aligned[i+len(phrase)-1]
        groups.append(dict(key=entry[0], text=entry[1], start=round(origin + a.start_frame*.01, 4),
                           end=round(origin + (b.end_frame+1)*.01, 4)))
        i += len(phrase)
    return groups


def subtitle_time(t):
    ms = round(t*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def sound_design(voice, timeline):
    """Procedural score, no samples: heartbeat, mechanical ticks, nib, bell, scanner."""
    n = len(voice); rng = np.random.default_rng(49)
    bed = np.zeros((n, 2), dtype=np.float32)
    fx = np.zeros_like(bed)
    times = {c['key']: c['start'] for s in timeline for c in s['groups']}

    def put(track, when, sound, gain, pan=.5):
        i = round(when*SR); a, b = max(i, 0), min(n, i+len(sound))
        if a < b:
            track[a:b] += sound[a-i:b-i, None] * gain * np.array([np.sqrt(1-pan), np.sqrt(pan)])

    def t(sec): return np.arange(round(sec*SR))/SR

    def tone(hz, length, decay, overtone=.16):
        x = t(length)
        return (np.sin(2*np.pi*hz*x) + overtone*np.sin(4*np.pi*hz*x)) * np.exp(-x*decay)*np.minimum(1, x/.005)

    def knock():
        x = t(.19)
        return (np.sin(2*np.pi*(72*x+ .95*(1-np.exp(-32*x))))*np.exp(-24*x)
                + .38*rng.normal(size=len(x))*np.exp(-145*x))*np.minimum(1,x/.002)

    def air(sec):
        x = t(sec); noise = np.convolve(rng.normal(size=len(x)), np.ones(21)/6, 'same')
        return noise*np.sin(np.pi*x/sec)**2

    beat = 60/BPM
    for i in range(math.ceil(n/SR/beat)):
        sec = i*beat
        put(bed, sec, knock(), .12 if i%2 == 0 else .075)
        if i%2 == 0: put(bed, sec+.135, tone(105, .17, 26), .055)
        if i%2: put(bed, sec+beat*.5, tone(940, .06, 68), .023, .66)
        if i%4 == 0: put(bed, sec, tone([110, 98, 123.47, 82.41][(i//8)%4], .8, 4.2), .053, .38)
        if i%4 == 2: put(bed, sec, tone([220, 293.66, 246.94, 164.81][(i//8)%4], .46, 6), .03, .63)
    # A real rest under the punchline, not a second competing music track.
    bed[int(times['chase']*SR):int(times['queue']*SR)] *= .15
    # Fast envelope follower at 10 ms resolution (not a per-sample Python loop).
    w = SR//100
    energy = np.sqrt(np.mean(np.pad(voice, (0, -n%w)).reshape(-1, w)**2, axis=1))
    duck = np.clip(np.convolve(energy, np.ones(13)/13, 'same')/.085, 0, 1)
    bed *= np.interp(np.arange(n)/w, np.arange(len(duck)), 1-.57*duck)[:, None]
    # Cartographic hits are indexed by aligned phrases, not guessed from WPM.
    for j, key in enumerate(['four','area','straight','dayTotal','total','country','queue']):
        put(fx, times[key], knock(), .21, .43+.14*(j%2))
    for key in ['point','parallel','watch','reverse','street','tomorrow']:
        put(fx, times[key]-.21, air(.25), .15, .56)
    for i, key in enumerate(['homeWA','alsoWA','north','south','miles','kids']):
        put(fx, times[key]+.035, tone(660+82*(i%2), .23, 17), .103, .35+.3*(i%2))
    for i in range(6): put(fx, times['total']+i*.065, tone(730+i*68,.055,52), .06)
    put(fx, times['bell'], tone(784,.65,6)+.36*tone(1175,.65,8), .19, .54)
    put(fx, times['year']+.03, air(.55), .085, .34)
    put(fx, times['ditch'], air(.28), .055, .65)
    put(fx, times['queue']+.16, tone(440,.25,11), .084)
    mix = bed+fx+voice[:,None]
    mix[:192] *= np.linspace(0,1,192)[:,None]
    mix[-480:] *= np.linspace(1,0,480)[:,None]
    return mix


def main():
    takes=[]
    for scene in EDIT:
        f=DIR/'vo'/(scene['take']+'.mp3')
        data=ff(['-i', str(f), '-ac', '1', '-ar', str(SR), '-af', 'highpass=f=72', '-f', 'f32le', '-'])
        takes.append(tighten(np.frombuffer(data, '<f4')))
    gap=round(.075*SR); tempo=sum(map(len,takes))/(112*60/BPM*SR-len(takes)*gap)
    print(f'VO pacing: {tempo:.3f}× after silence edits')
    if not .95 < tempo < 1.30: raise ValueError('Review tempo before mixing')
    dec=Decoder(samprate=16000, loglevel='ERROR'); chunks=[]; scenes=[]; pos=0
    for i,(take,scene) in enumerate(zip(takes,EDIT)):
        data=raw_ff(take, ['-af', f'atempo={tempo:.7f}', '-f', 'f32le', '-'])
        x=np.frombuffer(data,'<f4').copy()
        voiced=x[np.abs(x)>.024]; x*=.172/np.sqrt(np.mean(voiced**2)); x=.88*np.tanh(x/.88)
        dur=(len(x)+gap)/SR
        scenes.append(dict(id=scene['scene'], start=round(pos/SR,4), end=round(pos/SR+dur,4),
                           groups=timing(dec,x,scene,pos/SR)))
        chunks.extend([x, np.zeros(gap, dtype=np.float32)]); pos+=len(x)+gap
    voice=np.concatenate(chunks); nframes=math.ceil(len(voice)/(SR//FPS))
    voice=np.pad(voice, (0,nframes*(SR//FPS)-len(voice)))
    scenes[-1]['end']=nframes/FPS
    master=sound_design(voice,scenes)
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)/'mix.wav'
        with wave.open(str(tmp),'wb') as out:
            out.setparams((2,2,SR,0,'NONE','not compressed'))
            out.writeframes((np.clip(master,-.995,.995)*32767).astype('<i2').tobytes())
        # Two-pass constant-gain mastering; explicit true-peak ceiling before lossy delivery.
        opts=['-i',str(tmp),'-af','loudnorm=I=-15:TP=-1.8:LRA=7:print_format=json','-f','null','-']
        report=subprocess.run([FF,'-nostdin','-hide_banner','-threads','1','-filter_threads','1',*opts],
                              stderr=subprocess.PIPE, check=True, text=True).stderr
        m,_=json.JSONDecoder().raw_decode(report[report.rindex('{'):]); pairs={'measured_I':'input_i','measured_TP':'input_tp',
            'measured_LRA':'input_lra','measured_thresh':'input_thresh','offset':'target_offset'}
        ln='loudnorm=I=-15:TP=-1.8:LRA=7:linear=true:'+':'.join(f'{k}={m[v]}' for k,v in pairs.items())
        ff(['-i',str(tmp),'-af',ln,'-ar',str(SR),'-c:a','libmp3lame','-b:a','256k','-threads','1',str(DIR/'audio_final.mp3')])
    (DIR/'timeline.json').write_text(json.dumps(dict(fps=FPS,frames=nframes,bpm=BPM,scenes=scenes),indent=2)+'\n')
    groups=[g for s in scenes for g in s['groups']]
    subs=[]
    for i,g in enumerate(groups):
        a=g['start']; limit=groups[i+1]['start'] if i+1<len(groups) else scenes[-1]['end']
        b=min(g['end']+.10,limit); subs.append(f"{i+1}\n{subtitle_time(a)} --> {subtitle_time(b)}\n{g['text']}\n")
    (DIR/'captions.srt').write_text('\n'.join(subs))
    for s in scenes: print(s['id'],s['start'],s['end'])
    print(f'Master: {nframes} frames at {FPS} fps / {nframes/FPS:.3f}s')


if __name__ == '__main__':
    main()
