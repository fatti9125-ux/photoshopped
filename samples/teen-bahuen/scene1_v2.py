"""Teen Bahuon - scene 1 "पहला दिन — खाली टिफिन" (voice-over 0:00-2:22.6), version 2.

What changed against the first test (user notes):
  * backgrounds: the new 8K plates (Drive "BGs" folder): 24 house entry (opening, morning fog), 38 dining wide
    (the family at the table: chairs + table are separate layers, so people sit BEHIND the table like the reference),
    22 kitchen-fridge (tap + bucket, fridge + calendar), 05 kitchen (stove + kadhai);
  * 3/4 view only: men use their own Seated_Listening drawings (3/4), Sasur his 3/4 cooking-stance drawing (hand
    below the table), the women and Saas their 3/4 standing drawings, mirrored to face whoever they talk to;
  * talking = medium single on the speaker (head to hips fills the frame, like the user's reference images), slow
    eased push-in; wide row to establish, reaction cuts, inserts for the narration;
  * one lip set from each character's own lips (lipset.py), no hand gestures, the reference talking lean;
  * blinks on seated / pose drawings: the pack's eyes are moved onto that drawing (face_register.py) and the lid is
    built from the drawing's own eye (Face2 own=True) - no flat skin ovals, no iris showing through.

usage: python3 scene1_v2.py out.mp4 [--frames a:b] [--still t1,t2,..] [--jobs n]
"""
import sys, os, math, json, subprocess, zlib, glob
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', 'green-screen-animation', 'tools'); STORY = os.path.join(HERE, '..', 'khichdi-story')
PACK = os.path.join(HERE, '..', 'pack-demo')
sys.path.insert(0, TOOLS); sys.path.insert(0, STORY); sys.path.insert(0, PACK)
from face2 import Face2, BLINK
from lipset import LipSet
import lipsync, props, props_tb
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
# name: code, drawing, gender, native facing, own-eye blink, sprite->world scale on the dining plate
K = 1.2                                     # standing drawing px -> dining-plate px (woman ≈ 2080 px ≈ 1.6 m)
CAST = {
    'Hari':   ('S02', '04_Cooking_Stance', 'm', 'left', False, K / 1.155),
    'Rajesh': ('M02', '03_Seated_Listening', 'm', 'right', True, K / 1.135),
    'Deepak': ('M01', '03_Seated_Listening', 'm', 'right', True, K / 1.160),
    'Mohan':  ('M04', '03_Seated_Listening', 'm', 'right', True, K / 1.210),
    'Kiran':  ('B03', '01_Silent_Straight', 'f', 'right', False, K),
    'Meena':  ('B02', '01_Silent_Straight', 'f', 'right', False, K),
    'Rani':   ('B04', '01_Silent_Straight', 'f', 'right', False, K),
    'Shanti': ('S01', '01_Silent_Straight', 'f', 'right', False, K),
}
SEATED = ('Hari', 'Rajesh', 'Deepak', 'Mohan')
CHAIR_X = [760, 1651, 2542, 3432, 4323, 5214, 6105, 6996]
HEAD_SEAT = 2035           # world y of a seated head top: the table edge (2881) hides from the lap down
SEAT_DY = {'Hari': 160}    # Sasur's drawing is a standing one: he sits a little lower so his hand stays under the table
FLOOR_D = 3790             # standing behind the table (feet hidden): head ≈ 0.27 m above a seated head
# dining-plate placement: x = chest centre (seated) / chest centre (standing)
POS_D = {'Hari': CHAIR_X[0], 'Rajesh': CHAIR_X[1], 'Deepak': CHAIR_X[2], 'Mohan': CHAIR_X[3],
         'Kiran': 4380, 'Meena': 5260, 'Rani': 6140, 'Shanti': 7000}
FACE_D = {'Hari': 'right', 'Rajesh': 'right', 'Deepak': 'right', 'Mohan': 'right',
          'Kiran': 'left', 'Meena': 'left', 'Rani': 'left', 'Shanti': 'left'}
SHANTI_IN = (57.9, 61.6, 7950)            # walks in from the stairs: t0, t1, start x
RANI_OUT = 108.0                          # Rani is at the fridge from here on (not at the table)
LOOK = 137.5                              # all turn to the laundry basket in the corner


# figure heights (drawing px) of every cast drawing - the shot list frames people by them
ACT_GEOM = {}
for _n, (_c, _p, *_r) in CAST.items():
    _a = np.array(Image.open(glob.glob(f'{S}/drivechars/{_c}*/{_p}.png')[0]))[..., 3] > 128
    _ys = np.where(_a.any(1))[0]; ACT_GEOM[_n] = dict(H=int(_ys.max() - _ys.min()))


# ---------------- shots ----------------
def head_of(n):
    """(chest x, head top y, figure px height) on the dining plate"""
    a = ACT_GEOM[n]
    if n in SEATED: return POS_D[n], HEAD_SEAT + SEAT_DY.get(n, 0), a['H'] * CAST[n][5]
    Hw = a['H'] * CAST[n][5]
    return POS_D[n], FLOOR_D - Hw, Hw


def single(n, push=0.04, lead=170, drift=0.0):
    """medium single on n: head (with a little room) to the hips, lead room in the look direction"""
    x, top, Hw = head_of(n)
    h = 1400 if n not in SEATED else 1230
    cy = top - 120 + h / 2
    d = -1 if FACE_D[n] == 'left' else 1
    cx = x + d * lead
    w = h * OW / OH
    return ('D', (cx, cy, w), (cx + drift, cy + h * push * 0.18, w * (1 - push)))


WIDE = ('D', (3840, 2420, 7300), (3840, 2440, 6900))
SHOTS = [  # (t0, t1, plate, cam0, cam1)   cam = (cx, cy, width) in plate px
    (0.00, 6.60, '24', (3840, 2160, 7680), (3900, 2250, 6600)),          # morning fog, house entry
    (6.60, 9.90) + WIDE,
    (9.90, 12.90) + single('Rajesh'),
    (12.90, 16.50) + single('Kiran'),
    (16.50, 19.20) + single('Rajesh', 0.05),
    (19.20, 24.85) + single('Meena', 0.06),
    (24.85, 30.60, '22', (2050, 2920, 2900), (2120, 2880, 2500)),        # tap: air, then one drop
    (30.60, 34.10, 'D', (2100, 2380, 3600), (2050, 2380, 3350)),         # the men, Rajesh with his empty tiffin
    (34.10, 41.25) + single('Deepak', 0.07),
    (41.25, 45.95) + single('Mohan', 0.05),
    (45.95, 51.65) + single('Deepak', 0.05),
    (51.65, 57.55) + single('Rani', 0.06),
    (57.55, 62.60, 'D', (5650, 2330, 3700), (5900, 2300, 3500)),         # Shanti comes in from the stairs
    (62.60, 67.40, '05', (3650, 2350, 3400), (3640, 2330, 2700)),        # the night's kadhai, dry sabzi smell
    (67.40, 74.50) + single('Shanti', 0.06),
    (74.50, 77.30, 'D', (5300, 2250, 3300), (5300, 2240, 3200)),         # the bahus listen
    (77.30, 81.50) + single('Shanti', 0.04),
    (81.50, 90.25) + single('Kiran', 0.08),
    (90.25, 97.55) + single('Meena', 0.07),
    (97.55, 104.35) + single('Rani', 0.07),
    (104.35, 108.00) + single('Shanti', 0.05),
    (108.00, 113.60, '22', (1450, 1800, 5000), (1300, 1720, 4300)),      # Rani at the fridge
    (113.60, 120.25, '22', (560, 1880, 1250), (560, 1880, 1050)),        # the calendar under the milk bill
    (120.25, 122.95) + single('Hari', 0.03),
    (122.95, 130.35, '22', (1330, 1280, 2950), (1340, 1250, 2650)),      # Rani answers from the fridge
    (130.35, 136.05) + single('Shanti', 0.05),
    (136.05, 139.45, 'D', (5650, 2280, 3900), (5700, 2280, 3700)),       # everyone turns ...
    (139.45, T_END, 'D', (7330, 3930, 1500), (7330, 3950, 1250)),        # ... to the laundry basket in the corner
]

# kitchen-fridge plate (22): tap + bucket on the stone wall, Rani by the fridge
TAP = (1650, 2450, 700)                   # wall tap: left x, pipe y, width
BUCKET = (2217, 3700, 560)                # centre x (under the spout), base y, width
RANI_22 = (1560, 3620, 1.74)              # chest x, feet y, scale
CAL = (250, 1500, 620)                    # calendar on the fridge door: x0, y0, width
KADHAI = (3600, 2335, 1250)               # kadhai on the middle burner: centre x, rim y, width
BASKET = (7330, 4300, 760)                # laundry basket: centre x, base y, width


# ---------------- props drawn here ----------------
def _font(sz):
    for fp in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf']:
        if os.path.exists(fp): return ImageFont.truetype(fp, sz)
    return ImageFont.load_default()


def calendar(w):
    """wall calendar: red header, 5 x 7 day grid; five days in a row ringed in red, a small key in the first"""
    SS = 3; W = w * SS; H = int(W * 1.18)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(2, W // 160)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=W // 40, fill=(250, 247, 238, 255), outline=(60, 40, 30, 255), width=lw)
    hh = int(H * 0.2)
    d.rounded_rectangle([0, 0, W - 1, hh], radius=W // 40, fill=(196, 44, 44, 255), outline=(60, 40, 30, 255), width=lw)
    d.ellipse([W * 0.47, -W * 0.04, W * 0.53, W * 0.02], fill=(90, 90, 96, 255))
    f = _font(int(hh * 0.45)); d.text((W / 2, hh * 0.55), '12 / 2026', fill=(255, 245, 230, 255), font=f, anchor='mm')
    gx0, gy0 = W * 0.05, hh + H * 0.04; cw = (W * 0.9) / 7; ch = (H - gy0 - H * 0.04) / 5
    fn = _font(int(ch * 0.34)); day = 1
    for r in range(5):
        for c in range(7):
            x, y = gx0 + c * cw, gy0 + r * ch
            d.rectangle([x, y, x + cw, y + ch], outline=(170, 160, 150, 255), width=max(1, lw // 2))
            if day <= 31: d.text((x + cw * 0.12, y + ch * 0.1), str(day), fill=(70, 60, 55, 255), font=fn)
            day += 1
    for i in range(5):                    # five days in a row: 15..19 -> row 2, columns 0..4
        c, r = i, 2; x, y = gx0 + c * cw, gy0 + r * ch
        d.ellipse([x + cw * 0.08, y + ch * 0.08, x + cw * 0.92, y + ch * 0.92], outline=(210, 20, 30, 255), width=lw * 2)
    x, y = gx0, gy0 + 2 * ch                 # a small key drawn in the first box
    kx, ky, ks = x + cw * 0.55, y + ch * 0.62, cw * 0.16
    d.ellipse([kx - ks, ky - ks, kx + ks, ky + ks], outline=(200, 150, 30, 255), width=lw * 2)
    d.line([kx + ks, ky, kx + ks * 3.2, ky], fill=(200, 150, 30, 255), width=lw * 2)
    d.line([kx + ks * 2.6, ky, kx + ks * 2.6, ky + ks * 0.9], fill=(200, 150, 30, 255), width=lw * 2)
    d.line([kx + ks * 3.1, ky, kx + ks * 3.1, ky + ks * 0.7], fill=(200, 150, 30, 255), width=lw * 2)
    return img.resize((w, int(H / SS)), Image.LANCZOS)


def milk_bill(w):
    SS = 3; W = w * SS; H = int(W * 1.35)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(2, W // 120)
    d.polygon([(0, W * 0.04), (W, 0), (W * 0.98, H), (W * 0.02, H * 0.98)], fill=(252, 240, 196, 255), outline=(120, 100, 60, 255))
    f = _font(int(W * 0.09))
    for i in range(7):
        y = H * (0.2 + i * 0.1)
        d.line([W * 0.12, y, W * 0.62, y], fill=(90, 90, 120, 255), width=lw)
        d.text((W * 0.7, y - W * 0.06), str(30 + 2 * i), fill=(90, 90, 120, 255), font=f)
    d.ellipse([W * 0.42, -W * 0.06, W * 0.58, W * 0.1], fill=(40, 120, 200, 255), outline=(20, 60, 110, 255), width=lw)  # magnet
    return img.resize((w, int(H / SS)), Image.LANCZOS)


def laundry_basket(w):
    """wicker basket with clothes heaped in it; a blouse sleeve hangs over the rim"""
    SS = 3; W = w * SS; H = int(W * 0.95)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, W // 150)
    rx, ry = W * 0.46, W * 0.11; cx = W / 2; top = H * 0.36; bot = H - ry - lw; rb = rx * 0.82
    OUT = (55, 35, 20, 255)
    rng = np.random.default_rng(7)
    for (col, ox, oy, r) in [((60, 90, 170), -0.22, -0.10, 0.24), ((200, 60, 80), 0.12, -0.14, 0.22),
                             ((240, 220, 120), 0.30, -0.02, 0.18), ((120, 170, 110), -0.05, -0.02, 0.26),
                             ((170, 120, 200), -0.34, 0.02, 0.16)]:
        x, y = cx + ox * W, top + oy * W; R = r * W
        d.ellipse([x - R, y - R * 0.6, x + R, y + R * 0.6], fill=col + (255,), outline=OUT, width=lw)
        d.arc([x - R * 0.6, y - R * 0.3, x + R * 0.5, y + R * 0.3], 200, 330, fill=tuple(min(255, c + 50) for c in col) + (255,), width=lw)
    body = [(cx - rx, top), (cx + rx, top), (cx + rb, bot), (cx - rb, bot)]
    d.polygon(body, fill=(196, 150, 88, 255))
    for i in range(1, 9):                 # weave: horizontal bands + vertical ribs
        y = top + (bot - top) * i / 9; xx = rx + (rb - rx) * i / 9
        d.line([cx - xx, y, cx + xx, y], fill=(150, 104, 52, 255), width=lw)
    for i in range(-8, 9):
        u = i / 8.5
        d.line([cx + rx * u, top, cx + rb * u, bot], fill=(160, 112, 58, 255), width=max(2, lw // 2))
    d.ellipse([cx - rb, bot - ry, cx + rb, bot + ry], fill=(170, 124, 66, 255), outline=OUT, width=lw)
    d.polygon(body, outline=OUT)
    d.line([body[0], body[3]], fill=OUT, width=lw); d.line([body[1], body[2]], fill=OUT, width=lw)
    d.ellipse([cx - rx, top - ry, cx + rx, top + ry], outline=OUT, width=lw * 2)
    d.ellipse([cx - rx + lw * 2, top - ry + lw * 2, cx + rx - lw * 2, top + ry - lw * 2], outline=(214, 170, 104, 255), width=lw * 2)
    # blouse sleeve over the rim (wine red)
    d.polygon([(cx + rx * 0.35, top - ry * 0.5), (cx + rx * 0.62, top - ry * 0.4), (cx + rx * 0.7, top + H * 0.2), (cx + rx * 0.5, top + H * 0.22)],
              fill=(140, 30, 50, 255), outline=OUT)
    return img.resize((w, int(H / SS)), Image.LANCZOS)


# ---------------- actors ----------------


class Actor:
    def __init__(self, name):
        code, pose, g, native, own, sc = CAST[name]
        self.name, self.g, self.native, self.sc = name, g, native, sc
        sp = np.array(Image.open(glob.glob(f'{S}/drivechars/{code}*/{pose}.png')[0]).convert('RGBA')).astype(np.float32)
        fd = f'{A4}/face/{code}' if pose == '01_Silent_Straight' else f'{A4}/face/{code}_{pose}'
        al = sp[..., 3] > 128; ys, xs = np.where(al)
        y0, y1, x0, x1 = max(0, ys.min() - 40), ys.max() + 4, max(0, xs.min() - 40), min(sp.shape[1], xs.max() + 41)
        self.F = Face2(sp, fd, own=own)
        m = json.load(open(f'{fd}/face.json')); mx, my = m['mouths']['REST']
        mh, mw = np.array(Image.open(f'{fd}/mouth_REST.png')).shape[:2]
        self.F.mouths = LipSet(sp, (mx, my, mx + mw, my + mh), g).patches
        # crop to the figure: all coordinates below are in the crop
        self.img = np.ascontiguousarray(sp[y0:y1, x0:x1]); self.F.pad = 0
        self.off = (x0, y0)
        self.top = ys.min() - y0; self.bot = ys.max() - y0; self.H = ys.max() - ys.min()
        r = (ys > ys.min() + 0.3 * self.H) & (ys < ys.min() + 0.42 * self.H)
        self.cx = float(np.median(xs[r])) - x0
        self.neck = (mx + mw / 2 - x0, my + mh + 40 - y0)
        self.waist = (self.cx, self.top + 0.46 * self.H)
        self.seed = zlib.crc32(name.encode()) % 57
        self.cache = {}

    def lid(self, f, quiet=None):
        if quiet and quiet[0] <= f / FPS < quiet[1]: return 0.0
        k = (f - self.seed) % 62
        lid = BLINK[k - 1] if 1 <= k <= len(BLINK) else 0.0
        if lid == 0.0 and (f - self.seed) % 310 in range(70, 77):    # an occasional double blink
            j = (f - self.seed) % 310 - 69; lid = BLINK[j - 1] if 1 <= j <= len(BLINK) else 0.0
        return lid

    def render(self, f, mouth='REST', lean=(0.0, 0.0), quiet=None):
        """PIL RGBA of the (cropped) drawing with blink / mouth / lean; anchor = (self.cx, self.top)"""
        lid = self.lid(f, quiet)
        quiet_pose = mouth == 'REST' and abs(lean[0]) < 0.01
        key = (round(lid, 2),)
        if quiet_pose and key in self.cache: return self.cache[key]
        out = self.img.copy(); X0, Y0 = self.off
        # Face2 / LipSet positions are in full-drawing coords: shift by the crop offset
        self.F.draw(out, lid, 'REST', dx=-X0, dy=-Y0)
        if mouth != 'REST' and mouth in self.F.mouths:
            im, x, y = self.F.mouths[mouth]; h, w = im.shape[:2]; x -= X0; y -= Y0
            dst = out[y:y + h, x:x + w]; a = im[..., 3:4] / 255
            dst[..., :3] = dst[..., :3] * (1 - a) + im[..., :3] * a
        if not quiet_pose:
            fwd = 1.0 if self.native == 'right' else -1.0
            out = lean_warp(out, self.waist, 0.08 * self.H, fwd * lean[0], self.neck, 28, fwd * lean[1])
        pim = Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
        if quiet_pose: self.cache[key] = pim
        return pim


# ---------------- scene ----------------
class Scene:
    def __init__(self):
        self.n = int(round(T_END * FPS))
        self.audio = f'{S}/tb/scene1_v2_audio.wav'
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
        if k == 'D':
            d = f'{BG5}/38_Indoor_Dining_Wide'; L = json.load(open(f'{d}/layers.json'))
            back = Image.open(f'{d}/bg.png').convert('RGBA')
            for i in range(1, 5):
                ch = Image.open(f'{d}/Chair_0{i}.png').convert('RGBA')
                back.alpha_composite(ch, tuple(L[f'Chair_0{i}'][:2]))       # layer PNGs are cut to their bbox
            front = Image.new('RGBA', back.size, (0, 0, 0, 0))
            for nm in ('Table_Base_and_Legs', 'Tabletop_and_Checked_Cloth'):
                front.alpha_composite(Image.open(f'{d}/{nm}.png').convert('RGBA'), tuple(L[nm][:2]))
            for n in ('Rajesh', 'Deepak', 'Mohan'):                 # three open, empty tiffins in front of the men
                tf = props_tb.tiffin(300)
                front.alpha_composite(tf, (int(POS_D[n] + 120 - tf.width * 0.32), int(3075 - tf.height)))
            bk = laundry_basket(BASKET[2])
            front.alpha_composite(bk, (int(BASKET[0] - bk.width / 2), int(BASKET[1] - bk.height)))
            self.plates[k] = (back.convert('RGB'), front)
        else:
            nm = {'24': '24_House_Entry_Close', '22': '22_Green_Kitchen_Fridge', '05': '05_Green_Kitchen_Wide'}[k]
            back = Image.open(f'{BG5}/{nm}/bg.png').convert('RGB'); front = None
            if k == '22':
                b = back.convert('RGBA')
                bu = props_tb.bucket(BUCKET[2]); b.alpha_composite(bu, (int(BUCKET[0] - bu.width / 2), int(BUCKET[1] - bu.height)))
                cal = calendar(CAL[2]); b.alpha_composite(cal, CAL[:2])
                back = b.convert('RGB')
            self.plates[k] = (back, front)
        return self.plates[k]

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

    def paste(self, canvas, pim, A, wx, wy_top, sc, mirror, x0, y0, Z, sway=0.0):
        """pim anchored at (A.cx, A.top) -> world (wx, wy_top), drawing px * sc = world px"""
        ax, ay = A.cx, A.top
        if mirror: pim = pim.transpose(Image.FLIP_LEFT_RIGHT); ax = pim.width - ax
        s = sc * Z
        L = (wx - x0) * Z - ax * s; T = (wy_top - y0) * Z - ay * s
        R = L + pim.width * s; B = T + pim.height * s
        ox0, oy0, ox1, oy1 = math.ceil(L), math.ceil(T), math.floor(R), math.floor(B)
        if ox1 <= 0 or oy1 <= 0 or ox0 >= OW or oy0 >= OH: return
        cx0, cy0, cx1, cy1 = max(0, ox0), max(0, oy0), min(OW, ox1), min(OH, oy1)
        k = 1 / s
        box = ((cx0 - L) * k, (cy0 - T) * k, (cx1 - L) * k, (cy1 - T) * k)
        spr = pim.convert('RGBa').resize((cx1 - cx0, cy1 - cy0), Image.LANCZOS, box=box).convert('RGBA')
        canvas.alpha_composite(spr, (cx0, cy0))

    def dining_people(self, t, f):
        """who is at the table at t: list of (name, x, face)"""
        out = []
        for n in CAST:
            x = POS_D[n]; face = FACE_D[n]
            if n == 'Rani' and t >= RANI_OUT: continue
            if n == 'Shanti':
                t0, t1, xs = SHANTI_IN
                if t < t0: continue
                if t < t1:                      # steady walk, easing into the last step
                    u = (t - t0) / (t1 - t0); x = xs + (POS_D[n] - xs) * (u if u < 0.8 else 0.8 + 0.2 * smooth((u - 0.8) / 0.2))
            if t >= LOOK and n in ('Kiran', 'Meena', 'Shanti'): face = 'right'
            out.append((n, x, face))
        return out

    def draw_dining(self, canvas, t, f, x0, y0, Z, speaker):
        for n, x, face in self.dining_people(t, f):
            A = self.act[n]
            talking = n == speaker
            mouth = self.mouth(n, f) if talking else 'REST'
            lean = self.lean(n, t) if talking else (0.0, 0.0)
            # Sasur's glasses: his lid is only drawn small (wide shots); in closer shots his blink waits
            quiet = (0, 1e9) if (n == 'Hari' and A.sc * Z > 0.4) else None
            pim = A.render(f, mouth, lean, quiet)
            mirror = face != A.native
            if n in SEATED:
                wy = HEAD_SEAT + SEAT_DY.get(n, 0) + 3.0 * math.sin(2 * math.pi * (t / 3.4 + A.seed * 0.07))     # breathing
            else:
                wy = FLOOR_D - A.H * A.sc
                if n == 'Shanti' and t < SHANTI_IN[1] and t >= SHANTI_IN[0]:
                    wy -= 14 * abs(math.sin(math.pi * (t - SHANTI_IN[0]) / 0.5))              # walking bob
                wy += 2.5 * math.sin(2 * math.pi * (t / 3.0 + A.seed * 0.05))
            self.paste(canvas, pim, A, x, wy, A.sc, mirror, x0, y0, Z)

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
        if plate == 'D':
            self.draw_dining(canvas, t, f, x0, y0, Z, spk)
            canvas.alpha_composite(front.resize((OW, OH), Image.LANCZOS, box=box))
        elif plate == '22':
            self.draw_kitchen22(canvas, t, f, x0, y0, Z, spk)
        elif plate == '05':
            kd, rim, _ = props.kadhai(int(KADHAI[2] * Z))
            canvas.alpha_composite(kd, (int((KADHAI[0] - x0) * Z - rim[0]), int((KADHAI[1] - y0) * Z - rim[1])))
            wl = props.wisps((OW, OH), t, ((KADHAI[0] - x0) * Z + 60 * Z, (KADHAI[1] - y0) * Z - 40 * Z), n=4, Z=Z * 1.6, color=(240, 232, 214))
            canvas.alpha_composite(wl)
        elif plate == '24':
            canvas = self.fog(canvas, t)
        img = canvas.convert('RGB')
        if t < 0.5: img = Image.blend(Image.new('RGB', img.size), img, t / 0.5)
        if t > T_END - 0.8: img = Image.blend(Image.new('RGB', img.size), img, max(0.0, (T_END - t) / 0.8))
        return img

    def draw_kitchen22(self, canvas, t, f, x0, y0, Z, spk):
        if t < 31:                              # tap scene: brass tap on the wall, air puff then one drop
            tp, tip = props_tb.tap(max(40, int(TAP[2] * Z)), t, air=(27.25, 27.95), drop=29.4)
            canvas.alpha_composite(tp, (int((TAP[0] - x0) * Z), int((TAP[1] - y0) * Z - tp.height * 0.23)))
            return
        if t < 120.25 and t >= 113.6:           # calendar close-up: the milk bill is pulled off it
            u = smooth((t - 114.4) / 0.55) if t >= 114.4 else 0.0
            if u < 1:
                mb = milk_bill(max(20, int(CAL[2] * 0.62 * Z)))
                bx = (CAL[0] + CAL[2] * 0.12 - x0) * Z + u * 900 * Z * 0.3
                by = (CAL[1] + CAL[2] * 0.33 - y0) * Z - u * 120 * Z * 0.3
                mb = mb.rotate(-18 * u, expand=True, resample=Image.BICUBIC)
                canvas.alpha_composite(mb, (int(bx), int(by)))
            return
        if t < 113.6:                           # bill still on the calendar in the medium shot
            mb = milk_bill(max(20, int(CAL[2] * 0.62 * Z)))
            pull = smooth((t - 112.6) / 0.8) if t > 112.6 else 0.0
            canvas.alpha_composite(mb, (int((CAL[0] + CAL[2] * 0.12 + pull * 260 - x0) * Z), int((CAL[1] + CAL[2] * 0.33 - y0) * Z)))
        A = self.act['Rani']; cx_, fy, sc = RANI_22
        talking = spk == 'Rani'
        pim = A.render(f, self.mouth('Rani', f) if talking else 'REST', self.lean('Rani', t) if talking else (0.0, 0.0))
        face = 'left' if t < 120.25 else 'left'
        wy = fy - A.H * sc + 4 * math.sin(2 * math.pi * (t / 3.0))
        self.paste(canvas, pim, A, cx_, wy, sc, face != A.native, x0, y0, Z)

    def fog(self, canvas, t):
        if not hasattr(self, '_fog'):
            rng = np.random.default_rng(3)
            n = rng.random((OH // 8, OW // 4 + 1)).astype(np.float32)
            n = cv2.GaussianBlur(cv2.resize(n, (OW * 2, OH), interpolation=cv2.INTER_CUBIC), (0, 0), 60)
            n = (n - n.min()) / (n.max() - n.min())
            self._fog = n
        sh = int(t * 40) % OW
        fogm = self._fog[:, sh:sh + OW]
        yy = np.linspace(0, 1, OH, dtype=np.float32)[:, None]
        a = (0.35 + 0.35 * fogm) * (0.55 + 0.45 * yy)
        arr = np.asarray(canvas.convert('RGB')).astype(np.float32)
        arr = arr * (1 - a[..., None]) + np.array([232, 236, 240], np.float32) * a[..., None]
        return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert('RGBA')


def render(out, frames, jobs, stills=None):
    n = int(round(T_END * FPS))
    if jobs > 1 and not stills:
        audio = f'{S}/tb/scene1_v2_audio.wav'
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
                            '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-threads', '2', out], stdin=subprocess.PIPE)
    for f in range(a, b): enc.stdin.write(D.frame(f).tobytes())
    enc.stdin.close(); assert enc.wait() == 0


if __name__ == '__main__':
    out = sys.argv[1]; args = sys.argv[2:]
    frames = None; jobs = 3; stills = None
    if '--frames' in args: x, y = args[args.index('--frames') + 1].split(':'); frames = (int(x), int(y))
    if '--jobs' in args: jobs = int(args[args.index('--jobs') + 1])
    if '--still' in args: stills = [float(v) for v in args[args.index('--still') + 1].split(',')]
    render(out, frames, jobs, stills)
