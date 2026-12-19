"""
pilot.py — representative scene test: EP01 S4 (hallway, you + Sam dialogue).

Demonstrates the target production standard:
  - two characters interacting with cue-timed acting beats
  - distinct voices (narrator=voice-04, Sam=voice-05)
  - per-speaker lip-sync (only the speaker's mouth moves; listeners react)
  - nested dialogue skits per the NOTYOURTYPE study (cold-open energy, punchline cadence)
  - camera punch-ins on punchlines, crowd reaction, captions from actual line text

Run from repo root:  python3 long-form-channel/05-production/tools/pilot.py
"""
import sys, os, math, random, copy, subprocess, time, wave as wavemod
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
import anim
from anim import (Track, merge_pose, draw_character, camera_crop, LipSync,
                  speed_lines, W, H, SS, OUT, CREAM, lerp, clamp, ease_out)
import director as D
import film
from film import (build, sit, stand, A, dm, p_crowd, p_phone, BG_CACHE, bg_world,
                  mouth_for, np_bytes)

VO_DIR = os.path.join(D.EP, "vo", "v2")
OUT_MP4 = os.path.join(D.EP, "output", "pilot_s4.mp4")
SCENE_DUR = 41.92
TOTAL = [SCENE_DUR]  # mutable holder, set by main()
SCENE_T0 = D.SCENES[3]["t0"]  # 136.48

# ---------------------------------------------------------------- audio plan
# (file, speaker, gap_after) — order = story order
PLAN = [
    ("s4_n1.wav",   "narr", 0.45),
    ("s4_sam1.wav", "sam",  0.75),
    ("s4_n2.wav",   "narr", 0.40),
    ("s4_n3.wav",   "narr", 0.45),
    ("s4_sam2.wav", "sam",  0.55),
    ("s4_n4.wav",   "narr", 0.40),
    ("s4_sam3.wav", "sam",  0.18),
    ("s4_you2.wav", "you",  1.40),
]

def read_mono(path, sr=44100):
    with wavemod.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
        if w.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(axis=1)
        src_sr = w.getframerate()
    if src_sr != sr:
        n = int(len(a) * sr / src_sr)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)
    return a, sr

def assemble():
    """Returns (vo_mix, cues) — cues: list of dicts t0,t1,speaker,file,text."""
    sr = 44100
    clips, cues = [], []
    t = 0.40
    for fname, speaker, gap in PLAN:
        path = os.path.join(VO_DIR, fname)
        if not os.path.exists(path):
            print(f"  [placeholder] {fname} missing -> 1.0s silence")
            a = np.zeros(sr)
        else:
            a, _ = read_mono(path, sr)
        dur = len(a) / sr
        clips.append((t, a))
        cues.append(dict(t0=t, t1=t + dur, speaker=speaker, file=fname))
        t += dur + gap
    total = max(SCENE_DUR, t + 0.6)
    mix = np.zeros(int(total * sr))
    for t0, a in clips:
        s = int(t0 * sr)
        mix[s:s + len(a)] += a
    peak = np.abs(mix).max() or 1
    mix = mix / peak * 0.89 * 32767
    return mix, cues, total

def pilot_audio(vo, total):
    """music bed (ducked) + VO + comedy SFX stingers."""
    sr = 44100
    mus, _ = read_mono(os.path.join(D.EP, "audio", "music.wav"), sr)
    off = int(SCENE_T0 * sr)
    n = int(total * sr)
    bed = np.zeros(n)
    seg = mus[off:off + n]
    bed[:len(seg)] = seg
    # duck envelope from VO activity
    win = int(0.03 * sr)
    act = np.abs(vo)
    k = np.ones(win) / win
    act = np.convolve(act, k, mode="same")
    act = act / (np.percentile(act, 97) + 1e-6)
    act = np.clip(act, 0, 1)
    # slow the decay like director (attack instant, release slow)
    env = np.zeros_like(act)
    cur = 0.0
    for i, v in enumerate(act):
        cur = v if v > cur else cur + (v - cur) * 0.0008
        env[i] = cur
    gain = 0.34 - 0.21 * np.clip(env, 0, 1)
    mix = bed * gain + vo

    # --- SFX: pop on Sam's disbelief, riser into battle cry, cymbal on shout
    def add(t0, samples, amp=0.5):
        s = int(t0 * sr)
        e = min(len(mix), s + len(samples))
        if s < len(mix):
            mix[s:e] += samples[:e - s] * amp * 32767 * 0.5
    # pop (descending sine blip)
    t_p = np.arange(int(0.12 * sr)) / sr
    pop = np.sin(2 * np.pi * (900 - 600 * t_p / 0.12) * t_p) * np.exp(-t_p * 28)
    # riser (noise + rising sine)
    t_r = np.arange(int(0.7 * sr)) / sr
    rnd = np.random.RandomState(7)
    riser = (rnd.randn(len(t_r)) * 0.25 + np.sin(2 * np.pi * (300 + 900 * t_r / 0.7) * t_r) * 0.6)
    riser *= np.linspace(0, 1, len(t_r)) ** 2
    # cymbal-ish crash
    t_c = np.arange(int(0.9 * sr)) / sr
    crash = rnd.randn(len(t_c)) * np.exp(-t_c * 6)
    crash = np.convolve(crash, np.ones(3) / 3, mode="same")

    cue = PLAN_CUES
    add(cue["s4_sam1.wav"]["t0"], pop, 0.55)
    add(cue["s4_sam3.wav"]["t0"] - 0.55, riser, 0.4)
    add(cue["s4_you2.wav"]["t0"], crash, 0.45)

    peak = np.abs(mix).max() or 1
    # Soft-clip in normalized float space, then convert directly to PCM16.
    # Dividing by 32768 here again zeroed the audio after normalization.
    mix = np.tanh(mix / peak * 1.15) * 0.89
    return (mix * 32767).astype(np.int16)

# ---------------------------------------------------------------- direction
# Built AFTER cues are measured (beat times follow the actual line timings).

def shot_from_cues(cues):
    C = {c["file"]: c for c in cues}
    def T(f, off=0.0):
        return C[f]["t0"] + off

    you_base = stand(1030, film.GROUND, 1)
    sam_base = stand(1390, film.GROUND, -1)

    you_beats = [
        (0.0, dict(spine=6, head=3, armL=dict(sh=18, el=40), handL=(1090, 780),
                   face=dict(brow=0.4, mouth=("mid", 0.4))), "lin"),
        # hold up phone on "you play him a clip"
        (T("s4_n2.wav", 1.6), dict(spine=-2, head=-3, armR=dict(sh=64, el=70),
                                   handR=(1180, 800), face=dict(brow=0.7, mouth=("wide", 0.6)),
                                   gaze=(1330, 800)), "out"),
        (C["s4_n2.wav"]["t1"], dict(armR=dict(sh=10, el=16), handR=None, spine=4, head=2,
                                    face=dict(brow=0.3, mouth=("mid", 0.4))), "io"),
        # stages of grief: YOU watch Sam with concern
        (C["s4_n3.wav"]["t0"] + 0.4, dict(head=6, spine=6, face=dict(brow=0.6, mouth=("round", 0.35)),
                                          gaze=(1400, 740)), "io"),
        (C["s4_sam2.wav"]["t0"], dict(face=dict(brow=0.5, mouth=("slight", 0.2)), gaze=(1400, 730)), "io"),
        # battle cry: fist up
        (T("s4_sam3.wav", 0.1), dict(spine=-8, head=-6, armR=dict(sh=-66, el=18),
                                     face=dict(brow=1.0, mouth=("wide", 0.95))), "out"),
        (T("s4_you2.wav", 0.05), dict(spine=-10, head=-7, armR=dict(sh=-74, el=14),
                                      face=dict(brow=1.0, mouth=("wide", 1.0)), squash=-0.3), "out"),
        (T("s4_you2.wav", 0.9), dict(spine=-4, head=-3, armR=dict(sh=-50, el=26),
                                     face=dict(brow=0.8, mouth=("wide", 0.8))), "io"),
        (T("s4_you2.wav", 2.2), dict(spine=4, head=3, armR=dict(sh=8, el=12),
                                     face=dict(brow=0.5, mouth=("mid", 0.45))), "io"),
    ]
    sam_beats = [
        (0.0, dict(head=3, face=dict(brow=0.2, mouth=("slight", 0.15))), "lin"),
        # SAM1: incredulous list — arms out, escalating
        (C["s4_sam1.wav"]["t0"] + 0.5, dict(spine=-6, head=-4, armL=dict(sh=-52, el=30),
                                             armR=dict(sh=-46, el=34), face=dict(brow=0.9, mouth=("wide", 0.75))), "out"),
        (C["s4_sam1.wav"]["t0"] + 3.0, dict(spine=-3, head=-2, armL=dict(sh=-38, el=44),
                                             face=dict(brow=0.8, mouth=("round", 0.85))), "io"),
        (C["s4_sam1.wav"]["t1"], dict(spine=2, head=2, armL=dict(sh=12, el=18), armR=dict(sh=8, el=14),
                                      face=dict(brow=0.6, mouth=("closed", 0))), "io"),
        # phone clip: leans in to listen
        (C["s4_n2.wav"]["t0"] + 2.0, dict(spine=10, head=6, face=dict(brow=0.5, mouth=("round", 0.3)),
                                          gaze=(1150, 800)), "io"),
        # five stages of grief: horror sequence
        (C["s4_n3.wav"]["t0"] + 1.0, dict(spine=-10, head=-7, face=dict(brow=1.0, mouth=("round", 0.9), sweat=0.8)), "out"),
        (C["s4_n3.wav"]["t0"] + 3.0, dict(head=-4, spine=-6, face=dict(brow=0.9, mouth=("wide", 0.7), sweat=1.0)), "io"),
        # SAM2: awe
        (C["s4_sam2.wav"]["t0"] + 0.3, dict(spine=-4, head=-5, armL=dict(sh=-30, el=60), handL=(1330, 700),
                                             face=dict(brow=0.7, mouth=("wide", 0.8), sweat=0.4)), "out"),
        (C["s4_sam2.wav"]["t1"], dict(spine=0, head=0, face=dict(brow=0.5, mouth=("mid", 0.5)), sweat=0.2), "io"),
        # battle cry
        (T("s4_sam3.wav", 0.05), dict(spine=-9, head=-6, armL=dict(sh=-60, el=20),
                                      face=dict(brow=1.0, mouth=("wide", 1.0)), squash=-0.3), "out"),
        (T("s4_sam3.wav", 1.0), dict(spine=-4, head=-3, face=dict(brow=0.8, mouth=("wide", 0.8))), "io"),
        (T("s4_you2.wav", 2.2), dict(spine=3, head=2, face=dict(brow=0.5, mouth=("mid", 0.45))), "io"),
    ]
    you = A("you", 1030, film.GROUND, 1, lip=False, base=you_base, beats=you_beats)
    sam = A("sam", 1390, film.GROUND, -1, lip=False, base=sam_base, beats=sam_beats)

    cam = [
        (0.0, dict(cx=1210, cy=760, zoom=1.30), "lin"),
        (C["s4_sam1.wav"]["t0"] + 0.3, dict(cx=1380, cy=745, zoom=1.52), "out"),   # punch to Sam
        (C["s4_sam1.wav"]["t1"] + 0.3, dict(cx=1230, cy=760, zoom=1.34), "io"),
        (C["s4_n2.wav"]["t0"] + 1.2, dict(cx=1160, cy=770, zoom=1.40), "out"),     # phone beat
        (C["s4_n3.wav"]["t0"] + 0.6, dict(cx=1400, cy=740, zoom=1.56), "out"),     # grief close-up
        (C["s4_sam2.wav"]["t0"] + 0.4, dict(cx=1390, cy=745, zoom=1.50), "lin"),
        (C["s4_n4.wav"]["t0"], dict(cx=1215, cy=755, zoom=1.26), "out"),           # pull wide for cry
        (T("s4_you2.wav", 1.4), dict(cx=1215, cy=752, zoom=1.34), "io"),
        (TOTAL[0], dict(cx=1212, cy=756, zoom=1.30), "lin"),
    ]
    return you, sam, cam

# ---------------------------------------------------------------- lip routing

def speaker_at(cues, t):
    for c in cues:
        if c["t0"] <= t < c["t1"]:
            return c
    return None

LIP_CACHE = {}
def lip_of(fname):
    if fname not in LIP_CACHE:
        path = os.path.join(VO_DIR, fname)
        LIP_CACHE[fname] = LipSync(path) if os.path.exists(path) else None
    return LIP_CACHE[fname]

# ---------------------------------------------------------------- render

def make_render(cues, total):
    you, sam, cam = shot_from_cues(cues)
    blink_you = film.blks(11, TOTAL[0])
    blink_sam = film.blks(12, TOTAL[0])
    world_bg = bg_world("hallway", None)

    def render(t):
        world = world_bg.copy()
        d = ImageDraw.Draw(world, "RGBA")
        # back: eavesdroppers (lean toward the shout)
        excitement = 1.0 if t > (cues[-1]["t0"] - 0.8) else 0.0
        p_crowd(d, t + excitement * 3, seed=11, lean_in=0.78)

        cue = speaker_at(cues, t)

        p_you = copy.deepcopy(you["track"].at(t))
        p_sam = copy.deepcopy(sam["track"].at(t))
        for p, key, blinks in ((p_you, "you", blink_you), (p_sam, "sam", blink_sam)):
            face = dict(p["face"])
            # per-speaker mouth routing
            lip = lip_of(cue["file"]) if cue else None
            if cue and cue["speaker"] == key and lip is not None:
                o, s = lip.at(t - cue["t0"])
                kf = face["mouth"]
                face["mouth"] = kf if kf[1] >= 0.5 else (s, max(o, kf[1] * 0.5))
            elif cue and cue["speaker"] in ("sam", "you", "narr") and cue["speaker"] != key:
                # listener: hold a subtle closed/idle mouth unless mid-acting beat
                if face["mouth"][1] < 0.5 and face["mouth"][0] in ("mid", "wide", "round", "teeth"):
                    face["mouth"] = ("closed", 0.0) if face["mouth"][1] < 0.3 else face["mouth"]
            else:
                pass
            p["face"] = face
        draw_character(world, "you", p_you, t, blink_times=[b for b in blink_you])
        draw_character(world, "sam", p_sam, t, blink_times=[b for b in blink_sam])

        # The phone appears only when YOU actually plays the evidence clip;
        # tiny wrist-led bob and screen glow keep this prop alive in the shot.
        if cue and cue["file"] == "s4_n2.wav" and t >= cue["t0"] + 1.55:
            phone_x = 1180 + 3 * math.sin(t * 3.2)
            phone_y = 800 + 3 * math.sin(t * 2.4)
            p_phone(d, phone_x, phone_y, ang=5 + 2 * math.sin(t * 2.1),
                    glow=True, lines=False, screen="clip")

        cam_s = cam_at(cam, t)
        shake = (0.0, 0.0)
        if cue and cue["file"] == "s4_you2.wav" and t - cue["t0"] < 0.5:
            u = 1 - (t - cue["t0"]) / 0.5
            r = random.Random(int(t * 97))
            shake = (r.uniform(-1, 1) * 14 * u, r.uniform(-1, 1) * 10 * u)
        out = camera_crop(world, cam_s, shake)

        # speed lines on the shout
        if cue and cue["file"] == "s4_you2.wav" and t - cue["t0"] < 0.35:
            dd = ImageDraw.Draw(out, "RGBA")
            speed_lines(dd, 960, 520, n=14, alpha=int(170 * (1 - (t - cue["t0"]) / 0.35)))

        # vignette
        arr = np.asarray(out).astype(np.float32) * D.vignette()
        out = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))

        # Large, centered two-line captions; keep the full line inside the safe area.
        if cue:
            txt = caption_for(cue, t)
            if txt:
                draw_pilot_caption(out, txt)
        return out

    return render, cam


def draw_pilot_caption(frame, text):
    """Wrap captions to the 16:9 safe area rather than letting long lines clip."""
    draw = ImageDraw.Draw(frame)
    font = D.F_CAP
    max_width = W - 180
    words = text.split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    # Keep captions to a maximum of two lines, scaling only if an exceptionally
    # long source line is introduced later.
    if len(lines) > 2:
        font = D.font(38)
        max_width = W - 120
        lines, current = [], ""
        for word in words:
            candidate = (current + " " + word).strip()
            if current and draw.textbbox((0, 0), candidate, font=font)[2] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
    line_height = 54
    y0 = H - 108 - line_height * (len(lines) - 1)
    for index, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font, stroke_width=3)
        x = (W - (bbox[2] - bbox[0])) // 2
        y = y0 + index * line_height
        draw.text((x, y), line, font=font, fill=D.CREAM,
                  stroke_width=3, stroke_fill=D.INK)

def cam_at(cam_keys, t):
    ks = cam_keys
    if t <= ks[0][0]:
        return dict(ks[0][1])
    if t >= ks[-1][0]:
        return dict(ks[-1][1])
    for i in range(len(ks) - 1):
        t0, c0, e0 = ks[i]
        t1, c1, _ = ks[i + 1]
        if t0 <= t < t1:
            u = anim.EASES.get(e0, anim.ease_io)((t - t0) / max(1e-6, t1 - t0))
            return {k: lerp(c0[k], c1[k], u) for k in c0}
    return dict(ks[-1][1])

TEXTS = {
    "s4_n1.wav": "You tell Sam. You tell him the way you'd tell someone the building is on fire.",
    "s4_sam1.wav": "Mr. Harlow? The man who gave a kid detention for sighing too loudly... is a gamer?",
    "s4_n2.wav": "You play him a clip. Just three seconds of audio from last night's stream.",
    "s4_n3.wav": "Sam's face goes through the five stages of grief. In order.",
    "s4_sam2.wav": "That's his disappointed cadence. I've heard it since sixth period.",
    "s4_n4.wav": "From now on, you are not students.",
    "s4_sam3.wav": "We are researchers.",
    "s4_you2.wav": "WE ARE RESEARCHERS!",
}

def caption_for(cue, t):
    txt = TEXTS.get(cue["file"], "")
    if cue["file"] == "s4_sam1.wav":
        return txt if t - cue["t0"] < (cue["t1"] - cue["t0"]) * 0.55 else "A streamer? With a WOLF AVATAR?"
    if cue["file"] == "s4_n3.wav":
        return txt if t - cue["t0"] < 2.2 else "Then settles on awe."
    return txt

# ---------------------------------------------------------------- main

def main():
    global PLAN_CUES
    vo, cues, total = assemble()
    TOTAL[0] = total
    PLAN_CUES = {c["file"]: c for c in cues}
    for c in cues:
        print(f"  {c['file']:14s} {c['speaker']:5s} {c['t0']:6.2f} -> {c['t1']:6.2f}")
    audio = pilot_audio(vo, total)
    wav_path = os.path.join(D.EP, "output", "pilot_s4.wav")
    with wavemod.open(wav_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
        w.writeframes(audio.tobytes())

    render, cam = make_render(cues, total)
    n_frames = int(total * D.FPS)
    cmd = [D.FF, "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(D.FPS), "-i", "-",
           "-i", wav_path, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-shortest", "-movflags", "+faststart", OUT_MP4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    t0 = time.time()
    for f in range(n_frames):
        img = render(f / D.FPS)
        if img.mode != "RGB" or img.size != (W, H):
            img = img.convert("RGB").resize((W, H))
        proc.stdin.write(np_bytes(img))
        if f % 300 == 0:
            el = time.time() - t0
            print(f"frame {f}/{n_frames}  {f/max(el,0.001):.1f} fps", flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode()
    rc = proc.wait()
    print("ffmpeg rc:", rc, err[-400:] if rc else "OK")
    print("output:", OUT_MP4)

if __name__ == "__main__":
    main()
