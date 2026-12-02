"""Silent sample scene: the three sheet characters in the village courtyard (no voice, lips still animate).

Shot A  0- 5.5 s  wide      : W1 idles; M1 walks in from the right and settles
Shot B  5.5-12.5 s two-shot : slow push-in; M1 talks with the gesture pose, W1 replies with hers
Shot C 12.5-18 s  wide      : W2 walks in from the left, joins and talks
Shot D 18-26 s    three-shot: all three sit on the floor and take turns talking
Shot E 26-29 s    single    : M1 lies down, awake, blinking
Shot F 29-35 s    wide      : M1 asleep (z z Z) while the women sit and chat; slow push-in, fade to black
Characters on the right are mirrored so they face the others. Timing follows the hindi-cartoon-animation skill.

Usage: python3 courtyard_scene.py <out.mp4> [--stills=f1,f2,...]
"""
import sys, os, math, subprocess, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'green-screen-animation', 'tools'))
import render_showcase as rs
from rig import Character, blink_state, lip_track, split_pair

OUT = sys.argv[1]
STILLS = next(({int(x) for x in a.split('=')[1].split(',')} for a in sys.argv if a.startswith('--stills=')), None)
PLATE = os.path.join(HERE, '..', 'real-characters-courtyard', 'courtyard_plate_clean.png')
WW, WH, OW, OH, FPS = 2560, 1440, 1920, 1080, 30
S, FLOOR = 0.93, 1150
N = 1050
world_bg = Image.open(PLATE).convert('RGB').resize((WW, WH), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))   # painted plate, softer than characters

def setup(cid):
    d = os.path.join(HERE, 'parts', cid); ch = Character(d)
    spr = {k: split_pair(np.array(Image.open(f'{d}/eyes_{k}.png').convert('RGBA')).astype(np.float32)) for k in ('open', 'half', 'closed')}
    seed = zlib.crc32(cid.encode()) % 1000
    return dict(ch=ch, seed=seed, boff=seed % 57, cache={},
                blinks={p: rs.blink_layers(ch.poses[p]['img'], ch.poses[p]['emasks'], spr) for p in ch.poses},
                awake=rs.Lying(ch, d, 'lie_awake', spr), asleep=rs.Lying(ch, d, 'lie_asleep', spr, eyes=False))
W1, W2, M1 = setup('W1'), setup('W2'), setup('M1')

def face(c, p, m, e):
    k = (p, m, e)
    if k not in c['cache']: c['cache'][k] = rs.apply_blink(c['ch'].face(p, m, 'open'), c['blinks'][p], e)
    return c['cache'][k]

def bottom(rgba): return np.where(rgba[..., 3].max(1) > 20)[0].max() + 1

def place(canvas, rgba, cx, base, mirror=False, anchor=None):
    ax = anchor if anchor is not None else Character.feet_anchor(rgba)[0]
    im = Image.fromarray(rgba.clip(0, 255).astype(np.uint8), 'RGBA')
    if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
    im = im.resize((int(im.width * S), int(im.height * S)), Image.LANCZOS)
    canvas.paste(im, (int(cx - ax * S), int(base - im.height)), im)

_sh = {}
def shadow(canvas, cx, rx):
    rx = int(rx)
    if rx not in _sh:
        m = Image.new('L', (2 * rx + 80, int(rx * 0.3) + 80), 0)
        ImageDraw.Draw(m).ellipse([40, 40, 40 + 2 * rx, 40 + int(rx * 0.3)], fill=95); _sh[rx] = m.filter(ImageFilter.GaussianBlur(14))
    m = _sh[rx]; canvas.paste((45, 28, 12), (int(cx - m.width / 2), int(FLOOR - m.height / 2)), m)

def lips_for(ranges, seed):
    seq = ['REST'] * N
    for a, b in ranges: seq[a:b] = lip_track(b - a, seed + a)
    return seq

def arm_t(f, a, b):
    """1 = arm down (neutral), 0 = gesture. Raise over 7 frames from a, lower over 6 frames from b."""
    if f < a or f >= b + 6: return 1.0
    if f < a + 7: return (1 - (f - a + 1) / 7) ** 2
    if f >= b: return ((f - b + 1) / 6) ** 2
    return 0.0

# ---------------- script ----------------
TALK = {'M1': [(185, 262), (548, 618), (792, 860)], 'W1': [(285, 362), (708, 772), (930, 1000)], 'W2': [(480, 540), (628, 698)]}
GEST = {'M1': (185, 255), 'W1': (285, 355), 'W2': (480, 535)}      # standing talk lines that use the gesture arm
LIPS = {k: lips_for(v, 50 + i * 17) for i, (k, v) in enumerate(TALK.items())}
def talking(cid, f): return any(a <= f < b for a, b in TALK[cid])

H_M = M1['ch'].poses['stand_neutral']['H']; H_W = W2['ch'].poses['stand_neutral']['H']
spd_M = 2 * 0.45 * H_M * math.sin(math.radians(14)) * S / 15
spd_W = 2 * 0.45 * H_W * math.sin(math.radians(14)) * S / 15 * 0.8
X_STAND = {'W2': 470, 'W1': 1060, 'M1': 1700}; X_SIT = {'W2': 400, 'W1': 1060, 'M1': 1760}
M_WALK = (0, 120); W_WALK = (375, 470)

def camera(f):
    sm = lambda t: (lambda u: u * u * (3 - 2 * u))(max(0.0, min(1.0, t)))
    if f < 165: return 1280, 720, 2560
    if f < 375: t = sm((f - 165) / 210); return 1390, 650 - 10 * t, 1560 - 150 * t
    if f < 540: return 1150, 700, 2300
    if f < 780: t = sm((f - 540) / 240); return 1110, 790, 2220 - 160 * t
    if f < 870: t = sm((f - 780) / 90); return 1880, 880, 1250 - 60 * t
    t = sm((f - 870) / 180); return 1330, 820, 2400 - 400 * t

def standing(c, cid, f, canvas, mirror):
    """Standing: idle / gesture-talk / walk-in. Returns nothing; draws into canvas."""
    ch = c['ch']; eye = blink_state(f, c['boff'])
    head = 1.5 * math.sin(2 * math.pi * f / 180) + (2.0 * math.sin(2 * math.pi * f / 26) if talking(cid, f) else 0)
    walk = M_WALK if cid == 'M1' else (W_WALK if cid == 'W2' else None)
    x = X_STAND[cid]
    if walk and f < walk[1]:
        spd = spd_M if cid == 'M1' else spd_W
        x = x + (spd * (walk[1] - f) if cid == 'M1' else -spd * (walk[1] - f))
        img = ch.walk_frame(2 * math.pi * f / 30, face(c, 'stand_neutral', 'REST', eye)); p = 'stand_neutral'
    else:
        a, b = GEST.get(cid, (10 ** 9, 0)); t = arm_t(f, a, b)
        mouth = LIPS[cid][f]
        if t < 1.0:
            p = 'stand_talk'; img = ch.gesture_arm(face(c, p, mouth, eye), t)
        else:
            p = 'stand_neutral'; img = face(c, p, mouth, eye)
        br = ch.poses[p]['H'] * 0.006 * (0.5 - 0.5 * math.cos(2 * math.pi * (f + c['seed']) / 90))
        img = ch.warp(p, img, head_deg=head * (-1 if mirror else 1), breath=br)
    P = ch.poses[p]; pad = P['H'] - bottom(P['img'])
    shadow(canvas, x, 150); place(canvas, img, x, FLOOR + pad * S, mirror)

def sitting(c, cid, f, canvas, mirror, x=None):
    ch = c['ch']; p = 'sit_floor'; eye = blink_state(f, c['boff'])
    head = 1.5 * math.sin(2 * math.pi * f / 180) + (2.0 * math.sin(2 * math.pi * f / 26) if talking(cid, f) else 0)
    br = ch.poses[p]['H'] * 0.006 * (0.5 - 0.5 * math.cos(2 * math.pi * (f + c['seed']) / 90))
    img = ch.warp(p, face(c, p, LIPS[cid][f], eye), head_deg=head * (-1 if mirror else 1), breath=br)
    P = ch.poses[p]; x = X_SIT[cid] if x is None else x
    shadow(canvas, x, 330); place(canvas, img, x, FLOOR + (P['H'] - bottom(P['img'])) * S, mirror)

def lying(c, f, canvas, awake, x):
    L = c['awake'] if awake else c['asleep']
    if awake: img = L.frame(blink_state(f, c['boff']), L.H * 0.010 * (0.5 - 0.5 * math.cos(2 * math.pi * f / 90)))
    else: img = L.frame('open', L.H * 0.018 * (0.5 - 0.5 * math.cos(2 * math.pi * f / 120)))
    shadow(canvas, x, L.W * S * 0.47); place(canvas, img, x, FLOOR + (L.H - L.bottom) * S, anchor=L.W / 2)
    if not awake: rs.zzz(ImageDraw.Draw(canvas, 'RGBA'), x - L.W * S * 0.36, FLOOR - L.bottom * S - 10, f, S * 1.4)

def render(f):
    world = world_bg.copy()
    if f < 540:                                    # standing shots
        standing(W1, 'W1', f, world, False)
        standing(M1, 'M1', f, world, True)
        if f >= W_WALK[0]: standing(W2, 'W2', f, world, False)
    elif f < 780:                                  # all seated on the floor
        sitting(W2, 'W2', f, world, False); sitting(W1, 'W1', f, world, False); sitting(M1, 'M1', f, world, True)
    else:                                          # M1 lies down (awake, then asleep); women stay seated
        sitting(W2, 'W2', f, world, False); sitting(W1, 'W1', f, world, False, x=960)
        lying(M1, f, world, f < 870, 1900)
    cx, cy, w = camera(f); h = w * OH / OW
    cx = min(max(cx, w / 2), WW - w / 2); cy = min(max(cy, h / 2), WH - h / 2)
    fr = world.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2))).resize((OW, OH), Image.LANCZOS)
    if f >= N - 24:                                # fade to black
        fr = Image.blend(fr, Image.new('RGB', fr.size, 0), (f - (N - 24) + 1) / 24)
    return fr

if STILLS is not None:
    for f in sorted(STILLS): render(f).save(f'{OUT}_{f:04d}.png')
else:
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'slow', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for f in range(N):
        ff.stdin.write(render(f).tobytes())
        if f % 150 == 0: print('frame', f, flush=True)
    ff.stdin.close(); ff.wait(); print('done', OUT)
