#!/usr/bin/env python3
"""Music + SFX synthesis for Ep.001 — original in-house (seed 1518).
Outputs 16 mono 22050 Hz WAVs into build/audio/. Licence evidence: generated here.
Run: PYTHONPATH=build/pylibs python3 build/music_gen.py"""
import os, wave, numpy as np

SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio")
rng = np.random.default_rng(1518)

def save(name, x, gain=0.9):
    x = np.asarray(x, np.float32)
    peak = np.max(np.abs(x)) or 1.0
    x = x / peak * gain
    data = (x * 32767).astype(np.int16)
    with wave.open(os.path.join(OUT, name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data.tobytes())
    print("wav", name, round(len(x)/SR, 2), "s")

def t_axis(dur): return np.arange(int(dur*SR)) / SR

def env_ad(n, a=0.01, d=0.5):
    e = np.ones(max(1, n))
    na = min(max(1, int(a*SR)), max(1, n // 2))
    nd = min(max(1, int(d*SR)), max(1, n - na))
    e[:na] = np.linspace(0, 1, na)
    e[-nd:] *= np.linspace(1, 0, nd)
    return e

def tone(freq, dur, harm=(1.0, 0.5, 0.25), detune=0.0):
    t = t_axis(dur); y = np.zeros_like(t)
    for i, h in enumerate(harm, 1):
        f = freq*i*(1 + detune)
        y += h*np.sin(2*np.pi*f*t + rng.random()*6.28)
    return y

def pad(chords, dur_each, wave_part=0.5):
    out = []
    for ch in chords:
        n = int(dur_each*SR); y = np.zeros(n)
        for f in ch:
            seg = tone(f, dur_each, (1.0, 0.3, 0.12))
            y[:len(seg)] += seg
        y *= env_ad(n, 0.4, 0.6)
        out.append(y)
    y = np.concatenate(out)
    # simple lowpass-ish smoothing
    k = np.ones(24)/24
    y = np.convolve(y, k, "same")
    return y

def drums(dur, bpm=120, accent=1.0):
    n = int(dur*SR); y = np.zeros(n)
    step = int(60/bpm*SR)
    for i in range(0, n, step*2):
        # low thump
        ln = min(int(0.09*SR), n-i)
        th = np.sin(2*np.pi*70*t_axis(ln/SR)[:ln])*env_ad(ln, 0.002, 0.07)
        y[i:i+ln] += th*0.8
        # off-beat tick
        j = i + step
        if j < n:
            ln2 = min(int(0.03*SR), n-j)
            tick = (rng.random(ln2)*2-1)*env_ad(ln2, 0.001, 0.02)
            y[j:j+ln2] += tick*0.25*accent
    return y

def noise(dur, lp=0.1):
    n = int(dur*SR); y = rng.standard_normal(n)
    k = np.ones(max(2, int(SR*lp)))/max(2, int(SR*lp))
    return np.convolve(y, k, "same")

def bed(name, chords, dur, bpm=None, gain=0.9):
    y = pad(chords, dur/len(chords))
    if bpm: y = y + drums(dur, bpm)*0.5
    y *= env_ad(len(y), 1.0, 1.5)
    save(name, y, gain)

# --- music beds (key: D minor-ish, 110 Hz root family) ---
os.makedirs(OUT, exist_ok=True)
Dm  = [[110, 165, 220], [110, 175, 220], [98, 147, 196], [110, 165, 262]]
Am  = [[110, 165, 262], [104, 156, 208], [98, 147, 220], [110, 165, 220]]
Gm  = [[98, 147, 196], [93, 139, 185], [98, 156, 220], [87, 131, 175]]
F   = [[87, 131, 175], [98, 147, 220], [110, 165, 220], [87, 147, 208]]

bed("m_bright_110.wav",   Am, 20, bpm=110, gain=0.55)   # open / official
bed("m_setup_70.wav",     Dm, 24, bpm=70,  gain=0.6)    # setup / case
bed("m_escalate_100.wav", Gm, 24, bpm=100, gain=0.7)    # escalation
bed("m_peak_130.wav",     Dm, 20, bpm=130, gain=0.8)    # peak panic
bed("m_calm_90.wav",      F,  24, bpm=90,  gain=0.55)   # after turn
bed("m_theory_110.wav",   Am, 24, bpm=110, gain=0.6)    # theories
bed("m_verdict_70.wav",   Dm, 24, bpm=70,  gain=0.6)    # verdict
# stings
st = tone(220, 1.6, (1.0, 0.6, 0.3))*env_ad(int(1.6*SR), 0.01, 1.2)
st += tone(165, 1.6, (1.0, 0.4, 0.2))*env_ad(int(1.6*SR), 0.02, 1.2)
save("m_title_sting.wav", st, 0.8)
en = tone(110, 2.4, (1.0, 0.5, 0.25))*env_ad(int(2.4*SR), 0.05, 1.8)
en += tone(82.5, 2.4, (1.0, 0.3, 0.1))*env_ad(int(2.4*SR), 0.1, 1.8)
save("m_end_sting.wav", en, 0.8)

# --- SFX ---
# stamp: short thud + paper noise
n = int(0.35*SR); s = np.zeros(n)
th = np.sin(2*np.pi*90*t_axis(0.35))*env_ad(n, 0.001, 0.3)
s[:n] += th*1.2
s += noise(0.35, 0.02)*env_ad(n, 0.001, 0.3)*0.6
save("s_stamp.wav", s, 0.9)
# clap: sharp burst
n = int(0.25*SR); c = noise(0.25, 0.005)*env_ad(n, 0.001, 0.22)
save("s_clap.wav", c, 0.8)
# crowd: long noisy bed (30s)
n = int(30*SR); cr = noise(30, 0.05)
cr *= (0.7 + 0.3*np.sin(2*np.pi*0.15*t_axis(30)))
cr *= env_ad(n, 2.0, 4.0)
save("s_crowd.wav", cr, 0.5)
# heartbeat: 6s lub-dub
n = int(6*SR); hb = np.zeros(n); tt = t_axis(6)
for beat in np.arange(0, 6, 0.9):
    i0 = int(beat*SR)
    for off, amp in ((0.0, 1.0), (0.28, 0.7)):
        i = i0 + int(off*SR); ln = int(0.18*SR)
        if i+ln < n:
            pulse = np.sin(2*np.pi*55*t_axis(0.18))*env_ad(ln, 0.01, 0.15)
            hb[i:i+ln] += pulse*amp
save("s_heartbeat.wav", hb, 0.9)
# page turn
n = int(0.5*SR); p = noise(0.5, 0.008)*env_ad(n, 0.05, 0.3)
p *= np.linspace(1, 0.2, n)
save("s_page.wav", p, 0.7)
# footnote ding
d = tone(880, 0.7, (1.0, 0.2))*env_ad(int(0.7*SR), 0.002, 0.6)
d += tone(1320, 0.7, (0.5, 0.1))*env_ad(int(0.7*SR), 0.002, 0.6)
save("s_footnote.wav", d, 0.7)
# pen tap
n = int(0.12*SR); tp = np.sin(2*np.pi*300*t_axis(0.12))*env_ad(n, 0.001, 0.1)
save("s_tap.wav", tp, 0.8)
print("ALL AUDIO DONE")
