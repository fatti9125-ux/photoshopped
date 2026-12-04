"""The complete Khichdi story (13:08 voiceover, 10 scenes, 78 turns) with the rigged Animate characters from Drive.

Rules this renderer enforces (from user feedback on the earlier cuts):
- The camera follows the voice. Speaker turns come from align_full.py (voice-model alignment). Inside a narration turn,
  shots start on the phrase they illustrate: ph(turn, 'phrase') maps a phrase to its time by counting words over the
  voiced chunks of the turn.
- Show what is said. Every narrated thing gets its own picture: the sky and the foggy village for "December ki kadak
  thand", the masala full screen, the dibbi full screen on light green, Maa holding her masala, the razai on Meera's
  bed, the family eating on the floor, the doctor at Babuji's bed, the mela crowd, customers paying at the thela.
- Backgrounds are the original paintings, no colour grade. Fog is drawn as soft drifting bands in world space, clouds
  as painted puffs that sail across the sky.
- One scale for everybody. A plate has a horizon (hz): a standing adult whose feet are at y is (y - hz) / 0.92 tall,
  times a per-character factor. Sitting, cooking, chair and lying poses use the same pixels-per-unit as the character's
  standing pose, so a seated head is the same size as a standing one at the same depth.
- No face is cut by the frame edge (camera solver on head boxes, `--check` audits every shot).

Usage: VO=<full voiceover> SCR=<scratch> python3 render_full.py <out.mp4> [--at=t1,t2,..] [--jobs N] [--check] [--plan]
"""
import sys, os, json, math, zlib, types, hashlib, subprocess, functools, copy, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); SAMPLES = os.path.dirname(HERE)
for p in (os.path.join(SAMPLES, 'khichdi-story'), os.path.join(SAMPLES, 'green-screen-animation', 'tools'), os.path.join(SAMPLES, 'fla-rigs'), HERE):
    sys.path.insert(0, p)
import render_story as RS, props, props2
from render_story import Story, OW, OH, FPS, smooth
from rig import blink_state

SCR = os.environ['SCR']; VO = os.environ['VO']
FLA = os.path.join(SCR, 'fla'); CACHE = os.path.join(SCR, 'fla_cache5'); os.makedirs(CACHE, exist_ok=True)
STORY_BGS = os.path.join(SCR, 'story', 'bgs'); DRIVE_BGS = os.path.join(SCR, 'drive_bgs'); BITMAPS = os.path.join(SCR, 'fla_bitmaps')
SHEET_PARTS = os.path.join(SAMPLES, 'sheet-trio', 'parts')
FONT = os.path.join(SAMPLES, 'khichdi-trio', 'fonts', 'noto-sans-devanagari-devanagari-700-normal.woff2')

TJ = json.load(open(os.path.join(HERE, 'turns_full.json')))
TOTAL = round(TJ[-1]['t1'] + 0.4, 2)
TURNS = {}
for t in TJ:
    if t['who'] != 'Narrator': TURNS.setdefault(t['who'], []).append([t['t0'] + 0.03, t['t1'] - 0.03])

# ---------------- phrase timing inside a turn ----------------
SIL = json.load(open(os.path.join(HERE, 'silences.json')))
def voiced(a, b):
    out, cur = [], a
    for s, e in SIL:
        if e <= a or s >= b: continue
        if s > cur: out.append((cur, min(s, b)))
        cur = max(cur, e)
    if cur < b: out.append((cur, b))
    return out

def ph(i, phrase):
    """time at which `phrase` starts inside turn i (word share mapped onto the voiced chunks)"""
    t = TJ[i]; txt = t['text']; k = txt.lower().find(phrase.lower()); assert k >= 0, (i, phrase)
    frac = len(txt[:k].split()) / max(1, len(txt.split()))
    sp = voiced(t['t0'], t['t1']); tot = sum(b - a for a, b in sp); goal = frac * tot
    for a, b in sp:
        if goal <= b - a: return round(a + goal - 0.08, 2)
        goal -= b - a
    return t['t1']

# ---------------- cast: (idle pose, talking pose) per mode; 'stand' is every character's scale reference ----------------
CAST = {
    'Meera':      dict(rig='village_lady_2', native='right', stand=('Symbol 12', 'Duplicate Items Folder/Symbol 12 copy'),
                       sit=('Symbol 34', 'Duplicate Items Folder/Symbol 34 copy'), cook=('Duplicate Items Folder/Symbol 14 copy', None),
                       hold=('Duplicate Items Folder/Symbol 12 copy', 79)),
    'Maa':        dict(rig='dadi', native='left', stand=('Duplicate Items Folder/Symbol 46 copy 2', 'Symbol 46'),
                       sit=('Duplicate Items Folder/Symbol 46', 'Duplicate Items Folder/Symbol 46 copy 3'), hold=('Symbol 46', 177)),
    'Kamla Devi': dict(rig='village_lady', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy 6'),
                       sit=('Duplicate Items Folder/Symbol 1 copy 4', 'Duplicate Items Folder/Symbol 1 copy 7'),
                       hold=('Duplicate Items Folder/Symbol 1 copy 6', 40)),
    'Riya':       dict(rig='village_girl_2', native='left', stand=('Duplicate Items Folder/Symbol 18', 'Duplicate Items Folder/Symbol 18 copy 3'),
                       hold=('Duplicate Items Folder/Symbol 18 copy 3', 13)),
    'Simran':     dict(rig='girl_young', native='left', stand=('Symbol 27', 'Duplicate Items Folder/Symbol 27'), hold=('Duplicate Items Folder/Symbol 27', 184)),
    'Shanti':     dict(rig='village_lady_1', native='right', stand=('Symbol 16', 'Duplicate Items Folder/Symbol 16 copy'),
                       hold=('Duplicate Items Folder/Symbol 16 copy', 16)),
    'Neelam':     dict(rig='village_girls', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy'), hold=('Duplicate Items Folder/Symbol 1 copy', 19)),
    'Vikram':     dict(rig='young_man', native='left', stand=('Symbol 67', 'Duplicate Items Folder/Symbol 67 copy 2'), seat=('Symbol 83', None),
                       hold=('Duplicate Items Folder/Symbol 67 copy 2', 15)),
    'Rohan':      dict(rig='young_man_2', native='left', stand=('Symbol 1', 'Duplicate Items Folder/Symbol 1 copy 2'),
                       hold=('Duplicate Items Folder/Symbol 1 copy 2', 95)),
    'Hariprasad': dict(rig='mukhiya', native='left', stand=('Symbol 18', 'Duplicate Items Folder/Symbol 18 copy'), chair=('Symbol 41', 'Symbol 40'),
                       seat=('Symbol 41#nochair', 'Symbol 40#nochair'), hold=('Duplicate Items Folder/Symbol 18 copy', 19)),
    # the doctor is his own character (the village_teacher rig, not used anywhere else), shirt turned into a white coat
    'Doctor':     dict(rig='village_teacher', native='left', stand=('Symbol 40', 'Duplicate Items Folder/Symbol 40 copy'), coat_hue=(60, 135)),
    # ---- villagers (khet, mela, thela): FLA characters that appear nowhere else; never framed by the camera solver ----
    'Kisan':      dict(rig='village_man', native='right', stand=('Symbol 32', None), crowd=True),
    'Gopal':      dict(rig='village_man_2', native='left', stand=('Duplicate Items Folder/Symbol 46', None), dig=('Duplicate Items Folder/Symbol 29 copy 2', None),
                       hold=('Duplicate Items Folder/Symbol 46 copy', 26), crowd=True),
    'Ramu':       dict(rig='village_man_5', native='left', stand=('Duplicate Items Folder/Symbol 1 copy', None), walk=('Duplicate Items Folder/Symbol 1 copy 3', None),
                       sow=('Duplicate Items Folder/Symbol 3 copy 11', None), hold=('Duplicate Items Folder/Symbol 1 copy 2', 315), crowd=True),
    'Babu':       dict(rig='village_man_3', native='left', stand=('Duplicate Items Folder/Symbol 1 copy 6', None), walk=('Duplicate Items Folder/Symbol 1 copy 4', None),
                       cycle=('Duplicate Items Folder/Symbol 4', None), hold=('Duplicate Items Folder/Symbol 1 copy 3', 99), crowd=True),
    'Sunita':     dict(rig='women_6', native='right', stand=('Duplicate Items Folder/sari character copy 7', None),
                       hold=('Duplicate Items Folder/sari character copy', 595), crowd=True),
    'Chotu':      dict(rig='young_boy', native='right', stand=('hgfyde', None), hold=('hgfyde', 134), crowd=True),
    'Amma':       dict(rig='dadi', native='left', stand=('Symbol 1', None), crowd=True),
    'Kaki':       dict(rig='dadi', native='left', stand=('Duplicate Items Folder/Symbol 1 copy 2', None), crowd=True),
}
ROLE_H = {'Meera': 0.97, 'Maa': 0.93, 'Kamla Devi': 1.0, 'Riya': 0.97, 'Simran': 0.92, 'Shanti': 0.99, 'Neelam': 0.95,
          'Vikram': 1.07, 'Rohan': 1.05, 'Hariprasad': 1.06, 'Doctor': 1.06, 'Kisan': 1.05, 'Gopal': 1.02, 'Ramu': 1.03, 'Babu': 1.05,
          'Sunita': 0.97, 'Chotu': 0.74, 'Amma': 0.92, 'Kaki': 0.93}
HIDE = {'nochair': ('chair.psd Asset',)}
def split_pose(p):
    """'Symbol 41#nochair' -> ('Symbol 41', ('chair.psd Asset',)): a pose drawn with some library items left out"""
    if '#' in p: b_, tag = p.split('#', 1); return b_, HIDE[tag]
    return p, ()
POSE_KINDS = ('stand', 'sit', 'cook', 'chair', 'seat', 'walk', 'dig', 'sow', 'cycle')
def all_poses(c):
    out = [q for k in POSE_KINDS for q in c.get(k, ()) if q]
    if 'hold' in c: out.append(c['hold'][0])
    return list(dict.fromkeys(out))
# per-pose scale (rig|pose -> factor): some library symbols are drawn at another size than the standing pose. Measured by
# matching the eye span (open-vs-closed blink difference) of the pose to that of the standing pose.
POSE_ADJ = {'mukhiya|Symbol 41#nochair': 1.50, 'mukhiya|Symbol 40#nochair': 1.50,
            'village_lady_2|Symbol 34': 1.07, 'village_lady_2|Duplicate Items Folder/Symbol 34 copy': 1.07}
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
HEAD_PX = {'mukhiya|Symbol 41': (395, 40, 615, 310), 'mukhiya|Symbol 40': (395, 40, 640, 330)}
def build_meta():
    from fla_rig import Rig, pose_box, render_pngs
    meta = json.load(open(META)) if os.path.exists(META) else {}
    rigs = {}; changed = False
    for role, c in CAST.items():
        stand_idle = c['stand'][0]
        for _k in (0,):
            for pose in all_poses(c):
                key = f"{c['rig']}|{pose}"; out = os.path.join(CACHE, f'anchor_{hashlib.md5(key.encode()).hexdigest()[:10]}.png')
                if key not in meta:
                    if c['rig'] not in rigs: rigs[c['rig']] = Rig(os.path.join(FLA, c['rig']))
                    rig = rigs[c['rig']]
                    ib = pose_box(rig, stand_idle, tmpdir=CACHE); sc = PX_H / (ib[3] - ib[1])
                    base, rig.hide = split_pose(pose)
                    x0, y0, x1, y1 = pose_box(rig, base, nsamp=8, tmpdir=CACHE); pad = 40
                    size = (int((x1 - x0) * sc + 2 * pad), int((y1 - y0) * sc + 2 * pad)); origin = (pad - x0 * sc, pad - y0 * sc)
                    render_pngs([(rig.svg(base, 0, scale=sc, size=size, origin=origin), out)], *size); rig.hide = ()
                    a = np.array(Image.open(out).getchannel('A')) > 128; rows = np.where(a.any(1))[0]; yb = rows.max()
                    band = a[int(yb - (yb - rows.min()) * 0.04):yb + 1]; ax = float(np.where(band.any(0))[0].mean())
                    meta[key] = dict(scale=sc, size=size, origin=origin, anchor=(ax, float(yb + 1)), frames=rig.info[base]['frames'], h=float(yb - rows.min()))
                    changed = True
                if meta[key].get('head_v') != 4 or key in HEAD_PX:
                    m = meta[key]; a = np.array(Image.open(out).getchannel('A')) > 128; rows = np.where(a.any(1))[0]
                    top = rows.min(); hh = 0.17 * PX_H * m['scale'] / meta.get(f"{c['rig']}|{stand_idle}", m)['scale'] / POSE_ADJ.get(key, 1.0)
                    band = a[top:int(top + hh)]; cols = np.where(band.any(0))[0]
                    topcol = float(np.where(a[top])[0].mean()); run = cols[np.abs(cols - topcol) < 0.9 * hh]
                    ax, ay = m['anchor']
                    m['head'] = [float(run.min() - ax), float(top - ay), float(run.max() - ax), float(top + hh - ay)]
                    if key in HEAD_PX: hx0, hy0, hx1, hy1 = HEAD_PX[key]; m['head'] = [hx0 - ax, hy0 - ay, hx1 - ax, hy1 - ay]
                    cols_all = np.where(a.any(0))[0]; m['body'] = [float(cols_all.min() - ax), float(top - ay), float(cols_all.max() - ax), 0.0]
                    m['head_v'] = 4; changed = True
    if changed: json.dump(meta, open(META, 'w'), indent=1)
if '--worker' not in sys.argv and '--part' not in sys.argv: build_meta()
MET = json.load(open(META))

def state_png(rig, pose, frame, mouth, eye):
    return os.path.join(CACHE, hashlib.md5(f'{rig}|{pose}|{frame}|{mouth}|{eye}'.encode()).hexdigest()[:16] + '.png')

# ---------------- staging ----------------
NIGHT = (0.80, 0.82, 0.95); FIRE = (0.95, 0.80, 0.70)
SEAT_DROP = 0.22               # sitting on a chair at a table: the standing figure drops so its hips are at seat height
HIP, LAP = 0.47, 0.07           # floor sitting: hip height of a standing figure, lap height (fractions of standing height)
def A(role, x, floor, mode='stand', face=None, **kw): return dict(role=role, x=x, floor=floor, mode=mode, face=face, **kw)
def PR(kind, x, y, w, **kw): return dict(role='_prop', kind=kind, x=x, floor=y, w=w, **kw)
def X(src, x, floor, **kw): return dict(role='_extra', src=src, x=x, floor=floor, **kw)
def chulha(x, y, w): return dict(role='_chulha', x=x, floor=y, w=w, z=y - 1)

def facing(a): return a.get('face') or CAST[a['role']]['native']
def poses_of(a): c = CAST[a['role']]; return c['stand'] if a['mode'] in ('floorsit', 'lie', 'tablesit') else c[a['mode']]

def kpx(a, pose):
    """world px per pose px: the standing pose sets the scale for every pose of the character"""
    c = CAST[a['role']]; ref = MET[f"{c['rig']}|{c['stand'][0]}"]; m = MET[f"{c['rig']}|{pose}"]
    return a['H'] / (ref['h'] / ref['scale']) / m['scale'] * POSE_ADJ.get(f"{c['rig']}|{pose}", 1.0)

def feet_y(a):
    """world y of the pose's feet anchor (floor sitting drops the standing figure so its hips sit on the floor)"""
    if a['mode'] == 'tablesit': return a['floor'] + SEAT_DROP * a['H']
    return a['floor'] + (HIP - 0.08) * a['H'] if a['mode'] == 'floorsit' else a['floor']

def boxes(a):
    """world-space head box and body box of an actor"""
    if a['role'] == '_extra':
        H = a['H']; return [a['x'] - 0.07 * H, a['floor'] - H, a['x'] + 0.07 * H, a['floor'] - 0.84 * H], [a['x'] - 0.15 * H, a['floor'] - H, a['x'] + 0.15 * H, a['floor']]
    if a['mode'] == 'lie':
        H = a['H']; return [a['x'] - 0.10 * H, a['floor'] - 0.08 * H, a['x'] + 0.10 * H, a['floor'] + 0.08 * H], [a['x'] - 0.1 * H, a['floor'] - 0.12 * H, a['x'] + H, a['floor'] + 0.1 * H]
    c = CAST[a['role']]; hb = bb = None
    for p in tuple(poses_of(a)) + ((c['hold'][0],) if a.get('hold') and 'hold' in c else ()):
        if not p: continue
        m = MET[f"{c['rig']}|{p}"]; k = kpx(a, p); h = [v * k for v in m['head']]; b = [v * k for v in m['body']]
        hb = h if hb is None else [min(hb[0], h[0]), min(hb[1], h[1]), max(hb[2], h[2]), max(hb[3], h[3])]
        bb = b if bb is None else [min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), 0.0]
    if facing(a) != c['native']: hb = [-hb[2], hb[1], -hb[0], hb[3]]; bb = [-bb[2], bb[1], -bb[0], 0.0]
    X_, Y = a['x'] + a.get('dx', 0), feet_y(a)
    return [X_ + hb[0], Y + hb[1], X_ + hb[2], Y + hb[3]], [X_ + bb[0], Y + bb[1], X_ + bb[2], a['floor']]

def is_person(a): return not a['role'].startswith('_')
def is_cam(a): return is_person(a) and not CAST[a['role']].get('crowd')

def live(a, t):
    """the actor as it is at time t: x and facing along its path (None while off stage); walk / cycle pose while moving"""
    if 'path' not in a or not is_person(a): return a
    pts = a['path']
    if t < pts[0][0] or t > pts[-1][0]: return None
    x, walking, face = pts[-1][1], False, a.get('face')
    for (ta, xa), (tb, xb) in zip(pts, pts[1:]):
        if ta <= t <= tb:
            x = xa + (xb - xa) * (t - ta) / max(1e-6, tb - ta)
            if xa != xb: walking = True; face = 'right' if xb > xa else 'left'
            break
    b = dict(a, x=x, face=face, _walking=walking)
    if walking:
        c = CAST[a['role']]
        if a.get('ride') and 'cycle' in c: b['mode'] = 'cycle'
        elif 'walk' in c: b['mode'] = 'walk'
    return b

def holding(a, t):
    """the object an actor holds at time t (dict kind / w as a fraction of H) or None"""
    h = a.get('hold')
    if not h or a.get('_walking') or t < a.get('hold_from', -1e9) or t >= a.get('hold_until', 1e9): return None
    return h if isinstance(h, dict) else dict(kind=h, w=0.10)

# horizon per plate: a standing adult at feet-y is (y - hz) / 0.92 tall
HZ = {'BG01_Family_Kitchen_Day': 912, 'BG13_Family_Kitchen_Night': 912, 'BG02_Family_Courtyard_Day': 640, 'BG03_Winter_Mohalla_Lane': 756,
      'BG04_Neighbor_Window_Exterior': 722, 'BG06_Family_Dining_Room': 486, 'BG07_Meera_Bedroom_Day': 450, 'BG08_Meera_Bedroom_Night': 450,
      'BG09_Riya_Heater_Bedroom': 408, 'BG10_Locked_Kitchen_Corridor_Night': 676, 'BG11_Secret_Backyard_Night': 641, 'BG12_Hariprasad_Sickroom': 456,
      'BG14_Winter_Food_Mela': 836, 'BG15_Khichdi_Thela_Morning': 960, '12_village': 1150, 'village_kheat': 700, 'village_h_int': 560,
      'village_chopal': 1100, 'sky_jungal': 900}

GROUND_FOG = dict(y=1950, th=420, a=0.30)
# ---------------- sets ----------------
def dining(seats, items, x0=640, x1=3200, back=1520, front=1760, bg='BG06_Family_Dining_Room'):
    """a family meal at a dining table: everyone sits on a chair behind the table (nobody eats standing), a tablecloth
    reaches the floor in front, the plates, the pot and the serving dish stand on the table top.
    seats: (role, x, face, extra kw); items: (kind, x, width as a fraction of a seated person's height)"""
    hz = HZ[bg]; Hb = (back - hz) / 0.92; Hf = (front - hz) / 0.92
    ytb, ytf = back - 0.45 * Hb, front - 0.45 * Hf; fl = back - 40; Hs = (fl - hz) / 0.92
    acts = []
    for role, x, face, kw in seats:
        acts.append(dict(role='_chair', x=x, floor=fl, H=Hs, z=fl - 1))
        acts.append(A(role, x, fl, 'tablesit', face=face, clip_y=ytb + 6, shadow=False, **kw))
    acts.append(dict(role='_dtable', x0=x0, x1=x1, back=back, front=front, ytb=ytb, ytf=ytf, floor=front, z=front, H=Hf))
    for k, (kind, x, w) in enumerate(items):
        acts.append(PR(kind, x, ytf - 0.30 * (ytf - ytb), w * Hs, z=front + 1 + k, steam=kind == 'dabba'))
    return acts

BEDQ = dict(color=(160, 32, 44), trim=(236, 186, 70))                 # razai drawn over a sleeper
SETS = {
    # ===== scene 1 =====
    'sky':        dict(bg='sky_jungal', clouds=dict(ymax=820, n=9, seed=1), fog=[dict(y=1760, th=520, a=0.55), dict(y=1350, th=260, a=0.22)], dof=False),
    'village12':  dict(bg='12_village', fog=[dict(y=1540, th=420, a=0.42), dict(y=1950, th=380, a=0.25)], clouds=dict(ymax=700, n=4, seed=3, a=0.6),
                       smoke=[(461, 1330, 40), (1536, 1400, 40), (2610, 1330, 40), (3533, 1330, 40)], dof=False),
    'lane':       dict(bg='BG03_Winter_Mohalla_Lane', fog=[GROUND_FOG], wisps=(1820, 1000), dof=False),
    'window':     dict(bg='BG04_Neighbor_Window_Exterior', fog=[dict(y=2050, th=300, a=0.22)], wisps=(2350, 1150),
                       actors=[A('Shanti', 1000, 1600, clip_y=1112, shadow=False, z=0), A('Neelam', 2500, 1720, face='left', z=1)]),
    'kitchen':    dict(bg='BG01_Family_Kitchen_Day', actors=[A('Meera', 2350, 1960, 'cook', steam_rel=(-0.42, -0.62))]),
    # ===== scene 2: Meera's village (the maika) =====
    'khet':       dict(bg='village_kheat', fog=[dict(y=1000, th=260, a=0.25)], dof=False,
                       actors=[A('Kisan', 2700, 1250, face='left'), A('Gopal', 760, 1395, 'dig', face='right'),
                               A('Ramu', 1500, 1085, face='right', path=[(54.0, 1150), (60.0, 1800)]), A('Sunita', 3050, 965, face='left'),
                               A('Babu', 0, 930, ride=True, path=[(54.0, 3500), (60.0, 2300)]), A('Meera', 1950, 1600, face='right')]),
    'hut':        dict(bg='village_h_int', glow=(2330, 1650, 1300),
                       actors=[chulha(2330, 1830, 500), A('Maa', 3050, 1870, 'sit', face='left', hold=None), A('Meera', 1720, 1880, 'sit', face='right')]),
    'hut_maa':    dict(bg='village_h_int', glow=(2330, 1650, 1300),
                       actors=[chulha(2330, 1830, 500), A('Maa', 3050, 1870, 'sit', face='left'), PR('masala_bowl', 2690, 1905, 190),
                               A('Meera', 1720, 1880, 'sit', face='right')]),
    'hut_empty':  dict(bg='village_h_int', glow=(2330, 1650, 1300), actors=[chulha(2330, 1830, 500), A('Maa', 3050, 1870, 'sit', face='left')]),
    'arrive':     dict(bg='BG03_Winter_Mohalla_Lane', fog=[GROUND_FOG], dof=False,
                       actors=[A('Kamla Devi', 1650, 1330, face='right'), A('Meera', 2250, 1400, face='left', hold=dict(kind='dibbi', w=0.085))]),
    # ===== scene 3: sasural =====
    'court3':     dict(bg='BG02_Family_Courtyard_Day', fog=[dict(y=2000, th=300, a=0.18)],
                       actors=[A('Meera', 950, 1500, face='right'), A('Kamla Devi', 2050, 1520, face='right'), A('Riya', 2850, 1530, face='left')]),
    'riya_room':  dict(bg='BG09_Riya_Heater_Bedroom', glow=(3380, 1150, 700), actors=[A('Riya', 2700, 1460, face='right')]),
    'kambal':     dict(bg='BG07_Meera_Bedroom_Day', actors=[A('Meera', 2500, 1430, face='right')]),
    # the plates come first, in seat order: P19 empties the first one (Hariprasad's thali)
    'dine_men':   dict(bg='BG06_Family_Dining_Room',
                       actors=dining([('Vikram', 1250, 'right', dict(eat=True)), ('Rohan', 1950, 'left', {}), ('Hariprasad', 2650, 'left', dict(eat=True))],
                                     [('plate', 1250, 0.26), ('plate', 2650, 0.26), ('dabba', 1950, 0.17)], x0=900, x1=2980)),
    'dine_all':   dict(bg='BG06_Family_Dining_Room',
                       actors=dining([('Hariprasad', 860, 'right', dict(eat=True)), ('Vikram', 1280, 'right', dict(eat=True)),
                                      ('Rohan', 1700, 'right', {}), ('Kamla Devi', 2160, 'right', dict(eat=True)),
                                      ('Riya', 2600, 'left', {}), ('Meera', 3020, 'left', {})],
                                     [('plate', 860, 0.25), ('plate', 1280, 0.25), ('plate', 1700, 0.25), ('plate', 2160, 0.25),
                                      ('plate', 2600, 0.25), ('plate', 3020, 0.25), ('dabba', 1920, 0.16)], x0=600, x1=3260)),
    # ===== scene 4 =====
    'court_ration': dict(bg='BG02_Family_Courtyard_Day',
                       actors=[A('Meera', 750, 1500, face='right'), A('Kamla Devi', 1650, 1510, face='right'), A('Riya', 2450, 1520, face='left'),
                               A('Simran', 3150, 1530, face='left'),
                               PR('sack_bajra', 1250, 1560, 300), PR('sack_ghee', 2100, 1570, 260)]),
    'chopal_pair': dict(bg='village_chopal', fog=[dict(y=1500, th=300, a=0.22)], dof=False,
                       actors=[A('Shanti', 1500, 1950, face='right'), A('Neelam', 2400, 1960, face='left')]),
    'bed_night':  dict(bg='BG08_Meera_Bedroom_Night', actors=[A('Meera', 2350, 1085, 'sit', face='right', depth=1390, shadow=False, tint=(0.86, 0.88, 0.98))]),
    'bed_day':    dict(bg='BG07_Meera_Bedroom_Day', actors=[A('Meera', 2350, 1085, 'sit', face='right', depth=1390, shadow=False)]),
    'sick_night': dict(bg='BG12_Hariprasad_Sickroom', night=0.74,
                       actors=[A('Hariprasad', 2750, 1445, 'seat', face='left', stool=False, shiver=True, cough=True)]),
    'sick_day':   dict(bg='BG12_Hariprasad_Sickroom',
                       actors=[A('Hariprasad', 2750, 1445, 'seat', face='left', stool=False, shiver=True, cough=True)]),
    'sick_doc':   dict(bg='BG12_Hariprasad_Sickroom',
                       actors=[A('Hariprasad', 2750, 1445, 'seat', face='left', stool=False, shiver=True, cough=True),
                               A('Doctor', 1900, 1520, face='right', coat=True), A('Kamla Devi', 1250, 1500, face='right')]),
    # ===== scene 5 =====
    'kamla_sleep': dict(bg='BG09_Riya_Heater_Bedroom', night=0.82, glow=(3380, 1150, 700),
                       actors=[A('Kamla Devi', 520, 1080, 'lie', depth=1480, sleep=True, quilt=dict(x1=1880, **BEDQ))]),
    'riya_wake':  dict(bg='BG09_Riya_Heater_Bedroom', night=0.82, glow=(3380, 1150, 700), wisps=(1700, 820),
                       actors=[A('Kamla Devi', 520, 1080, 'lie', depth=1480, quilt=dict(x1=1880, **BEDQ)), A('Riya', 2350, 1520, face='left')]),
    'yard':       dict(bg='BG11_Secret_Backyard_Night', glow=(2000, 1350, 900), actors=[A('Meera', 1900, 1520, 'cook', tint=FIRE, steam_rel=(-0.42, -0.62))]),
    'yard_conf':  dict(bg='BG11_Secret_Backyard_Night', glow=(1500, 1400, 900),
                       actors=[chulha(1500, 1500, 300), A('Meera', 1120, 1490, face='right', tint=FIRE),
                               A('Kamla Devi', 2250, 1500, face='left', tint=NIGHT), A('Riya', 2950, 1510, face='left', tint=NIGHT)]),
    'yard_hari':  dict(bg='BG11_Secret_Backyard_Night', glow=(1500, 1400, 900),
                       actors=[chulha(1500, 1500, 300), A('Hariprasad', 620, 1480, face='right', tint=NIGHT, cough=True),
                               A('Meera', 1120, 1490, face='right', tint=FIRE), A('Kamla Devi', 2250, 1500, face='left', tint=NIGHT),
                               A('Riya', 2950, 1510, face='left', tint=NIGHT)]),
    # ===== scene 6 =====
    'thela_empty': dict(bg='BG15_Khichdi_Thela_Morning', fog=[GROUND_FOG], actors=[A('Rohan', 1750, 1700, face='left')]),
    'dining6':    dict(bg='BG06_Family_Dining_Room', actors=[A('Kamla Devi', 650, 1550, face='right'), A('Vikram', 1300, 1560, face='right'),
                       A('Riya', 2000, 1560, face='left'), A('Rohan', 2700, 1570, face='left'), A('Simran', 3350, 1570, face='left')]),
    'dining6_r':  dict(bg='BG06_Family_Dining_Room', actors=[A('Kamla Devi', 650, 1550, face='right'), A('Vikram', 1300, 1560, face='right'),
                       A('Riya', 2000, 1560, face='right'), A('Rohan', 2700, 1570, face='left'), A('Simran', 3350, 1570, face='left')]),
    'riya_phone': dict(bg='BG09_Riya_Heater_Bedroom', glow=(3380, 1150, 700), actors=[A('Riya', 2450, 1480, face='left', phone=True), A('Kamla Devi', 1550, 1470, face='right')]),
    # ===== scene 7 =====
    'theft':      dict(bg='BG08_Meera_Bedroom_Night',
                       actors=[A('Meera', 1830, 1060, 'lie', depth=1390, sleep=True, quilt=dict(x1=3000, color=(120, 80, 140), trim=(220, 200, 150))),
                               A('Riya', 1150, 1500, face='right', tint=NIGHT, hold=dict(kind='dibbi', w=0.085))]),
    'kitchen_night': dict(bg='BG13_Family_Kitchen_Night', actors=[A('Riya', 2200, 1760, face='left', hold=dict(kind='dibbi', w=0.085))]),
    'riya_cook':  dict(bg='BG13_Family_Kitchen_Night', glow=(3250, 1250, 800),
                       actors=[dict(role='_hearth', x=3150, floor=1300, z=1300, holes=[(3155, 1328), (3410, 1328)], fw=95, kadhai=(3165, 1170, 300)), A('Riya', 2720, 1700, face='right', hold=dict(kind='dibbi', w=0.085))]),
    'riya_cook_smoke': dict(bg='BG13_Family_Kitchen_Night', glow=(3250, 1250, 800), blacksmoke=[(3150, 1050, 120), (2300, 800, 300)],
                       actors=[dict(role='_hearth', x=3150, floor=1300, z=1300, holes=[(3155, 1328), (3410, 1328)], fw=95, kadhai=(3165, 1170, 300), burnt=True), A('Riya', 2720, 1700, face='right')]),
    'dine_taste': dict(bg='BG06_Family_Dining_Room',
                       actors=dining([('Hariprasad', 1000, 'right', dict(eat=True)), ('Vikram', 1500, 'right', {}),
                                      ('Kamla Devi', 2100, 'right', {}), ('Riya', 2650, 'left', {})],
                                     [('plate_burnt', 1000, 0.26), ('plate_burnt', 1500, 0.26), ('plate_burnt', 2100, 0.26), ('dabba', 2650, 0.17)],
                                     x0=720, x1=2950)),
    'window_smoke': dict(bg='BG04_Neighbor_Window_Exterior', blacksmoke=[(3500, 900, 140)],
                       actors=[A('Shanti', 1000, 1600, clip_y=1112, shadow=False, z=0), A('Neelam', 2500, 1720, face='left', z=1)]),
    'court_simran': dict(bg='BG02_Family_Courtyard_Day', actors=[A('Kamla Devi', 1100, 1510, face='right'), A('Riya', 1800, 1520, face='right'),
                       A('Simran', 2600, 1530, face='left'), A('Meera', 3300, 1520, face='left')]),
    # ===== scene 8: mela =====
    'mela_crowd': dict(bg='BG14_Winter_Food_Mela', fog=[dict(y=1500, th=260, a=0.18)], actors=[]),         # crowd filled in below
    'mela_riya':  dict(bg='BG14_Winter_Food_Mela', actors=[A('Riya', 1900, 1640, face='right', hold=dict(kind='paneer', w=0.16))]),
    'court_kr':   dict(bg='BG02_Family_Courtyard_Day', actors=[A('Kamla Devi', 1700, 1510, face='right'), A('Riya', 2500, 1520, face='left')]),
    'mela_meera': dict(bg='BG14_Winter_Food_Mela', wisps=(1900, 1250),
                       actors=[A('Meera', 1850, 1620, face='right', hold=dict(kind='dabba', w=0.17, steam=True)),
                               A('Shanti', 3050, 1560, face='left'), A('Neelam', 3550, 1570, face='left')]),
    'mela_buy':   dict(bg='BG14_Winter_Food_Mela', wisps=(1900, 1250), actors=[]),                                # filled below
    'mela_kamla': dict(bg='BG14_Winter_Food_Mela', actors=[A('Kamla Devi', 1300, 1600, face='right', hold=dict(kind='paneer', w=0.16)),
                       A('Riya', 650, 1590, face='right')]),
    # ===== scene 9 =====
    'apology':    dict(bg='BG08_Meera_Bedroom_Night', actors=[A('Meera', 1900, 1480, face='right'), A('Kamla Devi', 2750, 1490, face='left',
                       hold=dict(kind='dibbi', w=0.085))]),
    'family':     dict(bg='BG02_Family_Courtyard_Day', actors=[A('Hariprasad', 560, 1500, face='right'), A('Kamla Devi', 1200, 1510, face='right'),
                       A('Meera', 1850, 1520, face='left'), A('Rohan', 2500, 1530, face='left'), A('Riya', 3080, 1520, face='left'),
                       A('Simran', 3600, 1530, face='left')]),
    'thela':      dict(bg='BG15_Khichdi_Thela_Morning', fog=[dict(y=2100, th=240, a=0.2)], actors=[]),                         # filled below
}
def _mela_crowd():
    # villagers at the stalls and in the middle, feet on the ground, plates and katoris on their open palms
    K = lambda w=0.10: dict(kind='katori', w=w); PL = lambda: dict(kind='plate', w=0.20)
    return [A('Gopal', 560, 1600, face='right', hold=K()), A('Sunita', 1050, 1520, face='left'), A('Kisan', 1400, 1470, face='right'),
            A('Ramu', 300, 1720, face='right', hold=PL()), A('Amma', 1750, 1450, face='right'), A('Kaki', 1950, 1460, face='left'),
            A('Chotu', 2280, 1560, face='left', hold=K(0.12)), A('Babu', 2820, 1640, face='left', hold=K()),
            A('Shanti', 3080, 1540, face='right', hold=PL()), A('Neelam', 3480, 1660, face='left')]
SETS['mela_crowd']['actors'] = _mela_crowd()
SETS['mela_buy']['actors'] = [A('Meera', 1850, 1620, face='right', hold=dict(kind='dabba', w=0.17, steam=True)),
    A('Shanti', 2720, 1600, face='left', hold=dict(kind='katori', w=0.10)), A('Neelam', 3320, 1580, face='left', hold=dict(kind='katori', w=0.10)),
    A('Sunita', 2380, 1470, face='left'), A('Babu', 1250, 1560, face='right', hold=dict(kind='katori', w=0.10)),
    A('Kisan', 3500, 1460, face='left'), A('Gopal', 3700, 1520, face='left', hold=dict(kind='katori', w=0.10)),
    A('Kaki', 800, 1520, face='right')]

# ---- the thela: kadhai on the counter, Meera behind it, customers come, eat and pay ----
THELA_T = None                                                  # filled when the plan is built (turn 75 start)
def thela_actors(bases):
    acts = [A('Meera', 860, 1580, face='right', clip_y=1300), dict(role='_occluder', box=(318, 1222, 1310, 1500), floor=1700, z=1700),
            PR('kadhai_static', 530, 1310, 330, steam=True, z=1701), PR('katori_stack', 1140, 1282, 150, z=1702),
            A('Rohan', 1500, 1660, face='left', hold=dict(kind='katori', w=0.10)), A('Riya', 2050, 1640, face='left', z=1640)]
    who = ['Gopal', 'Ramu', 'Sunita', 'Babu', 'Chotu']; delays = [0, 6.0, 11.5, 15.5]
    for k, d in enumerate([d for b in bases for d in delays]):
        a = bases[k // len(delays)] + d; xs = 2100 + 260 * (k % 2)
        acts.append(A(who[k % len(who)], 0, 1700 + 15 * k, hold=dict(kind='katori', w=0.10), hold_from=a + 2.0, hold_until=a + 5.0,
                      path=[(a, 4100), (a + 1.8, xs), (a + 5.0, xs), (a + 7.0, -400)], eat_at=(a + 2.4, a + 4.4)))
        acts.append(PR('money50' if k % 2 else 'money20', 0, 0, 120, path=[(a + 4.5, xs - 60, 1420), (a + 5.2, 900, 1240)], vis=(a + 4.4, a + 5.3), z=1800))
    return acts

# ---------------- camera solver ----------------
# frame height in head heights, head-centre height from the top. Measured on the reference (49 clips, 2026-12): dialogue
# singles are centred, head 0.35-0.53 of the frame height with the hair 0.10-0.16 below the top; a true close-up ~0.62.
VIEW = {'cu': (1.65, 0.38), 'mcu': (2.5, 0.32), 'ms': (3.5, 0.27)}
M_EDGE = 0.05
def view_rect(cam):
    cx, cy, w = cam; w = min(w, 3840.0); h = w * 9 / 16
    x0 = min(max(0.0, cx - w / 2), 3840 - w); y0 = min(max(0.0, cy - h / 2), 2160 - h)
    return (x0, y0, x0 + w, y0 + h)

def lin(t): return min(1.0, max(0.0, t))       # camera moves run at one constant rate, no ease (as in the reference)
def lerp_cam(c0, c1, u): return tuple(a + (b - a) * u for a, b in zip(c0, c1))

def cut_heads(cam, actors, strict=False):
    """roles framed badly: a head cut by the frame edge; with strict (every non-wide shot) also a body sliver at a side
    edge (less than 40% of the figure in frame) and a body in frame whose head is out of the top"""
    x0, y0, x1, y1 = view_rect(cam); bad = []
    for a in actors:
        if not is_person(a) or a.get('fg') or not (is_cam(a) or strict): continue
        h, b = boxes(a)
        inside = h[0] >= x0 and h[2] <= x1 and h[1] >= y0 and h[3] <= y1
        outside = h[2] <= x0 or h[0] >= x1 or h[3] <= y0 or h[1] >= y1
        if not (inside or outside): bad.append(a['role']); continue
        if not strict: continue
        bw = max(1.0, b[2] - b[0]); vw = min(b[2], x1) - max(b[0], x0); vis = vw / bw
        if 0.02 < vis < 0.40 and vw < 0.08 * (x1 - x0): bad.append(a['role']); continue
        if h[3] <= y0 and b[3] > y0 + (y1 - y0) * 0.25 and vis > 0.02: bad.append(a['role'])
    return bad

def heads_in(cam, actors, margin):
    x0, y0, x1, y1 = view_rect(cam); mx = (x1 - x0) * margin
    for a in actors:
        h, _ = boxes(a)
        if h[0] < x0 + mx or h[2] > x1 - mx or h[1] < y0 + mx * 0.5 or h[3] > y1: return False
    return True

def auto_move(shot, focus):
    """the reference's grammar: dialogue singles hold still (all 24 singles in S13-S20 are static); wides and two-shots
    move at one constant slow rate - an establishing wide pushes in, a two-shot pushes in or (every other one) pulls out"""
    dur = shot.get('t1', 9) - shot.get('t0', 0); kind = shot['type']
    if kind in ('cu', 'mcu', 'ms') or dur < 2.0: return 'static'
    if kind == 'two': return 'pull' if int(shot.get('t0', 0) * 7) % 2 else 'push'
    return 'push'

def solve(shot):
    actors = [a for a in shot['actors'] if is_cam(a)]
    focus = [a for a in actors if a['role'] in shot['focus']] or actors
    kind = shot['type']
    if kind in ('wide', 'insert') or not focus:
        w = shot.get('w', 3840); cam0 = (shot.get('cx', 1920), shot.get('cy', 1080), w)
    else:
        hbs = [boxes(a)[0] for a in focus]; hh = max(b[3] - b[1] for b in hbs)
        U = [min(b[0] for b in hbs), min(b[1] for b in hbs), max(b[2] for b in hbs), max(b[3] for b in hbs)]
        if kind in VIEW:
            nh, hy = VIEW[kind]; vh = hh * nh; w = vh * 16 / 9
            cx = (U[0] + U[2]) / 2 + (0.03 * w if facing(focus[0]) == 'right' else -0.03 * w) * (len(focus) == 1)
            cy = (U[1] + U[3]) / 2 + vh * (0.5 - hy)
        else:
            w = max(hh * 5.0 * 16 / 9, (U[2] - U[0]) * 1.45); vh = w * 9 / 16
            cx = (U[0] + U[2]) / 2; cy = U[1] + vh * (0.5 - 0.17)
        cam0 = (cx, cy, min(w, 3840))
    if kind == 'insert': return cam0, cam0
    strict = kind != 'wide'; allp = [a for a in shot['actors'] if is_person(a)]
    if strict: actors = allp
    start = cam0
    for attempt in (0, 1):
      cam0 = start
      for _ in range(40):
          bad = cut_heads(cam0, actors, strict)
          if not bad and (kind == 'wide' or heads_in(cam0, focus, 0.02)): break
          x0, y0, x1, y1 = view_rect(cam0); opts = []
          for a in actors:
              if a['role'] not in bad: continue
              h, b = boxes(a); m = (x1 - x0) * M_EDGE
              opts += [h[0] - m - x0, h[2] + m - x1, h[2] + 4 - x0, h[0] - 4 - x1]
              if strict: opts += [b[0] - m * 0.4 - x0, b[2] + m * 0.4 - x1, b[2] + 4 - x0, b[0] - 4 - x1]
              if h[1] < y0 and (is_cam(a) or a in focus): cam0 = (cam0[0], cam0[1] - (y0 - h[1]) - m * 0.5, cam0[2])
          good = [d for d in opts if not cut_heads((cam0[0] + d, cam0[1], cam0[2]), actors, strict) and (kind == 'wide' or heads_in((cam0[0] + d, cam0[1], cam0[2]), focus, 0.02))]
          if good: cam0 = (cam0[0] + min(good, key=abs), cam0[1], cam0[2]); continue
          if cam0[2] >= 3840: break
          cam0 = (cam0[0], cam0[1] - cam0[2] * 0.02, min(3840, cam0[2] * 1.08))
      if not cut_heads(cam0, actors, strict) or not strict: break
      strict = False; actors = [a for a in shot['actors'] if is_cam(a)]          # cannot frame it clean: only heads must stay whole
    if kind in VIEW and focus:                                              # headroom: the top of the framed head near the top
        lim = {'cu': 0.08, 'mcu': 0.13, 'ms': 0.15}[kind]
        for _ in range(12):
            x0, y0, x1, y1 = view_rect(cam0); vh = y1 - y0; top = min(boxes(a)[0][1] for a in focus)
            if (top - y0) / vh <= lim + 0.02: break
            c2 = (cam0[0], cam0[1] + (top - y0) - lim * vh, cam0[2])
            if view_rect(c2)[1] - y0 < 2: c2 = (cam0[0], cam0[1], cam0[2] * 0.95)   # floor of the picture reached: go tighter
            if cut_heads(c2, actors, strict) or not heads_in(c2, focus, 0.0): break
            cam0 = c2
    mv = shot.get('move') or auto_move(shot, focus); w0 = cam0[2]
    if mv.startswith('to:'):                                                # zoom out / in to another framing of the same set
        c1 = solve(dict(shot, type=mv[3:], move='static', focus=shot.get('focus2', shot['focus'])))[0]
        f2 = [a for a in actors if a['role'] in shot.get('focus2', shot['focus'])] or focus
        for z in (1.0, 0.92, 0.85, 0.78, 0.72, 0.66, 0.60):                                  # no head may cross the edge during the move
            for d in sorted({0.0} | {s_ * k * 0.04 * c1[2] for k in range(1, 9) for s_ in (-1, 1)}, key=abs):
                c = (c1[0] + d, c1[1], c1[2] * z)
                if heads_in(c, f2, 0.0) and all(not cut_heads(lerp_cam(cam0, c, u), actors, strict) for u in np.linspace(0, 1, 13)):
                    return cam0, c
        return cam0, c1
    dur = max(1.0, shot.get('t1', 9) - shot.get('t0', 0))            # constant rate in %/s, as measured (pushes 0.6-3 %/s)
    cands = {'push': [max(0.80, 1 - r * dur) for r in (0.018, 0.012, 0.007)], 'pull': [min(1.22, 1 + r * dur) for r in (0.014, 0.009, 0.005)],
             'static': [1.0], 'gentle': [0.97, 0.985], 'creep': [0.93, 0.96]}.get(mv, [0.94])
    if mv in ('panL', 'panR'):
        s = -1 if mv == 'panL' else 1; cands1 = [(cam0[0] + s * w0 * f, cam0[1], w0) for f in (0.08, 0.05, 0.03)]
    elif mv in ('truckL', 'truckR'):                                        # slow sideways drift with a slight push
        s = -1 if mv == 'truckL' else 1; cands1 = [(cam0[0] + s * w0 * f, cam0[1], w0 * 0.97) for f in (0.05, 0.035, 0.02)] + [(cam0[0], cam0[1], w0 * 0.97)]
    else:
        fx, fy = (cam0[0], cam0[1])
        if kind != 'wide' and focus:
            hbs = [boxes(a)[0] for a in focus]; fx = sum((b[0] + b[2]) / 2 for b in hbs) / len(hbs); fy = min(b[1] for b in hbs) + 0.15 * w0 * 9 / 16
        cands1 = [(cam0[0] + (fx - cam0[0]) * (1 - z), cam0[1] + (fy - cam0[1]) * (1 - z), min(3840, w0 * z)) for z in cands]
    cam1 = cam0
    for c1 in cands1:
        if all(not cut_heads(lerp_cam(cam0, c1, u), actors, strict) for u in np.linspace(0, 1, 13)) and (kind == 'wide' or heads_in(c1, focus, 0.0)):
            cam1 = c1; break
    return cam0, cam1

# ---------------- shot plan ----------------
def S(set_, type_='wide', focus=(), at=None, w=1.0, **kw):
    return dict(set=set_, type=type_, focus=list(focus) if not isinstance(focus, str) else [focus], at=at, wt=w, **kw)
def talk(set_, pattern=None, at=None, w=1.0, **kw): return dict(talk=set_, pattern=pattern, at=at, wt=w, kw=kw)
def INS(kind, at=None, w=1.0, **kw): return S('_insert', 'insert', at=at, w=w, insert=dict(kind=kind, **kw))
def P(i, *beats): return (i, beats)
GREEN = (196, 236, 186)
COUGHS = []                                   # absolute times of Hariprasad's coughs (audio + body jerk)

def tadka_events(i, base):
    return {'red': (0.05, max(0.6, ph(i, 'gud') - base - 0.2)), 'gud': ph(i, 'gud') - base + 0.2, 'mirch': ph(i, 'gud') - base + 1.0,
            'ajwain': ph(i, 'ajwain') - base + 0.2, 'haldi': ph(i, 'ajwain') - base + 1.2}

PLAN = [
    # ===== Scene 1: hook =====
    P(0, S('sky', 'wide', w=1, title=True, c0=(2100, 1100, 3600), c1=(2000, 1000, 3200)),
         S('village12', 'wide', at='Poora mohalla', title=True, c0=(1920, 1180, 3840), c1=(1900, 1260, 3300)),
         S('lane', 'wide', at='Aur is ghar', c0=(1920, 1080, 3840), c1=(1800, 1040, 2600))),
    P(1, talk('window', ['mcu', 'ms'])),
    P(2, talk('window', ['ms', 'two', 'mcu'], listener='Shanti')),
    P(3, S('kitchen', 'wide'), S('kitchen', 'ms', 'Meera'), INS('kadhai', at='Uske haathon', steam=True, bg=(120, 74, 44)),
         S('kitchen', 'mcu', 'Meera', at='Lekin ye koi'), S('kitchen', 'wide', at='Ye wohi khichdi', move='pull'),
         S('kitchen', 'cu', 'Meera', at='Par aakhir', dark=True, shake=0.55)),
    # ===== Scene 2: Meera's village =====
    P(4, S('khet', 'wide', c0=(1700, 1150, 3400), c1=(2140, 1150, 3400)),
         S('hut_empty', 'wide', at='Uske ghar mein'), S('hut_empty', 'wide', at='Tha to sirf', c0=(2450, 1500, 2300), c1=(2600, 1550, 1900)),
         INS('masala', at='aur uski maa', bg=(130, 82, 48))),
    P(5, S('hut', 'cu', 'Maa', w=1.0), S('hut', 'two', ['Maa', 'Meera'], w=1.2), S('hut', 'mcu', 'Maa', w=1.0),
         S('hut_maa', 'cu', 'Maa', at='ye meri khaas', w=1.4), INS('masala_bowl', at='bhuni hui', bg=(130, 82, 48)),
         S('hut_maa', 'two', ['Maa', 'Meera'], at='Bas. Ye masala'), S('hut_maa', 'mcu', 'Maa', at='aur thand kabhi')),
    P(6, talk('hut_maa', ['ms', 'two'], listener='Maa')),
    P(7, talk('hut_maa', ['mcu', 'two', 'cu'], listener='Meera')),
    P(8, INS('dibbi', bg=GREEN, close=2.2), S('arrive', 'wide', at='Apne mayke', c0=(1920, 1080, 3840), c1=(1950, 980, 1500)),
         S('arrive', 'ms', 'Meera', at='sirf wohi')),
    # ===== Scene 3: sasural, pehli rasoi =====
    P(9, S('court3', 'wide'), S('court3', 'two', ['Kamla Devi', 'Riya'], at='Saas Kamla'), S('riya_room', 'wide', at='Riya ke kamre', c0=(2700, 950, 3000), c1=(2900, 880, 2500)),
         S('kambal', 'wide', at='Aur Meera ke kamre', c0=(2300, 1080, 3400), c1=(2800, 880, 2150))),
    P(10, talk('court3', ['ms', 'two'], listener='Riya')),
    P(11, talk('court3', ['ms', 'mcu'])),
    P(12, talk('court3', ['two', 'mcu'], listener='Riya')),
    P(13, S('kitchen', 'ms', 'Meera'), INS('tadka', at='Wahi secret', bg=(120, 74, 44), events={'red': (0.1, 1.5), 'gud': 1.8, 'mirch': 2.4, 'ajwain': 3.0, 'haldi': 3.6})),
    P(14, S('dine_men', 'wide', w=0.6), talk('dine_men', ['ms'])),
    P(15, talk('dine_men', ['two'], listener='Vikram')),
    P(16, talk('dine_men', ['mcu', 'ms'])),
    P(17, S('dine_all', 'wide', w=0.7), talk('dine_all', ['ms', 'two', 'mcu'], listener='Riya')),
    P(18, talk('dine_all', ['ms', 'two'], listener='Meera', faces={'Riya': 'right'})),
    P(19, S('dine_all', 'ms', 'Meera'), INS('dibbi', at='Usne apni dibbi', bg=GREEN, close=1.2),
          S('dine_all', 'ms', 'Hariprasad', at='Lekin sasur', acts={'Hariprasad': dict(eat=False)}, plates={0: 'plate_empty'}),
          S('dine_all', 'cu', 'Hariprasad', at='Aur unki aankhon', acts={'Hariprasad': dict(eat=False)}, plates={0: 'plate_empty'})),
    # ===== Scene 4: ration split, lock =====
    P(20, S('village12', 'wide', c0=(1700, 1250, 3300), c1=(2200, 1250, 3300)), S('riya_room', 'ms', 'Riya', at='Bijli ka bill'),
          S('court_ration', 'ms', 'Kamla Devi', at='Aur Kamla Devi')),
    P(21, talk('court_ration', ['wide', 'ms', 'two'], listener='Riya'),
          S('court_ration', 'two', ['Kamla Devi', 'Meera'], at='Aur Meera ko', faces={'Kamla Devi': 'left'}),
          S('court_ration', 'mcu', 'Kamla Devi', at='Gareeb ghar', faces={'Kamla Devi': 'left'})),
    P(22, talk('court_ration', ['mcu'])),
    P(23, talk('court_ration', ['mcu', 'ms'], shake=0.5)),
    P(24, talk('chopal_pair', ['two', 'ms'], listener='Neelam')),
    P(25, talk('chopal_pair', ['ms', 'two'], listener='Shanti')),
    P(26, S('bed_night', 'wide', c0=(2300, 950, 2600), c1=(2350, 900, 2000)), S('bed_night', 'ms', 'Meera', w=0.6),
          S('sick_night', 'ms', 'Hariprasad', at='Bahar thand', cough=[0.4, 2.2])),
    P(27, talk('sick_night', ['ms', 'mcu'], cough=[0.05])),
    P(28, talk('bed_night', ['ms', 'mcu', 'cu'])),
    # ===== Scene 5: midnight khichdi =====
    P(29, S('kamla_sleep', 'wide', c0=(1300, 950, 2700), c1=(1150, 1000, 2200), zzz=True), S('bed_night', 'ms', 'Meera', at='Meera ne apni'),
          INS('dibbi', at='dibbi nikali', bg=GREEN, open_=1.0, w=0.8), S('yard', 'wide', at='Usne angithi'), S('yard', 'ms', 'Meera', at='aangan ke kone')),
    P(30, S('yard', 'ms', 'Meera'), INS('tadka', at='Adrak laal', bg=(120, 74, 44), ev_turn=30), S('yard', 'mcu', 'Meera', at='Bas, khichdi')),
    P(31, S('riya_wake', 'wide', c0=(1500, 1000, 3000), c1=(1450, 1000, 2600), acts={'Kamla Devi': dict(sleep=True)}),
          talk('riya_wake', ['ms'], at='Mummy ji', acts={'Kamla Devi': dict(sleep=True)})),
    P(32, talk('riya_wake', ['two', 'ms'], listener='Riya', focus_override=['Kamla Devi', 'Riya'])),
    P(33, talk('riya_wake', ['ms', 'two'], listener='Kamla Devi')),
    P(34, S('yard_conf', 'wide', w=0.5), talk('yard_conf', ['ms', 'two'], listener='Meera')),
    P(35, talk('yard_conf', ['two', 'mcu', 'ms'], listener='Kamla Devi')),
    P(36, talk('yard_hari', ['ms', 'mcu'], cough=[0.05, 3.0])),
    P(37, S('yard_hari', 'ms', 'Kamla Devi'), S('yard_hari', 'cu', 'Kamla Devi', at='Kal se tum'),
          S('yard_hari', 'cu', 'Meera', at='Khana Riya', acts={'Meera': dict(worried=True, tears=True, freeze=0)})),
    P(38, S('yard_hari', 'cu', 'Meera', acts={'Meera': dict(worried=True, tears=True, freeze=0)}),
          INS('dibbi', at='Lekin usne', bg=GREEN, lid=1.0), S('yard_hari', 'ms', 'Meera', at='Secret abhi', acts={'Meera': dict(hold=dict(kind='dibbi', w=0.085))})),
    # ===== Scene 6: crisis =====
    P(39, S('village12', 'wide', c0=(2300, 1250, 3300), c1=(1700, 1250, 3300)), S('thela_empty', 'wide', at='Pehli'), S('thela_empty', 'ms', 'Rohan', at='woh thele pe'),
          S('riya_room', 'ms', 'Riya', at='Dusri'), S('riya_room', 'wide', at='Riya ke heater', c0=(2900, 950, 2800), c1=(3050, 900, 2300)),
          S('sick_day', 'ms', 'Hariprasad', at='Teesri', cough=[0.3, 2.0]), S('sick_doc', 'two', ['Doctor', 'Hariprasad'], at='doctor ne kaha'),
          S('sick_doc', 'ms', 'Doctor', at='unhe thand')),
    P(40, S('dining6', 'wide', w=0.5), talk('dining6', ['ms'])),
    P(41, talk('dining6_r', ['ms', 'two'], listener='Rohan')),
    P(42, talk('dining6', ['mcu'])),
    P(43, talk('dining6', ['ms', 'mcu'])),
    P(44, talk('dining6', ['mcu', 'ms'])),
    P(45, talk('dining6', ['two', 'mcu'], listener='Simran', shake=0.4)),
    P(46, talk('riya_phone', ['ms', 'two'], listener='Kamla Devi')),
    P(47, S('riya_phone', 'two', ['Riya', 'Kamla Devi']), S('riya_phone', 'ms', 'Riya', at='Delivery wale'), S('lane', 'wide', at='thand aur kohre'),
          S('sick_day', 'ms', 'Hariprasad', at='Aur ghar mein', cough=[0.5]), S('riya_phone', 'ms', 'Kamla Devi', at='Riya ka mehenga'),
          S('bed_day', 'ms', 'Meera', at='Aur Meera')),
    # ===== Scene 7: Riya steals the dibbi =====
    P(48, S('theft', 'wide', c0=(1900, 1000, 3000), c1=(1700, 1000, 2500)), S('theft', 'ms', 'Riya', at='Usne socha')),
    P(49, talk('kitchen_night', ['ms', 'mcu'])),
    P(50, S('riya_cook', 'wide', c0=(2750, 1250, 2700), c1=(2850, 1250, 2300)), S('riya_cook', 'ms', 'Riya', at='Par usne'),
          INS('tadka', at='Gud ki jagah', bg=(70, 48, 36), events={'red': (0.1, 0.3), 'gud': 0.8, 'mirch': 1.5, 'ajwain': 2.6, 'haldi': 3.2}),
          INS('kadhai_burnt', at='Khichdi kadwi', bg=(70, 48, 36), blacksmoke=True), S('riya_cook_smoke', 'wide', at='Poora ghar', move='pull')),
    P(51, talk('dine_taste', ['ms', 'two'], listener='Riya')),
    P(52, talk('dine_taste', ['mcu'])),
    P(53, talk('window_smoke', ['mcu', 'two'], listener='Neelam')),
    P(54, talk('window_smoke', ['ms', 'mcu'])),
    P(55, S('court_simran', 'wide')),
    P(56, talk('court_simran', ['ms', 'two', 'mcu', 'ms', 'two', 'cu'], listener='Kamla Devi')),
    # ===== Scene 8: winter mela =====
    P(57, S('mela_crowd', 'wide', c0=(1300, 1080, 2600), c1=(2540, 1080, 2600), w=1.6), S('mela_crowd', 'wide', at='Mohalle ki', c0=(3000, 1150, 2000), c1=(3100, 1150, 1800)),
          S('court_kr', 'two', ['Kamla Devi', 'Riya'], at='Kamla Devi ne')),
    P(58, talk('court_kr', ['ms'])),
    P(59, talk('court_kr', ['ms'])),
    P(60, S('mela_riya', 'ms', 'Riya'), S('mela_crowd', 'wide', at='Kisi ne', c0=(1920, 1080, 3840), c1=(1920, 1100, 3400)),
          S('mela_meera', 'wide', at='Tabhi ek'), S('mela_meera', 'ms', 'Meera', at='Meera chhup')),
    P(61, talk('mela_meera', ['ms', 'two'], listener='Meera')),
    P(62, talk('mela_meera', ['ms', 'mcu'])),
    P(63, S('mela_buy', 'wide', c0=(2300, 1080, 3000), c1=(2200, 1050, 2600)), INS('money', at='Kisi ne 20', bg=(120, 74, 44)),
          S('mela_buy', 'ms', 'Meera', at='Shaam tak'), S('mela_buy', 'wide', at='Aur logon')),
    P(64, talk('mela_buy', ['mcu'])),
    P(65, talk('mela_buy', ['ms', 'two'], listener='Meera')),
    P(66, S('mela_kamla', 'ms', 'Kamla Devi'), S('mela_kamla', 'mcu', 'Kamla Devi', at='Uske haath'), INS('kadhai_empty', at='Meera ki khaali', bg=(120, 74, 44))),
    # ===== Scene 9: apology, the thela =====
    P(67, S('apology', 'wide', c0=(2300, 1000, 3000), c1=(2350, 1000, 2400)), INS('dibbi', at='Uske haath', bg=GREEN, lid=1.0)),
    P(68, talk('apology', ['ms', 'two', 'mcu', 'two'], listener='Meera')),
    P(69, talk('apology', ['mcu'])),
    P(70, S('family', 'wide', w=0.3), talk('family', ['ms', 'two', 'mcu'], listener='Meera')),
    P(71, talk('family', ['mcu'])),
    P(72, talk('family', ['ms', 'two', 'mcu'], listener='Meera')),
    P(73, talk('family', ['ms', 'mcu'])),
    P(74, talk('family', ['ms', 'wide'])),
    P(75, S('thela', 'wide', c0=(1700, 1150, 3000), c1=(1600, 1150, 2700)), S('thela', 'ms', 'Meera', at='Dusri'),
          S('thela', 'wide', at='Bijli ka bill', c0=(1500, 1150, 3000), c1=(1650, 1150, 3000)), S('thela', 'two', ['Rohan', 'Meera'], at='Rohan ko'),
          S('thela', 'two', ['Riya', 'Meera'], at='Aur Riya')),
    # ===== Scene 10: moral =====
    P(76, S('village12', 'wide', c0=(1920, 1180, 3840), c1=(1900, 1250, 3300)), S('yard', 'wide', at='Kami to'), S('riya_room', 'ms', 'Riya', at='Thand har'),
          S('yard', 'ms', 'Meera', at='kisi ghar mein sigdi'), S('family', 'wide', at='Lekin jo ghar')),
    P(77, S('thela', 'wide', c0=(1700, 1150, 3000), c1=(1600, 1150, 2700)), S('thela', 'ms', 'Meera', at='Comment', endcard=True)),
]

ALT = {'ms': ('mcu', 'cu', 'wide'), 'mcu': ('cu', 'ms', 'wide'), 'cu': ('mcu', 'ms'), 'two': ('mcu', 'ms', 'cu'), 'wide': ('ms', 'mcu')}
def is_jump(a_, b_):
    """two framings too alike to cut between: under 25% change in size and the centre moved under 15% of the frame"""
    r = b_[2] / a_[2]; return 0.80 < r < 1.25 and math.hypot(b_[0] - a_[0], b_[1] - a_[1]) < 0.15 * min(a_[2], b_[2])

def two_gap(sh):
    """empty space between the two framed heads, as a fraction of the frame width"""
    fa = [a for a in sh['actors'] if a['role'] in sh['focus'][:2]]
    if len(fa) < 2: return 0.0
    hb = sorted((boxes(a)[0] for a in fa), key=lambda b: b[0]); x0, _, x1, _ = view_rect(sh['cam0'])
    return max(0.0, hb[1][0] - hb[0][2]) / (x1 - x0)

USE_OTS = False      # the reference never uses over-the-shoulder or foreground-listener framings (checked in all 37 S clips)
def make_ots(sh, S_, L_):
    """over-the-shoulder: the speaker in a medium close-up on one third, the listener cheated large into the near
    foreground on the other side (head and shoulder in frame, soft and a little darker). Standing listeners only."""
    acts = {a['role']: a for a in sh['actors'] if is_person(a)}
    if S_ not in acts or L_ not in acts or acts[L_]['mode'] != 'stand' or 'clip_y' in acts[L_] or acts[S_]['mode'] == 'lie': return False
    Sa, La = acts[S_], acts[L_]; side = -1 if La['x'] < Sa['x'] else 1          # listener's side of the frame
    rest = [a for a in sh['actors'] if a is not La]
    c0, c1 = solve(dict(sh, actors=rest, type='mcu', focus=[S_], move='gentle')); hS = boxes(Sa)[0]; hcx = (hS[0] + hS[2]) / 2
    def place(c):
        x0, y0, x1, y1 = view_rect(c); want = x0 + (0.5 - side * 0.16) * (x1 - x0)
        return (c[0] + hcx - want, c[1], c[2])
    c0, c1 = place(c0), place(c1)
    for c in (c0, c1):
        x0, y0, x1, y1 = view_rect(c)
        if not (x0 + 0.04 * (x1 - x0) < hS[0] and hS[2] < x1 - 0.04 * (x1 - x0)) or cut_heads(c, rest, True): return False
    x0, y0, x1, y1 = view_rect(c0); w, vh = x1 - x0, y1 - y0
    hL = boxes(La)[0]; k = 1.30 * (hS[3] - hS[1]) / max(1.0, hL[3] - hL[1])
    F = dict(La, H=La['H'] * k, fg=True, z=1e7, face='right' if side < 0 else 'left', x=0.0, floor=0.0)
    for key in ('path', 'dx', 'walk', 'hold', 'hold_from', 'hold_until', 'clip_y'): F.pop(key, None)
    hf = boxes(F)[0]
    F['x'] = (x0 + 0.5 * w + side * 0.40 * w) - (hf[0] + hf[2]) / 2
    F['floor'] = y0 + 0.24 * vh - hf[1]
    zx0, zx1 = (x0, x0 + 0.36 * w) if side < 0 else (x1 - 0.36 * w, x1)    # nobody else's head behind the foreground figure
    for a in rest:
        if is_person(a) and a is not Sa:
            h = boxes(a)[0]
            if h[2] > zx0 and h[0] < zx1 and h[3] > y0 and h[1] < y1: return False
    sh.update(actors=rest + [F], type='ots', focus=[S_, L_], cam0=c0, cam1=c1)
    return True

def turn_windows():
    st = [max(0.0, t['t0'] - 0.12) for t in TJ]; st[0] = 0.0
    return [(st[i], st[i + 1] if i + 1 < len(st) else TOTAL) for i in range(len(TJ))]

def resolve_beats(i, beats, a, b):
    """start time of every beat: phrase anchors are fixed, the others share the time between anchors by weight"""
    st = [None] * len(beats)
    for k, bt in enumerate(beats):
        if k == 0: st[k] = a
        elif isinstance(bt.get('at'), str): st[k] = max(a + 0.4, min(b - 0.4, ph(i, bt['at'])))
        elif isinstance(bt.get('at'), (int, float)): st[k] = a + bt['at']
    fixed = [k for k in range(len(beats)) if st[k] is not None] + [len(beats)]; st.append(b)
    for f0, f1 in zip(fixed, fixed[1:]):
        t0, t1 = st[f0], st[f1]; ws = [beats[k]['wt'] for k in range(f0, f1)]; tot = sum(ws); t = t0
        for k, wv in zip(range(f0, f1), ws): st[k] = t; t += (t1 - t0) * wv / tot
    return [(st[k], st[k + 1]) for k in range(len(beats))]

MAX_ZOOM = 0.04      # 4 %/s: the reference's wides push at 0.6-4 %/s (one dramatic x1.96 push in 37 clips)
SINGLE = ('cu', 'mcu', 'ms')
def build_shots():
    win = turn_windows(); shots = []
    for i, beats in PLAN:
        a, b = win[i]; who = TJ[i]['who']; specs = []
        for (s0, s1), bt in zip(resolve_beats(i, beats, a, b), beats):
            if 'talk' in bt:
                pat = bt['pattern'] or ['ms']; kw = bt['kw']; dur = s1 - s0
                n = max(1, min(len(pat), int(round(dur / 5.0)))) if len(pat) > 1 else 1
                segs = []                                    # one setup per speaker: two singles of him in a row are one shot
                for k in range(n):
                    typ = pat[k % len(pat)]
                    if segs and typ in SINGLE and segs[-1][0] in SINGLE: segs[-1][2] = k + 1
                    else: segs.append([typ, k, k + 1])
                for k, (typ, ka, kb) in enumerate(segs):
                    foc = kw.get('focus_override') or ([who] + ([kw['listener']] if typ in ('two', 'ots') and kw.get('listener') else []))
                    sp = dict(set=bt['talk'], type=typ, focus=foc, t0=s0 + dur * ka / n, t1=s0 + dur * kb / n, listener=kw.get('listener'))
                    for key in ('acts', 'faces'):
                        if key in kw: sp[key] = kw[key]
                    if kw.get('shake') and k == 0: sp['shake'] = kw['shake']
                    if kw.get('cough') and k == 0: sp['cough'] = kw['cough']
                    specs.append(sp)
            else: specs.append(dict(bt, t0=s0, t1=s1))
        for sp in specs:
            sh = copy.deepcopy(SETS[sp['set']]) if sp['set'] != '_insert' else dict(bg=shots[-1]['bg'] if shots else 'sky_jungal')
            sh.update(t0=sp['t0'], t1=sp['t1'], type=sp['type'], focus=sp['focus'], turn=i, who=who, setname=sp['set'], listener=sp.get('listener'))
            if sp['set'] == 'thela': sh['actors'] = thela_actors([win[75][0] + 1.0, win[75][0] + 23.0, win[77][0] + 0.5])
            sh.setdefault('actors', [])
            if sp.get('endcard'):                                            # a clean end card: nobody walks through it
                sh['actors'] = [a for a in sh['actors'] if not ('path' in a and a['path'][0][0] < sh['t1'] and a['path'][-1][0] > sh['t0'])]
            for key in ('move', 'cx', 'cy', 'title', 'endcard', 'dark', 'shake', 'insert', 'c0', 'c1', 'zzz', 'cough', 'blacksmoke'):
                if key in sp: sh[key] = sp[key]
            hz = HZ.get(sh['bg'].split('@')[0], 700)
            for a in sh['actors']:
                if 'H' not in a:
                    depth = a.get('depth', a['floor'])
                    f = ROLE_H.get(a['role'], 1.0) if is_person(a) else a.get('hf', 0.98)
                    a['H'] = f * (depth - hz) / 0.92
                if is_person(a):
                    a.update(sp.get('acts', {}).get(a['role'], {}))
                    if a['role'] in sp.get('faces', {}): a['face'] = sp['faces'][a['role']]
            for k, kind in sp.get('plates', {}).items():
                [p for p in sh['actors'] if p['role'] == '_prop'][k]['kind'] = kind
            if 'cough' in sh: COUGHS.extend(sh['t0'] + c for c in sh['cough'])
            shots.append(sh)
    prev = None
    for sh in shots:
        if 'c0' in sh: sh['cam0'] = sh['c0']; sh['cam1'] = sh.get('c1', sh['c0'])
        else: sh['cam0'], sh['cam1'] = solve(sh); fix_low_single(sh)
        fix_jump(prev, sh, None); prev = sh
        if sh.get('shake'): sh['shake'] = (sh['t0'] + 0.15, sh['t0'] + 0.15 + sh['shake'], 8)
        if sh.get('dark'): sh['dark'] = (sh['t0'] + 0.3, 0.42)
        ins = sh.get('insert')
        if ins and ins['kind'] == 'tadka' and 'ev_turn' in ins: ins['events'] = tadka_events(ins['ev_turn'], sh['t0'])
    for k, sh in enumerate(shots):                                          # over-the-shoulder angles for dialogue
        if 'c0' in sh or sh['who'] == 'Narrator' or sh['type'] == 'insert': continue
        p_ = shots[k - 1] if k else None; L = sh.get('listener') or (sh['focus'][1] if len(sh['focus']) > 1 else None)
        after_ots = p_ is not None and p_['type'] == 'ots' and p_['setname'] == sh['setname']
        want = USE_OTS and (sh['type'] == 'ots' or (not after_ots and ((sh['type'] == 'two' and two_gap(sh) > 0.40) or sh['type'] == 'ms')))
        if not (want and L and make_ots(sh, sh['who'], L)) and sh['type'] == 'ots': sh['type'] = 'two'; sh['cam0'], sh['cam1'] = solve(sh)
    for k in range(1, len(shots)):                                         # the new angles must not make jump cuts either
        p_, sh = shots[k - 1], shots[k]
        if sh['type'] == 'ots' and p_['type'] != 'ots': fix_jump(shots[k - 2] if k > 1 else None, p_, sh)
        else: fix_jump(p_, sh, shots[k + 1] if k + 1 < len(shots) else None)
    for sh in shots:                                                       # no zoom faster than the reference's pushes
        d = max(1e-3, sh['t1'] - sh['t0']); r = abs(math.log(sh['cam0'][2] / sh['cam1'][2])) / d
        if r > MAX_ZOOM and not sh.get('fast'): sh['cam1'] = lerp_cam(sh['cam0'], sh['cam1'], MAX_ZOOM / r)
    return shots

HEAD_TOP = {'cu': 0.08, 'mcu': 0.13, 'ms': 0.15}
def head_top(sh, cam):
    foc = [a for a in sh['actors'] if a['role'] in sh['focus']]
    if not foc: return 0.0
    x0, y0, x1, y1 = view_rect(cam); return (min(boxes(a)[0][1] for a in foc) - y0) / (y1 - y0)

def fix_low_single(sh):
    """a single of someone sitting on the floor among standing people cannot be centred: the camera reaches the bottom of
    the plate and the head ends up low in an empty frame. Go tighter if that frames clean, else make it the two-shot of the
    seated speaker and the listener (or the nearest person)"""
    if sh['type'] not in HEAD_TOP or head_top(sh, sh['cam0']) <= HEAD_TOP[sh['type']] + 0.10: return
    for alt in {'ms': ('mcu', 'cu'), 'mcu': ('cu',), 'cu': ()}[sh['type']]:
        c = solve(dict(sh, type=alt))
        if not cut_heads(c[0], sh['actors'], True) and head_top(sh, c[0]) <= HEAD_TOP[alt] + 0.05:
            sh.update(type=alt, cam0=c[0], cam1=c[1]); return
    me = [a for a in sh['actors'] if a['role'] in sh['focus']][0]; hm = boxes(me)[0]
    others = [a for a in sh['actors'] if is_person(a) and is_cam(a) and a is not me]
    if not others: return
    L = sh.get('listener'); pick = [a for a in others if a['role'] == L] or sorted(others, key=lambda a: abs(boxes(a)[0][0] - hm[0]))
    foc = [me['role'], pick[0]['role']]; c = solve(dict(sh, type='two', focus=foc))
    sh.update(type='two', focus=foc, cam0=c[0], cam1=c[1])

def fix_jump(prev, sh, nxt):
    """a cut must change the picture: when sh is framed too much like its neighbour (prev or nxt), give it another size"""
    def jumps(c):
        return any(o and o['setname'] == sh['setname'] and o['type'] != 'insert' and is_jump(o['cam1'] if o is prev else o['cam0'], c[0] if o is prev else c[1]) for o in (prev, nxt))
    if 'c0' in sh or sh['type'] not in ALT or not jumps((sh['cam0'], sh['cam1'])): return
    for alt in ALT[sh['type']]:
        foc = sh['focus'] if alt == 'two' else sh['focus'][:1]
        if (alt == 'two' and len(foc) < 2) or (alt != 'wide' and not foc): continue
        c = solve(dict(sh, type=alt, focus=foc))
        if alt in HEAD_TOP and head_top(dict(sh, focus=foc), c[0]) > HEAD_TOP[alt] + 0.10: continue
        if not jumps(c) and not cut_heads(c[0], sh['actors'], alt != 'wide'):
            sh.update(type=alt, focus=foc, cam0=c[0], cam1=c[1]); return

SHOTS = build_shots()
TITLE_END = max(s['t1'] for s in SHOTS if s.get('title'))
SCENE_START = [min(i for i, t in enumerate(TJ) if t['scene'] == s) for s in sorted({t['scene'] for t in TJ})]
WIN = turn_windows()
def dip(c):
    """the reference's dip to black at a change of place or time: 14 frames down, one black frame, 14 frames up"""
    c = math.ceil(c * FPS - 1e-6) / FPS; e = 1e-4
    return [(c - 15 / FPS - e, c - 1 / FPS - e, 'out'), (c - 1 / FPS - e, c + 14 / FPS - e, 'in')]
def dip_cuts():
    cuts = [s['t0'] for s in SHOTS[1:] if s['t0'] in {WIN[i][0] for i in SCENE_START[1:]}]
    last = None
    for s in SHOTS:
        if s['type'] == 'insert': continue
        if last is not None and s['bg'] != last['bg'] and s['t0'] - last['t0'] > 0: cuts.append(s['t0'])
        last = s
    out = [0.0]                                                            # (the opening fade-in counts as one)
    for c in sorted(set(cuts)):
        if c - out[-1] > 3.0: out.append(c)                                # dips closer than 3 s: hard cut instead
    return out[1:]
def open_wide(cuts):
    """the reference opens almost every place, after its dip to black, on a two-shot or wide that pushes in: a dialogue
    single right after a dip becomes the two-shot of the speaker and the nearest other person there (or the set's wide)"""
    for c in cuts:
        k = next((k for k, s in enumerate(SHOTS) if abs(s['t0'] - c) < 0.06), None)
        if k is None: continue
        sh = SHOTS[k]
        if sh['type'] not in ('ms', 'mcu', 'cu') or 'c0' in sh or sh['t1'] - sh['t0'] < 3.0: continue
        cam = [a for a in sh['actors'] if is_cam(a)]; me = next((a for a in cam if a['role'] == sh['focus'][0]), None)
        others = sorted((a for a in cam if me and a is not me), key=lambda a: abs(a['x'] - me['x']))
        for typ, foc in ((('two', [me['role'], others[0]['role']]),) if others else ()) + (('wide', []),):
            c_ = solve(dict(sh, type=typ, focus=foc, move='push'))
            if not cut_heads(c_[0], sh['actors'], typ != 'wide'):
                sh.update(type=typ, focus=foc or sh['focus'], cam0=c_[0], cam1=c_[1], move='push'); break
        nx = SHOTS[k + 1] if k + 1 < len(SHOTS) else None
        if nx: fix_jump(sh, nx, SHOTS[k + 2] if k + 2 < len(SHOTS) else None)
open_wide(dip_cuts())
FADES = [(0.0, 0.5, 'in'), (TOTAL - 1.5, TOTAL, 'out')]
for c in dip_cuts(): FADES += dip(c)
# the doctor speaks the narrator's line "Babuji ko garam, halka khana chahiye ..."
TURNS['Doctor'] = [[ph(39, 'doctor ne kaha') + 0.6, TJ[39]['t1']]]

cfg = types.ModuleType('kfull'); cfg.AUDIO = VO; cfg.T0, cfg.T1 = 0.0, TOTAL; cfg.PARTS = FLA; cfg.BGS = STORY_BGS
cfg.TURNS = TURNS; cfg.SHOTS = SHOTS; cfg.FADES = FADES; cfg.EASE = lin

def actor_state(story, a, f, t):
    role = a['role']; c = CAST[role]; idle, talk_ = poses_of(a)
    if a['mode'] == 'lie': talk_ = None
    pose, pf = idle, None
    for s, e in TURNS.get(role, []):
        if talk_ and s - 0.15 <= t < e + 0.25:
            n = MET[f"{c['rig']}|{talk_}"]['frames']; pose, pf = talk_, int((t - (s - 0.15)) * FPS) % n; break
    if pf is None: pf = (f + zlib.crc32(role.encode()) % 50) % MET[f"{c['rig']}|{idle}"]['frames']
    if 'freeze' in a: pose, pf = idle, a['freeze']
    if a['mode'] == 'stand' and 'hold' in c and holding(a, t): pose, pf = c['hold']       # arm out, object on the open palm
    if a['mode'] == 'lie': pf = 0
    seq = story.mouths.get(role); mouth = mouth_key(seq, f) if seq else 0
    b = blink_state(f, zlib.crc32(role.encode()) % 40, period=40); eye = 'closed' if b == 'closed' else ('half' if b in ('lid45', 'lid80') else 'open')
    if a.get('sleep'): eye, mouth = 'closed', 0
    return c['rig'], pose, pf, mouth, eye

_PTS = {}
def _mask(path):
    a = np.asarray(Image.open(path).getchannel('A')) > 128; rows = np.where(a.any(1))[0]; return a, rows.min(), rows.max()

def palm_grip(path, native):
    """where a held object sits in the open hand of an arm-out pose, in pose pixels of the unflipped image: the rest point
    (x, y) is the lowest point of the hand's top outline between the fingertips and the thumb (the cupped palm, not the
    thumb tip), and rect is the hand (fingers + thumb) that is drawn again in front of the object so the hand grips it"""
    k = ('grip', path)
    if k not in _PTS:
        a, top, bot = _mask(path); h = bot - top; r0, r1 = top + int(0.25 * h), top + int(0.70 * h)
        band = a[r0:r1]; cols = np.where(band.any(0))[0]
        sg = 1 if native == 'left' else -1; ext = cols.min() if native == 'left' else cols.max()
        def top_at(d):
            c = int(round(ext + sg * d)); col = band[:, c] if 0 <= c < a.shape[1] else np.zeros(1, bool); r = np.where(col)[0]
            return (r0 + r.min()) if len(r) else None
        ds = np.arange(0.0, 0.085 * h, 1.0); tops = [top_at(d) for d in ds]
        th = [(t_, d) for t_, d in zip(tops, ds) if t_ is not None and 0.02 * h <= d <= 0.075 * h]
        thumb_y, thumb_d = min(th) if th else (r0, 0.05 * h)
        mid = (0.012 * h + thumb_d) / 2                                   # the middle of the palm, between fingertips and thumb
        va = [(t_, d) for t_, d in zip(tops, ds) if t_ is not None and abs(d - mid) <= 0.012 * h]
        rest_y, rest_d = (max(t_ for t_, _ in va), mid) if va else (thumb_y, thumb_d * 0.6)
        x_tip, x_th = ext, ext + sg * (thumb_d + 0.02 * h)
        rect = (min(x_tip, x_th) - 4, thumb_y - 6, max(x_tip, x_th) + 4, rest_y + 0.035 * h)
        _PTS[k] = (float(ext + sg * rest_d), float(rest_y), tuple(float(v) for v in rect))
    return _PTS[k]

def palm_point(path, native):
    x, y, _ = palm_grip(path, native); return x, y

def seat_point(path, native):
    """under the hips of a sitting pose (where the stool's top is): (x, y) in pose pixels (unflipped image)"""
    k = ('seat', path)
    if k not in _PTS:
        a, top, bot = _mask(path); h = bot - top
        band = a[top + int(0.45 * h):top + int(0.72 * h)]; cols = np.where(band.any(0))[0]
        back = cols.max() if native == 'left' else cols.min()
        cx = back - 0.10 * h if native == 'left' else back + 0.10 * h
        col = a[top:top + int(0.80 * h), int(cx)]; r = np.where(col)[0]
        _PTS[k] = (float(cx), float(top + (r.max() if len(r) else 0.6 * h)))
    return _PTS[k]

WSS = 2.0                                                              # world-space props are drawn at 2 px per world px
WOOD, WOOD_D, WOOD_L, INK = (146, 88, 44), (108, 62, 30), (178, 116, 62), (58, 32, 16)
CLOTH, CLOTH_D, CLOTH_L, BORDER = (238, 226, 198), (214, 198, 166), (248, 240, 220), (150, 34, 40)

def dining_chair(a):
    """the back of a wooden village dining chair seen from the front (the seat and legs are hidden by the table):
    two posts with turned knobs, a curved top rail and a lower slat. Returns (image, dx, dy) of its top left corner
    relative to (x, floor)"""
    H = a['H']; k = WSS; w, top = 0.36 * H, 0.70 * H; pw, lw = 0.05 * H, max(2.0, 0.006 * H * k)
    W, Hh = int((w + 0.08 * H) * k), int(top * k)
    im = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = W / 2; X = lambda v: cx + v * k; Y = lambda v: (top - v) * k            # v: height above the floor
    for sx in (-1, 1):                                                      # posts from the floor to the knob
        px = X(sx * (w / 2 - pw / 2))
        d.rounded_rectangle([px - pw * k / 2, Y(0.64 * H), px + pw * k / 2, Y(0.0)], radius=pw * k * 0.3, fill=WOOD, outline=INK, width=int(lw))
        d.rectangle([px - pw * k / 2 + lw, Y(0.64 * H), px - pw * k / 6, Y(0.0) - lw], fill=WOOD_L)
        r = 0.032 * H * k; d.ellipse([px - r, Y(0.66 * H) - r * 1.2, px + r, Y(0.66 * H) + r * 0.8], fill=WOOD, outline=INK, width=int(lw))
        d.ellipse([px - r * 0.45, Y(0.66 * H) - r * 0.8, px, Y(0.66 * H) - r * 0.2], fill=WOOD_L)
    for (yt, hh, bow) in ((0.62 * H, 0.085 * H, 0.025 * H), (0.47 * H, 0.045 * H, 0.012 * H)):   # top rail and slat, bowed
        xs = np.linspace(-w / 2 + pw * 0.6, w / 2 - pw * 0.6, 24)
        up = [(X(x), Y(yt + bow * (1 - (2 * x / w) ** 2))) for x in xs]; dn = [(X(x), Y(yt - hh + bow * (1 - (2 * x / w) ** 2))) for x in xs[::-1]]
        d.polygon(up + dn, fill=WOOD, outline=INK, width=int(lw))
        d.line([(X(x), Y(yt - hh * 0.75 + bow * (1 - (2 * x / w) ** 2))) for x in xs], fill=WOOD_D, width=int(lw * 1.5))
    d.rectangle([X(-w / 2), Y(0.29 * H), X(w / 2), Y(0.25 * H)], fill=WOOD_D, outline=INK, width=int(lw))     # seat edge
    return im, -W / 2 / k, -top

def dining_table(a):
    """a dining table under a tablecloth that reaches the floor, seen from the front and a little above: the cloth top
    (a trapezoid, the front edge closer), a front drape with soft folds and a maroon border, the side drapes. Returns
    (image, world x, world y) of its top left corner"""
    k = WSS; H = a['H']; xb0, xb1, ytb, ytf, back, front = a['x0'], a['x1'], a['ytb'], a['ytf'], a['back'], a['front']
    fl = 0.035 * (xb1 - xb0); xf0, xf1 = xb0 - fl, xb1 + fl; hem_f, hem_b = front - 0.012 * H, back - 0.012 * H
    wx, wy = xf0 - 0.05 * H, ytb - 0.02 * H; W, Hh = int((xf1 - xf0 + 0.10 * H) * k), int((front + 0.06 * H - wy) * k)
    im = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); P = lambda x, y: ((x - wx) * k, (y - wy) * k); lw = max(2, int(0.005 * H * k))
    sh = Image.new('L', (W, Hh), 0); ImageDraw.Draw(sh).ellipse([*P(xf0 - 0.02 * H, front - 0.035 * H), *P(xf1 + 0.02 * H, front + 0.03 * H)], fill=110)
    im.paste((40, 22, 10, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(0.02 * H * k)))
    d = ImageDraw.Draw(im)
    def hem(xa, xb, y, n=14, amp=0.010 * H):                              # a softly scalloped lower edge, right to left
        xs = np.linspace(xb, xa, n * 8); return [P(x, y + amp * abs(math.sin(math.pi * (x - xa) / ((xb - xa) / n)))) for x in xs]
    for (xb_, xf_) in ((xb0, xf0), (xb1, xf1)):                            # side drapes, in shade
        d.polygon([P(xb_, ytb), P(xf_, ytf), P(xf_, hem_f), P(xb_, hem_b)], fill=CLOTH_D, outline=INK, width=lw)
    front_poly = [P(xf0, ytf), P(xf1, ytf)] + hem(xf0, xf1, hem_f)
    d.polygon(front_poly, fill=CLOTH)
    fold = Image.new('RGBA', im.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(fold)     # soft vertical folds
    n = max(6, int((xf1 - xf0) / (0.11 * H)))
    for j in range(n):
        x = xf0 + (j + 0.5) * (xf1 - xf0) / n
        fd.polygon([P(x - 0.010 * H, ytf + 0.03 * H), P(x + 0.010 * H, ytf + 0.03 * H), P(x + 0.022 * H, hem_f), P(x - 0.022 * H, hem_f)], fill=CLOTH_D + (150,))
    fold = fold.filter(ImageFilter.GaussianBlur(0.012 * H * k)); mask = Image.new('L', im.size, 0); ImageDraw.Draw(mask).polygon(front_poly, fill=255)
    im.paste(Image.alpha_composite(im, fold), (0, 0), mask); d = ImageDraw.Draw(im)
    bt = 0.045 * H                                                          # maroon border above the hem, a thin line under the edge
    d.polygon([P(xf0, hem_f - bt - 0.02 * H), P(xf1, hem_f - bt - 0.02 * H)] + hem(xf0, xf1, hem_f - 0.02 * H, amp=0.006 * H), fill=BORDER)
    d.line([P(xf0, ytf + 0.035 * H), P(xf1, ytf + 0.035 * H)], fill=BORDER, width=int(lw * 2))
    d.polygon(front_poly, outline=INK, width=lw)
    d.polygon([P(xb0, ytb), P(xb1, ytb), P(xf1, ytf), P(xf0, ytf)], fill=CLOTH_L, outline=INK, width=lw)     # the top
    return im, wx, wy

def recolor(im, deg):
    """rotate the hue of clothes (saturated, non-skin pixels) so an extra does not look like a cast member"""
    if not deg: return im
    hsv = np.array(im.convert('RGB').convert('HSV')).astype(np.int16); h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    skin = ((h < 40) | (h > 240)) & (s > 25) & (v > 60)          # skin, lips, blush, also in shadow
    m = (~skin) & (s > 45)
    al = np.asarray(im.getchannel('A')); ys = np.where(al.max(1) > 0)[0]
    if len(ys): m[:ys[0] + int(0.20 * (ys[-1] - ys[0]))] = False   # never touch the head (face, hair, bindi)
    h[m] = (h[m] + int(deg / 360 * 255)) % 256
    out = Image.fromarray(hsv.clip(0, 255).astype(np.uint8), 'HSV').convert('RGBA'); out.putalpha(im.getchannel('A')); return out

def white_coat(im, hue=(120, 180)):
    """the doctor's shirt (pixels in a hue band, PIL 0-255 hue) -> a white coat"""
    a = np.asarray(im.convert('RGBA'), np.float32).copy(); hsv = np.array(im.convert('RGB').convert('HSV')).astype(np.float32)
    m = (hsv[..., 0] > hue[0]) & (hsv[..., 0] < hue[1]) & (hsv[..., 1] > 60) & (a[..., 3] > 0)
    v = hsv[..., 2][m] / 255; g = 150 + 105 * np.clip(v * 1.15, 0, 1)
    a[m, 0] = g; a[m, 1] = g + 2; a[m, 2] = g + 6
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')

class Full(Story):
    def __init__(self):
        super().__init__(cfg); self.cache = {}; self._fog = None

    @staticmethod
    def _paste(canvas, spr, ox0, oy0):
        if ox0 >= canvas.width or oy0 >= canvas.height or ox0 + spr.width <= 0 or oy0 + spr.height <= 0: return
        canvas.alpha_composite(spr.crop((max(0, -ox0), max(0, -oy0), spr.width, spr.height)), dest=(max(0, ox0), max(0, oy0)))

    def _paste_world(self, canvas, wim, wx, wy, x0, y0, Z):
        """paste an image drawn in world space at WSS pixels per world px, its top left corner at world (wx, wy)"""
        k = Z / WSS; L, T = (wx - x0) * Z, (wy - y0) * Z; R, B = L + wim.width * k, T + wim.height * k
        ox0, oy0, ox1, oy1 = max(0, math.ceil(L)), max(0, math.ceil(T)), min(OW, math.floor(R)), min(OH, math.floor(B))
        if ox1 <= ox0 or oy1 <= oy0: return
        spr = wim.resize((ox1 - ox0, oy1 - oy0), Image.LANCZOS, box=((ox0 - L) / k, (oy0 - T) / k, (ox1 - L) / k, (oy1 - T) / k))
        canvas.alpha_composite(spr, dest=(ox0, oy0))

    def shot_at(self, t): return next(s for s in SHOTS if s['t0'] <= t < s['t1'] or s is SHOTS[-1])

    @functools.lru_cache(maxsize=6)
    def bg(self, name):
        p = os.path.join(DRIVE_BGS, name + '.jpg')
        im = Image.open(p if os.path.exists(p) else os.path.join(STORY_BGS, name + '.webp')).convert('RGB')
        if im.size != (3840, 2160):
            im = im.resize((3840, 2160), Image.LANCZOS)
            if os.path.exists(p): im = im.filter(ImageFilter.UnsharpMask(radius=3, percent=60, threshold=2))
        return im

    def flashback(self, img): return img          # original colours everywhere

    def needed_states(self, frames):
        out = set()
        for f in frames:
            t = f / FPS
            for a in self.shot_at(t).get('actors', []):
                a = live(a, t)
                if a is None: continue
                if a['role'] == '_extra' and a['src'][0] == 'fla':
                    c = CAST[a['src'][1]]; out.add((c['rig'], c['stand'][0], 0, 0, 'open'))
                if not is_person(a): continue
                st = actor_state(self, a, f, t); out.add(st)
                if a.get('worried') or a.get('tears'):
                    out.add(st[:3] + (0, 'open')); out.add(st[:3] + (0, 'closed'))
        return sorted(out)

    # ---------------- effects ----------------
    def add_fog(self, canvas, t, x0, y0, Z):
        """clouds sailing in the sky, then soft fog bands that drift in world space (not a whitening of the plate)"""
        shot = self._shot
        cl = shot.get('clouds')
        if cl:
            r = np.random.default_rng(cl['seed'])
            for k in range(cl['n']):
                w = r.uniform(520, 1150); wx = (r.uniform(-400, 4200) + t * r.uniform(8, 22)) % 4600 - 400; wy = r.uniform(90, cl['ymax'])
                im = props2.cloud(int(w * Z / 8) * 8 + 8, k % 6 + cl['seed'])
                if cl.get('a', 1) < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v, a_=cl['a']: int(v * a_)))
                self._paste(canvas, im, int((wx - x0) * Z - im.width / 2), int((wy - y0) * Z - im.height / 2))
        if self._fog is None:
            rng = np.random.default_rng(5); n = rng.random((60, 240)).astype(np.float32)
            n = np.array(Image.fromarray((n * 255).astype(np.uint8)).resize((1920, 540), Image.BICUBIC).filter(ImageFilter.GaussianBlur(18)), np.float32) / 255
            n = np.clip((n - 0.30) * 2.4, 0, 1); self._fog = np.hstack([n, n])       # world grid: 1 cell = 4 world px, 7680 wide
        for layer, band in enumerate(shot.get('fog', [])):
            drift = (t * (26 + 14 * layer) + 900 * layer) % 3840
            fx0 = (x0 + drift) / 4; fy0 = y0 / 4; fw = (OW / Z) / 4; fh = (OH / Z) / 4
            crop = Image.fromarray((self._fog * 255).astype(np.uint8)).resize((OW // 4, OH // 4), Image.BILINEAR, box=(fx0, fy0, fx0 + fw, fy0 + fh))
            n = np.array(crop.resize((OW, OH), Image.BILINEAR), np.float32) / 255
            yw = y0 + (np.arange(OH) + 0.5) / Z; bandk = np.exp(-((yw - band['y']) / band['th']) ** 2)[:, None]
            al = (n * 0.75 + 0.25) * bandk * band['a']
            lay = np.dstack([np.full((OH, OW), 236, np.uint8), np.full((OH, OW), 240, np.uint8), np.full((OH, OW), 246, np.uint8), (al * 255).astype(np.uint8)])
            canvas.alpha_composite(Image.fromarray(lay, 'RGBA'))
        return canvas

    def black_smoke(self, canvas, t, srcs, x0, y0, Z):
        lay = Image.new('RGBA', (OW, OH), (0, 0, 0, 0)); lay = self.add_steam(lay, t, srcs, x0, y0, Z)
        r, g, b, al = lay.split()
        grey = Image.merge('RGBA', (r.point(lambda v: v * 0.30), g.point(lambda v: v * 0.28), b.point(lambda v: v * 0.27), al.point(lambda v: min(255, v * 2.6))))
        canvas.alpha_composite(grey); return canvas

    # ---------------- the mud chulha (bitmaps from the Meera rig) with fire, a kadhai and steam ----------------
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
        canvas = self.add_flame(canvas, t + 0.2, (a['x'], a['floor'] - a['w'] * 0.50, a['w'] * 0.40), x0, y0, Z)
        self._paste(canvas, im, int(round(L)), int(round(T)))
        mx = (a['x'] - x0) * Z; my = (a['floor'] - y0) * Z
        gl = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); gr = a['w'] * 0.2 * Z; fl = 0.8 + 0.2 * math.sin(t * 9.1)
        ImageDraw.Draw(gl).ellipse([mx - gr, my - gr * 1.6, mx + gr, my], fill=(255, 120, 30, int(200 * fl)))
        canvas.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(2, gr * 0.35))))
        self._paste(canvas, logs, int(round(mx - logs.width * 0.45)), int(round(my - logs.height * 0.7)))
        canvas = self.add_flame(canvas, t, (a['x'] + a['w'] * 0.02, a['floor'] - a['w'] * 0.04, a['w'] * 0.34), x0, y0, Z)
        kw = max(8, int(round(a['w'] * 0.78 * Z / 4)) * 4)
        k = props2.kadhai_burnt(kw) if a.get('burnt') else self.prop_img('kadhai_static', kw)[0]
        self._paste(canvas, k, int(round(mx - k.width / 2)), int(round((a['floor'] - a['w'] * 0.58 - y0) * Z - k.height * 0.55)))
        if a.get('burnt'): canvas = self.black_smoke(canvas, t, [(a['x'], a['floor'] - a['w'] * 0.75, a['w'] * 0.2)], x0, y0, Z)
        else: canvas = self.add_steam(canvas, t, [(a['x'], a['floor'] - a['w'] * 0.75, a['w'] * 0.2)], x0, y0, Z)
        return canvas

    def draw_hearth(self, canvas, a, t, x0, y0, Z):
        """the painted chulha of the background: flames in its fire holes and a kadhai (burnt or not) on top"""
        orig = canvas
        for (hx, hy) in a['holes']:
            canvas = self.add_flame(canvas, t + hx * 0.001, (hx, hy, a['fw']), x0, y0, Z)
            gl = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); gr = a['fw'] * 0.9 * Z; mx, my = (hx - x0) * Z, (hy - y0) * Z
            ImageDraw.Draw(gl).ellipse([mx - gr, my - gr, mx + gr, my + gr * 0.3], fill=(255, 130, 40, int(150 * (0.8 + 0.2 * math.sin(t * 9.1)))))
            canvas.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(2, gr * 0.4))))
        kx, ky, kw = a['kadhai']
        self.draw_prop(canvas, dict(role='_prop', kind='kadhai_burnt' if a.get('burnt') else 'kadhai_static', x=kx, floor=ky, w=kw, shadow=False), t, x0, y0, Z)
        if a.get('burnt'): canvas2 = self.black_smoke(canvas, t, [(kx, ky - kw * 0.35, kw * 0.25)], x0, y0, Z)
        else: canvas2 = self.add_steam(canvas, t, [(kx, ky - kw * 0.35, kw * 0.25)], x0, y0, Z)
        if canvas2 is not orig: orig.paste(canvas2)

    # ---------------- props ----------------
    def prop_image(self, kind, pw):
        pw = max(8, int(pw / 4) * 4)
        if kind in ('plate', 'plate_burnt', 'plate_empty'): return props2.plate(pw, {'plate': 'khichdi', 'plate_burnt': 'burnt', 'plate_empty': 'empty'}[kind])
        if kind == 'katori': return props2.katori(pw)
        if kind == 'katori_stack':
            k = props2.katori(pw); out = Image.new('RGBA', (k.width, int(k.height * 1.9)), (0, 0, 0, 0))
            for j in range(3): out.alpha_composite(props2.katori(pw, full=False), (0, int(out.height - k.height - j * k.height * 0.42)))
            return out
        if kind == 'masala_bowl': return props2.masala_bowl(pw)
        if kind == 'dabba': return props2.dabba(pw)
        if kind == 'paneer': return props2.paneer_bowl(pw)
        if kind.startswith('money'): return props2.money(pw, int(kind[5:]))
        if kind == 'dibbi': return props.dibbi(pw, 1.0)
        if kind == 'kadhai_static': return props.kadhai(pw)[0]
        if kind == 'kadhai_burnt': return props2.kadhai_burnt(pw)
        if kind == 'chowki': return props2.chowki(pw)
        if kind.startswith('sack'): return sack(pw, kind[5:])
        raise KeyError(kind)

    def draw_prop(self, canvas, a, t, x0, y0, Z):
        x, y = a['x'], a['floor']
        if 'vis' in a and not (a['vis'][0] <= t < a['vis'][1]): return
        if 'path' in a: x, y = path_xy(a['path'], t)
        im = self.prop_image(a['kind'], a['w'] * Z)
        L = (x - x0) * Z - im.width / 2; T = (y - y0) * Z - im.height
        if a.get('shadow', True) and not a['kind'].startswith('money'):
            sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse([L + im.width * 0.06, T + im.height * 0.82, L + im.width * 0.94, T + im.height * 1.04], fill=(30, 15, 5, 80))
            canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(3, 10 * Z))))
        self._paste(canvas, im, int(round(L)), int(round(T)))
        if a.get('steam') or a['kind'] in ('plate', 'katori', 'dabba'):
            c2 = self.add_steam(canvas, t, [(x, y - a['w'] * 0.25, a['w'] * 0.15)], x0, y0, Z * 0.6 if a['kind'] in ('plate', 'katori') else Z)
            canvas.paste(c2)

    def held(self, canvas, a, hold, t, x0, y0, Z):
        if isinstance(hold, str): hold = dict(kind=hold, fx=0.17, fy=0.50, w=0.10)
        if 'hold_from' in a and t < a['hold_from']: return
        H = a['H']; sgn = 1 if (facing(a) == CAST.get(a['role'], {}).get('native', 'right') if a['role'] in CAST else a.get('face', 'right') == 'right') else -1
        if a['role'] in CAST:
            sgn = (1 if CAST[a['role']]['native'] == 'right' else -1) * (1 if facing(a) == CAST[a['role']]['native'] else -1)
        x = a['x'] + a.get('dx', 0) + hold['fx'] * H * sgn; y = a.get('_feet', a['floor']) - hold['fy'] * H
        pr = dict(role='_prop', kind=hold['kind'], x=x, floor=y + hold['w'] * H * 0.30, w=hold['w'] * H, steam=hold.get('steam'), shadow=False)
        self.draw_prop(canvas, pr, t, x0, y0, Z)

    # ---------------- actors ----------------
    def load_state(self, path, tint=None, coat=False, worried=None):
        ck = (path, tint, coat, worried)
        if ck not in self.cache:
            if len(self.cache) > 80: self.cache.clear()
            im = Image.open(path).convert('RGBA')
            if coat: im = white_coat(im, coat)
            if worried: im = brow_warp(im, worried)
            if tint:
                arr = np.asarray(im, np.float32).copy(); arr[..., :3] *= np.array(tint); im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
            self.cache[ck] = im
        return self.cache[ck]

    def draw_actor(self, canvas, a, f, t, x0, y0, Z):
        if a.get('fg') and not a.get('_layer'):                             # over-the-shoulder foreground: soft focus
            layer = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
            self.draw_actor(layer, dict(a, _layer=True), f, t, x0, y0, Z)
            layer = layer.filter(ImageFilter.GaussianBlur(5))
            px = np.asarray(layer, np.float32).copy(); px[..., :3] *= 0.78; layer = Image.fromarray(px.astype(np.uint8))
            canvas.alpha_composite(layer); return
        r = a['role']
        if r == '_chulha':
            c2 = self.draw_chulha(canvas, a, t, x0, y0, Z)
            if c2 is not canvas: canvas.paste(c2)
            return
        if r == '_prop': return self.draw_prop(canvas, a, t, x0, y0, Z)
        if r == '_extra': return self.draw_extra(canvas, a, f, t, x0, y0, Z)
        if r == '_occluder':
            bx0, by0, bx1, by1 = a['box']; ox0, oy0 = (bx0 - x0) * Z, (by0 - y0) * Z; w, h = int((bx1 - bx0) * Z), int((by1 - by0) * Z)
            if w > 0 and h > 0:
                crop = self.bg(self._shot['bg']).resize((w, h), Image.LANCZOS, box=(bx0, by0, bx1, by1))
                dof = min(3.5, max(0.0, (Z - 0.62) * 2.2)) if self._shot.get('dof', True) else 0
                if dof > 0.3: crop = crop.filter(ImageFilter.GaussianBlur(dof))
                self._paste(canvas, crop.convert('RGBA'), int(round(ox0)), int(round(oy0)))
            return
        if r == '_hearth': return self.draw_hearth(canvas, a, t, x0, y0, Z)
        if r in ('_chair', '_dtable'):
            key = (r, a['H'], a.get('x1', 0) - a.get('x0', 0), a.get('ytb'), a.get('ytf'))
            if key not in self.cache: self.cache[key] = (dining_chair if r == '_chair' else dining_table)(a)
            wim, wx, wy = self.cache[key]; return self._paste_world(canvas, wim, a['x'] + wx if r == '_chair' else wx, a['floor'] + wy if r == '_chair' else wy, x0, y0, Z)
        a = live(a, t)
        if a is None: return
        if a['mode'] == 'lie': return self.draw_lying(canvas, a, f, t, x0, y0, Z)
        rig, pose, pf, mouth, eye = actor_state(self, a, f, t)
        m = MET[f'{rig}|{pose}']; c = CAST[r]
        eb = eyebox(rig, pose, pf) if a.get('worried') or a.get('tears') else None
        spath = state_png(rig, pose, pf, mouth, eye)
        im = self.load_state(spath, a.get('tint'), c.get('coat_hue', (120, 180)) if a.get('coat') else False, eb if a.get('worried') else None)
        ax, ay = m['anchor']; flip = facing(a) != c['native']
        if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
        k = kpx(a, pose); X_, Yf = a['x'] + a.get('dx', 0), feet_y(a); a['_feet'] = Yf; H = a['H']
        # body motion: shiver, cough jerk, eating lean
        ang, ddx, ddy = 0.0, 0.0, 0.0; fwd = 1 if facing(a) == 'right' else -1
        if a.get('shiver'): ddx += 0.0045 * H * math.sin(t * 2 * math.pi * 11.0); ang += 0.5 * math.sin(t * 2 * math.pi * 7.3)
        if a.get('cough'):                                       # a small forward bend on each cough (no camera shake)
            for c0 in COUGHS:
                for dt in COUGH_DT:
                    u = (t - c0 - dt) / 0.32
                    if 0 <= u < 1: j = math.sin(math.pi * u) ** 2; ang -= fwd * 1.4 * j; ddy += 0.003 * H * j
        if a.get('_walking') and a['mode'] not in ('walk', 'cycle'): ddy -= abs(math.sin(t * math.pi * 2.2)) * 0.018 * H
        if 'eat_at' in a and a['eat_at'][0] <= t < a['eat_at'][1]: ang -= fwd * 3.0 * abs(math.sin((t - a['eat_at'][0]) * 2.5))
        if a.get('eat'):
            ph_ = (t + zlib.crc32(r.encode()) % 7 * 0.37) % 3.4
            j = math.sin(math.pi * min(1.0, ph_ / 1.0)) if ph_ < 1.0 else 0.0
            ang -= fwd * 4.0 * j; ddy += 0.006 * H * j
        if a.get('shadow', True):
            sh = Image.new('L', (OW, OH), 0); d = ImageDraw.Draw(sh); sx, sy = (X_ - x0) * Z, (a['floor'] - y0) * Z; rx = H * 0.2 * Z
            d.ellipse([sx - rx, sy - rx * 0.16, sx + rx, sy + rx * 0.16], fill=80)
            canvas.paste((40, 25, 12), (0, 0), sh.filter(ImageFilter.GaussianBlur(max(2, 10 * Z))))
        s = k * Z; L = (X_ + ddx - x0) * Z - ax * s; Tt = (Yf + ddy - y0) * Z - ay * s; R = L + im.width * s; B = Tt + im.height * s
        if a['mode'] == 'seat' and a.get('stool', True):           # the mudha he sits on, under the hips, standing on the floor
            spx, spy = seat_point(spath, c['native'])
            if flip: spx = im.width - spx
            sx, sy = L + spx * s, Tt + spy * s; fy = (Yf - 0.03 * H - y0) * Z
            if fy - sy > 4:
                wm = (fy - sy) / 0.86; mu = props2.mudha(max(8, int(wm / 4) * 4))
                sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([sx - wm * 0.55, fy - wm * 0.08, sx + wm * 0.55, fy + wm * 0.12], fill=(30, 15, 5, 90))
                canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(2, 8 * Z))))
                self._paste(canvas, mu, int(round(sx - mu.width / 2)), int(round(sy - mu.height * 0.115)))
        clip_y = a.get('clip_y')
        if a['mode'] == 'floorsit': clip_y = a['floor'] - 0.09 * H
        pad = int(0.15 * H * Z) if ang else 0
        ox0, oy0, ox1, oy1 = max(-pad, math.ceil(L)), max(-pad, math.ceil(Tt)), min(OW + pad, math.floor(R)), min(OH + pad, math.floor(B))
        if ox1 <= ox0 or oy1 <= oy0: return
        box = ((ox0 - L) / s, (oy0 - Tt) / s, (ox1 - L) / s, (oy1 - Tt) / s)
        spr = im.convert('RGBa').resize((ox1 - ox0, oy1 - oy0), Image.LANCZOS, box=box).convert('RGBA')
        if clip_y is not None:
            cut = int(round((clip_y - y0) * Z)) - oy0
            if cut < spr.height:
                al = np.array(spr.getchannel('A')); al[max(0, cut):] = 0; spr.putalpha(Image.fromarray(al))
        if ang:
            pv = ((X_ - x0) * Z - ox0, (a['floor'] - y0) * Z - oy0)
            big = Image.new('RGBA', (spr.width + 2 * pad, spr.height + 2 * pad), (0, 0, 0, 0)); big.paste(spr, (pad, pad))
            spr = big.rotate(ang, resample=Image.BICUBIC, center=(pv[0] + pad, pv[1] + pad)); ox0 -= pad; oy0 -= pad
        self._paste(canvas, spr, ox0, oy0)
        if a['mode'] == 'floorsit': self.draw_lap(canvas, a, im, ax, ay, s, x0, y0, Z, X_ + ddx)
        if a.get('shawl'): self.draw_shawl(canvas, a, X_ + ddx, x0, y0, Z, flip)
        if a.get('coat'):
            hb, _ = boxes(a); nx = (hb[0] + hb[2]) / 2; ny = hb[3] + 0.01 * H
            d = ImageDraw.Draw(canvas); pts = [((nx - 0.05 * H + 0.1 * H * u - x0) * Z, (ny + 0.10 * H * math.sin(math.pi * u) - y0) * Z) for u in np.linspace(0, 1, 12)]
            d.line(pts, fill=(40, 40, 46), width=max(2, int(0.006 * H * Z)), joint='curve')
            ex, ey = pts[-1]; d.line([(ex, ey), (ex + 0.01 * H * Z, ey + 0.08 * H * Z)], fill=(40, 40, 46), width=max(2, int(0.006 * H * Z)))
            r_ = 0.016 * H * Z; d.ellipse([ex + 0.01 * H * Z - r_, ey + 0.08 * H * Z - r_, ex + 0.01 * H * Z + r_, ey + 0.08 * H * Z + r_], fill=(200, 202, 210), outline=(40, 40, 46))
        hp = holding(a, t)
        if hp and 'hold' in c and pose == c['hold'][0]:            # the object rests on the open palm of the arm-out pose
            px, py, rc = palm_grip(spath, c['native'])
            if flip: px = im.width - px; rc = (im.width - rc[2], rc[1], im.width - rc[0], rc[3])
            wx, wy = x0 + (L + px * s) / Z, y0 + (Tt + py * s) / Z
            self.draw_prop(canvas, dict(role='_prop', kind=hp['kind'], x=wx, floor=wy + hp.get('sink', 0.022) * H, w=hp.get('w', 0.10) * H,
                                        steam=hp.get('steam'), shadow=False), t, x0, y0, Z)
            if not ang and hp.get('w', 0.10) <= 0.11:              # a small object: fingers and thumb in front, the hand grips it
                bx0, by0 = max(0, int(L + rc[0] * s) - ox0), max(0, int(Tt + rc[1] * s) - oy0)
                bx1, by1 = min(spr.width, int(L + rc[2] * s) - ox0 + 1), min(spr.height, int(Tt + rc[3] * s) - oy0 + 1)
                if bx1 - bx0 > 4 and by1 > by0:
                    hand = spr.crop((bx0, by0, bx1, by1)); n = hand.width; fw = max(2, int(n * 0.35))
                    ramp = np.clip(np.arange(n) / fw, 0, 1) if (facing(a) == 'right') else np.clip((n - 1 - np.arange(n)) / fw, 0, 1)
                    al = (np.asarray(hand.getchannel('A')).astype(np.float32) * ramp[None, :]).astype(np.uint8)
                    hand.putalpha(Image.fromarray(al)); self._paste(canvas, hand, ox0 + bx0, oy0 + by0)
        elif hp: self.held(canvas, a, dict(dict(fx=0.17, fy=0.50), **hp), t, x0, y0, Z)
        if a.get('table'):                                          # a low chowki in front of a seated eater with his thali on it
            cw = 0.40 * H; cxw = X_ + fwd * 0.10 * H; cfl = a['floor'] + 0.05 * H
            self.draw_prop(canvas, dict(role='_prop', kind='chowki', x=cxw, floor=cfl, w=cw), t, x0, y0, Z)
            self.draw_prop(canvas, dict(role='_prop', kind=a['table'], x=cxw, floor=cfl - 0.42 * cw * 0.80, w=0.27 * H, shadow=False), t, x0, y0, Z)
        if a.get('phone'):
            hb, _ = boxes(a); px = (hb[2] if facing(a) == 'left' else hb[0]); py = (hb[1] + hb[3]) / 2
            d = ImageDraw.Draw(canvas); pw, phh = 0.035 * H * Z, 0.065 * H * Z; qx, qy = (px - x0) * Z, (py - y0) * Z
            d.rounded_rectangle([qx - pw / 2, qy - phh / 2, qx + pw / 2, qy + phh / 2], radius=max(2, pw * 0.2), fill=(30, 32, 40), outline=(10, 10, 12))
        if a.get('tears') and eb is not None:
            self.draw_tears(canvas, eb, im.width if flip else None, L, Tt, s, t)
        if 'steam_rel' in a:
            fx_, fy_ = a['steam_rel']; sgn = -1 if flip else 1
            c2 = self.add_steam(canvas, t, [(X_ + fx_ * H * sgn, a['floor'] + fy_ * H, 0.05 * H)], x0, y0, Z); canvas.paste(c2)

    def draw_lap(self, canvas, a, im, ax, ay, s, x0, y0, Z, X_):
        """cross-legged lap under a standing figure cut at the hips: Meera's own painted sitting lap, recoloured to the
        character's lower garment (sampled from the standing pose)"""
        H = a['H']; key = ('lapcol', a['role'], a.get('tint'))
        if key not in self.cache:
            arr = np.asarray(im); k = s / Z
            band = arr[max(0, int(ay - 0.34 * H / k)):max(1, int(ay - 0.18 * H / k)), max(0, int(ax - 0.05 * H / k)):int(ax + 0.05 * H / k)]
            px = band[band[..., 3] > 200][:, :3]
            self.cache[key] = tuple(int(v) for v in (np.median(px, 0) if len(px) else (90, 60, 50)))
        lap, cx_px = lap_template(self.cache[key])
        kk = kpx(dict(role='Meera', H=H), 'Symbol 34') * Z * ROLE_H.get(a['role'], 1) / ROLE_H['Meera'] * 0.95
        w, h = max(1, int(lap.width * kk)), max(1, int(lap.height * kk)); spr = lap.resize((w, h), Image.LANCZOS); cxs = cx_px * kk
        if facing(a) != 'right': spr = spr.transpose(Image.FLIP_LEFT_RIGHT); cxs = w - cxs
        sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); fx_ = (X_ - x0) * Z; fy_ = (a['floor'] - y0) * Z
        ImageDraw.Draw(sh).ellipse([fx_ - w * 0.48, fy_ - h * 0.1, fx_ + w * 0.48, fy_ + h * 0.12], fill=(30, 18, 10, 90))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(2, 8 * Z))))
        self._paste(canvas, spr, int(round(fx_ - cxs)), int(round(fy_ - h * 0.97)))

    def draw_shawl(self, canvas, a, X_, x0, y0, Z, flip):
        """a brown woollen shawl around a sick man's shoulders"""
        hb, _ = boxes(a); H = a['H']; nx = (hb[0] + hb[2]) / 2 + a.get('dx', 0) * 0; top = hb[3] - 0.01 * H
        pts = [(nx - 0.13 * H, top + 0.05 * H), (nx - 0.05 * H, top), (nx + 0.05 * H, top), (nx + 0.13 * H, top + 0.05 * H),
               (nx + 0.15 * H, top + 0.24 * H), (nx - 0.15 * H, top + 0.24 * H)]
        if a['mode'] == 'floorsit': pts[4] = (pts[4][0], min(pts[4][1], a['floor'] - 0.12 * H)); pts[5] = (pts[5][0], pts[4][1])
        P_ = [((x - x0) * Z, (y - y0) * Z) for x, y in pts]
        lay = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.polygon(P_, fill=(122, 84, 58, 235), outline=(60, 38, 24, 255), width=max(2, int(0.004 * H * Z)))
        for k in range(1, 4):
            yy = top + 0.06 * H * k; d.line([((nx - 0.14 * H - x0) * Z, (yy - y0) * Z), ((nx + 0.14 * H - x0) * Z, (yy - y0) * Z)], fill=(150, 108, 78, 200), width=max(1, int(0.003 * H * Z)))
        canvas.alpha_composite(lay)

    def draw_tears(self, canvas, eb, flipw, L, Tt, s, t):
        ex0, ey0, ex1, ey1 = eb; ew = ex1 - ex0
        if flipw is not None: ex0, ex1 = flipw - ex1, flipw - ex0
        lay = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for j, xe in enumerate((ex0 + ew * 0.16, ex1 - ew * 0.16)):
            X0 = L + xe * s; Y0 = Tt + (ey1 + ew * 0.02) * s; dist = ew * 0.55 * s; r = max(2.0, ew * 0.035 * s)
            d.line([(X0, Y0), (X0 - r * 0.2, Y0 + dist * 0.75)], fill=(225, 240, 255, 120), width=max(1, int(r * 0.5)))
            for q in range(2):
                u = ((t * 0.55 + j * 0.37 + q * 0.5) % 1.0); yy = Y0 + dist * u * u; al = int(235 * (1 - max(0, u - 0.8) * 5))
                d.ellipse([X0 - r, yy - r * 1.3, X0 + r, yy + r], fill=(190, 225, 255, al), outline=(120, 170, 220, al))
                d.ellipse([X0 - r * 0.4, yy - r * 0.8, X0, yy - r * 0.3], fill=(255, 255, 255, al))
        canvas.alpha_composite(lay)

    def draw_lying(self, canvas, a, f, t, x0, y0, Z):
        """a sleeper under a razai: standing pose mirrored and turned 90 degrees, head on the pillow at (x, floor)"""
        rig, pose, pf, mouth, eye = actor_state(self, a, f, t); c = CAST[a['role']]; m = MET[f'{rig}|{pose}']
        im = self.load_state(state_png(rig, pose, pf, mouth, eye), a.get('tint'))
        hb = m['head']; ax, ay = m['anchor']; hx, hy = ax + (hb[0] + hb[2]) / 2, ay + (hb[1] + hb[3]) / 2
        if c['native'] == 'left': im = im.transpose(Image.FLIP_LEFT_RIGHT); hx = im.width - hx
        W0 = im.width; im = im.rotate(90, expand=True); hx, hy = hy, W0 - hx                 # head now points left, face up
        s = kpx(a, pose) * Z; ow, oh = max(1, int(im.width * s)), max(1, int(im.height * s))
        spr = im.resize((ow, oh), Image.LANCZOS)
        L = (a['x'] - x0) * Z - hx * s; T = (a['floor'] - y0) * Z - hy * s
        self._paste(canvas, spr, int(round(L)), int(round(T)))
        q = a.get('quilt')
        if q:
            H = a['H']; br = 0.010 * H * math.sin(t * 2 * math.pi / (4.2 if a.get('sleep') else 3.0))
            xa, xb = a['x'] + 0.10 * H, q['x1']; yb = a['floor'] + 0.16 * H
            top = []
            for u in np.linspace(0, 1, 40):
                lift = 0.10 + 0.06 * math.sin(math.pi * min(1.0, u * 1.6)) ** 1.5 + 0.03 * math.exp(-((u - 0.82) / 0.08) ** 2)
                top.append((xa + (xb - xa) * u, a['floor'] - lift * H - br * math.sin(math.pi * min(1, u * 2))))
            poly = [(xa - 0.02 * H, a['floor'] + 0.02 * H)] + top + [(xb + 0.03 * H, a['floor'] - 0.02 * H), (xb + 0.05 * H, yb), (xa - 0.03 * H, yb)]
            P_ = [((x - x0) * Z, (y - y0) * Z) for x, y in poly]
            lay = Image.new('RGBA', canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay, 'RGBA'); lw = max(2, int(0.005 * H * Z))
            col = np.array(q['color'], np.float32) * (np.array(a['tint']) if a.get('tint') else 1)
            d.polygon(P_, fill=tuple(int(v) for v in col) + (255,), outline=(40, 12, 14, 255), width=lw)
            # light on the top of the fold, shade on the hanging front
            d.line([((x - x0) * Z, (y + 0.02 * H - y0) * Z) for x, y in top[2:-2]], fill=tuple(int(min(255, v * 1.25 + 20)) for v in col) + (140,), width=max(2, int(0.02 * H * Z)), joint='curve')
            d.polygon([((xa - 0.03 * H - x0) * Z, (a['floor'] + 0.05 * H - y0) * Z), ((xb + 0.045 * H - x0) * Z, (a['floor'] + 0.05 * H - y0) * Z),
                       ((xb + 0.05 * H - x0) * Z, (yb - y0) * Z), ((xa - 0.03 * H - x0) * Z, (yb - y0) * Z)], fill=(0, 0, 0, 55))
            r_ = max(1.5, 0.008 * H * Z)
            for i_, u in enumerate(np.linspace(0.06, 0.96, 12)):
                for v in (0.35, 0.7):
                    xx = xa + (xb - xa) * u; yy = a['floor'] - 0.06 * H + v * 0.2 * H
                    d.ellipse([(xx - x0) * Z - r_, (yy - y0) * Z - r_, (xx - x0) * Z + r_, (yy - y0) * Z + r_], fill=q['trim'] + (220,))
            d.line([((xa - 0.03 * H - x0) * Z, (yb - 0.012 * H - y0) * Z), ((xb + 0.05 * H - x0) * Z, (yb - 0.012 * H - y0) * Z)], fill=q['trim'] + (255,), width=max(2, int(0.012 * H * Z)))
            canvas.alpha_composite(lay)
        if a.get('sleep') and self._shot.get('zzz'):
            for k in range(3):
                u = (t * 0.4 + k / 3) % 1.0; zx = a['x'] + 0.08 * a['H'] + u * 0.15 * a['H']; zy = a['floor'] - 0.12 * a['H'] - u * 0.3 * a['H']
                ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', max(8, int((18 + 30 * u) * Z * a['H'] / 900))); ImageDraw.Draw(canvas, 'RGBA').text(((zx - x0) * Z, (zy - y0) * Z), 'z', font=ft, fill=(240, 240, 255, int(255 * math.sin(math.pi * u))))

    @functools.lru_cache(maxsize=64)
    def extra_img(self, src, hue, face):
        if src[0] == 'sheet':
            im = Image.open(os.path.join(SHEET_PARTS, src[1], src[2] + '.png')).convert('RGBA'); native = 'right'
        else:
            c = CAST[src[1]]; im = Image.open(state_png(c['rig'], c['stand'][0], 0, 0, 'open')).convert('RGBA'); native = c['native']
        bb = im.getchannel('A').point(lambda v: 255 if v > 100 else 0).getbbox(); im = im.crop(bb)
        im = recolor(im, hue)
        if face and face != native: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        return im

    def draw_extra(self, canvas, a, f, t, x0, y0, Z):
        x, fl = a['x'], a['floor']; walking = False; face = a.get('face')
        if 'path' in a:
            pts = a['path']
            if t < pts[0][0] or t > pts[-1][0]: return
            x, _ = path_xy([(p[0], p[1], fl) for p in pts], t)
            for (ta, xa), (tb, xb) in zip(pts, pts[1:]):
                if ta <= t < tb and xa != xb: walking = True; face = 'right' if xb > xa else 'left'
        im = self.extra_img(a['src'], a.get('hue', 0), face)
        H = a['H'] * (0.62 if a['src'][-1] == 'sit_floor' else 1.0); s = H * Z / im.height
        bob = 0.0; ang = 0.0
        if walking: bob = -abs(math.sin(t * math.pi * 2.2)) * 0.018 * a['H']
        else: bob = math.sin(t * 2 * math.pi / 3.1 + x * 0.01) * 0.003 * a['H']
        if a.get('work'): u = (t * 0.45 + x * 0.001) % 1.0; ang = (6.0 if face == 'right' or face is None else -6.0) * -math.sin(math.pi * min(1, u * 2.5)) * (u < 0.4)
        if 'eat_at' in a and a['eat_at'][0] <= t < a['eat_at'][1]: ang = (-3.0 if face == 'right' else 3.0) * abs(math.sin((t - a['eat_at'][0]) * 2.5))
        w, h = max(1, int(im.width * s)), max(1, int(im.height * s))
        spr = im.resize((w, h), Image.LANCZOS)
        sh = Image.new('L', (OW, OH), 0); ImageDraw.Draw(sh).ellipse([(x - x0) * Z - w * 0.45, (fl - y0) * Z - w * 0.07, (x - x0) * Z + w * 0.45, (fl - y0) * Z + w * 0.07], fill=70)
        canvas.paste((40, 25, 12), (0, 0), sh.filter(ImageFilter.GaussianBlur(max(2, 8 * Z))))
        if ang: big = Image.new('RGBA', (w + 2 * w // 3, h), (0, 0, 0, 0)); big.paste(spr, (w // 3, 0)); spr = big.rotate(ang, resample=Image.BICUBIC, center=(big.width / 2, h)); w2 = big.width
        else: w2 = w
        self._paste(canvas, spr, int(round((x - x0) * Z - w2 / 2)), int(round((fl + bob - y0) * Z - h)))
        if a.get('hold'):
            dd = dict(a, role='_x', _feet=fl + bob, face=face); hold = a['hold'] if isinstance(a['hold'], dict) else dict(kind=a['hold'], fx=0.15, fy=0.50, w=0.09)
            if 'hold_from' in a and t < a['hold_from']: return
            sgn = 1 if face == 'right' else -1
            pr = dict(role='_prop', kind=hold['kind'], x=x + hold['fx'] * a['H'] * sgn, floor=fl + bob - hold['fy'] * a['H'] + hold['w'] * a['H'] * 0.3, w=hold['w'] * a['H'], shadow=False)
            self.draw_prop(canvas, pr, t, x0, y0, Z)

    # ---------------- frame ----------------
    def frame(self, f):
        t = f / FPS; shot = self.shot_at(t); self._shot = shot
        if shot['type'] == 'insert' and shot['insert'].get('bg'):
            img = self.insert_frame(shot, t)
        else:
            if 'fog' not in shot.get('fx', []) and (shot.get('fog') or shot.get('clouds')): shot.setdefault('fx', []).append('fog')
            if shot.get('wisps') and 'wisps' not in shot.get('fx', []): shot.setdefault('fx', []).append('wisps')
            if shot.get('smoke') and 'steam' not in shot.get('fx', []): shot.setdefault('fx', []).append('steam'); shot['steam'] = shot['smoke']
            img = super().frame(f)
            u = lin((t - shot['t0']) / max(1e-6, shot['t1'] - shot['t0'])); cam = lerp_cam(shot['cam0'], shot['cam1'], u)
            x0, y0, x1, y1 = view_rect(cam); Z = OW / (x1 - x0)
            if shot.get('blacksmoke'):
                img = img.convert('RGBA'); img = self.black_smoke(img, t, shot['blacksmoke'], x0, y0, Z).convert('RGB')
            if 'glow' in shot:
                gx, gy, gr = shot['glow']; fl = 0.85 + 0.15 * math.sin(t * 7.3) * math.sin(t * 3.1 + 1)
                yy, xx = np.ogrid[0:OH, 0:OW]; r = np.sqrt(((xx - (gx - x0) * Z) / (gr * Z)) ** 2 + ((yy - (gy - y0) * Z) / (gr * Z * 0.7)) ** 2)
                k = (np.clip(1 - r, 0, 1) ** 1.6 * 0.30 * fl)[..., None]
                a = np.asarray(img, np.float32); a = a + k * (np.array([255, 150, 60]) - a * 0.35)
                img = Image.fromarray(a.clip(0, 255).astype(np.uint8))
            if 'night' in shot:
                n = shot['night']; img = Image.fromarray((np.asarray(img, np.float32) * np.array([n, n * 1.02, n * 1.18])).clip(0, 255).astype(np.uint8))
            for (a_, b_, kind) in FADES:                                      # (re-applied: fades come before the grades above)
                if a_ <= t < b_:
                    kk = (t - a_) / (b_ - a_); kk = kk if kind == 'in' else 1 - kk
                    img = Image.blend(Image.new('RGB', img.size), img, max(0.0, min(1.0, kk)))
        if shot.get('shake') and shot['shake'][0] <= t < shot['shake'][1]:
            rng = np.random.default_rng(f); I = shot['shake'][2]; dr = 1 if f % 2 == 0 else -1
            dx, dy = dr * I * rng.uniform(-1, 3), I * rng.uniform(-2, 2); z = 1.03; big = img.resize((int(OW * z), int(OH * z)), Image.BICUBIC)
            ox, oy = int((big.width - OW) / 2 + dx), int((big.height - OH) / 2 + dy); img = big.crop((ox, oy, ox + OW, oy + OH))
        if shot.get('dark') and t >= shot['dark'][0]:
            kk = shot['dark'][1] * smooth((t - shot['dark'][0]) / 1.2)
            yy, xx = np.mgrid[0:OH, 0:OW]; r = np.sqrt(((xx - OW / 2) / (OW * 0.55)) ** 2 + ((yy - OH * 0.42) / (OH * 0.55)) ** 2)
            img = Image.fromarray((np.asarray(img, np.float32) * (1 - kk * np.clip(r * 1.1, 0, 1) ** 1.6)[..., None]).clip(0, 255).astype(np.uint8))
        if shot.get('title'):
            al = min(1, max(0, (t - 0.4) / 0.5)) * min(1, max(0, (TITLE_END - 0.3 - t) / 0.5))
            if al > 0: img = text(img, 'ठंड में ग़रीब बहू की सीक्रेट खिचड़ी', 92, 120, al)
        if shot.get('endcard'):
            al = min(1, max(0, (t - shot['t0'] - 1.0) / 0.6))
            if al > 0:
                img = text(img, 'कमेंट में ज़रूर बताइए', 84, 110, al, (255, 236, 200))
                img = text(img, 'मिलते हैं अगली कहानी में', 64, 230, al)
        return img

    def insert_frame(self, shot, t):
        """full-screen insert: the prop is shown whole (never cut), centred on a plain painted background"""
        ins = shot['insert']; lt = t - shot['t0']; u = smooth(lt / max(1e-6, shot['t1'] - shot['t0']))
        col = np.array(ins['bg'], np.float32); yy, xx = np.mgrid[0:OH, 0:OW]
        r = np.sqrt(((xx - OW / 2) / (OW * 0.7)) ** 2 + ((yy - OH / 2) / (OH * 0.7)) ** 2)
        base = col[None, None] * (1.12 - 0.35 * np.clip(r, 0, 1) ** 1.5)[..., None]
        canvas = Image.fromarray(base.clip(0, 255).astype(np.uint8)).convert('RGBA')
        k = ins['kind']; z = 1.0 + 0.06 * u; maxw, maxh = OW * 0.60, OH * 0.66
        def fit(gen, aspect):                                                # largest width whose image fits the box at full zoom
            w = min(maxw, maxh / aspect) / 1.06; return gen(int(w * z / 4) * 4)
        if k == 'tadka':
            ev = ins.get('events') or {'red': (0.1, 1.5), 'gud': 2.0, 'mirch': 2.6, 'ajwain': 3.2, 'haldi': 3.8}
            ref = props.tadka_pan(400, 0, ev); pim = fit(lambda w: props.tadka_pan(w, lt, ev), ref.height / ref.width)
            canvas = self.add_flame(canvas, t, (OW / 2, OH / 2 + pim.height * 0.48, pim.width * 0.45), 0, 0, 1.0)
        elif k == 'dibbi':
            if 'close' in ins: lid = min(1.0, max(0.0, (lt - ins['close']) / 0.7))
            elif 'open_' in ins: lid = 1.0 - min(1.0, max(0.0, (lt - 0.6) / 0.8))
            else: lid = ins.get('lid', 1.0)
            ref = props.dibbi(400, 0.0); pim = fit(lambda w: props.dibbi(w, lid), ref.height / ref.width)
        elif k == 'masala': ref = props.thali_spices(400); pim = fit(props.thali_spices, ref.height / ref.width)
        elif k == 'masala_bowl': ref = props2.masala_bowl(400); pim = fit(props2.masala_bowl, ref.height / ref.width)
        elif k == 'kadhai': ref = props.kadhai(400)[0]; pim = fit(lambda w: props.kadhai(w)[0], ref.height / ref.width)
        elif k == 'kadhai_burnt': ref = props2.kadhai_burnt(400); pim = fit(props2.kadhai_burnt, ref.height / ref.width)
        elif k == 'kadhai_empty': ref = props2.kadhai_empty(400); pim = fit(props2.kadhai_empty, ref.height / ref.width)
        elif k == 'money':
            pim = Image.new('RGBA', (int(OW * 0.6), int(OH * 0.6)), (0, 0, 0, 0))
            for j, (v, dx, dy, at) in enumerate([(20, -0.25, -0.1, 0.0), (50, 0.05, 0.05, 0.9), (20, 0.25, -0.05, 1.8), (50, -0.05, 0.22, 2.6)]):
                if lt < at: continue
                n = props2.money(int(OW * 0.26), v).rotate(-8 + 6 * j, expand=True, resample=Image.BICUBIC)
                pim.alpha_composite(n, (int(pim.width * (0.5 + dx) - n.width / 2), int(pim.height * (0.5 + dy) - n.height / 2)))
        sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([OW / 2 - pim.width * 0.44, OH / 2 + pim.height * 0.36, OW / 2 + pim.width * 0.44, OH / 2 + pim.height * 0.56], fill=(0, 0, 0, 90))
        canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(30)))
        canvas.alpha_composite(pim, dest=(int(OW / 2 - pim.width / 2), int(OH / 2 - pim.height / 2)))
        if k in ('tadka', 'kadhai') or ins.get('steam'): canvas = self.add_steam(canvas, t, [(OW / 2, OH / 2 - pim.height * 0.2, pim.width * 0.2)], 0, 0, 1.0)
        if k in ('masala', 'masala_bowl', 'kadhai'): canvas.alpha_composite(props.wisps((OW, OH), t, (OW / 2 + pim.width * 0.1, OH / 2 - pim.height * 0.2), Z=1.0))
        if ins.get('blacksmoke'): canvas = self.black_smoke(canvas, t, [(OW / 2, OH / 2 - pim.height * 0.1, pim.width * 0.2)], 0, 0, 1.0)
        img = canvas.convert('RGB')
        for (a_, b_, kind) in FADES:
            if a_ <= t < b_:
                kk = (t - a_) / (b_ - a_); kk = kk if kind == 'in' else 1 - kk
                img = Image.blend(Image.new('RGB', img.size), img, max(0.0, min(1.0, kk)))
        return img

def path_xy(path, t):
    if t <= path[0][0]: return path[0][1], path[0][2]
    for (ta, xa, ya), (tb, xb, yb) in zip(path, path[1:]):
        if ta <= t < tb: u = smooth((t - ta) / (tb - ta)); return xa + (xb - xa) * u, ya + (yb - ya) * u
    return path[-1][1], path[-1][2]

@functools.lru_cache(maxsize=64)
def eyebox(rig, pose, frame):
    """bounding box of both eyes in pose pixels: where the open and closed eye states differ"""
    o = np.asarray(Image.open(state_png(rig, pose, frame, 0, 'open')).convert('RGBA'), np.int16)
    c = np.asarray(Image.open(state_png(rig, pose, frame, 0, 'closed')).convert('RGBA'), np.int16)
    d = np.abs(o - c).sum(-1) > 80; ys, xs = np.where(d)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))

def brow_warp(im, eb):
    """worried brows: lift the inner ends of the eyebrows (a smooth upward warp of the band above the eyes)"""
    from scipy import ndimage
    ex0, ey0, ex1, ey1 = eb; ew, eh = ex1 - ex0, max(4, ey1 - ey0); a = np.asarray(im, np.float32)
    y0b, y1b = max(0, int(ey0 - 1.6 * eh)), int(ey0 + 0.1 * eh); x0b, x1b = max(0, int(ex0 - 0.15 * ew)), min(a.shape[1], int(ex1 + 0.15 * ew))
    sub = a[y0b:y1b, x0b:x1b]; hh, ww = sub.shape[:2]; yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    cxl = (ex0 + ew * 0.5) - x0b; half = ew * 0.5
    inner = np.clip(1 - np.abs(np.abs(xx - cxl) - half * 0.12) / (half * 0.75), 0, 1)
    win = np.sin(np.pi * np.clip(yy / hh, 0, 1)) ** 0.7
    dy = 0.42 * eh * inner * win
    out = np.dstack([ndimage.map_coordinates(sub[..., c], [yy + dy, xx], order=1, mode='nearest') for c in range(4)])
    a = a.copy(); a[y0b:y1b, x0b:x1b] = out
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')

@functools.lru_cache(maxsize=32)
def lap_template(col):
    """the crossed-legs part of Meera's floor-sitting pose, hands and bangles painted out, recoloured to `col`"""
    im = Image.open(state_png('village_lady_2', 'Symbol 34', 0, 0, 'open')).convert('RGBA'); W = im.width
    im = im.crop((0, 880, W, min(im.height, 1262))); a = np.asarray(im, np.float32)
    hsv = np.array(im.convert('RGB').convert('HSV')).astype(np.float32)
    cloth = (hsv[..., 0] > 95) & (hsv[..., 0] < 190) & (a[..., 3] > 0)
    lum = a[..., :3] @ np.array([0.3, 0.59, 0.11]); med = np.median(lum[cloth & (hsv[..., 0] < 150)])
    lum = np.where(cloth & (hsv[..., 0] < 150), lum, med * 0.9)                       # pallu, hand, bangles -> plain cloth
    k = np.clip(lum / med, 0.35, 1.5)[..., None]; rgb = np.array(col, np.float32)[None, None] * k + (k - 1) * 30
    al = a[..., 3].copy(); fe = 34; al[:fe] *= np.linspace(0, 1, fe)[:, None]
    out = Image.fromarray(np.dstack([rgb.clip(0, 255), al]).astype(np.uint8), 'RGBA')
    bb = out.getchannel('A').getbbox(); out = out.crop(bb)
    return out, 505 - bb[0]

@functools.lru_cache(maxsize=16)
def sack(w, what):
    """a jute sack (bajra) or a ghee tin with paneer box (Riya's share)"""
    W = w * 3; H = int(W * 1.0); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, W // 120)
    if what == 'bajra':
        d.rounded_rectangle([W * 0.12, H * 0.25, W * 0.88, H * 0.98], radius=W // 8, fill=(196, 160, 104), outline=(70, 46, 24), width=lw)
        for k in range(8): d.line([(W * 0.15, H * (0.3 + k * 0.08)), (W * 0.85, H * (0.3 + k * 0.08))], fill=(170, 134, 84), width=lw // 2)
        d.ellipse([W * 0.2, H * 0.12, W * 0.8, H * 0.38], fill=(150, 132, 84), outline=(70, 46, 24), width=lw)
        r = np.random.default_rng(2)
        for _ in range(160):
            x, y = W * r.uniform(0.25, 0.75), H * r.uniform(0.16, 0.34); d.ellipse([x - 5, y - 4, x + 5, y + 4], fill=(116, 102, 64))
    else:
        d.rectangle([W * 0.08, H * 0.35, W * 0.55, H * 0.98], fill=(214, 186, 60), outline=(70, 50, 20), width=lw)
        d.rectangle([W * 0.08, H * 0.55, W * 0.55, H * 0.75], fill=(240, 240, 230)); d.text((W * 0.14, H * 0.58), 'GHEE', fill=(160, 40, 30), font_size=int(H * 0.12))
        d.rectangle([W * 0.5, H * 0.62, W * 0.95, H * 0.98], fill=(250, 246, 236), outline=(70, 50, 20), width=lw)
        for k in range(3): d.rectangle([W * (0.55 + k * 0.13), H * 0.68, W * (0.65 + k * 0.13), H * 0.76], fill=(220, 214, 200))
    return img.resize((w, int(H / 3)), Image.LANCZOS)

def text(img, txt, size, y, alpha, color=(255, 214, 90)):
    ft = ImageFont.truetype(FONT, size); lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w = d.textlength(txt, font=ft); x = (OW - w) / 2
    for dx, dy in [(-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)]: d.text((x + dx, y + dy), txt, font=ft, fill=(60, 20, 5, int(255 * alpha)))
    d.text((x, y), txt, font=ft, fill=color + (int(255 * alpha),)); out = img.convert('RGBA'); out.alpha_composite(lay); return out.convert('RGB')

# ---------------- coughing sound ----------------
COUGH_DT = (0.0, 0.46, 0.88)                  # one coughing fit: three coughs (seconds after each COUGHS time)

def _bp(x, sr, f0, bw):
    """resonant band-pass (2-pole), the vocal-tract formants of the cough"""
    r = math.exp(-math.pi * bw / sr); th = 2 * math.pi * f0 / sr; a1, a2 = -2 * r * math.cos(th), r * r; g = 1 - r
    y = np.zeros_like(x); y1 = y2 = 0.0
    for i in range(len(x)): y0 = g * x[i] - a1 * y1 - a2 * y2; y[i] = y0; y2, y1 = y1, y0
    return y

def cough_track(sr, n):
    """an old man's chesty cough: a sharp glottal 'kh' burst (noise through throat formants), a rough voiced 'ahh' with a
    falling pitch and creak, a short airy tail, and a soft inhale before the fit; a touch of room reverb"""
    out = np.zeros(n, np.float32); rng = np.random.default_rng(11)
    def one(strength, f_start):
        L = int(0.42 * sr); tt = np.arange(L) / sr
        noise = rng.standard_normal(L)
        burst = sum(g * _bp(noise, sr, f, bw) for f, bw, g in ((520, 260, 1.0), (1150, 380, 0.75), (2450, 700, 0.45), (3600, 900, 0.25)))
        env_b = np.minimum(1, tt / 0.004) * (0.75 * np.exp(-tt / 0.045) + 0.25 * np.exp(-tt / 0.16))
        f0 = f_start * (1 - 0.35 * np.clip(tt / 0.25, 0, 1)) * (1 + 0.04 * rng.standard_normal(L).cumsum() / np.sqrt(np.arange(1, L + 1)))
        ph = 2 * np.pi * np.cumsum(f0) / sr
        glott = sum(np.sin(h * ph) / h ** 1.1 for h in range(1, 14)) * (1 + 0.5 * (rng.random(L) < 0.02))
        voiced = sum(g * _bp(glott, sr, f, bw) for f, bw, g in ((650, 160, 1.0), (1100, 220, 0.6), (2500, 400, 0.25)))
        env_v = np.clip((tt - 0.012) / 0.02, 0, 1) * np.exp(-np.clip(tt - 0.03, 0, None) / 0.09)
        tail = _bp(rng.standard_normal(L), sr, 1800, 1500) * np.clip((tt - 0.08) / 0.05, 0, 1) * np.exp(-np.clip(tt - 0.1, 0, None) / 0.09) * 0.35
        b_ = burst / (np.abs(burst).max() + 1e-6); v_ = voiced / (np.abs(voiced).max() + 1e-6); tl = tail / (np.abs(tail).max() + 1e-6) * 0.3
        x = b_ * env_b + 0.75 * v_ * env_v + tl
        return (x / (np.abs(x).max() + 1e-6) * strength).astype(np.float32)
    def inhale():
        L = int(0.35 * sr); tt = np.arange(L) / sr
        x = _bp(rng.standard_normal(L), sr, 2200, 1800) * np.sin(np.pi * tt / tt[-1]) ** 2
        return (x / (np.abs(x).max() + 1e-6) * 0.12).astype(np.float32)
    for c in COUGHS:
        k = int((c - 0.40) * sr); x = inhale()
        if 0 <= k < n: out[k:k + len(x)] += x[:max(0, n - k)]
        for j, dt in enumerate(COUGH_DT):
            k = int((c + dt) * sr); x = one((1.0, 0.85, 0.7)[j], (150, 140, 128)[j])
            if 0 <= k < n: out[k:k + len(x)] += x[:max(0, n - k)]
    ir_t = np.arange(int(0.25 * sr)) / sr; ir = rng.standard_normal(len(ir_t)) * np.exp(-ir_t / 0.06); ir[0] = 0; ir /= np.abs(ir).sum() / 2.5
    nz = np.nonzero(out)[0]
    if len(nz):
        a0, a1 = max(0, nz[0] - 10), min(n, nz[-1] + len(ir))
        seg = out[a0:a1]; wet = np.convolve(seg, ir)[:len(seg)]; out[a0:a1] = seg + 0.18 * wet
    return out

def mix_audio(path_out):
    import soundfile as sf
    y, sr = sf.read(VO, dtype='float32')
    c = cough_track(sr, len(y)) * 0.30
    y = y + (c[:, None] if y.ndim == 2 else c)
    sf.write(path_out, np.clip(y, -1, 1), sr)

# ---------------- audits ----------------
def check():
    bad = 0; speaker_off = 0
    for s in SHOTS:
        if s['type'] == 'insert': continue
        for u in np.linspace(0, 1, 13):
            cut = cut_heads(lerp_cam(s['cam0'], s['cam1'], u), s['actors'], s['type'] not in ('wide', 'insert'))
            if cut: print(f"CUT {s['t0']:7.2f} {s['setname']:14s} {s['type']:5s} u={u:.2f} {cut}"); bad += 1; break
        roles = [a['role'] for a in s['actors']]
        if s['who'] != 'Narrator' and s['type'] != 'insert':
            ok = s['who'] in roles and heads_in(s['cam0'], [a for a in s['actors'] if a['role'] == s['who']], 0.0)
            if not ok: print(f"SPEAKER OFF {s['t0']:7.2f} {s['who']} in {s['setname']}"); speaker_off += 1
    jumps = 0
    for p_, s in zip(SHOTS, SHOTS[1:]):                                  # jump cut: same set, nearly the same framing
        if s['setname'] != p_['setname'] or 'insert' in (s['type'], p_['type']): continue
        if is_jump(p_['cam1'], s['cam0']):
            print(f"JUMP {s['t0']:7.2f} {s['setname']:14s} {p_['type']}->{s['type']}"); jumps += 1
    loose = [s for s in SHOTS if s['type'] in VIEW and s['cam0'][2] >= 3000]
    for s in loose: print(f"LOOSE {s['t0']:7.2f} {s['setname']:14s} {s['type']} {s['focus']} w={s['cam0'][2]:.0f}")
    low = [s for s in SHOTS if s['type'] in HEAD_TOP and head_top(s, s['cam0']) > HEAD_TOP[s['type']] + 0.10]
    for s in low: print(f"HEADROOM {s['t0']:7.2f} {s['setname']:14s} {s['type']} {s['focus']} top={head_top(s, s['cam0']):.2f}")
    print(jumps, 'jump cuts;', len(loose), 'singles framed as wides;', len(low), 'singles with the head low in the frame')
    print(len(SHOTS), 'shots;', bad, 'with a cut head;', speaker_off, 'where the speaker is not in frame')
    durs = [s['t1'] - s['t0'] for s in SHOTS]; print('shot length min %.1f  median %.1f  max %.1f s' % (min(durs), np.median(durs), max(durs)))
    print('sets used:', len({s['setname'] for s in SHOTS}), ' backgrounds used:', len({s['bg'] for s in SHOTS}), ' coughs:', len(COUGHS))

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
        base, hide = split_pose(pose)
        by.setdefault(tuple(m['size']), []).append((rigs[rig].svg(base, pf, mouth=mouth, eye=eye, hide=hide, scale=m['scale'], size=tuple(m['size']), origin=tuple(m['origin'])), state_png(rig, pose, pf, mouth, eye)))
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
        for s in SHOTS: print(f"{s['t0']:7.2f}-{s['t1']:7.2f} T{s['turn']:<2} {s['who']:10s} {s['setname']:14s} {s['type']:6s} {s['focus']} cam {tuple(int(v) for v in s['cam0'])}->{tuple(int(v) for v in s['cam1'])}")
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
    wav = out + '.mix.wav'; mix_audio(wav)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', out + '.list', '-i', wav, '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    for p in parts + [out + '.list', wav]: os.remove(p)
    print('done', out)

if __name__ == '__main__':
    main()
