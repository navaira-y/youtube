#!/usr/bin/env python3
"""Ep.001 render pipeline: timeline -> numpy mix -> PIL frames -> ffmpeg -> deliverables.
Run: PYTHONPATH=build/pylibs python3 build/render.py
Outputs: build/work/master.wav, build/work/video.mp4, deliverables/final_video.mp4, deliverables/shot_list.md
"""
import os, sys, math, subprocess, wave, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
AUD = os.path.join(BUILD, "audio")
BGD = os.path.join(BUILD, "bg")
CHARD = os.path.join(BUILD, "chars")
FONTD = os.path.join(BUILD, "fonts")
WORK = os.path.join(BUILD, "work")
DELIV = os.path.join(ROOT, "deliverables")
os.makedirs(WORK, exist_ok=True); os.makedirs(DELIV, exist_ok=True)

W, H, FPS = 1920, 1080, 30
SR = 22050
PAPER = (232, 220, 194)
INK = (20, 17, 15)
RED = (179, 32, 42)
WHITE = (238, 232, 220)

ANTON = os.path.join(FONTD, "Anton-Regular.ttf")
BEVAS = os.path.join(FONTD, "BebasNeue-Regular.ttf")
BLACK = os.path.join(FONTD, "UnifrakturCook-Bold.ttf")

def get_ff():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"
FF = get_ff()

# ------------------------------------------------------------------ audio utils
def ff_dur(path):
    p = subprocess.run([FF, "-i", path], capture_output=True, text=True)
    for line in p.stderr.splitlines():
        if "Duration" in line:
            parts = line.split("Duration:")[1].split(",")[0].strip().split(":")
            return float(parts[0])*3600 + float(parts[1])*60 + float(parts[2])
    return 0.0

def load_wav(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes(); ch = w.getnchannels()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    return data.reshape(-1, ch) if ch > 1 else np.stack([data, data], 1)

def load_audio(path):
    if path.endswith(".wav"):
        return load_wav(path)
    p = subprocess.run([FF, "-v", "error", "-i", path, "-f", "s16le",
                        "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
    data = np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return data.reshape(-1, 2)

# ------------------------------------------------------------------ timeline
ORDER = ["S01","S02","S03","S04","S06","S07","S08","S09","S10","S11","S12","S13",
         "S14","S15","S16","S17","S17b","S17c","S18","S19","S19b","S20","S21","S22",
         "S23","S24","S25","S26","S27","S28","S29","S30","S31","S32","S33","S34","S35"]
PRE_TURN = ["S06","S07","S08","S09","S10","S11","S12","S13","S14","S15","S16","S17","S17b","S17c"]
POST_TURN = ["S19","S19b","S20","S21","S22","S23","S24","S25","S26","S27","S28",
             "S29","S30","S31","S32","S33","S34","S35"]
GAPS = {
    "S01": 0.55, "S02": 0.55, "S03": 0.65, "S04": 0.0,
    "S06": 0.55, "S07": 0.60, "S08": 0.55, "S09": 0.70, "S10": 0.55,
    "S11": 0.55, "S12": 0.70, "S13": 0.75, "S14": 0.75, "S15": 0.65,
    "S16": 0.70, "S17": 0.55, "S17b":0.85, "S17c":0.85, "S18": 1.40, "S19": 0.60,
    "S19b":0.65, "S20": 0.70, "S21": 1.20, "S22": 0.65, "S23": 0.75, "S24": 0.65,
    "S25": 0.70, "S26": 1.80, "S27": 0.65, "S28": 1.40, "S29": 0.70,
    "S30": 0.70, "S31": 0.75, "S32": 0.80, "S33": 0.70, "S34": 0.70,
    "S35": 0.0,
}
MIN_TOTAL = 480.0

def measure_clips():
    clips = {}
    for f in sorted(os.listdir(AUD)):
        if f.endswith(".mp3"):
            cid = f[:-4].split("_")[0]
            p = os.path.join(AUD, f)
            clips[cid] = {"path": p, "dur": ff_dur(p)}
    return clips

def compute_timeline(clips, gap_scale=1.0):
    t = 0.45
    starts = {}
    def add(cid):
        nonlocal t
        if cid in clips:
            starts[cid] = t
            t += clips[cid]["dur"] + GAPS.get(cid, 0.5) * gap_scale
    for cid in ORDER[:4]:
        add(cid)
    title_t = t; t += 3.6
    for cid in PRE_TURN:
        add(cid)
    turn_t = t; t += 2.5
    add("S18")
    for cid in POST_TURN:
        add(cid)
    outro_t = t; t += 4.5
    return starts, title_t, turn_t, outro_t, t

def make_atempo(clips, k):
    if k <= 1.01:
        return clips
    outdir = os.path.join(WORK, "atempo"); os.makedirs(outdir, exist_ok=True)
    for cid, c in sorted(clips.items()):
        dst = os.path.join(outdir, cid + ".mp3")
        subprocess.run([FF, "-y", "-v", "error", "-i", c["path"],
                        "-filter:a", f"atempo={1.0/k:.4f}", "-b:a", "192k", dst],
                       check=True)
        clips[cid] = {"path": dst, "dur": ff_dur(dst)}
    print(f"atempo x{1/k:.3f} applied to {len(clips)} clips")
    return clips

# ------------------------------------------------------------------ audio mix
def bed_loop(name, total):
    """Tile a bed across total seconds with 1.2s crossfades."""
    src = load_audio(os.path.join(AUD, name))[:, 0]
    if len(src) < SR: return np.zeros(int(total*SR), np.float32)
    xf = int(1.2*SR)
    if len(src) > xf: src = src[:-xf]
    loop_len = len(src)
    n = int(total*SR)
    out = np.zeros(n + loop_len, np.float32)
    pos = 0
    while pos < n:
        seg = src.copy()
        fade_in = min(xf, len(seg))
        seg[:fade_in] *= np.linspace(0, 1, fade_in)
        seg[-xf:] *= np.linspace(1, 0, xf)
        out[pos:pos+len(seg)] += seg
        pos += loop_len
    return out[:n]

def build_audio(clips, starts, title_t, turn_t, outro_t, total):
    n = int((total + 1.0) * SR)
    voice = np.zeros((n, 2), np.float32)
    music = np.zeros(n, np.float32)
    sfx   = np.zeros(n, np.float32)
    voice_env = np.zeros(n, np.float32)

    def place(bus, sig, t, gain=1.0):
        i = int(t * SR)
        if i < 0:
            sig = sig[-i:]; i = 0
        j = min(n, i + len(sig))
        if j > i:
            if bus.ndim == 2:
                bus[i:j] += sig[:j - i] * gain
            else:
                bus[i:j] += sig[:j - i] * gain

    for cid, st in starts.items():
        if cid not in clips: continue
        sig = load_audio(clips[cid]["path"])
        place(voice, sig, st, 1.0)
        i0 = int(st*SR); i1 = min(n, i0 + len(sig))
        voice_env[i0:i1] = np.maximum(voice_env[i0:i1], np.linspace(0, 1, max(1, int(0.05*SR))).repeat((i1-i0)//max(1, int(0.05*SR)) + 1)[:i1-i0])
        env_seg = np.ones(i1-i0, np.float32)
        a = min(int(0.05*SR), (i1-i0)//2 or 1)
        env_seg[:a] = np.linspace(0, 1, a); env_seg[-a:] = np.linspace(1, 0, a)
        voice_env[i0:i1] = np.maximum(voice_env[i0:i1], env_seg)

    # music beds by section
    def add_bed(name, t0, t1, gain):
        if t1 <= t0: return
        b = bed_loop(name, t1 - t0) * gain
        place(music, b, t0, 1.0)
    add_bed("m_bright_110.wav", 0.0, title_t + 3.6, 0.5)
    add_bed("m_setup_70.wav", title_t + 3.6, starts.get("S14", turn_t), 0.5)
    add_bed("m_escalate_100.wav", starts.get("S14", turn_t), turn_t, 0.55)
    # turn: music stops at turn_t-0.9; heartbeat under the serious section
    add_bed("m_calm_90.wav", starts.get("S19", turn_t + 12) - 0.5, starts.get("S21", turn_t + 40), 0.45)
    add_bed("m_theory_110.wav", starts.get("S21", 0), starts.get("S29", 0), 0.5)
    add_bed("m_escalate_100.wav", starts.get("S29", 0), outro_t, 0.5)
    add_bed("m_verdict_70.wav", starts.get("S33", 0), outro_t + 4.5, 0.5)
    add_bed("m_bright_110.wav", outro_t, total + 1.0, 0.5)

    # SFX
    def ev(name, t, gain=1.0):
        p = os.path.join(AUD, name)
        if os.path.exists(p):
            place(sfx, load_audio(p)[:, 0], t, gain)
    ev("s_crowd.wav", 0.0, 0.5)
    ev("s_stamp.wav", starts.get("S02", 1.0) - 0.15, 0.9)          # WRONG stamp
    ev("s_stamp.wav", title_t + 0.1, 0.8)                           # title card hit
    ev("s_page.wav", title_t + 3.6, 0.7)
    ev("s_stamp.wav", turn_t + 0.2, 0.9)                            # turn marker
    ev("s_heartbeat.wav", turn_t + 0.6, 0.9)                        # heartbeat
    ev("s_footnote.wav", starts.get("S26", 0) - 0.05, 0.9)
    ev("s_stamp.wav", starts.get("S35", 0) - 0.1, 0.9)              # UNSOLVED stamp
    ev("s_clap.wav", starts.get("S30", 0) - 0.1, 0.6)
    ev("s_tap.wav", outro_t + 0.4, 0.5)

    # duck music under voice 55%
    duck = 1.0 - 0.55 * np.clip(voice_env, 0, 1)
    music *= duck
    mono = voice.mean(1) + sfx
    master_l = voice[:, 0] + music * 0.9 + sfx
    master_r = voice[:, 1] + music * 0.9 + sfx
    # soft clip guard
    master_l = np.tanh(master_l * 0.9)
    master_r = np.tanh(master_r * 0.9)
    out = np.stack([master_l, master_r], 1)
    out = out[:int(total*SR)]
    data = (np.clip(out, -1, 1) * 32767).astype(np.int16)
    path = os.path.join(WORK, "master.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path

# ------------------------------------------------------------------ visuals
def font(sz, path=ANTON):
    return ImageFont.truetype(path, sz)

def text_img(txt, sz, fill, stroke, stroke_w, fpath=ANTON):
    f = font(sz, fpath)
    tmp = Image.new("RGBA", (10, 10)); d = ImageDraw.Draw(tmp)
    bb = d.textbbox((0, 0), txt, font=f, stroke_width=stroke_w)
    im = Image.new("RGBA", (bb[2] - bb[0] + 20, bb[3] - bb[1] + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((10 - bb[0], 10 - bb[1]), txt, font=f, fill=fill,
           stroke_width=stroke_w, stroke_fill=stroke)
    return im

def caption_img(parts, sz=92):
    imgs = []
    for word, red in parts:
        col = RED if red else WHITE
        imgs.append(text_img(word, sz, col, INK, max(3, sz // 14)))
    gap = 18
    wdt = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    hgt = max(i.height for i in imgs)
    out = Image.new("RGBA", (wdt + 8, hgt + 8), (0, 0, 0, 0))
    x = 4
    for i in imgs:
        out.paste(i, (x, (out.height - i.height) // 2), i)
        x += i.width + gap
    return out

def stamp_img(txt, sz=150, rot=-8, w_pad=46):
    f = font(sz)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    bb = tmp.textbbox((0, 0), txt, font=f, stroke_width=6)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    box = Image.new("RGBA", (tw + w_pad*2, th + w_pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(box)
    d.rectangle((4, 4, box.width-5, box.height-5), outline=RED, width=8)
    d.text((w_pad - bb[0], (box.height - th)//2 - bb[1]), txt, font=f,
           fill=RED, stroke_width=4, stroke_fill=(120, 20, 26))
    return box.rotate(rot, expand=True)

def card_casefile():
    im = Image.new("RGBA", (1400, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((10, 10, 1390, 550), fill=PAPER + (245,), outline=INK, width=10)
    d.line((60, 210, 1340, 210), fill=INK, width=6)
    d.line((60, 380, 1340, 380), fill=INK, width=4)
    t1 = text_img("CASE FILE 001", 96, INK, INK, 0)
    t2 = text_img("THE DANCING PLAGUE OF 1518", 72, RED, INK, 0)
    im.paste(t1, ((1400 - t1.width)//2, 60), t1)
    im.paste(t2, ((1400 - t2.width)//2, 250), t2)
    t3 = text_img("STRASBOURG  ·  STATUS: UNSOLVED", 44, INK, INK, 0, BEVAS)
    im.paste(t3, ((1400 - t3.width)//2, 430), t3)
    return im

class Cam:
    def __init__(self, kind, t0, t1):
        self.kind = kind; self.t0 = t0; self.t1 = max(t1, t0 + 0.1)
    def frame(self, t, rng):
        u = np.clip((t - self.t0) / (self.t1 - self.t0), 0, 1)
        cw, ch = 2560, 1440
        if self.kind == "push":
            z = 1.0 + 0.10*u; m = (1 - 1/z)/2
        elif self.kind == "push_slow":
            z = 1.0 + 0.06*u; m = (1 - 1/z)/2
        elif self.kind == "pull":
            z = 1.10 - 0.08*u; m = (1 - 1/z)/2
        elif self.kind == "pan_r":
            z = 1.08; m = (1 - 1/z)/2
            x0 = m * (0.25 + 0.5*u)
            return (int(x0*cw), int(m*ch), int((x0 + 1/z)*cw), int((m + 1/z)*ch))
        elif self.kind == "pan_l":
            z = 1.08; m = (1 - 1/z)/2
            x0 = m * (0.75 - 0.5*u)
            return (int(x0*cw), int(m*ch), int((x0 + 1/z)*cw), int((m + 1/z)*ch))
        else:  # static
            z = 1.02; m = (1 - 1/z)/2
        jx = (rng.random() - 0.5) * 6
        jy = (rng.random() - 0.5) * 6
        x0 = (m*cw) + jx; y0 = (m*ch) + jy
        return (int(x0), int(y0), int((x0 + cw/z)), int((y0 + ch/z)))

BGN = {k: os.path.join(BGD, v) for k, v in {
    "01":"bg01_strasbourg.png","02":"bg02_dancer_street.png","03":"bg03_granary.png",
    "04":"bg04_sick_cart.png","05":"bg05_rye_ergot.png","06":"bg06_crowd_stage.png",
    "07":"bg07_physicians.png","08":"bg08_rest_wall.png","09":"bg09_shrine.png",
    "10":"bg10_map_rhine.png","11":"bg11_swirl_faces.png","12":"bg12_bread.png",
    "13":"bg13_casefile.png","14":"bg14_brochure.png"}.items()}

_bg_cache = {}
def load_bg(key):
    if key not in _bg_cache:
        _bg_cache[key] = Image.open(BGN[key]).convert("RGB")
    return _bg_cache[key]

def load_chars():
    ch = {}
    for f in os.listdir(CHARD):
        if f.endswith(".png") and not f.startswith("_"):
            ch[f[:-4]] = Image.open(os.path.join(CHARD, f)).convert("RGBA")
    return ch

def paste_char(frame, chars, name, side="right", h=640, y_off=46, x_off=60):
    c = chars.get(name) or chars.get("PELL_neutral") or next(iter(chars.values()))
    w = int(c.width * h / c.height)
    c2 = c.resize((w, h), Image.LANCZOS)
    x = W - w - x_off if side == "right" else x_off
    frame.paste(c2, (x, H - h - y_off), c2)
    return frame

# ------------------------------------------------------------------ shot list
def write_shot_list(shots, total):
    lines = ["# SHOT LIST & EDIT TIMELINE — Episode 001", "",
             "| Shot | Start | Dur | Narration cue | Asset | Motion | Transition | Sound | Caption |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i, s in enumerate(shots, 1):
        cues = ", ".join(s.get("cues", [])) or "—"
        caps = " / ".join(" ".join(w for w, _ in c[1]) for c in s.get("caps", [])) or "—"
        t0 = s["t0"]; mm = int(t0 // 60); ss = t0 - mm*60
        lines.append(f"| {i} | {mm}:{ss:04.1f} | {s['t1']-s['t0']:.1f}s | {cues} | "
                     f"{s.get('bg','')} | {s.get('cam','')} | {s.get('trans','hard cut')} | "
                     f"{', '.join(s.get('sfx',[])) or '—'} | {caps} |")
    lines += ["", f"Total duration: {total/60:.2f} min ({total:.1f}s). "
              "Synthetic voices (disclosure on screen); in-house music (seed 1518)."]
    with open(os.path.join(DELIV, "shot_list.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"shot list written: {len(shots)} shots")

# ------------------------------------------------------------------ segments
def build_segments(starts, title_t, turn_t, outro_t, total):
    """Return visual segments: dicts with t0,t1,bg,cam,caps,ch,bw,wash,stamp,cues."""
    S = starts
    def st(cid, default=0.0): return S.get(cid, default)
    segs = []
    def seg(t0, t1, bg, cam="push", **kw):
        if t1 > t0:
            d = dict(t0=t0, t1=t1, bg=bg, cam=cam); d.update(kw); segs.append(d)
    # cold open: brochure + crowd
    seg(0.0, st("S01"), "14", "push", cues=["S01"],
        caps=[(0.4, [("WELCOME", False), ("TO THE", False), ("BUREAU", True)])],
        sfx=["crowd"], ch="MOTH_excited")
    seg(st("S01"), st("S02"), "13", "static", cues=["S02"], caps=[],
        stamp=("WRONG", st("S02") - 0.2), ch="VOSS_flat", trans="red wash")
    seg(st("S02"), st("S03"), "01", "pan_r", cues=["S03"],
        caps=[(0.3, [("CASE", False), ("FILE", True)])], ch="MOTH_grin", trans="whip")
    seg(st("S03"), title_t, "13", "push_slow", cues=["S04"],
        caps=[(0.5, [("FESTIVAL", True)])], ch="PELL_neutral")
    # title card
    seg(title_t, title_t + 3.6, "13", "static", cues=[], card=True,
        caps=[(0.2, [("STRASBOURG", True), ("1518", False)])], trans="hard cut")
    # setup
    seg(title_t + 3.6, st("S08"), "01", "pan_l", cues=["S06","S07"],
        caps=[(0.6, [("NOT", False), ("HAVING", False), ("FUN", True)])],
        ch="PELL_serious")
    seg(st("S08"), st("S11"), "02", "push", cues=["S08","S09","S10"],
        caps=[(0.4, [("FOUR", False), ("TO SIX", True), ("DAYS", False)])],
        ch="PELL_point")
    seg(st("S11"), st("S14"), "06", "pan_r", cues=["S11","S12","S13"],
        caps=[(0.8, [("34", True), ("→", False), ("400", True)])],
        ch="MOTH_shocked", trans="whip")
    # hot blood / escalation
    seg(st("S14"), st("S17"), "07", "push", cues=["S14","S15"],
        caps=[(1.2, [("HOT", False), ("BLOOD", True)])], ch="PELL_deadpan")
    seg(st("S17"), st("S17b"), "06", "static", cues=["S16","S17"],
        caps=[], ch="VOSS_flat", trans="red wash")
    seg(st("S17b"), st("S18"), "10", "pan_l", cues=["S17b","S17c"],
        caps=[(0.5, [("DANCING", False), ("BANNED", True)])], ch="PELL_serious")
    # THE TURN: B&W, no music
    seg(turn_t - 0.6, starts.get("S19", turn_t + 12), "08", "push_slow",
        cues=["S18"], bw=True, caps=[(1.5, [("SOME", False), ("MAY HAVE", False), ("DIED", True)])],
        ch="PELL_serious", trans="fade to B&W", sfx=["heartbeat"])
    # 1374
    seg(starts.get("S19", 0), starts.get("S21", 0), "10", "push", cues=["S19","S19b","S20"],
        caps=[(1.0, [("NOT", False), ("THE", False), ("FIRST TIME", True)])],
        ch="PELL_point", trans="colour returns")
    # theories
    seg(st("S21"), st("S25"), "05", "pan_r", cues=["S21","S22","S23","S24"],
        caps=[(0.4, [("ERGOT", True)])], ch="MOTH_excited", trans="whip")
    seg(st("S25"), st("S26"), "12", "push", cues=["S25"],
        caps=[(0.3, [("SAINT", False), ("ANTHONY'S", False), ("FIRE", True)])], ch="PELL_deadpan")
    seg(st("S26"), st("S27"), "13", "static", cues=["S26"],
        caps=[(0.1, [("DISPUTED", True)])], stamp=("FOOTNOTE", st("S26") + 0.1), ch="PELL_serious",
        trans="page turn")
    seg(st("S27"), st("S29"), "11", "push_slow", cues=["S27","S28"],
        caps=[(0.8, [("MASS", False), ("STRESS", True)])], ch="PELL_neutral")
    seg(st("S29"), st("S32"), "09", "pan_l", cues=["S29","S30","S31"],
        caps=[(0.5, [("SAINT", False), ("VITUS", True)])], ch="PELL_point", trans="whip")
    seg(st("S32"), st("S33"), "04", "push", cues=["S32"],
        caps=[(0.6, [("RED", False), ("SHOES", True)])], ch="PELL_serious")
    # verdict
    seg(st("S33"), st("S35"), "13", "push_slow", cues=["S33","S34"],
        caps=[(0.4, [("EVIDENCE", False), ("INCOMPLETE", True)])], ch="PELL_deadpan")
    seg(st("S35"), outro_t, "01", "static", cues=["S35"],
        caps=[(0.3, [("UNSOLVED", True)])], stamp=("UNSOLVED", st("S35") - 0.1),
        ch="PELL_serious", trans="red wash")
    seg(outro_t, total, "14", "push", cues=[], sfx=["end sting"],
        caps=[(0.5, [("SUBSCRIBE", False), ("OR ELSE", True)])], ch="MOTH_grin")
    segs.sort(key=lambda s: s["t0"])
    # fill gaps
    for i in range(len(segs) - 1):
        if segs[i+1]["t0"] > segs[i]["t1"]:
            segs[i]["t1"] = segs[i+1]["t0"]
    if segs and segs[-1]["t1"] < total:
        segs[-1]["t1"] = total
    return segs

def segment_shots(seg):
    """Cut a segment into shots of ~3.2s (min 1)."""
    shots = []
    t = seg["t0"]; step = 3.2
    while t < seg["t1"] - 0.05:
        t1 = min(t + step, seg["t1"])
        shots.append(dict(seg, t0=t, t1=t1))
        t = t1
    return shots

# ------------------------------------------------------------------ main
def main():
    clips = measure_clips()
    missing = [c for c in ORDER if c not in clips]
    if missing:
        print("MISSING CLIPS:", missing); sys.exit(2)
    for k, p in BGN.items():
        if not os.path.exists(p):
            print("MISSING BG:", p); sys.exit(3)
    starts, title_t, turn_t, outro_t, total = compute_timeline(clips, 1.0)
    gap_scale = 1.0
    if total < MIN_TOTAL:
        gsum = sum(GAPS[c] for c in ORDER if c in GAPS)
        need = MIN_TOTAL - total
        gap_scale = 1.0 + min(need, gsum * 0.75) / max(gsum, 1.0)
        starts, title_t, turn_t, outro_t, total = compute_timeline(clips, gap_scale)
    if total < MIN_TOTAL:
        speech = sum(c["dur"] for c in clips.values())
        k = min(1.18, 1.0 + (MIN_TOTAL - total + 5.0) / max(speech, 1.0))
        clips = make_atempo(clips, k)
        starts, title_t, turn_t, outro_t, total = compute_timeline(clips, gap_scale)
    print(f"timeline: {total:.1f}s = {total/60:.2f} min; clips={len(clips)}; gap_scale={gap_scale:.2f}")
    if total > 600:
        print("NOTE: over 10 minutes")

    master = build_audio(clips, starts, title_t, turn_t, outro_t, total)
    print("audio mixed:", master)

    segs = build_segments(starts, title_t, turn_t, outro_t, total)
    shots = []
    for s in segs:
        shots.extend(segment_shots(s))
    # attach cues/caps to the shot containing their cue time
    for sh in shots:
        sh["cues"] = [c for c in sh.get("cues", [])
                      if sh["t0"] - 0.01 <= starts.get(c, -1) < sh["t1"]]
        sh["caps"] = [(rel, parts) for rel, parts in sh.get("caps", [])
                      if sh["t0"] <= sh["t0"] + rel < sh["t1"]]
        sh["stamp"] = None
        sh["card"] = sh.get("card", False)
    # re-place stamps/cards on the shot containing their anchor
    for s in segs:
        if "stamp" in s and s["stamp"]:
            txt, tt = s["stamp"]
            for sh in shots:
                if sh["t0"] <= tt < sh["t1"]:
                    sh["stamp"] = (txt, tt); break
        if s.get("card"):
            for sh in shots:
                if sh["t0"] <= s["t0"] < sh["t1"]:
                    sh["card"] = True; break
    write_shot_list(shots, total)

    chars = load_chars()
    rng = np.random.default_rng(1518)
    nframes = int(math.ceil(total * FPS))
    enc = subprocess.Popen(
        [FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "fast", "-crf", "21",
         "-pix_fmt", "yuv420p", os.path.join(WORK, "video.mp4")],
        stdin=subprocess.PIPE)

    stamp_cache = {}
    def get_stamp(txt, sz=150):
        key = (txt, sz)
        if key not in stamp_cache:
            stamp_cache[key] = stamp_img(txt, sz)
        return stamp_cache[key]

    title_card = card_casefile()
    idx_by_start = {s["t0"]: i for i, s in enumerate(segs)}
    cur_si = -1
    cur_bg = None; cur_cam = None; cur_box = None
    # pre-compute segment index per frame time via pointer
    seg_ptr = 0

    for f in range(nframes):
        t = f / FPS
        while seg_ptr + 1 < len(segs) and t >= segs[seg_ptr + 1]["t0"]:
            seg_ptr += 1
        s = segs[min(seg_ptr, len(segs) - 1)]
        cam_kind = s["cam"]
        if cur_si != id(s) or cur_cam != cam_kind:
            cur_cam = cam_kind
            cur_si = id(s)
            cur_bg = load_bg(s["bg"])
            cur_cam_obj = Cam(cam_kind, s["t0"], s["t1"])
        box = cur_cam_obj.frame(t, rng)
        frame = cur_bg.crop(box).resize((W, H), Image.BILINEAR)

        # serious section: B&W
        if s.get("bw"):
            frame = ImageOps.grayscale(frame).convert("RGB")
            frame = Image.blend(frame, Image.new("RGB", (W, H), INK), 0.25)

        # red wash on transition shots
        if s.get("trans") == "red wash":
            u = (t - s["t0"]) / max(0.2, min(0.5, s["t1"] - s["t0"]))
            if u < 1:
                wash = Image.new("RGB", (W, H), RED)
                frame = Image.blend(frame, wash, 0.35 * (1 - u))

        # character
        if s.get("ch") and t >= s["t0"] + 0.15:
            paste_char(frame, chars, s["ch"])

        # caption
        for rel, parts in s.get("caps", []):
            ct = s["t0"] + rel
            if ct <= t < ct + 3.0:
                cap = caption_img(parts)
                frame.paste(cap, ((W - cap.width)//2, int(H*0.15)), cap)
                break

        # stamp
        if s.get("stamp"):
            txt, tt = s["stamp"]
            if tt <= t < tt + 1.1:
                st_img = get_stamp(txt, 150 if len(txt) < 9 else 110)
                age = t - tt
                sc = 1.6 if age < 0.08 else (1.15 if age < 0.16 else 1.0)
                w2 = int(st_img.width * sc); h2 = int(st_img.height * sc)
                st2 = st_img.resize((w2, h2), Image.LANCZOS)
                frame.paste(st2, ((W - w2)//2, (H - h2)//2), st2)

        # title card
        if s.get("card") and s["t0"] <= t < min(s["t0"] + 2.6, s["t1"]):
            tc = title_card
            frame.paste(tc, ((W - tc.width)//2, (H - tc.height)//2), tc)

        # vignette
        enc.stdin.write(np.asarray(frame, np.uint8).tobytes())
        if f % 1500 == 0:
            print(f"frame {f}/{nframes} ({100*f/nframes:.1f}%)", flush=True)

    enc.stdin.close(); enc.wait()
    print("video encoded")

    # mux + loudnorm to deliverables
    out = os.path.join(DELIV, "final_video.mp4")
    subprocess.run([FF, "-y", "-v", "error",
        "-i", os.path.join(WORK, "video.mp4"), "-i", master,
        "-map", "0:v", "-map", "1:a",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", out], check=True)
    dur = ff_dur(out)
    size = os.path.getsize(out)
    print(f"DONE: {out}  duration={dur:.1f}s ({dur/60:.2f} min)")
    print(f"size={size/1048576:.1f} MB")

if __name__ == "__main__":
    main()
