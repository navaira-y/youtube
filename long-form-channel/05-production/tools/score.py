#!/usr/bin/env python3
"""YOU HAD TO BE THERE — original episode score generator.
Usage: python3 score.py timeline.json out.wav
timeline.json: [{"t": 0.0, "section": "curious"}, ...]
Sections: curious | night | playful | tension | warm | upbeat | chaos | resolve
100% synthesized in-house (numpy) — zero copyright risk.
"""
import json, sys, numpy as np, wave

SR = 44100

def env(n, a=0.01, d=0.1, s=0.7, r=0.2):
    a_n, d_n, r_n = int(a*SR), int(d*SR), int(r*SR)
    s_n = max(0, n - a_n - d_n - r_n)
    return np.concatenate([
        np.linspace(0, 1, a_n, endpoint=False),
        np.linspace(1, s, d_n, endpoint=False),
        np.full(s_n, s),
        np.linspace(s, 0, r_n)])

def note(freq, dur, kind="sine", amp=0.5, detune=0.0):
    n = int(dur*SR); t = np.arange(n)/SR
    if kind == "sine":   w = np.sin(2*np.pi*freq*t)
    elif kind == "saw":
        w = 2*((freq*t) % 1.0) - 1
        w = w*0.5 + 0.5*(2*((freq*1.005*t) % 1.0) - 1)
    elif kind == "tri":  w = 2*np.abs(2*((freq*t) % 1.0) - 1) - 1
    elif kind == "mallet":
        w = np.sin(2*np.pi*freq*t) + 0.35*np.sin(2*np.pi*freq*4*t)*np.exp(-t*18)
        w *= np.exp(-t*6)
    elif kind == "pluck":
        w = np.sin(2*np.pi*freq*t + 2*np.sin(2*np.pi*freq*2*t)*np.exp(-t*10))
        w *= np.exp(-t*9)
    elif kind == "sub":  w = np.sin(2*np.pi*freq*t)*np.exp(-t*2)
    else: w = np.sin(2*np.pi*freq*t)
    if kind not in ("mallet", "pluck", "sub"):
        w *= env(n, 0.01, 0.08, 0.8, min(0.25, dur*0.4))
    return w * amp

def kick(dur=0.18, amp=0.9):
    n = int(dur*SR); t = np.arange(n)/SR
    f = 120*np.exp(-t*22) + 45
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*14) * amp

def hat(dur=0.05, amp=0.22):
    n = int(dur*SR)
    return np.random.default_rng(7).standard_normal(n) * np.exp(-np.arange(n)/SR*60) * amp

def snare(dur=0.14, amp=0.45):
    n = int(dur*SR); t = np.arange(n)/SR
    noise = np.random.default_rng(11).standard_normal(n)
    tone = np.sin(2*np.pi*190*t)
    return (noise*0.7 + tone*0.3) * np.exp(-t*24) * amp

def pad(freqs, dur, amp=0.16):
    out = np.zeros(int(dur*SR))
    for f in freqs:
        out += note(f, dur, "saw", amp/len(freqs))
    k = 40
    out = np.convolve(out, np.ones(k)/k, mode="same")
    return out

def place(buf, sig, t, gain=1.0):
    i = int(t*SR); j = min(len(buf), i+len(sig))
    if i < len(buf): buf[i:j] += sig[:j-i]*gain

SECTIONS = {
    "curious": dict(bpm=88,  bass=[110.0, 87.3, 130.8, 98.0],  pad=[220.0, 261.6, 329.6], mood="open"),
    "night":   dict(bpm=80,  bass=[82.4, 82.4, 73.4, 73.4],    pad=[164.8, 196.0, 246.9], mood="dark"),
    "playful": dict(bpm=100, bass=[110.0, 130.8, 98.0, 130.8], pad=[220.0, 261.6, 329.6], mood="bounce"),
    "tension": dict(bpm=84,  bass=[87.3, 87.3, 103.8, 103.8],  pad=[174.6, 207.7, 261.6], mood="dark"),
    "warm":    dict(bpm=76,  bass=[130.8, 98.0, 110.0, 87.3],  pad=[261.6, 329.6, 392.0], mood="open"),
    "upbeat":  dict(bpm=104, bass=[110.0, 130.8, 146.8, 98.0], pad=[220.0, 277.2, 329.6], mood="bounce"),
    "chaos":   dict(bpm=112, bass=[110.0, 116.5, 123.5, 130.8],pad=[220.0, 261.6, 311.1], mood="bounce"),
    "resolve": dict(bpm=84,  bass=[110.0, 98.0, 87.3, 110.0],  pad=[220.0, 261.6, 329.6], mood="open"),
}

def render_section(name, dur, rng):
    cfg = SECTIONS[name]
    spb = 60.0/cfg["bpm"]
    n = int(dur*SR); out = np.zeros(n)
    bars = int(np.ceil(dur/(spb*4)))
    for b in range(bars):
        place(out, pad(cfg["pad"], spb*4*1.05), b*spb*4)
    for b in range(bars):
        t0 = b*spb*4
        if name not in ("night", "warm"):
            for beat in range(4):
                place(out, kick(), t0+beat*spb, 0.9 if beat % 2 == 0 else 0.6)
                if beat % 2 == 1: place(out, snare(), t0+beat*spb, 0.5)
                for eighth in (0, 0.5):
                    place(out, hat(), t0+(beat+eighth)*spb, 0.5 if eighth else 0.8)
        else:
            place(out, kick(), t0, 0.5); place(out, hat(), t0+2*spb, 0.4)
        for beat in range(4):
            f = cfg["bass"][(b*4+beat) % len(cfg["bass"])]
            place(out, note(f, spb*0.9, "sub", 0.5), t0+beat*spb)
        density = 6 if cfg["mood"] == "bounce" else 4
        scale = [220.0, 246.9, 261.6, 293.7, 329.6, 392.0, 440.0]
        for s in range(density):
            if rng.random() < 0.72:
                f = scale[rng.integers(0, len(scale))]
                place(out, note(f, 0.4, "mallet", 0.30), t0+rng.random()*spb*4)
    return out[:n]

def main():
    timeline = json.load(open(sys.argv[1]))
    out_path = sys.argv[2]
    total = timeline[-1]["t"] if timeline else 60
    total += 20
    rng = np.random.default_rng(42)
    buf = np.zeros(int(total*SR))
    for i, seg in enumerate(timeline):
        t0 = seg["t"]
        t1 = timeline[i+1]["t"] if i+1 < len(timeline) else total
        sig = render_section(seg["section"], max(0.5, t1-t0), rng)
        place(buf, sig, t0, 0.9)
    buf = np.tanh(buf*0.8)
    buf = buf / (np.max(np.abs(buf))+1e-9) * 0.82
    import os
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((buf*32767).astype(np.int16).tobytes())
    print(f"wrote {out_path} ({total:.1f}s)")

if __name__ == "__main__":
    main()
