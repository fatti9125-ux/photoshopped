"""Demo: two sheet characters animated together in the clip style on the clean courtyard plate.

Shot A (0-5 s)  wide      : M01 walks in (15 f/step) and settles; F01 idles (breathing + blinks)
Shot B (5-11 s) two-shot  : slow push-in; M01 talks with the gesture pose, then F01 replies with hers
Shot C (11-16 s) floor sit: both seated on the ground taking turns talking
M01 is mirrored so the two face each other (F01 keeps her braid side).

Usage: python3 demo_scene.py <parts_root> <plate.png> <out.mp4>
"""
import sys, os, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'tools'))
from rig import Character, blink_state, lip_track

PARTS, PLATE, OUT = sys.argv[1:4]
WW, WH = 2560, 1440                  # world = plate at 3x; camera crops and downsamples to 1280x720
OW, OH = 1280, 720
S = 0.93; FLOOR = 1152
plate = Image.open(PLATE).convert('RGB').resize((WW, WH), Image.LANCZOS)
M = Character(f'{PARTS}/M01'); F = Character(f'{PARTS}/F01')

def bottom(rgba): return np.where(rgba[..., 3].max(1) > 20)[0].max() + 1
def place(canvas, rgba, cx, base, mirror=False):
    ax = Character.feet_anchor(rgba)[0] if rgba[..., 3].max() > 0 else rgba.shape[1] / 2
    im = Image.fromarray(rgba.clip(0, 255).astype(np.uint8), 'RGBA')
    if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
    im = im.resize((int(im.width * S), int(im.height * S)), Image.LANCZOS)
    canvas.paste(im, (int(cx - ax * S), int(base - im.height)), im)
def shadow(canvas, cx, rx):
    lay = Image.new('L', (WW, WH), 0); ImageDraw.Draw(lay).ellipse([cx - rx, FLOOR - rx * 0.13, cx + rx, FLOOR + rx * 0.13], fill=90)
    canvas.paste((45, 28, 12), (0, 0), lay.filter(ImageFilter.GaussianBlur(14)))

def pose_img(ch, p, f, talking, lips, boff, arm_t=0.0):
    img = ch.face(p, lips, blink_state(f, boff))
    if p == 'stand_talk': img = ch.gesture_arm(img, arm_t)     # arm rises from / lowers to the rest pose
    # same body motion whether talking or idle: only the mouth sprites change
    head = 1.5 * math.sin(2 * math.pi * f / 180)
    breath = ch.poses[p]['H'] * 0.006 * (0.5 - 0.5 * math.cos(2 * math.pi * f / 90))
    out = ch.warp(p, img, head_deg=head, breath=breath)
    return out, ch.poses[p]['H'] - bottom(ch.poses[p]['img'])

def arm_t(f, a, b):
    """0 = arm in gesture, 1 = swung down. Raise over 7 frames from a, lower over 6 frames from b."""
    if f < a: return 1.0
    if f < a + 7: u = (f - a + 1) / 7; return (1 - u) ** 2
    if f >= b: return min(1.0, ((f - b + 1) / 6) ** 2)
    return 0.0

def lips_for(ranges, n, seed):
    seq = ['REST'] * n
    for a, b in ranges: seq[a:b] = lip_track(b - a, seed + a)
    return seq

N = 480
lipM = lips_for([(160, 240), (410, 470)], N, 11); lipF = lips_for([(250, 325), (340, 400)], N, 29)
talkM = lambda f: 160 <= f < 240 or 410 <= f < 470
talkF = lambda f: 250 <= f < 325 or 340 <= f < 400
H_M = M.poses['stand_neutral']['H']; step = 2 * 0.45 * H_M * math.sin(math.radians(14)) * S; speed = step / 15
XM, XF = 900, 1650; WALK_END = 90; X0 = XM - speed * WALK_END

def camera(f):
    sm = lambda t: (lambda u: u * u * (3 - 2 * u))(max(0, min(1, t)))
    if f < 150: return 1280, 720, 2560
    if f < 330: t = sm((f - 150) / 180); w = 1720 - 160 * t; return 1275, 610 - 10 * t, w
    t = sm((f - 330) / 150); w = 2050 - 150 * t; return 1275, 780, w

ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', '30', '-i', '-',
                       '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for f in range(N):
    world = plate.copy()
    sitting = f >= 330
    pM = 'sit_floor' if sitting else ('stand_talk' if 168 <= f < 241 else 'stand_neutral')
    pF = 'sit_floor' if sitting else ('stand_talk' if 255 <= f < 324 else 'stand_neutral')
    # Ravi-style mirror for M01 so he faces F01
    if not sitting and f < WALK_END:
        img = M.walk_frame(2 * math.pi * f / 30, M.face('stand_neutral', 'REST', blink_state(f, 7)))
        xm = X0 + speed * f; pad = M.poses['stand_neutral']['H'] - bottom(M.poses['stand_neutral']['img'])
    else:
        img, pad = pose_img(M, pM, f, talkM(f), lipM[f], 7, arm_t(f, 168, 235)); xm = XM
    imgF, padF = pose_img(F, pF, f, talkF(f), lipF[f], 31, arm_t(f, 255, 318))
    shadow(world, xm, 150 if not sitting else 230); shadow(world, XF, 140 if not sitting else 230)
    place(world, img, xm, FLOOR + pad * S, mirror=True)
    place(world, imgF, XF, FLOOR + padF * S)
    cx, cy, w = camera(f); h = w * OH / OW
    frame = world.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2))).resize((OW, OH), Image.LANCZOS)
    ff.stdin.write(frame.tobytes())
ff.stdin.close(); ff.wait(); print('demo done', OUT)
