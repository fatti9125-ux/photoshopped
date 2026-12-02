"""The complete Khichdi story (13:08 voiceover, 10 scenes, 78 turns) with the rigged Animate characters from Drive.

The rules this renderer enforces (from user feedback on the 5-minute cut):
- The camera follows the voice. Speaker turns come from align_full.py (voice-model alignment, not word counts). Every
  dialogue shot is framed on whoever is talking, and only that character lip-syncs and gestures.
- No face is ever cut by the frame edge. A camera solver frames each shot from the characters' head boxes (measured
  from the rig renders). It shifts or widens the frame until every head is either fully in or fully out, over the
  whole camera move. `--check` audits every shot.
- The visuals keep changing: every scene has several sets, and long turns are split into different framings
  (medium, close, two-shot, wide). Inserts that would take the speaker off screen are shown picture-in-picture.
- Meera's maika is a different village: the Drive village plates in a warm flashback grade. Her mother's hut has no
  heater and no gas, only a mud chulha burning in the middle of the room, with Maa and young Meera seated on either
  side.

Usage: VO=<full voiceover> SCR=<scratch> python3 render_full.py <out.mp4> [--at=t1,t2,..] [--jobs N] [--check] [--plan]
"""
import sys, os, json, math, zlib, types, hashlib, subprocess, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__)); SAMPLES = os.path.dirname(HERE)
for p in (os.path.join(SAMPLES, 'khichdi-story'), os.path.join(SAMPLES, 'green-screen-animation', 'tools'), os.path.join(SAMPLES, 'fla-rigs')):
    sys.path.insert(0, p)
import render_story as RS, props
from render_story import Story, OW, OH, FPS, smooth
from rig import blink_state

SCR = os.environ['SCR']; VO = os.environ['VO']
FLA = os.path.join(SCR, 'fla'); CACHE = os.path.join(SCR, 'fla_cache5'); os.makedirs(CACHE, exist_ok=True)
STORY_BGS = os.path.join(SCR, 'story', 'bgs'); DRIVE_BGS = os.path.join(SCR, 'drive_bgs'); BITMAPS = os.path.join(SCR, 'fla_bitmaps')
FONT = os.path.join(SAMPLES, 'khichdi-trio', 'fonts', 'noto-sans-devanagari-devanagari-700-normal.woff2')

TJ = json.load(open(os.path.join(HERE, 'turns_full.json')))
TOTAL = round(TJ[-1]['t1'] + 0.4, 2)
TURNS = {}
for t in TJ:
    if t['who'] != 'Narrator': TURNS.setdefault(t['who'], []).append([t['t0'] + 0.03, t['t1'] - 0.03])

# ---------------- cast: (idle pose, talking pose) per mode ----------------
CAST = {
    'Meera':      dict(rig='village_lady_2', native='right', stand=('Symbol 12', 'Duplicate Items Folder/Symbol 12 copy'),
                       sit=('Symbol 34', 'Duplicate Items Folder/Symbol 34 copy'), cook=('Duplicate Items Folder/Symbol 14 copy', None)),
    'Maa':        dict(rig='dadi', native='left', sit=('Duplicate Items Folder/Symbol 46', 'Duplicate Items Folder/Symbol 46 copy 3')),
    'Kamla Devi': dict(rig='village_lady', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy 6')),
    'Riya':       dict(rig='village_girl_2', native='left', stand=('Duplicate Items Folder/Symbol 18', 'Duplicate Items Folder/Symbol 18 copy 3')),
    'Simran':     dict(rig='girl_young', native='left', stand=('Symbol 27', 'Duplicate Items Folder/Symbol 27')),
    'Shanti':     dict(rig='village_lady_1', native='right', stand=('Symbol 16', 'Duplicate Items Folder/Symbol 16 copy')),
    'Neelam':     dict(rig='village_girls', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy')),
    'Vikram':     dict(rig='young_man', native='left', stand=('Symbol 67', 'Duplicate Items Folder/Symbol 67 copy 2')),
    'Rohan':      dict(rig='young_man_2', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy 2')),
    'Hariprasad': dict(rig='mukhiya', native='left', chair=('Symbol 41', 'Symbol 40')),
}
PX_H = 2000

VIS = {'REST': 0, 'MBP': 3, 'U': 2, 'O': 2, 'E': 4}
def mouth_key(seq, f):
    v = seq[f]
    if v == 'A':
        k = f
        while k > 0 and seq[k - 1] == 'A': k -= 1
        return 1 if (k // 3) % 2 == 0 else 5
    return VIS.get(v, 0)

# ---------------- per-pose metadata: render scale, canvas, feet anchor, head box ----------------
META = os.path.join(CACHE, 'meta.json')
# the chair back rises above Hariprasad's turban, so his head box is set by hand (pose-image pixels)
HEAD_PX = {'mukhiya|Symbol 41': (395, 40, 615, 310), 'mukhiya|Symbol 40': (395, 40, 640, 330)}
def build_meta():
    from fla_rig import Rig, pose_box, render_pngs
    meta = json.load(open(META)) if os.path.exists(META) else {}
    rigs = {}; changed = False
    for role, c in CAST.items():
        stand_idle = (c.get('stand') or c.get('sit') or c.get('chair'))[0]
        for kind in ('stand', 'sit', 'cook', 'chair'):
            for pose in c.get(kind, ()):
                if not pose: continue
                key = f"{c['rig']}|{pose}"; out = os.path.join(CACHE, f'anchor_{hashlib.md5(key.encode()).hexdigest()[:10]}.png')
                if key not in meta:
                    if c['rig'] not in rigs: rigs[c['rig']] = Rig(os.path.join(FLA, c['rig']))
                    rig = rigs[c['rig']]
                    ib = pose_box(rig, stand_idle, tmpdir=CACHE); sc = PX_H / (ib[3] - ib[1])
                    x0, y0, x1, y1 = pose_box(rig, pose, nsamp=8, tmpdir=CACHE); pad = 40
                    size = (int((x1 - x0) * sc + 2 * pad), int((y1 - y0) * sc + 2 * pad)); origin = (pad - x0 * sc, pad - y0 * sc)
                    render_pngs([(rig.svg(pose, 0, scale=sc, size=size, origin=origin), out)], *size)
                    a = np.array(Image.open(out).getchannel('A')) > 128; rows = np.where(a.any(1))[0]; yb = rows.max()
                    band = a[int(yb - (yb - rows.min()) * 0.04):yb + 1]; ax = float(np.where(band.any(0))[0].mean())
                    meta[key] = dict(scale=sc, size=size, origin=origin, anchor=(ax, float(yb + 1)), frames=rig.info[pose]['frames'], h=float(yb - rows.min()))
                    changed = True
                if meta[key].get('head_v') != 2 or key in HEAD_PX:
                    m = meta[key]; a = np.array(Image.open(out).getchannel('A')) > 128; rows = np.where(a.any(1))[0]
                    top = rows.min(); hh = 0.17 * PX_H                      # the head is the top ~17% of a standing figure
                    band = a[top:int(top + hh)]; cols = np.where(band.any(0))[0]
                    # a raised hand can widen the band: keep the column run around the topmost pixel
                    topcol = float(np.where(a[top])[0].mean()); run = cols[np.abs(cols - topcol) < 0.16 * PX_H]
                    ax, ay = m['anchor']
                    m['head'] = [float(run.min() - ax), float(top - ay), float(run.max() - ax), float(top + hh - ay)]
                    if key in HEAD_PX: hx0, hy0, hx1, hy1 = HEAD_PX[key]; m['head'] = [hx0 - ax, hy0 - ay, hx1 - ax, hy1 - ay]
                    cols_all = np.where(a.any(0))[0]; m['body'] = [float(cols_all.min() - ax), float(top - ay), float(cols_all.max() - ax), 0.0]
                    m['head_v'] = 2; changed = True
    if changed: json.dump(meta, open(META, 'w'), indent=1)
if '--worker' not in sys.argv and '--part' not in sys.argv: build_meta()
MET = json.load(open(META))

def state_png(rig, pose, frame, mouth, eye):
    return os.path.join(CACHE, hashlib.md5(f'{rig}|{pose}|{frame}|{mouth}|{eye}'.encode()).hexdigest()[:16] + '.png')

# ---------------- staging ----------------
NIGHT = (0.55, 0.6, 0.85); FIRE = (0.78, 0.66, 0.62)
def A(role, x, floor, height, mode='stand', face=None, **kw):
    return dict(role=role, x=x, floor=floor, height=height, mode=mode, face=face, **kw)

def facing(a): return a['face'] or CAST[a['role']]['native']

def boxes(a):
    """world-space head box and body box of an actor"""
    c = CAST[a['role']]; idle, talk = c[a['mode']]; k = a['height'] / MET[f"{c['rig']}|{idle}"]['h']
    hb = None; bb = None
    for p in (idle, talk):
        if not p: continue
        m = MET[f"{c['rig']}|{p}"]; h = list(m['head']); b = list(m['body'])
        hb = h if hb is None else [min(hb[0], h[0]), min(hb[1], h[1]), max(hb[2], h[2]), max(hb[3], h[3])]
        bb = b if bb is None else [min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), 0.0]
    if facing(a) != c['native']: hb = [-hb[2], hb[1], -hb[0], hb[3]]; bb = [-bb[2], bb[1], -bb[0], 0.0]
    X, Y = a['x'], a['floor']
    head = [X + hb[0] * k, Y + hb[1] * k, X + hb[2] * k, Y + hb[3] * k]
    if 'clip_y' in a: pass
    body = [X + bb[0] * k, Y + bb[1] * k, X + bb[2] * k, Y]
    return head, body

# sets: background + blocking (+ effects).  Positions are in the 3840x2160 plate.
def chulha(x, y, w): return dict(role='_chulha', x=x, floor=y, w=w, z=y - 1)
SETS = {
    'lane':          dict(bg='BG03_Winter_Mohalla_Lane', fx=['fog'], dof=False),
    'lane_pair':     dict(bg='BG03_Winter_Mohalla_Lane', fx=['fog'], actors=[A('Shanti', 1500, 2050, 1350), A('Neelam', 2350, 2060, 1350)]),
    'chopal':        dict(bg='village_chopal@winter', fx=['fog', 'wisps'], wisps=(3300, 1150), dof=False),
    'chopal_pair':   dict(bg='village_chopal@winter', fx=['fog'], actors=[A('Shanti', 1500, 1990, 1350), A('Neelam', 2500, 2000, 1350)], dof=False),
    'window':        dict(bg='BG04_Neighbor_Window_Exterior', fx=['wisps'], wisps=(2350, 1150),
                          actors=[A('Shanti', 1000, 2100, 1450, clip_y=1112, shadow=False, z=0), A('Neelam', 2550, 2080, 1450, z=1)]),
    'window_smoke':  dict(bg='BG04_Neighbor_Window_Exterior', smoke=[(3500, 900, 120)],
                          actors=[A('Shanti', 1000, 2100, 1450, clip_y=1112, shadow=False, z=0), A('Neelam', 2550, 2080, 1450, z=1)]),
    'kitchen':       dict(bg='BG01_Family_Kitchen_Day', fx=['steam'], steam=[(3170, 1110, 40), (3400, 1110, 40)], actors=[A('Meera', 2500, 2060, 1250, 'cook')]),
    # ---- maika (flashback): Drive village plates, warm grade ----
    'maika_village': dict(bg='12_village@warm', grade='flashback', dof=False),
    'maika_road':    dict(bg='12_village@warm', grade='flashback', actors=[A('Meera', 1750, 2010, 1150, face='left')]),
    'maika_fields':  dict(bg='village_kheat@warm', grade='flashback', dof=False),
    'maika_hut':     dict(bg='village_h_int@warm', grade='flashback', glow=(1900, 1700, 1500),
                          actors=[chulha(1900, 1950, 640), A('Maa', 2640, 2030, 900, 'sit'), A('Meera', 1170, 2050, 860, 'sit')]),
    'maika_hut_empty': dict(bg='village_h_int@warm', grade='flashback', glow=(1900, 1700, 1500), actors=[chulha(1900, 1950, 640)]),
    # ---- sasural ----
    'court3':        dict(bg='BG02_Family_Courtyard_Day', fx=['fog'],
                          actors=[A('Meera', 850, 2050, 1340), A('Kamla Devi', 2350, 2040, 1380, face='right'), A('Riya', 3100, 2060, 1360)]),
    'riya_room':     dict(bg='BG09_Riya_Heater_Bedroom', actors=[A('Riya', 2550, 2050, 1350)]),
    'meera_room':    dict(bg='BG07_Meera_Bedroom_Day', actors=[A('Meera', 1650, 2030, 900, 'sit')]),
    'dining_men':    dict(bg='BG06_Family_Dining_Room', actors=[A('Vikram', 1150, 2050, 1400, face='right'), A('Rohan', 2050, 2060, 1380),
                                                              A('Hariprasad', 3250, 2000, 1050, 'chair')]),
    'dining_women':  dict(bg='BG06_Family_Dining_Room', actors=[A('Meera', 900, 2040, 1340), A('Kamla Devi', 2250, 2050, 1380), A('Riya', 3050, 2060, 1360)]),
    'dining_hari':   dict(bg='BG06_Family_Dining_Room', glow=(3150, 1500, 900), actors=[A('Hariprasad', 3150, 2000, 1050, 'chair')]),
    'court_ration':  dict(bg='BG02_Family_Courtyard_Day', fx=['fog'],
                          actors=[A('Meera', 650, 2050, 1340), A('Kamla Devi', 1650, 2040, 1400, face='right'), A('Riya', 2550, 2060, 1360), A('Simran', 3250, 2060, 1340)]),
    'corridor':      dict(bg='BG10_Locked_Kitchen_Corridor_Night'),
    'corridor_pair': dict(bg='BG10_Locked_Kitchen_Corridor_Night', actors=[A('Riya', 1100, 2060, 1360, face='right', tint=NIGHT), A('Kamla Devi', 1950, 2050, 1380, tint=NIGHT)]),
    'room_night':    dict(bg='BG08_Meera_Bedroom_Night', actors=[A('Meera', 1500, 2030, 900, 'sit', tint=NIGHT)]),
    'sick':          dict(bg='BG12_Hariprasad_Sickroom', night=0.62, actors=[A('Hariprasad', 2700, 2000, 1050, 'chair', tint=NIGHT)]),
    'sick_day':      dict(bg='BG12_Hariprasad_Sickroom', actors=[A('Hariprasad', 2700, 2000, 1050, 'chair')]),
    'backyard':      dict(bg='BG11_Secret_Backyard_Night', glow=(2350, 1800, 1100), actors=[A('Meera', 2100, 2040, 1200, 'cook', tint=FIRE)]),
    'backyard_conf': dict(bg='BG11_Secret_Backyard_Night', glow=(1650, 1800, 1100),
                          actors=[A('Meera', 1400, 2040, 1200, 'cook', tint=FIRE), A('Kamla Devi', 2550, 2050, 1380, tint=NIGHT), A('Riya', 3300, 2060, 1360, tint=NIGHT)]),
    'riya_night':    dict(bg='BG09_Riya_Heater_Bedroom', night=0.6, actors=[A('Riya', 2550, 2050, 1350, tint=NIGHT)]),
    'thela_empty':   dict(bg='BG15_Khichdi_Thela_Morning', fx=['fog'], actors=[A('Rohan', 1750, 1960, 1350)]),
    'dining6':       dict(bg='BG06_Family_Dining_Room', actors=[A('Vikram', 650, 2050, 1400, face='right'), A('Riya', 1350, 2060, 1360, face='right'),
                                                          A('Kamla Devi', 2100, 2050, 1380), A('Rohan', 2850, 2060, 1380), A('Simran', 3450, 2060, 1340)]),
    'riya_phone':    dict(bg='BG09_Riya_Heater_Bedroom', actors=[A('Riya', 2300, 2050, 1350), A('Kamla Devi', 1450, 2040, 1380, face='right')]),
    'room_theft':    dict(bg='BG08_Meera_Bedroom_Night', actors=[A('Meera', 1100, 2030, 900, 'sit', tint=NIGHT), A('Riya', 2400, 2060, 1360, tint=NIGHT)]),
    'kitchen_night': dict(bg='BG13_Family_Kitchen_Night', smoke=[(3330, 1480, 90)], actors=[A('Riya', 2700, 2060, 1360)]),
    'dining_taste':  dict(bg='BG06_Family_Dining_Room', actors=[A('Vikram', 1000, 2050, 1400, face='right'), A('Kamla Devi', 1900, 2050, 1380),
                                                              A('Riya', 2750, 2060, 1360), A('Hariprasad', 3400, 2000, 1050, 'chair')]),
    'court_simran':  dict(bg='BG02_Family_Courtyard_Day', actors=[A('Kamla Devi', 1150, 2040, 1380, face='right'), A('Riya', 1850, 2060, 1360, face='right'),
                                                               A('Simran', 2750, 2060, 1340), A('Meera', 3450, 2050, 1340, face='left')]),
    'mela':          dict(bg='BG14_Winter_Food_Mela', fx=['fog'], actors=[A('Riya', 900, 2050, 1350, face='right'), A('Shanti', 2700, 2060, 1350, face='left'),
                                                                        A('Neelam', 3300, 2060, 1350)]),
    'mela_meera':    dict(bg='BG14_Winter_Food_Mela', glow=(2050, 1850, 900), fx=['steam'], steam=[(2250, 1500, 50)],
                          actors=[A('Meera', 1950, 2040, 1180, 'cook'), A('Shanti', 2950, 2060, 1350, face='left'), A('Neelam', 3500, 2060, 1350)]),
    'mela_kamla':    dict(bg='BG14_Winter_Food_Mela', fx=['fog'], actors=[A('Kamla Devi', 1300, 2050, 1380, face='right'), A('Riya', 650, 2060, 1360, face='right')]),
    'court_kr':      dict(bg='BG02_Family_Courtyard_Day', actors=[A('Kamla Devi', 1700, 2040, 1380, face='right'), A('Riya', 2550, 2060, 1360)]),
    'room_apology':  dict(bg='BG08_Meera_Bedroom_Night', actors=[A('Meera', 1300, 2030, 900, 'sit', tint=NIGHT), A('Kamla Devi', 2350, 2050, 1380, tint=NIGHT)]),
    'family':        dict(bg='BG02_Family_Courtyard_Day', actors=[A('Hariprasad', 520, 2000, 1050, 'chair', face='right'), A('Kamla Devi', 1300, 2040, 1380, face='right'),
                                                          A('Meera', 1980, 2050, 1340, face='left'), A('Rohan', 2620, 2060, 1380), A('Riya', 3170, 2060, 1360),
                                                          A('Simran', 3660, 2060, 1340)]),
    'thela':         dict(bg='BG15_Khichdi_Thela_Morning', props=[dict(kind='kadhai_static', x=770, y=1250, w=430, steam=True, shadow=False)],
                          actors=[A('Meera', 1560, 1980, 1350, face='left'), A('Rohan', 2250, 1990, 1380), A('Riya', 2850, 2000, 1360), A('Shanti', 3450, 2010, 1350, face='left')]),
}

# ---------------- camera solver ----------------
VIEW = {'cu': (3.0, 0.40), 'mcu': (4.3, 0.33), 'ms': (6.4, 0.27)}       # view height in head heights, head centre height in view
M_EDGE = 0.05

def view_rect(cam):
    cx, cy, w = cam; w = min(w, 3840.0); h = w * 9 / 16
    x0 = min(max(0.0, cx - w / 2), 3840 - w); y0 = min(max(0.0, cy - h / 2), 2160 - h)
    return (x0, y0, x0 + w, y0 + h)

def lerp_cam(c0, c1, u): return tuple(a + (b - a) * u for a, b in zip(c0, c1))

def cut_heads(cam, actors):
    """actors whose head is partly inside the view"""
    x0, y0, x1, y1 = view_rect(cam); bad = []
    for a in actors:
        if a['role'] == '_chulha': continue
        h, _ = boxes(a)
        inside = h[0] >= x0 and h[2] <= x1 and h[1] >= y0 and h[3] <= y1
        outside = h[2] <= x0 or h[0] >= x1 or h[3] <= y0 or h[1] >= y1
        if not (inside or outside): bad.append(a['role'])
    return bad

def heads_in(cam, actors, margin):
    x0, y0, x1, y1 = view_rect(cam); mx = (x1 - x0) * margin
    for a in actors:
        h, _ = boxes(a)
        if h[0] < x0 + mx or h[2] > x1 - mx or h[1] < y0 + mx * 0.5 or h[3] > y1: return False
    return True

def solve(shot):
    """camera (cx, cy, w) at start and end of the shot; every head fully in or fully out for the whole move"""
    actors = [a for a in shot['actors'] if a['role'] != '_chulha']
    focus = [a for a in actors if a['role'] in shot['focus']] or actors
    kind = shot['type']
    if kind == 'wide' or not focus:
        w = shot.get('w', 3840); cam0 = (shot.get('cx', 1920), shot.get('cy', 1080), w)
    else:
        hbs = [boxes(a)[0] for a in focus]; hh = max(b[3] - b[1] for b in hbs)
        U = [min(b[0] for b in hbs), min(b[1] for b in hbs), max(b[2] for b in hbs), max(b[3] for b in hbs)]
        if kind in VIEW:
            nh, hy = VIEW[kind]; vh = hh * nh; w = vh * 16 / 9
            cx = (U[0] + U[2]) / 2 + (0.10 * w if facing(focus[0]) == 'right' else -0.10 * w) * (len(focus) == 1)
            cy = (U[1] + U[3]) / 2 + vh * (0.5 - hy)
        else:                                                            # two-shot / group: all focus heads + upper bodies
            w = max(hh * 6.2 * 16 / 9, (U[2] - U[0]) * 1.45); vh = w * 9 / 16
            cx = (U[0] + U[2]) / 2; cy = U[1] + vh * (0.5 - 0.17)
        cam0 = (cx, cy, min(w, 3840))
    # fix partial heads: shift sideways (include or exclude), else widen
    for _ in range(40):
        bad = cut_heads(cam0, actors)
        if not bad and (kind == 'wide' or heads_in(cam0, focus, 0.02)): break
        x0, y0, x1, y1 = view_rect(cam0); opts = []
        for a in actors:
            if a['role'] not in bad: continue
            h, _ = boxes(a); m = (x1 - x0) * M_EDGE
            opts += [h[0] - m - x0, h[2] + m - x1, h[2] + 4 - x0, h[0] - 4 - x1]
            if h[1] < y0: cam0 = (cam0[0], cam0[1] - (y0 - h[1]) - m * 0.5, cam0[2])
        good = [d for d in opts if not cut_heads((cam0[0] + d, cam0[1], cam0[2]), actors) and (kind == 'wide' or heads_in((cam0[0] + d, cam0[1], cam0[2]), focus, 0.02))]
        if good: cam0 = (cam0[0] + min(good, key=abs), cam0[1], cam0[2]); continue
        if cam0[2] >= 3840: break
        cam0 = (cam0[0], cam0[1] - cam0[2] * 0.02, min(3840, cam0[2] * 1.08))
    # camera move: gentle push (or the given move), kept only if the whole move stays clean
    mv = shot.get('move', 'push'); w0 = cam0[2]
    cands = {'push': [0.90, 0.94, 0.97], 'pull': [1.08, 1.04], 'static': [1.0]}.get(mv, [0.94])
    if mv in ('panL', 'panR'):
        s = -1 if mv == 'panL' else 1; cands1 = [(cam0[0] + s * w0 * f, cam0[1], w0) for f in (0.08, 0.05, 0.03)]
    else:
        fx, fy = (cam0[0], cam0[1])
        if kind != 'wide' and focus:                                   # push towards the focus faces
            hbs = [boxes(a)[0] for a in focus]; fx = sum((b[0] + b[2]) / 2 for b in hbs) / len(hbs); fy = min(b[1] for b in hbs) + 0.15 * w0 * 9 / 16
        cands1 = [(cam0[0] + (fx - cam0[0]) * (1 - z), cam0[1] + (fy - cam0[1]) * (1 - z), min(3840, w0 * z)) for z in cands]
    if 'cam1' in shot: cands1 = [shot['cam1']] + cands1
    cam1 = cam0
    for c1 in cands1:
        if all(not cut_heads(lerp_cam(cam0, c1, u), actors) for u in np.linspace(0, 1, 13)) and (kind == 'wide' or heads_in(c1, focus, 0.0)):
            cam1 = c1; break
    return cam0, cam1

# ---------------- shot plan ----------------
def S(set_, type_='wide', focus=(), w=1.0, **kw): return dict(set=set_, type=type_, focus=list(focus) if not isinstance(focus, str) else [focus], wt=w, **kw)

def talk(set_, pattern=None, **kw):
    """dialogue turn: framings on the speaker, cycled for long turns"""
    return dict(talk=set_, pattern=pattern, kw=kw)

def P(i, *beats): return (i, beats)
TADKA = {'red': (0.1, 3.9), 'gud': 5.2, 'mirch': 6.8, 'ajwain': 9.0, 'haldi': 10.4}

PLAN = [
    # ===== Scene 1: hook =====
    P(0, S('lane', w=1.2, title=True), S('chopal', 'wide', w=1.0, w_=3200), S('window', 'two', ['Shanti', 'Neelam'], w=1.0)),
    P(1, talk('window', ['mcu', 'ms'])),
    P(2, talk('window', ['ms', 'two', 'mcu'], listener='Shanti')),
    P(3, S('kitchen', 'wide', w=1.0), S('kitchen', 'ms', 'Meera', w=1.0), S('kitchen', 'mcu', 'Meera', w=0.9, pip=dict(kind='tadka', side='left')),
         S('kitchen', 'wide', w=0.8, move='pull'), S('kitchen', 'cu', 'Meera', w=1.1, dark=True, shake=0.55)),
    # ===== Scene 2: flashback, Meera's maika =====
    P(4, S('maika_village', 'wide', w=1.1, move='panR'), S('maika_fields', 'wide', w=0.7, move='panL'), S('maika_hut_empty', 'wide', w=0.9),
         S('maika_hut_empty', 'ms', w=0.9, cx=1900, cy=1600, w_=1700)),
    P(5, talk('maika_hut', ['two', 'ms', 'mcu*', 'two', 'ms', 'cu'], listener='Meera', pip=dict(kind='tadka', side='left', star=True))),
    P(6, talk('maika_hut', ['ms', 'two'], listener='Maa')),
    P(7, talk('maika_hut', ['mcu', 'two', 'cu'], listener='Meera')),
    P(8, S('maika_hut', 'two', ['Maa', 'Meera'], w=0.6, pip=dict(kind='dibbi', side='right', close=3.0)), S('maika_road', 'wide', w=0.7, move='push'),
         S('maika_road', 'ms', 'Meera', w=0.7)),
    # ===== Scene 3: sasural, pehli rasoi =====
    P(9, S('court3', 'wide', w=1.0), S('court3', 'two', ['Kamla Devi', 'Riya'], w=1.0), S('riya_room', 'ms', 'Riya', w=0.9), S('meera_room', 'ms', 'Meera', w=1.0)),
    P(10, talk('court3', ['ms', 'two'], listener='Riya')),
    P(11, talk('court3', ['ms', 'mcu'])),
    P(12, talk('court3', ['two', 'mcu'], listener='Riya')),
    P(13, S('kitchen', 'wide', w=0.8), S('kitchen', 'mcu', 'Meera', w=1.0, pip=dict(kind='tadka', side='left'))),
    P(14, S('dining_men', 'wide', w=0.5), talk('dining_men', ['ms'])),
    P(15, talk('dining_men', ['two'], listener='Vikram')),
    P(16, talk('dining_men', ['mcu', 'ms'])),
    P(17, talk('dining_women', ['ms', 'two', 'mcu'], listener='Meera')),
    P(18, talk('dining_women', ['ms', 'mcu'])),
    P(19, S('meera_room', 'ms', 'Meera', w=0.8, pip=dict(kind='dibbi', side='right', close=2.0)), S('dining_hari', 'ms', 'Hariprasad', w=1.0),
          S('dining_hari', 'cu', 'Hariprasad', w=1.0)),
    # ===== Scene 4: ration split, lock =====
    P(20, S('lane', 'wide', w=0.8, move='panR', w_=3300), S('court_ration', 'ms', 'Kamla Devi', w=0.8)),
    P(21, talk('court_ration', ['wide', 'ms', 'two', 'mcu'], listener='Riya')),
    P(22, talk('court_ration', ['mcu'])),
    P(23, talk('court_ration', ['mcu', 'ms'], shake=0.5)),
    P(24, talk('chopal_pair', ['two', 'ms'], listener='Neelam')),
    P(25, talk('chopal_pair', ['ms', 'two'], listener='Shanti')),
    P(26, S('corridor', 'wide', w=0.8, cx=2900, cy=1150, w_=2300), S('room_night', 'ms', 'Meera', w=1.0)),
    P(27, talk('sick', ['ms'], shake=0.25)),
    P(28, talk('room_night', ['ms', 'mcu', 'cu'])),
    # ===== Scene 5: midnight khichdi =====
    P(29, S('corridor', 'wide', w=0.8, move='panL'), S('room_night', 'mcu', 'Meera', w=0.8, pip=dict(kind='dibbi', side='right', lid=0.0)),
          S('backyard', 'wide', w=1.2)),
    P(30, talk('backyard', ['ms', 'mcu'])),
    P(31, talk('riya_night', ['ms', 'mcu'])),
    P(32, talk('corridor_pair', ['two'], listener='Riya')),
    P(33, talk('corridor_pair', ['ms', 'two'], listener='Kamla Devi')),
    P(34, talk('backyard_conf', ['ms', 'two'], listener='Meera')),
    P(35, talk('backyard_conf', ['ms', 'mcu', 'two'], listener='Kamla Devi')),
    P(36, talk('sick', ['ms', 'mcu'])),
    P(37, talk('backyard_conf', ['mcu', 'two'], listener='Meera', shake=0.4)),
    P(38, S('backyard', 'mcu', 'Meera', w=1.0), S('backyard', 'ms', 'Meera', w=1.0, pip=dict(kind='dibbi', side='right', lid=1.0))),
    # ===== Scene 6: crisis =====
    P(39, S('lane', 'wide', w=0.7), S('thela_empty', 'wide', w=1.2), S('thela_empty', 'ms', 'Rohan', w=1.2), S('riya_room', 'ms', 'Riya', w=1.6),
          S('sick_day', 'ms', 'Hariprasad', w=1.6), S('sick_day', 'mcu', 'Hariprasad', w=1.0)),
    P(40, S('dining6', 'wide', w=0.4), talk('dining6', ['ms'])),
    P(41, talk('dining6', ['ms', 'mcu'])),
    P(42, talk('dining6', ['mcu'])),
    P(43, talk('dining6', ['ms', 'mcu'])),
    P(44, talk('dining6', ['mcu', 'ms'])),
    P(45, talk('dining6', ['two', 'mcu'], listener='Simran', shake=0.4)),
    P(46, talk('riya_phone', ['ms', 'two'], listener='Kamla Devi')),
    P(47, S('lane', 'wide', w=1.0, move='panL'), S('riya_phone', 'two', ['Riya', 'Kamla Devi'], w=0.8), S('sick_day', 'mcu', 'Hariprasad', w=1.0, shake=0.15),
          S('corridor', 'wide', w=0.9, cx=2900, cy=1150, w_=2300), S('room_night', 'mcu', 'Meera', w=1.0)),
    # ===== Scene 7: Riya steals the dibbi =====
    P(48, S('room_theft', 'wide', w=1.0), S('room_theft', 'ms', 'Riya', w=1.0, pip=dict(kind='dibbi', side='left', lid=1.0))),
    P(49, talk('kitchen_night', ['ms', 'mcu'])),
    P(50, S('kitchen_night', 'wide', w=1.0), S('kitchen_night', 'ms', 'Riya', w=1.0), S('kitchen_night', 'wide', w=1.0, move='pull', fx_smoke=2.5)),
    P(51, talk('dining_taste', ['ms', 'two'], listener='Riya')),
    P(52, talk('dining_taste', ['mcu'])),
    P(53, talk('window_smoke', ['mcu', 'two'], listener='Neelam')),
    P(54, talk('window_smoke', ['ms', 'mcu'])),
    P(55, S('court_simran', 'wide', w=1.0)),
    P(56, talk('court_simran', ['ms', 'two', 'mcu', 'ms', 'two', 'cu'], listener='Kamla Devi')),
    # ===== Scene 8: winter mela =====
    P(57, S('mela', 'wide', w=1.0, move='panR'), S('mela', 'two', ['Shanti', 'Neelam'], w=0.8), S('court_kr', 'two', ['Kamla Devi', 'Riya'], w=1.0)),
    P(58, talk('court_kr', ['ms'])),
    P(59, talk('court_kr', ['ms'])),
    P(60, S('mela', 'ms', 'Riya', w=1.2), S('mela_meera', 'wide', w=1.0), S('mela_meera', 'ms', 'Meera', w=1.0)),
    P(61, talk('mela_meera', ['ms', 'two'], listener='Meera')),
    P(62, talk('mela_meera', ['ms', 'mcu'])),
    P(63, S('mela_meera', 'wide', w=1.0), S('mela_meera', 'two', ['Meera', 'Shanti'], w=1.0, pip=dict(kind='thali', side='left')),
          S('mela_meera', 'mcu', 'Meera', w=1.0)),
    P(64, talk('mela_meera', ['mcu'])),
    P(65, talk('mela_meera', ['ms', 'two'], listener='Meera')),
    P(66, S('mela_kamla', 'ms', 'Kamla Devi', w=1.0), S('mela_kamla', 'mcu', 'Kamla Devi', w=1.0, pip=dict(kind='kadhai', side='right'))),
    # ===== Scene 9: apology, the thela =====
    P(67, S('room_apology', 'wide', w=1.0), S('room_apology', 'ms', 'Kamla Devi', w=1.0, pip=dict(kind='dibbi', side='left', lid=1.0))),
    P(68, talk('room_apology', ['ms', 'two', 'mcu', 'two'], listener='Meera')),
    P(69, talk('room_apology', ['mcu'])),
    P(70, S('family', 'wide', w=0.25), talk('family', ['ms', 'two', 'mcu'], listener='Meera')),
    P(71, talk('family', ['mcu'])),
    P(72, talk('family', ['ms', 'two', 'mcu'], listener='Meera')),
    P(73, talk('family', ['ms', 'mcu'])),
    P(74, talk('family', ['ms', 'wide'])),
    P(75, S('thela', 'wide', w=1.0), S('thela', 'ms', 'Meera', w=1.0), S('thela', 'two', ['Rohan', 'Riya'], w=1.0), S('thela', 'two', ['Meera', 'Rohan'], w=1.0)),
    # ===== Scene 10: moral =====
    P(76, S('lane_pair', 'wide', w=1.0), S('kitchen', 'ms', 'Meera', w=1.0), S('riya_room', 'ms', 'Riya', w=0.8), S('backyard', 'wide', w=0.9),
          S('family', 'wide', w=1.2)),
    P(77, S('thela', 'wide', w=1.0), S('thela', 'ms', 'Meera', w=1.0, endcard=True)),
]

def turn_windows():
    """each turn owns the time from just before its first word to just before the next turn"""
    st = [max(0.0, t['t0'] - 0.12) for t in TJ]; st[0] = 0.0
    return [(st[i], st[i + 1] if i + 1 < len(st) else TOTAL) for i in range(len(TJ))]

def build_shots():
    win = turn_windows(); shots = []
    for i, beats in PLAN:
        a, b = win[i]; who = TJ[i]['who']
        specs = []
        for bt in beats:
            if 'talk' in bt:
                pat = bt['pattern'] or ['ms']; kw = bt['kw']; dur = b - a - sum(s['wt'] for s in specs if 'abs' in s)
                n = max(1, min(len(pat), int(round(dur / 5.0)))) if len(pat) > 1 else 1
                for k in range(n):
                    typ = pat[k % len(pat)]; star = typ.endswith('*'); typ = typ.rstrip('*')
                    foc = [who] + ([kw['listener']] if typ == 'two' and kw.get('listener') else [])
                    sp = dict(set=bt['talk'], type=typ, focus=foc, wt=1.0)
                    if kw.get('shake') and k == 0: sp['shake'] = kw['shake']
                    if star and kw.get('pip'): sp['pip'] = dict(kw['pip'])
                    specs.append(sp)
            else: specs.append(dict(bt))
        # a short wide in front of a talk() turn gets a fixed duration
        tot = sum(s['wt'] for s in specs); t = a
        for k, sp in enumerate(specs):
            d = (b - a) * sp['wt'] / tot; t1 = b if k == len(specs) - 1 else t + d
            sh = dict(SETS[sp['set']]); sh.update(t0=t, t1=t1, type=sp['type'], focus=sp['focus'], turn=i, who=who, setname=sp['set'])
            sh['actors'] = [dict(x) for x in SETS[sp['set']].get('actors', [])]
            for key in ('move', 'cx', 'cy', 'title', 'endcard', 'pip', 'dark', 'shake', 'fx_smoke'):
                if key in sp: sh[key] = sp[key]
            if 'w_' in sp: sh['w'] = sp['w_']
            shots.append(sh); t = t1
    for sh in shots:
        sh['cam0'], sh['cam1'] = solve(sh)
        if sh.get('shake'): sh['shake'] = (sh['t0'] + 0.15, sh['t0'] + 0.15 + sh['shake'], 8)
        if sh.get('dark'): sh['dark'] = (sh['t0'] + 0.3, 0.42)
    return shots

SHOTS = build_shots()
SCENE_START = [min(i for i, t in enumerate(TJ) if t['scene'] == s) for s in sorted({t['scene'] for t in TJ})]
WIN = turn_windows()
FADES = [(0.0, 0.5, 'in'), (TOTAL - 1.5, TOTAL, 'out')]
for i in SCENE_START[1:]:
    c = WIN[i][0]; FADES += [(c - 0.35, c, 'out'), (c, c + 0.4, 'in')]

cfg = types.ModuleType('kfull'); cfg.AUDIO = VO; cfg.T0, cfg.T1 = 0.0, TOTAL; cfg.PARTS = FLA; cfg.BGS = STORY_BGS
cfg.TURNS = TURNS; cfg.SHOTS = SHOTS; cfg.FADES = FADES

def actor_state(story, a, f, t):
    role = a['role']; c = CAST[role]; idle, talk_ = c[a['mode']]
    pose, pf = idle, None
    for s, e in TURNS.get(role, []):
        if talk_ and s - 0.15 <= t < e + 0.25:
            n = MET[f"{c['rig']}|{talk_}"]['frames']; pose, pf = talk_, int((t - (s - 0.15)) * FPS) % n; break
    if pf is None: pf = (f + zlib.crc32(role.encode()) % 50) % MET[f"{c['rig']}|{idle}"]['frames']
    seq = story.mouths.get(role); mouth = mouth_key(seq, f) if seq else 0
    b = blink_state(f, zlib.crc32(role.encode()) % 57); eye = 'closed' if b == 'closed' else ('half' if b in ('lid45', 'lid80') else 'open')
    return c['rig'], pose, pf, mouth, eye

class Full(Story):
    def __init__(self):
        super().__init__(cfg); self.cache = {}

    @staticmethod
    def _paste(canvas, spr, ox0, oy0):
        if ox0 >= canvas.width or oy0 >= canvas.height or ox0 + spr.width <= 0 or oy0 + spr.height <= 0: return
        canvas.alpha_composite(spr.crop((max(0, -ox0), max(0, -oy0), spr.width, spr.height)), dest=(max(0, ox0), max(0, oy0)))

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
        elif grade == 'warm':      # golden memory light
            im = ImageEnhance.Color(im).enhance(0.9); a = np.asarray(im, np.float32) * np.array([1.04, 0.98, 0.86]) + np.array([12, 6, 0])
            im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        return im

    def needed_states(self, frames):
        out = set()
        for f in frames:
            t = f / FPS
            for a in self.shot_at(t).get('actors', []):
                if a['role'] != '_chulha': out.add(actor_state(self, a, f, t))
        return sorted(out)

    # ---- the mud chulha (bitmaps from the Meera rig) with fire, a kadhai and steam ----
    @functools.lru_cache(maxsize=8)
    def chulha_img(self, w):
        ch = Image.open(os.path.join(BITMAPS, 'village_lady_2', 'M_17_1780993559_dat.png')).convert('RGBA')
        logs = Image.open(os.path.join(BITMAPS, 'village_lady_2', 'M_16_1780993559_dat.png')).convert('RGBA')
        s = w / ch.width; ch = ch.resize((w, max(1, round(ch.height * s))), Image.LANCZOS)
        lw = int(w * 0.5); logs = logs.resize((lw, max(1, round(logs.height * lw / logs.width))), Image.LANCZOS)
        out = Image.new('RGBA', (int(w * 1.3), ch.height + logs.height // 3), (0, 0, 0, 0))
        ox = (out.width - w) // 2; out.alpha_composite(ch, (ox, 0))
        return out, ox, ch.height, logs

    def draw_chulha(self, canvas, a, t, x0, y0, Z):
        w = max(16, int(round(a['w'] * Z))); im, ox, chh, logs = self.chulha_img(w)
        L = (a['x'] - x0) * Z - im.width / 2; T = (a['floor'] - y0) * Z - chh
        sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([L + im.width * 0.1, T + chh * 0.88, L + im.width * 0.9, T + chh * 1.08], fill=(30, 15, 5, 110))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(3, 14 * Z))))
        canvas = self.add_flame(canvas, t + 0.2, (a['x'], a['floor'] - a['w'] * 0.50, a['w'] * 0.40), x0, y0, Z)       # top opening
        self._paste(canvas, im, int(round(L)), int(round(T)))
        mx = (a['x'] - x0) * Z; my = (a['floor'] - y0) * Z
        # glowing mouth, logs, then a big flame licking out of the mouth
        gl = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); gr = a['w'] * 0.2 * Z; fl = 0.8 + 0.2 * math.sin(t * 9.1)
        ImageDraw.Draw(gl).ellipse([mx - gr, my - gr * 1.6, mx + gr, my], fill=(255, 120, 30, int(200 * fl)))
        canvas.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(2, gr * 0.35))))
        self._paste(canvas, logs, int(round(mx - logs.width * 0.45)), int(round(my - logs.height * 0.7)))
        canvas = self.add_flame(canvas, t, (a['x'] + a['w'] * 0.02, a['floor'] - a['w'] * 0.04, a['w'] * 0.34), x0, y0, Z)
        kw = max(8, int(round(a['w'] * 0.78 * Z / 4)) * 4); k = self.prop_img('kadhai_static', kw)[0]
        self._paste(canvas, k, int(round(mx - k.width / 2)), int(round((a['floor'] - a['w'] * 0.58 - y0) * Z - k.height * 0.55)))
        canvas = self.add_steam(canvas, t, [(a['x'], a['floor'] - a['w'] * 0.75, a['w'] * 0.2)], x0, y0, Z)
        return canvas

    def draw_actor(self, canvas, a, f, t, x0, y0, Z):
        if a['role'] == '_chulha':
            c2 = self.draw_chulha(canvas, a, t, x0, y0, Z)
            if c2 is not canvas: canvas.paste(c2)
            return
        rig, pose, pf, mouth, eye = actor_state(self, a, f, t)
        m = MET[f'{rig}|{pose}']; c = CAST[a['role']]; idle_key = f"{rig}|{c[a['mode']][0]}"
        path = state_png(rig, pose, pf, mouth, eye); ck = (path, a.get('tint'))
        if ck not in self.cache:
            if len(self.cache) > 60: self.cache.clear()
            im = Image.open(path).convert('RGBA')
            if a.get('tint'):
                arr = np.asarray(im, np.float32).copy(); arr[..., :3] *= np.array(a['tint']); im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
            self.cache[ck] = im
        im = self.cache[ck]; ax, ay = m['anchor']
        if facing(a) != c['native']: im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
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
        t = f / FPS; shot = self.shot_at(t)
        u = smooth((t - shot['t0']) / max(1e-6, shot['t1'] - shot['t0'])); cam = lerp_cam(shot['cam0'], shot['cam1'], u)
        x0, y0, x1, y1 = view_rect(cam); Z = OW / (x1 - x0)
        img = super().frame(f)
        if shot.get('smoke') or shot.get('fx_smoke'):
            src = shot.get('smoke') or [(3330, 1480, 90)]
            lay = Image.new('RGBA', (OW, OH), (0, 0, 0, 0)); lay = self.add_steam(lay, t, src, x0, y0, Z)
            r, g, b, al = lay.split(); grey = Image.merge('RGBA', (r.point(lambda v: v * 0.35), g.point(lambda v: v * 0.33), b.point(lambda v: v * 0.3), al.point(lambda v: min(255, v * 2.2))))
            img = img.convert('RGBA'); img.alpha_composite(grey); img = img.convert('RGB')
        if 'glow' in shot:                                                 # warm fire light that flickers
            gx, gy, gr = shot['glow']; fl = 0.85 + 0.15 * math.sin(t * 7.3) * math.sin(t * 3.1 + 1)
            yy, xx = np.ogrid[0:OH, 0:OW]; r = np.sqrt(((xx - (gx - x0) * Z) / (gr * Z)) ** 2 + ((yy - (gy - y0) * Z) / (gr * Z * 0.7)) ** 2)
            k = (np.clip(1 - r, 0, 1) ** 1.6 * 0.33 * fl)[..., None]
            a = np.asarray(img, np.float32); a = a + k * (np.array([255, 150, 60]) - a * 0.35)
            img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
        if 'night' in shot:
            img = Image.fromarray((np.asarray(img, np.float32) * np.array([shot['night'], shot['night'] * 1.02, shot['night'] * 1.25])).clip(0, 255).astype(np.uint8))
        if 'pip' in shot: img = self.pip(img, shot, t)
        if shot.get('shake') and shot['shake'][0] <= t < shot['shake'][1]:
            rng = np.random.default_rng(f); I = shot['shake'][2]; dr = 1 if f % 2 == 0 else -1
            dx, dy = dr * I * rng.uniform(-1, 3), I * rng.uniform(-2, 2); z = 1.03; big = img.resize((int(OW * z), int(OH * z)), Image.BICUBIC)
            ox, oy = int((big.width - OW) / 2 + dx), int((big.height - OH) / 2 + dy); img = big.crop((ox, oy, ox + OW, oy + OH))
        if shot.get('dark') and t >= shot['dark'][0]:
            kk = shot['dark'][1] * smooth((t - shot['dark'][0]) / 1.2)
            yy, xx = np.mgrid[0:OH, 0:OW]; r = np.sqrt(((xx - OW / 2) / (OW * 0.55)) ** 2 + ((yy - OH * 0.42) / (OH * 0.55)) ** 2)
            img = Image.fromarray((np.asarray(img, np.float32) * (1 - kk * np.clip(r * 1.1, 0, 1) ** 1.6)[..., None]).clip(0, 255).astype(np.uint8))
        if shot.get('title'):
            al = min(1, max(0, (t - 0.4) / 0.5)) * min(1, max(0, (shot['t1'] - 0.3 - t) / 0.5))
            if al > 0: img = text(img, 'ठंड में ग़रीब बहू की सीक्रेट खिचड़ी', 92, 120, al)
        if shot.get('endcard'):
            al = min(1, max(0, (t - shot['t0'] - 1.0) / 0.6))
            if al > 0:
                img = text(img, 'कमेंट में ज़रूर बताइए', 84, 110, al, (255, 236, 200))
                img = text(img, 'मिलते हैं अगली कहानी में', 64, 230, al)
        return img

    def pip(self, img, shot, t):
        """picture-in-picture insert: the speaker stays on screen"""
        p = shot['pip']; lt = t - shot['t0']; al = min(1, lt / 0.35, max(0, (shot['t1'] - t) / 0.35))
        if al <= 0: return img
        D = 560; cy = 330
        def blocked(cx):                                                   # area of visible faces under the disc, over the whole move
          tot = 0
          for uu in (0.0, 0.5, 1.0):
            x0, y0, x1, y1 = view_rect(lerp_cam(shot['cam0'], shot['cam1'], uu)); Z = OW / (x1 - x0)
            for a in shot['actors']:
                if a['role'] == '_chulha': continue
                h, _ = boxes(a); hx0, hy0, hx1, hy1 = [(h[0] - x0) * Z, (h[1] - y0) * Z, (h[2] - x0) * Z, (h[3] - y0) * Z]
                tot += max(0, min(hx1, cx + D / 2 + 20) - max(hx0, cx - D / 2 - 20)) * max(0, min(hy1, cy + D / 2 + 20) - max(hy0, cy - D / 2 - 20))
          return tot
        if 'cx' not in p:
            pref = 330 if p['side'] == 'left' else OW - 330; other = OW - pref
            p['cx'] = pref if blocked(pref) <= blocked(other) else other
        cx = p['cx']
        disc = Image.new('RGBA', (D, D), (0, 0, 0, 0)); bgc = Image.new('RGBA', (D, D), (92, 52, 28, 255))
        k = p['kind']
        if k == 'tadka': pim = props.tadka_pan(int(D * 0.95), lt, TADKA)
        elif k == 'dibbi':
            lid = min(1.0, max(0.0, (lt - p['close']) / 0.7)) if 'close' in p else p.get('lid', 1.0); pim = props.dibbi(int(D * 0.8), lid)
        else:
            big = self.prop_img('kadhai_static' if k == 'kadhai' else k, D)[0]; pim = big.resize((int(D * 0.85), int(big.height * D * 0.85 / big.width)), Image.LANCZOS)
        bgc.alpha_composite(pim, ((D - pim.width) // 2, (D - pim.height) // 2 + 20))
        mask = Image.new('L', (D, D), 0); ImageDraw.Draw(mask).ellipse([0, 0, D - 1, D - 1], fill=int(255 * al)); disc.paste(bgc, (0, 0), mask)
        out = img.convert('RGBA'); sh = Image.new('RGBA', out.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
        d.ellipse([cx - D / 2 - 6, cy - D / 2 + 4, cx + D / 2 + 6, cy + D / 2 + 16], fill=(0, 0, 0, int(120 * al)))
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
        ring = Image.new('RGBA', out.size, (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse([cx - D / 2 - 10, cy - D / 2 - 10, cx + D / 2 + 10, cy + D / 2 + 10], fill=(255, 236, 200, int(255 * al)))
        out.alpha_composite(ring); out.alpha_composite(disc, (int(cx - D / 2), int(cy - D / 2)))
        if k in ('tadka', 'kadhai'): out = self.add_steam(out, t, [(cx, cy - 60, 80)], 0, 0, 0.5)
        return out.convert('RGB')

def text(img, txt, size, y, alpha, color=(255, 214, 90)):
    ft = ImageFont.truetype(FONT, size); lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w = d.textlength(txt, font=ft); x = (OW - w) / 2
    for dx, dy in [(-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)]: d.text((x + dx, y + dy), txt, font=ft, fill=(60, 20, 5, int(255 * alpha)))
    d.text((x, y), txt, font=ft, fill=color + (int(255 * alpha),)); out = img.convert('RGBA'); out.alpha_composite(lay); return out.convert('RGB')

# ---------------- audits ----------------
def check():
    bad = 0; speaker_off = 0
    for s in SHOTS:
        for u in np.linspace(0, 1, 13):
            cut = cut_heads(lerp_cam(s['cam0'], s['cam1'], u), s['actors'])
            if cut: print(f"CUT {s['t0']:7.2f} {s['setname']:14s} {s['type']:5s} u={u:.2f} {cut}"); bad += 1; break
        roles = [a['role'] for a in s['actors']]
        if s['who'] != 'Narrator':
            ok = s['who'] in roles and heads_in(s['cam0'], [a for a in s['actors'] if a['role'] == s['who']], 0.0)
            if not ok: print(f"SPEAKER OFF {s['t0']:7.2f} {s['who']} in {s['setname']}"); speaker_off += 1
    print(len(SHOTS), 'shots;', bad, 'with a cut head;', speaker_off, 'where the speaker is not in frame')
    durs = [s['t1'] - s['t0'] for s in SHOTS]; print('shot length min %.1f  median %.1f  max %.1f s' % (min(durs), np.median(durs), max(durs)))
    print('sets used:', len({s['setname'] for s in SHOTS}), ' backgrounds used:', len({s['bg'] for s in SHOTS}))

# ---------------- rig-state rendering (parallel workers) ----------------
def render_states(states, jobs):
    todo = [s for s in states if not os.path.exists(state_png(*s))]
    print(len(states), 'states,', len(todo), 'to render', flush=True)
    if not todo: return
    lst = os.path.join(CACHE, 'todo_full.json'); json.dump(todo, open(lst, 'w'))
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
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19', '-preset', 'medium', out], stdin=subprocess.PIPE)
    for f in frames: w.stdin.write(st.frame(f).tobytes())
    w.stdin.close(); w.wait()

def main():
    if sys.argv[1] == '--worker': worker(sys.argv[2], int(sys.argv[3]), int(sys.argv[4])); return
    if sys.argv[1] == '--part':
        a, b, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; encode(Full(), range(a, b), out); return
    if sys.argv[1] == '--check': check(); return
    if sys.argv[1] == '--plan':
        for s in SHOTS: print(f"{s['t0']:7.2f}-{s['t1']:7.2f} T{s['turn']:<2} {s['who']:10s} {s['setname']:14s} {s['type']:5s} {s['focus']} cam {tuple(int(v) for v in s['cam0'])}->{tuple(int(v) for v in s['cam1'])}")
        return
    out = sys.argv[1]; args = sys.argv[2:]
    at = next((x.split('=')[1] for x in args if x.startswith('--at=')), None)
    jobs = int(args[args.index('--jobs') + 1]) if '--jobs' in args else 4
    st = Full(); frames = [int(round(float(s) * FPS)) for s in at.split(',')] if at else list(range(st.n))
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
