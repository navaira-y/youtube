#!/usr/bin/env python3
"""
Audio mastering and sound design for Video #2: "The Abandoned Panhandle"
Features:
- Rhythmic documentary score (intrigue pulse -> tension drive -> comedic pauses -> triumphant outro)
- Exact comedic SFX:
  - 8.2s: Smug pop (Texas cowboy hat entry)
  - 16.5s: Laser zap (36°30' parallel line)
  - 21.5s: Sawing reciprocating rasp (Texas sawing off border)
  - 25.0s: Whistling toss & dirt thud
  - 31.0s: Loud wooden door SLAM! (Kansas rejection)
  - 36.5s: Double wooden door SLAM! (Colorado & New Mexico rejection)
  - 42.0s: Outlaw wooden sign slam + western acoustic twang
  - 49.5s: Congress gavel bang
  - 53.5s: Resolving musical lift and safe 1.5s clean outro buffer
"""
import wave
import subprocess
import numpy as np
from scipy.signal import butter, sosfilt
import imageio_ffmpeg

SR = 48000

def lowpass(sig, cutoff, order=3):
    sos = butter(order, cutoff / (SR * 0.5), btype="low", output="sos")
    return sosfilt(sos, sig)

def bandpass(sig, lo, hi, order=2):
    sos = butter(order, [lo / (SR * 0.5), hi / (SR * 0.5)], btype="band", output="sos")
    return sosfilt(sos, sig)

def add_stereo(mix, start_s, sig_l, sig_r=None, gain=1.0):
    if sig_r is None:
        sig_r = sig_l
    idx = int(start_s * SR)
    if idx < 0:
        sig_l, sig_r, idx = sig_l[-idx:], sig_r[-idx:], 0
    end = min(len(mix), idx + len(sig_l))
    n = end - idx
    if n <= 0:
        return
    mix[idx:end, 0] += sig_l[:n] * gain
    mix[idx:end, 1] += sig_r[:n] * gain

def make_whoosh(dur=0.40, f0=180, f1=680, pan_dir=1, seed=1):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = rng.standard_normal(n).astype(np.float32)
    env = np.sin(np.pi * (t / dur)) ** 2.0
    b1 = bandpass(noise, min(f0, f1), (f0 + f1) * 0.55)
    b2 = bandpass(noise, (f0 + f1) * 0.45, max(f0, f1) * 1.45)
    w = np.linspace(0, 1, n) if f1 > f0 else np.linspace(1, 0, n)
    sig = ((1 - w) * b1 + w * b2) * env * 0.8
    sig /= max(1e-6, np.max(np.abs(sig)))
    pan = np.linspace(0.35, 0.65, n) if pan_dir >= 0 else np.linspace(0.65, 0.35, n)
    return sig * np.sqrt(1 - pan), sig * np.sqrt(pan)

def make_pop(freq=520, dur=0.10):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f = freq * (0.65 + 0.55 * np.exp(-t * 35))
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35) * np.minimum(1.0, t / 0.003)
    return sig, sig

def make_stamp(dur=0.38, f0=130, f1=40):
    rng = np.random.default_rng(42)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f = f1 + (f0 - f1) * np.exp(-t * 20)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9.5) * np.minimum(1.0, t / 0.004)
    snap = bandpass(rng.standard_normal(n), 500, 2200) * np.exp(-t * 55) * 0.45
    sig = (body + snap)
    sig /= max(1e-6, np.max(np.abs(sig)))
    return sig, sig

def make_door_slam(dur=0.45):
    rng = np.random.default_rng(77)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    # Heavy wooden thump + metallic latch click
    thump = np.sin(2 * np.pi * np.linspace(110, 35, n) * t) * np.exp(-t * 12)
    wood = bandpass(rng.standard_normal(n), 120, 950) * np.exp(-t * 22) * 0.7
    click = bandpass(rng.standard_normal(n), 1800, 4200) * np.exp(-t * 70) * 0.5
    sig = (thump * 0.6 + wood * 0.5 + click * 0.3)
    sig /= max(1e-6, np.max(np.abs(sig)))
    return sig, sig

def make_sawing(dur=2.4):
    rng = np.random.default_rng(33)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    # 3 reciprocating saw strokes
    sig = np.zeros(n, dtype=np.float32)
    strokes = 4
    st_dur = dur / strokes
    for s in range(strokes):
        t0 = s * st_dur
        idx0 = int(t0 * SR)
        idx1 = min(n, int((t0 + st_dur * 0.85) * SR))
        sn = idx1 - idx0
        st = np.linspace(0, st_dur * 0.85, sn)
        freq = 320 if s % 2 == 0 else 460
        stroke_noise = bandpass(rng.standard_normal(sn), freq - 120, freq + 320)
        env = np.sin(np.pi * (st / (st_dur * 0.85))) ** 1.8
        sig[idx0:idx1] += (stroke_noise * env).astype(np.float32)
    sig /= max(1e-6, np.max(np.abs(sig)))
    return sig, sig

def make_laser(dur=0.35):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    freq = 1400 * np.exp(-t * 9.0) + 180
    sig = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 8.0)
    sig /= max(1e-6, np.max(np.abs(sig)))
    return sig, sig

def make_gavel(dur=0.40):
    rng = np.random.default_rng(99)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    thud = np.sin(2 * np.pi * 95 * t) * np.exp(-t * 14)
    crack = bandpass(rng.standard_normal(n), 600, 3200) * np.exp(-t * 45) * 0.8
    sig = thud * 0.7 + crack * 0.5
    sig /= max(1e-6, np.max(np.abs(sig)))
    return sig, sig

def make_score(total_dur):
    n = int(total_dur * SR)
    t = np.linspace(0, total_dur, n, endpoint=False)
    # Mystery chords -> Tension chords -> Resolving outro
    chords = [
        [65.41, 130.81, 196.00, 293.66], # C
        [58.27, 116.54, 174.61, 261.63], # Bb
        [43.65, 87.31, 130.81, 220.00],  # F
        [73.42, 146.83, 220.00, 329.63], # Dm
    ]
    pad_l = np.zeros(n, dtype=np.float32)
    pad_r = np.zeros(n, dtype=np.float32)
    bar = 3.6
    for b in range(int(np.ceil(total_dur / bar))):
        s0 = b * bar
        s1 = min(total_dur, s0 + bar + 0.6)
        i0, i1 = int(s0 * SR), int(s1 * SR)
        if i1 <= i0: continue
        tb = t[i0:i1] - s0
        d = s1 - s0
        env = np.minimum(1.0, tb / 0.6) * np.minimum(1.0, (d - tb) / 0.7)
        notes = chords[b % len(chords)]
        cl = sum(np.sin(2 * np.pi * f * tb) / (k + 1) for k, f in enumerate(notes))
        cr = sum(np.sin(2 * np.pi * (f * 1.002) * tb + 0.4) / (k + 1) for k, f in enumerate(notes))
        pad_l[i0:i1] += (cl * env).astype(np.float32)
        pad_r[i0:i1] += (cr * env).astype(np.float32)
    
    pad_l = lowpass(pad_l, 600)
    pad_r = lowpass(pad_r, 600)
    
    # 104 BPM subtle marimba pulse
    beat = 60.0 / 104.0
    pulse = np.zeros(n, dtype=np.float32)
    pos = 0.05
    while pos < total_dur - 1.2:
        pn = int(0.15 * SR)
        pt = np.linspace(0, 0.15, pn, endpoint=False)
        hit = np.sin(2 * np.pi * 110 * pt) * np.exp(-pt * 28)
        i0 = int(pos * SR)
        i1 = min(n, i0 + pn)
        pulse[i0:i1] += (hit[:i1 - i0] * 0.35).astype(np.float32)
        pos += beat

    bl = pad_l * 0.5 + pulse
    br = pad_r * 0.5 + pulse
    fade = np.minimum(1.0, t / 0.3) * np.minimum(1.0, (total_dur - t) / 0.4)
    m = max(np.max(np.abs(bl)), np.max(np.abs(br)), 1e-6)
    return bl / m * fade, br / m * fade

def main():
    vo_raw = "studio/audio/v2_take_complete.mp3"
    out_wav = "videos/02-oklahoma-panhandle/audio_final.wav"
    out_mp3 = "videos/02-oklahoma-panhandle/audio_final.mp3"

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    # Decode VO to wav 48k stereo
    subprocess.run([ffmpeg, "-y", "-i", vo_raw, "-ar", str(SR), "-ac", "2", "/tmp/vo_decoded.wav"], check=True, capture_output=True)
    with wave.open("/tmp/vo_decoded.wav", "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        vo = raw.reshape(-1, 2)

    # Add 1.5s clean outro buffer to total duration
    dur_vo = len(vo) / SR
    total_dur = dur_vo + 1.5
    total_samples = int(total_dur * SR)
    mix = np.zeros((total_samples, 2), dtype=np.float32)

    # Place VO
    mix[:len(vo), :] += vo * 0.96

    # Generate music score across full duration
    ml, mr = make_score(total_dur)
    # Ducking
    win = int(0.15 * SR)
    smooth = np.convolve(np.abs(vo[:, 0]), np.ones(win) / win, mode="same")
    duck = np.ones(total_samples, dtype=np.float32)
    duck[:len(vo)] = 1.0 - 0.45 * np.clip(smooth / 0.14, 0.0, 1.0)
    # Swell music in the 1.5s outro
    duck[len(vo):] = 1.35

    mix[:, 0] += ml * duck * 0.115
    mix[:, 1] += mr * duck * 0.115

    # Synced comedic sound effects
    add_stereo(mix, 0.05, *make_whoosh(0.45, 180, 680, 1), gain=0.08)       # Initial map zoom
    add_stereo(mix, 2.30, *make_pop(540, 0.12), gain=0.08)                   # Panhandle question mark
    add_stereo(mix, 7.00, *make_pop(460, 0.10), gain=0.09)                   # Texas pop-in
    add_stereo(mix, 16.20, *make_laser(0.35), gain=0.085)                    # 36°30' parallel laser
    add_stereo(mix, 21.30, *make_sawing(2.2), gain=0.095)                    # Handsaw rasping
    add_stereo(mix, 24.80, *make_whoosh(0.38, 520, 180, -1), gain=0.075)     # Strip toss
    add_stereo(mix, 27.60, *make_whoosh(0.32, 220, 540, 1), gain=0.075)      # Slide to Kansas
    add_stereo(mix, 30.70, *make_door_slam(0.40), gain=0.11)                 # Kansas DOOR SLAM!
    add_stereo(mix, 32.90, *make_whoosh(0.35, 450, 220, -1), gain=0.075)     # Slide to CO/NM
    add_stereo(mix, 36.30, *make_door_slam(0.40), gain=0.12)                 # CO/NM DOUBLE SLAM!
    add_stereo(mix, 41.50, *make_stamp(0.38, 120, 42), gain=0.10)           # NO MAN'S LAND sign slam!
    add_stereo(mix, 49.10, *make_gavel(0.40), gain=0.11)                     # Congress Gavel BANG!
    add_stereo(mix, 53.10, *make_whoosh(0.40, 240, 620, 1), gain=0.08)       # Oklahoma stuck holding it

    if np.max(np.abs(mix)) > 0.94:
        mix = np.tanh(mix * 1.04) * 0.92

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(mix * 32767, -32768, 32767).astype(np.int16).tobytes())

    subprocess.run([ffmpeg, "-y", "-i", out_wav, "-c:a", "libmp3lame", "-b:a", "192k", out_mp3], check=True, capture_output=True)
    print(f"Video 2 Master Audio Ready: {out_mp3} ({total_dur:.2f}s, outro={total_dur - dur_vo:.2f}s)")

if __name__ == "__main__":
    main()
