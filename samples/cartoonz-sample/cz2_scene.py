"""Host-format Cartoonz-style sample (~44 s): host kid to camera + two ghost skits + title cards.
Original script, characters, sets.  Placeholder TTS voices (to be replaced by the user's VO).
Run: python3 cz2_scene.py <scratch> [frames-csv]   (needs <scratch>/vo/*.wav from the TTS step)"""
import io, os, sys, math, wave, json
import numpy as np, cairosvg
from PIL import Image
from multiprocessing import Pool
from cz_char import character_svg, CAST, f, line, shape, cr_path, INK
from cz_set import render_plate
from cz2_set import host_room_svg, hostel_room_svg, corridor_svg
from cz2_props import ghost_svg, torch_svg, chalk_card

FPS = 24; OW, OH = 1920, 1080; SR = 48000
S = sys.argv[1] if len(sys.argv) > 1 else '.'
DUR = 43.8; NF = int(round(DUR * FPS))

# line placements (seconds)  key -> (start, speaker)
CUES = {'h1': (0.40, 'golu'), 'h2': (5.00, 'golu'), 'h3': (8.80, 'golu'), 'n1': (11.60, 'golu_vo'), 'p1': (16.40, 'pappu'),
        'g1': (18.50, 'ghost'), 's1': (20.15, 'pappu'), 'h4': (21.80, 'golu'), 'h5': (27.00, 'golu'), 'w1': (33.70, 'warden'), 'h6': (38.00, 'golu')}


def load(k):
    w = wave.open(os.path.join(S, 'vo', k + '.wav'))
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def build_vo():
    out = np.zeros(int(DUR * SR) + SR, np.float32); spans = []
    for k, (t0, who) in CUES.items():
        a = load(k); i = int(t0 * SR)
        out[i:i + len(a)] += a
        spans.append((t0, t0 + len(a) / SR, who, k))
    return out[:int(DUR * SR)], spans


VO, SPANS = None, None
E = None


def init():
    global VO, SPANS, E
    VO, SPANS = build_vo()
    hop = SR // FPS
    E = np.array([20 * math.log10(max(1e-5, float(np.sqrt((VO[i*hop:(i+1)*hop] ** 2).mean())))) for i in range(NF)])


def speaker(t):
    for a, b, who, k in SPANS:
        if a <= t < b:
            return who
    return None


MOUTHS = {1: ['small', 'e', 'u', 'small'], 2: ['e', 'a', 'o', 'fv', 'e', 'a'], 3: ['a', 'o', 'a', 'clench', 'e', 'a']}


def lips(who, i):
    i2 = i - (i % 2)
    if speaker(i2 / FPS) != who:
        return None
    db = max(E[i2], E[min(NF - 1, i2 + 1)])
    lvl = 0 if db < -36 else 1 if db < -28 else 2 if db < -20 else 3
    if lvl == 0:
        return 'mbp' if (i2 // 2) % 3 == 0 else 'rest'
    seq = MOUTHS[lvl]
    return seq[(i2 // 2 * 7 + lvl) % len(seq)]


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, x):
    return a + (b - a) * x


def arms_tw(a, b, x):
    return [(lerp(p[0], q[0], x), lerp(p[1], q[1], x), q[2] if x > 0.5 else p[2]) for p, q in zip(a, b)]


def gest(rest, up, t, on, off, snap=0.21):
    if t < on or t > off + snap: return rest
    if t < on + snap: return arms_tw(rest, up, ease((t - on) / snap))
    if t > off: return arms_tw(up, rest, ease((t - off) / snap))
    return up


def blink(seed, i):
    rng = np.random.RandomState(seed); t = int(rng.uniform(8, 40))
    while t <= i:
        if i - t < 4: return ['half', 'closed', 'closed', 'half'][i - t]
        t += int(rng.uniform(2.0, 4.0) * FPS)
    return None


def tilt(who, i):
    vals = [2.5, -1.8, 1.5, -2.2]; tgt = 0; k = 0; last = -99
    for j in range(max(1, i - 150), i + 1):
        if speaker(j / FPS) == who and E[j] > -22 and E[j - 1] <= -22 and j - last >= 16:
            tgt = vals[k % 4]; k += 1; last = j
    return tgt


# ---------------------------------------------------------------- shots: (t0, t1, set, cam0, cam1)
def cam(cx, top, w): return (cx - w / 2, top, w)


SHOTS = [
    (0.00, 4.90, 'host', cam(1830, 600, 2050), cam(1830, 640, 1950)),
    (4.90, 8.60, 'host', cam(1840, 700, 1250), cam(1840, 700, 1250)),          # punch-in close (cut)
    (8.60, 11.40, 'card1', None, None),
    (11.40, 14.20, 'hostel', (0, 0, 3840), (120, 70, 3600)),
    (14.20, 15.90, 'hostel', cam(2980, 640, 1500), cam(2980, 660, 1420)),
    (15.90, 17.90, 'hostel', cam(900, 600, 1300), cam(900, 600, 1300)),
    (17.90, 20.10, 'hostel', cam(2880, 800, 1200), cam(2880, 800, 1200)),
    (20.10, 21.50, 'burst', None, None),
    (21.50, 26.80, 'host', cam(1840, 620, 1950), cam(1840, 660, 1850)),
    (26.80, 30.00, 'card2', None, None),
    (30.00, 32.40, 'corr', (0, 0, 3840), (200, 110, 3440)),
    (32.40, 33.40, 'eyes', None, None),
    (33.40, 36.60, 'corrK', cam(1900, 520, 1500), cam(1900, 540, 1420)),
    (36.60, 37.80, 'corr', (0, 0, 3840), (0, 0, 3840)),
    (37.80, 41.30, 'host', cam(1840, 690, 1300), cam(1840, 700, 1240)),
    (41.30, 43.80, 'card3', None, None),
]


def shot_at(t):
    for k, sh in enumerate(SHOTS):
        if sh[0] <= t < sh[1]: return k, sh
    return len(SHOTS) - 1, SHOTS[-1]


def cam_at(sh, t):
    x = ease((t - sh[0]) / (sh[1] - sh[0]))
    return tuple(lerp(a, b, x) for a, b in zip(sh[3], sh[4]))


# ---------------------------------------------------------------- per-shot content
def golu(i, t):
    pose = {'arms': [(100, 95, 'open'), (80, 85, 'open')]}
    face = {'eyes': 'open', 'brows': (0.3, 0, 0), 'mouth': 'smile', 'gaze': (0.12, 0.05)}
    if t < 4.9:
        pose['arms'] = gest(pose['arms'], [(125, 70, 'open'), (55, -45, 'palm')], t, 0.45, 4.4)
        face['brows'] = (0.6, 0, 0)
    elif t < 8.6:
        face.update(eyes='wide', brows=(0.8, -0.3, 0), mouth='rest')
        if t >= 7.05:
            face.update(eyes='half', brows=(0, 0, 1.2), mouth='smirk', gaze=(-0.7, 0.0))
    elif 21.5 <= t < 26.8:
        pose['arms'] = gest(pose['arms'], [(118, -50, 'palm'), (62, -50, 'palm')], t, 21.85, 24.3)
        face.update(brows=(0.5, -0.6, 0), mouth='rest')
        if t >= 24.4:
            face.update(eyes='half', brows=(0, 0, 0), mouth='frown', gaze=(0.1, 0.1))
    elif t >= 37.8:
        face.update(eyes='half', brows=(0.1, 0, 1.0), mouth='smirk', gaze=(0.1, 0.05))
    m = lips('golu', i)
    if m:
        face['mouth'] = m; pose['tilt'] = tilt('golu', i)
    b = blink(5, i)
    if b and face['eyes'] in ('open', 'wide', 'half'): face['eyes'] = b
    return character_svg('golu', 1800, 1250, pose, face, 1, uid=f'go{i}')


def zzz(x, y, t):
    out = ''
    for k in range(3):
        ph = (t * 0.6 + k / 3) % 1
        xx = x + 60 * ph + 25 * math.sin(ph * 6); yy = y - 260 * ph; sz = 50 + 60 * ph
        out += f'<text x="{f(xx)}" y="{f(yy)}" font-family="DejaVu Sans" font-weight="bold" font-size="{f(sz)}" fill="#e9ecff" stroke="{INK}" stroke-width="4" opacity="{f(1 - ph)}">Z</text>'
    return out


def blanket():
    d = cr_path([(220, 1180), (560, 1150), (900, 1170), (1250, 1140), (1480, 1170), (1500, 1660), (200, 1660)], k=0.5)
    out = shape(d, '#7e74b3', LW_())
    for k in range(5):
        out += line(f'M{280 + k*250},1190 q40,200 10,440', 5, '#665c9c')
    return out


def LW_():
    return 7


def hostel(i, t, k):
    out = ''
    # Pappu in bed (sitting against the pillow); wakes at 16.0
    asleep = t < 16.0
    face = {'eyes': 'closed', 'mouth': 'o' if (i // 12) % 2 else 'small', 'brows': (0, 0, 0), 'gaze': (0.5, 0)}
    ptilt = -9 if asleep else 0
    ny = 1080 if asleep else 1040
    if not asleep:
        face.update(eyes='wide', brows=(0.8, -0.8, 0), mouth='clench', gaze=(0.9, 0.0))
        if t < 16.15: face['eyes'] = 'half'
        if t >= 17.9: face.update(eyes='wide', mouth='small')
    m = lips('pappu', i)
    if m: face['mouth'] = m
    pose = {'arms': [(100, 95, 'open'), (80, 85, 'open')], 'tilt': ptilt}
    out += character_svg('pappu', 780, ny, pose, face, 1, uid=f'pa{i}')
    out += blanket()
    if asleep: out += zzz(1000, 760, t)
    # ghost at the table: back view until the turn at 17.95
    wob = t * 3
    if t < 17.95:
        out += ghost_svg(2980, 1650, 720, None, ('down', 'hold'), f'gh{i}', 1, wobble=wob, back=True)
    else:
        gface = {'eyes': 'open', 'mouth': 'smile', 'gaze': (0.6, 0.05), 'noodle': True}
        m = lips('ghost', i)
        if m: gface['mouth'] = m; gface['noodle'] = False
        b = blink(9, i)
        if b: gface['eyes'] = b
        out += ghost_svg(2980, 1650, 720, gface, ('down', 'hold'), f'gh{i}', -1, wobble=wob, hold='pan')
    if 14.2 <= t < 15.9:   # slurp marks
        for j, (dx, dy) in enumerate([(-60, -560), (40, -600), (130, -540)]):
            if (i // 3 + j) % 2:
                out += line(f'M{2980 + dx},{1650 + dy} l{20 * (1 if j % 2 else -1)},-40', 6)
    return out


def burst(i, t):
    """graphic scream insert: radial burst + both screaming."""
    out = f'<rect x="0" y="0" width="3840" height="2160" fill="#f6c443"/>'
    cx, cy = 1920, 1100
    for k in range(28):
        a0 = k * 2 * math.pi / 28 + (i // 2) * 0.03; a1 = a0 + math.pi / 28
        out += f'<path d="M{cx},{cy} L{f(cx + 4000*math.cos(a0))},{f(cy + 4000*math.sin(a0))} L{f(cx + 4000*math.cos(a1))},{f(cy + 4000*math.sin(a1))} Z" fill="#f08a2b"/>'
    shake = [(10, -6), (-8, 5), (6, 8), (-10, -4)][(i // 2) % 4]
    out += f'<g transform="translate({shake[0]*2},{shake[1]*2})">'
    out += character_svg('pappu', 1250, 1250, {'arms': [(40, -60, 'open'), (140, -120, 'open')], 'legs': (100, 70), 'near_front': True},
                         {'eyes': 'wide', 'mouth': 'scream', 'brows': (1.2, -0.5, 0), 'gaze': (0.9, 0), 'sweat': True}, 1, uid=f'bp{i}', scale=1.25)
    out += ghost_svg(2650, 2000, 980, {'eyes': 'wide', 'mouth': 'scream', 'gaze': (0.9, 0)}, ('up', 'up'), f'bg{i}', -1, wobble=t * 9)
    out += '</g>'
    return out


def corridor(i, t, wide=True):
    out = ''
    run = t >= 36.75
    rx = 0
    if run: rx = -2600 * ease((t - 36.75) / 0.30)
    trem = (6 if (i // 2) % 2 else -6) if not run else 0
    if wide:
        pf = {'eyes': 'wide', 'mouth': 'clench', 'brows': (1.0, -1.0, 0), 'gaze': (0.9, 0.05), 'sweat': True}
        out += character_svg('pappu', 1640 + rx + trem, 1390, {'arms': [(60, -20, 'open'), (40, -40, 'open')], 'legs': (100, 80) if not run else (40, 140), 'near_front': True}, pf, 1, uid=f'cp{i}')
        out += ghost_svg(2140 + rx - trem, 2010, 640, {'eyes': 'wide', 'mouth': 'clench', 'gaze': (-0.2, 0.0)}, ('hold', 'up'), f'cg{i}', 1, wobble=t * 8)
        if run:   # dust puffs left behind
            for j in range(6):
                ph = min(1, (t - 36.75) / 0.6)
                out += f'<circle cx="{1500 + j*160}" cy="{1960 - (j % 2) * 60}" r="{f(70 + 50*ph)}" fill="#c9c3b0" stroke="{INK}" stroke-width="5" opacity="{f(1 - ph*0.7)}"/>'
            for j in range(5):
                out += line(f'M{1400 + j*120},{1500 + j*90} l700,0', 8, '#ffffff', extra='opacity="0.6"')
        out += '<rect x="0" y="0" width="3840" height="2160" fill="#0b1030" opacity="0.38"/>'
        if not run and t < 32.4:   # red eyes far away, getting closer
            g = ease((t - 30.0) / 2.4); s_ = 0.5 + 1.2 * g
            for side in (-1, 1):
                ex = 1920 + side * 55 * s_; ey = 1000
                out += f'<ellipse cx="{f(ex)}" cy="{f(ey)}" rx="{f(34*s_)}" ry="{f(14*s_)}" fill="#e01020" transform="rotate({f(side*12)} {f(ex)} {f(ey)})"/>'
        if run:   # torch beam from the right
            out += torch_svg(3900, 1300, 10, 190, on=True, beam_len=2600)
    return out


def warden(i, t):
    face = {'eyes': 'angry', 'brows': (-0.2, 1.3, 0), 'mouth': 'frown', 'gaze': (0.8, 0.05)}
    m = lips('warden', i)
    if m: face['mouth'] = m if m not in ('small', 'u') else 'clench'
    pose = {'arms': [(100, 95, 'open'), (30, -10, 'fist')], 'tilt': tilt('warden', i)}
    out = '<rect x="0" y="0" width="3840" height="2160" fill="#0b1030" opacity="0.35"/>'
    out += character_svg('warden', 1980, 1080, pose, face, -1, uid=f'wa{i}')
    # torch in the near fist (mirrored: hand points screen-left)
    r = math.radians(30); el = (1980 - 0.74 * 0.675 * 430, 1080 + 0.31 * 430)
    wx = el[0] - 0.52 * 430 * math.cos(r) - 0.46 * 430 * math.cos(math.radians(-10)); wy = el[1] + 0.52 * 430 * math.sin(r) + 0.46 * 430 * math.sin(math.radians(-10))
    out += torch_svg(wx - 40, wy, 150, 185, on=t >= 33.45, beam_len=2200)
    return out


PLATES = {}


def plate(key, c0, c1):
    if key not in PLATES:
        fn = {'host': host_room_svg, 'hostel': hostel_room_svg, 'corr': corridor_svg, 'corrK': corridor_svg}[key]
        c = c0 if c0[2] >= c1[2] else c1
        im = render_plate(fn, c, int(OW * 1.1), int(OH * 1.1))
        if key == 'corrK':
            im = Image.eval(im, lambda v: int(v * 0.8))
        PLATES[key] = (c, im)
    return PLATES[key]


VIG = {}


def vignette(strength):
    if strength not in VIG:
        y, x = np.mgrid[0:OH, 0:OW]
        r = np.sqrt(((x - OW / 2) / (OW / 2)) ** 2 + ((y - OH / 2) / (OH / 2)) ** 2)
        VIG[strength] = (1 - strength * np.clip(r - 0.45, 0, 1) ** 1.6)[..., None]
    return VIG[strength]


CARDS = {}


def card(name, i):
    seed = i // 3
    key = (name, seed % 8)
    if key not in CARDS:
        if name == 'card1': im = chalk_card(['TYPE-1', 'MAGGI BHOOT'], seed=seed % 8, sizes=[120, 200])
        elif name == 'card2': im = chalk_card(['TYPE-2', 'SABSE KHATARNAK'], seed=seed % 8, red_eyes=True, sizes=[110, 150])
        else: im = chalk_card(['TO BE', 'CONTINUED..'], seed=seed % 8, sizes=[170, 170])
        CARDS[key] = im
    return CARDS[key]


def render(i):
    out = os.path.join(S, 'frames', f'{i:05d}.jpg')
    t = i / FPS
    k, sh = shot_at(t)
    name = sh[2]
    if name.startswith('card'):
        card(name, i).save(out, quality=94); return
    if name == 'eyes':
        im = chalk_card([' '], seed=i // 3, red_eyes=True)
        im = im.crop((0, int(OH * 0.25), OW, int(OH * 0.25) + OH)).resize((OW, OH)) if False else im
        im.save(out, quality=94); return
    if name == 'burst':
        c = (0, 0, 3840); svg_parts = burst(i, t); bg = Image.new('RGBA', (OW, OH), (0, 0, 0, 255)); vig = 0.15
    else:
        c = cam_at(sh, t)
        pc, pim = plate(name, sh[3], sh[4])
        sx = pim.width / pc[2]
        box = ((c[0] - pc[0]) * sx, (c[1] - pc[1]) * sx, (c[0] - pc[0] + c[2]) * sx, (c[1] - pc[1] + c[2] * OH / OW) * sx)
        bg = pim.resize((OW, OH), Image.LANCZOS, box=box).convert('RGBA')
        if name == 'host': svg_parts = golu(i, t); vig = 0.30
        elif name == 'hostel': svg_parts = hostel(i, t, k); vig = 0.55
        elif name == 'corr': svg_parts = corridor(i, t); vig = 0.75
        else: svg_parts = warden(i, t); vig = 0.65
    ch = c[2] * OH / OW
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{OW}" height="{OH}" viewBox="{f(c[0])} {f(c[1])} {f(c[2])} {f(ch)}">{svg_parts}</svg>'
    fg = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGBA')
    bg.alpha_composite(fg)
    a = np.asarray(bg.convert('RGB')).astype(np.float32) * vignette(vig)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out, quality=94)


if __name__ == '__main__':
    os.makedirs(os.path.join(S, 'frames'), exist_ok=True)
    frames = [int(v) for v in sys.argv[2].split(',')] if len(sys.argv) > 2 else list(range(NF))
    with Pool(4, initializer=init) as p:
        for n, _ in enumerate(p.imap_unordered(render, frames, chunksize=4)):
            if n % 100 == 0: print(n, flush=True)
