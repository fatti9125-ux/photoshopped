"""5-minute Khichdi story (voiceover 0:00-5:00 = Scenes 1-4 + start of 5) with the rigged Animate characters from Drive.

Cast (Drive "20 Animated Character"): Meera = village lady 2, Maa = dadi, Kamla Devi = village lady, Riya = village girl 2,
Simran = girl young, Shanti = village lady 1, Neelam = Village girls, Vikram = young man, Rohan = young man 2,
Hariprasad = mukhiya. Backgrounds: Drive "20 PNG Background" village set (winter-graded) + the 4K story plates.
Every frame is rendered from the vector rigs (../fla-rigs/fla_rig.py): pose timelines with tweens, lip-sync on the
rig's own mouth set (voiceover), the rig's blink. Camera/fog/steam/flame/wisps/inserts/fades from khichdi-story.

Usage: VO=<vo_0_300.wav> SCR=<scratch> python3 render_5min.py <out.mp4> [--at=t1,t2,..] [--jobs N]
"""
import sys, os, json, math, zlib, types, hashlib, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); SAMPLES = os.path.dirname(HERE)
for p in (os.path.join(SAMPLES, 'khichdi-story'), os.path.join(SAMPLES, 'green-screen-animation', 'tools'), os.path.join(SAMPLES, 'fla-rigs'), HERE):
    sys.path.insert(0, p)
import render_story as RS
from render_story import Story, OW, OH, FPS, smooth
from rig import blink_state

SCR = os.environ['SCR']; VO = os.environ['VO']
FLA = os.path.join(SCR, 'fla'); CACHE = os.path.join(SCR, 'fla_cache5'); os.makedirs(CACHE, exist_ok=True)
STORY_BGS = os.path.join(SCR, 'story', 'bgs'); DRIVE_BGS = os.path.join(SCR, 'drive_bgs')
FONT = os.path.join(SAMPLES, 'khichdi-trio', 'fonts', 'noto-sans-devanagari-devanagari-700-normal.woff2')
TOTAL = 300.0

# ---------------- voiceover turns (aligned, Scene 1 measured exactly) ----------------
TJ = json.load(open(os.path.join(HERE, 'turns_5min.json')))
FIX = {0: (0.0, 14.0), 1: (14.42, 23.83), 2: (24.52, 33.88), 3: (34.47, 55.5)}
for i, (a, b) in FIX.items(): TJ[i]['t0'], TJ[i]['t1'] = a, b
TURNS = {}
for t in TJ:
    if t['who'] != 'Narrator': TURNS.setdefault(t['who'], []).append([t['t0'] + 0.05, t['t1'] - 0.05])

# ---------------- cast ----------------
CAST = {
    'Meera':      dict(rig='village_lady_2', native='right', stand=('Symbol 12', 'Duplicate Items Folder/Symbol 12 copy'),
                       sit=('Symbol 34', 'Duplicate Items Folder/Symbol 34 copy'), cook=('Duplicate Items Folder/Symbol 14 copy', None)),
    'Maa':        dict(rig='dadi', native='left', sit=('Duplicate Items Folder/Symbol 46', 'Duplicate Items Folder/Symbol 46 copy 3'),
                       stand=('Duplicate Items Folder/Symbol 46 copy 2', 'Symbol 46')),
    'Kamla Devi': dict(rig='village_lady', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy 6')),
    'Riya':       dict(rig='village_girl_2', native='left', stand=('Duplicate Items Folder/Symbol 18', 'Duplicate Items Folder/Symbol 18 copy 3')),
    'Simran':     dict(rig='girl_young', native='left', stand=('Symbol 27', 'Duplicate Items Folder/Symbol 27')),
    'Shanti':     dict(rig='village_lady_1', native='right', stand=('Symbol 16', 'Duplicate Items Folder/Symbol 16 copy')),
    'Neelam':     dict(rig='village_girls', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy')),
    'Vikram':     dict(rig='young_man', native='left', stand=('Symbol 67', 'Duplicate Items Folder/Symbol 67 copy 2')),
    'Rohan':      dict(rig='young_man_2', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy 2')),
    'Hariprasad': dict(rig='mukhiya', native='left', chair=('Symbol 41', 'Symbol 40'), stand=('Symbol 18', 'Duplicate Items Folder/Symbol 18 copy')),
}
PX_H = 2000                                                  # rendered pixel height of each character's standing idle pose

VIS = {'REST': 0, 'MBP': 3, 'U': 2, 'O': 2, 'E': 4}
def mouth_key(seq, f):
    v = seq[f]
    if v == 'A':
        k = f
        while k > 0 and seq[k - 1] == 'A': k -= 1
        return 1 if (k // 3) % 2 == 0 else 5
    return VIS.get(v, 0)

# ---------------- metadata per (rig, pose): render scale, canvas, feet anchor ----------------
META = os.path.join(CACHE, 'meta.json')
def used_poses():
    out = set()
    for role, c in CAST.items():
        for k in ('stand', 'sit', 'cook', 'chair'):
            if k in c:
                for p in c[k]:
                    if p: out.add((role, k, p))
    return out

def build_meta():
    from fla_rig import Rig, pose_box, render_pngs
    meta = json.load(open(META)) if os.path.exists(META) else {}
    rigs = {}
    for role, kind, pose in sorted(used_poses()):
        c = CAST[role]; key = f"{c['rig']}|{pose}"
        if key in meta: continue
        if c['rig'] not in rigs: rigs[c['rig']] = Rig(os.path.join(FLA, c['rig']))
        rig = rigs[c['rig']]
        ib = pose_box(rig, c['stand'][0], tmpdir=CACHE); sc = PX_H / (ib[3] - ib[1])
        x0, y0, x1, y1 = pose_box(rig, pose, nsamp=8, tmpdir=CACHE); pad = 40
        size = (int((x1 - x0) * sc + 2 * pad), int((y1 - y0) * sc + 2 * pad)); origin = (pad - x0 * sc, pad - y0 * sc)
        out = os.path.join(CACHE, f'anchor_{hashlib.md5(key.encode()).hexdigest()[:10]}.png')
        render_pngs([(rig.svg(pose, 0, scale=sc, size=size, origin=origin), out)], *size)
        a = np.array(Image.open(out).getchannel('A')) > 128; rows = np.where(a.any(1))[0]; yb = rows.max()
        band = a[int(yb - (yb - rows.min()) * 0.04):yb + 1]; ax = float(np.where(band.any(0))[0].mean())
        meta[key] = dict(scale=sc, size=size, origin=origin, anchor=(ax, float(yb + 1)), frames=rig.info[pose]['frames'], h=float(yb - rows.min()))
        json.dump(meta, open(META, 'w'), indent=1); print('meta', key, flush=True)
if '--worker' not in sys.argv: build_meta()
MET = json.load(open(META))

def state_png(rig, pose, frame, mouth, eye):
    return os.path.join(CACHE, hashlib.md5(f'{rig}|{pose}|{frame}|{mouth}|{eye}'.encode()).hexdigest()[:16] + '.png')

# ---------------- staging helpers ----------------
def A(role, x, floor, height, mode='stand', face=None, **kw):
    return dict(role=role, x=x, floor=floor, height=height, mode=mode, face=face, **kw)

def S(t0, t1, bg, cam0, cam1, actors=(), **kw):
    return dict(t0=t0, t1=t1, bg=bg, cam0=cam0, cam1=cam1, actors=list(actors), **kw)

T = [t['t0'] for t in TJ]; E = [t['t1'] for t in TJ]
WIDE = (1920, 1080, 3840)
TADKA = {'red': (0.1, 3.9), 'gud': 5.2, 'mirch': 6.8, 'ajwain': 9.0, 'haldi': 10.4}
NIGHT = (0.55, 0.6, 0.85)
# Scene 1 window street: Shanti now at the same scale as Neelam (same height, standing just inside the window)
sh_win = A('Shanti', 1000, 2100, 1450, clip_y=1112, shadow=False, z=0)
ne_out = A('Neelam', 2550, 2080, 1450, z=1)
meera_cook = A('Meera', 2500, 2060, 1250, 'cook')
maa_sit = A('Maa', 2350, 1960, 900, 'sit', z=1)
meera_young = A('Meera', 1350, 2010, 880, 'sit', z=2)
KIT = dict(fx=['steam'], steam=[(3170, 1110, 40), (3400, 1110, 40)])
HUT = dict(fx=['flame'], flame=(2650, 1745, 120), grade='flashback')
court = lambda: [A('Meera', 800, 2050, 1340), A('Kamla Devi', 2500, 2040, 1380), A('Riya', 3200, 2060, 1360)]
SHOTS = [
    # ---------- Scene 1: hook ----------
    S(0.0, 7.0, '12_village@winter', WIDE, (2150, 1180, 3200), fx=['fog'], dof=False, title=(0.4, 6.6)),
    S(7.0, 14.2, 'village_chopal@winter', (2200, 1250, 3400), (2950, 1200, 2300), fx=['fog', 'wisps'], wisps=(3300, 1150), dof=False),
    S(14.2, 19.6, 'BG04_Neighbor_Window_Exterior', (1850, 1150, 3400), (1820, 1110, 3150), [sh_win, ne_out], fx=['fog', 'wisps'], wisps=(2350, 1150)),
    S(19.6, 24.3, 'BG04_Neighbor_Window_Exterior', (1060, 860, 1500), (1050, 850, 1380), [sh_win, ne_out], fx=['wisps'], wisps=(2350, 1150)),
    S(24.3, 29.2, 'BG04_Neighbor_Window_Exterior', (2450, 1050, 1900), (2470, 1030, 1750), [sh_win, ne_out], fx=['wisps'], wisps=(2350, 1150)),
    S(29.2, 34.2, 'BG04_Neighbor_Window_Exterior', (1850, 1100, 2900), (1900, 1080, 2700), [sh_win, ne_out], fx=['wisps'], wisps=(2350, 1150)),
    S(34.2, 40.0, 'BG01_Family_Kitchen_Day', WIDE, (2200, 1150, 3100), [meera_cook], **KIT),
    S(40.0, 47.0, 'BG01_Family_Kitchen_Day', (2350, 1450, 2000), (2330, 1430, 1750), [meera_cook], **KIT),
    S(47.0, 55.6, 'BG01_Family_Kitchen_Day', (2450, 1250, 1700), (2520, 1080, 1150), [meera_cook], dark=(47.3, 0.42), shake=(52.2, 52.9, 9), **KIT),
    # ---------- Scene 2: flashback, Maa's village home ----------
    S(55.6, 62.5, 'village_kheat', (1500, 1100, 3300), (2300, 1100, 3300), grade='flashback', dof=False),
    S(62.5, 69.7, 'village_h_int', WIDE, (2000, 1200, 3300), [maa_sit, meera_young], **HUT),
    S(69.7, 80.0, 'village_h_int', (2350, 1400, 1800), (2350, 1380, 1600), [maa_sit, meera_young], **HUT),
    S(80.0, 92.0, 'village_h_int', (2350, 1400, 1800), (2350, 1380, 1700), [maa_sit, meera_young],
      insert=dict(kind='tadka', events=TADKA, w=1250, steam=True), **HUT),
    S(92.0, 101.9, 'village_h_int', (1900, 1450, 2700), (1880, 1420, 2450), [maa_sit, meera_young], **HUT),
    S(101.9, 106.5, 'village_h_int', (1400, 1500, 1500), (1400, 1480, 1400), [maa_sit, meera_young], **HUT),
    S(106.5, 115.7, 'village_h_int', (2380, 1350, 1500), (2380, 1330, 1350), [maa_sit, meera_young], **HUT),
    S(115.7, 121.5, 'village_h_int', (1600, 1450, 2000), (1600, 1450, 1900), [maa_sit, meera_young], insert=dict(kind='dibbi', close=3.0, w=900), **HUT),
    S(121.5, 128.3, 'village_chopal@warm', (1900, 1250, 3000), (2100, 1250, 2600), [A('Meera', 1900, 2000, 1250, face='right')], grade='flashback'),
    # ---------- Scene 3: sasural, pehli rasoi ----------
    S(128.3, 137.0, 'BG02_Family_Courtyard_Day', WIDE, (2000, 1150, 3300), court(), fx=['fog']),
    S(137.0, 141.6, 'BG09_Riya_Heater_Bedroom', (2600, 1300, 2600), (3000, 1450, 1900), [A('Riya', 2550, 2050, 1350)]),
    S(141.6, 146.5, 'BG07_Meera_Bedroom_Day', (2600, 1150, 2600), (2700, 1150, 2000), []),
    S(146.5, 156.8, 'BG02_Family_Courtyard_Day', (2600, 1250, 2400), (2650, 1200, 2150), court()),
    S(156.8, 166.2, 'BG02_Family_Courtyard_Day', (3150, 1150, 1600), (3150, 1130, 1450), court()),
    S(166.2, 172.8, 'BG02_Family_Courtyard_Day', (1700, 1250, 2700), (1750, 1230, 2500), court()),
    S(172.8, 176.9, 'BG01_Family_Kitchen_Day', (2300, 1350, 2600), (2400, 1450, 2100), [meera_cook], **KIT),
    S(176.9, 181.6, 'BG06_Family_Dining_Room', (2000, 1250, 3000), (2050, 1230, 2800),
      [A('Vikram', 1500, 2050, 1400, face='right'), A('Rohan', 2400, 2060, 1380), A('Hariprasad', 3150, 2000, 1050, 'chair')]),
    S(181.6, 187.5, 'BG06_Family_Dining_Room', (1550, 1100, 1600), (1550, 1080, 1450),
      [A('Vikram', 1500, 2050, 1400, face='right'), A('Rohan', 2400, 2060, 1380), A('Hariprasad', 3150, 2000, 1050, 'chair')]),
    S(187.5, 196.8, 'BG06_Family_Dining_Room', (2400, 1200, 2600), (2450, 1180, 2400),
      [A('Kamla Devi', 2300, 2050, 1380), A('Riya', 3000, 2060, 1360), A('Meera', 1300, 2040, 1340)]),
    S(196.8, 204.6, 'BG06_Family_Dining_Room', (3000, 1100, 1600), (3000, 1080, 1450),
      [A('Kamla Devi', 2300, 2050, 1380), A('Riya', 3000, 2060, 1360), A('Meera', 1300, 2040, 1340)]),
    S(204.6, 210.0, 'BG07_Meera_Bedroom_Day', (1700, 1350, 2400), (1650, 1350, 1900), [A('Meera', 1650, 2030, 900, 'sit')]),
    S(210.0, 216.0, 'BG06_Family_Dining_Room', (3100, 1400, 2200), (3150, 1300, 1500), [A('Hariprasad', 3150, 2000, 1050, 'chair')]),
    # ---------- Scene 4: ration split, lock, night ----------
    S(216.0, 223.3, '12_village@winter', (2600, 1300, 3400), (2300, 1250, 2800), fx=['fog'], dof=False),
    S(223.3, 231.0, 'BG02_Family_Courtyard_Day', WIDE, (1950, 1150, 3300),
      [A('Meera', 700, 2050, 1340), A('Kamla Devi', 1750, 2040, 1400, face='right'), A('Riya', 2650, 2060, 1360), A('Simran', 3250, 2060, 1340)], fx=['fog']),
    S(231.0, 240.1, 'BG02_Family_Courtyard_Day', (1750, 1150, 1800), (1750, 1120, 1550),
      [A('Meera', 700, 2050, 1340), A('Kamla Devi', 1750, 2040, 1400, face='right'), A('Riya', 2650, 2060, 1360), A('Simran', 3250, 2060, 1340)]),
    S(240.1, 243.3, 'BG02_Family_Courtyard_Day', (3200, 1150, 1600), (3200, 1130, 1500),
      [A('Kamla Devi', 1750, 2040, 1400, face='right'), A('Riya', 2650, 2060, 1360), A('Simran', 3250, 2060, 1340)]),
    S(243.3, 251.6, 'BG02_Family_Courtyard_Day', (1800, 1100, 1500), (1800, 1080, 1350),
      [A('Meera', 700, 2050, 1340), A('Kamla Devi', 1750, 2040, 1400, face='right'), A('Riya', 2650, 2060, 1360)], shake=(243.4, 243.9, 8)),
    S(251.6, 259.9, 'village_chopal@winter', (2000, 1350, 2700), (2050, 1330, 2450),
      [A('Shanti', 1500, 1990, 1350), A('Neelam', 2500, 2000, 1350)], fx=['fog'], dof=False),
    S(259.9, 265.0, 'village_chopal@winter', (2450, 1200, 1700), (2450, 1180, 1550),
      [A('Shanti', 1500, 1990, 1350), A('Neelam', 2500, 2000, 1350)], fx=['fog']),
    S(265.0, 269.0, 'village_chopal@winter', (2000, 1300, 2800), (2000, 1300, 2700),
      [A('Shanti', 1500, 1990, 1350), A('Neelam', 2500, 2000, 1350)], fx=['fog']),
    S(269.0, 276.0, 'BG08_Meera_Bedroom_Night', (1900, 1250, 3200), (1700, 1350, 2400), [A('Meera', 1500, 2030, 900, 'sit', tint=NIGHT)]),
    S(276.0, 279.8, 'BG12_Hariprasad_Sickroom', (2700, 1300, 2400), (2750, 1250, 1800), [A('Hariprasad', 2700, 2000, 1050, 'chair', tint=NIGHT)], night=0.62),
    S(279.8, 292.0, 'BG08_Meera_Bedroom_Night', (1550, 1450, 1700), (1550, 1400, 1300), [A('Meera', 1500, 2030, 900, 'sit', tint=NIGHT)]),
    # ---------- Scene 5 (start) ----------
    S(292.0, TOTAL, 'BG11_Secret_Backyard_Night', WIDE, (2300, 1250, 3000), [A('Meera', 2300, 2020, 1300, tint=NIGHT)], endcard=(296.0, TOTAL)),
]
FADES = [(0.0, 0.5, 'in'), (55.2, 55.6, 'out'), (55.6, 56.1, 'in'), (127.9, 128.3, 'out'), (128.3, 128.8, 'in'),
         (215.6, 216.0, 'out'), (216.0, 216.5, 'in'), (268.6, 269.0, 'out'), (269.0, 269.5, 'in'), (291.6, 292.0, 'out'), (292.0, 292.5, 'in'),
         (TOTAL - 1.2, TOTAL, 'out')]

cfg = types.ModuleType('k5'); cfg.AUDIO = VO; cfg.T0, cfg.T1 = 0.0, TOTAL; cfg.PARTS = FLA; cfg.BGS = STORY_BGS
cfg.TURNS = TURNS; cfg.SHOTS = SHOTS; cfg.FADES = FADES

def actor_state(story, a, f, t):
    role = a['role']; c = CAST[role]; idle, talk = c[a['mode']]
    pose, pf = idle, None
    for s, e in TURNS.get(role, []):
        if talk and s - 0.15 <= t < e + 0.6:
            n = MET[f"{c['rig']}|{talk}"]['frames']; pose, pf = talk, int((t - (s - 0.15)) * FPS) % n; break
    if pf is None: pf = (f + zlib.crc32(role.encode()) % 50) % MET[f"{c['rig']}|{idle}"]['frames']
    seq = story.mouths.get(role); mouth = mouth_key(seq, f) if seq else 0
    b = blink_state(f, zlib.crc32(role.encode()) % 57); eye = 'closed' if b == 'closed' else ('half' if b in ('lid45', 'lid80') else 'open')
    return c['rig'], pose, pf, mouth, eye

class FiveMin(Story):
    def __init__(self):
        super().__init__(cfg); self.cache = {}

    def shot_at(self, t): return next(s for s in SHOTS if s['t0'] <= t < s['t1'] or s is SHOTS[-1])

    @functools.lru_cache(maxsize=6)
    def bg(self, name):
        base, _, grade = name.partition('@')
        p = os.path.join(DRIVE_BGS, base + '.jpg')
        im = Image.open(p if os.path.exists(p) else os.path.join(STORY_BGS, base + '.webp')).convert('RGB')
        if im.size != (3840, 2160):
            im = im.resize((3840, 2160), Image.LANCZOS)
            if os.path.exists(p): im = im.filter(ImageFilter.UnsharpMask(radius=3, percent=60, threshold=2))
        if grade == 'winter':      # summer plates -> winter morning: cooler, less saturated, hazy
            im = ImageEnhance.Color(im).enhance(0.72); a = np.asarray(im, np.float32)
            a = a * np.array([0.93, 0.98, 1.06]) + 18; yy = np.linspace(1, 0, a.shape[0])[:, None, None]
            a = a * (1 - 0.18 * yy) + 225 * 0.18 * yy; im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        elif grade == 'warm':
            im = ImageEnhance.Color(im).enhance(0.85)
        return im

    def needed_states(self, frames):
        out = set()
        for f in frames:
            t = f / FPS
            for a in self.shot_at(t).get('actors', []): out.add(actor_state(self, a, f, t))
        return sorted(out)

    def draw_actor(self, canvas, a, f, t, x0, y0, Z):
        rig, pose, pf, mouth, eye = actor_state(self, a, f, t)
        m = MET[f'{rig}|{pose}']; c = CAST[a['role']]; idle_key = f"{rig}|{c[a['mode']][0]}"
        path = state_png(rig, pose, pf, mouth, eye)
        if path not in self.cache:
            if len(self.cache) > 40: self.cache.clear()
            im = Image.open(path).convert('RGBA')
            if a.get('tint'):
                arr = np.asarray(im, np.float32); arr[..., :3] *= np.array(a['tint']); im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
            self.cache[path] = im
        im = self.cache[path]; ax, ay = m['anchor']
        mirror = a.get('face') is not None and a['face'] != c['native']
        if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
        k = a['height'] / MET[idle_key]['h']; X, Yf = a['x'], a['floor']
        if a.get('shadow', True):
            sh = Image.new('L', (OW, OH), 0); d = ImageDraw.Draw(sh); sx, sy = (X - x0) * Z, (Yf - y0) * Z; rx = a['height'] * 0.2 * Z
            d.ellipse([sx - rx, sy - rx * 0.16, sx + rx, sy + rx * 0.16], fill=80)
            canvas.paste((40, 25, 12), (0, 0), sh.filter(ImageFilter.GaussianBlur(max(2, 10 * Z))))
        s = k * Z; L = (X - x0) * Z - ax * s; Tt = (Yf - y0) * Z - ay * s; R = L + im.width * s; B = Tt + im.height * s
        ox0, oy0, ox1, oy1 = max(0, math.ceil(L)), max(0, math.ceil(Tt)), min(OW, math.floor(R)), min(OH, math.floor(B))
        if ox1 <= ox0 or oy1 <= oy0: return
        box = ((ox0 - L) / s, (oy0 - Tt) / s, (ox1 - L) / s, (oy1 - Tt) / s)
        spr = im.convert('RGBa').resize((ox1 - ox0, oy1 - oy0), Image.LANCZOS, box=box).convert('RGBA')
        if 'clip_y' in a:
            cut = int(round((a['clip_y'] - y0) * Z)) - oy0
            if cut < spr.height:
                al = np.array(spr.getchannel('A')); al[max(0, cut):] = 0; spr.putalpha(Image.fromarray(al))
        self._paste(canvas, spr, ox0, oy0)

    def frame(self, f):
        t = f / FPS; shot = self.shot_at(t); img = super().frame(f)
        if 'night' in shot:
            img = Image.fromarray((np.asarray(img, np.float32) * np.array([shot['night'], shot['night'] * 1.02, shot['night'] * 1.25])).clip(0, 255).astype(np.uint8))
        if 'shake' in shot and shot['shake'][0] <= t < shot['shake'][1]:
            rng = np.random.default_rng(f); I = shot['shake'][2]; dr = 1 if f % 2 == 0 else -1
            dx, dy = dr * I * rng.uniform(-1, 3), I * rng.uniform(-2, 2); z = 1.03; big = img.resize((int(OW * z), int(OH * z)), Image.BICUBIC)
            ox, oy = int((big.width - OW) / 2 + dx), int((big.height - OH) / 2 + dy); img = big.crop((ox, oy, ox + OW, oy + OH))
        if 'dark' in shot and t >= shot['dark'][0]:
            kk = shot['dark'][1] * smooth((t - shot['dark'][0]) / 1.2)
            yy, xx = np.mgrid[0:OH, 0:OW]; r = np.sqrt(((xx - OW / 2) / (OW * 0.55)) ** 2 + ((yy - OH * 0.42) / (OH * 0.55)) ** 2)
            img = Image.fromarray((np.asarray(img, np.float32) * (1 - kk * np.clip(r * 1.1, 0, 1) ** 1.6)[..., None]).clip(0, 255).astype(np.uint8))
        if 'title' in shot:
            a0, a1 = shot['title']; al = min(1, max(0, (t - a0) / 0.5)) * min(1, max(0, (a1 - t) / 0.5))
            if al > 0: img = text(img, 'ठंड में ग़रीब बहू की सीक्रेट खिचड़ी', 92, 120, al)
        if 'endcard' in shot and t >= shot['endcard'][0]:
            img = text(img, 'कहानी जारी है', 84, 470, min(1, (t - shot['endcard'][0]) / 0.5), (255, 236, 200))
        return img

def text(img, txt, size, y, alpha, color=(255, 214, 90)):
    ft = ImageFont.truetype(FONT, size); lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w = d.textlength(txt, font=ft); x = (OW - w) / 2
    for dx, dy in [(-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)]: d.text((x + dx, y + dy), txt, font=ft, fill=(60, 20, 5, int(255 * alpha)))
    d.text((x, y), txt, font=ft, fill=color + (int(255 * alpha),)); out = img.convert('RGBA'); out.alpha_composite(lay); return out.convert('RGB')

# ---------------- rig-state rendering (parallel workers) ----------------
def render_states(states, jobs):
    todo = [s for s in states if not os.path.exists(state_png(*s))]
    print(len(states), 'states,', len(todo), 'to render', flush=True)
    if not todo: return
    lst = os.path.join(CACHE, 'todo.json'); json.dump(todo, open(lst, 'w'))
    procs = [subprocess.Popen([sys.executable, __file__, '--worker', lst, str(i), str(jobs)]) for i in range(jobs)]
    for p in procs: assert p.wait() == 0

def worker(lst, i, n):
    from fla_rig import Rig, render_pngs
    todo = json.load(open(lst))[i::n]; rigs = {}; by = {}
    def flush():
        for size, jobs in by.items(): render_pngs(jobs, *size)
        by.clear()
    for k, (rig, pose, pf, mouth, eye) in enumerate(todo):
        if rig not in rigs: rigs[rig] = Rig(os.path.join(FLA, rig))
        m = MET[f'{rig}|{pose}']
        by.setdefault(tuple(m['size']), []).append((rigs[rig].svg(pose, pf, mouth=mouth, eye=eye, scale=m['scale'], size=tuple(m['size']), origin=tuple(m['origin'])), state_png(rig, pose, pf, mouth, eye)))
        if sum(len(v) for v in by.values()) >= 40: flush()
    flush()

def encode(st, frames, out):
    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', out], stdin=subprocess.PIPE)
    for f in frames: w.stdin.write(st.frame(f).tobytes())
    w.stdin.close(); w.wait()

def main():
    if sys.argv[1] == '--worker': worker(sys.argv[2], int(sys.argv[3]), int(sys.argv[4])); return
    if sys.argv[1] == '--part':
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; encode(FiveMin(), range(a, b), out); return
    out = sys.argv[1]; args = sys.argv[2:]
    at = next((x.split('=')[1] for x in args if x.startswith('--at=')), None)
    jobs = int(args[args.index('--jobs') + 1]) if '--jobs' in args else 3
    st = FiveMin(); frames = [int(round(float(s) * FPS)) for s in at.split(',')] if at else list(range(st.n))
    render_states(st.needed_states(frames), jobs)
    if at:
        for s, f in zip(at.split(','), frames): st.frame(f).save(f'{out}_{float(s):05.1f}.png')
        return
    cuts = np.linspace(0, st.n, jobs + 1).astype(int); parts = [f'{out}.part{i}.mp4' for i in range(jobs)]
    procs = [subprocess.Popen([sys.executable, __file__, '--part', str(cuts[i]), str(cuts[i + 1]), parts[i]]) for i in range(jobs)]
    for p in procs: assert p.wait() == 0
    with open(out + '.list', 'w') as fh: fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', out + '.list', '-i', VO, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    for p in parts + [out + '.list']: os.remove(p)
    print('done', out)

if __name__ == '__main__':
    main()
