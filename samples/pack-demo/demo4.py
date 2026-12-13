"""Animation test: 2 women + 2 men from the Drive cast — idle, blink, talking, walking and sitting.

Talking follows the reference episode (watched end to end, talking shots measured frame by frame):
  * no hand gestures — the arms stay in the character's own drawn rest pose;
  * the upper body leans 2-3 deg forward from the waist on phrases (ease in ~0.55 s, back ~0.7 s, then rests
    1.5-2.5 s) and the head adds ~1.5 deg;
  * one lip set: every talking mouth is the character's OWN lips (same size, same corners) opened — the lower lip
    drops, the upper lip lifts a little, teeth / mouth inside show between (lipset.py). Nothing is pasted over the
    closed lips, so they can never show behind a talking mouth.
Standing characters: their own Silent_Straight art on an arm kit (arms only move for the walk swing);
blinks built from the character's own eye + the pack's closed-eye line.
Seated women: their own Seated drawing (same as Teen Bahuen scene 1), same lip set + lean.

usage: python3 demo4.py out.mp4 [--frames a:b] [--still t1,t2,..] [--jobs n]
"""
import sys, os, math, json, subprocess, functools, zlib, glob
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', 'green-screen-animation', 'tools'); STORY = os.path.join(HERE, '..', 'khichdi-story')
sys.path.insert(0, TOOLS); sys.path.insert(0, STORY)
from pose2 import Kit2
from face2 import Face2, BLINK
from lipset import LipSet
from rig import Character, blink_state
import lipsync, props

S = os.environ.get('DEMO_S', '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad')
A4 = f'{S}/anim4'
OW, OH, FPS = 1920, 1080, 30
BGF = f'{S}/story/bgs/BG02_Family_Courtyard_Day.webp'
VO = f'{S}/tb/vo.mp3'

CAST = {   # code: (pack name, native facing of the Silent_Straight drawing, gender)
    'B02': ('Bahu 2', 'right', 'f'), 'B04': ('Bahu 4', 'right', 'f'),
    'M01': ('Husband 1', 'right', 'm'), 'M02': ('Husband 2', 'left', 'm')}

# ---------------- timeline ----------------
# voice lines (source seconds in the Teen Bahuen voiceover) placed on the demo timeline
LINES = [  # who, demo start, src t0, src t1, gestures [(rel t0, rel t1, pose)]
    ('B02', 7.0, 19.46, 24.53, []),           # no hand gestures while talking (reference)
    ('M02', 12.6, 7.10, 12.27, []),
    ('B04', 18.3, 51.98, 57.22, []),
    ('M01', 24.0, 34.37, 40.88, []),
    ('B04', 45.2, 13.14, 16.21, []),          # seated line
]
T_END = 50.0
FLOOR = 1880            # courtyard ground line (world y of the feet in the front row)
SCALE = 0.5             # sprite px -> world px (standing ≈ 890 world px tall)

# shots: (t0, t1, cam0, cam1, caption)  cam = (cx, cy, width) in world px
SHOTS = [
    (0.0, 7.0, (1900, 1420, 2700), (1900, 1400, 2500), 'Idle + eye blink'),
    (7.0, 12.6, (1380, 1300, 1500), (1420, 1290, 1400), 'Talking'),
    (12.6, 18.3, (1700, 1300, 1450), (1660, 1290, 1400), 'Talking'),
    (18.3, 24.0, (2180, 1300, 1450), (2200, 1290, 1400), 'Talking'),
    (24.0, 31.0, (2660, 1300, 1450), (2620, 1290, 1400), 'Talking'),
    (31.0, 39.0, (1900, 1420, 2500), (1940, 1420, 2500), 'Walking'),
    (39.0, 50.0, (1900, 1390, 2300), (1900, 1350, 1900), 'Sitting'),
]

# standing positions (world x) in the idle / talking part
POS = {'B02': 1250, 'M02': 1720, 'B04': 2200, 'M01': 2680}


def smooth(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def lerp(a, b, u): return a + (b - a) * u


# ---------------- actors ----------------
class Stand:
    """standing pack character on an arm2 kit"""
    def __init__(self, code):
        name, self.native, self.g = CAST[code]
        self.code = code
        self.K = Kit2(f'{A4}/kits/{code}', f'{A4}/arms/Arm Pivots.csv', name, f'{A4}/layers/{name}.psd')
        sprite = np.array(Image.open(glob.glob(f'{S}/drivechars/{code}*/01_Silent_Straight.png')[0]).convert('RGBA')).astype(np.float32)
        self.pad = self.K.pad
        P_ = self.pad
        self.orig = np.zeros(self.K.body.shape, np.float32)       # the untouched drawing (arms at rest = as drawn)
        self.orig[P_:P_ + sprite.shape[0], P_:P_ + sprite.shape[1]] = sprite
        self.F = Face2(sprite, f'{A4}/face/{code}', pad=self.pad)
        mx, my = json.load(open(f'{A4}/face/{code}/face.json'))['mouths']['REST']
        mh, mw = np.array(Image.open(f'{A4}/face/{code}/mouth_REST.png')).shape[:2]
        self.F.mouths = LipSet(sprite, (mx, my, mx + mw, my + mh), self.g).patches     # own-lips mouth set
        self.neck = (self.pad + mx + mw / 2, self.pad + my + mh + 40)                  # head pivot (under the chin)
        al = self.K.body[..., 3] > 128
        ys, xs = np.where(al); self.feet = ((xs[ys > ys.max() - 40].min() + xs[ys > ys.max() - 40].max()) / 2, ys.max())
        self.H = ys.max() - ys.min()
        self.waist = (self.feet[0], ys.min() + 0.46 * self.H)
        self.seed = zlib.crc32(code.encode()) % 57
        if self.g == 'm': self._legs_setup()

    def _legs_setup(self):
        """split the trousers below the hip into two legs (scissor walk)"""
        b = self.K.body; al = b[..., 3] > 128; cx = int(self.feet[0])
        y = int(self.feet[1] - self.H * 0.6)
        while y < self.feet[1] and al[y, cx - 3:cx + 4].any(): y += 1     # crotch: first row the middle is empty
        gap = np.where(~al[y + 30, cx - 60:cx + 60])[0]
        self.crotch = (cx - 60 + (gap.mean() if len(gap) else 60), y)
        self.hip_y = y - 60
        rows = al[y + 40]
        xs = np.where(rows)[0]
        lx = xs[xs < self.crotch[0]]; rx = xs[xs > self.crotch[0]]
        self.leg_piv = {'L': ((lx.min() + lx.max()) / 2, self.hip_y), 'R': ((rx.min() + rx.max()) / 2, self.hip_y)}

    def arm_angles(self, t, gest, walk=None):
        """forearm angles + hand types from a gesture list [(t0, t1, pose)] (absolute times)"""
        ang = {'L': 0.0, 'R': 0.0}; hand = {'L': None, 'R': None}
        D = 0.3
        for (g0, g1, pose) in gest:
            if g0 - 0.01 <= t < g1 + D:
                u = smooth((t - g0) / D) if t < g1 else 1 - smooth((t - g1) / D)
                beat = math.sin(2 * math.pi * 0.9 * t + self.seed) * 0.6 + math.sin(2 * math.pi * 1.7 * t + self.seed * 0.7) * 0.4
                for s in 'LR':
                    d = self.K.fore_delta(pose, s); h = self.K.hand_for(pose, s)
                    if abs(d) < 8: continue
                    ang[s] = d * u + (4.0 * beat * u * (1 if d > 0 else -1) if t < g1 else 0)
                    if h is not None and u > 0.45: hand[s] = h
        if walk is not None:                        # arms swing against the legs
            ph = walk
            ang['L'] += 9 * math.sin(ph); ang['R'] += 9 * math.sin(ph)
        return ang, hand

    def render(self, t, f, mouth, gest, walk_phase=None, blink_off=0, lean=(0.0, 0.0)):
        ang, hand = self.arm_angles(t, gest, walk_phase)
        body = self.K.body
        if walk_phase is not None: body = self.walk_body(walk_phase)
        if walk_phase is None and all(abs(v) < 0.01 for v in ang.values()) and not any(hand.values()):
            out = self.orig.copy()                         # rest pose: the original art, no kit seams at all
        else:
            out = self.K.render(ang, hand, body=body)
        k = (f - self.seed - blink_off) % 62
        lid = BLINK[k - 1] if 1 <= k <= len(BLINK) else 0.0
        self.F.draw(out, lid, mouth)
        fwd = 1.0 if self.native == 'right' else -1.0
        return lean_warp(out, self.waist, 0.08 * self.H, fwd * lean[0], self.neck, 28, fwd * lean[1])

    def walk_body(self, ph):
        """3/4 view walk: the legs take turns — one foot lifts and steps forward while the other stays planted
        (rotating the legs in the picture plane would only splay or cross them in this view)"""
        b = self.K.body; H, W = b.shape[:2]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        fwd = 1.0 if self.native == 'right' else -1.0
        liftL, liftR = max(0.0, math.sin(ph)), max(0.0, -math.sin(ph))
        fy = self.feet[1]
        if self.g == 'm':
            cx = self.crotch[0]; hy = self.hip_y
            w = np.clip((yy - hy) / (fy - hy), 0, 1) ** 1.3
            lift = np.where(xx < cx, liftL, liftR)
            dy = -58.0 * lift * w; dx = fwd * 30.0 * lift * w
        else:   # sari: the hem swishes, the feet under it take turns
            y0 = fy - self.H * 0.42
            w = np.clip((yy - y0) / (fy - 50 - y0), 0, 1) ** 1.5
            dx = 7.0 * math.sin(ph) * w
            feet = yy > fy - 60
            lift = np.where(xx < self.feet[0], liftL, liftR)
            dx = np.where(feet, fwd * 16.0 * lift, dx); dy = np.where(feet, -20.0 * lift, 0)
        return cv2.remap(b, (xx - dx).astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_LINEAR)


def lean_warp(img, waist, band, deg_t, neck, band_h, deg_h):
    """talking lean: the upper body rotates about the waist (blended over +-band so the cloth bends), the head
    rotates a little more about the neck. Positive = top moves right. img: RGBA float32 (straight alpha)."""
    if abs(deg_t) < 0.02 and abs(deg_h) < 0.02: return img
    H, W = img.shape[:2]
    ys, xs = np.where(img[..., 3] > 2)
    y0, y1 = max(0, ys.min() - 40), min(H, int(waist[1] + band + 2))          # rows below the bend do not move
    x0, x1 = max(0, xs.min() - 60), min(W, xs.max() + 60)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    sx, sy = xx.copy(), yy.copy()
    for (cx, cy), b, deg in ((waist, band, deg_t), (neck, band_h, deg_h)):
        if abs(deg) < 0.02: continue
        w = np.clip((cy + b - yy) / (2 * b), 0, 1); w = w * w * (3 - 2 * w)
        a = -np.radians(deg) * w                      # inverse map: rotate back
        dx, dy = xx - cx, yy - cy
        sx += dx * np.cos(a) - dy * np.sin(a) + cx - xx
        sy += dx * np.sin(a) + dy * np.cos(a) + cy - yy
    pm = img.copy(); pm[..., :3] *= pm[..., 3:4] / 255
    win = cv2.remap(pm, sx, sy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0).clip(0, 255)
    win[..., :3] = np.where(win[..., 3:4] > 1e-3, win[..., :3] / np.maximum(win[..., 3:4] / 255, 1e-3), 0)
    out = img.copy(); out[y0:y1, x0:x1] = win
    return out


SIT = {  # seated drawing -> standing scale (eye spacing standing / seated), stool (x frac, seat y frac, width frac)
    'B02': (84 / 95.5, (0.27, 0.66, 0.50), 'right'), 'B04': (82 / 90.0, (0.67, 0.60, 0.50), 'left')}   # + facing as drawn


class Seated:
    """seated woman: her own Seated drawing (tb parts rig), faces right as drawn"""
    def __init__(self, code, pose='sit_floor'):
        self.C = Character(f'{S}/tb/parts/{code}'); self.pose = pose; self.code = code
        self.seed = zlib.crc32(code.encode()) % 57
        self.k, self.stool, self.native = SIT[code]
        P = self.C.poses[pose]; M = self.C.rig[pose]['mouth']
        self.L = LipSet(P['img'].astype(np.float32), (M['x0'], M['y0'], M['x1'], M['y1']), 'f')
        pad = 88; H0 = P['img'].shape[0] - 2 * pad
        ax, ay = Character.feet_anchor(P['img'])
        self.waist = (ax, self.stool[1] * H0 + pad - 0.05 * H0)
        self.neck = ((M['x0'] + M['x1']) / 2, M['y1'] + 40)
        self.band = 0.05 * H0

    def render(self, t, f, mouth, lean=(0.0, 0.0)):
        C = self.C; P = C.poses[self.pose]
        eye = blink_state(f, self.seed + 11)
        img = C.face(self.pose, 'REST', eye, 0.0).astype(np.float32)
        self.L.draw(img, mouth)                      # own-lips mouth set (REST / MBP = the drawn lips)
        if C.kits.get(self.pose) is not None:
            img = C.kit_pose(self.pose, img, 0.0, 0.0)   # arms stay at rest while talking
        head = 1.0 * math.sin(2 * math.pi * (f + self.seed * 7) / 180)
        breath = P['H'] * 0.006 * (0.5 - 0.5 * math.cos(2 * math.pi * (f + self.seed * 5) / 90))
        img = C.warp(self.pose, img, head_deg=head, breath=breath)
        fwd = 1.0 if self.native == 'right' else -1.0
        img = lean_warp(img.astype(np.float32), self.waist, self.band, fwd * lean[0], self.neck, 26, fwd * lean[1])
        return img, Character.feet_anchor(P['img'])


# ---------------- the demo ----------------
class Demo:
    def __init__(self):
        self.bg = Image.open(BGF).convert('RGB')
        self.n = int(T_END * FPS)
        self.audio = f'{S}/anim4/demo_audio.wav'
        if not os.path.exists(self.audio): self.build_audio()
        y, sr = lipsync.load_audio(self.audio)
        rms, cen = lipsync.frame_features(y, sr, FPS, self.n); ons = lipsync.onsets(y, sr, FPS, self.n)
        self.turns = {}
        for who, d0, s0, s1, g in LINES:
            key = who + ('_sit' if d0 > 40 else '')
            self.turns.setdefault(key, []).append((d0, d0 + s1 - s0))
        self.mouths = {k: lipsync.visemes(rms, cen, v, FPS, ons) for k, v in self.turns.items()}
        self.gest = {}
        for who, d0, s0, s1, g in LINES:
            self.gest.setdefault(who, []).extend([(d0 + a, d0 + b, p) for a, b, p in g])
        self.st = {c: Stand(c) for c in CAST}
        self.sit = {c: Seated(c) for c in ('B02', 'B04')}
        self.font = None
        for fp in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf']:
            if os.path.exists(fp): self.font = ImageFont.truetype(fp, 34)

    def build_audio(self):
        parts = []; flt = []
        for i, (who, d0, s0, s1, g) in enumerate(LINES):
            flt.append(f'[0:a]atrim={s0}:{s1},asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st={s1 - s0 - 0.08:.2f}:d=0.08,adelay={int(d0 * 1000)}|{int(d0 * 1000)}[a{i}]')
        mix = ''.join(f'[a{i}]' for i in range(len(LINES)))
        fc = ';'.join(flt) + f';{mix}amix=inputs={len(LINES)}:normalize=0,apad=whole_dur={T_END}[out]'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VO, '-filter_complex', fc, '-map', '[out]', '-ac', '2', '-ar', '48000', '-t', str(T_END), self.audio], check=True)

    def lean(self, key, t):
        """(torso deg, head deg) talking lean, measured on the reference: forward lean on a phrase, ease in 0.55 s,
        hold 0.2 s, ease back 0.7 s, rest 1.4-2.4 s; head follows with a little extra"""
        v = 0.0
        for i, (s0, s1) in enumerate(self.turns.get(key, [])):
            if not (s0 - 0.1 <= t <= s1 + 1.6): continue
            tk = s0 + 0.08; k = 0
            while tk < s1 - 0.5:
                amp = 1.0 if k % 2 == 0 else 0.7
                u = t - tk
                if 0 <= u < 1.45:
                    p = smooth(u / 0.55) if u < 0.55 else (1.0 if u < 0.75 else 1 - smooth((u - 0.75) / 0.7))
                    v = max(v, amp * p)
                k += 1; tk += 2.6 + 0.9 * ((zlib.crc32(f'{key}{i}{k}'.encode()) % 100) / 100.0)
        return 2.6 * v, 1.6 * v

    def mouth(self, key, f):
        m = self.mouths.get(key)
        if m is None: return 'REST'
        v = m[f]
        if v == 'MBP': return 'REST'
        if v == 'E' and (f // 3) % 5 == 2: return 'SOFT'
        return v

    # ---- staging: where everyone is at time t ----
    def staging(self, t):
        """list of dicts: who, kind ('stand'|'sit'), x, floor, face, walk phase, z"""
        out = []
        if t < 31.0:
            for c, x in POS.items():
                face = None
                out.append(dict(who=c, kind='stand', x=x, floor=FLOOR, face=None, walk=None))
            return out
        if t < 39.0:                                   # walking: M02 crosses right->left, B02 left->right
            u = (t - 31.0)
            out.append(self.walker('M02', u, 3150, -1, speed=190))
            out.append(self.walker('B02', u - 0.6, 620, +1, speed=170))
            out.append(dict(who='M01', kind='stand', x=2700, floor=FLOOR - 170, face='left', walk=None))
            out.append(dict(who='B04', kind='stand', x=1150, floor=FLOOR - 170, face='right', walk=None))
            return out
        # sitting: B02 and B04 walk a few steps to their mudhas and sit; the men stand behind and listen
        out.append(dict(who='M02', kind='stand', x=1160, floor=FLOOR - 150, face='right', walk=None))
        out.append(dict(who='M01', kind='stand', x=2700, floor=FLOOR - 150, face='left', walk=None))
        for c, x_from, x_to, t_sit in (('B02', 1450, 1640, 41.0), ('B04', 2390, 2180, 41.8)):
            sf = 'right' if x_to > x_from else 'left'
            if t < t_sit - 0.1:
                u = max(0.0, t - 39.2); d = x_to - x_from; dur = abs(d) / 160
                if u < dur:
                    out.append(dict(who=c, kind='stand', x=x_from + d * (u / dur), floor=FLOOR, face=sf, sit_face=sf, walk=u * 160 / 95 * math.pi, stool=x_to))
                else:
                    out.append(dict(who=c, kind='stand', x=x_to, floor=FLOOR, face=sf, sit_face=sf, walk=None, stool=x_to, dip=t - (t_sit - 0.1)))
            else:
                out.append(dict(who=c, kind='sit', x=x_to, floor=FLOOR, t_sit=t_sit, stool=x_to, face=sf, sit_face=sf))
        return out

    def walker(self, c, u, x0, d, speed):
        u = max(0.0, u)
        stride = 119.0 if CAST[c][2] == 'm' else 95.0   # world px per half cycle = how far a 9 deg leg swing moves the foot
        return dict(who=c, kind='stand', x=x0 + d * speed * u, floor=FLOOR + (20 if c == 'M02' else 0),
                    face='right' if d > 0 else 'left', walk=(speed * u / stride) * math.pi)

    # ---- frame ----
    def frame(self, f):
        t = f / FPS
        sh = next(s for s in SHOTS if s[0] <= t < s[1]) if t < SHOTS[-1][1] else SHOTS[-1]
        u = smooth((t - sh[0]) / (sh[1] - sh[0]))
        cx, cy, cw = (lerp(a, b, u) for a, b in zip(sh[2], sh[3]))
        ch = cw * OH / OW; x0 = cx - cw / 2; y0 = cy - ch / 2
        bw, bh = self.bg.size
        x0 = min(max(0, x0), bw - cw); y0 = min(max(0, y0), bh - ch)
        Z = OW / cw
        canvas = self.bg.resize((OW, OH), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)).convert('RGBA')
        acts = sorted(self.staging(t), key=lambda a: a['floor'])
        for a in acts:
            if a.get('stool') is not None: self.draw_mudha(canvas, a, x0, y0, Z)
            if a['kind'] == 'stand': self.draw_stand(canvas, a, t, f, x0, y0, Z)
            else: self.draw_sit(canvas, a, t, f, x0, y0, Z)
        img = canvas.convert('RGB')
        if self.font is not None:
            d = ImageDraw.Draw(img); txt = sh[4]
            d.rounded_rectangle([28, 26, 28 + 22 * len(txt) + 30, 80], 12, fill=(20, 20, 20))
            d.text((44, 34), txt, fill=(255, 255, 255), font=self.font)
        if t < 0.4: img = Image.blend(Image.new('RGB', img.size), img, t / 0.4)
        if t > T_END - 0.5: img = Image.blend(Image.new('RGB', img.size), img, max(0.0, (T_END - t) / 0.5))
        return img

    def draw_mudha(self, canvas, a, x0, y0, Z):
        """woven mudha where the seated pose's hips go (also drawn while she walks up to it)"""
        A = self.sit[a['who']]; P = A.C.poses[A.pose]; img = P['img']
        ax, ay = Character.feet_anchor(img)
        sc = SCALE * A.k * self.depth(a['floor']); mirror = a.get('sit_face', a.get('face')) != A.native
        pad = 88; H0, W0 = img.shape[0] - 2 * pad, img.shape[1] - 2 * pad
        fx, sy_, sw_ = A.stool
        px_ = (1 - fx) * W0 + pad if mirror else fx * W0 + pad
        ax_m = img.shape[1] - ax if mirror else ax
        seat = a['floor'] + (sy_ * H0 + pad - ay) * sc            # world y of her seat
        g = (a['floor'] - 8) - seat                                 # stool stands just behind her feet
        wpx = max(16, int(round(g / 0.99 * Z / 4)) * 4)
        mud = props.mudha(wpx)
        ML = (a['stool'] + (px_ - ax_m) * sc - x0) * Z - mud.width / 2
        MT = (seat - y0) * Z - mud.height * 0.10
        canvas.alpha_composite(mud, (int(round(ML)), int(round(MT))))

    def paste_sprite(self, canvas, img, ax, ay, a, x0, y0, Z, scale, mirror):
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8), 'RGBA')
        bb = im.getbbox(); im = im.crop(bb); ax -= bb[0]; ay -= bb[1]
        if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
        s = scale; X, Yf = a['x'], a['floor']
        L = (X - ax * s - x0) * Z; T = (Yf - ay * s - y0) * Z
        R = L + im.width * s * Z; B = T + im.height * s * Z
        ox0, oy0, ox1, oy1 = math.ceil(L), math.ceil(T), math.floor(R), math.floor(B)
        if ox1 <= 0 or oy1 <= 0 or ox0 >= OW or oy0 >= OH: return
        k = 1 / (s * Z); box = ((ox0 - L) * k, (oy0 - T) * k, (ox1 - L) * k, (oy1 - T) * k)
        spr = im.convert('RGBa').resize((ox1 - ox0, oy1 - oy0), Image.LANCZOS, box=box).convert('RGBA')
        # contact shadow
        shl = Image.new('L', (OW, OH), 0); dd = ImageDraw.Draw(shl)
        sx, sy = (X - x0) * Z, (Yf - y0) * Z; rx = 240 * s * Z
        dd.ellipse([sx - rx, sy - rx * 0.15, sx + rx, sy + rx * 0.15], fill=85)
        canvas.paste((40, 25, 12), (0, 0), shl.filter(ImageFilter.GaussianBlur(max(2, 10 * s * Z))))
        canvas.alpha_composite(spr.crop((max(0, -ox0), max(0, -oy0), spr.width, spr.height)), dest=(max(0, ox0), max(0, oy0)))

    def draw_stand(self, canvas, a, t, f, x0, y0, Z):
        A = self.st[a['who']]
        mouth = self.mouth(a['who'], f) if t < 40 else 'REST'
        lean = self.lean(a['who'], t) if t < 40 and a.get('walk') is None else (0.0, 0.0)
        img = A.render(t, f, mouth, self.gest.get(a['who'], []), a.get('walk'), lean=lean)
        # idle sway + breathing (about the feet), walking bob
        fx, fy = A.feet
        sway = 0.35 * math.sin(2 * math.pi * (t * 0.23 + A.seed * 0.1))
        bob = 0.0
        if a.get('walk') is not None: bob = -4.0 * abs(math.sin(a['walk']))
        breath = 1 + 0.004 * (0.5 - 0.5 * math.cos(2 * math.pi * (t / 3.0 + A.seed * 0.05)))
        ys, xs = np.where(img[..., 3] > 2)                   # work on the sprite's box only
        bx0, by0 = max(0, xs.min() - 30), max(0, ys.min() - 30)
        img = img[by0:ys.max() + 31, bx0:xs.max() + 31]; fx, fy = fx - bx0, fy - by0
        pm = img.copy(); pm[..., :3] *= pm[..., 3:4] / 255
        H, W = img.shape[:2]
        Mfull = cv2.getRotationMatrix2D((float(fx), float(fy)), sway, 1.0)
        S2 = np.array([[1, 0, 0], [0, breath, fy * (1 - breath) + bob], [0, 0, 1]], np.float64)
        Mf = (S2 @ np.vstack([Mfull, [0, 0, 1]]))[:2]
        w = cv2.warpAffine(pm, Mf, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0).clip(0, 255)
        w[..., :3] = np.where(w[..., 3:4] > 1e-3, w[..., :3] / np.maximum(w[..., 3:4] / 255, 1e-3), 0)
        face = a.get('face') or A.native
        self.paste_sprite(canvas, w, fx, fy, a, x0, y0, Z, SCALE * self.depth(a['floor']), face != A.native)

    @staticmethod
    def depth(floor): return 1 - (FLOOR - floor) * 0.0005

    def draw_sit(self, canvas, a, t, f, x0, y0, Z):
        A = self.sit[a['who']]
        key = a['who'] + '_sit'
        mouth = self.mouth(key, f)
        img, (ax, ay) = A.render(t, f, mouth, self.lean(key, t))
        # settle: drop onto the stool over 0.25 s after sitting
        k = min(1.0, (t - a['t_sit']) / 0.25)
        ay = ay + (1 - smooth(k)) * 40
        sc = SCALE * A.k * self.depth(a['floor']); mirror = a['face'] != A.native
        self.draw_mudha(canvas, a, x0, y0, Z)
        self.paste_sprite(canvas, img, ax, ay, a, x0, y0, Z, sc, mirror)


def render(out, frames, jobs, stills=None):
    if jobs > 1 and not stills:          # the parent only cuts the audio; each worker builds its own scene
        audio = f'{S}/anim4/demo_audio.wav'
        if not os.path.exists(audio): Demo.build_audio(type('A', (), {'audio': audio})())
        n = int(T_END * FPS); a, b = frames if frames else (0, n)
        ch = np.linspace(a, b, jobs + 1).astype(int); procs = []; parts = []
        for i in range(jobs):
            p = f'{out}.part{i}.mp4'; parts.append(p)
            procs.append(subprocess.Popen([sys.executable, __file__, p, '--frames', f'{ch[i]}:{ch[i + 1]}', '--jobs', '1']))
        bad = [p.wait() for p in procs]
        assert not any(bad), bad
        with open(out + '.list', 'w') as fh: fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', out + '.list', '-i', audio,
                        '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
        for p in parts + [out + '.list']: os.remove(p)
        return
    D = Demo()
    if stills:
        ims = [D.frame(int(round(t * FPS))) for t in stills]
        for i, im in enumerate(ims): im.save(out.replace('.jpg', f'_{i}.png'))
        cols = 3; w, h = 640, 360; sheet = Image.new('RGB', (cols * w, ((len(ims) + cols - 1) // cols) * h))
        for i, im in enumerate(ims): sheet.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
        sheet.save(out); return
    a, b = frames if frames else (0, D.n)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-threads', '2', out], stdin=subprocess.PIPE)
    for f in range(a, b): enc.stdin.write(D.frame(f).tobytes())
    enc.stdin.close(); assert enc.wait() == 0


if __name__ == '__main__':
    out = sys.argv[1]; args = sys.argv[2:]
    frames = None; jobs = 3; stills = None
    if '--frames' in args: x, y = args[args.index('--frames') + 1].split(':'); frames = (int(x), int(y))
    if '--jobs' in args: jobs = int(args[args.index('--jobs') + 1])
    if '--still' in args: stills = [float(v) for v in args[args.index('--still') + 1].split(',')]
    render(out, frames, jobs, stills)
