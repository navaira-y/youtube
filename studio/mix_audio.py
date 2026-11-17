#!/usr/bin/env python3
"""
Studio sound design & broadcast audio mixer for faceless map Shorts.
Combines mastered voiceover with a subtle warm documentary underscore
(sidechain-pocketed around the voice) and clean cinematic map SFX cues.
"""
import wave
import json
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
        sig_l = sig_l[-idx:]
        sig_r = sig_r[-idx:]
        idx = 0
    end = min(len(mix), idx + len(sig_l))
    n = end - idx
    if n <= 0:
        return
    mix[idx:end, 0] += sig_l[:n] * gain
    mix[idx:end, 1] += sig_r[:n] * gain


def make_whoosh(dur=0.42, f_start=180, f_end=680, pan_dir=1, seed=1):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = rng.standard_normal(n).astype(np.float32)
    # Smooth bell envelope
    env = np.sin(np.pi * (t / dur)) ** 2.2
    # Sweep via blended bandpass bands for silky studio air feel
    b1 = bandpass(noise, min(f_start, f_end), (f_start + f_end) * 0.55)
    b2 = bandpass(noise, (f_start + f_end) * 0.45, max(f_start, f_end) * 1.4)
    w = np.linspace(0, 1, n) if f_end > f_start else np.linspace(1, 0, n)
    sig = ((1 - w) * b1 + w * b2) * env
    # Add soft sub body
    sub_f = np.linspace(95, 58, n)
    sub = np.sin(2 * np.pi * np.cumsum(sub_f) / SR) * env * 0.25
    sig = sig * 0.8 + sub
    sig /= max(1e-6, np.max(np.abs(sig)))
    pan = np.linspace(0.35, 0.65, n) if pan_dir >= 0 else np.linspace(0.65, 0.35, n)
    return sig * np.sqrt(1 - pan), sig * np.sqrt(pan)


def make_ping(freq=587.33, dur=0.65):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    attack = np.minimum(1.0, t / 0.008)
    decay = np.exp(-t * 6.5)
    sig = (
        np.sin(2 * np.pi * freq * t) * 0.75
        + np.sin(2 * np.pi * freq * 2.0 * t) * 0.22 * np.exp(-t * 11)
    ) * attack * decay
    return sig * 0.9, np.roll(sig, int(0.006 * SR)) * 0.9


def make_thud(dur=0.38, f0=115, f1=42, click=True):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    phase = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(phase) * np.exp(-t * 9.5) * np.minimum(1.0, t / 0.004)
    if click:
        rng = np.random.default_rng(42)
        snap = bandpass(rng.standard_normal(n), 500, 2200) * np.exp(-t * 55) * 0.35
        body = body + snap
    body /= max(1e-6, np.max(np.abs(body)))
    return body, body


def make_tick(freq=1150, dur=0.06):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    sig = np.sin(2 * np.pi * freq * t) * np.exp(-t * 65) * np.minimum(1.0, t / 0.002)
    return sig, sig


def make_gold_shimmer(dur=1.8):
    """Warm D-major documentary chord bloom for the copper/gold discovery reveal."""
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = np.minimum(1.0, t / 0.22) * np.exp(-np.maximum(0, t - 0.18) * 1.9)
    notes_l = [146.83, 220.0, 293.66, 369.99, 587.33]
    notes_r = [146.83, 220.4, 293.2, 440.0, 739.99]
    sl = sum(np.sin(2 * np.pi * f * t) / (i + 1.2) for i, f in enumerate(notes_l))
    sr = sum(np.sin(2 * np.pi * f * t + 0.4) / (i + 1.2) for i, f in enumerate(notes_r))
    sl = lowpass(sl * env, 1800)
    sr = lowpass(sr * env, 1800)
    m = max(np.max(np.abs(sl)), np.max(np.abs(sr)), 1e-6)
    return sl / m, sr / m


def make_documentary_bed(total_dur):
    """
    Subtle, authentic dark-cartography music bed (like Johnny Harris / Vox / Fern):
    - Warm low D-minor atmospheric pad (0-38s) lifting to hopeful D-major/Bb-maj7 on the copper boom (38-54.6s)
    - Soft muted 96 BPM felt-pulse underneath so pacing drives forward effortlessly
    - Low-passed at 650 Hz so zero frequency clash with human voice
    """
    n = int(total_dur * SR)
    t = np.linspace(0, total_dur, n, endpoint=False)

    # Chord progression in 4-second gentle crossfades
    # Mystery/conflict (Dm -> Bb -> Gm -> A7sus4), then triumph lift at 38s (Bb -> F -> C -> Dm)
    chords = [
        (0.0,  38.0, [
            [73.42, 146.83, 220.00, 349.23],  # Dm
            [58.27, 116.54, 174.61, 293.66],  # Bb
            [98.00, 146.83, 196.00, 293.66],  # Gm
            [55.00, 110.00, 164.81, 220.00],  # A5
        ]),
        (38.0, total_dur + 1.0, [
            [58.27, 116.54, 220.00, 293.66],  # Bbmaj7 (warm discovery lift!)
            [87.31, 174.61, 220.00, 261.63],  # F
            [65.41, 130.81, 196.00, 293.66],  # Cadd9
            [73.42, 146.83, 220.00, 329.63],  # Dm9 (loops seamlessly into 0.0 Dm!)
        ]),
    ]

    pad_l = np.zeros(n, dtype=np.float32)
    pad_r = np.zeros(n, dtype=np.float32)

    bar_len = 3.6
    num_bars = int(np.ceil(total_dur / bar_len))
    for b in range(num_bars):
        b_start = b * bar_len
        b_end = min(total_dur, b_start + bar_len + 0.8)
        i0, i1 = int(b_start * SR), int(b_end * SR)
        if i1 <= i0:
            continue
        tb = t[i0:i1] - b_start
        d = b_end - b_start
        # Smooth crossfade envelope
        fi = np.minimum(1.0, tb / 0.7)
        fo = np.minimum(1.0, (d - tb) / 0.8)
        env = fi * fo

        prog = chords[0][2] if b_start < 37.5 else chords[1][2]
        notes = prog[b % len(prog)]
        cl = np.zeros_like(tb)
        cr = np.zeros_like(tb)
        for k, f in enumerate(notes):
            amp = 1.0 / (1.0 + k * 0.55)
            # Slightly detuned warm analog pair for stereo depth
            cl += amp * np.sin(2 * np.pi * (f * 0.9985) * t[i0:i1] + k * 0.7)
            cr += amp * np.sin(2 * np.pi * (f * 1.0015) * t[i0:i1] + k * 1.3)
            # Soft warm 2nd harmonic
            cl += amp * 0.18 * np.sin(2 * np.pi * (f * 2.0) * t[i0:i1])
            cr += amp * 0.18 * np.sin(2 * np.pi * (f * 2.001) * t[i0:i1] + 0.5)
        pad_l[i0:i1] += (cl * env).astype(np.float32)
        pad_r[i0:i1] += (cr * env).astype(np.float32)

    pad_l = lowpass(pad_l, 520)
    pad_r = lowpass(pad_r, 520)

    # Subtle muted documentary pulse (104 BPM = 0.577s per beat) — gives momentum!
    beat = 60.0 / 104.0
    pulse = np.zeros(n, dtype=np.float32)
    pos = 0.05
    beat_idx = 0
    while pos < total_dur - 0.25:
        # Pause the pulse briefly on the comedic beat "over Toledo" (35.3 - 36.6s) for authentic creator punch!
        if not (35.25 <= pos <= 36.65):
            accent = 1.0 if (beat_idx % 4 == 0) else (0.65 if beat_idx % 2 == 0 else 0.38)
            pn = int(0.18 * SR)
            pt = np.linspace(0, 0.18, pn, endpoint=False)
            freq = 73.42 if beat_idx % 4 == 0 else 110.0
            thump = np.sin(2 * np.pi * freq * pt) * np.exp(-pt * 24) * np.minimum(1.0, pt / 0.006)
            i0 = int(pos * SR)
            i1 = min(n, i0 + pn)
            pulse[i0:i1] += (thump[:i1 - i0] * accent * 0.55).astype(np.float32)
        pos += beat
        beat_idx += 1

    bed_l = pad_l * 0.55 + pulse
    bed_r = pad_r * 0.55 + pulse
    # Gentle fade-in & seamless loop fade-out
    fade_in = np.minimum(1.0, t / 0.25)
    fade_out = np.minimum(1.0, (total_dur - t) / 0.35)
    m = max(np.max(np.abs(bed_l)), np.max(np.abs(bed_r)), 1e-6)
    return (bed_l / m * fade_in * fade_out), (bed_r / m * fade_in * fade_out)


def main():
    vo_path = "videos/01-michigan-wisconsin-roof/voiceover.wav"
    out_wav = "videos/01-michigan-wisconsin-roof/audio_final.wav"
    out_mp3 = "videos/01-michigan-wisconsin-roof/audio_final.mp3"

    with wave.open(vo_path, "rb") as wf:
        assert wf.getframerate() == SR
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        vo = raw.reshape(-1, wf.getnchannels())

    n = len(vo)
    dur = n / SR
    mix = np.zeros((n, 2), dtype=np.float32)

    # 1. Documentary underscore bed (auto-ducked gently when voice speaks)
    bed_l, bed_r = make_documentary_bed(dur)
    vo_env = np.abs(vo[:, 0])
    # Smooth envelope with 120ms window
    win = int(0.12 * SR)
    smooth = np.convolve(vo_env, np.ones(win) / win, mode="same")
    duck = 1.0 - 0.38 * np.clip(smooth / 0.14, 0.0, 1.0)
    mix[:, 0] += bed_l * duck * 0.095
    mix[:, 1] += bed_r * duck * 0.095

    # 2. Subtle, frame-accurate documentary SFX cues (kept tasteful so VO rules!)
    add_stereo(mix, 0.02, *make_whoosh(0.38, 180, 560, 1, 1), gain=0.075)     # Hook zoom WI
    add_stereo(mix, 1.65, *make_ping(587.33, 0.55), gain=0.075)               # UP glows gold
    add_stereo(mix, 4.92, *make_whoosh(0.36, 620, 210, 1, 2), gain=0.085)     # Whip to Ohio
    add_stereo(mix, 5.18, *make_thud(0.32, 110, 44, False), gain=0.085)       # Ohio highlight
    add_stereo(mix, 6.58, *make_tick(1200, 0.05), gain=0.065)                 # 1835 badge
    add_stereo(mix, 11.38, *make_whoosh(0.34, 220, 520, -1, 3), gain=0.075)   # Militias card slide
    add_stereo(mix, 13.94, *make_thud(0.35, 125, 45, True), gain=0.10)        # NOBODY DIED stamp
    add_stereo(mix, 14.92, *make_whoosh(0.30, 260, 500, 1, 4), gain=0.06)     # Tavern card slide
    add_stereo(mix, 19.95, *make_thud(0.28, 135, 52, True), gain=0.085)       # TWO STICKNEY stamp
    add_stereo(mix, 21.30, *make_whoosh(0.42, 540, 200, -1, 5), gain=0.07)    # Pullback to map
    add_stereo(mix, 25.52, *make_ping(440.0, 0.40), gain=0.06)                # Toledo -> Ohio
    add_stereo(mix, 26.78, *make_whoosh(0.48, 200, 680, -1, 6), gain=0.08)    # 9,000 SQ MI sweep
    add_stereo(mix, 27.15, *make_ping(659.25, 0.55), gain=0.065)              # UP blue glow
    add_stereo(mix, 35.68, *make_tick(880, 0.055), gain=0.085)                # Deadpan "over Toledo"
    add_stereo(mix, 39.15, *make_gold_shimmer(1.9), gain=0.115)               # Gold Rush copper reveal!
    add_stereo(mix, 42.65, *make_ping(739.99, 0.45), gain=0.065)              # 90% U.S. COPPER
    add_stereo(mix, 47.50, *make_tick(980, 0.05), gain=0.06)                  # Recap 1: Ohio
    add_stereo(mix, 49.64, *make_ping(587.33, 0.42), gain=0.065)              # Recap 2: Michigan rich
    add_stereo(mix, 51.12, *make_whoosh(0.34, 480, 220, -1, 7), gain=0.065)   # Recap 3: Zoom Wisconsin
    add_stereo(mix, 53.22, *make_thud(0.34, 105, 42, True), gain=0.095)       # LOST ITS ROOF

    # 3. Mix crisp foreground voiceover on top + gentle soft limiter
    mix += vo * 0.96
    peak = np.max(np.abs(mix))
    if peak > 0.94:
        mix = np.tanh(mix * 1.05) * 0.92

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.clip(mix * 32767, -32768, 32767).astype(np.int16).tobytes())

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [ffmpeg, "-y", "-i", out_wav, "-c:a", "libmp3lame", "-b:a", "192k", out_mp3],
        check=True,
        capture_output=True,
    )
    print(f"Mixed final studio audio: {out_wav} ({dur:.2f}s, peak={np.max(np.abs(mix)):.3f})")


if __name__ == "__main__":
    main()
