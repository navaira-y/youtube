"""
anim.py — procedural 2D character animation engine.

Characters are RIGGED SKELETONS drawn every frame from pose data:
  - joints + IK limbs (hands/feet can target world points -> grab, point, walk)
  - face is drawn in HEAD-LOCAL coordinates and rotates with the head, so the
    mouth/eyes/brows are永远 attached (no anchor estimation, ever)
  - viseme mouth shapes driven by the voiceover envelope
  - keyframed poses with easing + additive idle (breath, blink, bounce)
  - camera keyframes (push, pan, crash-zoom, shake) over a world layer
  - particle system for frame-by-frame effects (milk arc, sweat, debris)
  - impact frames, speed lines, squash & stretch

All coordinates are 1x "world" units; drawing happens on a 2x supersampled
layer which the camera crops/resizes to 1920x1080.
"""
import math, random
from PIL import Image, ImageDraw, ImageFont

SS = 2
W, H = 1920, 1080
WORLD_W, WORLD_H = 2400, 1350
OUT = (20, 24, 33)
CREAM = (247, 239, 226)

# ---------------------------------------------------------------- math

def lerp(a, b, t):
    return a + (b - a) * t

def ease_io(t):
    return t * t * (3 - 2 * t)

def ease_out(t):
    return 1 - (1 - t) ** 3

def ease_in(t):
    return t * t * t

EASES = {"io": ease_io, "out": ease_out, "in": ease_in, "lin": lambda t: t}

def rot(p, deg, pivot=(0.0, 0.0)):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    x, y = p[0] - pivot[0], p[1] - pivot[1]
    return (pivot[0] + x * c - y * s, pivot[1] + x * s + y * c)

def clamp(v, a, b):
    return a if v < a else (b if v > b else v)

def solve_ik(sx, sy, tx, ty, l1, l2, pole=1.0):
    """2-bone IK: shoulder -> (elbow) -> target. Returns elbow point."""
    dx, dy = tx - sx, ty - sy
    d = math.hypot(dx, dy)
    d = clamp(d, abs(l1 - l2) + 0.5, l1 + l2 - 0.5)
    base = math.atan2(dy, dx)
    cosA = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    A = math.acos(clamp(cosA, -1, 1))
    ang = base + pole * A
    return (sx + math.cos(ang) * l1, sy + math.sin(ang) * l1)

# ---------------------------------------------------------------- pose tracks

def _lerp_val(a, b, t):
    if a is None and b is None:
        return None
    if a is None:
        return b if t > 0.3 else None
    if b is None:
        return a if t < 0.7 else None
    if isinstance(a, dict):
        return {k: _lerp_val(a[k], b[k], t) for k in a if k in b}
    if isinstance(a, tuple) and a and isinstance(a[0], str):
        # enum tuple e.g. ("wide", 0.7): shape steps, scalar lerps
        shape = a[0] if t < 0.55 else b[0]
        return (shape,) + tuple(_lerp_val(x, y, t) for x, y in zip(a[1:], b[1:]))
    if isinstance(a, (tuple, list)):
        return tuple(_lerp_val(x, y, t) for x, y in zip(a, b))
    if isinstance(a, bool) or isinstance(b, str) or isinstance(a, str):
        return a if t < 0.5 else b
    return lerp(a, b, t)

class Track:
    """Keyframed pose track: keys = [(t, pose_dict, ease_name)]"""
    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])

    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return dict(ks[0][1])
        if t >= ks[-1][0]:
            return dict(ks[-1][1])
        for i in range(len(ks) - 1):
            t0, p0, e0 = ks[i]
            t1, p1, _ = ks[i + 1]
            if t0 <= t < t1:
                u = (t - t0) / max(1e-6, t1 - t0)
                u = EASES.get(e0, ease_io)(u)
                return _lerp_val(p0, p1, u)
        return dict(ks[-1][1])

# ---------------------------------------------------------------- characters

CHARS = {
    "you": dict(
        skin=(247, 214, 178), hair=(46, 40, 38), top=(238, 118, 58),
        bottom=(46, 58, 92), shoes=(242, 240, 234), dark_top=(196, 92, 44),
        dark_bottom=(36, 46, 74), hair_style="messy", teeth=True, head_r=74),
    "sam": dict(
        skin=(233, 196, 158), hair=(35, 32, 30), top=(63, 191, 168),
        bottom=(60, 66, 78), shoes=(250, 214, 90), dark_top=(48, 150, 130),
        dark_bottom=(46, 52, 62), hair_style="cap", teeth=False, head_r=68),
    "harlow": dict(
        skin=(240, 205, 170), hair=(150, 146, 140), top=(122, 104, 86),
        bottom=(78, 70, 62), shoes=(60, 52, 46), dark_top=(96, 82, 68),
        dark_bottom=(60, 54, 48), hair_style="side", beard=True, glasses=True,
        head_r=78),
    "jessica": dict(
        skin=(250, 220, 190), hair=(112, 68, 44), top=(255, 107, 94),
        bottom=(52, 60, 96), shoes=(255, 255, 255), dark_top=(214, 84, 74),
        dark_bottom=(42, 50, 80), hair_style="long", teeth=False, head_r=72),
    "mom": dict(
        skin=(244, 208, 172), hair=(70, 52, 44), top=(168, 108, 190),
        bottom=(70, 64, 84), shoes=(90, 70, 60), dark_top=(134, 86, 154),
        dark_bottom=(56, 52, 68), hair_style="bun", teeth=False, head_r=70),
}

# proportions (funny, top-heavy)
TORSO, UPPER, FORE, THIGH, SHIN = 112, 74, 66, 74, 68
SH_W, HIP_W = 76, 54
ARM_W, LEG_W = 26, 30
HAND_R, HEAD_OFF = 15, 20
FEET_Y = THIGH + SHIN + 14   # pelvis -> ground

BASE_POSE = dict(
    root=(1200.0, 800.0), facing=1, spine=0.0, head=0.0, squash=0.0,
    armL=dict(sh=8.0, el=10.0), armR=dict(sh=8.0, el=10.0),
    handL=None, handR=None,
    legL=dict(hip=4.0, knee=3.0), legR=dict(hip=-4.0, knee=3.0),
    footL=None, footR=None,
    face=dict(blink=0.0, brow=0.0, brow_ang=0.0, pupil=(0.0, 0.0),
              mouth=("mid", 0.35), sweat=0.0, gaze=None),
    bounce=0.0, tilt=0.0,
)

def merge_pose(**kw):
    p = {k: (dict(v) if isinstance(v, dict) else v) for k, v in BASE_POSE.items()}
    for k, v in kw.items():
        if isinstance(v, dict) and isinstance(p.get(k), dict):
            p[k] = {**p[k], **v}
        else:
            p[k] = v
    return p

# ---------------------------------------------------------------- drawing prims

def cap(d, p0, p1, w, fill, ow=5, outline=OUT):
    """Outlined capsule (limb/torso)."""
    ss = SS
    owid = int((w + ow * 2) * ss)
    wid = int(w * ss)
    pts = [p0[0] * ss, p0[1] * ss, p1[0] * ss, p1[1] * ss]
    r = (w / 2 + ow) * ss
    for p in (p0, p1):
        d.ellipse([p[0] * ss - r, p[1] * ss - r, p[0] * ss + r, p[1] * ss + r], fill=outline)
    d.line(pts, fill=outline, width=owid, joint="curve")
    r2 = (w / 2) * ss
    for p in (p0, p1):
        d.ellipse([p[0] * ss - r2, p[1] * ss - r2, p[0] * ss + r2, p[1] * ss + r2], fill=fill)
    d.line(pts, fill=fill, width=wid, joint="curve")

def circle(d, c, r, fill, ow=5, outline=OUT):
    ss = SS
    ro = (r + ow) * ss
    d.ellipse([c[0] * ss - ro, c[1] * ss - ro, c[0] * ss + ro, c[1] * ss + ro], fill=outline)
    rr = r * ss
    d.ellipse([c[0] * ss - rr, c[1] * ss - rr, c[0] * ss + rr, c[1] * ss + rr], fill=fill)

def ell(d, cx, cy, rx, ry, fill, ow=0, outline=OUT):
    ss = SS
    if ow:
        ro_x, ro_y = (rx + ow) * ss, (ry + ow) * ss
        d.ellipse([cx * ss - ro_x, cy * ss - ro_y, cx * ss + ro_x, cy * ss + ro_y], fill=outline)
    rx, ry = rx * ss, ry * ss
    d.ellipse([cx * ss - rx, cy * ss - ry, cx * ss + rx, cy * ss + ry], fill=fill)

def poly(d, pts, fill, ow=5, outline=OUT):
    ss = SS
    p = [(x * ss, y * ss) for x, y in pts]
    if outline is not None and ow:
        d.polygon(p, fill=fill, outline=outline, width=int(ow * ss))
    else:
        d.polygon(p, fill=fill)

def line(d, p0, p1, col, w):
    ss = SS
    d.line([p0[0] * ss, p0[1] * ss, p1[0] * ss, p1[1] * ss], fill=col, width=int(w * ss), joint="curve")

# ---------------------------------------------------------------- face

def draw_face(d, spec, hx, hy, R, head_ang, face, facing):
    """Face drawn in head-local coords, rotated around neck pivot -> never detaches."""
    neck = (hx, hy + R * 0.95)
    def L(p):
        # local -> world (mirror x by facing, rotate by head angle)
        lp = (p[0] * facing, p[1])
        return rot((hx + lp[0], hy + lp[1]), head_ang, neck)

    blink = face.get("blink", 0.0)
    brow = face.get("brow", 0.0)
    bAng = face.get("brow_ang", 0.0)
    pup = face.get("pupil", (0.0, 0.0))
    mshape, mop = face.get("mouth", ("mid", 0.35))

    # eyes
    ex, ey, erx, ery = 0.36 * R, -0.10 * R, 0.21 * R, 0.25 * R * (1 - 0.9 * blink)
    for sx in (-1, 1):
        c = L((sx * ex, ey))
        if blink > 0.82:
            line(d, L((sx * ex - erx * 0.8, ey)), L((sx * ex + erx * 0.8, ey)), OUT, 5)
            continue
        ell(d, c[0], c[1], erx, ery * facing if False else ery, (255, 255, 255), ow=4)
        pr = 0.10 * R * (1 - 0.45 * blink)
        pc = L((sx * ex + pup[0], ey + pup[1] + blink * ery * 0.4))
        circle(d, pc, pr, OUT, ow=0, outline=OUT)
        circle(d, (pc[0] - pr * 0.25 * facing, pc[1] - pr * 0.3), pr * 0.32, (255, 255, 255), ow=0, outline=(255, 255, 255))

    # brows
    bw = 0.30 * R
    for sx in (-1, 1):
        y0 = -0.42 * R - brow * 0.12 * R + (bAng * sx * facing) * 0.10 * R
        p0 = L((sx * ex - bw * 0.5, y0 + (bAng * 0.06 * R) * sx * facing))
        p1 = L((sx * ex + bw * 0.5, y0 - (bAng * 0.06 * R) * sx * facing))
        line(d, p0, p1, spec["hair"] if spec["hair_style"] != "side" else (110, 106, 100), 8)

    # nose
    np_ = L((0.12 * R * facing, 0.13 * R))
    line(d, np_, (np_[0] + 10 * facing, np_[1] + 7), OUT, 5)

    # mouth (head-local -> world)
    mc = L((0.04 * R, 0.46 * R))
    draw_mouth(d, mc, R, head_ang * facing, mshape, mop, spec.get("teeth", False), facing)

    # sweat drop
    if face.get("sweat", 0.0) > 0.01:
        sc = L((0.85 * R, -0.55 * R))
        s = face["sweat"] * R * 0.3
        poly(d, [(sc[0], sc[1] - s * 1.6), (sc[0] + s * 0.7, sc[1]), (sc[0], sc[1] + s * 0.5),
                 (sc[0] - s * 0.7, sc[1])], (120, 200, 240), ow=3)

def draw_mouth(d, c, R, ang, shape, open_, teeth, facing):
    ss = SS
    a = math.radians(ang)
    ca, sa = math.cos(a), math.sin(a)
    def M(lx, ly):
        lx *= facing
        return ((c[0] + lx * ca - ly * sa) * ss, (c[1] + lx * sa + ly * ca) * ss)
    dark = (86, 34, 40)
    if shape in ("closed", "slight"):
        w = (0.30 if shape == "closed" else 0.24) * R * ss
        x, y = c[0] * ss, c[1] * ss
        pts = [(x - w, y), (x - w * 0.4, y + w * 0.34), (x + w * 0.4, y + w * 0.34), (x + w, y)]
        d.line(pts, fill=OUT, width=int(6 * ss), joint="curve")
        return
    wR = {"mid": 0.34, "wide": 0.46, "round": 0.26, "teeth": 0.46}.get(shape, 0.34) * R
    hR = max(3.0, open_ * {"mid": 0.30, "wide": 0.38, "round": 0.34, "teeth": 0.36}.get(shape, 0.3) * R)
    # rounded mouth opening via polygon (rotated)
    n = 14
    pts = []
    for i in range(n + 1):
        th = math.pi * i / n
        pts.append(M(-wR * math.cos(th), -hR * math.sin(th) * 0.2 - hR * math.sin(th)))
    for i in range(n + 1):
        th = math.pi + math.pi * i / n
        pts.append(M(-wR * math.cos(th), -hR * math.sin(th) * 0.2 - hR * math.sin(th)))
    d.polygon(pts, fill=dark, outline=OUT, width=int(5 * ss))
    if teeth and open_ > 0.3 and shape in ("wide", "teeth", "mid"):
        t0 = M(-wR * 0.82, -hR * 0.92)
        t1 = M(wR * 0.82, -hR * 0.92)
        t2 = M(wR * 0.7, -hR * 0.25)
        t3 = M(-wR * 0.7, -hR * 0.25)
        d.polygon([t0, t1, t2, t3], fill=(255, 255, 255), outline=OUT, width=int(3 * ss))
        if shape in ("teeth", "wide"):
            mid = M(0, -hR * 0.9)
            mid2 = M(0, -hR * 0.28)
            d.line([mid, mid2], fill=OUT, width=int(3 * ss))

def draw_hair(d, spec, hx, hy, R, head_ang, facing, behind=True):
    style = spec["hair_style"]
    col = spec["hair"]
    neck = (hx, hy + R * 0.95)
    def L(p):
        lp = (p[0] * facing, p[1])
        return rot((hx + lp[0], hy + lp[1]), head_ang, neck)
    if style == "messy":
        if behind:
            # big spiky silhouette over the whole skull
            pts = []
            N = 12
            for i in range(N + 1):
                a = math.radians(160 + 220 * i / N)
                r = R * (1.30 if i % 2 == 0 else 1.52)
                pts.append((hx + math.cos(a) * r * facing, hy + math.sin(a) * r * 0.96 - R * 0.10))
            pts += [(hx + R * 1.12 * facing, hy + R * 0.30),
                    (hx - R * 1.12 * facing, hy + R * 0.30)]
            poly(d, pts, col, ow=5)
        else:
            # fringe spikes hanging over the forehead + two tall tufts
            for i in range(4):
                a1 = math.radians(198 + 36 * i)
                a2 = a1 + math.radians(30)
                am = (a1 + a2) / 2
                b1 = (hx + math.cos(a1) * R * 1.04 * facing, hy + math.sin(a1) * R * 1.04)
                b2 = (hx + math.cos(a2) * R * 1.04 * facing, hy + math.sin(a2) * R * 1.04)
                tipx = hx + math.cos(am) * R * 1.04 * facing
                tipy = hy + math.sin(am) * R * 1.04
                tipx = hx + (tipx - hx) * 0.45
                tipy = hy + (tipy - hy) * 0.45 + R * 0.10
                poly(d, [b1, (tipx, tipy), b2], col, ow=4)
            for aa in (236, 300):
                a1 = math.radians(aa)
                a2 = a1 + math.radians(26)
                b1 = (hx + math.cos(a1) * R * 1.0 * facing, hy + math.sin(a1) * R * 1.0)
                b2 = (hx + math.cos(a2) * R * 1.0 * facing, hy + math.sin(a2) * R * 1.0)
                am = (a1 + a2) / 2
                tip = (hx + math.cos(am) * R * 1.85 * facing, hy + math.sin(am) * R * 1.75)
                poly(d, [b1, tip, b2], col, ow=4)
    elif style == "cap":
        if behind:
            # slight back-of-head rim so the silhouette isn't bare
            pts = []
            for i in range(9):
                a = math.radians(200 + 140 * i / 8)
                pts.append((hx + math.cos(a) * R * 1.10 * facing, hy + math.sin(a) * R * 1.10 - R * 0.10))
            poly(d, pts, col, ow=4)
        else:
            # dome sitting ON the head (front pass, above the eyes)
            pts = []
            for i in range(13):
                a = math.radians(192 + 156 * i / 12)
                pts.append((hx + math.cos(a) * R * 1.30 * facing, hy + math.sin(a) * R * 1.30 - R * 0.18))
            poly(d, pts, col, ow=5)
            # button on top
            circle(d, (hx, hy - R * 1.44), R * 0.14, col, ow=4)
            # brim toward facing side
            poly(d, [L((0.2 * R, -0.60 * R)), L((1.62 * R, -0.50 * R)),
                     L((1.62 * R, -0.30 * R)), L((0.2 * R, -0.42 * R))], col, ow=4)
    elif style == "long":
        if behind:
            pts = [L((-R * 1.1, -R * 0.4)), L((-R * 0.5, -R * 1.15)), L((R * 0.5, -R * 1.15)),
                   L((R * 1.1, -R * 0.4)), L((R * 1.25, R * 1.5)), L((R * 0.75, R * 1.7)),
                   L((R * 0.85, R * 0.2)), L((-R * 0.85, R * 0.2)), L((-R * 0.75, R * 1.7)),
                   L((-R * 1.25, R * 1.5))]
            poly(d, pts, col, ow=5)
        else:
            poly(d, [L((-R * 1.0, -R * 0.55)), L((-R * 0.1, -R * 1.08)), L((R * 0.2, -R * 1.05)),
                     L((-R * 0.35, -R * 0.6))], col, ow=4)
    elif style == "side":
        if behind:
            pts = []
            for i in range(13):
                a = math.radians(180 + 180 * i / 12)
                pts.append((hx + math.cos(a) * R * 1.16 * facing, hy + math.sin(a) * R * 1.16 - R * 0.06))
            pts += [(hx + R * 1.1 * facing, hy - R * 0.30), (hx - R * 1.1 * facing, hy - R * 0.30)]
            poly(d, pts, col, ow=5)
        else:
            poly(d, [L((-R * 0.95, -R * 0.68)), L((R * 0.7, -R * 1.02)), L((R * 0.95, -R * 0.78)),
                     L((R * 0.2, -R * 0.72)), L((-R * 0.3, -R * 0.55))], col, ow=4)
    elif style == "bun":
        if behind:
            circle(d, L((0, -R * 1.25)), R * 0.42, col, ow=5)
            pts = [L((-R * 1.02, -R * 0.3)), L((-R * 0.85, -R * 1.0)), L((0, -R * 1.12)),
                   L((R * 0.85, -R * 1.0)), L((R * 1.02, -R * 0.3))]
            poly(d, pts, col, ow=5)
    if not behind and spec.get("beard"):
        pts = [L((-R * 0.92, R * 0.15)), L((-R * 0.8, R * 0.85)), L((0, R * 1.12)),
               L((R * 0.8, R * 0.85)), L((R * 0.92, R * 0.15)), L((R * 0.6, R * 0.55)),
               L((0, R * 0.62)), L((-R * 0.6, R * 0.55))]
        poly(d, pts, col, ow=4)
    if not behind and spec.get("glasses"):
        for sx in (-1, 1):
            c = L((sx * 0.36 * R, -0.10 * R))
            rr = 0.30 * R * SS
            d.ellipse([c[0] * SS - rr, c[1] * SS - rr, c[0] * SS + rr, c[1] * SS + rr],
                      outline=OUT, width=int(5 * SS))
        p0 = L((-0.08 * R, -0.10 * R)); p1 = L((0.08 * R, -0.10 * R))
        line(d, p0, p1, OUT, 5)

# ---------------------------------------------------------------- character

def draw_character(img, key, pose, t, blink_times=(), seed=0):
    d = ImageDraw.Draw(img)
    spec = CHARS[key]
    R = spec["head_r"]
    f = pose.get("facing", 1)
    rx, ry = pose["root"]
    sq = pose.get("squash", 0.0)
    by = pose.get("bounce", 0.0)
    # squash & stretch around pelvis
    sy = 1 - 0.16 * sq
    sx = 1 + 0.11 * sq

    def W(lx, ly):
        return (rx + lx * f * sx, ry + ly * sy + by)

    spine_a = pose.get("spine", 0.0)
    up = (math.sin(math.radians(spine_a)) , -math.cos(math.radians(spine_a)))
    pelvis = W(0, 0)
    chest = W(up[0] * TORSO, up[1] * TORSO)
    head_a = pose.get("head", 0.0) + pose.get("tilt", 0.0)
    neck_dir = (math.sin(math.radians(spine_a + head_a)), -math.cos(math.radians(spine_a + head_a)))
    hc = (chest[0] + neck_dir[0] * (R * 0.55 + HEAD_OFF) * f * 0 + neck_dir[0] * (R * 0.5 + HEAD_OFF),
          chest[1] + neck_dir[1] * (R * 0.5 + HEAD_OFF))

    # blink (additive to face keyframes)
    blink = pose["face"].get("blink", 0.0)
    for bt in blink_times:
        dt = t - bt
        if 0 <= dt < 0.13:
            blink = max(blink, 1.0 if dt > 0.05 else dt / 0.05)
    face = dict(pose["face"])
    face["blink"] = blink

    # gaze -> pupil offset
    gz = face.get("gaze")
    if gz:
        gx, gy = gz
        dx, dy = gx - hc[0], gy - hc[1]
        m = math.hypot(dx, dy) or 1
        face["pupil"] = (clamp(dx / m, -1, 1) * R * 0.10, clamp(dy / m, -1, 1) * R * 0.10)

    # arms: IK if hand target given
    shL = W(-SH_W / 2 * 0 + up[0] * 0 - SH_W / 2 + up[0] * 6, up[1] * TORSO - 4)
    shR = W(SH_W / 2 + up[0] * 6, up[1] * TORSO - 4)
    shL = W(up[0] * TORSO * 0.98 - SH_W / 2, up[1] * TORSO * 0.98)
    shR = W(up[0] * TORSO * 0.98 + SH_W / 2, up[1] * TORSO * 0.98)

    def arm_pts(side, hand_target, a):
        sh = shL if side < 0 else shR
        if hand_target:
            tx, ty = hand_target
            dx, dy = tx - sh[0], ty - sh[1]
            dd = math.hypot(dx, dy) or 1
            maxr = UPPER + FORE - 2
            if dd > maxr:
                tx, ty = sh[0] + dx / dd * maxr, sh[1] + dy / dd * maxr
            el = solve_ik(sh[0], sh[1], tx, ty, UPPER, FORE, pole=1.0 * f * (1 if side > 0 else 0.6))
            wr = (tx, ty)
        else:
            a1 = math.radians(a["sh"] * (1 if side > 0 else -1) * f)
            el = (sh[0] + math.sin(a1) * UPPER * f, sh[1] + math.cos(a1) * UPPER)
            a2 = math.radians((a["sh"] + a["el"]) * (1 if side > 0 else -1) * f)
            wr = (el[0] + math.sin(a2) * FORE * f, el[1] + math.cos(a2) * FORE)
        return el, wr

    elL, wrL = arm_pts(-1, pose.get("handL"), pose["armL"])
    elR, wrR = arm_pts(1, pose.get("handR"), pose["armR"])

    # legs
    hipL = W(-HIP_W / 2, 0)
    hipR = W(HIP_W / 2, 0)

    def leg_pts(side, foot_target, a):
        hip = hipL if side < 0 else hipR
        if foot_target:
            tx, ty = foot_target
            dx, dy = tx - hip[0], ty - hip[1]
            dd = math.hypot(dx, dy) or 1
            maxr = THIGH + SHIN - 2
            if dd > maxr:
                tx, ty = hip[0] + dx / dd * maxr, hip[1] + dy / dd * maxr
            kn = solve_ik(hip[0], hip[1], tx, ty, THIGH, SHIN, pole=-1.0 * f)
            ft = (tx, ty)
        else:
            a1 = math.radians(a["hip"] * f)
            kn = (hip[0] + math.sin(a1) * THIGH * f, hip[1] + math.cos(a1) * THIGH)
            a2 = math.radians((a["hip"] + a["knee"]) * f)
            ft = (kn[0] + math.sin(a2) * SHIN * f, kn[1] + math.cos(a2) * SHIN)
        return kn, ft

    knL, ftL = leg_pts(-1, pose.get("footL"), pose["legL"])
    knR, ftR = leg_pts(1, pose.get("footR"), pose["legR"])

    dark = lambda c: tuple(int(v * 0.78) for v in c)

    # ---- back limbs (darker)
    cap(d, shL, elL, ARM_W, dark(spec["top"]))
    cap(d, elL, wrL, ARM_W - 3, dark(spec["skin"]))
    circle(d, wrL, HAND_R - 2, dark(spec["skin"]), ow=4)
    cap(d, hipL, knL, LEG_W, dark(spec["bottom"]))
    cap(d, knL, ftL, LEG_W - 4, dark(spec["bottom"]))
    ell(d, ftL[0] + 6 * f, ftL[1] + 6, 26, 13, dark(spec["shoes"]), ow=4)

    # ---- torso
    cap(d, pelvis, chest, SH_W - 6, spec["top"], ow=6)
    # hoodie details
    zip0 = (lerp(pelvis[0], chest[0], 0.15), lerp(pelvis[1], chest[1], 0.15))
    zip1 = (lerp(pelvis[0], chest[0], 0.85), lerp(pelvis[1], chest[1], 0.85))
    line(d, zip0, zip1, dark(spec["top"]), 5)
    # neck
    cap(d, chest, (hc[0], hc[1] + R * 0.55), 24, spec["skin"], ow=4)

    # ---- front limbs
    cap(d, hipR, knR, LEG_W, spec["bottom"])
    cap(d, knR, ftR, LEG_W - 4, spec["bottom"])
    ell(d, ftR[0] + 6 * f, ftR[1] + 6, 27, 14, spec["shoes"], ow=4)
    cap(d, shR, elR, ARM_W, spec["top"])
    cap(d, elR, wrR, ARM_W - 3, spec["skin"])
    circle(d, wrR, HAND_R, spec["skin"], ow=4)

    # ---- head
    draw_hair(d, spec, hc[0], hc[1], R, head_a, f, behind=True)
    circle(d, hc, R, spec["skin"], ow=6)
    draw_face(d, spec, hc[0], hc[1], R, head_a, face, f)
    draw_hair(d, spec, hc[0], hc[1], R, head_a, f, behind=False)
    if spec.get("glasses"):
        pass  # drawn in behind pass over eyes? draw again on top for clarity
    return dict(chest=chest, head=hc, pelvis=pelvis, handR=wrR, handL=wrL)

# ---------------------------------------------------------------- camera

class Camera:
    """keys: [(t, dict(cx, cy, zoom), ease)] world coords, zoom 1 = 1920x1080 window"""
    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])

    def at(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return dict(ks[0][1])
        if t >= ks[-1][0]:
            return dict(ks[-1][1])
        for i in range(len(ks) - 1):
            t0, c0, e0 = ks[i]
            t1, c1, _ = ks[i + 1]
            if t0 <= t < t1:
                u = EASES.get(e0, ease_io)((t - t0) / max(1e-6, t1 - t0))
                return {k: lerp(c0[k], c1[k], u) for k in c0}
        return dict(ks[-1][1])

def make_world(bg_img):
    """Upscale flat bg art to the full supersampled world."""
    return bg_img.convert("RGBA").resize((WORLD_W * SS, WORLD_H * SS), Image.LANCZOS)

def camera_crop(world2, cam, shake=(0.0, 0.0)):
    cx, cy, z = cam["cx"] + shake[0], cam["cy"] + shake[1], cam["zoom"]
    cw, ch = W / z, H / z
    box = ((cx - cw / 2) * SS, (cy - ch / 2) * SS,
           (cx + cw / 2) * SS, (cy + ch / 2) * SS)
    box = tuple(int(v) for v in box)
    # clamp inside world
    box = (max(0, box[0]), max(0, box[1]),
           min(WORLD_W * SS, box[2]), min(WORLD_H * SS, box[3]))
    im = world2.crop(box)
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im.convert("RGB")

# ---------------------------------------------------------------- particles / fx

class Particles:
    def __init__(self):
        self.ps = []

    def burst(self, x, y, n, col, speed=420, spread=math.pi * 2, dir_a=-math.pi / 2,
              grav=1400, r=(5, 14), life=1.6, seed=0):
        rnd = random.Random(seed)
        for i in range(n):
            a = dir_a + (rnd.random() - 0.5) * spread
            sp = speed * (0.45 + rnd.random())
            rr = lerp(r[0], r[1], rnd.random())
            self.ps.append(dict(x=x, y=y, vx=math.cos(a) * sp, vy=math.sin(a) * sp,
                                r=rr, col=col, grav=grav, life=life * (0.6 + rnd.random() * 0.6), age=0.0))

    def step(self, dt):
        for p in self.ps:
            p["age"] += dt
            p["vy"] += p["grav"] * dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
        self.ps = [p for p in self.ps if p["age"] < p["life"]]

    def draw(self, d):
        for p in self.ps:
            a = clamp(1 - p["age"] / p["life"], 0, 1)
            col = p["col"] if a > 0.35 else tuple(int(c * a / 0.35) for c in p["col"])
            r = p["r"] * (0.6 + 0.4 * a)
            rr = r * SS
            d.ellipse([p["x"] * SS - rr, p["y"] * SS - rr, p["x"] * SS + rr, p["y"] * SS + rr],
                      fill=col)

def flash_fx(img, strength):
    if strength <= 0:
        return
    ov = Image.new("RGB", img.size, (255, 255, 255))
    img.paste(ov, (0, 0), None)

def speed_lines(d, cx, cy, n=18, col=(255, 255, 255), alpha=180, seed=1, r0=430, r1=1200):
    rnd = random.Random(seed)
    for i in range(n):
        a = rnd.random() * math.pi * 2
        x0 = cx + math.cos(a) * r0 * (0.8 + rnd.random() * 0.4)
        y0 = cy + math.sin(a) * r0 * (0.8 + rnd.random() * 0.4)
        x1 = cx + math.cos(a) * r1
        y1 = cy + math.sin(a) * r1
        d.line([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=col + (alpha,), width=int(6 * SS))

def text_cream(d1x, xy, text, size, anchor="la", stroke=5, col=CREAM, ink=OUT):
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except Exception:
        f = ImageFont.load_default()
    d1x.text(xy, text, font=f, fill=col, anchor=anchor,
             stroke_width=stroke, stroke_fill=ink)

# ---------------------------------------------------------------- lip-sync

def envelope(wav_path, hop_s=0.01, win_s=0.03):
    """Returns (times, env) normalized 0..1 with attack smoothing."""
    import wave
    import numpy as np
    with wave.open(wav_path) as w:
        sr = w.getframerate()
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float)
        if w.getnchannels() == 2:
            a = a.reshape(-1, 2).mean(axis=1)
    hop, win = int(sr * hop_s), int(sr * win_s)
    n = max(1, (len(a) - win) // hop)
    env = np.zeros(n)
    for i in range(n):
        seg = a[i * hop:i * hop + win]
        env[i] = np.sqrt((seg ** 2).mean()) if len(seg) else 0
    env = env / (np.percentile(env, 97) + 1e-6)
    env = np.clip(env, 0, 1.25)
    # smooth (attack fast, decay slow)
    out = np.zeros_like(env)
    cur = 0.0
    for i, v in enumerate(env):
        cur = v if v > cur else cur + (v - cur) * 0.18
        out[i] = cur
    return out, hop_s

class LipSync:
    """Mouth open amount + viseme shape from the VO envelope."""
    def __init__(self, wav_path):
        self.env, self.hop = envelope(wav_path)
        self.shape = "closed"
        self.next_switch = 0.0

    def at(self, t):
        i = int(t / self.hop)
        e = float(self.env[min(i, len(self.env) - 1)]) if len(self.env) else 0.0
        open_ = clamp((e - 0.10) * 1.9, 0.0, 1.0)
        if t >= self.next_switch:
            rnd = random.Random(int(t * 7.7) + 3)
            if open_ < 0.12:
                self.shape = rnd.choice(["closed", "closed", "slight"])
            elif open_ < 0.45:
                self.shape = rnd.choice(["mid", "mid", "slight", "round"])
            else:
                self.shape = rnd.choice(["wide", "wide", "teeth", "mid", "round"])
            self.next_switch = t + (0.07 + rnd.random() * 0.07)
        return open_, self.shape
