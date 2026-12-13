"""Teen Bahuon - scene 1 "पहला दिन — खाली टिफिन" (voice-over 0:00-2:22.6), version 3: the whole scene in the KITCHEN.

User notes for this version:
  * the scene is the kitchen (script: "रसोई में नल के नीचे खाली बाल्टी ... तीन खुले टिफिन"): Rajesh asks for his
    tiffin, his brother Deepak comes into the kitchen asking for his sweater, the three bahus are in the kitchen;
  * the kitchen is set before anything happens: the three open tiffins together in one place on the counter, the
    empty balti under the tap, last night's kadhai on the stove (Saas looks at it later), the calendar + milk bill
    on the fridge, the laundry basket in the corner;
  * every utensil sits ON the counter (nothing below the counter top);
  * the sabzi in the kadhai is old and dry, not fresh (no steam);
  * the props are Google's open-source Noto Emoji vectors (props_noto.py), except the steel tiffins (no Noto one);
  * characters face each other: bahus on the left facing right, the men on the right facing left (their own 3/4
    drawings face left), Saas comes in from the house side and faces the bahus;
  * 3/4 drawings only, no hand gestures, own-lips mouths, blinks from each drawing's own eye.

usage: python3 scene1_v3.py out.mp4 [--frames a:b] [--still t1,t2,..] [--jobs n]
"""
import sys, os, math, json, subprocess, zlib, glob
import numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', 'green-screen-animation', 'tools'); STORY = os.path.join(HERE, '..', 'khichdi-story')
PACK = os.path.join(HERE, '..', 'pack-demo')
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS); sys.path.insert(0, STORY); sys.path.insert(0, PACK)
from face2 import Face2, BLINK
from lipset import LipSet
import lipsync, props, props_tb, props_noto
from demo4 import lean_warp, smooth, lerp

Image.MAX_IMAGE_PIXELS = None
S = os.environ.get('DEMO_S', '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad')
A4 = f'{S}/anim4'; BG5 = f'{S}/bg5'
OW, OH, FPS = 1920, 1080, 30
VO = f'{S}/tb/vo.mp3'
T_END = 142.6

# ---------------- voice (speaker turns, measured on the voice-over) ----------------
TURNS = [('N', 0.00, 6.43), ('Rajesh', 7.13, 12.24), ('Kiran', 13.14, 16.17), ('Rajesh', 16.82, 18.72),
         ('Meena', 19.47, 24.49), ('N', 25.09, 33.69), ('Deepak', 34.39, 40.85), ('Mohan', 41.59, 45.61),
         ('Deepak', 46.25, 51.32), ('Rani', 52.00, 57.16), ('N', 57.84, 66.89), ('Shanti', 67.70, 81.19),
         ('Kiran', 81.80, 89.87), ('Meena', 90.53, 97.20), ('Rani', 97.86, 103.94), ('Shanti', 104.66, 107.62),
         ('N', 108.26, 119.83), ('Hari', 120.58, 122.42), ('Rani', 123.09, 129.91), ('Shanti', 130.56, 135.60),
         ('N', 136.24, 141.91)]

# ---------------- cast ----------------
# name: code, drawing, gender, native facing (measured: face centre vs head), own-eye blink, figure height on plate 22
FY = 3950                                   # feet on the kitchen floor (plate 22: 1 m ≈ 1940 px)
CAST = {
    'Kiran':  ('B03', '01_Silent_Straight', 'f', 'right', False, 3000),
    'Meena':  ('B02', '01_Silent_Straight', 'f', 'right', False, 3000),
    'Rani':   ('B04', '01_Silent_Straight', 'f', 'left', False, 3000),
    'Shanti': ('S01', '01_Silent_Straight', 'f', 'right', False, 2880),
    'Rajesh': ('M02', '03_Seated_Listening', 'm', 'left', True, 2650),
    'Mohan':  ('M04', '03_Seated_Listening', 'm', 'left', True, 2650),
    'Deepak': ('M01', '02_Walking_With_Bag', 'm', 'left', True, 3250),
    'Hari':   ('S02', '03_Walking_With_Chai', 'm', 'left', False, 3120),
}
SEATED = ('Rajesh', 'Mohan')
SEAT = {'Rajesh': (560, 1235), 'Mohan': (560, 1240)}     # drawing px: middle of the seat under the hips (native view)
GAZE = {'Rajesh': -0.6}     # his drawing turns left but its eyes look right: the irises slide left, onto Kiran
# plate-22 x of each person (chest)
POS = {'Rani': 1500, 'Meena': 2150, 'Kiran': 2800, 'Rajesh': 5000, 'Mohan': 5820, 'Deepak': 6650, 'Shanti': 6500,
       'Hari': 4250}
RANI_FRIDGE = (108.0, 1330)                 # from here Rani is at the fridge
DEEPAK_IN = (30.6, 33.6, 8150)              # walks in from the house side (right): t0, t1, start x
DEEPAK_OUT = (57.6, 59.8, 8250)             # ... and goes back out after Rani's answer
SHANTI_IN = (58.7, 61.9, 8150)              # Saas comes in from the same side
HARI_IN = 113.6
LOOK = 137.5                                # all turn to the laundry basket in the corner
MOHAN_TURN = (33.0, 58.6)                   # Mohan turns to Deepak while he is there

# props on plate 22 - every utensil on the counter top (y ≈ 1960 = middle of the top)
COUNTER = 1965
TAP = (3420, 1080, 470)                     # tap: spout x, top y, width (on the wall above the bucket)
BUCKET = (3420, COUNTER, 440)               # bucket: centre x, base y, width
TIFFINS = [(3800, 520), (4110, 520), (4420, 520)]   # tiffin carriers: left x, width
CAL = (330, 1440, 560)                      # calendar on the fridge door: x0, y0, width
BASKET = (7420, 4200, 520)                  # laundry basket: centre x, base y, width (floor corner)
KADHAI = (3590, 2318, 1300)                 # plate 05: old kadhai on the middle burner: centre x, base y, width


def heights():
    g = {}
    for n, (c, p, *_r) in CAST.items():
        a = np.array(Image.open(glob.glob(f'{S}/drivechars/{c}*/{p}.png')[0]))[..., 3] > 128
        ys = np.where(a.any(1))[0]; g[n] = int(ys.max() - ys.min())
    return g


ACT_H = heights()


def sc_of(n): return CAST[n][5] / ACT_H[n]


# ---------------- staging: where is everyone, which way do they face ----------------
def walk_x(t, t0, t1, xa, xb):
    u = (t - t0) / (t1 - t0)
    u = u if u < 0.85 else 0.85 + 0.15 * smooth((u - 0.85) / 0.15)      # steady pace, easing into the last step
    return xa + (xb - xa) * u


def staging(t):
    """list of (name, x, face, walk_phase or None)"""
    out = []
    for n in CAST:
        x = POS[n]; face = 'right' if n in ('Kiran', 'Meena', 'Rani') else 'left'; ph = None
        if n == 'Rani' and t >= RANI_FRIDGE[0]:
            x = RANI_FRIDGE[1]; face = 'left' if t < 120.25 else 'right'
        if n == 'Mohan' and MOHAN_TURN[0] <= t < MOHAN_TURN[1]: face = 'right'
        if n == 'Deepak':
            t0, t1, xs = DEEPAK_IN; o0, o1, xe = DEEPAK_OUT
            if t < t0 or t >= o1: continue
            if t < t1: x = walk_x(t, t0, t1, xs, POS[n]); ph = (t - t0) * math.pi / 0.5
            elif t >= o0:
                x = POS[n] + (xe - POS[n]) * (t - o0) / (o1 - o0); face = 'right'; ph = (t - o0) * math.pi / 0.5
        if n == 'Shanti':
            t0, t1, xs = SHANTI_IN
            if t < t0: continue
            if t < t1: x = walk_x(t, t0, t1, xs, POS[n]); ph = (t - t0) * math.pi / 0.55
        if n == 'Hari' and t < HARI_IN: continue
        if t >= LOOK and n in ('Shanti', 'Kiran', 'Meena', 'Rani'): face = 'right'
        out.append((n, x, face, ph))
    return out


def face_at(n, t):
    for m, x, f, ph in staging(t):
        if m == n: return x, f
    return POS[n], 'left'


# ---------------- shots ----------------
def single(n, t, push=0.05, lead=200):
    """medium single on n (head with a little room to the hips), lead room in the look direction"""
    x, face = face_at(n, t)
    H = CAST[n][5]; top = FY - H
    h = 1750 if n not in SEATED else 1600
    cy = top - 130 + h / 2
    d = -1 if face == 'left' else 1
    cx = x + d * lead
    w = h * OW / OH
    return ('22', (cx, cy, w), (cx, cy + h * push * 0.18, w * (1 - push)))


WIDE = ((3840, 2160, 7680), (3840, 2200, 7200))
SHOTS = [  # (t0, t1, plate, cam0, cam1)   cam = (cx, cy, width) in plate px
    (0.00, 3.10, '05', (4700, 2300, 4200), (3800, 2250, 3700)),          # the stove: last night's kadhai already there
    (3.10, 6.60, '22') + WIDE,                                           # the kitchen, everyone in place
    (6.60, 9.90, '22', (3900, 1900, 4300), (3900, 1900, 4050)),          # Kiran - tiffins - Rajesh
    (9.90, 12.90) + single('Rajesh', 10),
    (12.90, 16.50) + single('Kiran', 13),
    (16.50, 19.20) + single('Rajesh', 17, 0.06),
    (19.20, 24.85) + single('Meena', 20, 0.06),
    (24.85, 30.60, '22', (3420, 1560, 1700), (3420, 1580, 1450)),        # tap: air, then one drop into the bucket
    (30.60, 34.10, '22', (5600, 2150, 5200), (5700, 2150, 4900)),        # Deepak comes in
    (34.10, 41.25) + single('Deepak', 35, 0.07),
    (41.25, 45.95, '22', (6250, 1500, 3350), (6230, 1520, 3150)),      # Mohan answers Deepak (two-shot)
    (45.95, 51.65) + single('Deepak', 47, 0.05),
    (51.65, 57.55) + single('Rani', 52, 0.06),
    (57.55, 62.60, '22') + WIDE,                                         # Deepak goes, Saas comes in
    (62.60, 67.40, '05', (3600, 2050, 2700), (3600, 2120, 2150)),        # the night's kadhai, dry sabzi smell
    (67.40, 74.50) + single('Shanti', 68, 0.06),
    (74.50, 77.30, '22', (2150, 1950, 3900), (2150, 1950, 3700)),        # the bahus listen
    (77.30, 81.50) + single('Shanti', 78, 0.04),
    (81.50, 90.25) + single('Kiran', 82, 0.08),
    (90.25, 97.55) + single('Meena', 91, 0.07),
    (97.55, 104.35) + single('Rani', 98, 0.07),
    (104.35, 108.00) + single('Shanti', 105, 0.05),
    (108.00, 113.60, '22', (1000, 1750, 3400), (900, 1700, 3000)),       # Rani at the fridge
    (113.60, 120.25, '22', (CAL[0] + CAL[2] / 2, CAL[1] + 300, 1150), (CAL[0] + CAL[2] / 2, CAL[1] + 300, 960)),   # calendar
    (120.25, 122.95) + single('Hari', 121, 0.03),
    (122.95, 130.35) + single('Rani', 124, 0.07),
    (130.35, 136.05) + single('Shanti', 131, 0.05),
    (136.05, 139.45, '22', (4300, 2250, 7000), (4500, 2250, 6600)),      # everyone ... turns ...
    (139.45, T_END, '22', (7300, 3860, 1000), (7300, 3900, 820)),       # ... to the laundry basket in the corner
]


# ---------------- actors ----------------
class Actor:
    def __init__(self, name):
        code, pose, g, native, own, Hw = CAST[name]
        self.name, self.g, self.native = name, g, native
        sp = np.array(Image.open(glob.glob(f'{S}/drivechars/{code}*/{pose}.png')[0]).convert('RGBA')).astype(np.float32)
        fd = f'{A4}/face/{code}' if pose == '01_Silent_Straight' else f'{A4}/face/{code}_{pose}'
        al = sp[..., 3] > 128; ys, xs = np.where(al)
        y0, y1, x0, x1 = max(0, ys.min() - 40), ys.max() + 4, max(0, xs.min() - 40), min(sp.shape[1], xs.max() + 41)
        self.F = Face2(sp, fd, own=own)
        m = json.load(open(f'{fd}/face.json')); mx, my = m['mouths']['REST']
        mh, mw = np.array(Image.open(f'{fd}/mouth_REST.png')).shape[:2]
        self.F.mouths = LipSet(sp, (mx, my, mx + mw, my + mh), g).patches
        self.img = np.ascontiguousarray(sp[y0:y1, x0:x1]); self.F.pad = 0
        self.off = (x0, y0)
        self.top = ys.min() - y0; self.bot = ys.max() - y0; self.H = ys.max() - ys.min()
        self.sc = Hw / self.H
        r = (ys > ys.min() + 0.3 * self.H) & (ys < ys.min() + 0.42 * self.H)
        self.cx = float(np.median(xs[r])) - x0
        self.neck = (mx + mw / 2 - x0, my + mh + 40 - y0)
        self.waist = (self.cx, self.top + 0.46 * self.H)
        self.seed = zlib.crc32(name.encode()) % 57
        self.cache = {}
        if name in GAZE: self.F.look(self.img, GAZE[name], dx=-x0, dy=-y0)
        a = self.img[..., 3] > 128; fys, fxs = np.where(a[self.bot - 40:self.bot + 1])
        self.feet_x = (fxs.min() + fxs.max()) / 2
        if g == 'm' and name not in SEATED: self._legs()

    def _legs(self):
        """crotch of the trousers: the legs split below it (walk)"""
        al = self.img[..., 3] > 128; cx = int(self.feet_x)
        best = None
        for y in range(int(self.bot - 0.5 * self.H), int(self.bot - 0.15 * self.H)):
            row = al[y, max(0, cx - 120):cx + 120]
            gap = np.where(~row)[0]
            if len(gap) and best is None: best = (y, cx - 120 + gap.mean())
        self.crotch = best or (self.bot - 0.4 * self.H, cx)

    def lid(self, f, quiet=None):
        if quiet and quiet[0] <= f / FPS < quiet[1]: return 0.0
        k = (f - self.seed) % 62
        lid = BLINK[k - 1] if 1 <= k <= len(BLINK) else 0.0
        if lid == 0.0 and (f - self.seed) % 310 in range(70, 77):    # an occasional double blink
            j = (f - self.seed) % 310 - 69; lid = BLINK[j - 1] if 1 <= j <= len(BLINK) else 0.0
        return lid

    def walk(self, img, ph):
        """3/4 walk in the drawing's own facing: one foot lifts and steps while the other stays planted"""
        H, W = img.shape[:2]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        fwd = 1.0 if self.native == 'right' else -1.0
        liftA, liftB = max(0.0, math.sin(ph)), max(0.0, -math.sin(ph))
        fy = self.bot
        if self.g == 'm':
            cy, cx = self.crotch
            w = np.clip((yy - cy + 40) / (fy - cy + 40), 0, 1) ** 1.3
            lift = np.where(xx < cx, liftA, liftB)
            dy = -46.0 * lift * w; dx = fwd * 26.0 * lift * w
        else:   # sari: the hem swishes, the feet under it take turns
            y0 = fy - self.H * 0.42
            w = np.clip((yy - y0) / (fy - 50 - y0), 0, 1) ** 1.5
            dx = 7.0 * math.sin(ph) * w
            feet = yy > fy - 60
            lift = np.where(xx < self.feet_x, liftA, liftB)
            dx = np.where(feet, fwd * 16.0 * lift, dx); dy = np.where(feet, -18.0 * lift, 0)
        return cv2.remap(img, (xx - dx).astype(np.float32), (yy - dy).astype(np.float32), cv2.INTER_LINEAR)

    def render(self, f, mouth='REST', lean=(0.0, 0.0), quiet=None, ph=None):
        """PIL RGBA of the (cropped) drawing with blink / mouth / lean / walk; anchor = (self.cx, self.top)"""
        lid = self.lid(f, quiet)
        still = mouth == 'REST' and abs(lean[0]) < 0.01 and ph is None
        key = (round(lid, 2),)
        if still and key in self.cache: return self.cache[key]
        out = self.img.copy(); X0, Y0 = self.off
        self.F.draw(out, lid, 'REST', dx=-X0, dy=-Y0)
        if mouth != 'REST' and mouth in self.F.mouths:
            im, x, y = self.F.mouths[mouth]; h, w = im.shape[:2]; x -= X0; y -= Y0
            dst = out[y:y + h, x:x + w]; a = im[..., 3:4] / 255
            dst[..., :3] = dst[..., :3] * (1 - a) + im[..., :3] * a
        if ph is not None: out = self.walk(out, ph)
        if abs(lean[0]) >= 0.01:
            fwd = 1.0 if self.native == 'right' else -1.0
            out = lean_warp(out, self.waist, 0.08 * self.H, fwd * lean[0], self.neck, 28, fwd * lean[1])
        pim = Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
        if still: self.cache[key] = pim
        return pim


# ---------------- scene ----------------
class Scene:
    def __init__(self):
        self.n = int(round(T_END * FPS))
        self.audio = f'{S}/tb/scene1_v3_audio.wav'
        if not os.path.exists(self.audio): Scene.build_audio(self.audio)
        y, sr = lipsync.load_audio(self.audio)
        rms, cen = lipsync.frame_features(y, sr, FPS, self.n); ons = lipsync.onsets(y, sr, FPS, self.n)
        self.turns = {}
        for who, a, b in TURNS:
            if who != 'N': self.turns.setdefault(who, []).append((a, b))
        self.vis = {k: lipsync.visemes(rms, cen, v, FPS, ons) for k, v in self.turns.items()}
        self.act = {n: Actor(n) for n in CAST}
        self.plates = {}

    @staticmethod
    def build_audio(path):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VO, '-t', str(T_END), '-af',
                        f'afade=t=out:st={T_END - 0.6}:d=0.6', '-ac', '2', '-ar', '48000', path], check=True)

    # ---- plates ----
    def plate(self, k):
        if k in self.plates: return self.plates[k]
        if k == '22':
            b = Image.open(f'{BG5}/22_Green_Kitchen_Fridge/bg.png').convert('RGBA')
            bu = props_noto.bucket(BUCKET[2]); b.alpha_composite(bu, (int(BUCKET[0] - bu.width / 2), int(BUCKET[1] - bu.height)))
            for x, w in TIFFINS:                                    # three open, empty tiffins together on the counter
                tf = props_tb.tiffin(w); b.alpha_composite(tf, (int(x), int(COUNTER + 10 - tf.height)))
            cal = props_noto.calendar(CAL[2]); b.alpha_composite(cal, CAL[:2])
            front = Image.new('RGBA', b.size, (0, 0, 0, 0))
            bk = props_noto.laundry_basket(BASKET[2]); front.alpha_composite(bk, (int(BASKET[0] - bk.width / 2), int(BASKET[1] - bk.height)))
            self.plates[k] = (b.convert('RGB'), front)
        elif k == '05':
            b = Image.open(f'{BG5}/05_Green_Kitchen_Wide/bg.png').convert('RGBA')
            kd = props_noto.old_kadhai(KADHAI[2])
            b.alpha_composite(kd, (int(KADHAI[0] - kd.width / 2), int(KADHAI[1] - kd.height)))
            self.plates[k] = (b.convert('RGB'), None)
        return self.plates[k]

    def side(self, n, t):
        return face_at(n, t)[1]

    # ---- per-frame helpers ----
    def mouth(self, who, f):
        m = self.vis.get(who)
        if m is None: return 'REST'
        v = m[f]
        if v == 'MBP': return 'REST'
        if v == 'E' and (f // 3) % 5 == 2: return 'SOFT'
        return v

    def lean(self, who, t):
        v = 0.0
        for i, (s0, s1) in enumerate(self.turns.get(who, [])):
            if not (s0 - 0.1 <= t <= s1 + 1.6): continue
            tk = s0 + 0.08; k = 0
            while tk < s1 - 0.5:
                amp = 1.0 if k % 2 == 0 else 0.7
                u = t - tk
                if 0 <= u < 1.45:
                    p = smooth(u / 0.55) if u < 0.55 else (1.0 if u < 0.75 else 1 - smooth((u - 0.75) / 0.7))
                    v = max(v, amp * p)
                k += 1; tk += 2.6 + 0.9 * ((zlib.crc32(f'{who}{i}{k}'.encode()) % 100) / 100.0)
        return 2.6 * v, 1.6 * v

    def paste(self, canvas, pim, A, wx, wy_top, sc, mirror, x0, y0, Z):
        """pim anchored at (A.cx, A.top) -> world (wx, wy_top), drawing px * sc = world px"""
        ax, ay = A.cx, A.top
        if mirror: pim = pim.transpose(Image.FLIP_LEFT_RIGHT); ax = pim.width - ax
        s = sc * Z
        L = (wx - x0) * Z - ax * s; T = (wy_top - y0) * Z - ay * s
        R = L + pim.width * s; B = T + pim.height * s
        ox0, oy0, ox1, oy1 = math.ceil(L), math.ceil(T), math.floor(R), math.floor(B)
        if ox1 <= 0 or oy1 <= 0 or ox0 >= OW or oy0 >= OH: return
        cx0, cy0, cx1, cy1 = max(0, ox0), max(0, oy0), min(OW, ox1), min(OH, oy1)
        if cx1 <= cx0 or cy1 <= cy0: return
        k = 1 / s
        box = ((cx0 - L) * k, (cy0 - T) * k, (cx1 - L) * k, (cy1 - T) * k)
        spr = pim.convert('RGBa').resize((cx1 - cx0, cy1 - cy0), Image.LANCZOS, box=box).convert('RGBA')
        canvas.alpha_composite(spr, (cx0, cy0))

    def draw_people(self, canvas, t, f, x0, y0, Z, speaker):
        vis_x0, vis_x1 = x0 - 900, x0 + OW / Z + 900
        for n, x, face, ph in sorted(staging(t), key=lambda r: (r[0] != 'Hari', r[1])):
            if not (vis_x0 <= x <= vis_x1): continue
            A = self.act[n]
            talking = n == speaker
            mouth = self.mouth(n, f) if talking else 'REST'
            lean = self.lean(n, t) if talking else (0.0, 0.0)
            # Sasur's glasses: his lid is drawn only when he is small (wide shots); in his close shot the blink waits
            quiet = (0, 1e9) if (n == 'Hari' and A.sc * Z > 0.4) else None
            pim = A.render(f, mouth, lean, quiet, ph)
            if n in SEATED: self.draw_mudha(canvas, n, x, face, x0, y0, Z)
            wy = FY - (A.bot - A.top) * A.sc
            if n in SEATED: wy += 3.0 * math.sin(2 * math.pi * (t / 3.4 + A.seed * 0.07))       # breathing
            else: wy += 2.5 * math.sin(2 * math.pi * (t / 3.0 + A.seed * 0.05))
            if ph is not None: wy -= 12 * abs(math.sin(ph))                                     # walking bob
            self.paste(canvas, pim, A, x, wy, A.sc, face != A.native, x0, y0, Z)

    def draw_mudha(self, canvas, n, x, face, x0, y0, Z):
        """the mudha under a seated man, under his hips whichever way he faces"""
        A = self.act[n]; sx, sy = SEAT[n]; X0, Y0 = A.off
        if not hasattr(self, '_mudha'): self._mudha = {}
        top = FY - (A.bot - (sy - Y0)) * A.sc; base = FY - 30
        w = (base - top) / 0.861
        if n not in self._mudha: self._mudha[n] = props.mudha(int(w))
        md = self._mudha[n]
        dxs = (sx - X0 - A.cx) * A.sc * (-1 if face != A.native else 1)
        self.paste_world(canvas, md, x + dxs - md.width / 2, top - 0.105 * w, x0, y0, Z)

    def paste_world(self, canvas, pim, L0, T0, x0, y0, Z):
        L = (L0 - x0) * Z; T = (T0 - y0) * Z; R = L + pim.width * Z; B = T + pim.height * Z
        cx0, cy0, cx1, cy1 = max(0, math.ceil(L)), max(0, math.ceil(T)), min(OW, math.floor(R)), min(OH, math.floor(B))
        if cx1 <= cx0 or cy1 <= cy0: return
        box = ((cx0 - L) / Z, (cy0 - T) / Z, (cx1 - L) / Z, (cy1 - T) / Z)
        canvas.alpha_composite(pim.convert('RGBa').resize((cx1 - cx0, cy1 - cy0), Image.LANCZOS, box=box).convert('RGBA'), (cx0, cy0))

    def speaker_at(self, t):
        for who, a, b in TURNS:
            if a - 0.05 <= t <= b + 0.05: return who
        return None

    # ---- frame ----
    def frame(self, f):
        t = f / FPS
        sh = next((s for s in SHOTS if s[0] <= t < s[1]), SHOTS[-1])
        u = smooth((t - sh[0]) / (sh[1] - sh[0]))
        plate = sh[2]
        cx, cy, cw = (lerp(a, b, u) for a, b in zip(sh[3], sh[4]))
        back, front = self.plate(plate)
        bw, bh = back.size
        cw = min(cw, bw); ch = cw * OH / OW
        x0 = min(max(0, cx - cw / 2), bw - cw); y0 = min(max(0, cy - ch / 2), bh - ch)
        Z = OW / cw
        box = (x0, y0, x0 + cw, y0 + ch)
        canvas = back.resize((OW, OH), Image.LANCZOS, box=box).convert('RGBA')
        spk = self.speaker_at(t)
        if plate == '22':
            self.draw_tap(canvas, t, x0, y0, Z)
            self.draw_bill(canvas, t, x0, y0, Z)
            if not (113.6 <= t < 120.25): self.draw_people(canvas, t, f, x0, y0, Z, spk)
            canvas.alpha_composite(front.resize((OW, OH), Image.LANCZOS, box=box))
        elif plate == '05' and t > 60:                    # the dry sabzi's stale smell: faint, dull, slow
            kx, ky = (KADHAI[0] - x0) * Z, (KADHAI[1] - KADHAI[2] * 0.42 - y0) * Z
            canvas.alpha_composite(props.wisps((OW, OH), t * 0.6, (kx + 120 * Z, ky), n=3, Z=Z * 1.3, color=(176, 168, 150)))
        img = canvas.convert('RGB')
        if t < 0.5: img = Image.blend(Image.new('RGB', img.size), img, t / 0.5)
        if t > T_END - 0.8: img = Image.blend(Image.new('RGB', img.size), img, max(0.0, (T_END - t) / 0.8))
        return img

    def draw_tap(self, canvas, t, x0, y0, Z):
        w = max(30, int(TAP[2] * Z))
        tp, tip = props_noto.tap(w, t, air=(27.25, 27.95), drop=29.4, fall=int((BUCKET[1] - 380 - TAP[1]) * Z))
        canvas.alpha_composite(tp, (int((TAP[0] - x0) * Z - tip[0]), int((TAP[1] - y0) * Z)))

    def draw_bill(self, canvas, t, x0, y0, Z):
        """the milk bill stuck over the calendar; Rani pulls it off (medium shot at 112.6, close-up at 114.4)"""
        if t >= 120.25: return
        pull = 0.0
        if 108 <= t < 113.6: pull = smooth((t - 112.6) / 0.8)
        elif t >= 113.6: pull = smooth((t - 114.4) / 0.6)
        if pull >= 1: return
        mb = props_noto.milk_bill(max(20, int(CAL[2] * 0.42 * Z)))
        if pull > 0: mb = mb.rotate(-16 * pull, expand=True, resample=Image.BICUBIC)
        bx = (CAL[0] + CAL[2] * 0.03 + pull * 700 - x0) * Z
        by = (CAL[1] + CAL[2] * 0.30 - pull * 120 - y0) * Z
        canvas.alpha_composite(mb, (int(bx), int(by)))


def render(out, frames, jobs, stills=None):
    n = int(round(T_END * FPS))
    if jobs > 1 and not stills:
        audio = f'{S}/tb/scene1_v3_audio.wav'
        if not os.path.exists(audio): Scene.build_audio(audio)
        a, b = frames if frames else (0, n)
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
    D = Scene()
    if stills:
        ims = [D.frame(int(round(t * FPS))) for t in stills]
        for i, im in enumerate(ims): im.save(out.replace('.jpg', f'_{i}.png'))
        cols = 3; w, h = 640, 360; sheet = Image.new('RGB', (cols * w, ((len(ims) + cols - 1) // cols) * h))
        for i, im in enumerate(ims): sheet.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
        sheet.save(out); return
    a, b = frames if frames else (0, D.n)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-threads', '2', out], stdin=subprocess.PIPE)
    for f in range(a, b): enc.stdin.write(D.frame(f).tobytes())
    enc.stdin.close(); assert enc.wait() == 0


if __name__ == '__main__':
    out = sys.argv[1]; args = sys.argv[2:]
    frames = None; jobs = 4; stills = None
    if '--frames' in args: x, y = args[args.index('--frames') + 1].split(':'); frames = (int(x), int(y))
    if '--jobs' in args: jobs = int(args[args.index('--jobs') + 1])
    if '--still' in args: stills = [float(v) for v in args[args.index('--still') + 1].split(',')]
    render(out, frames, jobs, stills)
