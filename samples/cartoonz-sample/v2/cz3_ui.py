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


def title_stamp(t, t0, text, x=960, y=170, col='#e8b43a', fs=62):
    s = pop(t, t0, 0.18)
    if s <= 0:
        return ''
    k = 1 + 1.4 * max(0, 1 - (t - t0) / 0.12)
    sc = s * k if t - t0 < 0.12 else s
    ang = -4
    w = fs * 0.66 * len(text) + 90
    out = f'<g transform="translate({x},{y}) rotate({ang}) scale({f(sc)})">'
    out += rr(-w / 2 + 10, -48 + 10, w, 100, 14, '#000', 'none', 0, 'opacity="0.25"')
    out += rr(-w / 2, -48, w, 100, 14, col, INK, 7)
    out += txt(0, fs * 0.35, text, fs, '#2a1e24', 'bold', 'middle')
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


def ping_from(t, t0, sx0, sy0, x, y, items, every=0.45):
    """news chips flying from a source point (e.g. a globe) into the phone at (x,y)."""
    out = ''
    for k, s in enumerate(items):
        ts = t0 + k * every
        age = t - ts
        if 0 <= age < 0.8:
            u = min(1, age / 0.6); e = u * u * (3 - 2 * u)
            arc = math.sin(e * math.pi) * (-120 - 40 * (k % 3))
            cx, cy = sx0 + (x - sx0) * e, sy0 + (y - sy0) * e + arc
            sc = 0.4 + 0.6 * math.sin(min(1, age / 0.15) * math.pi / 2) - 0.6 * max(0, (age - 0.6) / 0.2)
            w = 22 * len(s) + 60
            out += f'<g transform="translate({f(cx)},{f(cy)}) scale({f(max(0.05, sc))})">' + rr(-w / 2, -36, w, 72, 30, '#ffffff', INK, 5) + \
                txt(0, 12, s, 30, '#c0392b', 'bold', 'middle') + '</g>'
    return out


def globe(t, cx, cy, R, pop_t=None):
    sc = 1.0 if pop_t is None else pop(t, pop_t, 0.3)
    if sc <= 0:
        return ''
    s = f'<g transform="translate({f(cx)},{f(cy)}) scale({f(sc)})">'
    s += f'<circle cx="0" cy="0" r="{f(R * 1.25)}" fill="url(#glow)" opacity="0.6"/>'
    s += f'<clipPath id="gl"><circle cx="0" cy="0" r="{f(R)}"/></clipPath><circle cx="0" cy="0" r="{f(R)}" fill="#3f8fd2" stroke="{INK}" stroke-width="7"/>'
    s += '<g clip-path="url(#gl)">'
    off = (t * 0.25) % 1.0
    blobs = [(-0.5, -0.35, 0.35, 0.22), (0.1, -0.1, 0.28, 0.38), (0.55, 0.35, 0.3, 0.2), (-0.2, 0.5, 0.25, 0.15), (0.8, -0.5, 0.2, 0.15)]
    for rep in (-2, -1, 0):
        for bx, by, rx, ry in blobs:
            x = (bx + (off + rep) * 2.0) * R
            s += f'<ellipse cx="{f(x)}" cy="{f(by * R)}" rx="{f(rx * R)}" ry="{f(ry * R)}" fill="#5cb85c" stroke="#2f6f2f" stroke-width="4"/>'
    s += f'<ellipse cx="{f(-0.35 * R)}" cy="{f(-0.4 * R)}" rx="{f(0.3 * R)}" ry="{f(0.18 * R)}" fill="#ffffff" opacity="0.25"/></g>'
    s += f'<ellipse cx="0" cy="0" rx="{f(R * 1.35)}" ry="{f(R * 0.35)}" fill="none" stroke="#e8b43a" stroke-width="8" transform="rotate(-18)"/>'
    s += txt(0, R + 70, 'DUNIYA KI KHABAR', 40, '#ffffff', 'bold', 'middle', f'stroke="{INK}" stroke-width="2"')
    return s + '</g>'


def siren_tint(t, t0, rate=4.0, a=0.20):
    if t < t0:
        return ''
    red = int((t - t0) * rate) % 2 == 0
    col = '#ff2a2a' if red else '#2a5bff'
    return f'<rect width="{SW}" height="{SH}" fill="{col}" opacity="{a}"/>'


def chip(t, t0, x, y, text, col='#8a4b14', bg='#fbe3c5', size=34):
    s = pop(t, t0, 0.2)
    if s <= 0:
        return ''
    w = size * 0.62 * len(text) + 60
    return (f'<g transform="translate({f(x)},{f(y)}) scale({f(s)}) rotate({f(-4 + 8 * ((hash(text) % 3) / 2))})">' + rr(-w / 2, -40, w, 80, 40, bg, INK, 5) +
            txt(0, 12, text, size, col, 'bold', 'middle') + '</g>')


def news_banner(t, t0):
    """TV-news style 'BREAKING' graphic (original)."""
    s = pop(t, t0, 0.25)
    if s <= 0:
        return ''
    out = f'<g transform="translate(0,{f((1 - s) * 260)})">'
    out += rr(80, 760, 430, 92, 6, '#d62c2c', INK, 6) + txt(295, 823, 'BREAKING NEWS', 46, '#ffffff', 'bold', 'middle')
    out += rr(80, 852, 1760, 118, 6, '#ffd23f', INK, 6) + txt(960, 932, 'SUBAH HO GAYI HAI !!', 76, '#2a1e24', 'bold', 'middle')
    tk = 'Suraj nikal aaya  •  Murga bol chuka  •  Sabko phool bhejna anivarya  •  '
    x = 1840 - ((t - t0) * 260) % 1500
    out += f'<clipPath id="tk"><rect x="80" y="970" width="1760" height="62"/></clipPath><rect x="80" y="970" width="1760" height="62" fill="#1d2b4a" stroke="{INK}" stroke-width="5"/>'
    out += f'<g clip-path="url(#tk)">' + txt(x, 1012, tk * 2, 32, '#ffffff', 'normal') + '</g>'
    return out + '</g>'


def sun_window(t, t0, x0=660, y0=340, w=540, h=640):
    """world-space: a cartoon sun rising inside the bedroom window glass."""
    u = min(1.0, max(0.0, (t - t0) / 1.6)); e = u * u * (3 - 2 * u)
    cy = y0 + h * 0.95 - e * h * 0.55
    s = f'<clipPath id="wn"><rect x="{x0}" y="{y0}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#wn)">'
    s += f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#ffb86b" opacity="{f(0.75 * e)}"/>'
    cx = x0 + w * 0.5
    for k in range(10):
        a = k * math.pi / 5 + t * 0.6
        s += f'<path d="M{f(cx + math.cos(a) * 120)},{f(cy + math.sin(a) * 120)} L{f(cx + math.cos(a) * 190)},{f(cy + math.sin(a) * 190)}" stroke="#ffe14d" stroke-width="18" stroke-linecap="round"/>'
    s += f'<circle cx="{f(cx)}" cy="{f(cy)}" r="100" fill="#ffd23f" stroke="{INK}" stroke-width="7"/>'
    s += f'<path d="M{f(cx - 40)},{f(cy - 10)} q12,-14 24,0 M{f(cx + 16)},{f(cy - 10)} q12,-14 24,0 M{f(cx - 34)},{f(cy + 30)} q34,30 68,0" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
    s += f'<path d="M{x0},{y0 + h * 0.75} L{x0 + 160},{y0 + h * 0.66} L{x0 + 340},{y0 + h * 0.74} L{x0 + w},{y0 + h * 0.63} L{x0 + w},{y0 + h} L{x0},{y0 + h} Z" fill="#163a2a" stroke="{INK}" stroke-width="5"/>'
    return s + '</g>'


def chat_forward(t, t0):
    """'check' vs 'forward': the thumb skips the check and hits FORWARD; counter climbs."""
    X, Y = 650, 30
    inner = bubble(X + 40, Y + 200, 540, 200, ['CHAND PE CHAI KI', 'DUKAAN KHUL GAYI!!', '100% sach, sabko bhejo'], name='Unknown forward', ncol='#7f8c8d', time='6:10')
    press = t0 + 0.75
    # buttons
    gone = min(1.0, max(0.0, (t - press - 0.1) / 0.35))
    cy = Y + 520 + gone * 600
    inner += f'<g opacity="{f(1 - gone)}" transform="rotate({f(gone * 35)},{X + 180},{f(cy)})">' + rr(X + 60, cy - 50, 240, 100, 30, '#c7c1b6', INK, 5) + \
        txt(X + 180, cy + 12, 'Check karo', 32, '#5d564c', 'bold', 'middle') + '</g>'
    sc = 1.0 + (0.15 * math.sin(min(1, max(0, (t - press) / 0.25)) * math.pi))
    inner += f'<g transform="translate({X + 450},{Y + 520}) scale({f(sc)})">' + rr(-140, -60, 280, 120, 36, '#2fb35a', INK, 6) + \
        txt(0, 16, 'FORWARD', 44, '#ffffff', 'bold', 'middle') + '</g>'
    if t >= press:
        n = min(48, int(1 + (t - press) * 40))
        inner += rr(X + 60, Y + 640, 500, 90, 20, '#ffffff', '#b9ad99', 3) + txt(X + 310, Y + 700, f'Forwarded to {n} groups', 34, '#1e8449', 'bold', 'middle')
        inner += fwd_burst(t, press, X + 450, Y + 500, n=5, life=0.7, every=0.3)
    # macro insert: the thumb enters from the bottom frame edge attached to an out-of-frame hand; its pad lands ON the
    # FORWARD button centre (1100, 550) and the UI changes only after that contact frame
    u = min(1.0, max(0.0, (t - t0) / 0.6)); e = u * u * (3 - 2 * u)
    ty = 1300 - e * 738                     # tip at ty - 10 -> 552 at rest on the button
    sq = 0.96 if press <= t < press + 0.15 else 1.0
    if t > press + 0.5:
        ty += (t - press - 0.5) * 1100
    thumb = (f'<g transform="translate({X + 452},{f(ty)}) rotate(-10) scale({f(sq)})">'
             f'<ellipse cx="90" cy="640" rx="230" ry="260" fill="#c3875a" stroke="{INK}" stroke-width="7"/>'
             f'<path d="M-62,520 L-62,60 Q-62,-10 0,-10 Q62,-10 62,60 L62,520 Z" fill="#c3875a" stroke="{INK}" stroke-width="7"/>'
             f'<path d="M-34,36 Q0,10 34,36 L34,86 Q0,104 -34,86 Z" fill="#e8c9a6" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M-40,250 Q0,270 40,250" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round"/></g>')
    if press <= t < press + 0.25:          # contact ring on the button
        k = (t - press) / 0.25
        thumb = f'<circle cx="{X + 450}" cy="{Y + 520}" r="{f(60 + 90 * k)}" fill="none" stroke="#2fb35a" stroke-width="{f(10 * (1 - k) + 1)}" opacity="{f(1 - k)}"/>' + thumb
    return phone_frame(inner, 'Mamaji', 'typing...', avatar='#c9c4bd') + thumb
