"""Bahu 1: Faces.fla face #1 ('Symbol 1 copy 3') with its own FLA face animation (eye-blink tween, 6 lip shapes, iris)
on Body1.fla bodies with their own frame-by-frame hand loops (standing 'Symbol 3', seated 'Symbol 32'),
re-coloured to Drive Bahu 1 (B01 Ochre Cardigan: red sari, ochre blouse, ochre/yellow border).
Shots: standing idle, standing talking, sitting idle, sitting talking - kitchen plate 22."""
import sys, os, math, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'khichdi-story'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from flarig import FlaHead
from bodyrig import Body1, Dressed
import props

S = '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad'
PLATE = f'{S}/bg5/22_Green_Kitchen_Fridge/bg.png'
OUT = os.path.join(HERE, 'Bahu1_Face1_Body1FLA_DriveClothes.mp4')
FPS, OW, OH = 30, 1920, 1080
BODY_FPS, BODY_LOOP = 24, 11                   # Body1.fla has no frameRate attribute -> Animate default 24 fps; hand loop = 11 frames
FY = 3950                                      # floor line on plate 22
H_STAND = 3000                                 # standing height (head to feet) in plate pixels
RATIO = float(os.environ.get('RATIO', 3.5)); DROP = float(os.environ.get('DROP', 1.3)); HDX = float(os.environ.get('HDX', -0.8))

# Drive Bahu 1 palette over the Body1 colours
SARI, SARI_D, CARD, CARD_D, BORDER = '#990000', '#6B0000', '#9E6400', '#6A4300', '#E8A010'
CM = {'#949B65': CARD, '#5B6038': CARD_D, '#676E79': CARD,            # blouse + sleeve shading
      '#909953': BORDER,                                               # sari border
      '#616798': SARI, '#636996': SARI, '#64679A': SARI, '#464B77': SARI_D, '#260222': '#3A0000',
      '#FF8B63': SARI, '#262825': SARI, '#4B504A': SARI, '#8F9764': SARI,   # Body1 patch/stitch groups -> plain sari
      '#CC7D3C': SARI,
      '#F5AD76': '#F5BC8B', '#F5B084': '#F6BF92', '#F2B086': '#F3BF94'}                                              # body skin = the FLA face's jaw/neck skin

HEAD = FlaHead('Symbol 1 copy 3', eyes=['3-4th_R', '3-4th_Lii copy'], mouth='Symbol 2iii copy',
               brows=['SymbR', 'Symboltttt 4 copy 2'], flip=False, scale=0.8)
HEAD.cmap = {'#B8703B': '#F0B48A'}                                   # eyelid in this face's skin tone (FLA lid is darker brown)
BS = Body1('Symbol 3', CM, scale=2.5, nloop=BODY_LOOP)
BT = Body1('Symbol 32', CM, scale=2.5, nloop=BODY_LOOP)
DS = Dressed(BS, HEAD, ratio=RATIO, drop=DROP, dx=HDX)
NK = BS.neck()[2] / BT.neck()[2]                                     # Symbol 32 is drawn ~5 % larger than Symbol 3
DT = Dressed(BT, HEAD, ratio=RATIO, drop=DROP, dx=HDX, s=DS.s / NK)           # head in proportion to the seated body

# mudha under the seated body (Symbol 32 frame px: thigh underside ~y 1320, hips x ~650-1060, feet bottom = bbox bottom)
MUD_W = 700
md = props.mudha(MUD_W)
SEAT_X, SEAT_Y = 790, 1320

def bbox(im):
    return im.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox()

plate = Image.open(PLATE).convert('RGB')

def character(pose, bf, tilt, st):
    D = DS if pose == 'stand' else DT
    im, (P, _) = D.compose(bf, tilt=tilt, **st)
    if pose == 'sit':
        c = Image.new('RGBA', im.size, (0, 0, 0, 0))
        c.alpha_composite(md, (int(P + SEAT_X - md.width / 2), int(P + SEAT_Y - 0.10 * md.height)))
        c.alpha_composite(im); im = c
    return im, P

# plate scale from the standing character (head top to feet)
_s, _P = character('stand', 0, 0.0, dict(blink=0, mouth=0, gaze=0))
_b = bbox(_s); SC = H_STAND / (_b[3] - _b[1])                            # sheet px -> plate px
SCP = {'stand': SC, 'sit': SC * NK}                                    # same head size on screen standing and seated
FEET = {'stand': _b[3]}
_t, _ = character('sit', 0, 0.0, dict(blink=0, mouth=0, gaze=0))
FEET['sit'] = _P + bbox(BT.frame(0))[3]
CX = {'stand': (_b[0] + _b[2]) / 2, 'sit': (bbox(_t)[0] + bbox(_t)[2]) / 2}

# ---------------- face tracks (FLA symbols' own frames) ----------------
BLINK = list(range(4, 16))                     # eye symbol blink = lid mask tween frames 4..15

def blink_track(n, seed):
    r = random.Random(seed); tr = [0] * n; f = r.randint(20, 45)
    while f < n:
        for k, b in enumerate(BLINK):
            if f + k < n: tr[f + k] = b
        if r.random() < 0.15: f += len(BLINK) + 3; continue
        f += r.randint(55, 85)
    return tr

def gaze_track(n, seed):
    r = random.Random(seed); tr = [0.0] * n; f = 0; g = 0.0
    while f < n:
        hold = r.randint(30, 65); tgt = r.choice([0, 0, -2.0, 1.5, 1.0])
        for k in range(hold):
            if f + k < n: tr[f + k] = g + (tgt - g) * min(1, (k + 1) / 2)
        g = tgt; f += hold
    return tr

def talk_track(n, seed):
    r = random.Random(seed); tr = [0] * n; f = 8
    while f < n:
        for w in range(r.randint(3, 6)):
            for s in range(r.randint(1, 3)):
                sh = r.choice([1, 2, 3, 3, 4, 4, 5]); h = r.randint(3, 5)
                for k in range(h):
                    if f + k < n: tr[f + k] = sh
                f += h
            f += r.randint(2, 4)
        f += r.randint(12, 22)
    return tr

# ---------------- shots ----------------
X_ST, X_SI = 3000, 3000
SHOTS = [  # title, pose, talking, seconds, cam (cx, cy, w) start, end
    ('Standing - Idle',    'stand', False, 6.0, (X_ST, FY - 1600, 5600), (X_ST, FY - 1650, 5300)),
    ('Standing - Talking', 'stand', True,  8.0, (X_ST, FY - 2200, 3400), (X_ST, FY - 2230, 3200)),
    ('Sitting - Idle',     'sit',   False, 6.0, (X_SI, FY - 1450, 5800), (X_SI, FY - 1500, 5500)),
    ('Sitting - Talking',  'sit',   True,  8.0, (X_SI, FY - 2050, 3400), (X_SI, FY - 2080, 3200)),
]

def smooth(u): return u * u * (3 - 2 * u)

try: FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
except Exception: FONT = ImageFont.load_default()

def render(test=False):
    p = None
    if not test:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', OUT], stdin=subprocess.PIPE)
    gf = 0
    for si, (title, pose, talking, secs, c0, c1) in enumerate(SHOTS):
        n = int(secs * FPS); xc = X_ST if pose == 'stand' else X_SI
        bt = blink_track(n, 10 + si); gt = gaze_track(n, 20 + si); mt = talk_track(n, 30 + si) if talking else [0] * n
        for f in range(n):
            if test and f not in (n // 2, n // 2 + 5): gf += 1; continue
            t = gf / FPS; u = smooth(f / max(1, n - 1))
            cx, cy, cw = (a + (b - a) * u for a, b in zip(c0, c1)); ch = cw * OH / OW
            Z = OW / cw; x0 = cx - cw / 2; y0 = cy - ch / 2
            frame = plate.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((OW, OH), Image.LANCZOS).convert('RGBA')
            bf = int(t * BODY_FPS) % BODY_LOOP                               # Body1 hand loop, as in the FLA
            tilt = 0.6 * math.sin(2 * math.pi * t / 4.7) + (0.9 * math.sin(2 * math.pi * t / 1.9) if talking else 0)
            st = dict(blink=bt[f], mouth=mt[f], gaze=round(gt[f] * 2) / 2)
            im, P = character(pose, bf, tilt, st)
            k = SCP[pose] * Z
            ims = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
            L = (xc - x0) * Z - CX[pose] * k; T = (FY - y0) * Z - FEET[pose] * k
            frame.alpha_composite(ims, (int(round(L)), int(round(T))))
            d = ImageDraw.Draw(frame)
            d.rounded_rectangle((24, 22, 24 + d.textlength('Bahu 1  |  ' + title, font=FONT) + 28, 76), 12, fill=(0, 0, 0, 150))
            d.text((38, 30), 'Bahu 1  |  ' + title, font=FONT, fill=(255, 255, 255))
            if p: p.stdin.write(frame.convert('RGB').tobytes())
            if test: frame.convert('RGB').save(os.path.join(S, 'fla', 'r', f'b1b_{si}_{f}.png'))
            if f == n // 2: frame.convert('RGB').save(os.path.join(S, 'fla', 'r', f'b1b_{si}.jpg'), quality=88)
            gf += 1
        print(title, 'done', flush=True)
    if p: p.stdin.close(); p.wait()

if __name__ == '__main__':
    render(test='test' in sys.argv)
