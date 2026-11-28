"""Composite the REAL characters cut out of the reference clips into a new courtyard scene.

Sources (from the uploaded Hindi cartoon clips):
  plate  : clean courtyard plate rebuilt from clip 06 @ 8.85-11.0 s (character masked out, per-pixel median)
  Meera  : clip 06 @ 0.0-5.57 s (standing, talking) and 6.87-8.8 s (standing, listening)
  Ravi   : clip 15 @ 17.5 s + frames 0-64 (standing, listening) and 230-369 (standing, talking + open-palm gesture)
Each cut-out frame keeps its original mouth shape, blink and gesture; only position/scale/camera are new.

Usage: python3 compose.py <cut_dir> <plate.png> <clips_dir> <out_dir>
"""
import sys, os, json, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

CUT, PLATE, CLIPS, OUT = sys.argv[1:5]
os.makedirs(OUT + '/frames', exist_ok=True)
W, H = 854, 480
plate = Image.open(PLATE).convert('RGB')
T = json.load(open(os.path.join(CUT, 'transforms.json')))

# ---- placement in world (= courtyard plate coordinates) ----
MEERA_DX = T['meera_dx']           # shift Meera to the right side of the courtyard
RAVI = T['ravi_place']             # {R0x,R0y,W0x,W0y,g}: ref feet -> world feet, scale g, mirrored to face Meera

def lerp(a, b, t): return a + (b - a) * t
def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def pingpong(k, a, b):
    n = b - a; k = k % (2 * n); return a + (k if k <= n else 2 * n - k)

def cam(view, ox_scale_note=None):
    x0, y0, w = view; k = w / W
    return x0, y0, k            # world = (x0 + ox*k, y0 + oy*k)

def warp_plate(c):
    x0, y0, k = c
    return plate.transform((W, H), Image.AFFINE, (k, 0, x0, 0, k, y0), Image.BICUBIC)

def warp_meera(c, f, shot):
    x0, y0, k = c; s, bx, by = T['meera'][shot]
    # src = s*(world - dx) + b ; world = x0 + ox*k
    im = Image.open(f'{CUT}/meera/{f:04d}.png')
    return im.transform((W, H), Image.AFFINE, (s * k, 0, s * (x0 - MEERA_DX) + bx, 0, s * k, s * y0 + by), Image.BICUBIC)

def warp_ravi(c, f):
    x0, y0, k = c; s, bx, by = T['ravi'][str(f)]
    R0x, R0y, W0x, W0y, g = (RAVI[q] for q in ('R0x', 'R0y', 'W0x', 'W0y', 'g'))
    # ref = R0 + F((world - W0)/g), F mirrors x ; src = s*ref + b
    ax = -s * k / g; cx = s * (R0x - (x0 - W0x) / g) + bx
    ey = s * k / g;  cy = s * (R0y + (y0 - W0y) / g) + by
    im = Image.open(f'{CUT}/ravi/{f:04d}.png')
    return im.transform((W, H), Image.AFFINE, (ax, 0, cx, 0, ey, cy), Image.BICUBIC)

def shadow(img, c, wx, wy, rx):
    x0, y0, k = c
    lay = Image.new('L', (W, H), 0); d = ImageDraw.Draw(lay)
    cx, cy, r = (wx - x0) / k, (wy - y0) / k, rx / k
    d.ellipse([cx - r, cy - r * 0.18, cx + r, cy + r * 0.18], fill=95)
    lay = lay.filter(ImageFilter.GaussianBlur(6 / k))
    img.paste((40, 25, 10), (0, 0), lay)

# ---- timeline: (name, out_frames, camera(view per t), meera(src frame, shot), ravi src frame) ----
MF = T['meera_feet']; RF = (RAVI['W0x'], RAVI['W0y'])
V = T['views']
SHOTS = [
    dict(name='wide', n=90, v0=V['wide0'], v1=V['wide1'],
         meera=lambda k: (k, 'A'), ravi=lambda k: pingpong(k, 0, 64)),
    dict(name='two', n=140, v0=V['two0'], v1=V['two1'],
         meera=lambda k: (pingpong(k, 206, 263), 'B'), ravi=lambda k: 230 + k),
    dict(name='close', n=77, v0=V['close0'], v1=V['close1'],
         meera=lambda k: (90 + k, 'A'), ravi=lambda k: None),
]
n = 0
for sh in SHOTS:
    for k in range(sh['n']):
        t = smooth(k / max(1, sh['n'] - 1))
        view = [lerp(a, b, t) for a, b in zip(sh['v0'], sh['v1'])]
        c = cam(view)
        img = warp_plate(c)
        shadow(img, c, MF[0], MF[1], 48); shadow(img, c, RF[0], RF[1], 52)
        rf = sh['ravi'](k)
        if rf is not None: r = warp_ravi(c, rf); img.paste(r, (0, 0), r)
        mf, ms = sh['meera'](k); m = warp_meera(c, mf, ms); img.paste(m, (0, 0), m)
        img.save(f'{OUT}/frames/{n:04d}.png'); n += 1
print('frames', n)

# ---- audio: the original voice for each reused stretch ----
segs = [('06_Walking_Cycle_and_Entrance.mp4', 0.0, 90 / 30),
        ('15_Thought_Bubble_and_Expressive_Talking.mp4', 17.5 + 230 / 30, 140 / 30),
        ('06_Walking_Cycle_and_Entrance.mp4', 90 / 30, 77 / 30)]
parts = []
for i, (f, ss, d) in enumerate(segs):
    p = f'{OUT}/a{i}.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(ss), '-t', str(d), '-i', f'{CLIPS}/{f}', '-vn', '-ac', '1', '-ar', '44100',
                    '-af', f'afade=t=in:d=0.04,afade=t=out:st={d - 0.06:.3f}:d=0.06', p], check=True)
    parts.append(p)
with open(f'{OUT}/alist.txt', 'w') as fh: fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{OUT}/alist.txt', f'{OUT}/audio.wav'], check=True)
