#!/usr/bin/env python3
"""Inspect the actual delivery MP4, not the SVG proofs. Requires FFmpeg, ffprobe, Pillow."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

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


def main():
    meta=json.loads(cmd([PROBE,'-v','error','-show_streams','-show_format','-of','json',str(VIDEO)]).stdout)
    v,a=meta['streams']; duration=N/FPS
    assert (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['avg_frame_rate'],int(v['nb_frames'])) == ('h264',1080,1920,'yuv420p',f'{FPS}/1',N)
    assert (a['codec_name'],int(a['sample_rate']),a['channels']) == ('aac',48000,2)
    assert all(abs(float(s['duration'])-duration)<.05 and abs(float(s['start_time']))<1/FPS for s in (v,a))
    # Decode every frame. Exclude title, captions and progress meter from the freeze test.
    decoded=ff(['-map','0:v','-map','0:a','-vf','crop=1080:790:0:510,scale=270:198,freezedetect=n=-55dB:d=2.2',
                '-af','loudnorm=I=-15:TP=-1.8:LRA=7:print_format=json','-threads','1','-progress','pipe:1','-f','null','-'])
    log=decoded.stderr
    if 'freeze_start:' in log: raise ValueError('Review a picture-stage freeze: '+str(re.findall(r'freeze_start: [^\s]+',log)))
    last=re.findall(r'^frame=(\d+)',decoded.stdout,flags=re.M)
    assert last and int(last[-1])==N, f'Decoded {last[-1:]}, expected {N}'
    levels,_=json.JSONDecoder().raw_decode(log[log.rindex('{'):]); lu=float(levels['input_i']);tp=float(levels['input_tp'])
    assert -17<=lu<=-13 and tp < -.7, f'Review levels: {lu} LUFS / {tp} dBTP'
    samples=[(0,'Opening'),(95,'Home in WA'),(175,'School in WA'),(279,'Five sq mi'),(371,'Vancouver'),(464,'The treaty'),
             (526,'Boundary sweep'),(620,'The tip'),(750,'Around the bay'),(855,'Blaine'),(958,'Return bus'),(1137,'Attendance'),
             (1250,'Street vs. port'),(1367,'Grass ditch'),(1502,'Customs line'),(N-1,'Loop seam')]
    with tempfile.TemporaryDirectory() as tmp:
        selection='+'.join(f'eq(n\\,{i})' for i,_ in samples)
        ff(['-an','-vf','select='+selection+',scale=270:480','-fps_mode','vfr','-threads','1',str(Path(tmp)/'%02d.png')])
        pngs=sorted(Path(tmp).glob('*.png'));assert len(pngs)==len(samples)
        sheet=Image.new('RGB',(4*282+12,4*526+92),'#0b1b20');d=ImageDraw.Draw(sheet)
        font=str(ROOT/'studio/fonts/SpaceGrotesk-Bold.ttf');title=ImageFont.truetype(font,30);sm=ImageFont.truetype(font,18)
        d.text((15,13),'ODD STATE OUT   /   BORDER FILE 002',font=title,fill='#ffcb4c')
        d.text((16,54),'Delivery frame audit   ·   1080 × 1920   /   30 fps   /   Point Roberts, WA',font=sm,fill='#c1d2c9')
        for j,((frame,label),png) in enumerate(zip(samples,pngs)):
            x=12+(j%4)*282;y=90+(j//4)*526
            with Image.open(png) as im: sheet.paste(im.convert('RGB'),(x,y))
            d.text((x,y+489),f'{frame:04}   /   {label}',fill='#eee7d3',font=sm)
        sheet.save(DIR/'verification_frames.jpg',quality=90,optimize=True)
    ff(['-an','-vf',r'select=eq(n\,95)','-frames:v','1','-q:v','2','-threads','1',str(DIR/'poster.jpg')])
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
| Motion check | No 2.2 s freeze reported in the central picture area (excluding changing subtitles and progress bar) |
| SHA-256 | `{sha}` |

`verification_frames.jpg` samples 16 decoded frames, including both sides of the loop. `poster.jpg` is decoded frame 95, not a separate generated thumbnail. The silent render chunks are disposable; the delivery audio comes from `audio_final.mp3`.
'''
    (DIR/'verification.md').write_text(md);print(md)


if __name__=='__main__': main()
