#!/usr/bin/env python3
"""In-house SFX library for YOU HAD TO BE THERE episodes.
Usage: python3 sfx.py <outdir>
100% synthesized (numpy) — CC0-safe by construction.
"""
import sys, os, numpy as np, wave

SR = 44100

def save(path, sig, amp=1.0):
    sig = sig / (np.max(np.abs(sig))+1e-9) * amp
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((sig*32767).astype(np.int16).tobytes())
    print("wrote", path)

def whoosh(dur=0.55):
    n = int(dur*SR); t = np.arange(n)/SR
    noise = np.random.default_rng(1).standard_normal(n)
    sweep = np.sin(np.pi*t/dur)
    f_mod = 300 + 2500*(t/dur)
    tone = np.sin(2*np.pi*np.cumsum(f_mod)/SR)
    sig = (noise*0.6 + tone*0.4) * sweep**2
    sig *= np.minimum(1, t*20) * np.minimum(1, (dur-t)*20)
    return sig

def pop(dur=0.12):
    n = int(dur*SR); t = np.arange(n)/SR
    f = 900*np.exp(-t*30) + 200
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*30)

def ding(dur=0.6):
    n = int(dur*SR); t = np.arange(n)/SR
    return (np.sin(2*np.pi*880*t) + 0.5*np.sin(2*np.pi*1320*t)) * np.exp(-t*6)

def scratch(dur=0.35):
    n = int(dur*SR); t = np.arange(n)/SR
    noise = np.random.default_rng(3).standard_normal(n)
    f = 1400*(1+0.5*np.sin(2*np.pi*18*t))
    tone = np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))
    sig = (noise*0.4 + tone*0.6) * np.exp(-t*4)
    sig[-int(0.02*SR):] *= np.linspace(1, 0, int(0.02*SR))
    return sig

def riser(dur=1.4):
    n = int(dur*SR); t = np.arange(n)/SR
    f = 200*np.exp(t/dur*2.2)
    tone = np.sin(2*np.pi*np.cumsum(f)/SR)
    noise = np.random.default_rng(5).standard_normal(n)*(t/dur)
    return (tone*0.5 + noise*0.5) * (t/dur)**1.5

def thud(dur=0.3):
    n = int(dur*SR); t = np.arange(n)/SR
    f = 90*np.exp(-t*10) + 38
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*10)

def sparkle(dur=0.7):
    n = int(dur*SR); rng = np.random.default_rng(9)
    out = np.zeros(n)
    for _ in range(7):
        f = rng.choice([1046, 1174, 1318, 1568, 1760, 2093])
        st = rng.integers(0, n-1000)
        tt = np.arange(n-st)/SR
        out[st:] += np.sin(2*np.pi*f*tt)*np.exp(-tt*9)*0.3
    return out

def click(dur=0.05):
    n = int(dur*SR); t = np.arange(n)/SR
    return np.sin(2*np.pi*1600*t)*np.exp(-t*90)

def record_stop(dur=0.5):
    s = scratch(0.3)[:int(0.3*SR)]
    pad = np.zeros(int(dur*SR)-len(s))
    out = np.concatenate([s, pad])
    out[-int(0.12*SR):] += thud(0.12)[:int(0.12*SR)]*0.7
    return out

if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "sfx"
    os.makedirs(outdir, exist_ok=True)
    save(f"{outdir}/whoosh.wav", whoosh(), 0.8)
    save(f"{outdir}/pop.wav", pop(), 0.8)
    save(f"{outdir}/ding.wav", ding(), 0.7)
    save(f"{outdir}/scratch.wav", scratch(), 0.8)
    save(f"{outdir}/riser.wav", riser(), 0.7)
    save(f"{outdir}/thud.wav", thud(), 0.9)
    save(f"{outdir}/sparkle.wav", sparkle(), 0.7)
    save(f"{outdir}/click.wav", click(), 0.6)
    save(f"{outdir}/record_stop.wav", record_stop(), 0.85)
