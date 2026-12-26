"""Screen-space graphics for the v2 sample (1920x1080): phone chat screens, the original good-morning flower 'GIF',
time card, title stamp, forwarded-arrow bursts. All original drawings."""
import math
import numpy as np
from cz3 import INK, f, P, taper

SW, SH = 1920, 1080
FONT = 'DejaVu Sans'


def rr(x, y, w, h, r, fill, stroke=INK, lw=6, extra=''):
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(r)}" fill="{fill}" stroke="{stroke}" stroke-width="{lw}" {extra}/>'


def txt(x, y, s, size, col='#222', weight='bold', anchor='start', extra='', family=FONT):
    return f'<text x="{f(x)}" y="{f(y)}" font-family="{family}" font-size="{f(size)}" font-weight="{weight}" fill="{col}" text-anchor="{anchor}" {extra}>{s}</text>'


def pop(t, t0, d=0.22):
    """scale for a pop-in: 0 -> 1.12 -> 1."""
    u = (t - t0) / d
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    return math.sin(u * math.pi * 0.5) * (1 + 0.12 * math.sin(u * math.pi))


def heart(cx, cy, s, col='#e0475f'):
    return (f'<path d="M{f(cx)},{f(cy + 0.55 * s)} C{f(cx - 1.1 * s)},{f(cy - 0.1 * s)} {f(cx - 0.6 * s)},{f(cy - 0.95 * s)} {f(cx)},{f(cy - 0.35 * s)} '
            f'C{f(cx + 0.6 * s)},{f(cy - 0.95 * s)} {f(cx + 1.1 * s)},{f(cy - 0.1 * s)} {f(cx)},{f(cy + 0.55 * s)} Z" fill="{col}" stroke="{INK}" stroke-width="3"/>')


def phone_frame(inner, title, sub, shake=(0, 0), avatar='#e7a24a'):
    """big phone in the centre of the frame; inner = svg drawn in screen coords inside the screen rect."""
    X, Y, Wd, Ht = 650 + shake[0], 30 + shake[1], 620, 1080
    s = f'<rect width="{SW}" height="{SH}" fill="#2c2440"/>'
    rng = np.random.RandomState(4)
    for _ in range(26):     # soft bokeh dots of the dark room
        s += f'<circle cx="{f(rng.uniform(0, SW))}" cy="{f(rng.uniform(0, SH))}" r="{f(rng.uniform(20, 90))}" fill="#4a3d6a" opacity="{f(rng.uniform(0.15, 0.45))}"/>'
    s += rr(X - 8, Y - 8, Wd + 16, Ht + 40, 70, '#1d1d24', lw=8)
    s += f'<clipPath id="scr"><rect x="{X + 22}" y="{Y + 22}" width="{Wd - 44}" height="{Ht}" rx="46"/></clipPath>'
    s += f'<g clip-path="url(#scr)"><rect x="{X}" y="{Y}" width="{Wd}" height="{Ht + 40}" fill="#efe7da"/>'
    # wallpaper doodles
    for k in range(40):
        x = X + 40 + (k % 5) * 120 + (30 if (k // 5) % 2 else 0); y = Y + 170 + (k // 5) * 120
        s += f'<circle cx="{x}" cy="{y}" r="10" fill="none" stroke="#e0d5c2" stroke-width="4"/>'
    s += inner
    # header bar
    s += f'<rect x="{X}" y="{Y}" width="{Wd}" height="150" fill="#2f7f7c"/>'
    s += f'<circle cx="{X + 105}" cy="{Y + 95}" r="36" fill="{avatar}" stroke="#1b4c4a" stroke-width="4"/>'
    s += txt(X + 160, Y + 92, title, 34, '#ffffff') + txt(X + 160, Y + 128, sub, 22, '#cfe9e6', 'normal')
    s += txt(X + 52, Y + 108, '&#8249;', 60, '#ffffff', 'normal')
    s += '</g>'
    s += f'<rect x="{X + Wd / 2 - 70}" y="{Y + 8}" width="140" height="22" rx="11" fill="#1d1d24"/>'
    return s


def bubble(x, y, w, h, text_lines, mine=False, name=None, ncol='#c0392b', sc=1.0, time=None):
    if sc <= 0:
        return ''
    col = '#d8f3c5' if mine else '#ffffff'
    cx, cy = x + w / 2, y + h / 2
    s = f'<g transform="translate({f(cx)},{f(cy)}) scale({f(sc)}) translate({f(-cx)},{f(-cy)})">'
    s += rr(x, y, w, h, 22, col, '#b9ad99', 3)
    yy = y + 40
    if name:
        s += txt(x + 22, yy, name, 22, ncol); yy += 34
    for ln in text_lines:
        s += txt(x + 22, yy, ln, 28, '#222', 'normal'); yy += 36
    if time:
        s += txt(x + w - 18, y + h - 14, time, 18, '#8a8275', 'normal', 'end')
    return s + '</g>'


def chat_left_group(t, t0):
    """13.3 s.. : family group chat, then 'Bunty left' system line + panic replies."""
    X, Y = 650, 30
    tt = t - t0
    sh = (0, 0)
    inner = ''
    inner += bubble(X + 40, Y + 190, 420, 120, ['Jai Shri Krishna sabko'], name='Mamaji', time='6:02', sc=1)
    inner += bubble(X + 40, Y + 330, 380, 120, ['Lunch mein kya bana?'], name='Mummy', ncol='#8e44ad', time='12:40', sc=1)
    inner += bubble(X + 40, Y + 470, 470, 160, ['Ye video zaroor dekho', 'sabko bhejo!!'], name='Mamaji', time='12:41', sc=1)
    # system pill
    s1 = pop(t, t0 + 1.55, 0.25)
    if s1 > 0:
        cx, cy = X + 310, Y + 690
        inner += f'<g transform="translate({cx},{cy}) scale({f(s1)}) translate({-cx},{-cy})">' + rr(X + 120, Y + 655, 380, 70, 35, '#fbe3c5', '#c08a4a', 3) + \
            txt(cx, Y + 701, 'Bunty left', 30, '#8a4b14', 'bold', 'middle') + '</g>'
        sh = (math.sin(tt * 90) * 6 * max(0, 1 - (tt - 1.55) / 0.4), 0) if tt > 1.55 else (0, 0)
    inner += bubble(X + 40, Y + 760, 300, 110, ['???'], name='Mummy', ncol='#8e44ad', sc=pop(t, t0 + 2.05))
    inner += bubble(X + 40, Y + 890, 420, 110, ['Beta wapas aao'], name='Bua', ncol='#2471a3', sc=pop(t, t0 + 2.4))
    inner += bubble(X + 300, Y + 1010, 260, 90, ['Kyun??'], name='Papa', ncol='#1e8449', sc=pop(t, t0 + 2.7))
    return phone_frame(inner, 'Sharma Parivaar', '48 members', sh)


def flower(cx, cy, R, t, glow=True):
    """original animated flower: two rings of petals rotating opposite ways, pulsing glow, sparkles."""
    s = ''
    if glow:
        g = 0.55 + 0.25 * math.sin(t * 6)
        s += f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(R * 1.45)}" fill="url(#glow)" opacity="{f(g)}"/>'
    for ring, (n, rl, col, col2, sp) in enumerate(((10, 1.0, '#ff5fa2', '#d63a7f', 0.35), (8, 0.68, '#ffb347', '#e98a1e', -0.6))):
        a0 = t * sp
        for k in range(n):
            a = a0 + k * 2 * math.pi / n
            px, py = cx + math.cos(a) * R * rl * 0.55, cy + math.sin(a) * R * rl * 0.55
            s += (f'<ellipse cx="{f(px)}" cy="{f(py)}" rx="{f(R * rl * 0.52)}" ry="{f(R * rl * 0.22)}" transform="rotate({f(math.degrees(a))},{f(px)},{f(py)})" '
                  f'fill="{col}" stroke="{col2}" stroke-width="4"/>')
    s += f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(R * 0.26)}" fill="#ffe14d" stroke="#d9a400" stroke-width="5"/>'
    rng = np.random.RandomState(9)
    for k in range(14):
        a = rng.uniform(0, 2 * math.pi); r = R * rng.uniform(0.9, 1.5)
        ph = (t * 2.2 + rng.uniform(0, 1)) % 1.0
        sz = R * 0.10 * math.sin(ph * math.pi)
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        s += f'<path d="M{f(x)},{f(y - sz)} L{f(x + sz * 0.25)},{f(y - sz * 0.25)} L{f(x + sz)},{f(y)} L{f(x + sz * 0.25)},{f(y + sz * 0.25)} L{f(x)},{f(y + sz)} L{f(x - sz * 0.25)},{f(y + sz * 0.25)} L{f(x - sz)},{f(y)} L{f(x - sz * 0.25)},{f(y - sz * 0.25)} Z" fill="#fff6b0"/>'
    return s


DEFS = ('<defs><radialGradient id="glow"><stop offset="0" stop-color="#fff7c2" stop-opacity="1"/><stop offset="1" stop-color="#fff7c2" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="pglow"><stop offset="0" stop-color="#cfefff" stop-opacity="0.75"/><stop offset="1" stop-color="#cfefff" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff2a8"/><stop offset="1" stop-color="#e3a21a"/></linearGradient></defs>')


def chat_flower(t, t0, text_t=None):
    X, Y = 650, 30
    inner = ''
    sc = pop(t, t0 + 0.1, 0.3)
    cx, cy = X + 300, Y + 520
    if sc > 0:
        inner += f'<g transform="translate({cx},{cy}) scale({f(sc)}) translate({-cx},{-cy})">'
        inner += rr(X + 40, Y + 200, 520, 700, 26, '#ffffff', '#b9ad99', 3)
        inner += txt(X + 64, Y + 244, 'Mamaji', 24, '#c0392b')
        inner += f'<rect x="{X + 64}" y="{Y + 262}" width="472" height="560" rx="12" fill="#3a1f4f"/>'
        inner += flower(cx, Y + 500, 175, t)
        if text_t is not None and t >= text_t:
            s2 = pop(t, text_t, 0.25)
            tx, ty = cx, Y + 760
            inner += f'<g transform="translate({tx},{ty}) scale({f(s2)}) translate({-tx},{-ty})">'
            inner += txt(tx, ty - 22, 'Good Morning', 58, 'url(#gold)', 'bold', 'middle', 'stroke="#5b2a00" stroke-width="3" font-style="italic"', 'DejaVu Serif')
            inner += txt(tx, ty + 42, 'Bhai', 64, 'url(#gold)', 'bold', 'middle', 'stroke="#5b2a00" stroke-width="3" font-style="italic"', 'DejaVu Serif')
            inner += '</g>'
        inner += txt(X + 540, Y + 880, '5:47 AM', 20, '#8a8275', 'normal', 'end')
        inner += '</g>'
    return DEFS + phone_frame(inner, 'Mamaji', 'online', avatar='#c9c4bd')


def title_stamp(t, t0, text, x=960, y=170, col='#e8b43a'):
    s = pop(t, t0, 0.18)
    if s <= 0:
        return ''
    k = 1 + 1.4 * max(0, 1 - (t - t0) / 0.12)
    sc = s * k if t - t0 < 0.12 else s
    ang = -4
    w = 36 * len(text) + 90
    out = f'<g transform="translate({x},{y}) rotate({ang}) scale({f(sc)})">'
    out += rr(-w / 2 + 10, -48 + 10, w, 100, 14, '#000', 'none', 0, 'opacity="0.25"')
    out += rr(-w / 2, -48, w, 100, 14, col, INK, 7)
    out += txt(0, 22, text, 62, '#2a1e24', 'bold', 'middle')
    return out + '</g>'


def fwd_arrow(x, y, ang, sc, op=1.0):
    pts = [(-60, -16), (20, -16), (20, -38), (70, 0), (20, 38), (20, 16), (-60, 16)]
    ca, sa = math.cos(ang), math.sin(ang)
    q = [(x + (px * ca - py * sa) * sc, y + (px * sa + py * ca) * sc) for px, py in pts]
    return f'<path d="{P(q)}" fill="#3fb47c" stroke="{INK}" stroke-width="5" stroke-linejoin="round" opacity="{f(op)}"/>'


def fwd_burst(t, t0, x, y, n=6, life=0.9, every=0.35, until=None):
    """repeated 'forwarded' arrows flying out of (x,y)."""
    out = ''
    k = 0
    tt = t0
    while tt <= t and (until is None or tt < until):
        age = t - tt
        if age < life:
            for j in range(n):
                a = -0.75 + j * 1.2 / (n - 1) + 0.12 * math.sin(k * 1.7)
                d = 40 + age * 900
                out += fwd_arrow(x + math.cos(a) * d, y + math.sin(a) * d, a, 0.55 + 0.4 * age, max(0, 1 - age / life))
        tt += every; k += 1
    return out


def ping_bubbles(t, t0, x, y, items, every=0.45):
    """incoming 'breaking news' message chips flying into the phone at (x,y)."""
    out = ''
    for k, s in enumerate(items):
        ts = t0 + k * every
        age = t - ts
        if 0 <= age < 0.9:
            u = min(1, age / 0.55)
            e = 1 - (1 - u) ** 3
            sx, sy = x - 900 + (k % 2) * 200, y - 380 + (k % 3) * 160
            cx, cy = sx + (x - sx) * e, sy + (y - sy) * e
            sc = 1.0 - 0.7 * max(0, (age - 0.55) / 0.35)
            w = 22 * len(s) + 60
            out += f'<g transform="translate({f(cx)},{f(cy)}) scale({f(sc)})">' + rr(-w / 2, -36, w, 72, 30, '#ffffff', INK, 5) + \
                txt(0, 12, s, 30, '#c0392b', 'bold', 'middle') + '</g>'
    return out


def zzz(t, x, y, s=1.0):
    out = ''
    for k in range(3):
        ph = (t * 0.6 + k / 3) % 1.0
        out += txt(x + ph * 120 * s + k * 10, y - ph * 200 * s, 'z', (40 + 30 * ph) * s, '#e8ecff', 'bold', 'middle', f'opacity="{f(math.sin(ph * math.pi))}" stroke="#2a1e24" stroke-width="2"')
    return out


def buzz_lines(x, y, t, s=1.0):
    out = ''
    for side in (-1, 1):
        for k in range(2):
            r = (40 + k * 26 + 8 * math.sin(t * 40)) * s
            out += f'<path d="M{f(x + side * r)},{f(y - r * 0.5)} Q{f(x + side * (r + 14 * s))},{f(y)} {f(x + side * r)},{f(y + r * 0.5)}" fill="none" stroke="#ffe8a0" stroke-width="{f(6 * s)}" stroke-linecap="round"/>'
    return out
