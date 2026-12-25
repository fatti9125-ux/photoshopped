"""Host-format extras: sheet ghost, noodle pan, torch, chalk title cards (all original)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from cz_char import cr_path, shape, line, f, INK, eye_svg, mouth_svg, hand_svg, DEFAULT_FACE

GHOST_W = '#f3f4f7'; GHOST_D = '#cfd3de'


def ghost_svg(x, y, h, face=None, arms=('down', 'down'), uid='g', facing=1, wobble=0.0, hold=None, back=False):
    """x,y = bottom centre of the sheet; h = sheet height.  arms: 'down'|'up'|'hold'."""
    F = dict(DEFAULT_FACE); F.update(face or {})
    lw = h * 0.010; lwf = h * 0.0075
    u = h          # unit
    hem = []
    for k in range(9):        # wavy hem
        xx = -0.42 + k * 0.105
        hem.append((xx, 0.0 + (0.035 if k % 2 else -0.02) + 0.012 * math.sin(wobble + k)))
    P = [(-0.38, -0.30), (-0.36, -0.70), (-0.22, -0.92), (0.02, -0.99), (0.26, -0.92), (0.38, -0.70), (0.40, -0.30), (0.44, -0.02)] + hem[::-1] + [(-0.44, -0.02)]
    P = [(px * u, py * u) for px, py in P]
    d = cr_path(P, k=0.6)
    out = ''
    # arms (sheet flaps), far one behind
    def flap(side, mode, front):
        sx = side * 0.34 * u; sy = -0.55 * u
        if mode == 'up':
            pts = [(sx, sy), (sx + side * 0.22 * u, sy - 0.28 * u)]
        elif mode == 'hold':
            pts = [(sx, sy), (sx + side * 0.20 * u, sy + 0.04 * u), (sx + side * 0.36 * u, sy - 0.02 * u)]
        else:
            pts = [(sx, sy), (sx + side * 0.12 * u, sy + 0.22 * u)]
        dd = 'M' + ' L'.join(f'{f(a)},{f(b)}' for a, b in pts)
        return line(dd, 0.13 * u + 2 * lw) + line(dd, 0.13 * u, GHOST_W), pts[-1]
    fa, _ = flap(-1, arms[0], False)
    out += fa
    out += shape(d, GHOST_W)
    cid = f'gc{uid}'
    out += f'<clipPath id="{cid}"><path d="{d}"/></clipPath><g clip-path="url(#{cid})">'
    out += shape(cr_path([(-0.6 * u, -1.1 * u), (-0.18 * u, -0.9 * u), (-0.12 * u, -0.3 * u), (-0.22 * u, 0.1 * u), (-0.6 * u, 0.1 * u)], k=0.5), GHOST_D)
    out += line(cr_path([(0.10 * u, -0.30 * u), (0.16 * u, -0.10 * u), (0.12 * u, 0.02 * u)], closed=False), lwf)
    out += '</g>' + shape(d, 'none', lw)
    if back:
        fb, _ = flap(1, arms[1], True)
        return f'<g transform="translate({f(x)},{f(y)}) scale({facing},1)">{out}{fb}</g>'
    # face: big touching eyes, tiny pupils, blush
    for i, (ex, ey, rx, ry) in enumerate([(0.20, -0.66, 0.11, 0.13), (-0.02, -0.66, 0.12, 0.14)]):
        out += eye_svg(ex * u, ey * u, rx * u, ry * u, F['eyes'], F['gaze'], GHOST_W, lwf * 1.2, f'{uid}e{i}', lidc=GHOST_W)
    out += f'<ellipse cx="{f(-0.18*u)}" cy="{f(-0.50*u)}" rx="{f(0.06*u)}" ry="{f(0.025*u)}" fill="#f29aa6" opacity="0.8"/>'
    out += f'<ellipse cx="{f(0.30*u)}" cy="{f(-0.50*u)}" rx="{f(0.05*u)}" ry="{f(0.022*u)}" fill="#f29aa6" opacity="0.8"/>'
    out += mouth_svg(F['mouth'], 0.08 * u, -0.46 * u, 0.15 * u, lwf * 1.1, uid)
    if hold == 'pan':
        out += pan_svg(0.52 * u, -0.56 * u, 0.30 * u, uid)
    if F.get('noodle'):
        out += line(f'M{f(0.06*u)},{f(-0.45*u)} q{f(0.02*u)},{f(0.08*u)} {f(-0.01*u)},{f(0.16*u)}', lwf * 2.2, '#f2c94c')
    fb, _ = flap(1, arms[1], True)
    out += fb
    return f'<g transform="translate({f(x)},{f(y)}) scale({facing},1)">{out}</g>'


def pan_svg(x, y, s, uid):
    """small pan of instant noodles, handle pointing left (into the ghost's flap)."""
    out = line(f'M{f(x - s*0.5)},{f(y)} L{f(x - s*1.05)},{f(y + s*0.05)}', s * 0.12 + 4, INK) + line(f'M{f(x - s*0.5)},{f(y)} L{f(x - s*1.05)},{f(y + s*0.05)}', s * 0.12, '#3a3a40')
    out += shape(f'M{f(x - s*0.55)},{f(y - s*0.08)} L{f(x + s*0.55)},{f(y - s*0.08)} L{f(x + s*0.45)},{f(y + s*0.25)} L{f(x - s*0.45)},{f(y + s*0.25)} Z', '#4a4a52', s * 0.03)
    out += f'<ellipse cx="{f(x)}" cy="{f(y - s*0.08)}" rx="{f(s*0.55)}" ry="{f(s*0.12)}" fill="#f2c94c" stroke="{INK}" stroke-width="{f(s*0.03)}"/>'
    for k in range(5):
        xx = x - s * 0.4 + k * s * 0.2
        out += line(f'M{f(xx)},{f(y - s*0.10)} q{f(s*0.06)},{f(-s*0.08)} {f(s*0.12)},0', s * 0.025, '#c99a1e')
    for k in range(3):   # steam
        xx = x - s * 0.25 + k * s * 0.25
        out += line(f'M{f(xx)},{f(y - s*0.25)} q{f(s*0.08)},{f(-s*0.12)} 0,{f(-s*0.24)} q{f(-s*0.08)},{f(-s*0.12)} 0,{f(-s*0.24)}', s * 0.025, '#ffffff', extra='opacity="0.7"')
    return out


def torch_svg(x, y, s, ang, on=True, beam_len=1800):
    """hand torch at (x,y) pointing at angle ang (deg)."""
    r = math.radians(ang)
    out = ''
    if on:
        L = beam_len; w0 = s * 0.25; w1 = L * 0.30
        tip = (x + s * math.cos(r), y + s * math.sin(r))
        nx, ny = -math.sin(r), math.cos(r)
        p = [(tip[0] + nx * w0, tip[1] + ny * w0), (tip[0] + L * math.cos(r) + nx * w1, tip[1] + L * math.sin(r) + ny * w1),
             (tip[0] + L * math.cos(r) - nx * w1, tip[1] + L * math.sin(r) - ny * w1), (tip[0] - nx * w0, tip[1] - ny * w0)]
        out += f'<path d="M{f(p[0][0])},{f(p[0][1])} L{f(p[1][0])},{f(p[1][1])} L{f(p[2][0])},{f(p[2][1])} L{f(p[3][0])},{f(p[3][1])} Z" fill="#fff3b0" opacity="0.28"/>'
    out += f'<g transform="translate({f(x)},{f(y)}) rotate({f(ang)})">'
    out += shape(f'M0,{f(-s*0.12)} L{f(s*0.7)},{f(-s*0.12)} L{f(s)},{f(-s*0.22)} L{f(s)},{f(s*0.22)} L{f(s*0.7)},{f(s*0.12)} L0,{f(s*0.12)} Z', '#c0392b', s * 0.04)
    out += f'<rect x="{f(s*0.96)}" y="{f(-s*0.2)}" width="{f(s*0.06)}" height="{f(s*0.4)}" fill="#fffbe0"/>'
    out += '</g>'
    return out


FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def chalk_card(lines, W=1920, H=1080, seed=0, red_eyes=False, sizes=None):
    """scratchy chalk title card on near-black; seed changes the boil (call with frame//2)."""
    rng = np.random.RandomState(seed)
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    sizes = sizes or [150] * len(lines)
    tot = sum(sz * 1.15 for sz in sizes)
    y = H * (0.36 if red_eyes else 0.5) - tot / 2
    for txt, sz in zip(lines, sizes):
        fnt = ImageFont.truetype(FONT, sz)
        tw = d.textlength(txt, font=fnt)
        x = (W - tw) / 2
        for k in range(14):     # many jittered passes -> chalky strokes
            d.text((x + rng.uniform(-5, 5), y + rng.uniform(-4, 4)), txt, font=fnt, fill=int(rng.uniform(70, 150)))
        y += sz * 1.15
    a = np.asarray(im).astype(np.float32) / 255
    noise = rng.rand(H, W)
    streak = np.asarray(Image.fromarray((rng.rand(H // 4, W // 16) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    a = np.clip(a * 1.6, 0, 1) * ((noise * 0.6 + streak * 0.6) > 0.42)
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
    bg = np.zeros((H, W, 3), np.float32) + np.array([14, 14, 18])
    smoke = np.asarray(Image.fromarray((rng.rand(9, 16) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
    bg += (smoke[..., None] * 22)
    out = bg * (1 - a[..., None]) + np.array([235, 235, 228]) * a[..., None]
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if red_eyes:
        dr = ImageDraw.Draw(img, 'RGBA')
        for side in (-1, 1):
            cx = W / 2 + side * 330; cy = H * 0.74
            top = [(cx + side * (-200 + 400 * t), cy - 95 * math.sin(math.pi * t) + side * 0 + (40 * t - 20)) for t in np.linspace(0, 1, 24)]
            bot = [(cx + side * (200 - 400 * t), cy + 55 * math.sin(math.pi * t) + (20 - 40 * t) * 0.3) for t in np.linspace(0, 1, 24)]
            pts = top + bot
            for g in range(7, 0, -1):
                dr.polygon([(cx + (px - cx) * (1 + g * 0.05), cy + (py - cy) * (1 + g * 0.10)) for px, py in pts], fill=(210, 0, 0, 16))
            dr.polygon(pts, fill=(205, 12, 22, 255), outline=(50, 0, 0, 255))
            dr.ellipse((cx - 5, cy - 16, cx + 5, cy + 12), fill=(25, 0, 0, 255))
    return img
