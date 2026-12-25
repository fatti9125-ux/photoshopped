"""Original Cartoonz-style characters as layered vector (SVG) drawings.

Every character is built from separate parts -- head outline, ear, hair back/front, eye whites, pupils, lids,
brows L/R, nose, mouth (12 replacement visemes with teeth/tongue inside), torso/costume, arms (upper/fore),
hands (replacement poses) -- so a frame is a *state* (pose + face) and the SVG is assembled from it.
Drawn facing screen-right in 3/4; facing left is a mirror of the whole character.
Units: head height h (world px).  Line: dark violet-brown ink, contour heavier than interior lines.
"""
import math

INK = '#261a22'
CAV = '#3b0d1a'          # mouth cavity
TEETH = '#fbf6ea'
TONGUE = '#e0607a'
WHITE = '#fbfaf3'


def f(v):
    return f'{v:.2f}'


def cr_path(pts, closed=True, k=1.0):
    """Catmull-Rom spline through points -> cubic bezier SVG path."""
    n = len(pts)
    if n < 3:
        return 'M' + ' L'.join(f'{f(x)},{f(y)}' for x, y in pts)
    P = pts if closed else [pts[0]] + pts + [pts[-1]]
    m = len(P)
    rng = range(m) if closed else range(1, m - 2)
    d = f'M{f(P[0][0] if closed else P[1][0])},{f(P[0][1] if closed else P[1][1])}'
    for i in rng:
        p0, p1, p2, p3 = P[(i - 1) % m], P[i % m], P[(i + 1) % m], P[(i + 2) % m]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6 * k, p1[1] + (p2[1] - p0[1]) / 6 * k)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6 * k, p2[1] - (p3[1] - p1[1]) / 6 * k)
        d += f' C{f(c1[0])},{f(c1[1])} {f(c2[0])},{f(c2[1])} {f(p2[0])},{f(p2[1])}'
    return d + (' Z' if closed else '')


def sc(pts, h, ox=0.0, oy=0.0):
    return [(ox + x * h, oy + y * h) for x, y in pts]


def shape(d, fill, lw=0.0, ink=INK, extra=''):
    s = f'stroke="{ink}" stroke-width="{f(lw)}" stroke-linejoin="round" stroke-linecap="round"' if lw else 'stroke="none"'
    return f'<path d="{d}" fill="{fill}" {s} {extra}/>'


def line(d, lw, ink=INK, extra=''):
    return f'<path d="{d}" fill="none" stroke="{ink}" stroke-width="{f(lw)}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'


def rot(p, a, c=(0, 0)):
    ca, sa = math.cos(a), math.sin(a)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)


# ------------------------------------------------------------------ mouths
VISEME = {   # w, h(open), smile, round, teeth_top, teeth_bot, tongue, asym
    'rest':   (0.70, 0.00, 0.10, 0, 0, 0, 0, 0.0),
    'mbp':    (0.62, 0.00, 0.00, 0, 0, 0, 0, 0.0),
    'small':  (0.50, 0.24, 0.05, 0.3, 0, 0, 0.0, 0.0),
    'e':      (0.95, 0.30, 0.25, 0, 0.55, 0.30, 0, 0.0),
    'a':      (0.86, 0.80, 0.10, 0.2, 0.22, 0, 0.45, 0.0),
    'o':      (0.46, 0.58, 0.00, 1.0, 0.0, 0, 0.30, 0.0),
    'u':      (0.32, 0.34, 0.00, 1.0, 0, 0, 0, 0.0),
    'fv':     (0.78, 0.22, 0.10, 0, 0.75, 0, 0, 0.0),
    'clench': (1.00, 0.42, 0.05, 0, 0.50, 0.50, 0, 0.0),
    'smile':  (1.00, 0.32, 0.55, 0, 0.62, 0, 0, 0.25),
    'laugh':  (1.10, 0.95, 0.55, 0.1, 0.26, 0.10, 0.45, 0.10),
    'scream': (1.00, 1.45, -0.05, 0.4, 0.16, 0.10, 0.40, 0.0),
    'frown':  (0.62, 0.00, -0.35, 0, 0, 0, 0, 0.0),
    'smirk':  (0.70, 0.00, 0.30, 0, 0, 0, 0, 0.6),
}


def mouth_svg(name, cx, cy, u, lw, uid):
    """u = mouth unit (px). Returns svg for one replacement mouth drawing."""
    w, oh, sm, rd, tt, tb, tg, asy = VISEME[name]
    hw = w * u / 2
    lc = (cx - hw, cy - sm * u * 0.35 * (1 - asy))
    rc = (cx + hw, cy - sm * u * 0.35 * (1 + asy))
    if oh <= 0.01:
        mid = (cx + 0.05 * u, cy + sm * u * 0.12)
        d = f'M{f(lc[0])},{f(lc[1])} Q{f(mid[0])},{f(mid[1] + sm * u * 0.25)} {f(rc[0])},{f(rc[1])}'
        out = line(d, lw * (1.25 if name == 'mbp' else 1.0))
        if name == 'mbp':       # pressed lips: little lower-lip curve
            out += line(f'M{f(cx - hw * 0.45)},{f(cy + u * 0.14)} Q{f(cx)},{f(cy + u * 0.24)} {f(cx + hw * 0.45)},{f(cy + u * 0.14)}', lw * 0.55)
        else:
            out += line(f'M{f(lc[0] - u*0.04)},{f(lc[1] - u*0.05)} L{f(lc[0] + u*0.03)},{f(lc[1] + u*0.04)}', lw * 0.6)
        return out
    H = oh * u
    if rd > 0.5:            # round O / U
        rx, ry = hw, H / 2
        d = (f'M{f(cx - rx)},{f(cy)} C{f(cx - rx)},{f(cy - ry * 1.1)} {f(cx + rx)},{f(cy - ry * 1.1)} {f(cx + rx)},{f(cy)} '
             f'C{f(cx + rx)},{f(cy + ry * 1.25)} {f(cx - rx)},{f(cy + ry * 1.25)} {f(cx - rx)},{f(cy)} Z')
        top_y = cy - ry
    else:
        topk = 0.10 + 0.25 * rd
        d = (f'M{f(lc[0])},{f(lc[1])} C{f(lc[0] + hw * 0.5)},{f(cy - H * topk - sm * u * 0.1)} {f(rc[0] - hw * 0.5)},{f(cy - H * topk - sm * u * 0.1)} {f(rc[0])},{f(rc[1])} '
             f'C{f(rc[0] - hw * 0.15)},{f(cy + H * 0.95)} {f(lc[0] + hw * 0.15)},{f(cy + H * 0.95)} {f(lc[0])},{f(lc[1])} Z')
        top_y = cy - H * topk * 0.8
    cid = f'mc{uid}'
    s = f'<clipPath id="{cid}"><path d="{d}"/></clipPath>'
    s += shape(d, CAV)
    g = ''
    if tg:
        g += f'<ellipse cx="{f(cx + hw * 0.12)}" cy="{f(cy + H * 0.62)}" rx="{f(hw * 0.62)}" ry="{f(H * tg)}" fill="{TONGUE}"/>'
    if tt:
        th = H * tt
        g += f'<rect x="{f(cx - hw * 1.2)}" y="{f(top_y - H)}" width="{f(hw * 2.4)}" height="{f(H + th)}" fill="{TEETH}"/>'
        nseg = 4 if w > 0.7 else 3
        for i in range(1, nseg):
            xx = cx - hw + 2 * hw * i / nseg
            g += line(f'M{f(xx)},{f(top_y + th * 0.15)} L{f(xx)},{f(top_y + th)}', lw * 0.35)
        g += line(f'M{f(cx - hw)},{f(top_y + th)} Q{f(cx)},{f(top_y + th * 1.25)} {f(cx + hw)},{f(top_y + th)}', lw * 0.4)
    if tb:
        bh = H * tb; by = cy + H * 0.70
        g += f'<path d="M{f(cx - hw)},{f(by + H)} L{f(cx - hw)},{f(by - bh * 0.6)} Q{f(cx)},{f(by - bh * 1.1)} {f(cx + hw)},{f(by - bh * 0.6)} L{f(cx + hw)},{f(by + H)} Z" fill="{TEETH}"/>'
        for i in range(1, 4):
            xx = cx - hw + 2 * hw * i / 4
            g += line(f'M{f(xx)},{f(by - bh * 0.85)} L{f(xx)},{f(by)}', lw * 0.35)
    s += f'<g clip-path="url(#{cid})">{g}</g>'
    s += shape(d, 'none', lw)
    return s


# ------------------------------------------------------------------ hands (replacement drawings, local coords, wrist at 0,0 pointing +x)
def hand_svg(kind, wx, wy, ang, s, skin, lw, mirror=False):
    """s = hand length px. ang = direction of the forearm (radians)."""
    if kind == 'point':
        pts = [(0, -0.22), (0.30, -0.30), (0.45, -0.22), (1.05, -0.16), (1.08, -0.04), (0.50, -0.02), (0.55, 0.18), (0.30, 0.30), (0.05, 0.22)]
        det = [((0.42, -0.02), (0.52, 0.10))]
    elif kind == 'fist':
        pts = [(0, -0.24), (0.38, -0.32), (0.62, -0.20), (0.66, 0.12), (0.45, 0.30), (0.10, 0.26)]
        det = [((0.42, -0.24), (0.42, 0.02)), ((0.55, -0.18), (0.58, 0.05))]
    elif kind == 'palm':     # palm up / open, fingers spread a bit
        pts = [(0, -0.20), (0.32, -0.28), (0.62, -0.44), (0.72, -0.40), (0.58, -0.22), (0.92, -0.26), (0.96, -0.14), (0.66, -0.06),
               (0.94, 0.02), (0.92, 0.14), (0.60, 0.10), (0.82, 0.24), (0.74, 0.32), (0.42, 0.26), (0.06, 0.24)]
        det = []
    elif kind == 'flat':     # resting on a surface
        pts = [(0, -0.18), (0.40, -0.24), (0.95, -0.20), (1.02, -0.06), (0.98, 0.10), (0.40, 0.14), (0.05, 0.18)]
        det = [((0.62, -0.18), (0.70, 0.08)), ((0.80, -0.18), (0.86, 0.08))]
    elif kind == 'grip':     # holding (fingers around an object)
        pts = [(0, -0.22), (0.40, -0.30), (0.70, -0.18), (0.74, 0.18), (0.48, 0.30), (0.10, 0.26)]
        det = [((0.50, -0.10), (0.70, -0.06)), ((0.50, 0.06), (0.70, 0.10))]
    else:                    # 'open' relaxed mitten + thumb
        pts = [(0, -0.22), (0.35, -0.30), (0.40, -0.48), (0.55, -0.46), (0.58, -0.26), (0.95, -0.22), (1.0, 0.02), (0.92, 0.22), (0.45, 0.30), (0.05, 0.24)]
        det = [((0.62, -0.05), (0.92, -0.05)), ((0.60, 0.10), (0.88, 0.12))]
    my = -1 if mirror else 1
    P = [rot((wx + x * s, wy + y * s * my), ang, (wx, wy)) for x, y in pts]
    out = shape(cr_path(P, k=0.8), skin, lw)
    for a, b in det:
        A = rot((wx + a[0] * s, wy + a[1] * s * my), ang, (wx, wy)); B = rot((wx + b[0] * s, wy + b[1] * s * my), ang, (wx, wy))
        out += line(f'M{f(A[0])},{f(A[1])} L{f(B[0])},{f(B[1])}', lw * 0.45)
    return out


def limb(pts, width, fill, lw, ink=INK, widths=None):
    """fleshy limb: round-capped strokes, all ink rims first then all fills (no seam at the joints).
    widths = per-segment widths (taper)."""
    segs = list(zip(pts[:-1], pts[1:]))
    widths = widths or [width] * len(segs)
    fills = fill if isinstance(fill, (list, tuple)) else [fill] * len(segs)
    out = ''
    for (a, b), w in zip(segs, widths):
        out += line(f'M{f(a[0])},{f(a[1])} L{f(b[0])},{f(b[1])}', w + 2 * lw, ink)
    for (a, b), w, fc in zip(segs, widths, fills):
        out += line(f'M{f(a[0])},{f(a[1])} L{f(b[0])},{f(b[1])}', w, fc)
    return out


# ------------------------------------------------------------------ eyes
def eye_svg(cx, cy, rx, ry, st, gaze, skin, lw, uid, tilt=0.0, far=False, lidc=None):
    """st: open|half|closed|squint|wide|angry|sad|happy ; gaze=(gx,gy) in -1..1"""
    lidc = lidc or skin
    if st == 'wide':
        rx, ry = rx * 1.12, ry * 1.12
    if st == 'closed' or st == 'happy':
        k = -1 if st == 'happy' else 1
        return line(f'M{f(cx - rx * 0.95)},{f(cy)} Q{f(cx)},{f(cy + k * ry * 0.45)} {f(cx + rx * 0.95)},{f(cy)}', lw * 1.1) + \
            line(f'M{f(cx - rx*0.95)},{f(cy)} L{f(cx - rx*1.15)},{f(cy - ry*0.10)}', lw * 0.7)
    d = (f'M{f(cx - rx)},{f(cy)} C{f(cx - rx)},{f(cy - ry * 1.36)} {f(cx + rx)},{f(cy - ry * 1.30)} {f(cx + rx)},{f(cy)} '
         f'C{f(cx + rx)},{f(cy + ry * 1.32)} {f(cx - rx)},{f(cy + ry * 1.36)} {f(cx - rx)},{f(cy)} Z')
    cid = f'ec{uid}'
    s = f'<clipPath id="{cid}"><path d="{d}"/></clipPath>' + shape(d, WHITE)
    pr = rx * (0.10 if st == 'wide' else 0.13)
    gx = max(-1, min(1, gaze[0])); gy = max(-1, min(1, gaze[1]))
    px = cx + gx * (rx - pr * 3.2); py = cy + gy * (ry - pr * 3.5) + ry * 0.05
    g = f'<ellipse cx="{f(px)}" cy="{f(py)}" rx="{f(pr)}" ry="{f(pr * 1.15)}" fill="{INK}"/>'
    if st in ('half', 'squint', 'angry', 'sad'):
        top = {'half': cy - ry * 0.05, 'squint': cy - ry * 0.25, 'angry': cy - ry * 0.25, 'sad': cy - ry * 0.35}[st]
        if st == 'angry':
            ld = f'M{f(cx - rx*1.3)},{f(top - ry*0.55)} L{f(cx + rx*1.3)},{f(top + ry*0.35)} L{f(cx + rx*1.3)},{f(cy - ry*2)} L{f(cx - rx*1.3)},{f(cy - ry*2)} Z'
            ll = f'M{f(cx - rx*1.05)},{f(top - ry*0.42)} L{f(cx + rx*1.05)},{f(top + ry*0.28)}'
        elif st == 'sad':
            ld = f'M{f(cx - rx*1.3)},{f(top + ry*0.35)} L{f(cx + rx*1.3)},{f(top - ry*0.45)} L{f(cx + rx*1.3)},{f(cy - ry*2)} L{f(cx - rx*1.3)},{f(cy - ry*2)} Z'
            ll = f'M{f(cx - rx*1.05)},{f(top + ry*0.27)} L{f(cx + rx*1.05)},{f(top - ry*0.36)}'
        else:
            ld = f'M{f(cx - rx*1.3)},{f(top)} Q{f(cx)},{f(top + ry*0.18)} {f(cx + rx*1.3)},{f(top)} L{f(cx + rx*1.3)},{f(cy - ry*2)} L{f(cx - rx*1.3)},{f(cy - ry*2)} Z'
            ll = f'M{f(cx - rx*1.02)},{f(top + ry*0.02)} Q{f(cx)},{f(top + ry*0.18)} {f(cx + rx*1.02)},{f(top + ry*0.02)}'
        g += shape(ld, lidc)
        g += line(ll, lw * 0.9)
        if st == 'squint':
            bot = cy + ry * 0.45
            g += shape(f'M{f(cx - rx*1.3)},{f(bot)} Q{f(cx)},{f(bot - ry*0.15)} {f(cx + rx*1.3)},{f(bot)} L{f(cx + rx*1.3)},{f(cy + ry*2)} L{f(cx - rx*1.3)},{f(cy + ry*2)} Z', lidc)
            g += line(f'M{f(cx - rx)},{f(bot)} Q{f(cx)},{f(bot - ry*0.15)} {f(cx + rx)},{f(bot)}', lw * 0.6)
    s += f'<g clip-path="url(#{cid})">{g}</g>' + shape(d, 'none', lw)
    return s


# ------------------------------------------------------------------ character specs
class Spec:
    def __init__(self, **k):
        self.__dict__.update(k)


CAST = {
    # Rajesh (eldest): wide bean head, ochre skin, balding crown with side patches, bushy moustache, stubble; green knit sweater
    'rajesh': Spec(
        name='Rajesh', h=400, skin='#e8b664', skin_d='#cf9748', lid='#e0aa58',
        head=[(-0.50, -0.06), (-0.44, -0.38), (-0.16, -0.54), (0.20, -0.54), (0.42, -0.38), (0.50, -0.06), (0.50, 0.26), (0.34, 0.48), (0.02, 0.56), (-0.30, 0.50), (-0.48, 0.28)],
        eyes=[(0.08, -0.17, 0.175, 0.20), (0.37, -0.18, 0.155, 0.19)],
        nose=[(0.40, -0.02), (0.58, -0.02), (0.68, 0.08), (0.62, 0.20), (0.46, 0.20), (0.40, 0.12)], mouth=(0.26, 0.34), mu=0.24,
        ear=(-0.46, 0.02), hair='bald', hair_c='#2b2024', stache='bushy', stubble=True,
        body='man', shirt='#5b8f52', shirt_d='#467340', collar='#e9dcc0', collar2='#bba67f', sleeve='#5b8f52',
        shoulder=1.25, belly=1.20),
    # Deepak: round pink blob head with jowls, short wavy hair cap + front tuft, thin moustache; shivering in white vest + towel
    'deepak': Spec(
        name='Deepak', h=400, skin='#f0aaa6', skin_d='#d88c8c', lid='#e89c9a',
        head=[(-0.46, -0.10), (-0.38, -0.40), (-0.10, -0.54), (0.20, -0.52), (0.40, -0.36), (0.46, -0.06), (0.52, 0.26), (0.38, 0.50), (0.04, 0.58), (-0.32, 0.52), (-0.50, 0.26)],
        eyes=[(0.06, -0.16, 0.18, 0.21), (0.36, -0.17, 0.16, 0.20)],
        nose=[(0.36, 0.00), (0.52, -0.02), (0.60, 0.08), (0.54, 0.18), (0.40, 0.17)], mouth=(0.24, 0.36), mu=0.24,
        ear=(-0.44, 0.04), hair='wavy', hair_c='#2a1d22', stache='thin',
        body='vest', shirt='#f4f1e8', shirt_d='#d3cdbd', collar='#f4f1e8', collar2='#d3cdbd', sleeve=None, towel='#d9534f', towel2='#f6d46b',
        shoulder=1.25, belly=1.25),
    # Mohan: tall forward-leaning bean head, peach skin, long hooked nose, flat side-parted hair; wearing the BLUE sweater (too tight)
    'mohan': Spec(
        name='Mohan', h=420, skin='#f3c49c', skin_d='#dba57c', lid='#eab68e',
        head=[(-0.38, -0.16), (-0.30, -0.46), (-0.04, -0.60), (0.24, -0.56), (0.38, -0.36), (0.40, -0.02), (0.40, 0.30), (0.26, 0.54), (-0.02, 0.60), (-0.28, 0.50), (-0.38, 0.20)],
        eyes=[(0.04, -0.20, 0.16, 0.20), (0.30, -0.21, 0.14, 0.19)],
        nose=[(0.32, -0.08), (0.48, -0.04), (0.68, 0.14), (0.62, 0.22), (0.42, 0.20), (0.34, 0.12)], mouth=(0.18, 0.38), mu=0.22,
        ear=(-0.34, 0.02), hair='part', hair_c='#2e2124', stache=None,
        body='man', shirt='#3471c2', shirt_d='#275a9c', collar='#3471c2', collar2='#275a9c', sleeve='#3471c2', tight=True,
        shoulder=1.15, belly=1.22),
    # Kiran: round face, tan skin, hair pulled back flat with a bun, bindi; wine sari, mustard blouse
    'kiran': Spec(
        name='Kiran', h=360, skin='#e6a777', skin_d='#cb8a5c', lid='#dc9a6a',
        head=[(-0.46, -0.08), (-0.40, -0.40), (-0.12, -0.54), (0.18, -0.52), (0.40, -0.36), (0.46, -0.04), (0.46, 0.24), (0.32, 0.46), (0.06, 0.56), (-0.26, 0.50), (-0.44, 0.26)],
        eyes=[(0.06, -0.15, 0.17, 0.20), (0.35, -0.16, 0.15, 0.19)],
        nose=[(0.38, 0.00), (0.50, -0.01), (0.56, 0.08), (0.50, 0.16), (0.40, 0.15)], mouth=(0.24, 0.34), mu=0.22,
        ear=(-0.42, 0.04), hair='bun', hair_c='#221a1e', stache=None, bindi=True,
        body='sari', shirt='#8c2a43', shirt_d='#6c1e33', border='#e2a92b', blouse='#e2a92b', blouse_d='#bf8a1d',
        shoulder=1.20, hips=1.70),
    # Meena: broad pear face (wide jaw), brown skin, centre-parted hair into a side braid, grey shawl; teal sari, purple blouse
    'meena': Spec(
        name='Meena', h=360, skin='#c08058', skin_d='#a36843', lid='#b4754e',
        head=[(-0.44, -0.12), (-0.36, -0.42), (-0.08, -0.54), (0.20, -0.50), (0.40, -0.32), (0.48, 0.00), (0.54, 0.28), (0.38, 0.50), (0.04, 0.58), (-0.32, 0.52), (-0.50, 0.26)],
        eyes=[(0.08, -0.14, 0.175, 0.20), (0.38, -0.15, 0.155, 0.19)],
        nose=[(0.40, 0.02), (0.54, 0.00), (0.62, 0.10), (0.56, 0.19), (0.42, 0.18)], mouth=(0.26, 0.36), mu=0.24,
        ear=(-0.44, 0.04), hair='braid', hair_c='#1d1719', stache=None, bindi=True,
        body='sari', shirt='#2b8c86', shirt_d='#1f6c67', border='#f0d36a', blouse='#7b5ea7', blouse_d='#5d4682', shawl='#8f8e98', shawl_d='#727179',
        shoulder=1.30, hips=1.90),
    # Rani (youngest): small round light-pink face, short bob with a clip; mustard sari, maroon blouse
    'rani': Spec(
        name='Rani', h=330, skin='#f6c6b8', skin_d='#e0a596', lid='#eeb6a8',
        head=[(-0.44, -0.12), (-0.38, -0.42), (-0.10, -0.54), (0.20, -0.52), (0.40, -0.36), (0.46, -0.06), (0.44, 0.22), (0.30, 0.44), (0.04, 0.54), (-0.26, 0.48), (-0.44, 0.24)],
        eyes=[(0.06, -0.15, 0.18, 0.21), (0.36, -0.16, 0.16, 0.20)],
        nose=[(0.40, 0.00), (0.50, 0.00), (0.54, 0.08), (0.48, 0.14), (0.40, 0.13)], mouth=(0.24, 0.32), mu=0.21,
        ear=(-0.42, 0.04), hair='bob', hair_c='#2c1d1f', stache=None, bindi=True,
        body='sari', shirt='#e0a632', shirt_d='#bd861d', border='#8c2333', blouse='#8c2333', blouse_d='#6b1a27',
        shoulder=1.10, hips=1.50),
    # ---- host-format cast (kids are the big-head caricature level) ----
    # Golu (host): round chubby head, orange-tan skin, black hair with three spikes, gap-tooth grin; teal tee with a yellow pocket
    'golu': Spec(
        name='Golu', h=520, skin='#f0a76c', skin_d='#d88b52', lid='#e89a5e',
        head=[(-0.48, -0.06), (-0.42, -0.38), (-0.14, -0.54), (0.20, -0.52), (0.42, -0.36), (0.48, -0.04), (0.48, 0.24), (0.32, 0.46), (0.02, 0.54), (-0.30, 0.48), (-0.48, 0.24)],
        eyes=[(0.08, -0.16, 0.175, 0.135), (0.38, -0.17, 0.155, 0.125)], nose_style='none',
        nose=None, mouth=(0.22, 0.24), mu=0.30, split=-0.10,
        ear=(-0.44, 0.04), hair='spikes', hair_c='#1f1a1e', stache=None,
        body='kid', shirt='#2f9c94', shirt_d='#23786f', pocket='#f2c33c', shoulder=0.95),
    # Pappu (hostel kid): long pear head, pale pink skin, tiny side-parted hair, big ears; striped pyjama shirt
    'pappu': Spec(
        name='Pappu', h=440, skin='#f6c0b0', skin_d='#e09e8d', lid='#eeb0a0',
        head=[(-0.40, -0.14), (-0.34, -0.44), (-0.08, -0.58), (0.20, -0.54), (0.38, -0.36), (0.42, -0.04), (0.48, 0.26), (0.34, 0.50), (0.02, 0.58), (-0.30, 0.50), (-0.44, 0.24)],
        eyes=[(0.06, -0.20, 0.16, 0.12), (0.34, -0.21, 0.14, 0.11)], nose_style='line', nose_len=0.20,
        nose=None, mouth=(0.20, 0.27), mu=0.23, split=-0.12,
        ear=(-0.40, 0.04), hair='tuft', hair_c='#2b1f22', stache=None,
        body='kid', shirt='#e9eef5', shirt_d='#c9d1dd', stripes='#6a86c4', shoulder=0.92),
    # Warden: big bald brown head, thick handlebar moustache, white vest
    'warden': Spec(
        name='Warden', h=430, skin='#b9784e', skin_d='#9a5f3a', lid='#ad6d45',
        head=[(-0.50, -0.04), (-0.44, -0.38), (-0.14, -0.54), (0.20, -0.54), (0.44, -0.36), (0.52, -0.02), (0.54, 0.28), (0.36, 0.52), (0.02, 0.60), (-0.32, 0.52), (-0.50, 0.28)],
        eyes=[(0.10, -0.20, 0.13, 0.10), (0.34, -0.21, 0.12, 0.095)], nose_style='long', nose_len=0.30,
        nose=None, mouth=(0.24, 0.32), mu=0.26, split=-0.10,
        ear=(-0.46, 0.04), hair='bald', hair_c='#1c1517', stache='bushy', stubble=True,
        body='vest', shirt='#f4f1e8', shirt_d='#d3cdbd', collar='#f4f1e8', collar2='#d3cdbd', sleeve=None, towel=None, towel2=None,
        shoulder=1.35, belly=1.30),
}


DEFAULT_FACE = dict(eyes='open', gaze=(0.3, 0.0), brows=(0.0, 0.0, 0.0), mouth='rest', blush=False, sweat=False)
# brows = (raise, inner_tilt, asym): raise>0 up; inner_tilt>0 = inner ends DOWN (angry), <0 inner up (worried); asym raises far brow


def hair_back(c, h, hx, hy):
    s = c.hair; lw = h * 0.013
    if s == 'bun':
        return shape(cr_path(sc([(-0.62, -0.30), (-0.66, -0.06), (-0.52, 0.06), (-0.38, -0.02), (-0.40, -0.28)], h, hx, hy)), c.hair_c, lw)
    if s == 'braid':
        out = ''
        for i in range(6):
            y = 0.30 + i * 0.15; x = -0.44 - 0.015 * i
            out += shape(cr_path(sc([(x - 0.10, y), (x, y - 0.09), (x + 0.10, y), (x, y + 0.11)], h, hx, hy)), c.hair_c, lw)
        out += shape(cr_path(sc([(-0.58, 1.22), (-0.53, 1.15), (-0.47, 1.22), (-0.53, 1.34)], h, hx, hy)), '#d64552', lw * 0.8)
        return out
    if s == 'bob':
        return shape(cr_path(sc([(-0.56, -0.10), (-0.46, -0.52), (0.04, -0.66), (0.44, -0.50), (0.50, -0.20), (0.20, -0.20), (-0.10, 0.10), (-0.34, 0.42), (-0.58, 0.30)], h, hx, hy)), c.hair_c, lw)
    return ''


def hair_front(c, h, hx, hy):
    s = c.hair; lw = h * 0.013
    if s == 'bald':      # balding: side patch over the ear, a few strands on the crown
        out = shape(cr_path(sc([(-0.50, -0.02), (-0.48, -0.30), (-0.34, -0.42), (-0.20, -0.36), (-0.30, -0.22), (-0.30, -0.04), (-0.38, 0.10)], h, hx, hy)), c.hair_c, lw)
        for (x0, x1, y1) in [(-0.08, -0.02, -0.62), (0.02, 0.10, -0.64), (0.10, 0.20, -0.60)]:
            out += line(cr_path(sc([(x0, -0.535), ((x0 + x1) / 2 - 0.03, -0.62), (x1, y1)], h, hx, hy), closed=False), lw)
        return out
    if s == 'wavy':      # short hair cap with a wavy hairline and one front tuft
        P = [(-0.48, -0.04), (-0.44, -0.40), (-0.14, -0.58), (0.20, -0.56), (0.42, -0.38), (0.34, -0.30), (0.24, -0.36), (0.12, -0.30), (0.00, -0.38), (-0.12, -0.32), (-0.24, -0.36), (-0.32, -0.20), (-0.36, 0.00)]
        out = shape(cr_path(sc(P, h, hx, hy), k=0.8), c.hair_c, lw)
        out += shape(cr_path(sc([(0.02, -0.56), (0.12, -0.74), (0.26, -0.72), (0.18, -0.66), (0.14, -0.56)], h, hx, hy)), c.hair_c, lw)
        return out
    if s == 'part':      # flat side-parted cap
        P = [(-0.40, 0.00), (-0.38, -0.42), (-0.10, -0.64), (0.26, -0.60), (0.42, -0.40), (0.40, -0.26), (0.20, -0.40), (0.02, -0.44), (-0.10, -0.40), (-0.24, -0.28), (-0.28, -0.04)]
        out = shape(cr_path(sc(P, h, hx, hy), k=0.8), c.hair_c, lw)
        out += line(cr_path(sc([(-0.06, -0.62), (0.00, -0.48)], h, hx, hy), closed=False), lw * 0.8, '#5a4448')
        return out
    if s == 'spikes':    # black cap with three spikes on top
        P = [(-0.48, -0.02), (-0.46, -0.38), (-0.30, -0.52), (-0.24, -0.74), (-0.08, -0.56), (0.04, -0.80), (0.14, -0.56), (0.32, -0.70), (0.34, -0.48), (0.46, -0.32),
             (0.30, -0.30), (0.14, -0.36), (-0.02, -0.30), (-0.18, -0.34), (-0.30, -0.20), (-0.36, 0.00)]
        return shape(cr_path(sc(P, h, hx, hy), k=0.55), c.hair_c, lw)
    if s == 'tuft':      # sparse flat hair + one strand
        P = [(-0.40, -0.10), (-0.38, -0.42), (-0.12, -0.60), (0.16, -0.58), (0.34, -0.44), (0.20, -0.42), (0.02, -0.46), (-0.16, -0.40), (-0.28, -0.26), (-0.32, -0.08)]
        out = shape(cr_path(sc(P, h, hx, hy), k=0.8), c.hair_c, lw)
        out += line(cr_path(sc([(0.0, -0.58), (0.06, -0.72), (0.16, -0.70)], h, hx, hy), closed=False), lw * 1.3, c.hair_c)
        return out
    if s == 'bun':       # pulled back flat, sindoor parting
        P = [(-0.48, -0.02), (-0.44, -0.40), (-0.16, -0.58), (0.18, -0.56), (0.42, -0.40), (0.40, -0.30), (0.20, -0.40), (0.06, -0.42), (-0.10, -0.36), (-0.26, -0.24), (-0.34, -0.04)]
        out = shape(cr_path(sc(P, h, hx, hy), k=0.8), c.hair_c, lw)
        out += line(cr_path(sc([(0.10, -0.56), (0.08, -0.43)], h, hx, hy), closed=False), lw * 1.1, '#b8323e')
        return out
    if s == 'braid':
        P = [(-0.52, 0.32), (-0.52, -0.30), (-0.34, -0.54), (0.04, -0.62), (0.40, -0.48), (0.48, -0.30), (0.30, -0.38), (0.12, -0.44), (-0.08, -0.36), (-0.28, -0.20), (-0.38, 0.24)]
        out = shape(cr_path(sc(P, h, hx, hy), k=0.8), c.hair_c, lw)
        out += line(cr_path(sc([(0.12, -0.60), (0.10, -0.45)], h, hx, hy), closed=False), lw * 1.1, '#b8323e')
        return out
    if s == 'bob':
        P = [(-0.48, 0.00), (-0.46, -0.42), (-0.20, -0.62), (0.16, -0.62), (0.42, -0.46), (0.46, -0.22), (0.30, -0.30), (0.22, -0.42), (0.04, -0.34), (-0.18, -0.38), (-0.32, -0.16)]
        out = shape(cr_path(sc(P, h, hx, hy), k=0.8), c.hair_c, lw)
        out += shape(cr_path(sc([(0.20, -0.54), (0.34, -0.58), (0.36, -0.50), (0.22, -0.46)], h, hx, hy)), '#f0c23c', lw * 0.7)
        return out
    return ''


def head_svg(c, hx, hy, face, uid, tilt=0.0):
    """hx,hy = head centre.  Cartoonz-type head: big lumpy shape, no neck, two big touching eyes that poke
    out of the face line, tiny pupils, bulb nose over the silhouette, thin even ink."""
    ns = getattr(c, 'nose_style', 'bulb')
    h = c.h
    lw, lwf = (h * 0.014, h * 0.010) if ns == 'bulb' else (h * 0.0095, h * 0.0072)
    F = dict(DEFAULT_FACE); F.update(face or {})
    out = hair_back(c, h, hx, hy)
    ex, ey = c.ear      # big C ear at the back
    out += shape(cr_path(sc([(ex + 0.06, ey - 0.12), (ex - 0.06, ey - 0.14), (ex - 0.12, ey), (ex - 0.06, ey + 0.13), (ex + 0.06, ey + 0.10)], h, hx, hy)), c.skin, lw)
    out += line(cr_path(sc([(ex - 0.01, ey - 0.07), (ex - 0.06, ey + 0.0), (ex - 0.01, ey + 0.06)], h, hx, hy), closed=False), lwf)
    HP = sc(c.head, h, hx, hy); hd = cr_path(HP)
    out += shape(hd, c.skin)
    cid = f'hc{uid}'
    out += f'<clipPath id="{cid}"><path d="{hd}"/></clipPath>'
    # one flat cel shadow: back of the head + under the jaw (light from the front-left of the room)
    if ns == 'bulb':
        out += f'<g clip-path="url(#{cid})">' + shape(cr_path(sc([(-0.80, -0.70), (-0.30, -0.60), (-0.22, -0.10), (-0.10, 0.30), (0.20, 0.44), (0.70, 0.40), (0.70, 1.0), (-0.80, 1.0)], h, hx, hy), k=0.6), c.skin_d) + '</g>'
    else:   # hard vertical split: the whole back part of the face in one darker tone (reference look)
        sx = getattr(c, 'split', -0.10)
        out += f'<g clip-path="url(#{cid})"><path d="M{f(hx + (sx - 0.02)*h)},{f(hy - 0.8*h)} Q{f(hx + (sx + 0.05)*h)},{f(hy - 0.1*h)} {f(hx + (sx - 0.06)*h)},{f(hy + 1.0*h)} L{f(hx - h)},{f(hy + h)} L{f(hx - h)},{f(hy - 0.8*h)} Z" fill="{c.skin_d}"/></g>'
    if F.get('blush'):
        out += f'<ellipse cx="{f(hx + 0.10*h)}" cy="{f(hy + 0.14*h)}" rx="{f(0.10*h)}" ry="{f(0.045*h)}" fill="#e2585f" opacity="0.40"/>'
    out += shape(hd, 'none', lw)
    if getattr(c, 'stubble', False):
        for (x, y) in [(-0.10, 0.40), (0.00, 0.46), (0.10, 0.44), (0.20, 0.47), (-0.04, 0.36), (0.36, 0.42), (-0.18, 0.44), (0.06, 0.50)]:
            out += f'<circle cx="{f(hx + x*h)}" cy="{f(hy + y*h)}" r="{f(0.006*h)}" fill="{INK}" opacity="0.7"/>'
    # cheek fold line
    mx0, my0 = c.mouth
    if ns == 'bulb':
        out += line(cr_path(sc([(mx0 - 0.16, my0 - 0.16), (mx0 - 0.20, my0 - 0.05), (mx0 - 0.17, my0 + 0.04)], h, hx, hy), closed=False), lwf * 0.8)
    else:   # small cheek curve at the mouth corner
        out += line(cr_path(sc([(mx0 - c.mu * 0.62, my0 - 0.07), (mx0 - c.mu * 0.72, my0 - 0.02), (mx0 - c.mu * 0.66, my0 + 0.03)], h, hx, hy), closed=False), lwf * 0.8)
    # eyes: far (front) eye first, near eye overlaps it
    order = [1, 0]
    for i in order:
        x, y, rx, ry = c.eyes[i]
        out += eye_svg(hx + x * h, hy + y * h, rx * h, ry * h, F['eyes'], F['gaze'], c.skin, lwf * 1.15, f'{uid}e{i}', far=(i == 1), lidc=c.lid)
    # brows: short thin strokes floating above the eyes
    rz, tl, asy = F['brows']
    for i, (x, y, rx, ry) in enumerate(c.eyes):
        bx = hx + x * h; by = hy + (y - ry - 0.06 - rz * 0.05 - (asy * 0.05 if i == 1 else 0)) * h
        if F['eyes'] == 'wide': by -= 0.03 * h
        bw = rx * h * 1.1
        inner = 1 if i == 0 else -1
        dy = tl * 0.06 * h
        pin = (bx + inner * bw / 2, by + dy); pout = (bx - inner * bw / 2, by - dy * 0.3)
        out += line(f'M{f(pout[0])},{f(pout[1])} Q{f(bx)},{f(by - 0.035*h - dy*0.1)} {f(pin[0])},{f(pin[1])}', h * 0.022, c.hair_c)
    # bulb nose, over the eye and past the face line
    if ns == 'bulb':
        nd = cr_path(sc(c.nose, h, hx, hy), k=0.9)
        out += shape(nd, c.skin, lwf * 1.15)
        nx0 = hx + (c.nose[0][0] + 0.05) * h; ny0 = hy + (c.nose[-1][1] - 0.01) * h
        out += line(f'M{f(nx0)},{f(ny0)} q{f(0.03*h)},{f(0.03*h)} {f(0.07*h)},{f(0.0)}', lwf * 0.8)
    elif ns in ('line', 'long'):
        # ink-only nose: one stroke from the bridge where the two eyes meet, down to a small hook (no fill, no bulb)
        (x0, y0, rx0, ry0), (x1, y1, rx1, ry1) = c.eyes
        bx = hx + (x0 + rx0 * 0.80) * h; by = hy + (y0 + ry0 * 0.55) * h
        L = c.nose_len * h
        ex_, ey_ = bx + L * (0.22 if ns == 'line' else 0.30), by + L
        out += line(f'M{f(bx)},{f(by)} Q{f(bx + L*0.05)},{f(by + L*0.6)} {f(ex_)},{f(ey_)} '
                    f'Q{f(ex_ + 0.02*h)},{f(ey_ + 0.035*h)} {f(ex_ - 0.05*h)},{f(ey_ + 0.025*h)}', lwf * 1.05)
        if ns == 'long':   # second, shorter side line -> narrow wedge nose + nostril tick
            out += line(f'M{f(bx + 0.03*h)},{f(by + 0.02*h)} Q{f(bx + 0.06*h + L*0.15)},{f(by + L*0.55)} {f(ex_ + 0.035*h)},{f(ey_ - 0.04*h)}', lwf * 0.85)
            out += line(f'M{f(ex_ - 0.075*h)},{f(ey_ - 0.01*h)} q{f(0.01*h)},{f(0.03*h)} {f(0.035*h)},{f(0.035*h)}', lwf * 0.8)
    # mouth
    mx, my = hx + c.mouth[0] * h, hy + c.mouth[1] * h
    out += mouth_svg(F['mouth'], mx, my, c.mu * h, lwf * 1.1, uid)
    if c.stache == 'bushy':
        P = [(-0.16, -0.04), (-0.10, -0.12), (0.00, -0.15), (0.10, -0.15), (0.20, -0.12), (0.26, -0.04), (0.20, 0.0), (0.12, -0.05), (0.04, -0.03), (-0.04, -0.05), (-0.10, 0.00)]
        out += shape(cr_path(sc([(mx0 + x, my0 + y) for x, y in P], h, hx, hy)), c.hair_c, lwf)
    elif c.stache == 'thin':
        out += shape(cr_path(sc([(mx0 - 0.13, my0 - 0.04), (mx0 - 0.02, my0 - 0.10), (mx0 + 0.16, my0 - 0.08), (mx0 + 0.16, my0 - 0.05), (mx0 - 0.02, my0 - 0.06)], h, hx, hy)), c.hair_c, lwf * 0.8)
    if getattr(c, 'bindi', False):
        bx = hx + (c.eyes[0][0] + c.eyes[1][0]) / 2 * h; by = hy + (c.eyes[0][1] - c.eyes[0][3] - 0.10) * h
        out += f'<circle cx="{f(bx)}" cy="{f(by)}" r="{f(0.024*h)}" fill="#c8202f" stroke="{INK}" stroke-width="{f(lwf*0.6)}"/>'
    out += hair_front(c, h, hx, hy)
    if F.get('sweat'):
        sx, sy = hx - 0.20 * h, hy - 0.40 * h
        out += shape(f'M{f(sx)},{f(sy)} Q{f(sx + 0.05*h)},{f(sy + 0.08*h)} {f(sx)},{f(sy + 0.10*h)} Q{f(sx - 0.05*h)},{f(sy + 0.08*h)} {f(sx)},{f(sy)} Z', '#bfe6f5', lwf)
    chin = (hx, hy + 0.55 * h)
    if tilt:
        out = f'<g transform="rotate({f(tilt)} {f(hx)} {f(hy + 0.45*h)})">{out}</g>'
    return out, chin


# ------------------------------------------------------------------ bodies
def arm_points(sh, a1, a2, L1, L2):
    """shoulder point, absolute upper-arm angle a1, forearm angle a2 (degrees, 0 = screen right, 90 = down)."""
    r1, r2 = math.radians(a1), math.radians(a2)
    el = (sh[0] + L1 * math.cos(r1), sh[1] + L1 * math.sin(r1))
    wr = (el[0] + L2 * math.cos(r2), el[1] + L2 * math.sin(r2))
    return el, wr, r2


def body_svg(c, nx, ny, pose, uid):
    """nx,ny = top-centre of the torso (the chin overlaps it, no neck).
    pose: arms=[(a1,a2,hand) far, (a1,a2,hand) near]; near_front.  Returns (back_svg, front_svg)."""
    h = c.h
    lw, lwf = (h * 0.014, h * 0.010) if getattr(c, 'nose_style', 'bulb') == 'bulb' else (h * 0.0095, h * 0.0072)
    W = c.shoulder * h * 0.5
    out_b = ''; out_f = ''
    arms = pose.get('arms', [(100, 95, 'open'), (80, 85, 'open')])
    if c.body == 'kid':
        # small t-shirt box under the big head, short tube arms, stick legs (if pose['legs'])
        T = [(-W * 0.40, -0.02 * h), (W * 0.40, -0.02 * h), (W * 0.50, 0.10 * h), (W * 0.54, 0.80 * h), (W * 0.50, 0.86 * h), (-W * 0.50, 0.86 * h), (-W * 0.54, 0.80 * h), (-W * 0.50, 0.10 * h)]
        T = [(nx + x, ny + y) for x, y in T]
        td = cr_path(T, k=0.35)
        sh_far = (nx - W * 0.46, ny + 0.20 * h); sh_near = (nx + W * 0.47, ny + 0.21 * h)
        L1, L2 = 0.28 * h, 0.26 * h
        legs = pose.get('legs')
        if legs:
            for (lx, la) in ((-0.16, legs[0]), (0.16, legs[1])):
                hp = (nx + lx * h, ny + 0.84 * h); r = math.radians(la)
                ft = (hp[0] + 0.55 * h * math.cos(r), hp[1] + 0.55 * h * math.sin(r))
                out_b += line(f'M{f(hp[0])},{f(hp[1])} L{f(ft[0])},{f(ft[1])}', 0.045 * h + 2 * lw, INK) + line(f'M{f(hp[0])},{f(hp[1])} L{f(ft[0])},{f(ft[1])}', 0.045 * h, c.skin)
                out_b += f'<ellipse cx="{f(ft[0] + 0.05*h)}" cy="{f(ft[1])}" rx="{f(0.09*h)}" ry="{f(0.045*h)}" fill="#2b2b33" stroke="{INK}" stroke-width="{f(lwf)}"/>'
            out_b += shape(cr_path([(nx - W * 0.52, ny + 0.70 * h), (nx + W * 0.52, ny + 0.70 * h), (nx + W * 0.50, ny + 1.02 * h), (nx + 0.02 * h, ny + 1.02 * h), (nx, ny + 0.92 * h), (nx - 0.02 * h, ny + 1.02 * h), (nx - W * 0.50, ny + 1.02 * h)], k=0.2), getattr(c, 'shorts', '#3b4a7a'), lw)
        a1, a2, hk = arms[0]
        el, wr, r2 = arm_points(sh_far, a1, a2, L1, L2)
        out_b += limb([sh_far, el, wr], 0, [c.shirt, c.skin], lw, widths=[0.15 * h, 0.12 * h])
        out_b += hand_svg(hk, wr[0], wr[1], r2, 0.19 * h, c.skin, lwf * 1.1, mirror=True)
        out_b += shape(td, c.shirt)
        cid = f'kc{uid}'
        out_b += f'<clipPath id="{cid}"><path d="{td}"/></clipPath><g clip-path="url(#{cid})">'
        if getattr(c, 'stripes', None):
            for k in range(6):
                yy = ny + (0.08 + k * 0.14) * h
                out_b += f'<rect x="{f(nx - W)}" y="{f(yy)}" width="{f(2 * W)}" height="{f(0.06 * h)}" fill="{c.stripes}"/>'
        out_b += shape(cr_path([(nx - W, ny), (nx - W * 0.20, ny + 0.2 * h), (nx - W * 0.30, ny + 1.0 * h), (nx - W, ny + 1.0 * h)], k=0.4), c.shirt_d, extra='opacity="0.75"')
        if getattr(c, 'pocket', None):
            out_b += shape(f'M{f(nx + W*0.12)},{f(ny + 0.26*h)} h{f(0.16*h)} v{f(0.16*h)} q{f(-0.08*h)},{f(0.04*h)} {f(-0.16*h)},0 Z', c.pocket, lwf)
        out_b += '</g>' + shape(td, 'none', lw)
        out_b += line(f'M{f(nx - 0.16*h)},{f(ny + 0.00*h)} Q{f(nx + 0.02*h)},{f(ny + 0.10*h)} {f(nx + 0.18*h)},{f(ny + 0.00*h)}', lwf)
        a1, a2, hk = arms[1]
        el, wr, r2 = arm_points(sh_near, a1, a2, L1, L2)
        arm = limb([sh_near, el, wr], 0, [c.shirt, c.skin], lw, widths=[0.15 * h, 0.12 * h])
        arm += hand_svg(hk, wr[0], wr[1], r2, 0.19 * h, c.skin, lwf * 1.1)
        if pose.get('near_front', False):
            out_f += arm
        else:
            out_b += arm
        return out_b, out_f
    if c.body in ('man', 'vest'):
        bw = W * getattr(c, 'belly', 1.1)
        T = [(-W * 0.40, -0.02 * h), (W * 0.40, -0.02 * h), (W * 0.86, 0.22 * h), (W * 0.98, 0.55 * h), (bw * 1.04, 1.00 * h), (bw * 0.98, 1.45 * h),
             (-bw * 0.98, 1.45 * h), (-bw * 1.04, 1.00 * h), (-W * 0.98, 0.55 * h), (-W * 0.86, 0.22 * h)]
        T = [(nx + x, ny + y) for x, y in T]
        td = cr_path(T, k=0.7)
        sh_far = (nx - W * 0.72, ny + 0.30 * h); sh_near = (nx + W * 0.74, ny + 0.31 * h)
        L1, L2 = 0.52 * h, 0.46 * h
        sl = c.sleeve or c.skin
        a1, a2, hk = arms[0]
        el, wr, r2 = arm_points(sh_far, a1, a2, L1, L2)
        out_b += limb([sh_far, el, wr], 0, [sl, sl if c.sleeve else c.skin], lw, widths=[0.30 * h, 0.25 * h if c.sleeve else 0.22 * h])
        out_b += hand_svg(hk, wr[0], wr[1], r2, 0.30 * h, c.skin, lwf * 1.1, mirror=True)
        out_b += shape(td, c.shirt)
        cid = f'tc{uid}'
        out_b += f'<clipPath id="{cid}"><path d="{td}"/></clipPath><g clip-path="url(#{cid})">'
        out_b += shape(cr_path([(nx - bw * 1.3, ny), (nx - W * 0.30, ny + 0.35 * h), (nx - bw * 0.45, ny + 1.6 * h), (nx - bw * 1.3, ny + 1.6 * h)], k=0.5), c.shirt_d)
        if c.body == 'man':
            if c.collar != c.shirt:   # shirt collar points peeking out of the sweater V
                out_b += shape(f'M{f(nx - 0.22*h)},{f(ny - 0.02*h)} L{f(nx + 0.02*h)},{f(ny + 0.34*h)} L{f(nx + 0.26*h)},{f(ny - 0.02*h)} Z', c.collar, lwf)
                out_b += shape(f'M{f(nx - 0.22*h)},{f(ny - 0.03*h)} L{f(nx - 0.02*h)},{f(ny + 0.14*h)} L{f(nx - 0.18*h)},{f(ny + 0.18*h)} Z', c.collar2, lwf)
                out_b += shape(f'M{f(nx + 0.26*h)},{f(ny - 0.03*h)} L{f(nx + 0.06*h)},{f(ny + 0.14*h)} L{f(nx + 0.22*h)},{f(ny + 0.18*h)} Z', c.collar2, lwf)
            else:
                out_b += shape(f'M{f(nx - 0.20*h)},{f(ny - 0.02*h)} L{f(nx + 0.02*h)},{f(ny + 0.30*h)} L{f(nx + 0.24*h)},{f(ny - 0.02*h)} Z', c.shirt_d, lwf)
            for k in range(-4, 5):
                xx = nx + k * bw * 0.22
                out_b += line(f'M{f(xx)},{f(ny + 1.22*h)} L{f(xx)},{f(ny + 1.45*h)}', lwf * 0.7)
            out_b += line(cr_path([(nx - bw, ny + 1.20 * h), (nx, ny + 1.24 * h), (nx + bw, ny + 1.20 * h)], closed=False), lwf)
            if getattr(c, 'tight', False):     # strained knit over the belly + navel showing at the hem
                for yy in (0.62, 0.80, 0.98):
                    out_b += line(cr_path([(nx - bw * 0.55, ny + (yy + 0.05) * h), (nx, ny + yy * h), (nx + bw * 0.55, ny + (yy + 0.05) * h)], closed=False), lwf * 0.8)
        else:   # vest: bare chest scoop + belly fold
            out_b += shape(f'M{f(nx - 0.36*h)},{f(ny - 0.05*h)} Q{f(nx)},{f(ny + 0.50*h)} {f(nx + 0.38*h)},{f(ny - 0.05*h)} Z', c.skin, lwf)
            out_b += line(cr_path([(nx - bw * 0.40, ny + 1.10 * h), (nx, ny + 1.16 * h), (nx + bw * 0.40, ny + 1.10 * h)], closed=False), lwf)
        out_b += '</g>' + shape(td, 'none', lw)
        if c.body == 'vest' and getattr(c, 'towel', None):   # towel over both shoulders
            for sgn, k in ((-1, 0), (1, 1)):
                TW = [(nx + sgn * W * 1.02, ny + 0.26 * h), (nx + sgn * W * 0.62, ny + 0.02 * h), (nx + sgn * 0.30 * h, ny + 0.04 * h),
                      (nx + sgn * 0.16 * h, ny + 0.70 * h), (nx + sgn * 0.36 * h, ny + 0.86 * h), (nx + sgn * W * 0.86, ny + 0.68 * h)]
                out_b += shape(cr_path(TW, k=0.6), c.towel, lw)
                out_b += line(cr_path([TW[3], TW[4]], closed=False), lwf * 3, c.towel2)
        a1, a2, hk = arms[1]
        el, wr, r2 = arm_points(sh_near, a1, a2, L1, L2)
        arm = limb([sh_near, el, wr], 0, [sl, sl if c.sleeve else c.skin], lw, widths=[0.30 * h, 0.25 * h if c.sleeve else 0.22 * h])
        if c.sleeve:
            cuff = (el[0] + (wr[0] - el[0]) * 0.88, el[1] + (wr[1] - el[1]) * 0.88)
            arm += line(f'M{f(cuff[0])},{f(cuff[1])} L{f(wr[0])},{f(wr[1])}', 0.25 * h, c.shirt_d)
        arm += hand_svg(hk, wr[0], wr[1], r2, 0.30 * h, c.skin, lwf * 1.1)
        if pose.get('near_front', True):
            out_f += arm
        else:
            out_b += arm
        return out_b, out_f
    # ---- sari (standing): full rounded silhouette, pallu across the chest over the far shoulder
    hip = getattr(c, 'hips', 1.6) * h * 0.5
    floor = ny + pose.get('height', 2.75) * h
    sh_far = (nx - W * 0.74, ny + 0.28 * h); sh_near = (nx + W * 0.76, ny + 0.29 * h)
    L1, L2 = 0.50 * h, 0.44 * h
    a1, a2, hk = arms[0]
    el, wr, r2 = arm_points(sh_far, a1, a2, L1, L2)
    out_b += limb([sh_far, el, wr], 0, [c.skin, c.skin], lw, widths=[0.25 * h, 0.20 * h])
    out_b += line(f'M{f(el[0] + (wr[0]-el[0])*0.74)},{f(el[1] + (wr[1]-el[1])*0.74)} L{f(el[0] + (wr[0]-el[0])*0.90)},{f(el[1] + (wr[1]-el[1])*0.90)}', 0.215 * h, '#e9b93c')
    out_b += hand_svg(hk, wr[0], wr[1], r2, 0.28 * h, c.skin, lwf * 1.1, mirror=True)
    S = [(nx - W * 0.40, ny - 0.02 * h), (nx + W * 0.40, ny - 0.02 * h), (nx + W * 0.88, ny + 0.20 * h), (nx + W * 0.98, ny + 0.60 * h), (nx + W * 0.90, ny + 0.98 * h),
         (nx + hip * 1.02, ny + 1.50 * h), (nx + hip * 1.00, floor - 0.40 * h), (nx + hip * 1.04, floor - 0.02 * h), (nx + hip * 0.10, floor + 0.04 * h),
         (nx - hip * 1.06, floor - 0.02 * h), (nx - hip * 1.02, floor - 0.40 * h), (nx - hip * 1.04, ny + 1.50 * h), (nx - W * 0.92, ny + 0.98 * h), (nx - W * 0.98, ny + 0.60 * h), (nx - W * 0.88, ny + 0.20 * h)]
    sd = cr_path(S, k=0.6)
    out_b += shape(sd, c.shirt)
    cid = f'sk{uid}'
    out_b += f'<clipPath id="{cid}"><path d="{sd}"/></clipPath><g clip-path="url(#{cid})">'
    # blouse on the near side + bare midriff strip, far-side cel shadow, pleats, hem border
    out_b += shape(cr_path([(nx + W * 0.05, ny - 0.1 * h), (nx + W * 1.3, ny - 0.1 * h), (nx + W * 1.3, ny + 0.80 * h), (nx + W * 0.35, ny + 0.84 * h)], k=0.3), c.blouse)
    out_b += shape(cr_path([(nx + W * 0.30, ny + 0.84 * h), (nx + W * 1.3, ny + 0.80 * h), (nx + W * 1.3, ny + 1.02 * h), (nx + W * 0.40, ny + 1.06 * h)], k=0.3), c.skin)
    out_b += line(f'M{f(nx + W*0.30)},{f(ny + 0.84*h)} L{f(nx + W*1.3)},{f(ny + 0.80*h)}', lwf)
    out_b += line(f'M{f(nx + W*0.40)},{f(ny + 1.06*h)} L{f(nx + W*1.3)},{f(ny + 1.02*h)}', lwf)
    out_b += shape(cr_path([(nx - hip * 1.5, ny + 0.2 * h), (nx - hip * 0.46, ny + 0.7 * h), (nx - hip * 0.40, floor + 0.2 * h), (nx - hip * 1.5, floor + 0.2 * h)], k=0.4), c.shirt_d)
    for k in (-0.10, 0.12, 0.32):
        out_b += line(f'M{f(nx + hip*k)},{f(ny + 1.65*h)} Q{f(nx + hip*(k+0.06))},{f(floor - 0.6*h)} {f(nx + hip*(k*1.5))},{f(floor - 0.02*h)}', lwf)
    out_b += line(f'M{f(nx - hip*1.3)},{f(floor - 0.12*h)} Q{f(nx)},{f(floor - 0.04*h)} {f(nx + hip*1.3)},{f(floor - 0.14*h)}', 0.12 * h, c.border)
    PL = [(nx + hip * 1.10, ny + 1.40 * h), (nx + W * 0.36, ny + 0.80 * h), (nx - W * 0.02, ny + 0.02 * h), (nx - W * 0.60, ny - 0.06 * h), (nx - W * 1.3, ny + 0.10 * h),
          (nx - W * 1.3, ny + 1.20 * h), (nx + hip * 0.40, ny + 1.62 * h)]
    out_b += shape(cr_path(PL, k=0.5), c.shirt)
    edge = cr_path([(nx + hip * 1.10, ny + 1.38 * h), (nx + W * 0.38, ny + 0.76 * h), (nx + W * 0.02, ny + 0.0 * h)], closed=False)
    out_b += line(edge, 0.07 * h, c.border) + line(edge, lwf)
    out_b += line(cr_path([(nx - W * 0.45, ny + 0.55 * h), (nx - W * 0.10, ny + 1.10 * h), (nx + W * 0.2, ny + 1.42 * h)], closed=False), lwf * 0.9)
    out_b += '</g>' + shape(sd, 'none', lw)
    if getattr(c, 'shawl', None):
        SH = [(nx - W * 1.06, ny + 0.30 * h), (nx - W * 0.60, ny - 0.04 * h), (nx + W * 0.62, ny - 0.03 * h), (nx + W * 1.06, ny + 0.32 * h), (nx + W * 1.00, ny + 0.92 * h), (nx + W * 0.55, ny + 0.56 * h),
              (nx - W * 0.10, ny + 0.42 * h), (nx - W * 0.85, ny + 0.70 * h), (nx - W * 1.10, ny + 0.88 * h)]
        out_b += shape(cr_path(SH, k=0.6), c.shawl, lw)
        out_b += line(cr_path([(nx - W * 0.6, ny + 0.28 * h), (nx, ny + 0.32 * h), (nx + W * 0.6, ny + 0.30 * h)], closed=False), lwf)
    a1, a2, hk = arms[1]
    el, wr, r2 = arm_points(sh_near, a1, a2, L1, L2)
    sl_end = (sh_near[0] + (el[0] - sh_near[0]) * 0.42, sh_near[1] + (el[1] - sh_near[1]) * 0.42)
    arm = limb([sh_near, el, wr], 0, [c.skin, c.skin], lw, widths=[0.25 * h, 0.20 * h]) + limb([sh_near, sl_end], 0.27 * h, c.blouse, lwf)
    arm += line(f'M{f(el[0] + (wr[0]-el[0])*0.74)},{f(el[1] + (wr[1]-el[1])*0.74)} L{f(el[0] + (wr[0]-el[0])*0.90)},{f(el[1] + (wr[1]-el[1])*0.90)}', 0.215 * h, '#e9b93c')
    arm += hand_svg(hk, wr[0], wr[1], r2, 0.28 * h, c.skin, lwf * 1.1)
    if pose.get('near_front', True):
        out_f += arm
    else:
        out_b += arm
    return out_b, out_f


def character_svg(cid, x, y, pose=None, face=None, facing=1, uid='0', scale=1.0):
    """x,y = base of neck in world px.  facing 1 = right, -1 = left (mirror)."""
    c = CAST[cid]; pose = pose or {}
    lean = pose.get('lean', 0.0); tilt = pose.get('tilt', 0.0)
    hx, hy = 0.0, -0.40 * c.h
    hb, hf = body_svg(c, 0.0, 0.0, pose, uid)
    hs, _ = head_svg(c, hx + pose.get('head_dx', 0) * c.h, hy + pose.get('head_dy', 0) * c.h, face, uid, tilt=tilt)
    g = hb + (f'<g transform="rotate({f(lean)} 0 {f(0.9*c.h)})">' + hs + '</g>' if lean else hs) + hf
    return f'<g transform="translate({f(x)},{f(y)}) scale({f(facing*scale)},{f(scale)})">{g}</g>'
