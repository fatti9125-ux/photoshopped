"""Screen-space graphics for the 3-min episode (1920x1080). All original drawings, no fonts beyond DejaVu."""
import math
import numpy as np
from cz3 import INK, f, P, taper
from cz3_ui import rr, txt, pop, phone_frame, bubble, flower, DEFS, fwd_arrow, globe

SW, SH = 1920, 1080


def emoji_think(cx, cy, R):
    """original 'thinking' face: yellow disc, one raised brow, side-eye, flat mouth, hand at the chin."""
    s = f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(R)}" fill="#ffcc33" stroke="{INK}" stroke-width="{f(R * 0.07)}"/>'
    s += f'<ellipse cx="{f(cx - R * 0.33)}" cy="{f(cy - R * 0.12)}" rx="{f(R * 0.10)}" ry="{f(R * 0.15)}" fill="{INK}"/>'
    s += f'<ellipse cx="{f(cx + R * 0.33)}" cy="{f(cy - R * 0.16)}" rx="{f(R * 0.10)}" ry="{f(R * 0.15)}" fill="{INK}"/>'
    s += taper([(cx - R * 0.55, cy - R * 0.42), (cx - R * 0.20, cy - R * 0.38)], R * 0.08)
    s += taper([(cx + R * 0.15, cy - R * 0.50), (cx + R * 0.35, cy - R * 0.62), (cx + R * 0.58, cy - R * 0.52)], R * 0.08)
    s += taper([(cx - R * 0.30, cy + R * 0.40), (cx + R * 0.32, cy + R * 0.30)], R * 0.08)
    s += f'<path d="M{f(cx - R * 0.55)},{f(cy + R * 0.95)} q{f(R * 0.10)},{f(-R * 0.45)} {f(R * 0.55)},{f(-R * 0.42)} q{f(R * 0.25)},{f(R * 0.05)} {f(R * 0.10)},{f(R * 0.20)} ' \
         f'l{f(-R * 0.25)},{f(R * 0.05)} q{f(-R * 0.10)},{f(R * 0.30)} {f(-R * 0.40)},{f(R * 0.30)} Z" fill="#f2b51f" stroke="{INK}" stroke-width="{f(R * 0.06)}"/>'
    return s


def wave_bars(x, y, w, h, prog, n=34, seed=5):
    rng = np.random.RandomState(seed); s = ''
    for k in range(n):
        hh = h * (0.25 + 0.75 * abs(math.sin(k * 0.9) * rng.uniform(0.5, 1)))
        col = '#2f7f7c' if k / n < prog else '#b9b2a4'
        s += f'<rect x="{f(x + k * w / n)}" y="{f(y - hh / 2)}" width="{f(w / n * 0.6)}" height="{f(hh)}" rx="3" fill="{col}"/>'
    return s


def voice_bubble(x, y, w, prog, dur_txt, name='Bua', sc=1.0, play=False):
    if sc <= 0:
        return ''
    h = 150; cx, cy = x + w / 2, y + h / 2
    s = f'<g transform="translate({f(cx)},{f(cy)}) scale({f(sc)}) translate({f(-cx)},{f(-cy)})">' + rr(x, y, w, h, 24, '#ffffff', '#b9ad99', 3)
    s += txt(x + 24, y + 38, name, 22, '#2471a3')
    s += f'<circle cx="{x + 60}" cy="{y + 92}" r="30" fill="#2f7f7c"/>'
    s += (f'<rect x="{x + 48}" y="{y + 78}" width="9" height="28" fill="#fff"/><rect x="{x + 63}" y="{y + 78}" width="9" height="28" fill="#fff"/>' if play else
          f'<path d="M{x + 50},{y + 76} L{x + 76},{y + 92} L{x + 50},{y + 108} Z" fill="#fff"/>')
    s += wave_bars(x + 110, y + 92, w - 260, 46, prog)
    s += f'<circle cx="{f(x + 110 + (w - 260) * prog)}" cy="{y + 92}" r="11" fill="#2f7f7c"/>'
    s += txt(x + w - 30, y + 100, dur_txt, 30, '#555', 'bold', 'end')
    return s + '</g>'


def chat(t, msgs, title='Sharma Parivaar', sub='48 members', shake=(0, 0), avatar='#e7a24a', extra=''):
    """msgs: list of (t_appear, kind, payload).  kinds: text(name, lines, mine, col), flower(name, col), emoji(name), voice(name, prog_fn, dur),
    warn(name, lines).  Stacks upward like a real chat (newest at the bottom)."""
    X, Y = 650, 30
    shown = [m for m in msgs if t >= m[0]]
    items = []
    for ta, kind, p in shown:
        h = {'text': 60 + 36 * len(p.get('lines', [])) + (34 if p.get('name') else 0), 'flower': 300, 'emoji': 190, 'voice': 150,
             'warn': 90 + 38 * len(p.get('lines', []))}[kind]
        items.append((ta, kind, p, h))
    bottom = Y + 1010
    y = bottom
    inner = ''
    for ta, kind, p, h in reversed(items):
        y -= h + 18
        if y + h < Y + 150:
            break
        sc = pop(t, ta, 0.22)
        mine = p.get('mine', False)
        w = p.get('w', 460 if kind != 'voice' else 540)
        x = X + 560 - w if mine else X + 40
        if kind == 'text':
            inner += bubble(x, y, w, h, p['lines'], mine, p.get('name'), p.get('col', '#c0392b'), sc, p.get('time'))
        elif kind == 'flower':
            cx, cy = x + w / 2, y + h / 2
            inner += f'<g transform="translate({f(cx)},{f(cy)}) scale({f(sc)}) translate({f(-cx)},{f(-cy)})">' + rr(x, y, w, h, 22, '#d8f3c5' if mine else '#ffffff', '#b9ad99', 3)
            inner += txt(x + 22, y + 36, p.get('name', ''), 22, p.get('col', '#c0392b'))
            inner += f'<rect x="{x + 22}" y="{y + 50}" width="{w - 44}" height="{h - 70}" rx="12" fill="#3a1f4f"/>' + flower(x + w / 2, y + h / 2 + 18, 95, t + ta) + '</g>'
        elif kind == 'emoji':
            cx, cy = x + w / 2, y + h / 2
            inner += f'<g transform="translate({f(cx)},{f(cy)}) scale({f(sc)}) translate({f(-cx)},{f(-cy)})">' + rr(x, y, w, h, 22, '#d8f3c5' if mine else '#ffffff', '#b9ad99', 3)
            inner += emoji_think(x + w / 2, y + h / 2 + 4, 70) + '</g>'
        elif kind == 'voice':
            inner += voice_bubble(x, y, w, p['prog'](t), p['dur'], p.get('name', 'Bua'), sc, p.get('play', False))
        elif kind == 'warn':
            cx, cy = x + w / 2, y + h / 2
            inner += f'<g transform="translate({f(cx)},{f(cy)}) scale({f(sc)}) translate({f(-cx)},{f(-cy)})">' + rr(x, y, w, h, 22, '#ffe3e0', '#d23a2e', 5)
            inner += txt(x + 22, y + 38, p.get('name', ''), 22, p.get('col', '#c0392b'))
            yy = y + 82
            for ln in p['lines']:
                inner += txt(x + 22, yy, ln, 30, '#b0201a'); yy += 38
            inner += '</g>'
        if p.get('label') and t >= ta:
            inner += txt(x + 22, y + h + 2 + 14, p['label'], 18, '#8a8275', 'normal', 'start', 'font-style="italic"')
    return DEFS + phone_frame(inner + extra, title, sub, shake, avatar)


def fwd_label(x, y, size, col='#8a8275'):
    """'>> Forwarded many times' label: double-arrow glyph drawn, not a font char."""
    s = ''
    for k in range(2):
        ax = x + k * size * 0.45
        s += f'<path d="M{f(ax)},{f(y - size * 0.62)} L{f(ax + size * 0.42)},{f(y - size * 0.32)} L{f(ax)},{f(y - size * 0.02)}" fill="none" stroke="{col}" stroke-width="{f(size * 0.12)}" stroke-linejoin="round" stroke-linecap="round"/>'
    return s + txt(x + size * 1.05, y, 'Forwarded many times', size, col, 'normal', 'start', 'font-style="italic"')


def forwarded_zoom(t, t0, t_big):
    """macro push-in onto the tiny label under the warning bubble; at t_big it slams full size with a red horror vignette."""
    u = min(1.0, max(0.0, (t - t0) / (t_big - t0)))
    e = u * u * (3 - 2 * u)
    z = 1.0 + e * 2.4
    cx, cy = 960, 560
    body = rr(560, 330, 800, 300, 30, '#ffe3e0', '#d23a2e', 6) + txt(600, 400, 'Mamaji', 34, '#c0392b')
    body += txt(600, 470, '10 logon ko bhejo', 46, '#b0201a') + txt(600, 530, 'warna phone BAND!!', 46, '#b0201a')
    body += fwd_label(600, 690, 30)
    s = f'<rect width="{SW}" height="{SH}" fill="#efe7da"/>'
    for k in range(40):
        s += f'<circle cx="{(k % 8) * 260 + 60}" cy="{(k // 8) * 240 + 60}" r="14" fill="none" stroke="#e0d5c2" stroke-width="5"/>'
    tx, ty = 820, 678        # zoom target = the label
    s += f'<g transform="translate({cx},{cy}) scale({f(z)}) translate({f(-(cx + (tx - cx) * e))},{f(-(cy + (ty - cy) * e))})">{body}</g>'
    dark = 0.15 + 0.45 * e
    s += f'<rect width="{SW}" height="{SH}" fill="url(#vig)" opacity="{f(dark)}"/>'
    if t >= t_big:
        k = t - t_big
        s += f'<rect width="{SW}" height="{SH}" fill="#14020a"/>'
        jx = math.sin(k * 80) * 10 * max(0, 1 - k / 0.4)
        sc = 1.0 + 0.6 * max(0, 1 - k / 0.12)
        s += f'<rect width="{SW}" height="{SH}" fill="url(#vig2)"/>'
        s += f'<g transform="translate({f(960 + jx)},560) scale({f(sc)})">' + fwd_label(-560, 40, 96, '#ff4a3d') + '</g>'
        if k < 0.1:
            s += f'<rect width="{SW}" height="{SH}" fill="#ffffff" opacity="{f(0.8 * (1 - k / 0.1))}"/>'
    return '<defs><radialGradient id="vig"><stop offset="0.45" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#1a0004" stop-opacity="1"/></radialGradient>' \
        '<radialGradient id="vig2"><stop offset="0" stop-color="#5a0d14"/><stop offset="1" stop-color="#14020a"/></radialGradient></defs>' + s


def envelope(cx, cy, s, ang, dizzy=0.0, t=0.0):
    """the forwarded message as a little envelope character; dizzy>0 = spiral eyes + wobble."""
    g = f'<g transform="translate({f(cx)},{f(cy)}) rotate({f(ang)}) scale({f(s)})">'
    g += f'<rect x="-70" y="-48" width="140" height="96" rx="10" fill="#fdf6e3" stroke="{INK}" stroke-width="7"/>'
    g += f'<path d="M-70,-44 L0,10 L70,-44" fill="none" stroke="{INK}" stroke-width="6"/>'
    for ex in (-26, 26):
        if dizzy > 0.5:
            pts = [(ex + math.cos(a + t * 9) * a * 2.2, 18 + math.sin(a + t * 9) * a * 2.2) for a in np.linspace(0, 4.5, 16)]
            g += taper(pts, 4)
        else:
            g += f'<ellipse cx="{ex}" cy="18" rx="10" ry="13" fill="#fff" stroke="{INK}" stroke-width="4"/><circle cx="{ex + 2}" cy="20" r="4" fill="{INK}"/>'
    g += taper([(-14, 40), (0, 46 if dizzy < 0.5 else 36), (14, 40)], 4)
    for k in range(2):
        g += f'<path d="M{50 + k * 18},-70 l14,-10 l-4,16 Z" fill="#2f7f7c"/>'
    return g + '</g>'


def journey(t, t0):
    """84.3-89.4: the message hops phone to phone around the globe, gets dizzy, ends between SACH? and JHOOTH? signs."""
    tt = t - t0
    s = f'<rect width="{SW}" height="{SH}" fill="#1f2a44"/>'
    rng = np.random.RandomState(2)
    for _ in range(60):
        s += f'<circle cx="{f(rng.uniform(0, SW))}" cy="{f(rng.uniform(0, SH))}" r="{f(rng.uniform(1.5, 4))}" fill="#dfe6ff" opacity="0.7"/>'
    s += globe(t, 960, 560, 300)
    phones = [(960 + 470 * math.cos(a), 560 + 300 * math.sin(a)) for a in np.linspace(-math.pi * 0.9, math.pi * 1.1, 9)]
    for k, (px, py) in enumerate(phones):
        lit = tt > k * 0.42
        s += rr(px - 34, py - 58, 68, 116, 14, '#2d3140', INK, 5) + f'<rect x="{f(px - 24)}" y="{f(py - 46)}" width="48" height="88" rx="6" fill="{"#bfe9ff" if lit else "#4a5266"}"/>'
    hop = min(len(phones) - 1.001, tt / 0.42)
    i = int(hop); u = hop - i
    if tt < 3.8:
        (x0, y0), (x1, y1) = phones[i], phones[i + 1]
        x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u - 120 * math.sin(u * math.pi)
        s += envelope(x, y, 0.9, math.sin(t * 8) * 25 * min(1, tt / 2), dizzy=1.0 if tt > 2.2 else 0.0, t=t)
    else:
        k = tt - 3.8
        s += f'<rect width="{SW}" height="{SH}" fill="#1f2a44" opacity="{f(min(0.8, k * 3))}"/>'
        for sx, word, col in ((520, 'SACH?', '#2e9e5b'), (1400, 'JHOOTH?', '#d23a2e')):
            sc = pop(t, t0 + 3.85 + (0 if sx < 960 else 0.15), 0.25)
            s += f'<g transform="translate({sx},560) scale({f(sc)})">' + taper([(0, 0), (0, 300)], 22, '#6e4a2e') + rr(-200, -110, 400, 140, 20, col, INK, 7) + txt(0, -16, word, 64, '#fff', 'bold', 'middle') + '</g>'
        s += envelope(960 + math.sin(t * 5) * 30, 600, 1.4, math.sin(t * 6) * 18, dizzy=1.0, t=t)
        s += txt(960 + math.sin(t * 5) * 30, 450, '?', 120, '#ffe14d', 'bold', 'middle')
    return s


def izzat_meter(t, t0, x, y, drop_t):
    """'IZZAT' bar above Bunty: full, then drains to 50% with a crack and a sad trombone moment."""
    sc = pop(t, t0, 0.25)
    if sc <= 0:
        return ''
    u = min(1.0, max(0.0, (t - drop_t) / 0.9))
    lvl = 1.0 - 0.5 * (u * u * (3 - 2 * u))
    w, h = 520, 70
    s = f'<g transform="translate({x},{y}) scale({f(sc)})">'
    s += txt(0, -60, 'IZZAT', 54, '#fff', 'bold', 'middle', f'stroke="{INK}" stroke-width="3"')
    s += rr(-w / 2, -h / 2, w, h, 35, '#3a2a2a', INK, 6)
    col = '#2ecc71' if lvl > 0.75 else '#f39c12'
    s += f'<rect x="{f(-w / 2 + 8)}" y="{f(-h / 2 + 8)}" width="{f((w - 16) * lvl)}" height="{h - 16}" rx="27" fill="{col}"/>'
    s += txt(0, 14, f'{int(round(lvl * 100))}%', 40, '#fff', 'bold', 'middle', f'stroke="{INK}" stroke-width="2"')
    if u >= 1.0:
        s += taper([(0, -h / 2), (14, -8), (-8, 6), (10, h / 2)], 6)
    return s + '</g>'


def thought(t, t0, x, y, hx, hy, content, w=460, h=330, t1=None):
    """cloud bubble with 3 trailing circles to the thinker's head (hx, hy); content = svg drawn around (0,0)."""
    sc = pop(t, t0, 0.3)
    if t1 is not None and t > t1:
        sc *= max(0.0, 1 - (t - t1) / 0.2)
    if sc <= 0:
        return ''
    s = ''
    for k in range(3):
        u = (k + 1) / 4
        cx, cy = hx + (x - hx) * u, hy + (y - hy) * u + 10 * math.sin(t * 3 + k)
        s += f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f((10 + 10 * k) * sc)}" fill="#ffffff" stroke="{INK}" stroke-width="5"/>'
    bob = 8 * math.sin(t * 2.2)
    g = f'<g transform="translate({f(x)},{f(y + bob)}) scale({f(sc)})">'
    for k in range(10):
        a = k * 2 * math.pi / 10
        g += f'<circle cx="{f(math.cos(a) * w * 0.40)}" cy="{f(math.sin(a) * h * 0.38)}" r="{f(h * 0.22)}" fill="#ffffff" stroke="{INK}" stroke-width="6"/>'
    g += f'<ellipse cx="0" cy="0" rx="{f(w * 0.44)}" ry="{f(h * 0.40)}" fill="#ffffff"/>' + content + '</g>'
    return s + g


def wifi_off(t):
    s = ''
    for k, r in enumerate((90, 60, 30)):
        s += f'<path d="M{-r},{-r * 0.2 + 30} A{r},{r} 0 0 1 {r},{-r * 0.2 + 30}" fill="none" stroke="#2f7f7c" stroke-width="16" stroke-linecap="round"/>'
    s += '<circle cx="0" cy="40" r="12" fill="#2f7f7c"/>'
    s += taper([(-90, -60), (90, 80)], 18, '#d23a2e')
    return f'<g transform="translate(-110,-10)">{s}</g>' + envelope(120, 0, 0.75, math.sin(t * 4) * 10) + txt(120, -70, '?', 80, '#d23a2e', 'bold', 'middle')


def laddoo_box(t):
    s = rr(-150, -40, 300, 120, 14, '#e74c3c', INK, 6) + rr(-160, -60, 320, 40, 10, '#c0392b', INK, 6)
    for k in range(4):
        s += f'<circle cx="{-105 + k * 70}" cy="-80" r="34" fill="#f5a623" stroke="{INK}" stroke-width="5"/>'
    rng = np.random.RandomState(3)
    for k in range(16):
        a = rng.uniform(0, 6.28); r = 130 + 30 * math.sin(t * 3 + k)
        s += f'<rect x="{f(math.cos(a) * r)}" y="{f(math.sin(a) * r * 0.7 - 40)}" width="14" height="8" fill="{["#f1c40f", "#e84393", "#00b894"][k % 3]}" transform="rotate({f(k * 40 + t * 90)} {f(math.cos(a) * r)} {f(math.sin(a) * r * 0.7 - 40)})"/>'
    return s + txt(0, 120, 'KHUSHKHABRI?', 40, '#c0392b', 'bold', 'middle')


def secret_chest(t):
    s = rr(-150, -30, 300, 130, 14, '#8a5a3a', INK, 6) + f'<path d="M-150,-30 Q0,-150 150,-30 Z" fill="#a0693f" stroke="{INK}" stroke-width="6"/>'
    s += rr(-26, -10, 52, 60, 8, '#f1c40f', INK, 5)
    g = 0.5 + 0.4 * math.sin(t * 7)
    s += f'<path d="M-120,-60 L-60,-140 M0,-80 L0,-170 M120,-60 L60,-140" stroke="#ffe14d" stroke-width="10" stroke-linecap="round" opacity="{f(g)}"/>'
    return s + txt(0, 140, 'RAAZ?', 44, '#6c3a82', 'bold', 'middle')


def health_card(t, t0, x, y):
    """afternoon 'health tip' forward: a bottle gourd + '100 SAAL' badge."""
    sc = pop(t, t0, 0.3)
    if sc <= 0:
        return ''
    s = f'<g transform="translate({x},{y}) rotate(-4) scale({f(sc)})">' + rr(-260, -200, 520, 400, 30, '#fffbe8', INK, 7)
    s += txt(0, -140, 'HEALTH TIP', 40, '#2e7d32', 'bold', 'middle')
    s += f'<path d="M-160,40 C-200,-60 -60,-90 -10,-40 C40,0 160,-10 170,60 C180,130 40,150 -40,120 C-110,100 -140,80 -160,40 Z" fill="#7cb342" stroke="{INK}" stroke-width="6"/>'
    s += taper([(-150, 30), (-190, -10)], 10, '#5d4037')
    s += f'<circle cx="150" cy="-60" r="70" fill="#f1c40f" stroke="{INK}" stroke-width="6"/>' + txt(150, -50, '100', 44, '#c0392b', 'bold', 'middle') + txt(150, -10, 'SAAL', 24, '#c0392b', 'bold', 'middle')
    s += txt(0, 180, 'Roz khao, 100 saal jiyo!', 30, '#333', 'bold', 'middle')
    return s + '</g>'


def progress_strip(t, t_start, t_end, label_from=0.0, label_to=463.0, x=360, y=70, w=1200):
    """voice-note playback strip at the top of the frame: elapsed time label runs from label_from to label_to seconds."""
    u = min(1.0, max(0.0, (t - t_start) / max(1e-3, t_end - t_start)))
    sec = label_from + (label_to - label_from) * u
    s = rr(x - 20, y - 40, w + 140, 80, 40, '#ffffff', INK, 5) + f'<circle cx="{x + 20}" cy="{y}" r="24" fill="#2f7f7c"/>'
    s += f'<rect x="{x + 8}" y="{y - 12}" width="8" height="24" fill="#fff"/><rect x="{x + 22}" y="{y - 12}" width="8" height="24" fill="#fff"/>'
    s += wave_bars(x + 70, y, w - 140, 40, sec / 463.0, 50)
    s += txt(x + w + 100, y + 12, f'{int(sec // 60)}:{int(sec % 60):02d} / 7:43', 30, '#333', 'bold', 'end')
    return s


def stopwatch(t, t0, x, y, R=110, speed=8.0):
    sc = pop(t, t0, 0.25)
    if sc <= 0:
        return ''
    a = (t - t0) * speed
    s = f'<g transform="translate({x},{y}) scale({f(sc)})"><circle r="{R}" fill="#fff" stroke="{INK}" stroke-width="10"/>'
    s += f'<rect x="-22" y="{-R - 40}" width="44" height="32" rx="6" fill="#c0392b" stroke="{INK}" stroke-width="6"/>'
    for k in range(12):
        aa = k * math.pi / 6
        s += taper([(math.sin(aa) * R * 0.78, -math.cos(aa) * R * 0.78), (math.sin(aa) * R * 0.92, -math.cos(aa) * R * 0.92)], 6)
    s += taper([(0, 0), (math.sin(a) * R * 0.75, -math.cos(a) * R * 0.75)], 10, '#c0392b') + taper([(0, 0), (math.sin(a / 12) * R * 0.5, -math.cos(a / 12) * R * 0.5)], 12)
    return s + '</g>'


def hello_chip(t, t0, x, y, text='Hello? Hello?'):
    sc = pop(t, t0, 0.2)
    if sc <= 0:
        return ''
    w = 26 * len(text) + 60
    return f'<g transform="translate({x},{y}) rotate({f(3 * math.sin(t * 6))}) scale({f(sc)})">' + rr(-w / 2, -45, w, 90, 45, '#ffffff', INK, 6) + txt(0, 14, text, 40, '#2471a3', 'bold', 'middle') + '</g>'


def cough_puffs(t, t0, x, y):
    s = ''
    for k in range(4):
        u = (t - t0 - k * 0.25) % 1.0
        if t - t0 - k * 0.25 < 0:
            continue
        s += f'<circle cx="{f(x + 140 * u)}" cy="{f(y - 40 * u + 20 * k % 3)}" r="{f(20 + 40 * u)}" fill="#ffffff" opacity="{f(0.75 * (1 - u))}" stroke="{INK}" stroke-width="3"/>'
    return s + txt(x + 200, y - 90, 'KHO! KHO!', 52, '#333', 'bold', 'middle', f'transform="rotate(-6 {x + 200} {y - 90})"') if t >= t0 else s
