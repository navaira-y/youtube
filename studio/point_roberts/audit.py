#!/usr/bin/env python3
"""Inspect the actual delivery MP4, not the SVG proofs. Requires FFmpeg, ffprobe, Pillow and NumPy."""
import hashlib
import json
import os
import re
import struct
import subprocess
import tempfile
from pathlib import Path

os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/'videos/02-point-roberts'
VIDEO=DIR/'final_short.mp4'
FF=os.environ.get('FFMPEG','ffmpeg')
PROBE=os.environ.get('FFPROBE','ffprobe')
TL=json.loads((DIR/'timeline.json').read_text()); FPS=TL['fps']; N=TL['frames']


def cmd(args):
    return subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)


def ff(args):
    return cmd([FF,'-nostdin','-nostats','-hide_banner','-y','-threads','1','-filter_threads','1',
                '-filter_complex_threads','1','-xerror','-i',str(VIDEO),*args])


def loop_seam(duration):
    base=[FF,'-nostdin','-v','error','-threads','1','-filter_threads','1','-xerror','-i',str(VIDEO)]
    # Compare the first/last desk, not the different words at the subtitle baseline.
    w,h=240,203
    pix=subprocess.check_output([*base,'-an','-vf',f'select=eq(n\\,0)+eq(n\\,{N-1}),crop=960:812:48:440,scale={w}:{h},format=gray',
                               '-frames:v','2','-fps_mode','passthrough','-threads','1','-f','rawvideo','-'])
    assert len(pix)==2*w*h
    mae=sum(abs(a-b) for a,b in zip(pix[:w*h],pix[w*h:]))/(w*h)
    # Trim codec padding at the actual loop point, then compare both stereo channels.
    audio=subprocess.check_output([*base,'-vn','-af',f"atrim=end_sample={round(duration*48000)},aselect='lt(t,.05)+gt(t,{duration-.08:.3f})'",
                                 '-ar','48000','-ac','2','-c:a','pcm_s16le','-threads','1','-f','s16le','-'])
    jump=max(abs(a-b) for a,b in zip(struct.unpack('<hh',audio[:4]),struct.unpack('<hh',audio[-4:])))/32768
    assert mae<3.0 and jump<.03, f'Review the loop: luma difference {mae:.2f}, sample jump {jump:.4f}'
    return mae,jump


def verify_read():
    def mono(path,dry=False):
        b=subprocess.check_output([FF,'-nostdin','-v','error','-xerror','-threads','1','-filter_threads','1','-i',str(path),'-vn',
                                  *(['-af','highpass=f=60'] if dry else []),'-ar','48000','-ac','1','-f','f32le','-'])
        return np.frombuffer(b,'<f4')
    def similarity(x,y): return float(np.dot(x,y)/np.sqrt(np.dot(x,x)*np.dot(y,y)))
    # Zero-lag waveform comparison: establishing that the chosen performances made it into the mux,
    # not a timbre classifier or a subjective score for how natural a voice sounds.
    master=mono(VIDEO);refs=[];scores=[]
    for e,s in zip(json.loads((DIR/'edit.json').read_text()),TL['scenes'],strict=True):
        x=mono(DIR/'vo'/(e['take']+'.flac'),True);a=round(s['start']*48000)
        scores.append(similarity(master[a:a+len(x)],x))
        if len(refs)<2:refs.append(x)
    pickup=np.concatenate(refs);review=mono(DIR/'review/michigan_voice_test.mp3')
    assert len(review)==len(pickup),'Approved opening length differs'
    match=similarity(pickup,review);low=min(scores)
    assert match>.98 and low>.93, f'Review performance/timing: {match:.4f}, {scores}'
    return match,low


def main():
    meta=json.loads(cmd([PROBE,'-v','error','-show_streams','-show_format','-of','json',str(VIDEO)]).stdout)
    v,a=meta['streams']; duration=N/FPS
    assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['avg_frame_rate'],int(v['nb_frames'])) == ('h264',1080,1920,'yuv420p',f'{FPS}/1',N)
    assert (a['codec_name'],int(a['sample_rate']),a['channels']) == ('aac',48000,2)
    assert all(v.get(k)=='bt709' for k in ('color_space','color_transfer','color_primaries'))
    assert all(abs(float(s['duration'])-duration)<.05 and abs(float(s['start_time']))<1/FPS for s in (v,a))
    # Test the acting/map area, excluding both normal subtitles and the special upper captions during the fold-out.
    decoded=ff(['-map','0:v','-map','0:a','-vf','crop=960:812:48:440,scale=240:203,freezedetect=n=-55dB:d=2.2',
                '-af','loudnorm=I=-15:TP=-1.8:LRA=7:print_format=json','-threads','1','-progress','pipe:1','-f','null','-'])
    log=decoded.stderr
    if 'freeze_start:' in log: raise ValueError('Review a picture-stage freeze: '+str(re.findall(r'freeze_start: [^\s]+',log)))
    last=re.findall(r'^frame=(\d+)',decoded.stdout,flags=re.M)
    assert last and int(last[-1])==N, f'Decoded {last[-1:]}, expected {N}'
    levels,_=json.JSONDecoder().raw_decode(log[log.rindex('{'):]); lu=float(levels['input_i']);tp=float(levels['input_tp'])
    assert -17<=lu<=-13 and tp < -.7, f'Review levels: {lu} LUFS / {tp} dBTP'
    seam,jump=loop_seam(duration);pick,stems=verify_read()
    q={g['key']:g['start'] for s in TL['scenes'] for g in s['groups']}
    shots=[('canada',.52,'Border flash'),('bold',.44,'The teacher'),('point',1.09,'Point Roberts'),('blaine',.42,'Blaine'),
           ('water',.39,'Wishful route'),('great',.93,'Not a ferry'),('duck',.77,'Duck shortcut'),('britain',.45,'The ruler'),
           ('parallel',.17,'49th parallel'),('peninsula',.66,'Washington tip'),('american',.56,'The ditch'),('around',.41,'25 mi to class'),
           ('two',.63,'Some getaway'),('period',.45,'Before algebra'),('reverse',.69,'Return trip'),('day',.46,'Four total'),
           ('desk',.61,'Show your work'),('got',.69,'Excused')]
    samples=[(0,'The late slip'),*[(round((q[key]+offset)*FPS),label) for key,offset,label in shots],(N-1,'Loop seam')]
    assert len(samples)==20 and [i for i,_ in samples]==sorted(set(i for i,_ in samples))
    cover=round((q['canada']+.04)*FPS)
    with tempfile.TemporaryDirectory() as tmp:
        selection='+'.join(f'eq(n\\,{i})' for i,_ in samples)
        ff(['-an','-vf','select='+selection+',scale=270:480','-fps_mode','vfr','-threads','1',str(Path(tmp)/'%02d.png')])
        pngs=sorted(Path(tmp).glob('*.png'));assert len(pngs)==len(samples)
        sheet=Image.new('RGB',(4*282+12,((len(samples)+3)//4)*526+92),'#0b1b20');d=ImageDraw.Draw(sheet)
        font=str(ROOT/'studio/fonts/SpaceGrotesk-Bold.ttf');title=ImageFont.truetype(font,30);sm=ImageFont.truetype(font,18)
        d.text((15,13),'POINT ROBERTS   /   THE LATE SLIP',font=title,fill='#ffcb4c')
        d.text((16,54),'Delivery frame audit   ·   1080 × 1920   /   30 fps   /   Point Roberts, WA',font=sm,fill='#c1d2c9')
        for j,((frame,label),png) in enumerate(zip(samples,pngs)):
            x=12+(j%4)*282;y=90+(j//4)*526
            with Image.open(png) as im: sheet.paste(im.convert('RGB'),(x,y))
            d.text((x,y+489),f'{frame:04}   /   {label}',fill='#eee7d3',font=sm)
        sheet.save(DIR/'verification_frames.jpg',quality=90,optimize=True)
    ff(['-an','-vf',f'select=eq(n\\,{cover})','-frames:v','1','-q:v','2','-threads','1',str(DIR/'poster.jpg')])
    with VIDEO.open('rb') as src: sha=hashlib.file_digest(src,'sha256').hexdigest()
    md=f'''# Delivery check · Point Roberts

Measured on `final_short.mp4` after the final mux, not inferred from the project settings.

| Check | Result |
|---|---|
| Picture | H.264 {v['profile']}, 1080 × 1920, {v['pix_fmt']}, BT.709 |
| Frame count / cadence | {N:,} decoded frames at {FPS} fps; frames 0–{N-1} |
| Video / audio duration | {float(v['duration']):.3f} s / {float(a['duration']):.3f} s; both start at zero |
| Sound | AAC stereo, 48 kHz · {lu:.2f} LUFS integrated · {tp:.2f} dBTP |
| Size | {VIDEO.stat().st_size:,} bytes |
| Decode | Entire picture and sound streams decoded with FFmpeg `-xerror` |
| Motion check | No 2.2 s freeze reported in the acting/map region, without counting the captions |
| Performance identity / sync | Approved review vs. first two dry takes: {pick:.3f} normalized waveform similarity at zero lag; lowest of eight dry-take vs. muxed-mix comparisons: {stems:.3f} |
| Loop seam | First/last desk crop: {seam:.2f} mean absolute luma levels apart (8-bit); last→first audio sample step: {jump:.5f} of full scale |
| SHA-256 | `{sha}` |

`verification_frames.jpg` samples {len(samples)} decoded frames, including both sides of the loop. `poster.jpg` is decoded frame {cover}, not a separate generated thumbnail. The silent render chunks are disposable; the delivery audio comes from `audio_final.mp3`.
'''
    (DIR/'verification.md').write_text(md);print(md)


if __name__=='__main__': main()
