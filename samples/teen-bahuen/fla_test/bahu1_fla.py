"""Bahu 1 test: Drive B01 body/clothes + Faces.fla face #4 ('Symbol 1 copy 4', braid) with the FLA's own
face animation (eye blink tween, 6 lip shapes, iris), standing idle / talking, sitting idle / talking."""
import sys, os, math, random, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'tools')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'khichdi-story'))
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from flarig import FlaHead, Fitted
import props

S = '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad'
DRV = f'{S}/drivechars/B01 Bahu 01 Ochre Cardigan'
PLATE = f'{S}/bg5/22_Green_Kitchen_Fridge/bg.png'
OUT = os.path.join(HERE, 'Bahu1_FLA_face_poses.mp4')
FPS, OW, OH = 30, 1920, 1080
SUP = 2                                        # body sheets are composed at 2x so the head stays crisp
FY = 3950                                      # floor line on plate 22
H_STAND = 3000                                 # standing height in plate pixels

random.seed(4)
HEAD = FlaHead('Symbol 1 copy 4', eyes=['3oo', '3oii'], mouth='Symiiii copy 2', brows=['Symooiii', 'Symoo'], flip=False, scale=1.0)

PADT = 700                                     # room above the sheet: the FLA head is taller than the Drive head

def load2x(p):
    im = Image.open(p).convert('RGBA'); im = im.resize((im.width * SUP, im.height * SUP), Image.LANCZOS)
    c = Image.new('RGBA', (im.width, im.height + PADT), (0, 0, 0, 0)); c.paste(im, (0, PADT)); return c

stand = load2x(f'{DRV}/Bahu_01_01_Standing.png'); seat = load2x(f'{DRV}/Bahu_01_03_Seated.png')
FS = Fitted(HEAD, stand, 0.36); FT = Fitted(HEAD, seat, 0.45)
# mudha under the hips of the seated sheet (sheet coords x 290, seat surface y 1110; floor 1500)
md = props.mudha(450 * SUP)
seat_body = Image.new('RGBA', FT.body.size, (0, 0, 0, 0))
seat_body.alpha_composite(md, (int(290 * SUP - md.width / 2), int(1110 * SUP + PADT - 0.10 * md.height)))
seat_body.alpha_composite(FT.body)
FT_body = seat_body

def abox(im):
    return np.array(im.getchannel('A')).astype(bool)
sb = stand.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox()
ST_SC = H_STAND / (sb[3] - sb[1] if sb[1] > PADT - 5 else sb[3] - PADT)                                    # sheet(2x) -> plate
TT_SC = ST_SC * FS.dm / FT.dm                                         # same head size when seated
tb = seat.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox()

plate = Image.open(PLATE).convert('RGB')

# ---------------- animation tracks ----------------
BLINK = list(range(4, 16))                     # the FLA eye symbol's own blink (lid mask tween), 12 frames

def blink_track(n, seed):
    r = random.Random(seed); tr = [0] * n; f = r.randint(20, 45)
    while f < n:
        for k, b in enumerate(BLINK):
            if f + k < n: tr[f + k] = b
        if r.random() < 0.15: f += len(BLINK) + 3; continue    # occasional double blink
        f += r.randint(55, 85)
    return tr

def gaze_track(n, seed, base=0.0):
    r = random.Random(seed); tr = [base] * n; f = 0; g = base
    while f < n:
        hold = r.randint(30, 65); tgt = base + r.choice([0, 0, -2.5, 2.0, 1.0])
        for k in range(hold):
            if f + k < n: tr[f + k] = g + (tgt - g) * min(1, (k + 1) / 2)   # snaps in 2 frames
        g = tgt; f += hold
    return tr

def talk_track(n, seed):
    """mouth shape per frame (0 = closed) - syllables held 3-5 frames, closes at word ends, pauses between phrases"""
    r = random.Random(seed); tr = [0] * n; f = 8
    while f < n:
        for w in range(r.randint(3, 6)):                               # words in a phrase
            for s in range(r.randint(1, 3)):                           # syllables
                sh = r.choice([1, 2, 3, 3, 4, 4, 5]); h = r.randint(3, 5)
                for k in range(h):
                    if f + k < n: tr[f + k] = sh
                f += h
            h = r.randint(2, 4); f += h                                  # lips meet between words
        f += r.randint(12, 22)                                           # pause
    return tr

# ---------------- shots ----------------
# (title, pose, talking, seconds, cam start (cx, cy, w), cam end)
X_CH = 2700
SHOTS = [
    ('Standing - Idle',   'stand', False, 6.0, (X_CH + 700, FY - 1650, 6200), (X_CH + 650, FY - 1700, 5900)),
    ('Standing - Talking', 'stand', True,  8.0, (X_CH + 500, FY - 2350, 2900), (X_CH + 480, FY - 2380, 2700)),
    ('Sitting - Idle',    'sit',   False, 6.0, (X_CH + 700, FY - 1350, 5600), (X_CH + 650, FY - 1380, 5300)),
    ('Sitting - Talking', 'sit',   True,  8.0, (X_CH + 550, FY - 2000, 2900), (X_CH + 530, FY - 2020, 2700)),
]

def smooth(u): return u * u * (3 - 2 * u)

try: FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 34)
except Exception: FONT = ImageFont.load_default()

def char_image(pose, t, f, st, talking, mouth_prev):
    """composited character (sheet 2x space) and its plate placement"""
    tilt = 0.7 * math.sin(2 * math.pi * t / 4.7)
    if talking:
        tilt += 1.2 * math.sin(2 * math.pi * t / 1.9) * (1 if st['mouth'] else 0.4)
    if pose == 'stand':
        im = FS.compose(tilt=tilt, **st); sc = ST_SC; bb = sb
    else:
        im = FT.compose(tilt=tilt, body=FT_body, **st)
        # the face layer over the new body: compose() draws the head over 'body'; braid etc already inside
        sc = TT_SC; bb = tb
    # breathing: 0.4 % vertical, feet fixed
    br = 1 + 0.004 * math.sin(2 * math.pi * t / 3.6)
    return im, sc, bb, br

def render(test=False):
    total = sum(int(s[3] * FPS) for s in SHOTS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', OUT], stdin=subprocess.PIPE)
    gf = 0
    for si, (title, pose, talking, secs, c0, c1) in enumerate(SHOTS):
        n = int(secs * FPS)
        bt = blink_track(n, 10 + si); gt = gaze_track(n, 20 + si); mt = talk_track(n, 30 + si) if talking else [0] * n
        for f in range(n):
            if test and f != n // 2: gf += 1; continue
            t = gf / FPS; u = smooth(f / max(1, n - 1))
            cx, cy, cw = (a + (b - a) * u for a, b in zip(c0, c1)); ch = cw * OH / OW
            Z = OW / cw; x0 = cx - cw / 2; y0 = cy - ch / 2
            frame = plate.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((OW, OH), Image.LANCZOS).convert('RGBA')
            st = dict(blink=bt[f], mouth=mt[f], gaze=round(gt[f] * 2) / 2)
            im, sc, bb, br = char_image(pose, t, f, st, talking, mt[f - 1] if f else 0)
            k = sc * Z                                                        # sheet(2x) px -> screen px
            w = int(im.width * k); h = int(im.height * k * br)
            ims = im.resize((w, h), Image.LANCZOS)
            feet_y = bb[3] * k * br                                           # screen offset of the feet inside ims
            # character x: sheet centre of the body bbox at X_CH
            cxs = (bb[0] + bb[2]) / 2 * k
            L = (X_CH - x0) * Z - cxs; T = (FY - y0) * Z - feet_y
            frame.alpha_composite(ims, (int(round(L)), int(round(T)))) if L > -w and T > -h else None
            d = ImageDraw.Draw(frame)
            d.rounded_rectangle((24, 22, 24 + d.textlength('Bahu 1  |  ' + title, font=FONT) + 28, 76), 12, fill=(0, 0, 0, 150))
            d.text((38, 30), 'Bahu 1  |  ' + title, font=FONT, fill=(255, 255, 255))
            if not test: p.stdin.write(frame.convert('RGB').tobytes())
            if f == n // 2: frame.convert('RGB').save(os.path.join(HERE, f'bahu1_{si}_{pose}_{"talk" if talking else "idle"}.jpg'), quality=90)
            gf += 1
        print(title, 'done', flush=True)
    p.stdin.close(); p.wait()

if __name__ == '__main__':
    render(test='test' in sys.argv)
