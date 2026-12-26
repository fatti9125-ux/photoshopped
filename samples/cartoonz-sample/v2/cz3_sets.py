"""Original perspective sets for the v2 sample (world 3840x2160).
ROOM  - Bunty's room (day = host corner, night = 5:47 am), one floor plan for both.
COURT - 'Parivaar Adalat' family court gag.
LIVING- Mamaji's living room.
Painted look: flat colour planes + perspective, worn plaster speckles/cracks, one light source, world-locked grain."""
import io, math
import numpy as np, cairosvg
from PIL import Image
from cz3 import INK, f, P, taper

W, H = 3840, 2160
VP = (1920, 900)
LINE = 6


def sh(d, fill, lw=LINE, extra=''):
    return f'<path d="{d}" fill="{fill}" stroke="{INK}" stroke-width="{lw}" stroke-linejoin="round" {extra}/>'


def poly(pts, fill, lw=LINE, extra=''):
    return sh(P(pts), fill, lw, extra)


def speck(seed, n, x0, y0, x1, y1, col='#000', op=0.10, rmax=20):
    rng = np.random.RandomState(seed); out = ''
    for _ in range(n):
        x = rng.uniform(x0, x1); y = rng.uniform(y0, y1); r = rng.uniform(3, rmax)
        out += f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(r)}" ry="{f(r * rng.uniform(0.5, 1))}" fill="{col}" opacity="{f(op * rng.uniform(0.4, 1))}"/>'
    return out


def cracks(seed, n, x0, y0, x1, y1, col):
    rng = np.random.RandomState(seed); out = ''
    for _ in range(n):
        x = rng.uniform(x0, x1); y = rng.uniform(y0, y1); pts = [(x, y)]
        for k in range(4):
            x += rng.uniform(-35, 35); y += rng.uniform(10, 45); pts.append((x, y))
        out += taper(pts, 4, col)
    return out


def floor_tiles(y0, col_a, col_b, line, n=10, vp=VP):
    out = f'<rect x="0" y="{y0}" width="{W}" height="{H - y0}" fill="{col_a}"/>'
    for k in range(1, 14):
        t = (k / 13) ** 1.7; y = y0 + (H - y0) * t
        out += f'<line x1="0" y1="{f(y)}" x2="{W}" y2="{f(y)}" stroke="{line}" stroke-width="{f(2 + 3 * t)}"/>'
    for k in range(-14, 15):
        xb = vp[0] + k * 330
        xt = vp[0] + (xb - vp[0]) * (y0 - vp[1]) / (H - vp[1])
        out += f'<line x1="{f(xt)}" y1="{y0}" x2="{f(xb)}" y2="{H}" stroke="{line}" stroke-width="3"/>'
    return out


# ------------------------------------------------------------------ Bunty's room
ROOM_DAY = dict(wall='#d7a585', wall2='#c38f70', trim='#8c5a44', floor='#b0553f', floor2='#9a4936', fline='#7d3a2c', sky='#cfe9ee', curtain='#3f8f8b',
                curtain2='#2f6f6c', wood='#7a4e32', wood2='#5e3a24', bed='#e9d7a8', bed2='#c9b483', blanket='#6c7fc2', blanket2='#55669f', pillow='#f2ece0',
                poster='#f1e6c8', crack='#9b6d55')
ROOM_NIGHT = dict(wall='#3b4570', wall2='#313a60', trim='#232946', floor='#3a3555', floor2='#302b48', fline='#24203a', sky='#18234a', curtain='#22465a',
                  curtain2='#1a3646', wood='#3c2f45', wood2='#2c2234', bed='#5b6390', bed2='#474e75', blanket='#3e4c86', blanket2='#323e6e', pillow='#8a91b8',
                  poster='#6c7096', crack='#2b3158')
BACK = 1500            # floor line at the back wall
BED = dict(x0=2420, x1=3700, top=1290, front=1420, floor=1700)   # bed: mattress top plane and front face
TABLE = dict(x0=2050, x1=2330, top=1330, floor=1690)


def room_svg(night=False):
    c = ROOM_NIGHT if night else ROOM_DAY
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="{c["wall"]}"/>'
    # left wall going toward camera (perspective) + skirting
    s += poly([(0, 0), (420, 160), (420, BACK - 60), (0, H - 300)], c['wall2'], 0)
    s += taper([(420, 160), (420, BACK - 60)], 7)
    s += floor_tiles(BACK, c['floor'], c['floor2'], c['fline'])
    s += poly([(420, BACK - 60), (W, BACK - 60), (W, BACK), (420, BACK)], c['trim'], 5)
    s += poly([(0, H - 300), (420, BACK - 60), (420, BACK), (0, H - 240)], c['trim'], 5)
    # window on the back wall with curtains
    s += poly([(620, 300), (1240, 300), (1240, 1020), (620, 1020)], c['wood'])
    s += f'<rect x="660" y="340" width="540" height="640" fill="{c["sky"]}"/>'
    if night:
        s += '<circle cx="1050" cy="480" r="62" fill="#efe9c8"/>'
        rng = np.random.RandomState(3)
        for _ in range(18):
            s += f'<circle cx="{f(rng.uniform(670, 1190))}" cy="{f(rng.uniform(350, 900))}" r="{f(rng.uniform(2, 5))}" fill="#dfe6ff" opacity="0.8"/>'
        s += poly([(660, 860), (800, 800), (950, 850), (1200, 780), (1200, 980), (660, 980)], '#0f1630', 0)
    else:
        s += poly([(660, 820), (820, 760), (1000, 810), (1200, 740), (1200, 980), (660, 980)], '#9cc79a', 0)
        s += '<circle cx="1080" cy="470" r="55" fill="#fff6d0" opacity="0.9"/>'
    s += taper([(930, 340), (930, 980)], 14, c['wood']) + taper([(660, 660), (1200, 660)], 14, c['wood'])
    for sx_, d in ((580, 1), (1280, -1)):
        pts = [(sx_ - 70 * d, 270), (sx_ + 90 * d, 270), (sx_ + 60 * d, 700), (sx_ + 110 * d, 1110), (sx_ - 80 * d, 1110), (sx_ - 50 * d, 690)]
        s += poly(pts, c['curtain'], 5)
        for k in range(3):
            s += taper([(sx_ + (k * 36 - 10) * d, 300), (sx_ + (k * 36 - 24) * d, 700), (sx_ + (k * 36) * d, 1090)], 4, c['curtain2'])
    s += poly([(500, 250), (1360, 250), (1360, 278), (500, 278)], c['wood2'], 4)
    # posters: a cricket poster (bat & ball) and a hand-lettered doodle
    s += poly([(1460, 360), (1860, 360), (1860, 880), (1460, 880)], c['poster'], 5)
    s += poly([(1600, 460), (1650, 450), (1720, 760), (1680, 772)], '#c48a4c', 4) + f'<circle cx="1560" cy="740" r="34" fill="#c0392b" stroke="{INK}" stroke-width="4"/>'
    s += poly([(1940, 430), (2200, 410), (2215, 720), (1955, 735)], '#9fc6b0' if not night else '#4c6070', 5)
    s += taper([(1985, 520), (2050, 480), (2120, 530), (2175, 490)], 7, '#7b4f96') + taper([(1990, 610), (2170, 600)], 6, '#7b4f96')
    # shelf with books, trophy
    s += poly([(1440, 1000), (2240, 1000), (2240, 1030), (1440, 1030)], c['wood'], 5)
    x = 1470
    for w_, h_, col in [(54, 190, '#c0392b'), (46, 170, '#2f6fb0'), (62, 210, '#e3a72f'), (50, 180, '#3f8f5a'), (44, 160, '#8e44ad')]:
        if night:
            col = '#4a4f78'
        s += poly([(x, 1000), (x, 1000 - h_), (x + w_, 1000 - h_), (x + w_, 1000)], col, 4); x += w_ + 5
    s += poly([(1900, 1000), (1912, 920), (1876, 860), (1950, 830), (2024, 860), (1988, 920), (2000, 1000)], '#e2b23c' if not night else '#6a6a78', 5)
    # side table + alarm clock + phone
    t = TABLE
    s += poly([(t['x0'], t['top']), (t['x1'], t['top']), (t['x1'] + 30, t['top'] + 40), (t['x0'] + 30, t['top'] + 40)], c['wood'], 5)
    s += poly([(t['x0'] + 30, t['top'] + 40), (t['x1'] + 30, t['top'] + 40), (t['x1'] + 30, t['floor']), (t['x0'] + 30, t['floor'])], c['wood2'], 5)
    s += poly([(t['x0'] + 60, t['top'] + 120), (t['x1'], t['top'] + 120), (t['x1'], t['top'] + 140), (t['x0'] + 60, t['top'] + 140)], c['wood'], 3)
    s += poly([(2075, 1330), (2075, 1240), (2195, 1240), (2195, 1330)], '#d4553f' if not night else '#5a3240', 5)
    s += f'<rect x="2090" y="1258" width="90" height="48" rx="6" fill="#1a1a1a"/>'
    s += f'<text x="2135" y="1296" font-family="DejaVu Sans Mono" font-weight="bold" font-size="38" fill="#ff5a4a" text-anchor="middle">5:47</text>' if night else \
         f'<text x="2135" y="1296" font-family="DejaVu Sans Mono" font-weight="bold" font-size="38" fill="#ff5a4a" text-anchor="middle">4:10</text>'
    # bed: headboard, mattress box in perspective, blanket
    b = BED
    s += poly([(b['x0'] - 20, 1020), (b['x0'] + 40, 990), (b['x0'] + 60, b['top']), (b['x0'] - 20, b['top'])], c['wood'], 5)
    s += poly([(b['x0'], b['top']), (b['x1'], b['top'] - 30), (b['x1'] + 60, b['front'] - 40), (b['x0'] + 40, b['front'])], c['bed'], 5)
    s += poly([(b['x0'] + 40, b['front']), (b['x1'] + 60, b['front'] - 40), (b['x1'] + 60, b['floor'] - 60), (b['x0'] + 40, b['floor'])], c['bed2'], 5)
    s += poly([(b['x0'] + 40, b['floor']), (b['x1'] + 60, b['floor'] - 60), (b['x1'] + 60, b['floor'] - 20), (b['x0'] + 40, b['floor'] + 40)], c['wood2'], 5)
    s += sh(f"M{b['x0'] + 60},{b['top'] - 10} C{b['x0'] + 40},{b['top'] - 90} {b['x0'] + 330},{b['top'] - 110} {b['x0'] + 360},{b['top'] - 40} C{b['x0'] + 380},{b['top'] + 10} {b['x0'] + 90},{b['top'] + 30} {b['x0'] + 60},{b['top'] - 10} Z", c['pillow'], 5)
    s += speck(11, 120, 0, 0, W, BACK, '#000', 0.10 if not night else 0.16) + cracks(5, 6, 450, 80, W, 1300, c['crack'])
    if not night:   # one strong window light shape on the back wall + floor
        s += '<path d="M1240,330 L1900,420 L2300,1490 L1500,1490 Z" fill="#fff1c9" opacity="0.22"/>'
        s += '<path d="M1500,1500 L2300,1500 L2900,2160 L1700,2160 Z" fill="#fff1c9" opacity="0.16"/>'
    else:
        s += '<path d="M660,340 L1200,340 L1800,1500 L900,1500 Z" fill="#b9c8ff" opacity="0.07"/>'
    s += '</svg>'
    return s


def blanket_svg(night, lump=1.0, sat=0.0):
    """blanket over the sleeper (drawn in front of the character). sat=1 -> folded down to the lap."""
    c = ROOM_NIGHT if night else ROOM_DAY
    b = BED
    top = b['top'] - 70 * lump * (1 - sat) + 60 * sat
    pts = [(b['x0'] + 300 - 40 * sat, top + 50), (b['x0'] + 600, top - 10), (b['x1'] - 120, top + 10), (b['x1'] + 70, b['top'] + 10),
           (b['x1'] + 80, b['front'] + 120), (b['x0'] + 300, b['front'] + 150), (b['x0'] + 230, b['top'] + 40)]
    s = poly(pts, c['blanket'], 6)
    for k in range(4):
        x = b['x0'] + 480 + k * 240
        s += taper([(x, top + 30), (x + 30, b['front'] - 20), (x + 10, b['front'] + 120)], 5, c['blanket2'])
    return s


# ------------------------------------------------------------------ Family court
COURT = dict(wall='#9c6b48', panel='#86583a', panel2='#724a30', floor='#c9b98f', floor2='#b8a77c', fline='#9b8a60', bench='#6e4429', bench2='#5a3720',
             top='#8a5634', emblem='#e6c36a', curtain='#8e2a37', curtain2='#6e1f2a')
JUDGE = dict(x0=2050, x1=3450, top=1030, floor=1640)
DOCK = dict(x0=420, x1=1180, top=1360, floor=1840)


def court_svg():
    c = COURT
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="{c["wall"]}"/>'
    for k in range(9):
        x = 60 + k * 430
        s += poly([(x, 380), (x + 360, 380), (x + 360, 1360), (x, 1360)], c['panel'], 4)
        s += poly([(x + 30, 410), (x + 330, 410), (x + 330, 1330), (x + 30, 1330)], c['panel2'], 2)
    # curtains + emblem
    for x0, d in ((1500, 1), (3600, -1)):
        s += poly([(x0, 0), (x0 + 260 * d, 0), (x0 + 200 * d, 700), (x0 + 280 * d, 1360), (x0 + 40 * d, 1360), (x0 + 10 * d, 700)], c['curtain'], 5)
        for k in range(3):
            s += taper([(x0 + (60 + k * 60) * d, 20), (x0 + (40 + k * 60) * d, 700), (x0 + (80 + k * 60) * d, 1340)], 5, c['curtain2'])
    s += f'<circle cx="3050" cy="520" r="230" fill="{c["emblem"]}" stroke="{INK}" stroke-width="8"/>'
    s += f'<circle cx="3050" cy="520" r="185" fill="none" stroke="#a7802f" stroke-width="10"/>'
    # emblem: a phone with a heart on the screen (family group)
    s += poly([(2980, 400), (3120, 400), (3120, 640), (2980, 640)], '#3a3f4c', 6) + poly([(2995, 420), (3105, 420), (3105, 610), (2995, 610)], '#9fd6e8', 0)
    s += '<path d="M3050,560 C3000,520 3015,470 3050,500 C3085,470 3100,520 3050,560 Z" fill="#d6455c" stroke="#2a1e24" stroke-width="5"/>'
    s += f'<text x="3050" y="830" font-family="DejaVu Sans" font-weight="bold" font-size="58" fill="#f3e3b0" stroke="{INK}" stroke-width="3" text-anchor="middle">PARIVAAR ADALAT</text>'
    s += floor_tiles(1360, c['floor'], c['floor2'], c['fline'], vp=(1920, 700))
    s += poly([(0, 1330), (W, 1330), (W, 1362), (0, 1362)], c['panel2'], 4)
    s += speck(21, 100, 0, 0, W, 1360, '#000', 0.12)
    s += '<path d="M1700,0 L2300,0 L3100,1360 L1900,1360 Z" fill="#ffe9b0" opacity="0.10"/>'
    s += '</svg>'
    return s


def judge_bench_svg():
    c = COURT; j = JUDGE
    s = poly([(j['x0'] - 40, j['top']), (j['x1'] + 40, j['top']), (j['x1'] + 60, j['top'] + 60), (j['x0'] - 60, j['top'] + 60)], c['top'], 6)
    s += poly([(j['x0'] - 60, j['top'] + 60), (j['x1'] + 60, j['top'] + 60), (j['x1'] + 60, j['floor']), (j['x0'] - 60, j['floor'])], c['bench'], 6)
    for k in range(4):
        x = j['x0'] + 30 + k * (j['x1'] - j['x0']) / 4
        s += poly([(x, j['top'] + 120), (x + 260, j['top'] + 120), (x + 260, j['floor'] - 60), (x, j['floor'] - 60)], c['bench2'], 3)
    return s


def dock_svg():
    c = COURT; d = DOCK
    s = poly([(d['x0'] - 30, d['top']), (d['x1'] + 30, d['top']), (d['x1'] + 40, d['top'] + 40), (d['x0'] - 40, d['top'] + 40)], c['top'], 6)
    s += poly([(d['x0'] - 40, d['top'] + 40), (d['x1'] + 40, d['top'] + 40), (d['x1'] + 40, d['floor']), (d['x0'] - 40, d['floor'])], c['bench'], 6)
    for k in range(5):
        x = d['x0'] + 20 + k * 150
        s += poly([(x, d['top'] + 80), (x + 40, d['top'] + 80), (x + 40, d['floor'] - 40), (x, d['floor'] - 40)], c['bench2'], 3)
    return s


# ------------------------------------------------------------------ Mamaji's living room
LIV = dict(wall='#d9b65a', motif='#c49a3e', trim='#6f4a2c', floor='#8c6f55', floor2='#7b6049', fline='#5f4836', sofa='#8e3b3b', sofa2='#6f2c2c',
           wood='#6e4a2e', wood2='#563821', tv='#2a2d35')
SOFA = dict(x0=1250, x1=2700, seat=1430, floor=1680)


def living_svg():
    c = LIV
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="{c["wall"]}"/>'
    for i in range(0, 13):          # wallpaper motif (simple diamonds)
        for j in range(0, 7):
            x = 150 + i * 300 + (150 if j % 2 else 0); y = 140 + j * 200
            s += f'<path d="M{x},{y - 40} L{x + 30},{y} L{x},{y + 40} L{x - 30},{y} Z" fill="{c["motif"]}" opacity="0.7"/>'
    s += floor_tiles(1500, c['floor'], c['floor2'], c['fline'])
    s += poly([(0, 1460), (W, 1460), (W, 1500), (0, 1500)], c['trim'], 5)
    # framed photos + wall clock
    for k, (x, y, w_, h_) in enumerate([(700, 420, 300, 380), (1100, 480, 240, 300), (2950, 400, 360, 260)]):
        s += poly([(x, y), (x + w_, y), (x + w_, y + h_), (x, y + h_)], c['wood'], 6)
        s += f'<rect x="{x + 22}" y="{y + 22}" width="{w_ - 44}" height="{h_ - 44}" fill="#e9dfc6"/>'
        s += f'<circle cx="{x + w_ / 2}" cy="{y + h_ * 0.42}" r="{min(w_, h_) * 0.16}" fill="#b98b62"/>' + f'<path d="M{x + w_ * 0.25},{y + h_ - 22} Q{x + w_ / 2},{y + h_ * 0.55} {x + w_ * 0.75},{y + h_ - 22} Z" fill="#7c8fb0"/>'
    s += f'<circle cx="2050" cy="480" r="120" fill="#f3ead2" stroke="{INK}" stroke-width="8"/>' + taper([(2050, 480), (2050, 400)], 10) + taper([(2050, 480), (2110, 500)], 10)
    # TV cabinet (right)
    s += poly([(2950, 1100), (3600, 1100), (3600, 1560), (2950, 1560)], c['wood'], 6)
    s += poly([(3010, 800), (3540, 800), (3540, 1090), (3010, 1090)], c['tv'], 6)
    s += f'<rect x="3035" y="822" width="480" height="245" fill="#3d4a5c"/>'
    # sofa
    so = SOFA
    s += poly([(so['x0'], 1080), (so['x1'], 1080), (so['x1'] + 20, so['seat']), (so['x0'] - 20, so['seat'])], c['sofa'], 6)
    s += poly([(so['x0'] - 120, 1250), (so['x0'] + 40, 1230), (so['x0'] + 40, so['floor']), (so['x0'] - 120, so['floor'])], c['sofa2'], 6)
    s += poly([(so['x1'] - 40, 1230), (so['x1'] + 120, 1250), (so['x1'] + 120, so['floor']), (so['x1'] - 40, so['floor'])], c['sofa2'], 6)
    s += sofa_front_svg()
    s += speck(31, 90, 0, 0, W, 1460, '#000', 0.10) + cracks(8, 4, 0, 100, W, 1300, '#a5843c')
    s += '<path d="M200,0 L900,0 L1900,1500 L700,1500 Z" fill="#fff3d0" opacity="0.13"/>'
    s += '</svg>'
    return s


def sofa_front_svg():
    c = LIV; so = SOFA
    return poly([(so['x0'] + 30, so['seat']), (so['x1'] - 30, so['seat']), (so['x1'] - 30, so['floor']), (so['x0'] + 30, so['floor'])], c['sofa'], 6) + \
        taper([(so['x0'] + 60, so['seat'] + 40), (so['x1'] - 60, so['seat'] + 40)], 5, c['sofa2'])


# ------------------------------------------------------------------ rendering helpers
def texture(img, x0, y0, sx, wall_y=1500):
    h, w = img.shape[:2]
    X = x0 + np.arange(w)[None, :] * sx; Y = y0 + np.arange(h)[:, None] * sx
    st = (np.sin(X / 233.0 + np.sin(Y / 171.0) * 1.7) * np.sin(Y / 197.0 + np.cos(X / 311.0) * 1.3) + 0.6 * np.sin(X / 91.0 + Y / 133.0) * np.sin(Y / 77.0 - X / 159.0)) / 1.6
    m = 1.0 - 0.05 * np.clip(st, 0, 1) - 0.02 * np.clip(-st, 0, 1)
    xi = np.arange(w)[None, :].astype(np.int64); yi = np.arange(h)[:, None].astype(np.int64)
    grain = (((xi * 73856093) ^ (yi * 19349663)) & 0xFFFF) / 65535.0 - 0.5
    return np.clip(img * (m + grain * 0.035)[..., None], 0, 255)


def render_plate(svg_text, cam, ow, oh):
    x0, y0, cw = cam; ch = cw * oh / ow
    svg = svg_text.replace(f'viewBox="0 0 {W} {H}"', f'viewBox="{f(x0)} {f(y0)} {f(cw)} {f(ch)}"').replace(f'width="{W}" height="{H}"', f'width="{ow}" height="{oh}"', 1)
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGB')
    a = texture(np.asarray(im).astype(np.float32), x0, y0, cw / ow)
    return Image.fromarray(a.astype(np.uint8))


# ------------------------------------------------------------------ 'family jail' gag set: a phone-shaped cell + corridor to an EXIT door
JAIL = dict(wall='#6f7486', wall2='#5f6476', brick='#585c6d', floor='#4a4d5a', floor2='#41444f', fline='#363844', phone='#1d1f27', header='#2f7f7c',
            bar='#9aa0ad', bar2='#6c7280', door='#7a4e32', door2='#5e3a24', exitc='#2fb35a')
CELL = dict(x0=260, x1=1420, top=260, bot=1760)
EXIT = dict(x0=2980, x1=3460, top=820, bot=1760)


def jail_svg():
    c = JAIL
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="{c["wall"]}"/>'
    for j in range(0, 12):
        y = 40 + j * 130
        off = 0 if j % 2 else 110
        for i in range(-1, 18):
            x = off + i * 230
            s += f'<rect x="{x + 6}" y="{y + 6}" width="214" height="114" rx="10" fill="{c["brick"]}" opacity="0.55"/>'
    s += floor_tiles(1760, c['floor'], c['floor2'], c['fline'], vp=(1920, 700))
    s += poly([(0, 1730), (W, 1730), (W, 1762), (0, 1762)], '#2f313b', 4)
    # inside of the cell (dark), the phone body is drawn as foreground (bars + frame)
    ce = CELL
    s += f'<rect x="{ce["x0"]}" y="{ce["top"]}" width="{ce["x1"] - ce["x0"]}" height="{ce["bot"] - ce["top"]}" rx="90" fill="#2a2c36"/>'
    s += f'<rect x="{ce["x0"] + 60}" y="{ce["top"] + 220}" width="{ce["x1"] - ce["x0"] - 120}" height="{ce["bot"] - ce["top"] - 260}" fill="#3a3d4a"/>'
    # exit door with a green EXIT sign and a siren lamp
    e = EXIT
    s += poly([(e['x0'] - 40, e['top'] - 40), (e['x1'] + 40, e['top'] - 40), (e['x1'] + 40, e['bot']), (e['x0'] - 40, e['bot'])], c['door2'], 6)
    s += poly([(e['x0'], e['top']), (e['x1'], e['top']), (e['x1'], e['bot']), (e['x0'], e['bot'])], c['door'], 6)
    s += f'<circle cx="{e["x1"] - 70}" cy="{(e["top"] + e["bot"]) / 2}" r="22" fill="#e3b23c" stroke="{INK}" stroke-width="5"/>'
    s += poly([(e['x0'] + 40, e['top'] - 230), (e['x1'] - 40, e['top'] - 230), (e['x1'] - 40, e['top'] - 90), (e['x0'] + 40, e['top'] - 90)], c['exitc'], 6)
    s += f'<text x="{(e["x0"] + e["x1"]) / 2}" y="{e["top"] - 128}" font-family="DejaVu Sans" font-weight="bold" font-size="92" fill="#ffffff" text-anchor="middle">EXIT</text>'
    s += speck(41, 120, 0, 0, W, 1730, '#000', 0.12) + cracks(12, 8, 0, 60, W, 1650, '#4d5160')
    s += '<path d="M1700,0 L2500,0 L3000,1760 L1500,1760 Z" fill="#fff6d8" opacity="0.08"/>'
    s += '</svg>'
    return s


def cell_front_svg(bent=False):
    """the phone-shaped cell front: phone frame + chat header + bars (one bar bent open = the escape gap)."""
    c = JAIL; ce = CELL
    x0, x1, t, b = ce['x0'], ce['x1'], ce['top'], ce['bot']
    R = 110
    X0, X1, T0, B0 = x0 - 70, x1 + 70, t - 70, b + 30
    outer = f'M{X0 + R},{T0} H{X1 - R} A{R},{R} 0 0 1 {X1},{T0 + R} V{B0 - R} A{R},{R} 0 0 1 {X1 - R},{B0} H{X0 + R} A{R},{R} 0 0 1 {X0},{B0 - R} V{T0 + R} A{R},{R} 0 0 1 {X0 + R},{T0} Z'
    s = (f'<path d="{outer} M{x0 + 40},{t + 210} V{b - 30} H{x1 - 40} V{t + 210} Z" '
         f'fill="{c["phone"]}" fill-rule="evenodd" stroke="{INK}" stroke-width="8"/>')
    s += f'<rect x="{x0 + 40}" y="{t + 20}" width="{x1 - x0 - 80}" height="170" rx="20" fill="{c["header"]}" stroke="{INK}" stroke-width="6"/>'
    s += f'<circle cx="{x0 + 130}" cy="{t + 105}" r="48" fill="#e7a24a" stroke="{INK}" stroke-width="5"/>'
    s += f'<text x="{x0 + 205}" y="{t + 100}" font-family="DejaVu Sans" font-weight="bold" font-size="62" fill="#ffffff">Sharma Parivaar</text>'
    s += f'<text x="{x0 + 205}" y="{t + 160}" font-family="DejaVu Sans" font-size="40" fill="#cfe9e6">48 members</text>'
    n = 7
    for k in range(n):
        x = x0 + 90 + k * (x1 - x0 - 180) / (n - 1)
        if bent and k == n - 1:
            s += f'<path d="M{f(x)},{t + 210} C{f(x + 140)},{t + 700} {f(x + 140)},{b - 500} {f(x)},{b - 30}" fill="none" stroke="{INK}" stroke-width="46" stroke-linecap="round"/>'
            s += f'<path d="M{f(x)},{t + 210} C{f(x + 140)},{t + 700} {f(x + 140)},{b - 500} {f(x)},{b - 30}" fill="none" stroke="{c["bar"]}" stroke-width="30" stroke-linecap="round"/>'
            continue
        s += f'<rect x="{f(x - 22)}" y="{t + 200}" width="44" height="{b - t - 220}" rx="20" fill="{c["bar"]}" stroke="{INK}" stroke-width="7"/>'
        s += f'<rect x="{f(x - 6)}" y="{t + 220}" width="10" height="{b - t - 260}" fill="#c3c8d2" opacity="0.7"/>'
    s += f'<rect x="{x0 + 40}" y="{t + (b - t) * 0.74 - 20}" width="{x1 - x0 - 80}" height="40" fill="{c["bar2"]}" stroke="{INK}" stroke-width="6"/>'
    return s
