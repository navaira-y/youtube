"""
film.py — EP01 full production on the rigged-animation pipeline.

Renders "What If You Found Out Your Teacher's SECRET Life?" (8:59) with
fully rigged characters: keyframed acting + IK + lip-sync + camera direction
+ frame-by-frame props/effects. Audio, captions, title & end cards come from
the proven director.py module.

Run from repo root:  python3 long-form-channel/05-production/tools/film.py [--preview N]
"""
import sys, os, math, random, copy, subprocess, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import anim
from anim import (Track, merge_pose, draw_character, make_world, camera_crop,
                  Particles, LipSync, speed_lines, W, H, SS, OUT, CREAM,
                  lerp, clamp, ease_out, circle, ell, poly, line)
import director as D

BGDIR = os.path.join(D.EP, "bg_flat")
GROUND = 1020.0

# ---------------------------------------------------------------- helpers

def dm(a, b):
    out = copy.deepcopy(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = dm(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out

def build(base, beats):
    cur = copy.deepcopy(base)
    keys = [(0.0, copy.deepcopy(cur), "lin")]
    for t, patch, e in beats:
        cur = dm(cur, patch)
        keys.append((float(t), copy.deepcopy(cur), e))
    return Track(keys)

def blks(seed, dur, skip=()):
    r = random.Random(seed)
    out, t = [], 0.7 + r.random()
    while t < dur:
        if not any(a <= t < b for a, b in skip):
            out.append(t)
        t += 1.9 + r.random() * 2.3
    return out

def sit(x, ground, facing=1):
    """Seated pose: feet planted forward, hands resting on desk height."""
    fy = ground
    return merge_pose(
        root=(x, ground - 88), facing=facing, spine=5,
        footL=(x + 58 * facing - 9 * facing, fy),
        footR=(x + 58 * facing + 11 * facing, fy),
        handL=(x + 118 * facing, ground - 96),
        handR=(x + 150 * facing, ground - 92),
        armL=dict(sh=26, el=48), armR=dict(sh=30, el=44))

def stand(x, ground, facing=1, **kw):
    p = merge_pose(root=(x, ground - anim.FEET_Y), facing=facing)
    return dm(p, kw) if kw else p

# ---------------------------------------------------------------- props

def p_desk(d, x, ground, w=300, top=932, col=(214, 168, 112)):
    x0, x1 = x - w / 2, x + w / 2
    for lx in (x0 + 16, x1 - 16):
        d.rectangle([(lx - 8) * SS, (top + 8) * SS, (lx + 8) * SS, (ground + 4) * SS],
                    fill=(70, 78, 96), outline=OUT, width=int(4 * SS))
    d.rounded_rectangle([x0 * SS, top * SS, x1 * SS, (top + 26) * SS],
                        radius=8 * SS, fill=col, outline=OUT, width=int(5 * SS))
    d.rounded_rectangle([(x0 + 20) * SS, (top + 34) * SS, (x1 - 20) * SS, (top + 52) * SS],
                        radius=6 * SS, fill=(150, 158, 172), outline=OUT, width=int(4 * SS))

def p_table(d, x0, x1, ground, top=938, col=(226, 176, 118)):
    for lx in (x0 + 26, x1 - 26):
        d.rectangle([(lx - 11) * SS, (top + 10) * SS, (lx + 11) * SS, (ground + 6) * SS],
                    fill=(146, 104, 66), outline=OUT, width=int(5 * SS))
    d.rounded_rectangle([x0 * SS, top * SS, x1 * SS, (top + 28) * SS],
                        radius=10 * SS, fill=col, outline=OUT, width=int(6 * SS))

def p_wolf(d, cx, cy, r, open_=0.4, rage=False):
    """Harlow's wolf avatar (used on screens)."""
    fur = (148, 158, 176)
    if rage:
        ell(d, cx, cy, r * 1.5, r * 1.5, (96, 34, 40), ow=6)
    # ears
    poly(d, [(cx - r * 0.85, cy - r * 0.35), (cx - r * 1.0, cy - r * 1.35),
             (cx - r * 0.25, cy - r * 0.8)], fur, ow=5)
    poly(d, [(cx + r * 0.85, cy - r * 0.35), (cx + r * 1.0, cy - r * 1.35),
             (cx + r * 0.25, cy - r * 0.8)], fur, ow=5)
    circle(d, (cx, cy), r, fur, ow=6)
    # snout
    ell(d, cx, cy + r * 0.42, r * 0.55, r * 0.38, (208, 214, 224), ow=4)
    # sunglasses
    d.rounded_rectangle([(cx - r * 0.85) * SS, (cy - r * 0.35) * SS,
                         (cx + r * 0.85) * SS, (cy + r * 0.08) * SS],
                        radius=int(r * 0.18 * SS), fill=(24, 26, 34),
                        outline=OUT, width=int(4 * SS))
    # mouth
    if open_ > 0.12:
        mh = max(4, open_ * r * 0.62)
        d.rounded_rectangle([(cx - r * 0.34) * SS, (cy + r * 0.5 - mh * 0.4) * SS,
                             (cx + r * 0.34) * SS, (cy + r * 0.5 + mh * 0.6) * SS],
                            radius=int(min(r * 0.2, mh * 0.5) * SS),
                            fill=(70, 26, 32), outline=OUT, width=int(4 * SS))
        if open_ > 0.55:
            d.rounded_rectangle([(cx - r * 0.26) * SS, (cy + r * 0.5 - mh * 0.34) * SS,
                                 (cx + r * 0.26) * SS, (cy + r * 0.5 + mh * 0.02) * SS],
                                radius=int(r * 0.08 * SS), fill=(255, 255, 255))
    else:
        line(d, (cx - r * 0.3, cy + r * 0.5), (cx + r * 0.3, cy + r * 0.5), OUT, 5)

def p_monitor(d, x, ground, w=420, h=250, wolf=0.0, chat_t=None, seed=1, hud=False):
    """Desk monitor; wolf = mouth open amount, chat_t enables popping bubbles."""
    top = ground - 118 - h
    # stand
    d.rectangle([(x - 16) * SS, (ground - 120) * SS, (x + 16) * SS, (ground - 96) * SS],
                fill=(40, 44, 56), outline=OUT, width=int(4 * SS))
    d.rounded_rectangle([(x - 60) * SS, (ground - 100) * SS, (x + 60) * SS, (ground - 88) * SS],
                        radius=6 * SS, fill=(40, 44, 56), outline=OUT, width=int(4 * SS))
    # screen
    d.rounded_rectangle([(x - w / 2) * SS, top * SS, (x + w / 2) * SS, (ground - 116) * SS],
                        radius=12 * SS, fill=(16, 18, 28), outline=OUT, width=int(6 * SS))
    # glow
    d.rounded_rectangle([(x - w / 2 + 10) * SS, (top + 10) * SS,
                         (x + w / 2 - 10) * SS, (ground - 126) * SS],
                        radius=8 * SS, fill=(28, 36, 58))
    if wolf > 0 or wolf == 0.0 and chat_t is None:
        p_wolf(d, x - w * 0.18, top + h * 0.46, h * 0.24, open_=wolf, rage=(wolf > 0.8))
    if chat_t is not None:
        # chat bubbles popping in
        r = random.Random(seed)
        for i in range(6):
            t_in = 0.5 + i * 1.1
            if chat_t >= t_in:
                a = clamp((chat_t - t_in) / 0.25, 0, 1)
                bx = x + w * 0.16 + (i % 2) * 30
                by = top + 26 + i * 34
                bw = (70 + r.randint(0, 50)) * a
                d.rounded_rectangle([bx * SS, (by - 10) * SS, (bx + bw) * SS, (by + 12) * SS],
                                    radius=8 * SS, fill=(70, 84, 120), outline=OUT, width=int(3 * SS))
                if bw > 30:
                    for li in range(2):
                        lx = bx + 8 + li * 34
                        if lx + 26 < bx + bw:
                            d.rounded_rectangle([lx * SS, (by - 2 + li * 7) * SS,
                                                 (lx + 24) * SS, (by + 2 + li * 7) * SS],
                                                radius=3 * SS, fill=(190, 200, 220))

def avatar_open(scene, t, default=0.0):
    cue = D.dialogue_at(scene, t)
    if cue and cue["speaker"] == "harlow":
        return dialogue_lip(cue["file"]).at(t - cue["local_t0"])[0]
    return default

def s3_monitor(d, t):
    default = max(0.0, min(1.0, (t - 10) / 8)) if t > 16 else 0.0
    p_monitor(d, 1560, 930, wolf=avatar_open(3, t, default))

def s5_monitor(d, t):
    default = clamp(0.35 + 0.65 * abs(math.sin(t * 2.6)), 0, 1) if t > 6 else 0.2
    p_monitor(d, 1430, 930, w=520, h=310, wolf=avatar_open(5, t, default),
              chat_t=max(0, t - 4), seed=9)

def s7_monitor(d, t):
    default = 0.0 if 27.0 < t < 35.5 else 0.5
    p_monitor(d, 1580, 930, w=440, h=270, wolf=avatar_open(7, t, default), chat_t=None)

def p_phone(d, x, y, ang=0, glow=False, lines=True, screen=None):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(lx, ly):
        return ((x + lx * ca - ly * sa) * SS, (y + lx * sa + ly * ca) * SS)
    pts = [P(-26, -48), P(26, -48), P(26, 48), P(-26, 48)]
    d.polygon(pts, fill=(30, 34, 44), outline=OUT, width=int(5 * SS))
    pts2 = [P(-20, -40), P(20, -40), P(20, 40), P(-20, 40)]
    d.polygon(pts2, fill=(120, 230, 200) if glow else (210, 220, 235))
    if screen == "fanart":
        p_wolf(d, x, y - 6, 17, open_=0.0)
        # crayon squiggles
        line(d, (x - 14, y + 26), (x - 2, y + 32), (255, 140, 90), 4)
        line(d, (x - 2, y + 32), (x + 12, y + 24), (120, 200, 140), 4)
    elif screen == "clip":
        # A recognisable live-stream player, not generic phone filler.
        d.ellipse([(x - 13) * SS, (y - 30) * SS, (x - 5) * SS, (y - 22) * SS],
                  fill=(238, 75, 82))
        d.polygon([((x - 2) * SS, (y - 34) * SS), ((x + 10) * SS, y * SS),
                   ((x - 2) * SS, (y + 34) * SS)], fill=(65, 115, 150))
        for i, height in enumerate((8, 18, 12, 25, 10)):
            bx = x - 14 + i * 7
            d.rounded_rectangle([(bx) * SS, (y + 24 - height / 2) * SS,
                                 (bx + 4) * SS, (y + 24 + height / 2) * SS],
                                radius=2 * SS, fill=(65, 115, 150))
    elif screen == "message":
        # Harlow's reply is a purposeful group-chat bubble, not placeholder UI.
        for i, width in enumerate((25, 32, 22)):
            yy = y - 25 + i * 20
            d.rounded_rectangle([(x - 15) * SS, (yy - 5) * SS,
                                 (x - 15 + width) * SS, (yy + 5) * SS],
                                radius=4 * SS, fill=(66, 128, 118) if i == 2 else (88, 102, 130))
            d.line([((x - 11) * SS, yy * SS), ((x - 3) * SS, yy * SS)],
                   fill=(235, 239, 244), width=2 * SS)
    elif lines:
        for i in range(4):
            ly = y - 26 + i * 15
            d.rounded_rectangle([(x - 13) * SS, ly * SS, (x + 13 - (i % 2) * 6) * SS, (ly + 6) * SS],
                                radius=3 * SS, fill=(60, 70, 90) if glow else (140, 150, 170))

def p_test(d, x, y, ang=-6, grade="C-"):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(lx, ly):
        return ((x + lx * ca - ly * sa) * SS, (y + lx * sa + ly * ca) * SS)
    d.polygon([P(-52, -66), P(52, -66), P(52, 66), P(-52, 66)],
              fill=(250, 246, 236), outline=OUT, width=int(5 * SS))
    for i in range(5):
        d.line([P(-34, -44 + i * 18), P(34, -44 + i * 18)],
               fill=(170, 178, 195), width=int(3 * SS))
    d.text(P(6, -46), grade, font=D.font(30), fill=(220, 60, 60), anchor="mm")

def p_bowl(d, x, y):
    ell(d, x, y, 46, 26, (240, 244, 250), ow=5)
    ell(d, x, y - 6, 40, 18, (226, 196, 140), ow=3)

def p_juice(d, x, y):
    d.rounded_rectangle([(x - 20) * SS, (y - 52) * SS, (x + 20) * SS, y * SS],
                        radius=6 * SS, fill=(255, 180, 70), outline=OUT, width=int(5 * SS))
    d.rounded_rectangle([(x - 14) * SS, (y - 46) * SS, (x + 14) * SS, (y - 8) * SS],
                        radius=4 * SS, fill=(255, 205, 110))

def p_spoon_fly(d, t, t0, x0, y0, x1, y1):
    u = clamp((t - t0) / 0.5, 0, 1.2)
    x = lerp(x0, x1, u); y = lerp(y0, y1, u) - 240 * u * (1 - u) * 2
    ang = u * 720
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    d.line([(x - 30 * ca) * SS, (y - 30 * sa) * SS, (x + 30 * ca) * SS, (y + 30 * sa) * SS],
           fill=(190, 196, 205), width=int(9 * SS))
    circle(d, (x + 34 * ca, y + 34 * sa), 13, (210, 216, 226), ow=4)

def p_sticker(d, x, y, t):
    glow = 0.55 + 0.45 * math.sin(t * 3.1)
    r = 34
    ell(d, x, y, r * 1.5, r * 1.5, (int(40 + 30 * glow), int(60 + 40 * glow), 30), ow=0)
    p_wolf(d, x, y, r, open_=0.0)

def p_hud(d, x, y, w, frac):
    d.rounded_rectangle([(x - w / 2) * SS, (y - 16) * SS, (x + w / 2) * SS, (y + 16) * SS],
                        radius=8 * SS, fill=(30, 34, 44), outline=OUT, width=int(5 * SS))
    fw = (w - 14) * clamp(frac, 0, 1)
    col = (90, 220, 130) if frac > 0.4 else (240, 90, 80)
    d.rounded_rectangle([(x - w / 2 + 7) * SS, (y - 9) * SS,
                         (x - w / 2 + 7 + fw) * SS, (y + 9) * SS],
                        radius=5 * SS, fill=col)

def p_crowd(d, t, seed=5, lean_in=0.0):
    """Four background students eavesdrop; their gaze and lean point at the secret."""
    r = random.Random(seed)
    for i in range(4):
        x = 340 + i * 540 + r.randint(-30, 30)
        direction = 1 if x < 1215 else -1
        lean = direction * 20 * clamp(lean_in, 0, 1) + math.sin(t * 1.4 + i) * 5
        hx = x + lean
        # Body stays planted while the neck/head crane toward the whisper.
        d.rounded_rectangle([(x - 50) * SS, 640 * SS, (x + 50) * SS, 1014 * SS],
                            radius=26 * SS, fill=(84, 96, 124), outline=OUT, width=int(5 * SS))
        line(d, (x, 640), (hx, 628), (40, 48, 66), 12)
        # head + cap
        d.ellipse([(hx - 42) * SS, 548 * SS, (hx + 42) * SS, 638 * SS],
                  fill=(233, 196, 158), outline=OUT, width=int(5 * SS))
        d.pieslice([(hx - 44) * SS, 540 * SS, (hx + 44) * SS, 632 * SS],
                   180, 360, fill=(52, 48, 46), outline=OUT, width=int(4 * SS))
        # tiny sideways eyes: the whisper has acquired an audience.
        eye_y = 594
        for ex in (hx - 15, hx + 7):
            d.ellipse([(ex - 5) * SS, (eye_y - 4) * SS, (ex + 5) * SS, (eye_y + 5) * SS],
                      fill=(248, 241, 224), outline=OUT, width=int(2 * SS))
            pupil = ex + direction * 2
            d.ellipse([(pupil - 2) * SS, (eye_y - 1) * SS,
                       (pupil + 2) * SS, (eye_y + 3) * SS], fill=OUT)
        d.arc([(hx - 9) * SS, 605 * SS, (hx + 9) * SS, 618 * SS],
              0, 180, fill=(105, 56, 52), width=int(3 * SS))

def p_chair(d, x, ground):
    d.rounded_rectangle([(x - 70) * SS, (ground - 210) * SS, (x + 70) * SS, (ground - 150) * SS],
                        radius=16 * SS, fill=(52, 58, 76), outline=OUT, width=int(6 * SS))
    d.rounded_rectangle([(x - 64) * SS, (ground - 158) * SS, (x + 64) * SS, (ground - 118) * SS],
                        radius=12 * SS, fill=(66, 74, 96), outline=OUT, width=int(6 * SS))
    d.rectangle([(x - 12) * SS, (ground - 120) * SS, (x + 12) * SS, (ground - 30) * SS],
                fill=(40, 44, 56), outline=OUT, width=int(4 * SS))
    d.rounded_rectangle([(x - 55) * SS, (ground - 34) * SS, (x + 55) * SS, (ground - 18) * SS],
                        radius=8 * SS, fill=(40, 44, 56), outline=OUT, width=int(4 * SS))

def p_clock(d, x, y):
    circle(d, (x, y), 46, (248, 240, 224), ow=5)
    for i in range(12):
        a=math.radians(i*30-90); r0=34; r1=41
        line(d,(x+r0*math.cos(a),y+r0*math.sin(a)),(x+r1*math.cos(a),y+r1*math.sin(a)),(52,58,74),3)
    # The story's exact 1:47 discovery time is a visual clue.
    # Clock angles are measured clockwise from twelve in screen coordinates.
    hour=math.radians((1 + 47/60) * 30 - 90)
    minute=math.radians(47 * 6 - 90)
    line(d,(x,y),(x+22*math.cos(hour),y+22*math.sin(hour)),(32,38,52),5)
    line(d,(x,y),(x+32*math.cos(minute),y+32*math.sin(minute)),(32,38,52),4)
    circle(d,(x,y),4,(32,38,52),ow=0)

def p_cupcake(d, x, y, flame=1.0):
    d.polygon([(x-30)*SS,(y+14)*SS,(x+30)*SS,(y+14)*SS,
               (x+23)*SS,(y+49)*SS,(x-23)*SS,(y+49)*SS],
              fill=(232,124,104),outline=OUT)
    d.ellipse([(x-32)*SS,(y-8)*SS,(x+32)*SS,(y+22)*SS],fill=(255,194,205),outline=OUT,width=4*SS)
    d.line([(x,y-8),(x,y-27)],fill=(236,226,206),width=4*SS)
    if flame>0:
        d.ellipse([(x-6)*SS,(y-42)*SS,(x+6)*SS,(y-23)*SS],fill=(255,194,75),outline=(64,46,38),width=2*SS)

def p_switch(d, x, y, off=False):
    d.rounded_rectangle([(x-22)*SS,(y-28)*SS,(x+22)*SS,(y+28)*SS],radius=7*SS,
                        fill=(230,222,204),outline=OUT,width=4*SS)
    yy=y+(8 if off else -8)
    line(d,(x,y+8),(x,yy),(48,54,70),5)
    circle(d,(x,yy),5,(63,191,168) if off else (255,194,75),ow=2)

def p_partyhat(d, x, y, wobble=0):
    x += wobble
    d.polygon([(x-42)*SS,(y+20)*SS,(x+42)*SS,(y+20)*SS,(x+5)*SS,(y-58)*SS],
              fill=(255,107,94),outline=OUT,width=4*SS)
    circle(d,(x+5,y-58),7,(255,194,75),ow=3)
    for ox,oy,col in [(-20,-5,(63,191,168)),(4,-25,(255,194,75)),(20,8,(247,239,226))]:
        circle(d,(x+ox,y+oy),5,col,ow=2)

def p_paperplane(d, x, y):
    pts=[(x-28,y-5),(x+34,y-15),(x+5,y+3),(x+25,y+22),(x-2,y+8)]
    d.polygon([(a*SS,b*SS) for a,b in pts],fill=(247,239,226),outline=OUT)
    line(d,(x-28,y-5),(x+5,y+3),(120,142,168),3)

def p_fanart_frame(d, x, y, t):
    """Crayon fan-art pinned on wall (S9)."""
    d.rounded_rectangle([(x - 90) * SS, (y - 70) * SS, (x + 90) * SS, (y + 70) * SS],
                        radius=6 * SS, fill=(252, 248, 238), outline=OUT, width=int(6 * SS))
    p_wolf(d, x, y - 8, 44, open_=0.5)
    line(d, (x - 60, y + 48), (x + 60, y + 48), (255, 170, 80), 6)

# ---------------------------------------------------------------- direction

def A(key, x, ground, facing=1, lip=False, base=None, beats=(), skip_blink=()):
    b = stand(x, ground, facing) if base is None else base
    return dict(key=key, track=build(b, beats), lip=lip,
                blink=blks(hash(key) % 999 + int(x), 60, skip_blink), skip=skip_blink)

SHOTS = []

# --- S1 cold open: night classroom, birthday prank, 1:47 clue
_har1 = A("harlow", 1660, GROUND, -1,
    base=stand(1660, GROUND, -1, spine=-2, head=1,
               face=dict(brow=0.9, mouth=("closed", 0))),
    beats=[
        (0.0, dict(face=dict(brow=0.9, mouth=("closed", 0))), "lin"),
        (8.0, dict(head=-2, face=dict(brow=1.0, mouth=("closed", 0)),
                   handR=(1510, 925), armR=dict(sh=36, el=68)), "io"),
        (13.0, dict(handR=None, armR=dict(sh=8, el=10), head=2), "io"),
        (17.0, dict(head=-3, spine=-4, face=dict(brow=1.0, mouth=("closed", 0))), "out"),
        (21.0, dict(head=0, spine=-2), "io"),
        (31.7, dict(head=1, spine=-2), "lin"),
    ])
_you1 = A("you", 900, GROUND, 1,
    base=stand(900, GROUND, 1, spine=-12, head=-9,
               armL=dict(sh=-48, el=76), armR=dict(sh=40, el=78),
               handL=(1000, 860), handR=(1050, 850),
               face=dict(brow=0.8, mouth=("closed", 0), gaze=(1580, 650))),
    beats=[
        (0.0, dict(root=(820, 790), spine=-18, head=-11, squash=0.12,
                   handL=(920, 850), handR=(970, 835), face=dict(brow=0.8, mouth=("closed", 0))), "lin"),
        (6.0, dict(root=(930, 790), spine=-15, handL=(1030, 850), handR=(1075, 835)), "io"),
        (12.0, dict(root=(1030, 790), spine=-8, head=-6, face=dict(brow=0.9, sweat=0.4)), "out"),
        (16.0, dict(root=(1030, 790), spine=-17, head=-13, squash=0.16,
                    face=dict(brow=1.0, sweat=0.8)), "out"),
        (21.0, dict(root=(1030, 790), spine=-10, head=-6, squash=0.0,
                    face=dict(brow=0.8, sweat=0.5)), "io"),
        (27.0, dict(root=(1030, 790), spine=-4, head=-2,
                    face=dict(brow=0.5, sweat=0.2)), "io"),
        (31.7, dict(root=(1030, 790), spine=-4, head=-2), "lin"),
    ])
SHOTS.append(dict(
    bg=("classroom_day", "night"), dust=True,
    cam=[(0.0, dict(cx=1370, cy=720, zoom=1.00), "lin"),
         (10.0, dict(cx=1390, cy=720, zoom=1.08), "io"),
         (17.0, dict(cx=1500, cy=690, zoom=1.18), "out"),
         (24.0, dict(cx=1430, cy=700, zoom=1.16), "io"),
         (31.7, dict(cx=1380, cy=710, zoom=1.10), "lin")],
    back=[(0, 32, lambda d, t: (p_desk(d, 1360, GROUND, 340),
                                p_sticker(d, 1360, 906, t)))],
    front=[(0, 32, lambda d, t: (p_desk(d, 1510, GROUND, 390, top=916),
                                 p_cupcake(d, 1460, 884, flame=1.0 if t < 12 else 0.0),
                                 p_paperplane(d, 1310, 883),
                                 p_clock(d, 1885, 390),
                                 p_switch(d, 2030, 570, off=(13.0 <= t < 23.0)),
                                 p_partyhat(d, 1660, 555, wobble=3*math.sin(t*2.2)) ))],
    actors=[_you1, _har1],
))

# --- S2 meet Mr. Harlow (classroom day): harlow deals tests, you slumped
_sh2 = A("harlow", 1690, GROUND, -1, base=stand(1690, GROUND, -1, spine=-3, head=2),
    beats=[
        (4.0, dict(armR=dict(sh=52, el=30), handR=(1520, 830)), "io"),
        (7.5, dict(armR=dict(sh=8, el=12), handR=None), "io"),
        (13.0, dict(head=-4, face=dict(brow=0.9, mouth=("closed", 0))), "out"),
        (17.0, dict(armR=dict(sh=48, el=26), handR=(1560, 810), face=dict(brow=0.7)), "io"),
        (21.0, dict(armR=dict(sh=8, el=12), handR=None, head=3, face=dict(brow=0.2)), "io"),
        (30.0, dict(spine=-6, head=-3, face=dict(brow=0.8, mouth=("wide", 0.55))), "io"),
        (34.0, dict(spine=-2, head=2, face=dict(brow=0.3, mouth=("closed", 0))), "io"),
    ])
_you2 = A("you", 900, GROUND, 1, lip=True, base=sit(900, GROUND, 1),
    beats=[
        (0.0, dict(spine=16, head=10, face=dict(brow=0.0, mouth=("closed", 0))), "lin"),
        (14.0, dict(spine=4, head=-2, face=dict(brow=0.7, mouth=("wide", 0.6))), "io"),
        (19.0, dict(spine=14, head=8, face=dict(brow=0.1, mouth=("slight", 0.2))), "io"),
        (24.0, dict(spine=-4, head=-6, face=dict(brow=0.9, mouth=("round", 0.7), sweat=0.7)), "out"),
        (29.0, dict(spine=8, head=4, face=dict(brow=0.4, mouth=("wide", 0.5), sweat=0.3)), "io"),
        (38.0, dict(spine=12, head=6, face=dict(brow=0.2, mouth=("mid", 0.4))), "io"),
    ])
SHOTS.append(dict(
    bg="classroom_day",
    cam=[(0.0, dict(cx=1260, cy=760, zoom=1.14), "lin"),
         (13.0, dict(cx=1560, cy=740, zoom=1.30), "out"),
         (17.5, dict(cx=1690, cy=730, zoom=1.46), "out"),
         (21.0, dict(cx=1240, cy=770, zoom=1.10), "out"),
         (24.5, dict(cx=950, cy=790, zoom=1.34), "out"),
         (29.0, dict(cx=1240, cy=770, zoom=1.12), "io"),
         (42.5, dict(cx=1260, cy=765, zoom=1.16), "lin")],
    back=[(0, 43, lambda d, t: p_desk(d, 1620, GROUND, 460, top=928))],
    front=[(0, 43, lambda d, t: p_desk(d, 990, GROUND, 320))],
    actors=[_sh2, _you2],
))

# --- S3 1:47 AM discovery (bedroom night): you gaming -> freeze -> it's him
_you3 = A("you", 1180, GROUND, 1, lip=True, base=sit(1180, GROUND, 1),
    beats=[
        (0.0, dict(spine=6, head=2, face=dict(brow=0.2, mouth=("mid", 0.4))), "lin"),
        (6.0, dict(handR=(1330, 930), armR=dict(sh=30, el=40)), "io"),
        (13.5, dict(head=-2, face=dict(brow=0.5, mouth=("wide", 0.6))), "io"),
        (17.5, dict(spine=-6, head=-4, face=dict(brow=1.0, mouth=("closed", 0)), squash=0.0), "out"),
        (18.2, dict(spine=-8, head=-6, face=dict(brow=1.0, mouth=("round", 0.35), sweat=0.8), gaze=(1560, 640)), "out"),
        (26.0, dict(handR=(1350, 936), spine=4, head=2, face=dict(brow=0.6, mouth=("mid", 0.4), sweat=0.6)), "io"),
        (36.0, dict(spine=0, head=0, face=dict(brow=0.8, mouth=("closed", 0), sweat=0.9), gaze=(1560, 640)), "io"),
        (44.0, dict(spine=-14, head=-10, face=dict(brow=1.0, mouth=("wide", 0.95), sweat=1.0)), "out"),
        (47.0, dict(spine=-16, head=-8, face=dict(brow=1.0, mouth=("round", 0.85), sweat=1.0)), "io"),
        (53.0, dict(spine=-6, head=-2, face=dict(brow=0.7, mouth=("wide", 0.6), sweat=0.8)), "io"),
        (58.0, dict(spine=-10, head=-4, face=dict(brow=0.9, mouth=("wide", 0.75), sweat=1.0)), "io"),
    ])
SHOTS.append(dict(
    bg=("bedroom_night", None),
    cam=[(0.0, dict(cx=1500, cy=640, zoom=1.42), "out"),
         (6.0, dict(cx=1330, cy=730, zoom=1.18), "io"),
         (17.5, dict(cx=1330, cy=730, zoom=1.18), "lin"),
         (18.0, dict(cx=1440, cy=700, zoom=1.55), "out"),
         (22.0, dict(cx=1330, cy=740, zoom=1.16), "io"),
         (44.0, dict(cx=1360, cy=720, zoom=1.40), "out"),
         (47.5, dict(cx=1250, cy=750, zoom=1.14), "io"),
         (59.8, dict(cx=1300, cy=735, zoom=1.22), "io")],
    back=[(0, 60, lambda d, t: (p_desk(d, 1560, GROUND, 460, top=930),
                                s3_monitor(d, t)))],
    front=[(0, 60, lambda d, t: p_desk(d, 1245, GROUND, 330))],
    actors=[_you3], flash0=0.10,
))

# --- S4 hallway: you tell Sam, phone clip, researchers battle cry
_you4 = A("you", 1030, GROUND, 1, lip=True,
    beats=[
        (0.0, dict(spine=8, head=4, armL=dict(sh=20, el=60), handL=(1010, 720), face=dict(brow=0.5, mouth=("mid", 0.4))), "lin"),
        (8.0, dict(spine=2, head=0, face=dict(brow=0.2, mouth=("wide", 0.55))), "io"),
        (16.0, dict(spine=10, head=5, handL=(1000, 730), face=dict(brow=0.6, mouth=("mid", 0.5))), "io"),
        (24.0, dict(spine=0, head=-2, face=dict(brow=0.8, mouth=("wide", 0.7))), "io"),
        (33.0, dict(spine=-6, head=-4, armR=dict(sh=-70, el=16), handR=None, face=dict(brow=1.0, mouth=("wide", 0.95))), "out"),
        (37.0, dict(spine=-2, head=0, armR=dict(sh=-40, el=30), face=dict(brow=0.7, mouth=("wide", 0.7))), "io"),
        (41.9, dict(spine=4, head=2, armR=dict(sh=8, el=12), face=dict(brow=0.3, mouth=("mid", 0.4))), "lin"),
    ])
_sam4 = A("sam", 1390, GROUND, -1,
    beats=[
        (0.0, dict(head=3, face=dict(brow=0.2, mouth=("slight", 0.15))), "lin"),
        (6.0, dict(spine=-4, armL=dict(sh=-46, el=34), armR=dict(sh=-40, el=30), face=dict(brow=0.7, mouth=("wide", 0.6))), "out"),
        (11.0, dict(spine=2, armL=dict(sh=12, el=18), armR=dict(sh=8, el=14), face=dict(brow=0.3, mouth=("closed", 0))), "io"),
        (19.0, dict(head=6, face=dict(brow=0.6, mouth=("round", 0.5)), gaze=(1180, 860)), "io"),
        (24.0, dict(head=-4, spine=-8, face=dict(brow=1.0, mouth=("wide", 0.95)), gaze=(1180, 860)), "out"),
        (28.0, dict(spine=-4, head=-2, face=dict(brow=0.9, mouth=("wide", 0.75), sweat=0.5)), "io"),
        (34.0, dict(spine=-10, head=-6, armL=dict(sh=-56, el=22), armR=dict(sh=-50, el=26), face=dict(brow=1.0, mouth=("round", 0.9))), "out"),
        (39.0, dict(spine=-6, head=-3, face=dict(brow=0.8, mouth=("wide", 0.8))), "io"),
        (41.9, dict(spine=0, head=0, face=dict(brow=0.4, mouth=("mid", 0.4))), "lin"),
    ])
SHOTS.append(dict(
    bg="hallway",
    cam=[(0.0, dict(cx=1210, cy=760, zoom=1.30), "lin"),
         (19.0, dict(cx=1210, cy=770, zoom=1.36), "io"),
         (24.5, dict(cx=1360, cy=750, zoom=1.50), "out"),
         (29.0, dict(cx=1210, cy=765, zoom=1.32), "io"),
         (33.5, dict(cx=1210, cy=740, zoom=1.46), "out"),
         (37.0, dict(cx=1210, cy=755, zoom=1.36), "io"),
         (41.9, dict(cx=1215, cy=760, zoom=1.30), "lin")],
    back=[(0, 42, lambda d, t: p_crowd(d, t, lean_in=0.78))],
    front=[], actors=[_you4, _sam4],
))

# --- S5 stream montage (gaming den): wolf raging on big monitor, chat spam
_wolf5_state = dict()
_you5 = A("you", 620, GROUND, 1, lip=True, base=sit(620, GROUND, 1),
    beats=[
        (0.0, dict(spine=6, head=2, face=dict(brow=0.3, mouth=("mid", 0.4))), "lin"),
        (16.0, dict(spine=0, head=-3, face=dict(brow=0.8, mouth=("wide", 0.7))), "io"),
        (24.0, dict(spine=8, head=5, face=dict(brow=0.5, mouth=("round", 0.6))), "io"),
        (31.0, dict(handL=(760, 700), armL=dict(sh=-30, el=70), spine=-4, head=-4, face=dict(brow=0.9, mouth=("wide", 0.85))), "out"),
        (35.0, dict(spine=2, head=0, face=dict(brow=0.6, mouth=("wide", 0.75))), "io"),
        (40.7, dict(spine=6, head=3, face=dict(brow=0.4, mouth=("mid", 0.5))), "lin"),
    ])
SHOTS.append(dict(
    bg="gaming_den",
    cam=[(0.0, dict(cx=1400, cy=620, zoom=1.46), "out"),
         (10.0, dict(cx=1380, cy=640, zoom=1.40), "io"),
         (17.0, dict(cx=1400, cy=620, zoom=1.52), "out"),
         (22.0, dict(cx=1150, cy=730, zoom=1.14), "out"),
         (31.0, dict(cx=1050, cy=750, zoom=1.10), "io"),
         (36.0, dict(cx=1180, cy=730, zoom=1.24), "io"),
         (40.7, dict(cx=1200, cy=740, zoom=1.16), "lin")],
    back=[(0, 41, lambda d, t: (p_desk(d, 1430, GROUND, 520, top=930),
                                s5_monitor(d, t)))],
    front=[(0, 41, lambda d, t: p_desk(d, 690, GROUND, 330))],
    actors=[_you5], shake=[(16.4, 17.4, 9)], flash=[(31.2, 31.32)],
))

# --- S6 kitchen near-miss: mom + cereal + phone + spoon fling
_you6 = A("you", 1080, GROUND, 1, lip=True, base=sit(1080, GROUND, 1),
    beats=[
        (0.0, dict(spine=24, head=16, face=dict(brow=0.1, mouth=("closed", 0)), gaze=(1230, 940)), "lin"),
        (10.0, dict(spine=6, head=-6, face=dict(brow=0.9, mouth=("round", 0.5), sweat=0.6), gaze=(1430, 880)), "out"),
        (14.0, dict(spine=10, head=4, face=dict(brow=0.5, mouth=("wide", 0.65), sweat=0.4), gaze=(1460, 830)), "io"),
        (19.0, dict(spine=2, head=-2, armR=dict(sh=40, el=64), handR=(1240, 880), face=dict(brow=0.7, mouth=("mid", 0.55))), "io"),
        (24.0, dict(spine=8, head=3, face=dict(brow=0.4, mouth=("slight", 0.2)), gaze=(1460, 840)), "io"),
        (29.5, dict(spine=-8, head=-6, armR=dict(sh=-26, el=54), handR=(1250, 830), face=dict(brow=1.0, mouth=("wide", 0.9), sweat=1.0)), "out"),
        (32.5, dict(spine=6, head=2, face=dict(brow=0.5, mouth=("closed", 0)), gaze=(1460, 840)), "io"),
        (36.0, dict(spine=8, head=4, face=dict(brow=0.3, mouth=("slight", 0.15))), "io"),
        (38.1, dict(spine=10, head=5, face=dict(brow=0.2, mouth=("slight", 0.1))), "lin"),
    ])
_mom6 = A("mom", 1500, GROUND, -1, base=sit(1500, GROUND, -1),
    beats=[
        (0.0, dict(spine=4, head=2, face=dict(brow=0.3, mouth=("closed", 0))), "lin"),
        (11.0, dict(spine=-4, head=-4, face=dict(brow=0.8, mouth=("round", 0.3)), gaze=(1270, 900)), "out"),
        (15.0, dict(spine=6, head=6, face=dict(brow=0.9, mouth=("mid", 0.5)), gaze=(1310, 850)), "io"),
        (20.0, dict(head=4, face=dict(brow=0.2, mouth=("closed", 0)), gaze=(1240, 850)), "io"),
        (23.0, dict(head=8, spine=6, face=dict(brow=0.1, mouth=("slight", 0.15)), gaze=(1240, 850)), "io"),
        (24.5, dict(head=2, spine=2, face=dict(brow=0.1, mouth=("slight", 0.1))), "io"),
        (31.0, dict(spine=-2, head=-2, face=dict(brow=0.6, mouth=("round", 0.4)), gaze=(1200, 940)), "io"),
        (35.0, dict(spine=2, head=2, face=dict(brow=0.3, mouth=("slight", 0.2)), gaze=(1300, 850)), "io"),
        (38.1, dict(spine=3, head=2, face=dict(brow=0.2, mouth=("slight", 0.15))), "lin"),
    ])
SHOTS.append(dict(
    bg="kitchen",
    cam=[(0.0, dict(cx=1270, cy=800, zoom=1.16), "lin"),
         (11.0, dict(cx=1400, cy=780, zoom=1.34), "out"),
         (16.0, dict(cx=1270, cy=800, zoom=1.16), "io"),
         (24.0, dict(cx=1330, cy=795, zoom=1.22), "io"),
         (29.8, dict(cx=1230, cy=790, zoom=1.38), "out"),
         (33.0, dict(cx=1280, cy=800, zoom=1.18), "io"),
         (38.1, dict(cx=1270, cy=800, zoom=1.16), "lin")],
    back=[(0, 39, lambda d, t: p_monitor and None)],
    front=[(0, 39, lambda d, t: (p_table(d, 960, 1620, GROUND),
                                 p_bowl(d, 1140, 930),
                                 p_juice(d, 1350, 938),
                                 p_phone(d, 1300, 916, ang=4, glow=(10.5 < t < 31)),
                                 (p_spoon_fly(d, t, 29.6, 1210, 900, 1352, 906) if 29.6 < t < 30.4 else None)))],
    actors=[_you6, _mom6], scratch=(29.75, 30.05),
))

# --- S7 he recognizes you (gaming den night): frozen sip, the question
_you7 = A("you", 1150, GROUND, 1, lip=True, base=sit(1150, GROUND, 1),
    skip_blink=[(30.0, 34.5)],
    beats=[
        (0.0, dict(spine=4, head=2, handR=(1240, 770), armR=dict(sh=-30, el=90),
                   face=dict(brow=0.3, mouth=("round", 0.3))), "lin"),
        (12.0, dict(spine=2, head=0, face=dict(brow=0.6, mouth=("round", 0.25), sweat=0.3)), "io"),
        (22.0, dict(head=-3, face=dict(brow=0.8, mouth=("closed", 0), sweat=0.7), gaze=(1560, 640)), "io"),
        (27.5, dict(spine=-8, head=-5, face=dict(brow=1.0, mouth=("closed", 0), sweat=1.0), gaze=(1560, 640)), "out"),
        (28.5, dict(spine=-9, head=-5, squash=0.25, face=dict(brow=1.0, mouth=("round", 0.15), sweat=1.0)), "lin"),
        (34.5, dict(spine=-4, head=-2, face=dict(brow=0.9, mouth=("round", 0.3), sweat=1.0)), "io"),
        (40.0, dict(spine=2, head=2, face=dict(brow=0.6, mouth=("mid", 0.4), sweat=0.6)), "io"),
        (47.1, dict(spine=4, head=3, face=dict(brow=0.4, mouth=("mid", 0.45), sweat=0.4)), "lin"),
    ])
SHOTS.append(dict(
    bg="gaming_den",
    cam=[(0.0, dict(cx=1330, cy=700, zoom=1.24), "lin"),
         (27.0, dict(cx=1310, cy=710, zoom=1.30), "io"),
         (34.5, dict(cx=1280, cy=720, zoom=1.30), "lin"),
         (41.0, dict(cx=1240, cy=740, zoom=1.18), "io"),
         (47.1, dict(cx=1260, cy=735, zoom=1.20), "lin")],
    back=[(0, 48, lambda d, t: (p_desk(d, 1580, GROUND, 470, top=930),
                                s7_monitor(d, t)))],
    front=[(0, 48, lambda d, t: p_desk(d, 1230, GROUND, 330))],
    actors=[_you7],
))

# --- S8 after class (sunset classroom): comedic standoff
_har8 = A("harlow", 1640, GROUND, -1, base=stand(1640, GROUND, -1, spine=-2),
    beats=[
        (0.0, dict(armR=dict(sh=44, el=24), handR=(1540, 916), face=dict(brow=0.3, mouth=("closed", 0))), "lin"),
        (9.0, dict(root=(1640, 918), spine=-6, head=3, footL=(1600, GROUND), footR=(1680, GROUND),
                   face=dict(brow=0.4, mouth=("closed", 0))), "io"),
        (15.0, dict(armL=dict(sh=-40, el=90), handL=(1540, 700), spine=4, face=dict(brow=0.6, mouth=("slight", 0.1))), "io"),
        (20.0, dict(armL=dict(sh=8, el=14), handL=None, spine=-2, face=dict(brow=0.3, mouth=("closed", 0))), "io"),
        (26.0, dict(spine=8, head=5, face=dict(brow=0.8, mouth=("mid", 0.35))), "out"),
        (33.0, dict(spine=4, head=2, face=dict(brow=0.2, mouth=("slight", 0.35))), "io"),
        (40.4, dict(spine=-4, head=-2, face=dict(brow=0.3, mouth=("slight", 0.3))), "lin"),
    ])
_you8 = A("you", 940, GROUND, 1, lip=True, base=sit(940, GROUND, 1),
    beats=[
        (0.0, dict(spine=6, head=3, face=dict(brow=0.3, mouth=("mid", 0.4))), "lin"),
        (14.0, dict(spine=2, head=-2, face=dict(brow=0.6, mouth=("wide", 0.55))), "io"),
        (21.0, dict(spine=4, head=2, face=dict(brow=0.4, mouth=("mid", 0.5))), "io"),
        (26.5, dict(spine=-4, head=-4, face=dict(brow=0.9, mouth=("closed", 0)), gaze=(1640, 720)), "out"),
        (31.0, dict(spine=0, head=0, face=dict(brow=0.7, mouth=("mid", 0.4))), "io"),
        (36.0, dict(spine=4, head=2, face=dict(brow=0.3, mouth=("slight", 0.3))), "io"),
        (40.4, dict(spine=6, head=3, face=dict(brow=0.2, mouth=("slight", 0.25))), "lin"),
    ])
SHOTS.append(dict(
    bg="classroom_sunset",
    cam=[(0.0, dict(cx=1280, cy=770, zoom=1.10), "lin"),
         (15.0, dict(cx=1310, cy=765, zoom=1.16), "io"),
         (26.5, dict(cx=1450, cy=750, zoom=1.34), "out"),
         (31.5, dict(cx=1280, cy=770, zoom=1.14), "io"),
         (40.4, dict(cx=1290, cy=768, zoom=1.12), "lin")],
    back=[(0, 41, lambda d, t: p_desk(d, 1660, GROUND, 470, top=928))],
    front=[(0, 41, lambda d, t: (p_desk(d, 1020, GROUND, 320),
                                 p_test(d, 1180, 916, ang=-6, grade="C-"))) ],
    actors=[_har8, _you8],
))

# --- S9 the reveal (warm room): harlow + fan art, quiet scene
_har9 = A("harlow", 1500, GROUND, -1, base=sit(1500, GROUND, -1),
    beats=[
        (0.0, dict(spine=4, head=2, handL=(1400, 860), armL=dict(sh=30, el=70),
                   face=dict(brow=0.3, mouth=("mid", 0.35))), "lin"),
        (8.0, dict(head=4, spine=6, face=dict(brow=0.5, mouth=("slight", 0.3))), "io"),
        (15.0, dict(spine=2, head=0, face=dict(brow=0.2, mouth=("mid", 0.4))), "io"),
        (22.0, dict(spine=-4, head=-5, face=dict(brow=0.4, mouth=("wide", 0.6))), "io"),
        (27.0, dict(spine=2, head=2, face=dict(brow=0.2, mouth=("slight", 0.35))), "io"),
        (34.0, dict(spine=-2, head=-3, face=dict(brow=0.5, mouth=("wide", 0.55))), "io"),
        (41.0, dict(spine=3, head=2, face=dict(brow=0.3, mouth=("slight", 0.3))), "io"),
        (48.3, dict(spine=4, head=3, face=dict(brow=0.3, mouth=("slight", 0.25))), "lin"),
    ])
_you9 = A("you", 880, GROUND, 1, lip=True, base=sit(880, GROUND, 1),
    beats=[
        (0.0, dict(spine=4, head=2, face=dict(brow=0.3, mouth=("mid", 0.4)), gaze=(1500, 760)), "lin"),
        (12.0, dict(spine=0, head=-2, face=dict(brow=0.5, mouth=("closed", 0)), gaze=(1500, 760)), "io"),
        (22.0, dict(spine=-4, head=-4, face=dict(brow=0.8, mouth=("round", 0.45)), gaze=(1500, 740)), "io"),
        (30.0, dict(spine=2, head=2, face=dict(brow=0.4, mouth=("slight", 0.3)), gaze=(1440, 850)), "io"),
        (40.0, dict(spine=4, head=3, face=dict(brow=0.3, mouth=("slight", 0.25))), "io"),
        (48.3, dict(spine=6, head=4, face=dict(brow=0.3, mouth=("slight", 0.2))), "lin"),
    ])
SHOTS.append(dict(
    bg="warm_room",
    cam=[(0.0, dict(cx=1200, cy=780, zoom=1.20), "out"),
         (12.0, dict(cx=1230, cy=775, zoom=1.16), "io"),
         (30.0, dict(cx=1260, cy=770, zoom=1.18), "io"),
         (48.3, dict(cx=1240, cy=775, zoom=1.14), "lin")],
    back=[(0, 49, lambda d, t: (p_chair(d, 1520, GROUND),
                                p_fanart_frame(d, 1930, 500, t)))],
    front=[(0, 49, lambda d, t: (p_table(d, 780, 1300, GROUND, top=956))) ],
    actors=[_har9, _you9], flash0=0.10,
))

# --- S10 the deal (classroom): tutoring + HUD + laugh beat
_har10 = A("harlow", 1660, GROUND, -1,
    beats=[
        (0.0, dict(armR=dict(sh=56, el=36), handR=(1400, 890), face=dict(brow=0.5, mouth=("mid", 0.4))), "lin"),
        (7.0, dict(armR=dict(sh=16, el=24), handR=None, face=dict(brow=0.3, mouth=("closed", 0))), "io"),
        (13.0, dict(armR=dict(sh=50, el=30), handR=(1430, 870), face=dict(brow=0.7, mouth=("wide", 0.55))), "io"),
        (18.0, dict(spine=-4, head=-3, face=dict(brow=0.5, mouth=("closed", 0))), "io"),
        (24.0, dict(spine=-8, head=-7, face=dict(brow=0.9, mouth=("wide", 0.95))), "out"),
        (28.0, dict(spine=-2, head=-1, face=dict(brow=0.4, mouth=("wide", 0.7))), "io"),
        (34.0, dict(armR=dict(sh=44, el=28), handR=(1420, 880), face=dict(brow=0.5, mouth=("mid", 0.45))), "io"),
        (40.4, dict(spine=0, head=2, face=dict(brow=0.3, mouth=("slight", 0.3))), "lin"),
    ])
_you10 = A("you", 960, GROUND, 1, lip=True, base=sit(960, GROUND, 1),
    beats=[
        (0.0, dict(spine=5, head=3, face=dict(brow=0.4, mouth=("mid", 0.4))), "lin"),
        (9.0, dict(handR=(1140, 906), armR=dict(sh=40, el=44), face=dict(brow=0.7, mouth=("wide", 0.6))), "io"),
        (15.0, dict(spine=2, head=-2, face=dict(brow=0.6, mouth=("mid", 0.5))), "io"),
        (24.0, dict(spine=-10, head=-8, face=dict(brow=1.0, mouth=("wide", 0.95))), "out"),
        (28.5, dict(spine=-2, head=-1, face=dict(brow=0.5, mouth=("wide", 0.75))), "io"),
        (33.0, dict(spine=-8, head=-5, armR=dict(sh=-64, el=20), handR=None, face=dict(brow=1.0, mouth=("wide", 0.9))), "out"),
        (36.5, dict(spine=2, head=1, armR=dict(sh=8, el=12), face=dict(brow=0.5, mouth=("wide", 0.6))), "io"),
        (40.4, dict(spine=5, head=3, face=dict(brow=0.3, mouth=("mid", 0.45))), "lin"),
    ])
SHOTS.append(dict(
    bg=("classroom_day", "warm"),
    cam=[(0.0, dict(cx=1300, cy=770, zoom=1.14), "lin"),
         (13.0, dict(cx=1350, cy=765, zoom=1.20), "io"),
         (24.5, dict(cx=1310, cy=760, zoom=1.36), "out"),
         (29.0, dict(cx=1300, cy=770, zoom=1.14), "io"),
         (33.5, dict(cx=1080, cy=770, zoom=1.32), "out"),
         (37.0, dict(cx=1300, cy=770, zoom=1.16), "io"),
         (40.4, dict(cx=1305, cy=768, zoom=1.14), "lin")],
    back=[(0, 41, lambda d, t: (p_desk(d, 1680, GROUND, 460, top=928),
                                p_hud(d, 1490, 430, 300, 0.25 + 0.7 * clamp(t / 36, 0, 1))))],
    front=[(0, 41, lambda d, t: (p_desk(d, 1040, GROUND, 320),
                                 p_test(d, 1200, 916, ang=-4, grade="C-" if t < 33 else "B+"))) ],
    actors=[_har10, _you10],
))

# --- S11 leak risk (hallway): group chat detonation
_you11 = A("you", 1200, GROUND, 1, lip=True,
    beats=[
        (0.0, dict(spine=6, head=3, handL=(1270, 850), armL=dict(sh=44, el=76),
                   face=dict(brow=0.5, mouth=("mid", 0.4)), gaze=(1290, 860)), "lin"),
        (7.0, dict(spine=-4, head=-4, face=dict(brow=0.9, mouth=("round", 0.6), sweat=0.6), gaze=(1300, 870)), "out"),
        (14.0, dict(spine=4, head=5, face=dict(brow=0.8, mouth=("wide", 0.7), sweat=0.8), gaze=(1310, 880)), "io"),
        (21.0, dict(spine=-6, head=-5, face=dict(brow=1.0, mouth=("wide", 0.85), sweat=1.0)), "io"),
        (27.0, dict(spine=8, head=4, face=dict(brow=0.7, mouth=("round", 0.7), sweat=0.8), gaze=(1300, 870)), "io"),
        (31.0, dict(spine=2, head=0, face=dict(brow=0.8, mouth=("closed", 0), sweat=0.5)), "out"),
        (35.0, dict(spine=0, head=0, face=dict(brow=0.6, mouth=("closed", 0)), sweat=0.3), "lin"),
        (38.5, dict(spine=-6, head=-4, face=dict(brow=0.2, mouth=("slight", 0.35)), sweat=0.0), "io"),
        (43.0, dict(spine=-2, head=-2, face=dict(brow=0.3, mouth=("slight", 0.3))), "io"),
        (48.3, dict(spine=2, head=2, face=dict(brow=0.3, mouth=("slight", 0.25))), "lin"),
    ])
SHOTS.append(dict(
    bg="hallway",
    cam=[(0.0, dict(cx=1200, cy=760, zoom=1.20), "lin"),
         (7.0, dict(cx=1210, cy=755, zoom=1.26), "io"),
         (21.5, dict(cx=1210, cy=750, zoom=1.40), "out"),
         (27.5, dict(cx=1200, cy=760, zoom=1.22), "io"),
         (35.5, dict(cx=1200, cy=755, zoom=1.30), "out"),
         (41.0, dict(cx=1205, cy=760, zoom=1.20), "io"),
         (48.3, dict(cx=1200, cy=762, zoom=1.18), "lin")],
    back=[(0, 49, lambda d, t: p_crowd(d, t, seed=11))],
    front=[(0, 49, lambda d, t: p_phone(d, 1305, 872, ang=8,
                                         glow=(6 < t < 36),
                                         screen="message" if 35.5 < t < 43.0 else None))],
    actors=[_you11],
    shake=[(6.9, 7.2, 7), (13.9, 14.2, 7), (20.9, 21.2, 9), (26.9, 27.2, 6),
           (35.4, 35.8, 6)],
))

# --- S12 resolution: split — you laughing at home, then harlow mirror, outro
_you12 = A("you", 1180, GROUND, 1, lip=True, base=sit(1180, GROUND, 1),
    beats=[
        (0.0, dict(spine=-6, head=-5, face=dict(brow=0.7, mouth=("wide", 0.85))), "out"),
        (3.0, dict(spine=4, head=3, face=dict(brow=0.4, mouth=("wide", 0.6))), "io"),
        (8.0, dict(spine=-8, head=-6, face=dict(brow=0.9, mouth=("wide", 0.95))), "out"),
        (12.0, dict(spine=2, head=2, face=dict(brow=0.5, mouth=("wide", 0.65))), "io"),
        (17.0, dict(spine=4, head=3, face=dict(brow=0.4, mouth=("mid", 0.5))), "io"),
        (20.0, dict(spine=3, head=2, face=dict(brow=0.4, mouth=("mid", 0.45))), "lin"),
    ], )
_har12 = A("harlow", 1460, GROUND, -1,
    beats=[
        (0.0, dict(spine=-6, head=-5, face=dict(brow=0.7, mouth=("wide", 0.85))), "out"),
        (3.5, dict(spine=4, head=3, face=dict(brow=0.4, mouth=("wide", 0.6))), "io"),
        (8.5, dict(spine=-8, head=-7, face=dict(brow=0.9, mouth=("wide", 0.95))), "out"),
        (12.5, dict(spine=2, head=2, face=dict(brow=0.5, mouth=("wide", 0.6))), "io"),
        (17.5, dict(spine=3, head=2, face=dict(brow=0.4, mouth=("mid", 0.5))), "io"),
        (20.0, dict(spine=2, head=2, face=dict(brow=0.4, mouth=("mid", 0.45))), "lin"),
    ])
_you12b = A("you", 1150, GROUND, 1, lip=True, base=sit(1150, GROUND, 1),
    beats=[
        (0.0, dict(spine=-4, head=-4, face=dict(brow=0.8, mouth=("wide", 0.9))), "out"),
        (4.0, dict(spine=3, head=3, face=dict(brow=0.5, mouth=("wide", 0.7))), "io"),
        (9.0, dict(spine=-6, head=-5, face=dict(brow=0.9, mouth=("wide", 0.95))), "out"),
        (13.0, dict(spine=4, head=3, face=dict(brow=0.5, mouth=("wide", 0.7))), "io"),
        (18.0, dict(spine=-3, head=-4, armR=dict(sh=-58, el=22), handR=None,
                    face=dict(brow=1.0, mouth=("wide", 0.95)), gaze=(960, 700)), "out"),
        (23.0, dict(spine=4, head=4, armR=dict(sh=52, el=34), face=dict(brow=0.6, mouth=("wide", 0.8)), gaze=(960, 700)), "io"),
        (29.0, dict(spine=2, head=2, armR=dict(sh=8, el=14), face=dict(brow=0.5, mouth=("mid", 0.55)), gaze=(960, 700)), "io"),
        (35.0, dict(spine=-2, head=-2, face=dict(brow=0.6, mouth=("wide", 0.7)), gaze=(960, 700)), "io"),
        (40.0, dict(spine=3, head=3, face=dict(brow=0.4, mouth=("mid", 0.5)), gaze=(960, 700)), "io"),
        (43.8, dict(spine=5, head=4, face=dict(brow=0.3, mouth=("slight", 0.35))), "lin"),
    ])
SHOTS.append(dict(
    bg=[(0.0, "bedroom_night"), (20.0, "gaming_den")],
    cam=[(0.0, dict(cx=1300, cy=730, zoom=1.26), "out"),
         (10.0, dict(cx=1290, cy=735, zoom=1.24), "io"),
         (19.9, dict(cx=1290, cy=735, zoom=1.26), "lin"),
         (20.0, dict(cx=1300, cy=740, zoom=1.30), "out"),
         (28.0, dict(cx=1290, cy=750, zoom=1.22), "io"),
         (37.9, dict(cx=1240, cy=760, zoom=1.14), "io"),
         (43.8, dict(cx=1250, cy=758, zoom=1.16), "lin")],
    back=[(0, 20, lambda d, t: (p_desk(d, 1560, GROUND, 460, top=930),
                                p_monitor(d, 1560, 930, wolf=0.7))),
          (20, 44, lambda d, t: (p_desk(d, 1500, GROUND, 520, top=930),
                                 p_monitor(d, 1500, 930, w=520, h=310, wolf=0.7)))],
    front=[(0, 20, lambda d, t: p_desk(d, 1245, GROUND, 330)),
           (20, 44, lambda d, t: p_desk(d, 1215, GROUND, 330))],
    actors=[dict(_you12, until=20.0), dict(_har12, since=20.0), dict(_you12b, since=20.0)],
    flash=[(20.0, 20.10)],
))

# ---------------------------------------------------------------- bg cache

BG_CACHE = {}

def bg_world(key, tint):
    ck = (key, tint)
    if ck not in BG_CACHE:
        img = Image.open(os.path.join(BGDIR, key + ".png")).convert("RGBA")
        img = img.resize((anim.WORLD_W * SS, anim.WORLD_H * SS), Image.LANCZOS)
        if tint in ("night", "warm"):
            import numpy as np
            a = np.asarray(img).astype(np.float32)
            if tint == "night":
                a[..., 0] *= 0.42; a[..., 1] *= 0.48; a[..., 2] *= 0.85
            else:
                a[..., 0] *= 1.12; a[..., 1] *= 1.00; a[..., 2] *= 0.82
            img = Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "RGBA")
        BG_CACHE[ck] = img
    return BG_CACHE[ck]

# ---------------------------------------------------------------- render

LIPS = {}
DIALOGUE_LIPS = {}

def scene_lips(idx):
    if idx not in LIPS:
        LIPS[idx] = LipSync(os.path.join(D.EP, "vo", f"scene{idx:02d}.wav"))
    return LIPS[idx]

def dialogue_lip(fname):
    if fname not in DIALOGUE_LIPS:
        DIALOGUE_LIPS[fname] = LipSync(os.path.join(D.EP, "vo", "v3", fname))
    return DIALOGUE_LIPS[fname]

def mouth_for(track_pose, lip, t_rel, is_lip_actor):
    kf = track_pose["face"]["mouth"]
    if not is_lip_actor:
        return kf
    o, s = lip.at(t_rel)
    if kf[1] >= 0.5:
        return kf
    return (s, max(o, kf[1] * 0.5))

_PILOT_S4_RENDER = None

def pilot_s4_renderer():
    global _PILOT_S4_RENDER
    if _PILOT_S4_RENDER is None:
        import pilot
        _, cues, total = pilot.assemble()
        pilot.TOTAL[0] = total
        pilot.PLAN_CUES = {c["file"]: c for c in cues}
        _PILOT_S4_RENDER = pilot.make_render(cues, total)[0]
    return _PILOT_S4_RENDER

def render_frame(abs_t):
    si = 1
    for i, sc in enumerate(D.SCENES, 1):
        if sc["t0"] <= abs_t < sc["t1"]:
            si = i
            break
        if abs_t >= sc["t1"]:
            si = i
    sc = D.SCENES[si - 1]
    t = abs_t - sc["t0"]

    if 31.72 <= abs_t < 34.12:
        return D.title_card(abs_t - 31.72).convert("RGB")
    if si == 4:
        return pilot_s4_renderer()(t)

    entry = SHOTS[si - 1]
    dur = sc["dur"]
    t = min(t, dur - 0.001)
    cue = D.dialogue_at(si, t)

    # bg
    spec = entry["bg"]
    if isinstance(spec, list):
        key, tint = spec[0][1], None
        for tt, k in spec:
            if t >= tt:
                key = k
        if isinstance(spec[-1], tuple) and isinstance(spec[-1][1], str):
            tint = spec[-1][1]
    elif isinstance(spec, tuple):
        key, tint = spec
    else:
        key, tint = spec, None
    world = bg_world(key, tint).copy()
    d = ImageDraw.Draw(world, "RGBA")

    # ambient dust
    if entry.get("dust"):
        r = random.Random(3)
        for i in range(26):
            x = r.uniform(200, 2200); y = r.uniform(300, 980)
            x += math.sin(t * 0.35 + i) * 26
            y += math.cos(t * 0.22 + i * 1.7) * 18
            a = int(60 + 50 * math.sin(t + i))
            rr = (3 + (i % 3)) * SS
            d.ellipse([x * SS - rr, y * SS - rr, x * SS + rr, y * SS + rr],
                      fill=(220, 230, 255, max(20, a)))

    # props back
    for t0, t1, fn in entry.get("back", []):
        if t0 <= t <= t1:
            fn(d, t)

    # actors
    for act in entry.get("actors", []):
        if act.get("since", 0) > t or t >= act.get("until", 1e9):
            continue
        pose = copy.deepcopy(act["track"].at(t))
        face = dict(pose["face"])
        key_mouth = face["mouth"]
        if cue and cue["speaker"] == act["key"]:
            o, shape = dialogue_lip(cue["file"]).at(t - cue["local_t0"])
            # Large authored acting poses override the envelope, as in the pilot.
            face["mouth"] = key_mouth if key_mouth[1] >= 0.5 else (shape, max(o, key_mouth[1] * 0.5))
        elif cue and key_mouth[1] < 0.5 and key_mouth[0] in ("mid", "wide", "round", "teeth"):
            face["mouth"] = ("closed", 0.0)
        pose["face"] = face
        draw_character(world, act["key"], pose, t,
                       blink_times=[b for b in act["blink"]])

    # props front
    for t0, t1, fn in entry.get("front", []):
        if t0 <= t <= t1:
            fn(d, t)

    # camera + shake
    cam = entry["cam_track"].at(t) if "cam_track" in entry else None
    if cam is None:
        cam = Track(entry["cam"]).at(t)
    shake = (0.0, 0.0)
    for (a, b, amp) in entry.get("shake", []):
        if a <= t < b:
            u = 1 - (t - a) / max(0.01, b - a)
            rr = random.Random(int(t * 977) + si)
            shake = (rr.uniform(-1, 1) * amp * u, rr.uniform(-1, 1) * amp * 0.7 * u)
    out = camera_crop(world, cam, shake)

    # The leak-risk scene's pivotal reply is shown as readable in-world chat,
    # not left as a tiny illegible mark on the phone prop.
    if si == 11 and 36.0 <= t < 43.2:
        alpha = int(225 * clamp((t - 36.0) / 0.25, 0, 1))
        md = ImageDraw.Draw(out, "RGBA")
        md.rounded_rectangle((850, 236, 1600, 348), radius=28,
                             fill=(27, 42, 74, alpha), outline=(63, 191, 168, 255), width=5)
        message = "I KNOW. THANK YOU." if t >= 37.2 else "…"
        md.text((1225, 292), message, font=D.font(42), fill=(247, 239, 226, 255), anchor="mm")

    # flash transitions (scene start + fx)
    flashes = list(entry.get("flash", []))
    if entry.get("flash0"):
        flashes.append((0.0, entry["flash0"]))
    for (a, b) in flashes:
        if a <= t < b:
            out.paste(Image.new("RGB", (W, H), (255, 255, 255)))
    for (a, b) in entry.get("flash", []):
        pass
    if entry.get("scratch"):
        a, b = entry["scratch"]
        if a <= t < b:
            dd = ImageDraw.Draw(out, "RGBA")
            speed_lines(dd, 960, 540, n=16, alpha=200, seed=7)

    # vignette BEFORE captions (captions stay crisp)
    import numpy as np
    arr = np.asarray(out).astype(np.float32) * D.vignette()
    out = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))

    # captions (skip title/end windows)
    end_start = D.SCENES[-1]["t0"] + 37.98
    if not (31.72 <= abs_t < 34.12) and abs_t < end_start:
        if cue:
            D.draw_caption_safe(out, cue["text"])
        elif not D.narration_muted_at(si, t):
            for c0, c1, txt in D.CAPS[si]:
                if c0 <= t < c1:
                    D.draw_caption(out, txt)
                    break

    if abs_t >= end_start:
        out = out.convert("RGBA")
        out.alpha_composite(D.end_card(abs_t - end_start))
        out = out.convert("RGB")

    # scene-start flash (S3, S9) from director timing
    for ti in (D.SCENES[2]["t0"], D.SCENES[8]["t0"]):
        if ti <= abs_t < ti + 0.12:
            a = int(220 * (1 - (abs_t - ti) / 0.12))
            ov = Image.new("RGB", (W, H), (255, 255, 255))
            out.paste(ov, (0, 0), None)

    return out

# ---------------------------------------------------------------- main

def main():
    preview = None
    if "--preview" in sys.argv:
        preview = float(sys.argv[sys.argv.index("--preview") + 1])
    audio = D.build_audio()
    n_frames = int(D.DUR_TOTAL * D.FPS)
    out_path = os.path.join(D.EP, "output", "ep01_final_v3.mp4")
    if preview:
        n_frames = int(preview * D.FPS)
        out_path = os.path.join(D.EP, "output", "preview_v3.mp4")
    cmd = [D.FF, "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(D.FPS), "-i", "-",
           "-i", audio, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
           "-shortest", "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    t0 = time.time()
    for f in range(n_frames):
        img = render_frame(f / D.FPS)
        if img.mode != "RGB" or img.size != (W, H):
            img = img.convert("RGB").resize((W, H))
        proc.stdin.write(np_bytes(img))
        if f % 300 == 0:
            el = time.time() - t0
            fps_r = f / max(el, 0.001)
            eta = (n_frames - f) / max(fps_r, 0.01)
            print(f"frame {f}/{n_frames}  {fps_r:.1f} fps  eta {eta/60:.1f} min", flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode()
    rc = proc.wait()
    print("ffmpeg rc:", rc, err[-400:] if rc else "OK")
    print("output:", out_path)

def np_bytes(img):
    import numpy as np
    return np.asarray(img, dtype="uint8").tobytes()

if __name__ == "__main__":
    main()
