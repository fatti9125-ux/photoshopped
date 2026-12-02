"""Scene 1 (HOOK, ~61 s) of the Bajra Khichdi story with the three supplied sheet characters.

Cast: Meera = W1 (green saree), Shanti = W2 (purple saree), Neelam = W1N (W1 with the saree recoloured maroon;
her talking pose has a 3-joint arm with the hand-sheet pointing hand, see arm_rig.py).
Built on ../khichdi-story/render_story.py (backgrounds, camera, fog / aroma wisps / steam, kadhai prop held in
Meera's hands, dips to black). Added here, ported from the JSFL packs in /jsfl:
  * arm keyframes: shoulder raise/lower, elbow bend, wrist turn, hand swap, eased with the AnJsflScript curves
    (05.补间具体: Back / Sine / Cubic / Classic)                              -> arm_ease()
  * nod on each phrase start: AnJsflScript 02.头部 一键点头 (12 frames, keys at 1, 4, 7, 10)  -> nod()
  * talking head sway: 丝滑摇头 (eased shake, pivot at the neck)
  * saree hem flutter: 07.优化 裙带飘动 (30-frame Sine ease-in-out swing, pivot at the waist)
  * mouth in-betweens: Lhugueny-Lip-Sync-Helper transition table (closed->open goes through half-open, etc.)
  * blinks: the sheet's own eye sprites (as Simtey ST_EyeSwap syncs eye parts), every ~2 s
  * camera shake: AnJsflScript 04.运镜 镜头抖动 (alternating random offsets per frame)
  * monologue darkening: 04.运镜 独白黑幕, on the narrator's cliffhanger question
Usage: python3 render_s1.py <out.mp4> [--at=t1,t2,... (seconds, saves PNG stills)] [--jobs N] [--frames a:b]
"""
import sys, os, json, math, subprocess, zlib, types
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); SAMPLES = os.path.dirname(HERE)
for p in (os.path.join(SAMPLES, 'khichdi-story'), os.path.join(SAMPLES, 'green-screen-animation', 'tools'), os.path.join(SAMPLES, 'sheet-trio'), HERE):
    sys.path.insert(0, p)
import render_story as RS
from render_story import Story, OW, OH, FPS, smooth
from rig import Character, blink_state, split_pair, hq_remap
from arm_rig import ArmRig
import render_showcase as SC                      # sprite blinks (blink_layers / apply_blink)
import props

SCR = os.environ.get('SCR', '/tmp/claude-0/-home-user-photoshopped/c475c03d-14fc-5c9f-b4f6-541b18e91797/scratchpad')
PARTS = os.path.join(SAMPLES, 'sheet-trio', 'parts')
VO = os.environ.get('VO')                         # path to the recorded voiceover (first 60 s) -> real-voice version
TJ = json.load(open(os.path.join(HERE, 'turns_vo.json' if VO else 'turns.json')))
FONT = os.path.join(HERE, 'fonts', 'noto-sans-devanagari-devanagari-700-normal.woff2')

# ---------------- eases (AnJsflScript 05.补间具体 names) ----------------
def ease(name, u):
    u = max(0.0, min(1.0, u))
    if name == 'backOut': c = 1.70158; v = u - 1; return 1 + (c + 1) * v ** 3 + c * v ** 2
    if name == 'backIn': c = 1.70158; return (c + 1) * u ** 3 - c * u ** 2
    if name == 'sineInOut': return 0.5 - 0.5 * math.cos(math.pi * u)
    if name == 'cubicOut': return 1 - (1 - u) ** 3
    if name == 'cubicIn': return u ** 3
    return u * u * (3 - 2 * u)                    # classic

def arm_state(keys, t):
    """keys: [(t, lower, elbow, wrist, hand, ease)] -> (lower, elbow, wrist, hand) at time t."""
    if t <= keys[0][0]: return keys[0][1:5]
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = ease(b[5], (t - a[0]) / (b[0] - a[0]))
            lw, el, wr = (a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
            hand = b[4] if b[1] < 0.999 else a[4]
            return lw, el, wr, hand
    return keys[-1][1:5]

def raise_hold_lower(t_up, t_down, hand='palm', elbow=0.0, wrist=0.0, beats=()):
    """arm rises from rest (Back ease-out, 9 f), holds the gesture (with optional elbow beats), lowers (Cubic in, 7 f)."""
    k = [(t_up, 1.0, 0.0, 0.0, hand, 'classic'), (t_up + 9 / FPS, 0.0, elbow, wrist, hand, 'backOut')]
    for bt, de in beats:                          # small forearm pumps on stressed words
        k += [(bt, 0.0, elbow, wrist, hand, 'sineInOut'), (bt + 4 / FPS, 0.0, elbow + de, wrist, hand, 'sineInOut'), (bt + 9 / FPS, 0.0, elbow, wrist, hand, 'sineInOut')]
    k += [(t_down, 0.0, elbow, wrist, hand, 'sineInOut'), (t_down + 7 / FPS, 1.0, 0.0, 0.0, hand, 'cubicIn')]
    return sorted(k, key=lambda x: x[0])

# ---------------- Lhugueny in-betweens on our 6 mouths ----------------
CLOSED = ('REST', 'MBP')
def inbetween(seq):
    out = list(seq)
    for i in range(1, len(seq)):
        a, b = seq[i - 1], seq[i]
        if a == b: continue
        mid = None
        if a in CLOSED and b == 'A': mid = ['E']                  # closed -> fully open : via half open
        elif a in CLOSED and b == 'O': mid = ['U']                # closed -> O : via O-transition
        elif a == 'A' and b in CLOSED: mid = ['E']
        elif a == 'O' and b in CLOSED: mid = ['U']
        elif a == 'A' and b == 'O': mid = ['U']
        if mid and i - 1 - len(mid) >= 0 and all(out[j] == a for j in range(i - len(mid), i)):
            for j, m in enumerate(mid): out[i - len(mid) + j] = m
    return out

# ---------------- cast & layout (world = 3840x2160 background pixels) ----------------
def Hh(cid, pose='stand_neutral'):
    b = json.load(open(f'{PARTS}/{cid}/parts.json'))[pose]['bbox']; return b[3] - b[1]
def S(cid, h): return h / Hh(cid)

L = {(r, round(a, 2)): (a, b) for r, a, b, _ in TJ['lines']}
lines = TJ['lines']; T = lambda i: lines[i][1]; E = lambda i: lines[i][2]
shanti = dict(id='W2', role='Shanti', pose='stand_neutral', x=1000, floor=540 + 1650, scale=S('W2', 1650), face='right', clip_y=1112, shadow=False, z=0,
              arm=raise_hold_lower(T(2) + 0.25, E(2) - 0.35, 'palm', elbow=8, beats=[(T(2) + 2.3, 10), (T(2) + 3.2, 10)]))
neelam = dict(id='W1N', role='Neelam', pose='stand_neutral', x=2550, floor=2080, scale=S('W1N', 1500),
              face=[(0, 'left'), (T(3) + 0.15, 'right'), (E(3) - 0.05, 'left')],   # turns to point at Kamla Devi's house (right), then back to Shanti z=1, flutter=True,
              arm=raise_hold_lower(T(3) + 0.3, E(3) - 0.25, 'point', elbow=-4, beats=[(T(3) + 1.6, 7), (T(3) + 2.4, 7)])
                  + raise_hold_lower(T(4) + 0.5, E(4) - 0.3, 'palm', elbow=22, wrist=14, beats=[(T(4) + 3.2, -10)]))
meera = dict(id='W1', role='Meera', pose='stand_neutral', x=2350, floor=2050, scale=S('W1', 1480), face='left', hold='kadhai', flutter=True)
steam = [(3170, 1110, 40), (3400, 1110, 40)]
KIT = dict(bg='BG01_Family_Kitchen_Day', actors=[meera], fx=['steam'], steam=steam)
LANE_WISP = (3330, 1000); WIN_WISP = (2350, 1150)
TITLE = 'ठंड में ग़रीब बहू की सीक्रेट खिचड़ी'
SHOTS = [
    dict(t0=0.0, t1=T(1), bg='BG03_Winter_Mohalla_Lane', cam0=(1920, 1080, 3840), cam1=(2000, 1000, 3300), fx=['fog'], dof=False, title=(0.4, T(1) - 0.3)),
    dict(t0=T(1), t1=T(1) + 4.6, bg='BG03_Winter_Mohalla_Lane', cam0=(2500, 980, 2700), cam1=(2750, 980, 2250), fx=['fog', 'wisps'], wisps=LANE_WISP, dof=False),
    dict(t0=T(1) + 4.6, t1=T(2), bg='BG03_Winter_Mohalla_Lane', cam0=(3000, 960, 2000), cam1=(3080, 950, 1750), fx=['fog', 'wisps'], wisps=LANE_WISP, dof=False),
    dict(t0=T(2), t1=E(2) + 0.25, bg='BG04_Neighbor_Window_Exterior', cam0=(1850, 1150, 3400), cam1=(1820, 1110, 3150), actors=[shanti, neelam], fx=['fog', 'wisps'], wisps=WIN_WISP),
    dict(t0=E(2) + 0.25, t1=E(3) + 0.2, bg='BG04_Neighbor_Window_Exterior', cam0=(2300, 1000, 2000), cam1=(2330, 980, 1850), actors=[shanti, neelam], fx=['wisps'], wisps=WIN_WISP),
    dict(t0=E(3) + 0.2, t1=E(4) + 0.4, bg='BG04_Neighbor_Window_Exterior', cam0=(1850, 1100, 3000), cam1=(1900, 1080, 2750), actors=[shanti, neelam], fx=['wisps'], wisps=WIN_WISP),
    dict(KIT, t0=E(4) + 0.4, t1=T(6), cam0=(1920, 1080, 3840), cam1=(2200, 1080, 3200)),
    dict(KIT, t0=T(6), t1=T(7), cam0=(2350, 1330, 1800), cam1=(2350, 1300, 1600)),
    dict(KIT, t0=T(7), t1=T(8), cam0=(2350, 1120, 1650), cam1=(2350, 1100, 1500)),
    dict(KIT, t0=T(8), t1=E(8) + 0.25, cam0=(2350, 1000, 1500), cam1=(2370, 930, 1150), dark=(T(8) + 0.5, 0.42), shake=(T(8) + 4.3, T(8) + 4.9, 9)),
    dict(t0=E(8) + 0.25, t1=TJ['total'], bg='BG03_Winter_Mohalla_Lane', cam0=(1920, 1080, 3840), cam1=(1920, 1080, 3500), fx=['fog'], dof=False, endcard=(T(9), TJ['total'])),
]
FADES = [(0.0, 0.6, 'in'), (E(4) + 0.1, E(4) + 0.4, 'out'), (E(4) + 0.4, E(4) + 0.8, 'in'), (E(8) - 0.05, E(8) + 0.25, 'out'), (E(8) + 0.25, E(8) + 0.6, 'in'),
         (TJ['total'] - 1.2, TJ['total'], 'out')]

if VO:   # recorded voiceover: same staging, retimed to the real lines; ends on the Scene 2 flashback (Maa's village kitchen)
    SHOTS = SHOTS[:6] + [
        dict(KIT, t0=E(4) + 0.4, t1=40.0, cam0=(1920, 1080, 3840), cam1=(2200, 1080, 3200)),
        dict(KIT, t0=40.0, t1=T(7), cam0=(2350, 1330, 1800), cam1=(2350, 1300, 1600)),
        dict(KIT, t0=T(7), t1=E(8) + 0.05, cam0=(2350, 1060, 1550), cam1=(2375, 930, 1150), dark=(T(7) + 0.3, 0.42), shake=(E(7) - 0.75, E(7) - 0.1, 9)),
        dict(bg='BG05_Maa_Village_Kitchen', t0=E(8) + 0.05, t1=TJ['total'], cam0=(1920, 1080, 3840), cam1=(2000, 1150, 3350), fx=['flame'],
             flame=(3395, 1470, 150), grade='flashback'),
    ]
    SHOTS[0]['title'] = (0.4, T(1) - 0.2)
    FADES = [(0.0, 0.5, 'in'), (E(4) + 0.1, E(4) + 0.4, 'out'), (E(4) + 0.4, E(4) + 0.8, 'in'), (E(8) - 0.3, E(8) + 0.05, 'out'), (E(8) + 0.05, E(8) + 0.5, 'in'),
             (TJ['total'] - 1.0, TJ['total'], 'out')]

cfg = types.ModuleType('trio_s1')
cfg.AUDIO = VO or os.path.join(SCR, 'story', 'voice_only.wav'); cfg.MIX = VO or os.path.join(SCR, 'story', 'scene1_mix.wav')
cfg.T0, cfg.T1 = 0.0, TJ['total']; cfg.PARTS = PARTS; cfg.BGS = os.path.join(SCR, 'story', 'bgs')
cfg.TURNS = {r: v for r, v in TJ['turns'].items() if r in ('Shanti', 'Neelam')}
cfg.SHOTS = SHOTS; cfg.FADES = FADES

class Scene1(Story):
    def __init__(self):
        super().__init__(cfg)
        self.mouths = {k: inbetween(v) for k, v in self.mouths.items()}
        self.arms, self.blinks, self.fcache = {}, {}, {}
        self.turn_starts = {r: [a for a, b in v] for r, v in cfg.TURNS.items()}
        self.font_cache = {}

    # sheet eye-sprite blinks instead of the painted-lid blink
    def face(self, cid, pose, mouth, eye):
        k = (cid, pose, mouth, eye)
        if k in self.fcache: return self.fcache[k]
        C = self.char(cid)
        if (cid, pose) not in self.blinks:
            d = os.path.join(PARTS, cid)
            spr = {s: split_pair(np.array(Image.open(f'{d}/eyes_{s}.png').convert('RGBA')).astype(np.float32)) for s in ('open', 'half', 'closed')}
            self.blinks[(cid, pose)] = SC.blink_layers(C.poses[pose]['img'], C.poses[pose]['emasks'], spr)
        out = SC.apply_blink(C.face(pose, mouth, 'open'), self.blinks[(cid, pose)], eye).clip(0, 255).astype(np.uint8)
        if len(self.fcache) > 120: self.fcache.clear()
        self.fcache[k] = out; return out

    def arm(self, cid):
        if cid not in self.arms: self.arms[cid] = ArmRig(self.char(cid), {'point': os.path.join(HERE, 'hand_point_left.png')})
        return self.arms[cid]

    def nod(self, who, t):
        """一键点头: rotation keyed I,0,I,0 at frames 1,4,7,10 (classic ease) after each phrase start."""
        for t0 in self.turn_starts.get(who, []):
            k = (t - t0) * FPS
            if 0 <= k < 12:
                ph = k / 3.0; i = int(ph); u = ease('classic', ph - i); v = [1, 0, 1, 0, 0][i:i + 2]
                return 2.2 * (v[0] + (v[1] - v[0]) * u)
        return 0.0

    def flutter(self, img, f, H):
        """裙带飘动: hem swings on a 30-frame Sine ease-in-out loop, pivot at the waist; feet stay planted."""
        Hh_, W = img.shape[:2]; yy, xx = np.mgrid[0:Hh_, 0:W].astype(np.float32)
        u = np.clip((yy - 0.55 * Hh_) / (0.40 * Hh_), 0, 1); w = np.sin(np.pi * u * 0.92) ** 1.5
        dx = 0.005 * Hh_ * math.sin(2 * math.pi * f / 30) * w
        return hq_remap(img, yy, xx + dx)

    def draw_actor(self, canvas, a, f, t, x0, y0, Z):
        C = self.char(a['id']); who = a['role']
        mouth = self.mouths.get(who, ['REST'] * self.n)[f]
        seed = zlib.crc32(who.encode()) % 57
        eye = blink_state(f, seed)
        pose = a['pose']; armst = None
        if 'arm' in a:
            lw, el, wr, hand = arm_state(a['arm'], t)
            if lw < 0.999: pose = 'stand_talk'; armst = (lw, el, wr, hand)
        P = C.poses[pose]
        img = self.face(a['id'], pose, mouth, eye).astype(np.float32)
        if armst is not None: img = self.arm(a['id']).render(img, lower_t=armst[0], elbow=armst[1], wrist=armst[2], hand=armst[3])
        plan = self.hold_plan(a['id'], pose, a['hold']) if a.get('hold') else None
        talking = mouth != 'REST' or any(s <= t < e for s, e in cfg.TURNS.get(who, []))
        head = 1.5 * math.sin(2 * math.pi * (f + seed * 7) / 180) + (2.0 * math.sin(2 * math.pi * f / 26) if talking else 0.0) + self.nod(who, t)
        breath = P['H'] * 0.006 * (0.5 - 0.5 * math.cos(2 * math.pi * (f + seed * 5) / 90))
        mirror_sign = 1
        img = C.warp(pose, img, head_deg=head, breath=breath)
        if a.get('flutter') and pose.startswith('stand'): img = self.flutter(img, f + seed, P['H'])
        ax, ay = Character.feet_anchor(P['img'])
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8), 'RGBA')
        r = C.rig['stand_neutral']; native = 'left' if (r['eyeL']['x1'] - r['eyeL']['x0']) < (r['eyeR']['x1'] - r['eyeR']['x0']) else 'right'
        fc = a.get('face')
        if isinstance(fc, list): fc = [v for k_, v in fc if t >= k_][-1]
        mirror = (fc != native) if fc else a.get('mirror', False)
        if mirror: im = im.transpose(Image.FLIP_LEFT_RIGHT); ax = im.width - ax
        pad = 8; padded = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0)); padded.paste(im, (pad, pad)); im = padded
        ax += pad; ay += pad
        s = a['scale']; X, Yf = a['x'], a['floor']
        Lx = (X - ax * s - x0) * Z; Tt = (Yf - ay * s - y0) * Z; R = Lx + im.width * s * Z; B = Tt + im.height * s * Z
        ox0, oy0, ox1, oy1 = math.ceil(Lx), math.ceil(Tt), math.floor(R), math.floor(B)
        if ox1 <= 0 or oy1 <= 0 or ox0 >= OW or oy0 >= OH: return
        k = 1 / (s * Z); box = ((ox0 - Lx) * k, (oy0 - Tt) * k, (ox1 - Lx) * k, (oy1 - Tt) * k)
        spr = im.convert('RGBa').resize((ox1 - ox0, oy1 - oy0), Image.LANCZOS, box=box).convert('RGBA')
        if 'clip_y' in a:
            cut = int(round((a['clip_y'] - y0) * Z)) - oy0
            if cut < spr.height:
                al = np.array(spr.getchannel('A')); al[max(0, cut):] = 0; spr.putalpha(Image.fromarray(al))
        if a.get('shadow', True):
            sh = Image.new('L', (OW, OH), 0); d = ImageDraw.Draw(sh)
            sx, sy = (X - x0) * Z, (Yf - y0) * Z; rx = a.get('shadow_w', 260) * s * Z
            d.ellipse([sx - rx, sy - rx * 0.16, sx + rx, sy + rx * 0.16], fill=80)
            canvas.paste((40, 25, 12), (0, 0), sh.filter(ImageFilter.GaussianBlur(max(2, 10 * s * Z))))
        self._paste(canvas, spr, ox0, oy0)
        if plan is not None:
            kind, (px, py, pw), hmask, rim = plan
            W0 = im.width - 2 * pad
            if mirror: px = W0 - px - pw
            ow = max(8, int(round(pw * s * Z / 4)) * 4)
            pim, rimxy = self.prop_out(kind, ow)
            PL = (X + (px + pad - ax) * s - x0) * Z; PT = (Yf + (py + pad - ay) * s - y0) * Z
            self._paste(canvas, pim, int(round(PL)), int(round(PT)))
            hm = Image.fromarray((hmask * 255).astype(np.uint8))
            if mirror: hm = hm.transpose(Image.FLIP_LEFT_RIGHT)
            hp = Image.new('L', (hm.width + 2 * pad, hm.height + 2 * pad), 0); hp.paste(hm, (pad, pad))
            hm = hp.resize((ox1 - ox0, oy1 - oy0), Image.BILINEAR, box=box)
            hand_layer = spr.copy(); hand_layer.putalpha(Image.fromarray(np.minimum(np.array(spr.getchannel('A')), np.array(hm))))
            self._paste(canvas, hand_layer, ox0, oy0)
            if rimxy is not None: self.emitters.append((x0 + (PL + rimxy[0]) / Z, y0 + (PT + rimxy[1]) / Z, s))

    def text(self, img, txt, size, y, alpha, color=(255, 214, 90)):
        if size not in self.font_cache: self.font_cache[size] = ImageFont.truetype(FONT, size)
        ft = self.font_cache[size]; lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        w = d.textlength(txt, font=ft); x = (OW - w) / 2
        for dx, dy in [(-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)]:
            d.text((x + dx, y + dy), txt, font=ft, fill=(60, 20, 5, int(255 * alpha)))
        d.text((x, y), txt, font=ft, fill=color + (int(255 * alpha),))
        sh = lay.filter(ImageFilter.GaussianBlur(10)); out = img.convert('RGBA'); out.alpha_composite(Image.fromarray((np.array(sh) * np.array([0, 0, 0, 0.6])).astype(np.uint8))); out.alpha_composite(lay)
        return out.convert('RGB')

    def frame(self, f):
        t = self.cfg.T0 + f / FPS
        shot = next(s for s in self.cfg.SHOTS if s['t0'] <= t < s['t1'] or s is self.cfg.SHOTS[-1])
        img = super().frame(f)
        if 'shake' in shot and shot['shake'][0] <= t < shot['shake'][1]:          # 镜头抖动
            rng = np.random.default_rng(f); I = shot['shake'][2]; dr = 1 if f % 2 == 0 else -1
            dx, dy = dr * I * rng.uniform(-1, 3), I * rng.uniform(-2, 2)
            z = 1.03; big = img.resize((int(OW * z), int(OH * z)), Image.BICUBIC)
            ox, oy = int((big.width - OW) / 2 + dx), int((big.height - OH) / 2 + dy); img = big.crop((ox, oy, ox + OW, oy + OH))
        if 'dark' in shot and t >= shot['dark'][0]:                                 # 独白黑幕
            k = shot['dark'][1] * smooth((t - shot['dark'][0]) / 1.2)
            yy, xx = np.mgrid[0:OH, 0:OW]; r = np.sqrt(((xx - OW / 2) / (OW * 0.55)) ** 2 + ((yy - OH * 0.42) / (OH * 0.55)) ** 2)
            m = 1 - k * np.clip(r * 1.1, 0, 1) ** 1.6
            img = Image.fromarray((np.asarray(img, np.float32) * m[..., None]).clip(0, 255).astype(np.uint8))
        if 'title' in shot:
            a0, a1 = shot['title']; al = min(1, max(0, (t - a0) / 0.5)) * min(1, max(0, (a1 - t) / 0.5))
            if al > 0: img = self.text(img, TITLE, 92, 120, al)
        if 'endcard' in shot and t >= shot['endcard'][0]:
            al = min(1, (t - shot['endcard'][0]) / 0.5); img = self.text(img, 'कहानी जारी है', 84, 470, al, (255, 236, 200))
        return img

def main():
    out = sys.argv[1]; args = sys.argv[2:]
    stills = next((a.split('=')[1] for a in args if a.startswith('--at=')), None)
    jobs = int(args[args.index('--jobs') + 1]) if '--jobs' in args else 1
    fr = args[args.index('--frames') + 1] if '--frames' in args else None
    st = Scene1()
    if stills:
        for s in stills.split(','):
            f = int(round(float(s) * FPS)); st.frame(f).save(f'{out}_{float(s):05.1f}.png')
        return
    a, b = (map(int, fr.split(':')) if fr else (0, st.n))
    if jobs > 1 and not fr:
        cuts = np.linspace(0, st.n, jobs + 1).astype(int); procs, parts = [], []
        for i in range(jobs):
            p = f'{out}.part{i}.mp4'; parts.append(p)
            procs.append(subprocess.Popen([sys.executable, __file__, p, '--frames', f'{cuts[i]}:{cuts[i + 1]}']))
        for p in procs: assert p.wait() == 0
        with open(out + '.list', 'w') as fh: fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', out + '.list', '-i', cfg.MIX, '-map', '0:v', '-map', '1:a',
                        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
        for p in parts + [out + '.list']: os.remove(p)
        print('done', out); return
    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', '-preset', 'medium', out], stdin=subprocess.PIPE)
    for f in range(a, b): w.stdin.write(st.frame(f).tobytes())
    w.stdin.close(); w.wait()

if __name__ == '__main__':
    main()
