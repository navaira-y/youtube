#!/usr/bin/env python3
"""EP01 director — assembles YOU HAD TO BE THERE: The Teacher's Secret Life.
Renders 1920x1080@30 with puppet lip-sync, blinks, captions, title/end cards,
original score (ducked under VO), and in-house SFX. Output: ep01_final.mp4
Usage: python3 director.py [--preview N]   (N = preview first N seconds)
"""
import json, os, sys, math, wave, subprocess, imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------------------------------------------------------- config
EP = "long-form-channel/05-production/ep01"
TOOLS = "long-form-channel/05-production/tools"
W, H, FPS = 1920, 1080, 30
FF = imageio_ffmpeg.get_ffmpeg_exe()
PREVIEW = None
if "--preview" in sys.argv:
    PREVIEW = float(sys.argv[sys.argv.index("--preview") + 1])

NAVY = (27, 42, 74); CREAM = (247, 239, 226); CORAL = (255, 107, 94)
AMBER = (255, 194, 75); TEAL = (63, 191, 168); INK = (20, 24, 33)

def font(size, bold=True):
    paths = [f"{TOOLS}/../assets/fonts/Montserrat.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in paths:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size)
                if "Montserrat" in p:
                    try: f.set_variation_by_name("ExtraBold")
                    except Exception:
                        try: f.set_variation_by_axes([800])
                        except Exception: pass
                return f
            except Exception: continue
    return ImageFont.load_default()

F_TITLE = font(96); F_CAP = font(46); F_CARD = font(54); F_SMALL = font(36)

# ---------------------------------------------------------------- assets
timeline = json.load(open(f"{EP}/timeline.json"))
DUR_TOTAL = 539.0  # 8:59 target, incl. tightened end-card tail
SCENES = []
for e in timeline:
    SCENES.append(dict(t0=e["t"], t1=e["t"] + e["dur"], dur=e["dur"], section=e["section"]))

def load_puppet(name):
    """chroma-key + crop + cache; returns RGBA cropped, bbox offsets, original size"""
    im = Image.open(f"{EP}/puppets/{name}.png").convert("RGBA")
    a = np.array(im).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    a[..., 3] = np.where((g > 140) & (r < 110) & (b < 110), 0, 255)
    im = Image.fromarray(a.astype(np.uint8))
    bbox = im.getbbox()
    return im.crop(bbox), bbox, im.size

PUP = {}
for n in ["you_neutral", "you_shocked", "you_laugh", "sam_neutral",
          "harlow_neutral", "harlow_smile", "harlow_gamer", "mom_neutral"]:
    PUP[n] = load_puppet(n)

ANCHORS = json.load(open(f"{EP}/anchors.json")) if os.path.exists(f"{EP}/anchors.json") else {}
PUP_META = {}

def bg_image(key, night=False):
    path = f"{EP}/bg/bg_{key}.png"
    im = Image.open(path).convert("RGB")
    zw, zh = int(W * 1.08), int(H * 1.08)
    im = im.resize((zw, zh), Image.LANCZOS)
    if night:
        a = np.array(im).astype(np.float32)
        a[..., 0] *= 0.42; a[..., 1] *= 0.48; a[..., 2] *= 0.75
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return im

BGS = {}
def get_bg(key, night=False):
    k = (key, night)
    if k not in BGS: BGS[k] = bg_image(key, night)
    return BGS[k]

# ---------------------------------------------------------------- plan
PLAN = {
 1: [("est","classroom_day",None,0,7.5,dict(night=True,zoom=(1.0,1.07))),
     ("talk","classroom_day","you_neutral",7.5,16.5,dict(x=0.50,night=True)),
     ("punch","classroom_day","you_shocked",16.5,21.5,dict(night=True,burst=TEAL)),
     ("talk","classroom_day","you_neutral",21.5,27.0,dict(x=0.50,night=True)),
     ("est","classroom_day",None,27.0,31.72,dict(night=True,zoom=(1.07,1.0)))],
 2: [("talk","classroom_day","you_neutral",0,7,dict(x=0.62)),
     ("est","classroom_day",None,7,12,dict(zoom=(1.0,1.06))),
     ("talk","classroom_day","harlow_neutral",12,22,dict(x=0.44)),
     ("talk","classroom_day","you_neutral",22,30,dict(x=0.62)),
     ("punch","classroom_day","you_laugh",30,35.5,dict(burst=AMBER)),
     ("talk","classroom_day","harlow_neutral",35.5,42.12,dict(x=0.44))],
 3: [("est","bedroom_night",None,0,7,dict(zoom=(1.0,1.07))),
     ("talk","bedroom_night","you_neutral",7,20,dict(x=0.55)),
     ("punch","bedroom_night","you_shocked",20,27,dict(burst=TEAL)),
     ("talk","bedroom_night","you_neutral",27,38,dict(x=0.55)),
     ("punch","bedroom_night","you_shocked",38,44,dict(burst=CORAL)),
     ("talk","bedroom_night","you_neutral",44,52,dict(x=0.55)),
     ("est","bedroom_night",None,52,59.44,dict(zoom=(1.07,1.0)))],
 4: [("duo","hallway",("you_neutral","sam_neutral"),0,12,dict(x=(0.34,0.67))),
     ("talk","hallway","sam_neutral",12,20,dict(x=0.50)),
     ("talk","hallway","you_neutral",20,28,dict(x=0.50)),
     ("punch","hallway","you_laugh",28,33,dict(burst=AMBER)),
     ("duo","hallway",("you_neutral","sam_neutral"),33,41.52,dict(x=(0.34,0.67)))],
 5: [("est","gaming_den",None,0,6,dict(zoom=(1.0,1.07))),
     ("talk","gaming_den","harlow_gamer",6,16,dict(x=0.50,shake=True)),
     ("est","classroom_day",None,16,21,dict(zoom=(1.0,1.05))),
     ("talk","classroom_day","you_neutral",21,29,dict(x=0.60)),
     ("punch","classroom_day","you_laugh",29,34,dict(burst=AMBER)),
     ("est","gaming_den",None,34,40.28,dict(zoom=(1.06,1.0)))],
 6: [("est","kitchen",None,0,6,dict(zoom=(1.0,1.06))),
     ("duo","kitchen",("you_neutral","mom_neutral"),6,16,dict(x=(0.34,0.67))),
     ("punch","kitchen","you_shocked",16,21,dict(burst=CORAL)),
     ("duo","kitchen",("you_neutral","mom_neutral"),21,30,dict(x=(0.34,0.67))),
     ("talk","kitchen","mom_neutral",30,34.5,dict(x=0.50)),
     ("punch","kitchen","you_laugh",34.5,37.72,dict(burst=AMBER))],
 7: [("talk","bedroom_night","you_neutral",0,10,dict(x=0.55)),
     ("est","bedroom_night",None,10,14,dict(zoom=(1.0,1.06))),
     ("talk","bedroom_night","you_neutral",14,26,dict(x=0.55)),
     ("punch","bedroom_night","you_shocked",26,34,dict(burst=TEAL)),
     ("talk","bedroom_night","you_neutral",34,41,dict(x=0.55)),
     ("est","bedroom_night",None,41,46.72,dict(zoom=(1.06,1.0)))],
 8: [("est","classroom_sunset",None,0,6,dict(zoom=(1.0,1.06))),
     ("duo","classroom_sunset",("harlow_neutral","you_neutral"),6,16,dict(x=(0.34,0.67))),
     ("talk","classroom_sunset","harlow_neutral",16,24,dict(x=0.44)),
     ("talk","classroom_sunset","you_neutral",24,31,dict(x=0.62)),
     ("talk","classroom_sunset","harlow_neutral",31,36,dict(x=0.44)),
     ("punch","classroom_sunset","harlow_smile",36,40.04,dict(burst=AMBER))],
 9: [("est","warm_room",None,0,5,dict(zoom=(1.0,1.06))),
     ("talk","warm_room","harlow_smile",5,17,dict(x=0.50)),
     ("talk","warm_room","you_neutral",17,24,dict(x=0.60)),
     ("talk","warm_room","harlow_smile",24,32,dict(x=0.50)),
     ("talk","warm_room","you_neutral",32,39.96,dict(x=0.60))],
 10:[("est","classroom_day",None,0,5,dict(zoom=(1.0,1.05))),
     ("duo","classroom_day",("harlow_neutral","you_neutral"),5,16,dict(x=(0.34,0.67))),
     ("talk","classroom_day","harlow_neutral",16,24,dict(x=0.44)),
     ("talk","classroom_day","you_neutral",24,32,dict(x=0.62)),
     ("punch","classroom_day","you_laugh",32,37,dict(burst=AMBER)),
     ("talk","classroom_day","you_neutral",37,41.88,dict(x=0.62))],
 11:[("est","hallway",None,0,4,dict(zoom=(1.0,1.05))),
     ("talk","hallway","you_neutral",4,13,dict(x=0.50)),
     ("punch","hallway","you_shocked",13,21,dict(burst=CORAL)),
     ("talk","hallway","you_neutral",21,31,dict(x=0.50)),
     ("talk","hallway","you_neutral",31,40,dict(x=0.50)),
     ("est","hallway",None,40,47.92,dict(zoom=(1.05,1.0)))],
 12:[("est","gaming_den",None,0,5,dict(zoom=(1.0,1.06))),
     ("talk","gaming_den","you_neutral",5,14,dict(x=0.55)),
     ("talk","gaming_den","harlow_gamer",14,21,dict(x=0.45,shake=True)),
     ("talk","bedroom_night","you_neutral",21,29,dict(x=0.50)),
     ("talk","bedroom_night","you_neutral",29,38,dict(x=0.50)),
     ("est","bedroom_night",None,38,43.76,dict(zoom=(1.0,1.05)))],
}

NARRATION = {
1: "There is one teacher at your school who has never laughed. Not once. Not at the senior prank. Not when the substitute fell asleep standing up. Not even at his own birthday, when the class sang to him and he just... turned off the lights. Everyone has a theory about him. And in four days, you are going to find out the truth. Because at one forty-seven in the morning, while you are supposed to be studying for his exam, you hear his voice. In your headphones.",
2: "His name is Mr. Harlow. He teaches history: dates, dead people, and disappointment. He returns tests face down, like a card dealer who knows you're about to lose. One raised eyebrow from him can cancel your weekend. And his catchphrase, say it with me, is: I'm not angry. I'm disappointed. The seniors ran a poll once: Does Mr. Harlow smile? Yes. No. He's a hologram. Ninety-four percent said hologram. The other six percent were clearly hallucinating. You have never seen the man smile. Not once. Until tonight.",
3: "Tomorrow is his exam. His. So naturally, you are studying. By which I mean you are on your fourth match of ranked, telling yourself that hand-eye coordination is basically history. Your teammate is a stranger with a deep, familiar voice, the kind of voice that says disappointed like a verb. He snaps at you over the mic: if you camp that corner one more time, I'm writing it up as academic misconduct. You freeze. That cadence. That exact cadence. You click his profile. Harlow Rage. Level nine hundred. Forty-one thousand followers. Avatar: a cartoon wolf in sunglasses. Even his wolf is judging you. Your stomach drops through the floor. It's him. It's your teacher.",
4: "You tell Sam. You tell him the way you'd tell someone the building is on fire. He doesn't believe you. Obviously. Mr. Harlow, the man who once gave a kid detention for sighing too loudly, is a gamer. A streamer. With a wolf avatar. So you do the only thing you can. You play him a clip. Just three seconds of audio from last night's stream. Sam's face goes through the five stages of grief in order, then settles on awe. That's his disappointed cadence. He's heard it since sixth period. From now on, you are not students. You are researchers.",
5: "And research it is. Harlow Rage is actually good. He roasts grown adults in chess. He rages at twelve-year-olds in shooters. His chat spams GG, professor, every time he lands a headshot. The man who can't smile in class will scream DISAPPOINTING at his own teammate for missing a throw. And then you notice the crossover. Your last test came back at three fifty-eight in the morning. The same minute he was live. You weren't graded by a teacher that night. You were graded by a man with forty-one thousand followers and zero chill. That C minus suddenly makes a lot of sense.",
6: "You try to stop watching. You really do. But he's just so watchable. So at breakfast, face down in your cereal, you're reviewing last night's clips when your phone lights up across the table. Harlow Rage is live. Your mom reads it over your shoulder. Who's Harlow Rage? You look up. Your tutor, you say, a tutor you have never had, in a subject you are currently failing. She nods, totally convinced. You swipe the phone away so fast you fling your spoon into your own juice. Smooth. Nothing suspicious about that.",
7: "The near misses keep stacking. You almost say nice clutch when he clutches a one-versus-three in class. You almost call him professor in the hallway. But the real one lands on a Thursday night. You're duo-queuing, yes, you've been silently duo-queuing with your teacher for two weeks, it's the most confusing joy of your life, when he pauses. Your name in the lobby. Your voice in his ear. He says: wait. Do you sit in the back right of fifth period? You don't move. You don't breathe. And the stream just keeps playing for forty-one thousand people who have no idea their favorite wolf just found out.",
8: "Next day, last period, he keeps you after class. The door clicks shut. He sits on the edge of his own desk, which no student has ever been allowed to touch, and rubs his face like a man removing a mask. How much have you watched? You tell him the truth. All of it. He nods slowly. Then he asks the question he's clearly been rehearsing: does anyone else know? You say no. Just you. And for the first time in four years, he almost smiles. Then he tells you why.",
9: "My daughter thinks Harlow Rage is a professional gamer uncle, he says. She draws him fan art. If the school finds out, if one parent complains, that disappears. And that kid will think her dad is boring. He looks at you. I laugh every night. You just never see it. The dark circles? Not from grading. From ranked. You sit there realizing the scariest man in school has been up at two in the morning, screaming at strangers, trying to hit diamond before his daughter's next drawing session. It is, without question, the most human thing you have ever heard.",
10: "So you make a deal. You keep the secret. He makes sure you pass his exam. And honestly? It's the best tutoring arrangement in the history of education. He quizzes you with game logic: calculate this slope before I hit this headshot, and you pass. You explain the French Revolution while he's respawning. He cracks one joke about the revolution not being respawned, and you laugh for six minutes straight, because it's the first joke that man has ever made in a classroom. Your grade climbs. Your K/D climbs. For the first time in your life, you look forward to Friday. Both of you, apparently, because his stream schedule mysteriously moves to... weekends only.",
11: "Then it almost falls apart. A thirty-second clip of Harlow Rage rages at a chess move, and it goes semi-viral. And the comments under it start with: why does this guy sound like... Your school group chat detonates. Four hundred students playing detective. Someone posts the senior-year poll. Someone else posts a voice comparison captioned: this is just Mr. Harlow after two Red Bulls. You're watching a train wreck in slow motion, so you do the only thing a good duo partner does. You message him: they're getting close. One dot. Two dots. Then three words back: I know. Thank you. And suddenly keeping a secret doesn't feel like lying anymore. It feels like loyalty.",
12: "The exam comes. You pass. Not with some miracle A, he doesn't believe in those, but with a real, honest B plus, earned partly by studying and partly by hitting headshots between chapters. Months later, this is your life now: you are ranked, your history teacher is carrying your team, and he just raged at a stranger so hard his voice cracked. He catches you laughing. Don't tell anyone, he says. Your secret's safe, you tell him. Mostly. So, the question. If you found out your teacher had a secret life, would you have kept it? Or would you have leaked it for clout? Tell me in the comments. And if you want more stories where you're the main character, subscribe. I'll see you in the next one.",
}

TITLE_LINES = ["WHAT IF YOU FOUND OUT", "YOUR TEACHER'S", "SECRET LIFE?"]

# ---------------------------------------------------------------- captions
def split_captions(text, dur, max_chars=48):
    words = text.split()
    chunks, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 > max_chars and cur:
            chunks.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur: chunks.append(cur)
    total_c = sum(len(c) for c in chunks)
    out, t = [], 0.0
    for c in chunks:
        d = dur * len(c) / total_c
        out.append((t, t + d, c)); t += d
    return out

CAPS = {}
for i, sc in enumerate(SCENES, 1):
    CAPS[i] = split_captions(NARRATION[i], sc["dur"])

# ---------------------------------------------------------------- audio
def read_wav_mono(path, target_sr=44100):
    with wave.open(path) as w:
        sr = w.getframerate(); n = w.getnframes()
        raw = w.readframes(n)
        a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2: a = a.reshape(-1, 2).mean(axis=1)
    if sr != target_sr:
        n_out = int(len(a) * target_sr / sr)
        a = np.interp(np.arange(n_out) * sr / target_sr, np.arange(len(a)), a).astype(np.float32)
        sr = target_sr
    return a, sr

DIALOGUE_PLAN = json.load(open(f"{EP}/dialogue_v3.json"))["cues"]
DIALOGUE_AUDIO = {}
DIALOGUE_CUES = []

def prepare_dialogue_cues():
    """Place character inserts against the text anchors in each existing VO take."""
    global DIALOGUE_CUES
    if DIALOGUE_CUES:
        return DIALOGUE_CUES
    sr = 44100
    by_id = {}
    for spec in DIALOGUE_PLAN:
        path = f"{EP}/vo/v3/{spec['file']}"
        audio, _ = read_wav_mono(path, sr)
        DIALOGUE_AUDIO[spec["file"]] = audio
        scene = SCENES[spec["scene"] - 1]
        narration = NARRATION[spec["scene"]].lower()
        anchor = spec.get("anchor", "").lower()
        pos = narration.find(anchor) if anchor else -1
        if "after" in spec:
            prev = by_id[spec["after"]]
            local_t0 = prev["local_t1"] + float(spec.get("gap", 0.15))
        else:
            if pos < 0:
                raise ValueError(f"Dialogue anchor not found: {spec['id']}: {anchor}")
            local_t0 = scene["dur"] * pos / max(1, len(narration))
        local_t1 = local_t0 + len(audio) / sr
        mute_t1 = local_t1
        if spec.get("mute_until_anchor"):
            anchor_end = spec["mute_until_anchor"].lower()
            end_pos = narration.find(anchor_end, pos + len(anchor))
            if end_pos < 0:
                raise ValueError(f"Mute-end anchor not found: {spec['id']}: {anchor_end}")
            mute_t1 = max(local_t1, scene["dur"] * (end_pos + len(anchor_end)) / max(1, len(narration)))
        cue = dict(spec, local_t0=local_t0, local_t1=local_t1,
                   mute_local_t1=mute_t1, audio=audio)
        DIALOGUE_CUES.append(cue)
        by_id[spec["id"]] = cue
    DIALOGUE_CUES.sort(key=lambda x: (x["scene"], x["local_t0"]))
    return DIALOGUE_CUES

def dialogue_at(scene, t_rel):
    for cue in prepare_dialogue_cues():
        if cue["scene"] == scene and cue["local_t0"] <= t_rel < cue["local_t1"]:
            return cue
    return None

def narration_muted_at(scene, t_rel):
    return any(cue["scene"] == scene and cue["local_t0"] <= t_rel < cue["mute_local_t1"]
               for cue in prepare_dialogue_cues())

def draw_caption_safe(frame, text):
    d = ImageDraw.Draw(frame)
    font_obj = F_CAP if len(text) < 62 else font(40)
    max_w = W - 160
    words = text.split(); lines = []; cur = ""
    for word in words:
        candidate = (cur + " " + word).strip()
        if cur and d.textbbox((0, 0), candidate, font=font_obj)[2] > max_w:
            lines.append(cur); cur = word
        else:
            cur = candidate
    if cur: lines.append(cur)
    if len(lines) > 2:
        font_obj = font(34); max_w = W - 100; lines=[]; cur=""
        for word in words:
            candidate=(cur+" "+word).strip()
            if cur and d.textbbox((0,0),candidate,font=font_obj)[2] > max_w:
                lines.append(cur); cur=word
            else: cur=candidate
        if cur: lines.append(cur)
    y0 = H - 112 - (len(lines)-1)*50
    for i,line in enumerate(lines):
        box=d.textbbox((0,0),line,font=font_obj,stroke_width=3)
        x=(W-(box[2]-box[0]))//2
        d.text((x,y0+i*50),line,font=font_obj,fill=CREAM,stroke_width=3,stroke_fill=INK)

def build_audio():
    sr = 44100
    N = int(DUR_TOTAL * sr)
    mix = np.zeros(N)
    vo_env = np.zeros(N)
    for i, sc in enumerate(SCENES, 1):
        # S4 is replaced by the approved multi-speaker pilot below.
        if i == 4:
            continue
        a, vsr = read_wav_mono(f"{EP}/vo/scene{i:02d}.wav")
        s = int(sc["t0"] * sr); e = min(N, s + len(a))
        mix[s:e] += a[:e - s] * 1.0
        vo_env[s:e] = np.maximum(vo_env[s:e], np.abs(a[:e - s]))

    # Drop the finished pilot's complete mix into the rebuilt episode timeline.
    import pilot as pilot_module
    pilot_vo, pilot_cues, pilot_total = pilot_module.assemble()
    pilot_module.TOTAL[0] = pilot_total
    pilot_module.PLAN_CUES = {c["file"]: c for c in pilot_cues}
    pilot_mix = pilot_module.pilot_audio(pilot_vo, pilot_total).astype(np.float32) / 32767.0
    s4 = int(SCENES[3]["t0"] * sr); e4 = min(N, s4 + len(pilot_mix))
    mix[s4:e4] += pilot_mix[:e4-s4]
    vo_env[s4:e4] = np.maximum(vo_env[s4:e4], np.abs(pilot_vo[:e4-s4] / 32767.0))

    # Replace quoted phrases with the cast's lines, muting exactly the matching
    # narrator span (including an explicit end-anchor where a generated take is short).
    for cue in prepare_dialogue_cues():
        scene_start = SCENES[cue["scene"] - 1]["t0"]
        s = int((scene_start + cue["local_t0"]) * sr)
        mute_end = int((scene_start + cue["mute_local_t1"]) * sr)
        clip = cue["audio"]
        e = min(N, mute_end)
        if s < N and e > s:
            n = e - s
            ramp = min(int(0.045 * sr), n // 3)
            gain = np.ones(n, dtype=np.float32)
            gain[:ramp] = np.linspace(1, 0, ramp, endpoint=False)
            gain[ramp:n-ramp] = 0.0
            gain[n-ramp:] = np.linspace(0, 1, ramp, endpoint=False)
            mix[s:e] *= gain
            ce = min(N, s + len(clip))
            mix[s:ce] += clip[:ce-s] * 0.94
            vo_env[s:ce] = np.maximum(vo_env[s:ce], np.abs(clip[:ce-s]))
        print(f"  dialogue {cue['id']:16s} {cue['local_t0']:5.2f}-{cue['local_t1']:5.2f}s mute→{cue['mute_local_t1']:5.2f}")
    act = (vo_env > 0.01).astype(np.float32)
    k = int(0.02 * sr)
    act = np.convolve(act, np.ones(k) / k, mode="same")
    k2 = int(0.12 * sr)
    act = np.convolve(act, np.ones(k2) / k2, mode="same")
    act = np.clip(act * 1.6, 0, 1)
    mus, msr = read_wav_mono(f"{EP}/audio/music.wav")
    m = np.zeros(N); m[:min(N, len(mus))] = mus[:N]
    # S4 already carries its own ducked bed and three authored comedy stingers.
    m[s4:e4] = 0.0
    mix += m * (0.34 - 0.21 * act)
    cues = []
    for sc in SCENES: cues.append((sc["t0"], "whoosh", 0.42))
    cues += [
        (30.9, "riser", 0.5),  (33.6, "ding", 0.55),
        (SCENES[1]["t0"] + 9, "pop", 0.55),
        (SCENES[1]["t0"] + 30.5, "sparkle", 0.4),
        (SCENES[2]["t0"] + 20.5, "ding", 0.6),
        (SCENES[2]["t0"] + 38, "thud", 0.6),
        (SCENES[4]["t0"] + 26.5, "thud", 0.55),
        (SCENES[5]["t0"] + 15.5, "record_stop", 0.6),
        (SCENES[5]["t0"] + 34.5, "pop", 0.5),
        (SCENES[6]["t0"] + 25.5, "riser", 0.5),
        (SCENES[6]["t0"] + 34, "ding", 0.5),
        (SCENES[8]["t0"] + 2, "sparkle", 0.45),
        (SCENES[9]["t0"] + 31.5, "sparkle", 0.45),
        (SCENES[10]["t0"] + 12.5, "riser", 0.5),
        (SCENES[11]["t0"] + 28.5, "ding", 0.5),
    ]
    for t, name, g in cues:
        a, ssr = read_wav_mono(f"{EP}/sfx/{name}.wav")
        s = int(t * sr); e = min(N, s + len(a))
        if s < N: mix[s:e] += a[:e - s] * g
    mix = np.tanh(mix * 1.15)
    mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.89
    out = f"{EP}/audio/mix.wav"
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print("audio mix written", round(len(mix) / sr, 1), "s")
    return out

# ---------------------------------------------------------------- drawing
def blink_times(seed, dur):
    rng = np.random.default_rng(seed)
    t = 0.4 + rng.random() * 1.2
    out = []
    while t < dur:
        out.append(t); t += 1.6 + rng.random() * 1.9
    return out

def mouth_env_for_scene(idx):
    a, sr = read_wav_mono(f"{EP}/vo/scene{idx:02d}.wav")
    win = int(0.03 * sr); n = len(a) // win
    rms = np.array([np.sqrt(np.mean(a[i*win:(i+1)*win]**2)) + 1e-6 for i in range(n)])
    rms = rms / (np.percentile(rms, 95) + 1e-9)
    sm = np.clip(rms, 0, 1)
    for i in range(1, len(sm)):
        sm[i] = 0.55*sm[i] + 0.45*sm[i-1] if sm[i] > sm[i-1] else 0.30*sm[i] + 0.70*sm[i-1]
    return sm

MOUTH_ENV = {i: mouth_env_for_scene(i) for i in range(1, 13)}

def mouth_open(idx, t_rel):
    env = MOUTH_ENV[idx]
    i = int(t_rel / 0.03)
    if i < 0 or i >= len(env): return 0.0
    v = env[i]
    return 0.0 if v < 0.10 else min(1.0, (v - 0.10) * 1.8)

def puppet_meta(name):
    if name not in PUP_META:
        im, bbox, osize = PUP[name]
        anc = ANCHORS.get(name, {})
        PUP_META[name] = (im, {"ox": bbox[0], "oy": bbox[1], "osize": osize}, anc)
    return PUP_META[name]

def place_puppet(frame, name, cx_frac, bottom_frac, target_h, idx, t_rel,
                 flap=True, blink=True, seed=0, shake=False, tilt=0.0):
    im, meta, anc = puppet_meta(name)
    ox, oy, (ow, oh) = meta["ox"], meta["oy"], meta["osize"]
    sc = target_h / im.height
    w, h = int(im.width * sc), int(im.height * sc)
    img = im.resize((w, h), Image.LANCZOS)
    def A(fx, fy): return ((fx*ow - ox) * sc, (fy*oh - oy) * sc)
    dy = int(5 * math.sin(2*math.pi*1.1*t_rel + seed))
    dx = int(4 * math.sin(2*math.pi*0.7*t_rel + 1.3 + seed))
    if shake:
        dx += int(6 * math.sin(2*math.pi*13*t_rel))
        dy += int(3 * math.sin(2*math.pi*17*t_rel))
    layer = img.copy()
    d = ImageDraw.Draw(layer)
    if flap and "mouth" in anc:
        mo = mouth_open(idx, t_rel)
        if mo > 0.12:
            mc = A(*anc["mouth"])
            bx0, by0, bx1, by1 = anc["mouth_box"]
            x0, y0 = A(bx0, by0); x1, y1 = A(bx1, by1)
            skin = anc.get("skin", (244, 205, 168))
            d.rectangle([x0, y0, x1, y1], fill=tuple(skin) + (255,))
            mw = (x1 - x0) * 0.62
            mh = (y1 - y0) * 0.15 + max(mo, 0.25) * (y1 - y0) * 0.75
            d.ellipse([mc[0]-mw/2, mc[1]-mh/2, mc[0]+mw/2, mc[1]+mh/2], fill=INK + (255,))
            if mo > 0.35:
                th = mh * 0.30
                d.rounded_rectangle([mc[0]-mw/2+3, mc[1]-mh/2, mc[0]+mw/2-3, mc[1]-mh/2+th],
                                    radius=5, fill=CREAM + (255,))
    if blink and "eyes" in anc and "eye_box" in anc:
        globals().setdefault("BLINK_CACHE", {})
        key = (name, seed)
        if key not in BLINK_CACHE:
            BLINK_CACHE[key] = blink_times(seed + sum(ord(c) for c in name), 600)
        bt = BLINK_CACHE[key]
        blink_on = any(abs(t_rel - b) < 0.07 for b in bt)
        if blink_on:
            ew, eh = anc["eye_box"]
            skin = anc.get("skin", (244, 205, 168))
            for ex, fy in anc["eyes"]:
                cx, cy = A(ex, fy)
                box = [cx - ew*ow*sc/2, cy - eh*oh*sc/2, cx + ew*ow*sc/2, cy + eh*oh*sc/2]
                d.rectangle(box, fill=tuple(skin) + (255,))
                d.arc(box, 180, 360, fill=INK + (255,), width=max(4, int(sc*7)))
    if tilt:
        layer = layer.rotate(tilt, expand=True, resample=Image.BICUBIC)
        w, h = layer.size
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(layer.split()[3].point(lambda v: int(v * 0.32)))
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    px = int(W * cx_frac - w/2) + dx
    py = int(H * bottom_frac - h) + dy
    frame.alpha_composite(sh, (px + 14, py + 18))
    frame.alpha_composite(layer, (px, py))

BURST_CACHE = {}
def get_burst(color):
    key = tuple(color)
    if key not in BURST_CACHE:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        cx, cy = W/2, H/2
        for i in range(24):
            a0 = i * 15 * math.pi / 180
            a1 = a0 + 7 * math.pi / 180
            r = 1600
            pts = [(cx, cy),
                   (cx + r*math.cos(a0), cy + r*math.sin(a0)),
                   (cx + r*math.cos(a1), cy + r*math.sin(a1))]
            d.polygon(pts, fill=color + (70,))
        BURST_CACHE[key] = img
    return BURST_CACHE[key]

VIG = None
def vignette():
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1.0 - 0.32*np.clip(((xx-W/2)/(W/2))**2 + ((yy-H/2)/(H/2))**2 - 0.35, 0, 1)
        VIG = v[..., None].astype(np.float32)
    return VIG

def draw_caption(frame, text):
    d = ImageDraw.Draw(frame)
    bbox = d.textbbox((0, 0), text, font=F_CAP)
    tw = bbox[2] - bbox[0]
    x = (W - tw) // 2; y = H - 110
    for ox in (-3, 0, 3):
        for oy in (-3, 0, 3):
            d.text((x+ox, y+oy), text, font=F_CAP, fill=INK + (255,))
    d.text((x, y), text, font=F_CAP, fill=CREAM + (255,))

def title_card(t_rel):
    img = Image.new("RGBA", (W, H), NAVY + (255,))
    d = ImageDraw.Draw(img)
    k = min(1.0, t_rel / 0.35)
    k = 1 + 0.06 * math.sin(k * math.pi)
    y = H//2 - 170
    for line in TITLE_LINES:
        bbox = d.textbbox((0, 0), line, font=F_TITLE)
        tw = (bbox[2]-bbox[0]) * k
        x = (W - tw) // 2
        d.text((x, y), line, font=F_TITLE, fill=CREAM + (255,), stroke_width=8, stroke_fill=INK + (255,))
        y += 120
    wp = int(min(1.0, t_rel / 0.5) * 700)
    d.rectangle([W//2 - wp//2, y + 8, W//2 + wp//2, y + 22], fill=CORAL + (255,))
    return img

def end_card(t_rel):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    alpha = int(min(1.0, t_rel / 1.2) * 170)
    img.paste(Image.new("RGBA", (W, H), INK + (alpha,)), (0, 0))
    bx, by, bw, bh = W - 660, 250, 560, 315
    d.rounded_rectangle([bx, by, bx+bw, by+bh], radius=24, outline=CREAM + (255,), width=6)
    d.text((bx + bw//2, by + bh//2), "NEXT STORY", font=font(40), fill=CREAM + (200,),
           anchor="mm", stroke_width=4, stroke_fill=INK + (255,))
    cx, cy, r = W - 350, by + bh + 170, 95
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=CORAL + (255,))
    d.text((cx, cy), "SUBSCRIBE", font=font(30), fill=CREAM + (255,), anchor="mm",
           stroke_width=3, stroke_fill=INK + (255,))
    d.text((bx + bw//2, 160), "YOU HAD TO BE THERE", font=font(48), fill=AMBER + (255,),
           anchor="mm", stroke_width=5, stroke_fill=INK + (255,))
    return img

# ---------------------------------------------------------------- shots
def shot_at(si, t_rel):
    for shot in PLAN[si]:
        if shot[3] <= t_rel < shot[4]: return shot
    return PLAN[si][-1]

def render_frame(abs_t):
    si = 1
    for i, sc in enumerate(SCENES, 1):
        if sc["t0"] <= abs_t < sc["t1"]: si = i; break
        if abs_t >= sc["t1"]: si = i
    sc = SCENES[si-1]
    t_rel = abs_t - sc["t0"]
    shot = shot_at(si, min(t_rel, sc["dur"] - 0.001))
    typ, bgk, pup, s0, s1, opt = shot
    st = (t_rel - s0) / max(0.001, (s1 - s0))
    night = opt.get("night", False)

    if 31.72 <= abs_t < 34.12:
        return title_card(abs_t - 31.72).convert("RGB")

    bg = get_bg(bgk, night)
    z0, z1 = opt.get("zoom", (1.005, 1.035))
    z = z0 + (z1 - z0) * st
    zw, zh = int(W * 1.08 * z), int(H * 1.08 * z)
    b = bg.resize((zw, zh), Image.LANCZOS)
    ox = (zw - W)//2 + int(18 * math.sin(st * math.pi))
    oy = (zh - H)//2
    frame = b.crop((ox, oy, ox+W, oy+H)).convert("RGBA")

    if typ == "est":
        pass
    elif typ == "talk":
        ph = 980 if opt.get("close", False) else 940
        place_puppet(frame, pup, opt.get("x", 0.5), 1.06, ph, si, t_rel,
                     seed=abs(hash(pup)) % 10, shake=opt.get("shake", False))
    elif typ == "duo":
        p1, p2 = pup
        place_puppet(frame, p1, opt["x"][0], 1.07, 860, si, t_rel, seed=3)
        place_puppet(frame, p2, opt["x"][1], 1.07, 860, si, t_rel, seed=7)
    elif typ == "punch":
        burst = opt.get("burst", CORAL)
        frame.alpha_composite(get_burst(burst))
        place_puppet(frame, pup, 0.5, 1.18, 1350, si, t_rel, flap=False, blink=False,
                     seed=5, tilt=math.sin(t_rel*9)*1.2)

    end_start = SCENES[-1]["t0"] + 37.98
    if not (31.72 <= abs_t < 34.12) and abs_t < end_start:
        for c0, c1, txt in CAPS[si]:
            if c0 <= t_rel < c1:
                draw_caption(frame, txt); break

    if abs_t >= end_start:
        frame.alpha_composite(end_card(abs_t - end_start))

    for ti in (SCENES[2]["t0"], SCENES[8]["t0"]):
        if ti <= abs_t < ti + 0.12:
            a = int(200 * (1 - (abs_t - ti) / 0.12))
            frame.alpha_composite(Image.new("RGBA", (W, H), CREAM + (a,)))

    out = np.asarray(frame.convert("RGB")).astype(np.float32) * vignette()
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

# ---------------------------------------------------------------- main
def main():
    audio = build_audio()
    n_frames = int(DUR_TOTAL * FPS)
    if PREVIEW: n_frames = int(PREVIEW * FPS)
    cmd = [FF, "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", audio,
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
           f"{EP}/output/ep01_final.mp4" if not PREVIEW else f"{EP}/output/preview.mp4"]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    import time
    t_start = time.time()
    for f in range(n_frames):
        t = f / FPS
        frame = render_frame(t)
        if frame.mode != "RGB" or frame.size != (W, H):
            frame = frame.convert("RGB").resize((W, H))
        proc.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
        if f % 300 == 0:
            el = time.time() - t_start
            fps_r = f / max(el, 0.001)
            eta = (n_frames - f) / max(fps_r, 0.01)
            print(f"frame {f}/{n_frames}  t={t:.1f}s  {fps_r:.1f} fps  eta {eta/60:.1f} min", flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode()
    rc = proc.wait()
    print("ffmpeg rc:", rc, err[-400:] if rc else "OK")
    print("output:", f"{EP}/output/ep01_final.mp4" if not PREVIEW else f"{EP}/output/preview.mp4")

if __name__ == "__main__":
    main()
