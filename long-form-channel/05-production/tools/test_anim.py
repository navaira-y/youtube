"""
test_anim.py — vertical slice proving the new rig pipeline:
full-body acting, IK hands grabbing an object, frame-by-frame milk particles,
lip-sync from the real VO, camera moves, impact frame, captions.

Scene: EP02 opening gag (sandwich -> shoe -> tray of chocolate milk -> launch)
Audio: first 14s of ep02/vo/scene02.wav (voice-04).
"""
import sys, os, math, subprocess, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import anim
from anim import (Track, Camera, merge_pose, draw_character, make_world,
                  camera_crop, Particles, LipSync, speed_lines, text_cream,
                  W, H, SS, OUT, CREAM, lerp, clamp, ease_io, ease_out)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
EP = os.path.join(ROOT, "long-form-channel/05-production/ep02")
OUTDIR = os.path.join(ROOT, "long-form-channel/05-production/ep01/output")
VO = os.path.join(EP, "vo/scene02.wav")
VO14 = "/tmp/test_vo14.wav"
MP4 = os.path.join(OUTDIR, "anim_test.mp4")
DUR = 14.0
FPS = 30
GROUND = 1010.0

# trim VO to 14s
subprocess.run(["ffmpeg", "-y", "-v", "error", "-t", str(DUR), "-i", VO, VO14],
               check=True, capture_output=True) if False else None
import imageio_ffmpeg
ff = imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([ff, "-y", "-v", "error", "-t", str(DUR), "-i", VO, VO14], check=True)

lip = LipSync(VO14)

# ---------------------------------------------------------------- world bg
bg = Image.open(os.path.join(ROOT, "long-form-channel/05-production/ep01/bg_flat/cafeteria.png"))
world_bg = make_world(bg)

def draw_table(d):
    """Foreground lunch table in world coords."""
    x0, x1, y = 1040, 1560, 940
    # legs
    for lx in (x0 + 30, x1 - 30):
        d.rectangle([(lx - 12) * SS, y * SS, (lx + 12) * SS, (GROUND + 8) * SS],
                    fill=(150, 110, 70), outline=OUT, width=int(5 * SS))
    # top
    d.rounded_rectangle([x0 * SS, (y - 26) * SS, x1 * SS, (y + 14) * SS],
                        radius=14 * SS, fill=(224, 170, 110), outline=OUT, width=int(6 * SS))

def draw_shoe(d, x, y):
    d.rounded_rectangle([(x - 44) * SS, (y - 22) * SS, (x + 52) * SS, (y + 6) * SS],
                        radius=12 * SS, fill=(70, 90, 140), outline=OUT, width=int(5 * SS))
    d.rounded_rectangle([(x + 20) * SS, (y - 34) * SS, (x + 54) * SS, (y + 4) * SS],
                        radius=10 * SS, fill=(70, 90, 140), outline=OUT, width=int(5 * SS))

def draw_tray(d, x, y, ang, with_milk=True):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(lx, ly):
        return ((x + lx * ca - ly * sa) * SS, (y + lx * sa + ly * ca) * SS)
    pts = [P(-70, -26), P(70, -26), P(70, 26), P(-70, 26)]
    d.polygon(pts, fill=(190, 196, 205), outline=OUT, width=int(6 * SS))
    if with_milk:
        m = [P(-56, -14), P(56, -14), P(56, 14), P(-56, 14)]
        d.polygon(m, fill=(148, 92, 58), outline=OUT, width=int(4 * SS))

# ---------------------------------------------------------------- direction
GROUND_Y = GROUND
ROOT_Y = GROUND_Y - anim.FEET_Y

you_keys = [
    (0.0, merge_pose(root=(980, ROOT_Y), facing=1, spine=4, head=-2,
        armR=dict(sh=35, el=55), armL=dict(sh=-8, el=14),
        face=dict(mouth=("mid", 0.3), brow=0.1)), "lin"),
    (1.4, merge_pose(root=(980, ROOT_Y), facing=1, spine=2, head=3,
        armR=dict(sh=55, el=40), armL=dict(sh=-14, el=20),
        face=dict(mouth=("wide", 0.5), brow=0.2)), "io"),
    (3.0, merge_pose(root=(985, ROOT_Y), facing=1, spine=-3, head=-4,
        armR=dict(sh=20, el=70), armL=dict(sh=20, el=30), handL=(1080, 850),
        face=dict(mouth=("mid", 0.45), brow=0.0)), "io"),
    (4.6, merge_pose(root=(980, ROOT_Y), facing=1, spine=5, head=4,
        armR=dict(sh=62, el=30), armL=dict(sh=-6, el=16),
        face=dict(mouth=("wide", 0.6), brow=0.3)), "io"),
    (6.4, merge_pose(root=(978, ROOT_Y), facing=1, spine=2, head=0,
        armR=dict(sh=30, el=50), armL=dict(sh=-10, el=18),
        face=dict(mouth=("mid", 0.35), brow=0.1)), "io"),
    # 7.0 "stand up to act it out" -> lean back, arms wind up
    (7.6, merge_pose(root=(975, ROOT_Y - 6), facing=1, spine=-10, head=-8,
        armR=dict(sh=-30, el=40), armL=dict(sh=-40, el=30),
        face=dict(mouth=("wide", 0.7), brow=0.5)), "out"),
    # 8.6 grab "shoe" -> reach down to table
    (9.2, merge_pose(root=(1000, ROOT_Y + 4), facing=1, spine=18, head=10,
        armR=dict(sh=10, el=10), handR=(1150, 900), armL=dict(sh=25, el=35),
        face=dict(mouth=("mid", 0.5), brow=0.3)), "io"),
    # 9.8 punchline: it's a tray — hold it up, smug
    (10.4, merge_pose(root=(1005, ROOT_Y), facing=1, spine=-4, head=-4,
        armR=dict(sh=10, el=10), handR=(1180, 820), armL=dict(sh=-20, el=40),
        face=dict(mouth=("closed", 0.0), brow=0.6, pupil=(6, 2))), "io"),
    (11.2, merge_pose(root=(1002, ROOT_Y), facing=1, spine=2, head=2,
        armR=dict(sh=10, el=10), handR=(1180, 815), armL=dict(sh=-15, el=30),
        face=dict(mouth=("round", 0.6), brow=0.3)), "lin"),
    # 11.6 LAUNCH: full throw, stretch
    (11.75, merge_pose(root=(1010, ROOT_Y + 8), facing=1, spine=-16, head=-12, squash=-0.5,
        armR=dict(sh=10, el=10), handR=(1420, 700), armL=dict(sh=-60, el=20),
        face=dict(mouth=("wide", 1.0), brow=0.8)), "out"),
    (12.3, merge_pose(root=(1005, ROOT_Y), facing=1, spine=-6, head=-4,
        armR=dict(sh=75, el=15), armL=dict(sh=-45, el=25),
        face=dict(mouth=("wide", 0.9), brow=0.7)), "io"),
    (13.4, merge_pose(root=(1000, ROOT_Y), facing=1, spine=2, head=2,
        armR=dict(sh=40, el=45), armL=dict(sh=-15, el=25),
        face=dict(mouth=("wide", 0.5), brow=0.4)), "io"),
    (14.0, merge_pose(root=(1000, ROOT_Y), facing=1, spine=3, head=3,
        armR=dict(sh=35, el=50), armL=dict(sh=-10, el=20),
        face=dict(mouth=("mid", 0.4), brow=0.2)), "lin"),
]

sam_keys = [
    (0.0, merge_pose(root=(1500, ROOT_Y), facing=-1, spine=0, head=2,
        armL=dict(sh=12, el=18), armR=dict(sh=8, el=12),
        face=dict(mouth=("closed", 0), brow=0)), "lin"),
    (2.2, merge_pose(root=(1502, ROOT_Y), facing=-1, spine=-2, head=6,
        armL=dict(sh=18, el=24), armR=dict(sh=6, el=14),
        face=dict(mouth=("slight", 0.2), brow=0.1)), "io"),   # nod
    (4.4, merge_pose(root=(1500, ROOT_Y), facing=-1, spine=1, head=1,
        armL=dict(sh=10, el=16), armR=dict(sh=10, el=14),
        face=dict(mouth=("closed", 0), brow=0)), "io"),
    (6.8, merge_pose(root=(1503, ROOT_Y), facing=-1, spine=-1, head=4,
        armL=dict(sh=16, el=22), armR=dict(sh=8, el=12),
        face=dict(mouth=("slight", 0.25), brow=0.15)), "io"),
    (9.6, merge_pose(root=(1505, ROOT_Y), facing=-1, spine=3, head=-2,
        armL=dict(sh=10, el=16), armR=dict(sh=12, el=16),
        face=dict(mouth=("mid", 0.35), brow=0.3)), "io"),
    # 11.6 shocked jump back
    (11.8, merge_pose(root=(1560, ROOT_Y - 26), facing=-1, spine=-12, head=-8,
        armL=dict(sh=-50, el=30), armR=dict(sh=-45, el=28),
        face=dict(mouth=("round", 1.0), brow=0.9, sweat=1.0)), "out"),
    (12.4, merge_pose(root=(1545, ROOT_Y), facing=-1, spine=-4, head=-4,
        armL=dict(sh=-30, el=24), armR=dict(sh=-25, el=20),
        face=dict(mouth=("wide", 0.8), brow=0.8, sweat=1.0)), "io"),
    (14.0, merge_pose(root=(1540, ROOT_Y), facing=-1, spine=0, head=0,
        armL=dict(sh=-10, el=18), armR=dict(sh=-8, el=16),
        face=dict(mouth=("wide", 0.5), brow=0.5, sweat=0.6)), "lin"),
]

you_t = Track(you_keys)
sam_t = Track(sam_keys)

cam = Camera([
    (0.0, dict(cx=1240, cy=800, zoom=1.16), "lin"),
    (6.8, dict(cx=1240, cy=790, zoom=1.22), "io"),
    (7.4, dict(cx=1230, cy=770, zoom=1.02), "out"),      # widen for stand-up
    (11.4, dict(cx=1250, cy=780, zoom=1.06), "io"),
    (12.6, dict(cx=1500, cy=720, zoom=1.10), "out"),      # follow tray
    (14.0, dict(cx=1650, cy=700, zoom=1.14), "io"),
])

# blinks
rnd = random.Random(4)
def blinks(seed, n=6):
    r = random.Random(seed)
    out, t = [], 0.6
    while t < DUR:
        out.append(t)
        t += 1.8 + r.random() * 2.4
    return out
you_blink, sam_blink = blinks(1), blinks(2)

parts = Particles()

CAPTIONS = [
    (0.0, 4.4, "It starts with a sandwich. You're at lunch, sitting with Sam,"),
    (4.4, 7.6, "telling him the story about your neighbor's dog —"),
    (7.6, 9.9, "you stand up to act it out... you grab the shoe off the table."),
    (9.9, 11.6, "Except it's not a shoe. It's a tray. A tray full of chocolate milk."),
    (11.6, 14.0, "And in one smooth, beautiful motion, you launch the entire thing."),
]

def caption_at(t):
    for a, b, txt in CAPTIONS:
        if a <= t < b:
            return txt
    return None

# ---------------------------------------------------------------- render
def frame(t, f):
    world = world_bg.copy()
    d = ImageDraw.Draw(world)
    draw_table(d)

    # props: shoe until 9.7, then tray in hand / flying
    tray_x, tray_y, tray_ang = 1240, 905, 0
    flying = t >= 11.62
    if t < 9.7:
        draw_shoe(d, 1240, 905)
    elif not flying:
        # held: lift from table into YOU's hand
        if t < 10.4:
            u = clamp((t - 9.7) / 0.7, 0, 1)
            tray_x = lerp(1240, 1118, ease_out(u)); tray_y = lerp(905, 806, ease_out(u))
            tray_ang = lerp(0, -18, u)
        else:
            tray_x, tray_y, tray_ang = 1118, 806 + 3 * math.sin(t * 2.2), -14 + 4 * math.sin(t * 2.2)
        draw_tray(d, tray_x, tray_y, tray_ang, with_milk=t >= 10.1)

    # characters
    p_you = you_t.at(t)
    p_you["face"] = dict(p_you["face"])
    kf_m = p_you["face"]["mouth"]
    o, s = lip.at(t)
    # lip-sync drives speech; big keyframed acting (open >= 0.5) wins
    if kf_m[1] >= 0.5:
        pass
    else:
        p_you["face"]["mouth"] = (s, max(o, kf_m[1] * 0.5))
    p_you["gaze"] = (tray_x if t > 8.5 else 1300, tray_y if t > 8.5 else 840)
    # hand follows tray while held
    if 9.7 <= t < 11.62:
        p_you["handR"] = (1118, 806)
    draw_character(world, "you", p_you, t, blink_times=you_blink)

    p_sam = sam_t.at(t)
    p_sam["face"] = dict(p_sam["face"])
    p_sam["gaze"] = (tray_x if t > 9.7 else 1150, tray_y if t > 9.7 else 860)
    draw_character(world, "sam", p_sam, t, blink_times=sam_blink)

    # flying tray + milk
    if flying:
        u = clamp((t - 11.62) / 2.1, 0, 1.4)
        tray_x = lerp(1118, 2500, u)
        tray_y = 810 - 700 * u + 900 * u * u
        tray_ang = -14 + 640 * u
        draw_tray(d, tray_x, tray_y, tray_ang, with_milk=False)
        if t < 13.0:
            parts.burst(tray_x, tray_y, 4, (148, 92, 58), speed=300,
                        spread=2.6, dir_a=math.pi * 0.9, grav=1500,
                        r=(4, 12), life=1.1, seed=int(t * 31))
    parts.step(1.0 / FPS)
    parts.draw(d)

    cam_s = cam.at(t)
    shake = (0.0, 0.0)
    if 11.62 <= t < 11.95:
        a = 1 - (t - 11.62) / 0.33
        r = random.Random(int(t * 97))
        shake = (r.uniform(-1, 1) * 16 * a, r.uniform(-1, 1) * 12 * a)
    out = camera_crop(world, cam_s, shake)

    # impact flash at end
    if 13.7 <= t < 13.92:
        ov = Image.new("RGB", (W, H), (255, 255, 255))
        out.paste(ov)
    if 11.66 <= t < 11.9:
        dd = ImageDraw.Draw(out, "RGBA")
        speed_lines(dd, 960, 500, n=14, alpha=int(150 * (1 - (t - 11.66) / 0.24)))

    # caption
    txt = caption_at(t)
    if txt:
        dd = ImageDraw.Draw(out)
        text_cream(dd, (960, 1015), txt, 40, anchor="ma", stroke=5)
    return out

def main():
    n = int(DUR * FPS)
    cmd = [ff, "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", VO14, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
           "-shortest", "-movflags", "+faststart", MP4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    import time
    t0 = time.time()
    for f in range(n):
        img = frame(f / FPS, f)
        proc.stdin.write(img.tobytes())
        if f % 60 == 0:
            el = time.time() - t0
            print(f"frame {f}/{n}  {f/max(el,0.001):.1f} fps", flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode()
    rc = proc.wait()
    print("ffmpeg rc:", rc, err[-400:] if rc else "OK")
    print("output:", MP4)

if __name__ == "__main__":
    main()
