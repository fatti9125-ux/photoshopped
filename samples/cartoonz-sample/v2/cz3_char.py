"""Original Cartoonz-style cast built on the cz3 construction engine.

BUNTY  - the narrator / host (fleshy-youth family): broad flattened head wider than his shoulders, heavy uneven
         cheeks, thick black wavy hair mass with one big side puff, unequal horizontal eyes, tiny curved nose mark,
         crooked tooth row; mustard tee with a teal chest band, teal shorts, blue chappals.  ~2.5 heads tall.
MAMAJI - "the forwarder" (adult/stout family): tall wedge head, long projecting nose, bald crown with grey side hair,
         thick moustache, small round glasses, pear body with belly, beige kurta with pens in the pocket, brown
         trousers, phone always in hand.  ~3.4 heads tall.
"""
import math
import numpy as np
import cz3_limb as L
import cz3_grip as GR
from cz3 import (INK, f, Rx, Ry, Rz, V, unit, Ctx, Part, ell_part, cap_part, group, ik2, taper, bez, wob_ellipse,
                 capsule2d, P)

WHITE = '#f6f2e6'
CAV = '#4b1626'
TONGUE = '#d65b6f'
TEETH = '#f4efe2'


class Spec:
    def __init__(self, **k):
        self.__dict__.update(k)


CAST = {}

# ------------------------------------------------------------------ BUNTY (narrator)
CAST['bunty'] = Spec(
    name='Bunty',
    skin='#d8956a', skin_s='#b8724a', lid='#cf8a5f',
    shirt='#e6ae3b', shirt_s='#c28a25', band='#2f7f7c', band_s='#246462',
    pants='#2d6b70', pants_s='#225458', shoe='#3f6fb6', shoe_s='#2f5590',
    hair='#2b1d21', hair_s='#1b1215',
    hip_h=0.70, hip_w=0.13, foot_h=0.05, thigh=0.33, shin=0.33, leg_r=(0.105, 0.080, 0.062),
    torso=[('pel', (0, -0.04, 0.0), (0.29, 0.15, 0.21), 'pants'),
           ('ch', (0, -0.24, 0.025), (0.31, 0.25, 0.23), 'shirt'),
           ('ch', (0, -0.45, 0.0), (0.32, 0.19, 0.21), 'shirt')],
    band_y=(-0.30, -0.40),
    sh_w=0.27, sh_y=0.53, sh_r=0.10, neck_y=0.60, neck_len=0.08, neck_r=0.085,
    upper=0.27, fore=0.25, arm_r=(0.100, 0.084, 0.064), hand=0.30, sleeve=0.50, shorts=0.62,
    head_off=(0, -0.43, 0.03),
    head=[((0.0, -0.10, -0.02), (0.53, 0.40, 0.45)),           # wide flattened cranium
          ((-0.24, 0.13, 0.12), (0.31, 0.27, 0.30)),           # heavy right cheek (screen-left)
          ((0.26, 0.12, 0.11), (0.33, 0.29, 0.30)),            # bigger left cheek (asymmetry)
          ((0.03, 0.27, 0.15), (0.30, 0.17, 0.26))],           # soft jaw / chin
    face_r=(0.55, 0.45, 0.47),
    ears=[((0.55, 0.04, -0.06), (0.075, 0.12, 0.06)), ((-0.53, 0.05, -0.06), (0.07, 0.115, 0.06))],
    nose=dict(style='mark', at=(0.03, 0.11, 0.50), blob=((0.03, 0.10, 0.44), (0.07, 0.06, 0.07))),
    eyes=[((0.185, -0.07, 0.43), 0.185, 0.125), ((-0.165, -0.06, 0.44), 0.165, 0.115)],
    mouth=((0.04, 0.26, 0.43), 0.52), teeth='crooked',
    brow='wedge',
    hair_cap=[((0.0, -0.30, -0.10), (0.57, 0.33, 0.50)), ((0.0, -0.05, -0.30), (0.54, 0.38, 0.30))],
    hair_front=[((-0.36, -0.40, 0.18), (0.24, 0.20, 0.20)), ((-0.12, -0.45, 0.26), (0.19, 0.15, 0.17)),
                ((0.10, -0.44, 0.25), (0.17, 0.14, 0.16)), ((0.30, -0.40, 0.20), (0.17, 0.15, 0.16)),
                ((0.47, -0.25, 0.08), (0.12, 0.17, 0.14)), ((-0.50, -0.22, 0.05), (0.13, 0.18, 0.14)),
                ((-0.40, -0.50, 0.10), (0.20, 0.15, 0.18)), ((0.02, -0.42, 0.0), (0.46, 0.15, 0.40))],
    extras=[],
)

# ------------------------------------------------------------------ MAMAJI (the forwarder)
CAST['mamaji'] = Spec(
    name='Mamaji',
    skin='#c3875a', skin_s='#a06a42', lid='#b97c50',
    shirt='#e8d9b0', shirt_s='#c9b68a', band=None,
    pants='#6b4a35', pants_s='#533827', shoe='#4a3226', shoe_s='#34231a',
    hair='#c9c4bd', hair_s='#a39d95', stache_c='#5e5650',
    hip_h=0.98, hip_w=0.16, foot_h=0.06, thigh=0.47, shin=0.46, leg_r=(0.14, 0.10, 0.075),
    torso=[('pel', (0, -0.04, 0.0), (0.36, 0.20, 0.30), 'pants'),
           ('ch', (0, -0.30, 0.10), (0.44, 0.34, 0.40), 'shirt'),     # belly
           ('ch', (0, -0.70, 0.0), (0.38, 0.27, 0.28), 'shirt'),
           ('pel', (0, 0.10, 0.02), (0.37, 0.24, 0.30), 'shirt')],    # kurta skirt over hips
    band_y=None,
    sh_w=0.34, sh_y=0.82, sh_r=0.13, neck_y=0.88, neck_len=0.10, neck_r=0.11,
    upper=0.38, fore=0.35, arm_r=(0.12, 0.10, 0.078), hand=0.27, sleeve=1.6, shorts=1.0,
    head_off=(0, -0.48, 0.04),
    head=[((0.0, -0.16, -0.04), (0.40, 0.46, 0.42)),            # tall wedge cranium
          ((-0.17, 0.16, 0.10), (0.30, 0.30, 0.30)),
          ((0.19, 0.15, 0.10), (0.31, 0.31, 0.30)),
          ((0.02, 0.33, 0.14), (0.28, 0.18, 0.26))],            # heavy jaw
    face_r=(0.44, 0.50, 0.44),
    ears=[((0.43, 0.02, -0.04), (0.075, 0.13, 0.06)), ((-0.42, 0.03, -0.04), (0.075, 0.13, 0.06))],
    nose=dict(style='long', at=(0.03, 0.16, 0.56), bridge=(0.02, -0.04, 0.45), blob=((0.03, 0.12, 0.48), (0.07, 0.13, 0.11))),
    eyes=[((0.15, -0.10, 0.39), 0.135, 0.095), ((-0.13, -0.09, 0.40), 0.125, 0.09)],
    mouth=((0.03, 0.33, 0.41), 0.42), teeth='plain',
    brow='bushy',
    hair_cap=[((0.30, -0.10, -0.26), (0.13, 0.11, 0.14)), ((0.0, -0.06, -0.38), (0.20, 0.10, 0.10)), ((-0.30, -0.10, -0.26), (0.13, 0.11, 0.14))],
    hair_front=[((0.38, -0.17, -0.10), (0.07, 0.10, 0.13)), ((-0.38, -0.16, -0.10), (0.07, 0.10, 0.13))],
    extras=['stache', 'glasses', 'stubble', 'crease'],
)


# ------------------------------------------------------------------ PAPA (lanky, long head, side-part hair, thin moustache)
CAST['papa'] = Spec(
    name='Papa',
    skin='#c98c62', skin_s='#a66d47', lid='#bd7f56',
    shirt='#6f9fd0', shirt_s='#527fb0', band=None,
    pants='#5d5f6b', pants_s='#464852', shoe='#3a2a22', shoe_s='#281c16',
    hair='#1f1a1d', hair_s='#120e10', stache_c='#1f1a1d',
    hip_h=1.18, hip_w=0.12, foot_h=0.05, thigh=0.57, shin=0.56, leg_r=(0.105, 0.080, 0.060),
    torso=[('pel', (0, -0.04, 0.0), (0.27, 0.15, 0.22), 'pants'),
           ('ch', (0, -0.32, 0.02), (0.29, 0.30, 0.22), 'shirt'),
           ('ch', (0, -0.66, 0.0), (0.33, 0.24, 0.22), 'shirt')],
    band_y=None,
    sh_w=0.30, sh_y=0.80, sh_r=0.10, neck_y=0.90, neck_len=0.16, neck_r=0.075,
    upper=0.44, fore=0.40, arm_r=(0.090, 0.075, 0.058), hand=0.27, sleeve=0.45, shorts=1.0,
    head_off=(0, -0.55, 0.03),
    head=[((0.0, -0.18, -0.02), (0.36, 0.48, 0.40)),            # long narrow cranium
          ((-0.15, 0.14, 0.10), (0.24, 0.30, 0.28)),
          ((0.16, 0.13, 0.10), (0.25, 0.31, 0.28)),
          ((0.02, 0.40, 0.12), (0.20, 0.17, 0.22))],            # long chin
    face_r=(0.38, 0.55, 0.42),
    ears=[((0.37, 0.0, -0.04), (0.07, 0.13, 0.06)), ((-0.36, 0.01, -0.04), (0.07, 0.13, 0.06))],
    nose=dict(style='long', at=(0.03, 0.17, 0.52), bridge=(0.02, -0.06, 0.42), blob=((0.03, 0.13, 0.45), (0.06, 0.12, 0.10))),
    eyes=[((0.135, -0.10, 0.37), 0.115, 0.075), ((-0.12, -0.09, 0.38), 0.105, 0.07)],
    mouth=((0.03, 0.36, 0.37), 0.36), teeth='plain',
    brow='line',
    hair_cap=[((0.0, -0.40, -0.08), (0.39, 0.26, 0.40)), ((0.0, -0.20, -0.28), (0.37, 0.34, 0.24))],
    hair_front=[((-0.18, -0.55, 0.20), (0.24, 0.12, 0.17)), ((0.12, -0.58, 0.16), (0.26, 0.12, 0.18)),
                ((0.33, -0.40, 0.08), (0.09, 0.15, 0.13)), ((-0.33, -0.38, 0.08), (0.08, 0.14, 0.13))],
    extras=['stache', 'crease', 'pocket'],
)

# ------------------------------------------------------------------ MUMMY (round face, low bun, bindi, green kurta)
CAST['mummy'] = Spec(
    name='Mummy',
    skin='#d79a72', skin_s='#b97a52', lid='#cc8e66',
    shirt='#3f9a78', shirt_s='#2f7a5e', band=None,
    pants='#efe2c4', pants_s='#d2c19e', shoe='#8a3b2f', shoe_s='#6a2c22',
    hair='#231a1e', hair_s='#150f12',
    hip_h=0.92, hip_w=0.14, foot_h=0.05, thigh=0.44, shin=0.43, leg_r=(0.12, 0.09, 0.065),
    torso=[('pel', (0, -0.04, 0.0), (0.33, 0.18, 0.26), 'pants'),
           ('ch', (0, -0.28, 0.06), (0.36, 0.28, 0.30), 'shirt'),
           ('ch', (0, -0.62, 0.02), (0.33, 0.24, 0.25), 'shirt'),
           ('pel', (0, 0.14, 0.02), (0.38, 0.30, 0.30), 'shirt')],    # long kurta over the hips
    band_y=None,
    sh_w=0.29, sh_y=0.76, sh_r=0.11, neck_y=0.83, neck_len=0.09, neck_r=0.085,
    upper=0.36, fore=0.33, arm_r=(0.105, 0.088, 0.066), hand=0.26, sleeve=1.2, shorts=1.0,
    head_off=(0, -0.45, 0.03),
    head=[((0.0, -0.10, -0.02), (0.44, 0.42, 0.42)),            # round cranium
          ((-0.20, 0.13, 0.11), (0.28, 0.27, 0.28)),
          ((0.21, 0.13, 0.11), (0.29, 0.28, 0.28)),
          ((0.02, 0.29, 0.13), (0.24, 0.15, 0.22))],
    face_r=(0.46, 0.46, 0.44),
    ears=[((0.45, 0.04, -0.05), (0.065, 0.11, 0.05)), ((-0.44, 0.05, -0.05), (0.065, 0.11, 0.05))],
    nose=dict(style='mark', at=(0.02, 0.10, 0.47), blob=((0.02, 0.09, 0.41), (0.065, 0.055, 0.065))),
    eyes=[((0.17, -0.05, 0.40), 0.150, 0.115), ((-0.15, -0.04, 0.41), 0.140, 0.108)],
    mouth=((0.03, 0.25, 0.41), 0.38), teeth='plain',
    brow='line', lips='#a8434a',
    hair_cap=[((0.0, -0.24, -0.10), (0.48, 0.30, 0.46)), ((0.0, 0.02, -0.30), (0.46, 0.40, 0.26)),
              ((0.0, 0.02, -0.56), (0.20, 0.17, 0.16))],              # low bun at the back
    hair_front=[((-0.22, -0.40, 0.22), (0.27, 0.13, 0.18)), ((0.22, -0.40, 0.22), (0.27, 0.13, 0.18)),
                ((-0.42, -0.14, 0.06), (0.10, 0.22, 0.14)), ((0.43, -0.14, 0.06), (0.10, 0.22, 0.14))],
    extras=['bindi', 'earrings'],
)

# ------------------------------------------------------------------ BUA (voice-note philosopher: stout, broad squat head, top-knot, purple)
CAST['bua'] = Spec(
    name='Bua',
    skin='#b87a52', skin_s='#955c38', lid='#ad6f48',
    shirt='#8a4fa3', shirt_s='#6c3a82', band=None,
    pants='#e78fb0', pants_s='#c76f90', shoe='#c89a3a', shoe_s='#a07a26',
    hair='#2a2024', hair_s='#181215',
    hip_h=0.86, hip_w=0.17, foot_h=0.05, thigh=0.40, shin=0.40, leg_r=(0.15, 0.11, 0.075),
    torso=[('pel', (0, -0.04, 0.0), (0.42, 0.22, 0.34), 'pants'),
           ('ch', (0, -0.30, 0.12), (0.50, 0.36, 0.44), 'shirt'),     # big belly
           ('ch', (0, -0.66, 0.02), (0.42, 0.26, 0.32), 'shirt'),
           ('pel', (0, 0.12, 0.04), (0.47, 0.28, 0.36), 'shirt')],
    band_y=None,
    sh_w=0.36, sh_y=0.80, sh_r=0.14, neck_y=0.85, neck_len=0.06, neck_r=0.12,
    upper=0.34, fore=0.31, arm_r=(0.135, 0.11, 0.080), hand=0.26, sleeve=1.1, shorts=1.0,
    head_off=(0, -0.42, 0.04),
    head=[((0.0, -0.06, -0.03), (0.50, 0.36, 0.44)),            # broad squat cranium
          ((-0.27, 0.15, 0.10), (0.30, 0.27, 0.28)),
          ((0.28, 0.15, 0.10), (0.31, 0.28, 0.28)),
          ((0.02, 0.28, 0.13), (0.34, 0.16, 0.26))],            # double-chin jaw
    face_r=(0.52, 0.42, 0.46),
    ears=[((0.52, 0.05, -0.05), (0.065, 0.11, 0.05)), ((-0.51, 0.06, -0.05), (0.065, 0.11, 0.05))],
    nose=dict(style='long', at=(0.02, 0.13, 0.50), bridge=(0.02, -0.02, 0.44), blob=((0.02, 0.12, 0.45), (0.10, 0.08, 0.09))),
    eyes=[((0.19, -0.06, 0.40), 0.12, 0.08), ((-0.17, -0.05, 0.41), 0.11, 0.075)],
    mouth=((0.03, 0.27, 0.44), 0.46), teeth='plain',
    brow='bushy', lips='#7d2f3c',
    hair_cap=[((0.0, -0.20, -0.10), (0.53, 0.26, 0.46)), ((0.0, 0.0, -0.30), (0.50, 0.34, 0.26))],
    hair_front=[((-0.25, -0.33, 0.22), (0.30, 0.12, 0.18)), ((0.26, -0.33, 0.22), (0.30, 0.12, 0.18)),
                ((0.0, -0.56, 0.0), (0.21, 0.17, 0.19)),               # top-knot
                ((-0.49, -0.10, 0.04), (0.09, 0.18, 0.13)), ((0.50, -0.10, 0.04), (0.09, 0.18, 0.13))],
    extras=['bindi', 'earrings', 'bangles'],
)


# ------------------------------------------------------------------ hands
CURL = {  # (index, middle, ring, little) curl deg pairs, thumb mode
    'relax': ([(12, 18), (14, 20), (16, 24), (20, 28)], 'side'),
    'open': ([(4, 4), (2, 2), (4, 4), (8, 8)], 'open'),
    'palmup': ([(14, 16), (12, 14), (14, 16), (18, 20)], 'open'),
    'point': ([(0, 0), (88, 95), (90, 95), (92, 95)], 'tuck'),
    'fist': ([(88, 100), (90, 100), (90, 100), (92, 100)], 'tuck'),
    'grip': ([(55, 60), (58, 62), (60, 64), (62, 66)], 'grip'),
    'pinch': ([(42, 52), (70, 80), (76, 84), (80, 88)], 'pinch'),
    'flat': ([(0, 0), (0, 0), (0, 0), (4, 4)], 'side'),
    'clawup': ([(30, 40), (25, 40), (30, 40), (35, 45)], 'open'),
    'phone': ([(16, 24), (12, 24), (14, 26), (20, 30)], 'grip'),     # fingers across the phone back, tips curl in
    'wrap': ([(40, 52), (36, 52), (38, 54), (44, 56)], 'grip'),      # short wrap: knuckles at the edge, tips hook onto the back
}


def hand_parts(ctx, c, W, fdir, n, side, kind, key, structured=False, curls=None, tdir=None, thumb_pts=None):
    """3D hand: palm ellipsoid + 4 two-segment fingers + thumb. side=+1 left hand, -1 right hand.
    Grip overrides (V3): curls = explicit curl list, tdir = thumb-side axis, thumb_pts = (mid, tip) world points."""
    L = c.hand
    fdir = unit(fdir); n = unit(n - fdir * np.dot(n, fdir))
    t = unit(np.cross(n, fdir)) * (-side)        # thumb direction (see docs in cz3 notes)
    if tdir is not None:
        t = unit(tdir - fdir * np.dot(tdir, fdir) - n * np.dot(tdir, n))
    cl, tm = CURL[kind]
    curls = curls or cl
    sk, ss = c.skin, c.skin_s
    back, front = [], []
    digits = []
    pc = W + fdir * 0.26 * L
    Rp = np.column_stack([fdir, t, n])
    palm = ell_part(ctx, pc, Rp, (0.31 * L, 0.29 * L, 0.13 * L), sk, ss, key + 'p', 0.03)
    palm_z = pc[2]
    back.append(palm)
    spread = 0.22 if kind in ('open', 'palmup', 'clawup') else (0.06 if kind == 'relax' else 0.0)
    for k, (c1, c2) in enumerate(curls):
        off = (0.145 - k * 0.098) * L
        base = W + fdir * 0.48 * L + t * off
        d1 = unit(fdir * math.cos(math.radians(c1)) + n * math.sin(math.radians(c1)) + t * spread * (1.5 - k))
        l1 = (0.20 if k in (1, 2) else 0.17) * L * (1.0 if k else 1.02)
        m = base + d1 * l1
        d2 = unit(fdir * math.cos(math.radians(c1 + c2)) + n * math.sin(math.radians(c1 + c2)) + t * spread * (1.5 - k))
        tip = m + d2 * l1 * 0.85
        r = 0.085 * L if k < 3 else 0.074 * L
        p1 = cap_part(ctx, base, r, m, r * 0.95, sk, ss)
        p2 = cap_part(ctx, m, r * 0.95, tip, r * 0.88, sk, ss)
        infront = (m[2] + tip[2]) / 2 > palm_z + 0.06 * L
        dest = front if infront else back
        dest += [p1, p2]
        digits.append(((m[2] + tip[2]) / 2, [p1, p2], infront))
    tb = W + fdir * 0.14 * L + t * 0.15 * L
    if tm == 'open':
        td = unit(t * 0.8 + fdir * 0.6); td2 = unit(t * 0.3 + fdir * 0.95)
    elif tm == 'tuck':
        td = unit(fdir * 0.6 + n * 0.7 + t * 0.2); td2 = unit(-t * 0.9 + fdir * 0.3)
    elif tm == 'grip':
        td = unit(fdir * 0.6 + n * 0.75 + t * 0.2); td2 = unit(fdir * 0.8 + n * 0.3 - t * 0.2)
    elif tm == 'pinch':
        td = unit(fdir * 0.75 + n * 0.55 + t * 0.2); td2 = unit(fdir * 0.9 + n * 0.25 - t * 0.25)
    else:
        td = unit(fdir * 0.65 + t * 0.35 + n * 0.55); td2 = unit(fdir * 0.9 + n * 0.3)
    tm1 = tb + td * 0.17 * L; ttip = tm1 + td2 * 0.15 * L
    if thumb_pts is not None:
        tm1, ttip = thumb_pts
    thumb = [cap_part(ctx, tb, 0.10 * L, tm1, 0.088 * L, sk, ss), cap_part(ctx, tm1, 0.088 * L, ttip, 0.078 * L, sk, ss)]
    tf = (tm1[2] + ttip[2]) / 2 > palm_z + 0.02 * L
    if tf:
        front += thumb
    else:
        back[:0] = thumb
    digits.append(((tm1[2] + ttip[2]) / 2, thumb, tf))
    if structured == 'grip':
        return palm, [d[1] for d in digits[:-1]], thumb
    if structured:
        digits.sort(key=lambda d: d[0])
        return palm, [d[1] for d in digits if not d[2]], [d[1] for d in digits if d[2]]
    return back, front


# ------------------------------------------------------------------ mouths (12 visemes + extras)
def mouth_svg(name, M, ux, uy, w, lw, sx, key, ctx):
    """M = mouth centre (px), ux,uy = face-plane x/y unit vectors on screen, w = width px, sx = horizontal squash."""
    def T(x, y):
        y = y * 1.3
        return (M[0] + (x * sx * ux[0] + y * uy[0]) * w * 0.5, M[1] + (x * sx * ux[1] + y * uy[1]) * w * 0.5)
    tl = lambda pts, k=1.0: taper([T(*p) for p in pts], lw * 1.25 * k)
    if name == 'rest':
        return tl(bez((-0.62, 0.02), (0.05, 0.10), (0.66, -0.04)))
    if name == 'mbp':
        return tl(bez((-0.55, 0.0), (0.0, 0.05), (0.58, -0.02))) + tl(bez((-0.25, 0.14), (0.02, 0.22), (0.28, 0.13)), 0.6)
    if name == 'smile':
        return tl(bez((-0.70, -0.10), (0.0, 0.30), (0.72, -0.14))) + tl([(-0.78, -0.18), (-0.66, -0.06)], 0.7) + tl([(0.80, -0.22), (0.68, -0.10)], 0.7)
    if name == 'smirk':
        return tl(bez((-0.55, 0.06), (0.15, 0.16), (0.72, -0.16))) + tl([(0.80, -0.24), (0.68, -0.12)], 0.7)
    if name == 'frown':
        return tl(bez((-0.62, 0.10), (0.0, -0.12), (0.64, 0.12)))
    if name == 'flat':
        return tl([(-0.55, 0.0), (0.0, 0.01), (0.56, -0.01)], 1.15) + tl([(-0.62, -0.05), (-0.52, 0.03)], 0.6)
    if name == 'wobble':
        return tl([(-0.55, 0.10), (-0.30, 0.0), (-0.10, 0.06), (0.10, -0.02), (0.30, 0.05), (0.56, 0.12)])
    shapes = {  # cavity outline points (local), teeth band top/bottom, tongue
        'small': ([(-0.34, 0.0), (0.0, -0.12), (0.36, 0.0), (0.0, 0.22)], 0.07, 0, 0),
        'e': ([(-0.66, -0.04), (0.0, -0.12), (0.68, -0.05), (0.40, 0.12), (-0.38, 0.12)], 0.11, 0, 0),
        'a': ([(-0.58, -0.08), (0.0, -0.14), (0.60, -0.09), (0.40, 0.36), (0.0, 0.50), (-0.40, 0.34)], 0.12, 0, 1),
        'o': ([(-0.30, -0.06), (0.0, -0.20), (0.32, -0.04), (0.22, 0.30), (0.0, 0.36), (-0.22, 0.28)], 0.0, 0, 1),
        'u': ([(-0.20, 0.0), (0.0, -0.15), (0.21, 0.0), (0.0, 0.17)], 0.0, 0, 0),
        'fv': ([(-0.48, -0.02), (0.0, -0.12), (0.50, -0.02), (0.0, 0.16)], 0.14, 0, 0),
        'clench': ([(-0.62, -0.10), (0.0, -0.15), (0.64, -0.10), (0.60, 0.14), (0.0, 0.18), (-0.60, 0.13)], 0.15, 0.15, 0),
        'laugh': ([(-0.74, -0.16), (0.0, -0.20), (0.76, -0.18), (0.52, 0.42), (0.0, 0.58), (-0.50, 0.42)], 0.14, 0, 1),
        'scream': ([(-0.56, -0.20), (0.0, -0.30), (0.58, -0.20), (0.50, 0.70), (0.0, 0.92), (-0.48, 0.70)], 0.13, 0.10, 1),
        'grimace': ([(-0.86, -0.14), (-0.30, -0.22), (0.30, -0.20), (0.88, -0.16), (0.80, 0.18), (0.0, 0.26), (-0.78, 0.18)], 0.17, 0.17, 0),
        'yell': ([(-0.80, -0.30), (0.0, -0.42), (0.82, -0.30), (0.72, 0.85), (0.0, 1.15), (-0.70, 0.85)], 0.15, 0.12, 1),
    }
    pts, tt, tb, tg = shapes.get(name, shapes['small'])
    from cz3 import capsule2d as _c  # noqa
    import numpy as _np
    # smooth closed outline
    n = len(pts); sm = []
    for i in range(n):
        p0, p1, p2 = _np.array(pts[i - 1]), _np.array(pts[i]), _np.array(pts[(i + 1) % n])
        a, b = (p0 + p1) / 2, (p1 + p2) / 2
        sm += bez(tuple(a), tuple(p1), tuple(b), 6)
    poly = [T(x, y) for x, y in sm]
    cid = ctx.id()
    s = f'<clipPath id="m{cid}"><path d="{P(poly)}"/></clipPath><path d="{P(poly)}" fill="{CAV}"/>'
    g = ''
    top = min(y for _, y in pts)
    if tt:
        g += f'<path d="{P([T(-1, top - 0.2), T(1, top - 0.2), T(1, top + tt), T(-1, top + tt)])}" fill="{TEETH}"/>'
        k = 0
        for xx in (-0.36, -0.10, 0.12, 0.40):
            dy = 0.02 if key == 'crooked' and k == 2 else 0
            g += taper([T(xx, top - 0.05), T(xx + 0.01, top + tt + dy)], lw * 0.55)
            k += 1
        if key == 'crooked':
            g += f'<path d="{P([T(0.12, top + tt - 0.01), T(0.40, top + tt - 0.01), T(0.40, top + tt + 0.04), T(0.12, top + tt + 0.04)])}" fill="{TEETH}"/>'
    if tb:
        bot = max(y for _, y in pts)
        g += f'<path d="{P([T(-1, bot + 0.2), T(1, bot + 0.2), T(1, bot - tb), T(-1, bot - tb)])}" fill="{TEETH}"/>'
    if tg:
        bot = max(y for _, y in pts)
        cx, cy = T(0.08, bot - 0.05)
        g += f'<ellipse cx="{f(cx)}" cy="{f(cy)}" rx="{f(w * 0.24 * sx)}" ry="{f(w * 0.12)}" fill="{TONGUE}"/>'
    s += f'<g clip-path="url(#m{cid})">{g}</g>'
    s += f'<path d="{P(poly)}" fill="none" stroke="{INK}" stroke-width="{f(lw * 1.15)}" stroke-linejoin="round"/>'
    return s


# ------------------------------------------------------------------ eyes
def eye_svg(cx, cy, rx, ry, ang, state, pup, lidc, lw, ctx, upper_k=1.0):
    ca, sa = math.cos(ang), math.sin(ang)

    def T(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)
    if state == 'squeeze':
        return taper([T(-rx * 0.85, -ry * 0.80), T(rx * 0.75, -ry * 0.05), T(-rx * 0.85, ry * 0.70)], lw * 2.8, ends=0.25)
    if state in ('closed', 'happy'):
        k = -1 if state == 'happy' else 1
        return taper([T(*p) for p in bez((-rx * 0.95, 0), (0, k * ry * 0.55), (rx * 0.95, 0))], lw * 1.7)
    if state == 'wide':
        rx, ry = rx * 1.10, ry * 1.18
    pts = wob_ellipse(cx, cy, rx, ry, ang, f'e{rx:.0f}', 0.025, 40)
    cid = ctx.id()
    s = f'<clipPath id="e{cid}"><path d="{P(pts)}"/></clipPath><path d="{P(pts)}" fill="{WHITE}"/>'
    pr = min(rx, ry) * (0.13 if state != 'wide' else 0.09) * (0.65 if state == 'tiny' else 1.0)
    px = max(-1, min(1, pup[0])) * (rx - pr * 2.6); py = max(-1, min(1, pup[1])) * (ry - pr * 2.6)
    g = f'<ellipse cx="{f(T(px, py)[0])}" cy="{f(T(px, py)[1])}" rx="{f(pr)}" ry="{f(pr * 1.2)}" fill="{INK}" transform="rotate({f(math.degrees(ang))} {f(T(px, py)[0])} {f(T(px, py)[1])})"/>'
    lid_line = None
    if state in ('half', 'squint', 'angry', 'sad', 'sleepy'):
        top = {'half': -0.05, 'squint': -0.28, 'angry': -0.30, 'sad': -0.30, 'sleepy': 0.18}[state] * ry
        if state == 'angry':
            a, b = (-rx * 1.3, top - ry * 0.45), (rx * 1.3, top + ry * 0.45)   # inner (toward nose) side set by caller via ang sign
        elif state == 'sad':
            a, b = (-rx * 1.3, top + ry * 0.40), (rx * 1.3, top - ry * 0.45)
        else:
            a, b = (-rx * 1.3, top), (rx * 1.3, top)
        lid = [T(-rx * 1.4, -ry * 2), T(rx * 1.4, -ry * 2), T(*b), T(*a)]
        g += f'<path d="{P(lid)}" fill="{lidc}"/>'
        lid_line = [T(*p) for p in bez(a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + ry * 0.12), b)]
        if state == 'squint':
            bot = ry * 0.45
            g += f'<path d="{P([T(-rx * 1.4, ry * 2), T(rx * 1.4, ry * 2), T(rx * 1.3, bot), T(-rx * 1.3, bot)])}" fill="{lidc}"/>'
    s += f'<g clip-path="url(#e{cid})">{g}</g>'
    s += f'<path d="{P(pts)}" fill="none" stroke="{INK}" stroke-width="{f(lw * 0.75)}"/>'
    if lid_line:
        s += f'<g clip-path="url(#e{cid})">' + taper(lid_line, lw * 2.0, ends=0) + '</g>'
    else:  # thicker decisive upper lid
        up = [T(rx * math.cos(t), -ry * math.sin(t)) for t in np.linspace(0.15, math.pi - 0.15, 14)]
        s += taper(up, lw * 1.55 * upper_k)
    return s


# ------------------------------------------------------------------ the character builder
DEF_FACE = dict(eyes='open', look=None, brows=(0.0, 0.0, 0.0), mouth='rest', cheek=0.0, jaw=0.0, sweat=False, blush=False)


def _mir(v, side):
    return V(v[0] * side, v[1], v[2])


def build(cid, x, y, scale, pose=None, face=None, light=(-0.55, -0.83), uid='c', props_front=None, prop_hand=None, lw_k=1.0):
    """Returns (svg, info).  x,y = ground point (px), scale = px per unit."""
    c = CAST[cid]
    pose = dict(pose or {}); F = dict(DEF_FACE); F.update(face or {})
    ctx = Ctx(x, y, scale, light=light, uid=uid)
    ctx.lw *= lw_k
    yaw = pose.get('yaw', 0.0)
    Rb = Ry(yaw)
    Rp = Rb @ Rz(pose.get('hip_roll', 0.0))
    Rc = Rp @ Ry(pose.get('twist', 0.0)) @ Rx(-pose.get('lean', 0.0)) @ Rz(pose.get('side', 0.0))
    hy, hp, hr = pose.get('head', (0.0, 0.0, 0.0))
    Rh = Rc @ Ry(hy) @ Rx(-hp) @ Rz(hr)
    root = V(*pose.get('root', (0.0, 0.0, 0.0)))
    drop = pose.get('drop') or 0.0
    if pose.get('sit'):
        drop = c.hip_h - getattr(c, 'seat_h', c.hip_h * 0.58)
    pel = root + V(0, -c.hip_h + drop, 0)
    # ---- legs (feet planted from ground placements)
    legs = {}
    for side, nm in ((1, 'legL'), (-1, 'legR')):
        lp = pose.get(nm, {})
        fx, fz = lp.get('foot', (0.11, 0.0)); lift = lp.get('lift', 0.0)
        hip = pel + Rp @ V(side * c.hip_w, 0.02, 0)
        ank = root + Rb @ V(side * fx, 0, fz) + V(0, -c.foot_h - lift, 0)
        pole = Rb @ unit(_mir(lp.get('pole', (0.15, 0, 1)), side))
        knee, ank = ik2(hip, ank, c.thigh, c.shin, pole)
        fd = Rb @ unit(_mir(lp.get('toe', (0.12, 0, 1)), side))
        legs[side] = (hip, knee, ank, fd)
    # ---- torso / arms skeleton
    sh = {s: pel + Rc @ V(s * c.sh_w, -c.sh_y, 0) for s in (1, -1)}
    neck0 = pel + Rc @ V(0, -c.neck_y, 0)
    neck1 = neck0 + Rc @ V(0, -c.neck_len, 0)
    hc = neck1 + Rh @ V(*c.head_off)
    chest_c = pel + Rc @ V(0, -c.sh_y * 0.75, 0)
    armlen = c.upper + c.fore
    arms = {}
    grips = {}
    eye = hc + Rh @ V(0, 0.02, 0.35)

    def _is_ref(sd):
        return bool(pose.get('armL' if sd == 1 else 'armR', {}).get('grip', {}).get('ref'))
    for side in sorted((1, -1), key=lambda sd: 1 if _is_ref(sd) else 0):
        nm = 'armL' if side == 1 else 'armR'
        ap = pose.get(nm, {})
        pole = Rc @ unit(_mir(ap.get('pole', (0.25, 0.0, -1.0)), side))
        g = ap.get('grip')
        if g and (not g.get('ref') or -side in grips):
            # ---- V3 prop contact: solve the hand FROM the phone, then IK the arm to that wrist
            if g.get('ref'):
                pg = grips[-side]
                Pp, u, v, s_ = pg['P'], pg['u'], -pg['v'], pg['s']
            else:
                at = V(*g['at'])
                fr = g.get('frame', 'root')
                Pp = (chest_c + Rc @ at) if fr == 'chest' else (root + Rb @ at if fr == 'body' else root + at)
                sv = unit(V(*g.get('s', (0.0, 0.0, -1.0))))
                upv = V(*g.get('up', (0.0, -1.0, 0.0)))
                if fr == 'body':
                    sv, upv = Rb @ sv, Rb @ upv
                aim = g.get('aim', 0.0)
                if aim > 0:
                    sv = unit(sv * (1 - aim) + unit(eye - Pp) * aim)
                u, v, s_ = GR.phone_frame(Pp, sv, upv, (Rc @ V(side, 0, 0)) if g.get('side_dir') is None else V(*g['side_dir']))
            Wt, fdir, n, tdir, tp = GR.hand_from_phone(c, Pp, u, v, s_, g)
            hold = float(g.get('hold', 1.0))
            off = V(*g.get('off', (0.0, 0.0, 0.0))) * (1 - hold)
            E, Wr = ik2(sh[side], Wt + off, c.upper, c.fore, pole)
            gap = float(np.linalg.norm(Wr - (Wt + off))) * ctx.s
            if hold >= 0.999 and not g.get('ref'):
                Pp = Pp + (Wr - Wt)          # held: the phone is carried by the hand, never left behind
                gap = 0.0
            shift = Wr - Wt
            tm, tt = tp[0] + shift, tp[1] + shift
            if hold < 1:
                tt = tt + v * 0.14 * c.hand * (1 - hold) - s_ * 0.10 * c.hand * (1 - hold)
            co, cp = CURL[g.get('open', 'open')][0], CURL[g.get('curl', 'phone')][0]
            curls = [(a0 + (a1 - a0) * hold, b0 + (b1 - b0) * hold) for (a0, b0), (a1, b1) in zip(co, cp)]
            arms[side] = (E, Wr, fdir, n, 'phone', 'grip')
            ua, wa = GR.phone_axes(u, v, g if not g.get('ref') else grips[-side]['g'])
            grips[side] = dict(g=(g if not g.get('ref') else grips[-side]['g']), ua=ua, wa=wa, P=Pp, u=u, v=v, s=s_, tdir=tdir, tp=(tm, tt), curls=curls, screen=g.get('screen', ('glow', '#bfe3f2')),
                               ref=bool(g.get('ref')), gap=gap, hold=hold)
            continue
        if 'wt' in ap:        # world-space wrist target (for prop / table contact)
            T = V(*ap['wt'])
        else:
            T = sh[side] + Rc @ (_mir(ap.get('w', (0.10, 0.92, 0.10)), side) * armlen)
        E, Wr = ik2(sh[side], T, c.upper, c.fore, pole)
        fd = Wr - E
        n = Rc @ unit(_mir(ap.get('palm', (-1.0, 0.0, 0.25)), side))
        if 'fdir' in ap:
            fd = Rc @ _mir(ap['fdir'], side)
        arms[side] = (E, Wr, fd, n, ap.get('hand', 'relax'), ap.get('prop'))
    sk, ss = c.skin, c.skin_s
    col = {'shirt': (c.shirt, c.shirt_s), 'pants': (c.pants, c.pants_s)}
    out_back, out_mid, out_front = [], [], []

    def legsvg(side):
        hip, knee, ank, fd = legs[side]
        r0, r1, r2 = c.leg_r
        cov = c.shorts
        parts = []
        lowc = (c.pants, c.pants_s) if cov >= 1.0 else (sk, ss)
        parts.append(cap_part(ctx, knee, r1, ank, r2, *lowc))
        parts.append(cap_part(ctx, hip, r0, knee, r1, *((c.pants, c.pants_s) if cov >= 1.0 else (sk, ss))))
        if cov < 1.0:   # shorts leg over the thigh
            e = hip + (knee - hip) * cov
            parts.append(cap_part(ctx, hip, r0 * 1.22, e, r0 * 1.18, c.pants, c.pants_s, flat=True))
        shoe_c = ank + fd * 0.07 + V(0, 0.02, 0)
        fw = unit(fd); up = V(0, -1, 0); sd = unit(np.cross(up, fw))
        Rs = np.column_stack([sd, up, fw])
        shoe = ell_part(ctx, shoe_c, Rs, (0.075 * c.hip_h / 0.7 + 0.01, 0.045, 0.13 * c.hip_h / 0.7 + 0.01), c.shoe, c.shoe_s, f'{cid}sh{side}', 0.02)
        g = group(ctx, parts)
        if cov < 1.0:
            e = hip + (knee - hip) * cov
            a, b = ctx.sp(e), ctx.sp(knee)
            d = unit(np.array(b) - np.array(a)); nn = np.array([-d[1], d[0]]) * r0 * 1.18 * ctx.s
            g += taper([tuple(np.array(a) + nn), tuple(np.array(a) - nn)], ctx.lw * 1.1, ends=0)
        else:  # knee crease
            kp = ctx.sp(knee)
            g += taper([(kp[0] - r1 * ctx.s * 0.4, kp[1] - r1 * ctx.s * 0.2), (kp[0] + r1 * ctx.s * 0.3, kp[1] + r1 * ctx.s * 0.1)], ctx.lw * 0.8)
        g += group(ctx, [shoe])
        return g, max(knee[2], ank[2])

    def armsvg_back(side):
        return armsvg(side, True, use_torso=False)

    def armsvg(side, with_sleeve, use_torso=True):
        """single-silhouette arm: upper+fore+palm unioned with a soft elbow; sleeve tube merges into the shirt at the shoulder.
        Grip arms return (under_phone, phone, over_phone) so the phone sits between palm-back and the front fingers."""
        E, Wr, fd, n, hk, prop = arms[side]
        S = sh[side]
        r0, r1, r2 = c.arm_r
        lw = ctx.lw
        gp = grips.get(side)
        if gp:
            palm, fingers, thumb = hand_parts(ctx, c, Wr, fd, n, side, 'phone', f'{cid}h{side}', structured='grip',
                                              curls=gp['curls'], tdir=gp['tdir'], thumb_pts=gp['tp'])
            dback, dfront = [], []
        else:
            palm, dback, dfront = hand_parts(ctx, c, Wr, fd, n, side, hk, f'{cid}h{side}', structured=True)
        armg = L.unite([cap_part(ctx, S, r0, E, r1, sk, ss).poly, cap_part(ctx, E, r1, Wr, r2, sk, ss).poly])
        armg = L.closing(armg, r1 * ctx.s * 0.9)
        sil = L.closing(L.G(palm.poly).union(armg), r2 * ctx.s * 0.6)
        body = L.rim(sil, lw) + L.shaded(ctx, sil, sk, ss, r1 * ctx.s)
        g = ''
        for dg in dback:             # fingers behind the palm: each its own outline so the gaps between fingers read
            g += group(ctx, dg, lw=lw * 0.85)
        sleeve = ''
        if with_sleeve:
            sl = c.sleeve
            if sl <= 1.0:
                e = S + (E - S) * sl
                slv = L.unite([cap_part(ctx, S, r0 * 1.22, e, r0 * 1.24, c.shirt, c.shirt_s, flat=True).poly])
            else:
                e = E + (Wr - E) * min(1.0, sl - 1.0)
                slv = L.unite([cap_part(ctx, S, r0 * 1.22, E, r1 * 1.34, c.shirt, c.shirt_s).poly,
                               cap_part(ctx, E, r1 * 1.34, e, r2 * 1.50, c.shirt, c.shirt_s, flat=True).poly])
                slv = L.closing(slv, r1 * ctx.s * 0.9)
            line = slv.boundary
            # the sleeve root sits inside the shirt's shoulder ball: drop its outline there so the shoulder and sleeve read as one shape
            bx, by = ctx.sp(sh[side] + Rc @ V(-side * 0.02, 0.01, 0))
            line = line.difference(L.Point(bx, by).buffer(max(1.0, c.sh_r * 0.9 * ctx.s - lw * 1.3)))
            if use_torso and torso_geom is not None:
                hx, hy = ctx.sp(e)
                reach = 0.80 * float(np.hypot(hx - bx, hy - by)) + r0 * 1.1 * ctx.s
                line = line.difference(torso_geom.buffer(-lw * 1.6).intersection(L.Point(bx, by).buffer(max(1.0, reach))))
            sleeve = L.stroke(line, lw) + L.shaded(ctx, slv, c.shirt, c.shirt_s, r0 * ctx.s * 1.4)
        if not gp:
            g += body
            if prop == 'phone':
                g += phone_svg(ctx, c, Wr, fd, n, side)
            for dg in dfront:
                g += group(ctx, dg, lw=lw * 0.85)
            return g + sleeve
        # ---- grip layering, decided by which face of the phone the camera sees
        fing = ''.join(group(ctx, dg, lw=lw * 0.85) for dg in fingers)
        thb = group(ctx, thumb, lw=lw * 0.85)
        ph = '' if gp['ref'] else GR.phone_svg(ctx, c, gp['P'], gp['ua'], gp['wa'], gp['s'], gp['screen'])
        sz = gp['s'][2]
        pcx, pcy = ctx.sp(Wr + unit(fd) * 0.26 * c.hand)
        cidc = ctx.id()
        pref = gp if not gp['ref'] else grips[-side]
        h_, w_, d_ = GR.phone_dims(c)
        cor = [ctx.sp(pref['P'] + pref['ua'] * a_ * h_ / 2 + pref['wa'] * b_ * w_ / 2 + pref['s'] * e_ * d_ / 2) for a_ in (-1, 1) for b_ in (-1, 1) for e_ in (-1, 1)]
        area = __import__('shapely.geometry', fromlist=['MultiPoint']).MultiPoint(cor).convex_hull.buffer(lw * 1.2)
        area = area.intersection(L.Point(pcx, pcy).buffer(0.80 * c.hand * ctx.s))
        clip = f'<clipPath id="g{cidc}"><path d="{L.gpath(area)}"/></clipPath>'
        palm_over = clip + f'<g clip-path="url(#g{cidc})">{L.ring(sil, lw) + L.shaded(ctx, sil, sk, ss, r1 * ctx.s)}</g>'
        if gp['hold'] < 0.5 or abs(sz) < 0.25:        # approaching / phone edge-on: the hand is in front of the slab
            return body + sleeve, ph, palm_over + fing + thb
        if sz < 0:      # camera sees the phone BACK: thumb behind the phone, palm-back + wrapped fingers in front of it
            return thb + body + sleeve, ph, palm_over + fing
        return body + sleeve + fing, ph, thb       # camera sees the SCREEN: palm/fingers behind, thumb over the screen edge

    # ---- arm/leg ordering
    def arm_front(side):
        E, Wr = arms[side][0], arms[side][1]
        return max(E[2], Wr[2], sh[side][2] + 0.02) > chest_c[2] - 0.02
    leg_svgs = {s: legsvg(s) for s in (1, -1)}
    front_legs = [s for s in (1, -1) if legs[s][1][2] > pel[2] + 0.22 and legs[s][1][1] < pel[1] + c.thigh * 0.6]
    back_legs = [s for s in (1, -1) if s not in front_legs]
    back_legs.sort(key=lambda s: leg_svgs[s][1])
    svg = ''
    # back hair (cap) when facing camera
    head_yaw_world = math.degrees(math.atan2((Rh @ V(0, 0, 1))[0], (Rh @ V(0, 0, 1))[2]))
    facing_away = abs(head_yaw_world) > 100
    hair_back = []
    for k, (cc, rr) in enumerate(c.hair_cap):
        C = hc + Rh @ V(*cc)
        hair_back.append(ell_part(ctx, C, Rh, rr, c.hair, c.hair_s, f'{cid}hc{k}', 0.035))
    if not facing_away:
        svg += group(ctx, hair_back)
    # ---- torso group
    tparts = []
    tparts.append(cap_part(ctx, neck0 + Rc @ V(0, 0.04, 0), c.neck_r, neck1 + Rh @ V(0, 0.02, 0), c.neck_r * 0.95, ss, None))
    tparts[-1].noshade = True
    for fr, cc, rr, ck in c.torso:
        R = Rp if fr == 'pel' else Rc
        C = pel + R @ V(*cc)
        tparts.append(ell_part(ctx, C, R, rr, *col[ck], f'{cid}t{cc}', 0.02))
    tparts.sort(key=lambda p: 0 if p.fill == ss else (1 if p.fill == c.pants else 2))
    for s in (1, -1):
        tparts.append(ell_part(ctx, sh[s] + Rc @ V(-s * 0.02, 0.01, 0), Rc, (c.sh_r * 0.9, c.sh_r * 0.9, c.sh_r * 0.9), c.shirt, c.shirt_s, f'{cid}sb{s}', 0.02))
    textra = ''
    if c.band:   # chest band clipped to the shirt
        cidc = ctx.id()
        sh_polys = [p for p in tparts if p.fill == c.shirt]
        textra += f'<clipPath id="b{cidc}">' + ''.join(f'<path d="{P(p.poly)}"/>' for p in sh_polys) + '</clipPath>'
        a0 = pel + Rc @ V(0, c.band_y[0], 0); a1 = pel + Rc @ V(0, c.band_y[1], 0)
        xa = Rc @ V(1, 0, 0)
        pa = [ctx.sp(a0 - xa), ctx.sp(a0 + xa), ctx.sp(a1 + xa), ctx.sp(a1 - xa)]
        lx, ly = ctx.light
        textra += f'<g clip-path="url(#b{cidc})"><path d="{P(pa)}" fill="{c.band}"/>' + taper([pa[0], pa[1]], ctx.lw * 0.9, ends=0) + taper([pa[3], pa[2]], ctx.lw * 0.9, ends=0) + '</g>'
    # collar line (neck ellipse in chest plane)
    nc = neck0 + Rc @ V(0, -0.01, 0.02)
    colp = [ctx.sp(nc + Rc @ V(c.neck_r * 1.25 * math.cos(t), 0.035 * math.sin(t) + 0.0, c.neck_r * 1.1 * math.sin(t))) for t in np.linspace(0.1, math.pi - 0.1, 12)]
    zc = (Rc @ V(0, 0, 1))[2]
    if zc > 0.1:
        textra += taper(colp, ctx.lw * 1.0)
    # kurta placket / pocket
    if (cid == 'mamaji' or 'placket' in c.extras) and zc > 0.2:
        a = pel + Rc @ V(0.0, -0.80, 0.27); b = pel + Rc @ V(0.0, -0.42, 0.40)
        textra += taper([ctx.sp(a), ctx.sp(b)], ctx.lw * 0.8)
        for k in range(3):
            q = a + (b - a) * (0.2 + 0.3 * k)
            qx, qy = ctx.sp(q)
            textra += f'<circle cx="{f(qx)}" cy="{f(qy)}" r="{f(ctx.lw * 1.2)}" fill="#8a6a3c"/>'
        pk = pel + Rc @ V(0.18, -0.66, 0.30)
        if (Rc @ V(0.3, 0, 1))[2] > 0.1:
            pp = [ctx.sp(pk + Rc @ V(dx, dy, 0)) for dx, dy in ((-0.08, 0), (0.08, 0), (0.08, 0.12), (-0.08, 0.12))]
            for k, pc_ in enumerate(('#2c5fa8', '#c0392b')):
                q0 = ctx.sp(pk + Rc @ V(-0.04 + k * 0.05, -0.06, 0.01)); q1 = ctx.sp(pk + Rc @ V(-0.04 + k * 0.05, 0.03, 0.01))
                textra += f'<path d="M{f(q0[0])},{f(q0[1])} L{f(q1[0])},{f(q1[1])}" stroke="{pc_}" stroke-width="{f(ctx.lw * 2.2)}" stroke-linecap="round"/>'
            textra += f'<path d="{P(pp)}" fill="{c.shirt}" stroke="{INK}" stroke-width="{f(ctx.lw * 0.9)}"/>'
    if 'pocket' in c.extras and zc > 0.2:
        pk = pel + Rc @ V(0.16, -0.70, 0.22)
        if (Rc @ V(0.3, 0, 1))[2] > 0.1:
            pp = [ctx.sp(pk + Rc @ V(dx, dy, 0)) for dx, dy in ((-0.08, 0), (0.08, 0), (0.08, 0.11), (0.0, 0.14), (-0.08, 0.11))]
            textra += f'<path d="{P(pp)}" fill="{c.shirt}" stroke="{INK}" stroke-width="{f(ctx.lw * 0.8)}"/>'
        a = pel + Rc @ V(0.0, -0.86, 0.22); b = pel + Rc @ V(0.0, -0.30, 0.25)
        textra += taper([ctx.sp(a), ctx.sp(b)], ctx.lw * 0.7)
    torso_geom = L.unite([p.poly for p in tparts if p.fill == c.shirt])
    for s in back_legs:
        svg += leg_svgs[s][0]
    back_arms = [s for s in (1, -1) if not arm_front(s) and s not in grips]
    front_arms = [s for s in (1, -1) if arm_front(s) or s in grips]
    back_arms.sort(key=lambda s: arms[s][1][2])
    for s in back_arms:
        svg += armsvg_back(s)
    svg += group(ctx, tparts, extra=textra)
    for s in front_legs:
        svg += leg_svgs[s][0]
    # ---- head
    head_svg, hinfo = build_head(ctx, c, cid, hc, Rh, F, hair_back if facing_away else None)
    arms_over_head = [s for s in front_arms if (max(arms[s][0][2], arms[s][1][2]) > hc[2] + 0.12 and arms[s][1][1] < hc[1] + 0.6)
                      or (arms[s][1][1] < neck1[1] and arms[s][1][2] > hc[2] - 0.12)]
    arms_over_head += [s for s in grips if s in front_arms and s not in arms_over_head and grips[s]['P'][1] < neck1[1]]   # phone at the ear: over the head
    if any(s in grips for s in arms_over_head):       # a two-hand grip is drawn as one unit
        arms_over_head = sorted(set(arms_over_head) | set(grips))
    arms_mid = [s for s in front_arms if s not in arms_over_head]
    arms_mid.sort(key=lambda s: arms[s][1][2])

    def emit(sides):
        out = ''
        for s in sides:
            if s not in grips:
                out += armsvg(s, True)
        gs = [s for s in sides if s in grips]
        if gs:
            parts = {s: armsvg(s, True) for s in gs}
            out += ''.join(parts[s][0] for s in gs) + ''.join(parts[s][1] for s in gs) + ''.join(parts[s][2] for s in gs)
        return out
    svg += emit(arms_mid)
    svg += head_svg
    svg += emit(arms_over_head)
    pg = next((grips[s] for s in grips if not grips[s]['ref']), None)
    info = dict(phone=(ctx.sp(pg['P']) if pg else None), phone_s=(pg['s'] if pg else None),
                grip_gap=max([g_['gap'] for g_ in grips.values() if g_['hold'] >= 0.999] or [0.0]), head=hc, wrist={s: arms[s][1] for s in arms}, ctx=ctx, Rh=Rh, ankles={s: legs[s][2] for s in legs}, pel=pel)
    return svg, info


def _cap(ctx, c, S):
    """hide the near-shoulder root seam: small shirt-colour cap over the arm root."""
    x, y = ctx.sp(S)
    r = c.sh_r * ctx.s * 0.78
    return f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="{c.shirt}"/>'


def build_head(ctx, c, cid, hc, Rh, F, hair_back_after):
    sk, ss = c.skin, c.skin_s
    zf = (Rh @ V(0, 0, 1))[2]           # face toward camera
    xax = Rh @ V(1, 0, 0); yax = Rh @ V(0, 1, 0)
    ux = unit(np.array([xax[0], xax[1]])) if abs(xax[0]) + abs(xax[1]) > 1e-3 else np.array([1.0, 0])
    uy = unit(np.array([yax[0], yax[1]]))
    jaw = F.get('jaw', 0.0); cheek = F.get('cheek', 0.0)
    out = ''
    # ears behind the head
    ear_parts_after = []
    pre = []
    for k, (cc, rr) in enumerate(c.ears):
        C = hc + Rh @ V(*cc)
        p = ell_part(ctx, C, Rh, rr, sk, ss, f'{cid}ear{k}', 0.03)
        if C[2] > hc[2] + 0.02:
            ear_parts_after.append((p, C, cc))
        else:
            pre.append(p)
    hp = []
    for k, (cc, rr) in enumerate(c.head):
        cc = list(cc)
        if k in (1, 2):
            cc[1] -= cheek * 0.04
        if k == 3:       # jaw drop stretches the chin mass itself (E3/E4 silhouette change), not just the mouth
            cc[1] += jaw * 0.16
            rr = (rr[0] * (1 + 0.10 * jaw), rr[1] * (1 + 0.85 * jaw), rr[2])
        hp.append(ell_part(ctx, hc + Rh @ V(*cc), Rh, rr, sk, ss, f'{cid}hd{k}', 0.022))
    nb = c.nose.get('blob')
    if nb:
        hp.append(ell_part(ctx, hc + Rh @ V(*nb[0]), Rh, nb[1], sk, ss, f'{cid}nb', 0.02))
    if pre:
        out += group(ctx, pre)
    # head silhouette with a contour shadow, plus hair cast shadow on the forehead
    cid_h = ctx.id()
    out += group(ctx, hp, shade_k=0.17)
    clip = f'<clipPath id="h{cid_h}">' + ''.join(f'<path d="{P(p.poly)}"/>' for p in hp) + '</clipPath>'
    hf_parts = []
    for k, (cc, rr) in enumerate(c.hair_front):
        C = hc + Rh @ V(*cc)
        if C[2] > hc[2] - 0.12 or hair_back_after is not None:
            hf_parts.append(ell_part(ctx, C, Rh, rr, c.hair, c.hair_s, f'{cid}hf{k}', 0.04))
    if hf_parts and hair_back_after is None:
        lx, ly = ctx.light
        sh = ''.join(f'<path d="{P([(x - lx * 0.10 * p.r, y + 0.16 * p.r) for x, y in p.poly])}" fill="{ss}"/>' for p in hf_parts)
        out += clip + f'<g clip-path="url(#h{cid_h})">{sh}</g>'
    # near ears in front of the head
    for p, C, cc in ear_parts_after:
        out += group(ctx, [p])
        en = Rh @ unit(V(cc[0], 0, 0))
        if en[2] > 0.15:
            ex, ey = ctx.sp(C); s_ = ctx.s
            sgn = 1 if cc[0] > 0 else -1
            out += taper([(ex + ux[0] * sgn * 0.01 * s_ + uy[0] * -0.06 * s_, ey + uy[1] * -0.06 * s_),
                          (ex - ux[0] * sgn * 0.035 * s_, ey + 0.0 * s_), (ex + ux[0] * sgn * 0.005 * s_ + uy[0] * 0.05 * s_, ey + uy[1] * 0.05 * s_)], ctx.lw * 0.9)
    if 'earrings' in c.extras:
        for k, (cc, rr) in enumerate(c.ears):
            C = hc + Rh @ V(cc[0], cc[1] + rr[1] * 1.05, cc[2] + 0.02)
            if C[2] > hc[2] - 0.15:
                ex, ey = ctx.sp(C)
                out += f'<circle cx="{f(ex)}" cy="{f(ey + 0.03 * ctx.s)}" r="{f(0.035 * ctx.s)}" fill="#e8b93a" stroke="{INK}" stroke-width="{f(ctx.lw * 0.7)}"/>'
    # ---- face decals
    if zf > -0.30:
        out += face_decals(ctx, c, cid, hc, Rh, F, ux, uy)
    # ---- hair front / cap over everything when seen from behind
    if hair_back_after is not None:
        out += group(ctx, hair_back_after + hf_parts)
    elif hf_parts:
        out += group(ctx, hf_parts)
    if 'glasses' in c.extras and zf > -0.1:
        out += glasses(ctx, c, hc, Rh)
    ph = F.get('phones')
    if ph is not None:
        out += headphones(ctx, c, hc, Rh, ph)
    if F.get('sweat'):
        p = ctx.sp(hc + Rh @ V(-0.36, -0.30, 0.30))
        r = 0.05 * ctx.s
        out += f'<path d="M{f(p[0])},{f(p[1] - r * 1.6)} Q{f(p[0] + r)},{f(p[1])} {f(p[0])},{f(p[1] + r)} Q{f(p[0] - r)},{f(p[1])} {f(p[0])},{f(p[1] - r * 1.6)} Z" fill="#cdeefa" stroke="{INK}" stroke-width="{f(ctx.lw * 0.8)}"/>'
    return out, None


def headphone_cups(c, hc, Rh, k):
    """world positions of the two cups: k=0 resting round the neck, k=1 over the ears."""
    out = []
    for cc, rr in c.ears:
        on = np.array(cc, float) + np.array([np.sign(cc[0]) * 0.05, 0.0, 0.02])
        off = np.array([np.sign(cc[0]) * 0.27, 0.50, 0.16])
        out.append(hc + Rh @ V(*(off + (on - off) * k)))
    return out


def headphones(ctx, c, hc, Rh, k):
    cups = headphone_cups(c, hc, Rh, k)
    top = min([cc[1] - rr[1] for cc, rr in c.hair_cap + c.hair_front] + [-c.face_r[1]]) - 0.04
    # band: over the crown when on, a loose loop under the chin when round the neck
    pts = []
    for th in np.linspace(0, math.pi, 18):
        ex = c.ears[0][0][0] * 1.08
        on = V(ex * math.cos(th), c.ears[0][0][1] + (top - c.ears[0][0][1]) * math.sin(th), -0.02)
        off = V(0.27 * math.cos(th), 0.50 + 0.16 * math.sin(th), 0.20)
        pts.append(ctx.sp(hc + Rh @ (off + (on - off) * k)))
    out = taper(pts, ctx.lw * 3.2, ink=INK, ends=0) + taper(pts, ctx.lw * 1.8, ink='#c0392b', ends=0)
    for C in cups:
        x, y = ctx.sp(C); r = 0.11 * ctx.s
        out += f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(r * 0.8)}" ry="{f(r)}" fill="#c0392b" stroke="{INK}" stroke-width="{f(ctx.lw * 1.1)}"/>'
        out += f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(r * 0.42)}" ry="{f(r * 0.6)}" fill="#2a2d35"/>'
    return out


def surf_normal(c, p):
    a, b, cc = c.face_r
    return unit(V(p[0] / a ** 2, p[1] / b ** 2, p[2] / cc ** 2))


def face_decals(ctx, c, cid, hc, Rh, F, ux, uy):
    out = ''
    s = ctx.s; lw = ctx.lw
    jaw = F.get('jaw', 0.0); cheek = F.get('cheek', 0.0)
    roll = math.atan2(ux[1], ux[0])
    look = F.get('look')
    # eyes: far first
    eyes = []
    for k, (cc, rx, ry) in enumerate(c.eyes):
        C = hc + Rh @ V(*cc)
        nz = (Rh @ surf_normal(c, cc))[2]
        eyes.append((C[2], k, C, rx, ry, nz, cc))
    eyes.sort()
    st = F['eyes']
    pr_offsets = {}
    for z, k, C, rx, ry, nz, cc in eyes:
        if nz < 0.12:
            continue
        sx = max(0.30, nz) ** 0.75
        ex, ey = ctx.sp(C)
        # gaze
        if look is None:
            g = V(0, 0, 1)
        elif isinstance(look, str) and look == 'cam':
            g = V(0, 0, 1)
        else:
            g = unit(V(*look) - C) if len(look) == 3 else V(look[0], look[1], 0.6)
        gx = np.dot(g, Rh @ V(1, 0, 0)); gy = np.dot(g, Rh @ V(0, 1, 0))
        pup = (gx * 1.6, gy * 1.5)
        est = st
        if st == 'angry' and cc[0] < 0:
            est = 'angry'
        lid_squeeze = cheek * 0.35
        ek = F.get('eyek')
        if ek:
            rx = rx * ek[k]; ry = ry * ek[k]
        angle = roll + (0.0)
        e_ry = ry * s * (1 - lid_squeeze)
        e_svg_ang = angle
        if st in ('angry', 'sad', 'squeeze'):
            # mirror lid slant for the right eye so the inner corners agree
            if cc[0] < 0:
                e_svg = eye_svg(ex, ey, rx * s * sx, e_ry, e_svg_ang + math.pi, est, (-pup[0], -pup[1]), c.lid, lw, ctx)
            else:
                e_svg = eye_svg(ex, ey, rx * s * sx, e_ry, e_svg_ang, est, pup, c.lid, lw, ctx)
        else:
            e_svg = eye_svg(ex, ey, rx * s * sx, e_ry, e_svg_ang, est, pup, c.lid, lw, ctx)
        out += e_svg
        pr_offsets[k] = (ex, ey, rx * s * sx, e_ry)
    # brows
    rz, tl, asy = F['brows']
    for z, k, C, rx, ry, nz, cc in eyes:
        if k not in pr_offsets or F['eyes'] in ('closed',) and False:
            continue
        ex, ey, erx, ery = pr_offsets[k]
        inner = -1 if cc[0] > 0 else 1         # toward the nose in head x
        lift = (ry * 1.25 + 0.05 + rz * 0.05 + (asy * 0.05 if cc[0] < 0 else 0)) * s
        if F['eyes'] == 'wide':
            lift += 0.03 * s
        bc = np.array([ex, ey]) - uy * lift
        bw = erx * (1.05 if c.brow == 'wedge' else 1.15)
        pin = bc + ux * inner * bw * 0.55 + uy * tl * 0.06 * s
        pout = bc - ux * inner * bw * 0.55 - uy * tl * 0.015 * s
        mid = (pin + pout) / 2 - uy * (0.03 * s) - uy * tl * 0.01 * s
        wdt = {'wedge': 0.050, 'bushy': 0.060, 'line': 0.018}[c.brow] * s
        out += taper(bez(tuple(pout), tuple(mid), tuple(pin)), wdt, ink=c.hair if c.brow == 'bushy' else INK, ends=0.35)
        if c.brow == 'bushy':
            out += taper(bez(tuple(pout), tuple(mid), tuple(pin)), wdt * 0.35, ends=0.35)
    # crease lines (adult)
    zf = (Rh @ V(0, 0, 1))[2]
    if 'crease' in c.extras and zf > 0.3:
        for k in range(2):
            a = ctx.sp(hc + Rh @ V(-0.12, -0.38 - k * 0.06, 0.36)); b = ctx.sp(hc + Rh @ V(0.14, -0.39 - k * 0.06, 0.36))
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 0.02 * s)
            out += taper(bez(a, m, b), lw * 0.7)
    if 'bindi' in c.extras:
        bl = V(0.02, -0.25 if cid != 'bua' else -0.22, 0.0)
        bl[2] = c.face_r[2] * math.sqrt(max(0.0, 1 - (bl[0] / c.face_r[0]) ** 2 - (bl[1] / c.face_r[1]) ** 2))
        if (Rh @ surf_normal(c, bl))[2] > 0.2:
            bx, by = ctx.sp(hc + Rh @ bl)
            out += f'<circle cx="{f(bx)}" cy="{f(by)}" r="{f(0.032 * s)}" fill="#d1262f" stroke="{INK}" stroke-width="{f(lw * 0.5)}"/>'
    if F.get('crease') and zf > 0.3:        # brow-knot creases (frustration / anger / disgust)
        for k in (-1, 1):
            a = ctx.sp(hc + Rh @ V(0.02 + k * 0.035, -0.26, 0.42)); b = ctx.sp(hc + Rh @ V(0.02 + k * 0.05, -0.16, 0.44))
            out += taper([a, b], lw * 0.8)
    # nose
    ns = c.nose
    tipL = V(*ns['at']); tip = hc + Rh @ tipL
    nz = (Rh @ surf_normal(c, tipL))[2]
    facing = np.sign((Rh @ V(0, 0, 1))[0]) or 1.0
    if nz > 0.05:
        tx, ty = ctx.sp(tip)
        if ns['style'] == 'mark':
            d = 0.05 * s
            out += taper(bez((tx - facing * d * 0.6 * (0.3 + abs(zf)), ty - d * 1.0), (tx + facing * d * 0.9, ty - d * 0.1), (tx - facing * d * 0.2, ty + d * 0.45)), lw * 1.1)
        else:
            br = ctx.sp(hc + Rh @ V(*ns['bridge']))
            side = -facing if abs(zf) < 0.97 else 1.0
            ctrl = (br[0] + (tx - br[0]) * 0.5 + side * 0.025 * s, br[1] + (ty - br[1]) * 0.5)
            out += taper(bez(br, ctrl, (tx, ty)), lw * 1.15, ends=0.3)
            out += taper(bez((tx, ty), (tx + facing * 0.01 * s, ty + 0.04 * s), (tx - facing * 0.06 * s, ty + 0.035 * s)), lw * 1.1)
    # mouth
    mc, mw = c.mouth
    mcl = V(mc[0], mc[1] + jaw * 0.09, mc[2])
    M3 = hc + Rh @ mcl
    mnz = (Rh @ surf_normal(c, mcl))[2]
    if mnz > -0.08:
        sx = max(0.42, mnz)
        Mx, My = ctx.sp(M3)
        name = F['mouth']
        w = mw * s * (1 + 0.25 * jaw)
        out += mouth_svg(name, (Mx, My), tuple(ux), tuple(uy), w, lw, sx, c.teeth, ctx)
        if 'stache' in c.extras:
            out += stache(ctx, c, hc, Rh, mcl, sx, ux, uy)
        if 'stubble' in c.extras:
            rng = np.random.RandomState(7)
            for _ in range(16):
                u, v = rng.uniform(-0.28, 0.28), rng.uniform(0.38, 0.50)
                q = hc + Rh @ V(u, v + jaw * 0.08, 0.30)
                if (Rh @ surf_normal(c, (u, v, 0.3)))[2] > 0.15:
                    qx, qy = ctx.sp(q)
                    out += f'<circle cx="{f(qx)}" cy="{f(qy)}" r="{f(lw * 0.55)}" fill="{INK}" opacity="0.7"/>'
        # cheek crease on the near side
        cs = 1 if (Rh @ V(1, 0, 0))[2] < 0 else -1
        cpt = hc + Rh @ V(mc[0] + cs * mw * 0.62, mc[1] - 0.05 - cheek * 0.03, mc[2] - 0.04)
        if (Rh @ surf_normal(c, (cs * 0.3, mc[1], 0.35)))[2] > 0.25:
            px, py = ctx.sp(cpt)
            out += taper(bez((px + ux[0] * cs * 0.005 * s, py - 0.05 * s), (px + ux[0] * cs * 0.03 * s, py), (px, py + 0.045 * s)), lw * 0.85)
    if F.get('blush'):
        for sgn in (1, -1):
            q = hc + Rh @ V(sgn * 0.30, 0.12, 0.36)
            if (Rh @ surf_normal(c, (sgn * 0.3, 0.12, 0.36)))[2] > 0.2:
                qx, qy = ctx.sp(q)
                out += f'<ellipse cx="{f(qx)}" cy="{f(qy)}" rx="{f(0.08 * s)}" ry="{f(0.035 * s)}" fill="#e0646a" opacity="0.45"/>'
    return out


def stache(ctx, c, hc, Rh, mcl, sx, ux, uy):
    s = ctx.s
    M = np.array(ctx.sp(hc + Rh @ V(mcl[0], mcl[1] - 0.075, mcl[2] + 0.02)))
    pts = [(-0.30, 0.05), (-0.22, -0.05), (-0.08, -0.08), (0.0, -0.05), (0.08, -0.08), (0.22, -0.05), (0.31, 0.06), (0.20, 0.04), (0.08, 0.02), (0.0, 0.035), (-0.08, 0.02), (-0.20, 0.04)]
    poly = [tuple(M + ux * x * sx * s + uy * y * s) for x, y in pts]
    from cz3 import P as _P
    return f'<path d="{_P(poly)}" fill="{getattr(c, "stache_c", c.hair)}" stroke="{INK}" stroke-width="{f(ctx.lw)}" stroke-linejoin="round"/>' + \
        ''.join(taper([tuple(M + ux * (x * sx) * s + uy * (-0.03) * s), tuple(M + ux * (x * sx + 0.02) * s + uy * 0.02 * s)], ctx.lw * 0.5) for x in (-0.18, -0.06, 0.08, 0.2))


def glasses(ctx, c, hc, Rh):
    out = ''
    s = ctx.s; pts2 = []
    for k, (cc, rx, ry) in enumerate(c.eyes):
        nz = (Rh @ surf_normal(c, cc))[2]
        if nz < 0.12:
            continue
        C = hc + Rh @ V(cc[0], cc[1], cc[2] + 0.06)
        x, y = ctx.sp(C); sx = max(0.3, nz) ** 0.75
        R = (rx + 0.02) * s
        out += f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(R * sx)}" ry="{f(R * 0.95)}" fill="#cfe6ef" fill-opacity="0.18" stroke="{INK}" stroke-width="{f(ctx.lw * 1.3)}"/>'
        pts2.append((x, y, R * sx))
    if len(pts2) == 2:
        (x0, y0, r0), (x1, y1, r1) = sorted(pts2)
        out += taper([(x0 + r0 * 0.95, y0 - 0.01 * s), ((x0 + x1) / 2, (y0 + y1) / 2 - 0.03 * s), (x1 - r1 * 0.95, y1 - 0.01 * s)], ctx.lw * 1.2, ends=0)
    return out


PHONE_SCREEN = {}


def phone_svg(ctx, c, W, fd, n, side, screen=None):
    """phone held in the palm: back plate on the palm, screen facing out of the palm side."""
    L = c.hand
    fdir = unit(fd); nn = unit(n - fdir * np.dot(n, fdir)); t = unit(np.cross(nn, fdir))
    C = W + fdir * 0.42 * L + nn * 0.09 * L
    hh, hw = 0.62 * L, 0.33 * L
    corners = [C + fdir * a * hh + t * b * hw for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    pts = [ctx.sp(p) for p in corners]
    out = f'<path d="{P(pts)}" fill="#2b2f3a" stroke="{INK}" stroke-width="{f(ctx.lw * 1.2)}" stroke-linejoin="round"/>'
    if nn[2] > 0.05:
        inner = [C + fdir * a * hh * 0.86 + t * b * hw * 0.80 for a, b in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
        col = PHONE_SCREEN.get('col', '#bfe3f2')
        out += f'<path d="{P([ctx.sp(p) for p in inner])}" fill="{col}"/>'
    return out
