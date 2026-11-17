#!/usr/bin/env python3
"""
V2 Broadcast Sound Design & Documentary Mixer
Synced to all 31 story beats: suspense risers, map zoom whooshes, radar lock,
stamp slams, comedic music drop on "...over Toledo.", Gold Rush chord lift,
and a clean 1.65-second ending resolution after the final spoken word.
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


def make_whoosh(dur=0.42, f0=180, f1=720, pan_dir=1, seed=1):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = rng.standard_normal(n).astype(np.float32)
    env = np.sin(np.pi * (t / dur)) ** 2.1
    b1 = bandpass(noise, min(f0, f1), (f0 + f1) * 0.55)
    b2 = bandpass(noise, (f0 + f1) * 0.45, max(f0, f1) * 1.45)
    w = np.linspace(0, 1, n) if f1 > f0 else np.linspace(1, 0, n)
    sub = np.sin(2 * np.pi * np.cumsum(np.linspace(98, 54, n)) / SR) * env * 0.28
    sig = ((1 - w) * b1 + w * b2) * env * 0.8 + sub
    sig /= max(1e-6, np.max(np.abs(sig)))
    pan = np.linspace(0.32, 0.68, n) if pan_dir >= 0 else np.linspace(0.68, 0.32, n)
    return sig * np.sqrt(1 - pan), sig * np.sqrt(pan)


def make_riser(dur=1.2, f0=140, f1=620, seed=9):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = (t / dur) ** 2.2 * np.minimum(1.0, (dur - t) / 0.04)
    freq = np.linspace(f0, f1, n)
    tone = np.sin(2 * np.pi * np.cumsum(freq) / SR) * 0.5
    air = bandpass(rng.standard_normal(n), 250, 1600) * 0.5
    sig = (tone + air) * env
    sig /= max(1e-6, np.max(np.abs(sig)))
    return sig * 0.9, sig * 0.9


def make_ping(freq=587.33, dur=0.58):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = np.minimum(1.0, t / 0.007) * np.exp(-t * 6.8)
    sig = (np.sin(2 * np.pi * freq * t) * 0.78 + np.sin(4 * np.pi * freq * t) * 0.22 * np.exp(-t * 12)) * env
    return sig * 0.92, np.roll(sig, int(0.006 * SR)) * 0.92


def make_pop(freq=520, dur=0.11):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f = freq * (0.65 + 0.55 * np.exp(-t * 32))
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 34) * np.minimum(1.0, t / 0.003)
    return sig, sig


def make_stamp(dur=0.38, f0=128, f1=42):
    rng = np.random.default_rng(42)
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    f = f1 + (f0 - f1) * np.exp(-t * 19)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9.2) * np.minimum(1.0, t / 0.004)
    snap = bandpass(rng.standard_normal(n), 550, 2400) * np.exp(-t * 58) * 0.42
    sig = body + snap
    sig /= max(1e-6, np.max(np.abs(sig)))
    return sig, sig


def make_tick_run(count=8, interval=0.075, freq=1250):
    dur = count * interval + 0.1
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    tn = int(0.04 * SR)
    tt = np.linspace(0, 0.04, tn, endpoint=False)
    one = np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 85)
    for k in range(count):
        i0 = int(k * interval * SR)
        out[i0:i0 + tn] += one * (0.55 + 0.45 * (k / max(1, count - 1)))
    return out, out


def make_chord_bloom(notes, dur=2.1):
    n = int(dur * SR)
    t = np.linspace(0, dur, n, endpoint=False)
    env = np.minimum(1.0, t / 0.18) * np.exp(-np.maximum(0, t - 0.25) * 1.55)
    sl = sum(np.sin(2 * np.pi * (f * 0.999) * t) / (i + 1.1) for i, f in enumerate(notes))
    sr = sum(np.sin(2 * np.pi * (f * 1.001) * t + 0.5) / (i + 1.1) for i, f in enumerate(notes))
    sl, sr = lowpass(sl * env, 1900), lowpass(sr * env, 1900)
    m = max(np.max(np.abs(sl)), np.max(np.abs(sr)), 1e-6)
    return sl / m, sr / m


def make_documentary_score(total_dur):
    """
    3-Act Johnny Harris / Vox-style rhythmic documentary underscore:
    - Act 1 (0–18.4s): Intrigue & mystery pulse (Dm -> Bb -> Gm -> A)
    - Act 2 (18.4–60.5s): Tension & conflict drive, dropping to total silence on "...over Toledo." (58.5–60.3s)!
    - Act 3 (60.5–79.16s): Triumphant discovery bloom (Bbmaj7 -> F -> C -> Dm9) + clean resolving ending!
    """
    n = int(total_dur * SR)
    t = np.linspace(0, total_dur, n, endpoint=False)

    mystery = [
        [73.42, 146.83, 220.00, 349.23],
        [58.27, 116.54, 174.61, 293.66],
        [98.00, 146.83, 196.00, 293.66],
        [55.00, 110.00, 164.81, 277.18],
    ]
    triumph = [
        [58.27, 116.54, 220.00, 293.66],
        [87.31, 174.61, 220.00, 349.23],
        [65.41, 130.81, 196.00, 293.66],
        [73.42, 146.83, 220.00, 329.63],
    ]

    pad_l = np.zeros(n, dtype=np.float32)
    pad_r = np.zeros(n, dtype=np.float32)
    bar = 3.5
    for b in range(int(np.ceil(total_dur / bar))):
        s0 = b * bar
        s1 = min(total_dur, s0 + bar + 0.7)
        i0, i1 = int(s0 * SR), int(s1 * SR)
        if i1 <= i0:
            continue
        tb = t[i0:i1] - s0
        d = s1 - s0
        env = np.minimum(1.0, tb / 0.65) * np.minimum(1.0, (d - tb) / 0.75)
        notes = mystery[b % 4] if s0 < 60.2 else triumph[b % 4]
        cl = np.zeros_like(tb)
        cr = np.zeros_like(tb)
        for k, f in enumerate(notes):
            a = 1.0 / (1.0 + k * 0.5)
            cl += a * np.sin(2 * np.pi * (f * 0.9985) * t[i0:i1] + k * 0.6)
            cr += a * np.sin(2 * np.pi * (f * 1.0015) * t[i0:i1] + k * 1.2)
            cl += a * 0.2 * np.sin(4 * np.pi * f * t[i0:i1])
            cr += a * 0.2 * np.sin(4 * np.pi * (f * 1.001) * t[i0:i1] + 0.4)
        pad_l[i0:i1] += (cl * env).astype(np.float32)
        pad_r[i0:i1] += (cr * env).astype(np.float32)

    pad_l = lowpass(pad_l, 560)
    pad_r = lowpass(pad_r, 560)

    # Driving 108 BPM felt-marimba / heartbeat pulse
    beat = 60.0 / 108.0
    pulse = np.zeros(n, dtype=np.float32)
    pos, bi = 0.06, 0
    while pos < total_dur - 1.3:
        # Dramatic silence windows for real human storyteller contrast!
        in_pause = (
            (30.65 <= pos <= 31.35)   # "Shots fired into the air... [silence] and nobody died."
            or (58.45 <= pos <= 60.35) # "...won the Super Bowl... [deadpan silence] over Toledo."
            or (75.15 <= pos <= 75.75) # "...lost its entire roof... [beat] without firing a single shot."
        )
        if not in_pause:
            acc = 1.0 if bi % 4 == 0 else (0.68 if bi % 2 == 0 else 0.40)
            pn = int(0.17 * SR)
            pt = np.linspace(0, 0.17, pn, endpoint=False)
            fq = 73.42 if bi % 4 == 0 else (146.83 if bi % 4 == 2 else 110.0)
            hit = np.sin(2 * np.pi * fq * pt) * np.exp(-pt * 25) * np.minimum(1.0, pt / 0.005)
            i0 = int(pos * SR)
            i1 = min(n, i0 + pn)
            pulse[i0:i1] += (hit[:i1 - i0] * acc * 0.58).astype(np.float32)
        pos += beat
        bi += 1

    # Also mute the pad cleanly during the comedic "over Toledo" drop!
    mute_mask = np.ones(n, dtype=np.float32)
    m0, m1 = int(58.55 * SR), int(60.25 * SR)
    mute_mask[m0:m1] = 0.12

    bl = (pad_l * 0.58 + pulse) * mute_mask
    br = (pad_r * 0.58 + pulse) * mute_mask
    fade = np.minimum(1.0, t / 0.25) * np.minimum(1.0, (total_dur - t) / 0.55)
    m = max(np.max(np.abs(bl)), np.max(np.abs(br)), 1e-6)
    return bl / m * fade, br / m * fade


def main():
    vo_path = "videos/01-michigan-wisconsin-roof/voiceover.wav"
    out_wav = "videos/01-michigan-wisconsin-roof/audio_final.wav"
    out_mp3 = "videos/01-michigan-wisconsin-roof/audio_final.mp3"

    with wave.open(vo_path, "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        vo = raw.reshape(-1, wf.getnchannels())

    n = len(vo)
    dur = n / SR
    mix = np.zeros((n, 2), dtype=np.float32)

    # 1. Auto-ducked 3-act documentary score (swells gently in the 1.65s ending!)
    bl, br = make_documentary_score(dur)
    win = int(0.14 * SR)
    smooth = np.convolve(np.abs(vo[:, 0]), np.ones(win) / win, mode="same")
    duck = 1.0 - 0.42 * np.clip(smooth / 0.14, 0.0, 1.0)
    mix[:, 0] += bl * duck * 0.105
    mix[:, 1] += br * duck * 0.105

    # 2. Senior Motion-Graphics SFX synced to exact frame events
    add_stereo(mix, 0.08, *make_whoosh(0.55, 160, 640, 1, 1), gain=0.085)      # Earth dive to US
    add_stereo(mix, 1.80, *make_whoosh(0.40, 240, 760, 1, 2), gain=0.08)       # Zoom into Michigan
    add_stereo(mix, 3.55, *make_pop(520, 0.10), gain=0.085)                    # [1] Lower Half pop
    add_stereo(mix, 4.45, *make_pop(680, 0.10), gain=0.09)                     # [2] Upper Half pop
    add_stereo(mix, 5.75, *make_ping(587.33, 0.55), gain=0.08)                 # 3D UP lift off Wisconsin!
    add_stereo(mix, 8.05, *make_stamp(0.35, 105, 42), gain=0.08)               # "Now here's the wild part"
    add_stereo(mix, 10.10, *make_pop(480, 0.10), gain=0.07)                    # No War Shield badge
    add_stereo(mix, 12.65, *make_whoosh(0.42, 580, 220, 1, 3), gain=0.075)     # Pan to MI vs OH
    add_stereo(mix, 15.20, *make_riser(1.15, 150, 560, 9), gain=0.07)          # Suspense riser -> "...one tiny city"
    add_stereo(mix, 16.45, *make_ping(698.46, 0.55), gain=0.085)               # Reticle lock on tiny city!
    add_stereo(mix, 18.45, *make_tick_run(8, 0.07, 1300), gain=0.065)          # Year odometer rolling to 1835!
    add_stereo(mix, 20.40, *make_whoosh(0.38, 220, 680, -1, 4), gain=0.075)    # Magnifying lens pop on Toledo Strip
    add_stereo(mix, 24.50, *make_whoosh(0.36, 260, 560, 1, 5), gain=0.08)      # Militias march + 4K card
    add_stereo(mix, 31.18, *make_stamp(0.38, 132, 44), gain=0.11)              # "ZERO DEATHS" slam stamp!
    add_stereo(mix, 35.10, *make_whoosh(0.32, 260, 520, -1, 6), gain=0.065)    # Tavern card slide
    add_stereo(mix, 37.85, *make_stamp(0.32, 138, 52), gain=0.095)             # "TWO STICKNEY" rubber stamp!
    add_stereo(mix, 39.52, *make_whoosh(0.45, 580, 200, -1, 7), gain=0.075)    # Pull back for 1836 deal
    add_stereo(mix, 42.90, *make_pop(540, 0.10), gain=0.08)                    # Deal #1: Ohio keeps Toledo
    add_stereo(mix, 45.75, *make_tick_run(10, 0.08, 1180), gain=0.06)          # Scissor cut + 0->9,000 SQ MI counter!
    add_stereo(mix, 49.82, *make_ping(659.25, 0.52), gain=0.08)                # Handed to Michigan!
    add_stereo(mix, 51.45, *make_stamp(0.30, 120, 48), gain=0.08)              # Michigan was furious!
    add_stereo(mix, 59.10, *make_pop(360, 0.09), gain=0.095)                   # Deadpan "...over Toledo."
    add_stereo(mix, 60.55, *make_whoosh(0.42, 200, 720, -1, 8), gain=0.08)     # Whip north to UP digging
    add_stereo(mix, 62.95, *make_chord_bloom([146.83, 220.0, 293.66, 369.99, 587.33], 2.2), gain=0.125)  # Gold Rush shock!
    add_stereo(mix, 66.95, *make_tick_run(9, 0.075, 1380), gain=0.065)         # 0->90% US copper meter!
    add_stereo(mix, 69.53, *make_pop(490, 0.10), gain=0.075)                   # Verdict 1: Ohio
    add_stereo(mix, 71.15, *make_ping(587.33, 0.48), gain=0.085)               # Verdict 2: Michigan jackpot
    add_stereo(mix, 72.95, *make_whoosh(0.36, 480, 220, -1, 10), gain=0.07)    # Verdict 3: Wisconsin lost roof
    add_stereo(mix, 75.70, *make_stamp(0.36, 112, 42), gain=0.09)              # "without firing a single shot."
    # Warm cinematic resolving D-minor-9 chord right as the final word finishes (77.5s -> 79.1s)!
    add_stereo(mix, 77.45, *make_chord_bloom([146.83, 220.0, 293.66, 349.23, 440.0], 1.68), gain=0.11)

    mix += vo * 0.96
    if np.max(np.abs(mix)) > 0.94:
        mix = np.tanh(mix * 1.04) * 0.92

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
    print(f"V2 Master Audio Ready: {out_wav} ({dur:.2f}s, peak={np.max(np.abs(mix)):.3f})")


if __name__ == "__main__":
    main()
