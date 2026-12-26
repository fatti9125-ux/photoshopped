"""Extra original sets for the 3-min episode (world 3840x2160, same painted look as cz3_sets).
KITCHEN - Mummy's kitchen: counter, two-burner gas stove with knobs, steaming pot, shelves of steel dabbas, window.
BUA     - Bua's room: teal walls, armchair, window onto the neighbour's balcony, wall calendar.
Props drawn in the world: trunk (back / front halves so hands go INSIDE it), easel blackboard, stool."""
import math
import numpy as np
from cz3 import INK, f, P, taper
from cz3_sets import W, H, poly, sh, speck, cracks, floor_tiles

KIT = dict(wall='#e6d3a3', tile='#d9c48e', tline='#bfa56d', floor='#9a7b5c', floor2='#876a4e', fline='#6a523b', counter='#7b8c94', counter2='#5f6e76',
           top='#c9c2b4', stove='#3b3e46', steel='#c7ccd3', steel2='#9aa1ab', wood='#7a4e32', wood2='#5e3a24', sky='#cfe9ee')
COUNTER = dict(x0=1400, x1=3500, top=1180, floor=1720)
STOVE = dict(x0=2150, x1=2850, top=1180)
KNOB = (2330, 1270)          # front knob of the left burner (world px)
POT = (2330, 1120)           # pot centre on the left burner


def kitchen_svg():
    c = KIT
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="{c["wall"]}"/>'
    for i in range(0, 26):                     # tiled splash-back behind the counter
        for j in range(0, 4):
            x = 1380 + i * 90; y = 820 + j * 90
            if x < 3560:
                s += f'<rect x="{x}" y="{y}" width="88" height="88" fill="{c["tile"]}" stroke="{c["tline"]}" stroke-width="3"/>'
    s += floor_tiles(1600, c['floor'], c['floor2'], c['fline'])
    s += poly([(0, 1560), (W, 1560), (W, 1600), (0, 1600)], c['wood2'], 5)
    # window
    s += poly([(380, 340), (1080, 340), (1080, 1000), (380, 1000)], c['wood'])
    s += f'<rect x="420" y="380" width="620" height="580" fill="{c["sky"]}"/>'
    s += poly([(420, 800), (600, 740), (800, 790), (1040, 720), (1040, 960), (420, 960)], '#9cc79a', 0)
    s += '<circle cx="900" cy="500" r="55" fill="#fff6d0"/>'
    s += taper([(730, 380), (730, 960)], 14, c['wood']) + taper([(420, 660), (1040, 660)], 14, c['wood'])
    # shelves with steel dabbas + jars
    for y in (520, 720):
        s += poly([(1500, y), (3400, y), (3400, y + 28), (1500, y + 28)], c['wood'], 5)
    rng = np.random.RandomState(12)
    x = 1540
    while x < 3330:
        w_ = rng.uniform(80, 130); h_ = rng.uniform(90, 150)
        col = [c['steel'], '#e3a72f', '#c0392b', c['steel'], '#3f8f5a'][rng.randint(5)]
        for y in (520, 720):
            s += f'<rect x="{f(x)}" y="{f(y - h_)}" width="{f(w_)}" height="{f(h_)}" rx="14" fill="{col}" stroke="{INK}" stroke-width="5"/>'
            s += f'<rect x="{f(x - 6)}" y="{f(y - h_ - 14)}" width="{f(w_ + 12)}" height="22" rx="8" fill="{c["steel2"]}" stroke="{INK}" stroke-width="4"/>'
        x += w_ + rng.uniform(30, 70)
    # counter
    k = COUNTER
    s += poly([(k['x0'], k['top']), (k['x1'], k['top']), (k['x1'] + 40, k['top'] + 50), (k['x0'] - 40, k['top'] + 50)], c['top'], 6)
    s += poly([(k['x0'] - 40, k['top'] + 50), (k['x1'] + 40, k['top'] + 50), (k['x1'] + 40, k['floor']), (k['x0'] - 40, k['floor'])], c['counter'], 6)
    for xx in range(int(k['x0']), int(k['x1']), 350):
        s += poly([(xx + 20, k['top'] + 90), (xx + 320, k['top'] + 90), (xx + 320, k['floor'] - 40), (xx + 20, k['floor'] - 40)], c['counter2'], 4)
        s += f'<circle cx="{xx + 290}" cy="{k["top"] + 300}" r="12" fill="{c["steel"]}" stroke="{INK}" stroke-width="3"/>'
    # stove
    st = STOVE
    s += poly([(st['x0'], st['top'] - 70), (st['x1'], st['top'] - 70), (st['x1'] + 20, st['top'] + 10), (st['x0'] - 20, st['top'] + 10)], c['stove'], 6)
    s += poly([(st['x0'] - 20, st['top'] + 10), (st['x1'] + 20, st['top'] + 10), (st['x1'] + 20, st['top'] + 150), (st['x0'] - 20, st['top'] + 150)], '#4a4e58', 6)
    for kx in (KNOB[0], KNOB[0] + 360):
        s += f'<circle cx="{kx}" cy="{KNOB[1]}" r="34" fill="#1d1f25" stroke="{INK}" stroke-width="5"/>'
        s += f'<rect x="{kx - 8}" y="{KNOB[1] - 30}" width="16" height="40" rx="6" fill="#c7ccd3"/>'
    s += f'<ellipse cx="{KNOB[0] + 360}" cy="{st["top"] - 40}" rx="120" ry="26" fill="#22252c" stroke="{INK}" stroke-width="5"/>'
    s += speck(41, 80, 0, 0, W, 1560, '#000', 0.08) + cracks(4, 3, 0, 100, 1300, 1200, '#b89a5a')
    s += '<path d="M1080,360 L1500,380 L2200,1600 L1100,1600 Z" fill="#fff3d0" opacity="0.14"/>'
    s += '</svg>'
    return s


def pot_svg(t, on):
    """pot on the left burner, flame + steam while the gas is on (drawn in front of the plate)."""
    x, y = POT
    s = ''
    if on:
        for k in range(7):
            fx = x - 90 + k * 30; hh = 30 + 12 * math.sin(t * 23 + k * 1.7)
            s += f'<path d="M{fx - 12},{STOVE["top"] - 52} Q{fx},{STOVE["top"] - 52 - hh} {fx + 12},{STOVE["top"] - 52} Z" fill="#4aa3ff" opacity="0.9"/>'
    s += f'<path d="M{x - 150},{y - 60} L{x + 150},{y - 60} L{x + 130},{y + 60} Q{x},{y + 80} {x - 130},{y + 60} Z" fill="#c7ccd3" stroke="{INK}" stroke-width="7"/>'
    s += f'<ellipse cx="{x}" cy="{y - 60}" rx="152" ry="26" fill="#6b4a2a" stroke="{INK}" stroke-width="6"/>'
    s += f'<path d="M{x - 150},{y - 40} L{x - 210},{y - 52}" stroke="{INK}" stroke-width="14" stroke-linecap="round"/>'
    if on:
        for k in range(3):
            ph = (t * 0.7 + k / 3) % 1
            sx = x - 60 + k * 60 + 20 * math.sin(t * 2 + k); sy = y - 90 - ph * 260
            s += f'<path d="M{f(sx)},{f(sy)} q30,-40 0,-80 q-30,-40 0,-80" fill="none" stroke="#ffffff" stroke-width="{f(16 * (1 - ph))}" stroke-linecap="round" opacity="{f(0.55 * (1 - ph))}"/>'
    return s


# ------------------------------------------------------------------ Bua's room
BUAR = dict(wall='#7fb7ad', wall2='#6aa197', trim='#3f6f68', floor='#c08a5a', floor2='#ad7a4d', fline='#8a5f3a', chair='#b8452f', chair2='#923522',
            wood='#6e4a2e', sky='#cfe9ee', bldg='#e2b56b')
CHAIR = dict(x0=1500, x1=2300, seat=1400, floor=1700)


def bua_svg():
    c = BUAR
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="{c["wall"]}"/>'
    for i in range(0, 20):      # stencil border
        s += f'<circle cx="{100 + i * 200}" cy="250" r="26" fill="none" stroke="{c["wall2"]}" stroke-width="8"/>'
    s += floor_tiles(1500, c['floor'], c['floor2'], c['fline'])
    s += poly([(0, 1460), (W, 1460), (W, 1500), (0, 1500)], c['trim'], 5)
    # window onto the neighbour's balcony (the 'padosi')
    s += poly([(2700, 360), (3500, 360), (3500, 1100), (2700, 1100)], c['wood'])
    s += f'<rect x="2740" y="400" width="720" height="660" fill="{c["sky"]}"/>'
    s += poly([(2800, 520), (3400, 520), (3400, 1060), (2800, 1060)], c['bldg'], 5)
    s += poly([(2880, 600), (3080, 600), (3080, 820), (2880, 820)], '#5d7fa3', 4) + poly([(3160, 600), (3340, 600), (3340, 820), (3160, 820)], '#5d7fa3', 4)
    s += poly([(2840, 900), (3380, 900), (3380, 930), (2840, 930)], '#7a5a3a', 4)
    for xx in range(2860, 3380, 60):
        s += taper([(xx, 930), (xx, 1050)], 6, '#7a5a3a')
    s += taper([(2900, 860), (3300, 840)], 4, '#555') + ''.join(f'<rect x="{x}" y="850" width="40" height="60" fill="{col}" stroke="{INK}" stroke-width="3"/>'
                                                              for x, col in ((2960, '#e74c3c'), (3060, '#f1c40f'), (3180, '#3498db')))
    s += taper([(3100, 400), (3100, 1060)], 14, c['wood']) + taper([(2740, 730), (3460, 730)], 14, c['wood'])
    # calendar + framed photo
    s += poly([(700, 420), (1060, 420), (1060, 900), (700, 900)], '#f6f0e0', 5) + f'<rect x="700" y="420" width="360" height="110" fill="#c0392b" stroke="{INK}" stroke-width="5"/>'
    for j in range(5):
        for i in range(6):
            s += f'<rect x="{722 + i * 56}" y="{560 + j * 64}" width="40" height="40" fill="#e8dcc4"/>'
    s += poly([(1300, 460), (1620, 460), (1620, 820), (1300, 820)], c['wood'], 6) + '<rect x="1322" y="482" width="276" height="316" fill="#e9dfc6"/>'
    s += '<circle cx="1460" cy="610" r="60" fill="#b98b62"/><path d="M1360,798 Q1460,660 1560,798 Z" fill="#a07ab0"/>'
    # armchair (back + arms; seat front drawn in front of the actor)
    ch = CHAIR
    s += poly([(ch['x0'] + 40, 1000), (ch['x1'] - 40, 1000), (ch['x1'], ch['seat']), (ch['x0'], ch['seat'])], c['chair'], 6)
    s += poly([(ch['x0'] - 120, 1200), (ch['x0'] + 40, 1180), (ch['x0'] + 40, ch['floor']), (ch['x0'] - 120, ch['floor'])], c['chair2'], 6)
    s += poly([(ch['x1'] - 40, 1180), (ch['x1'] + 120, 1200), (ch['x1'] + 120, ch['floor']), (ch['x1'] - 40, ch['floor'])], c['chair2'], 6)
    s += chair_front_svg()
    s += speck(51, 90, 0, 0, W, 1460, '#000', 0.09) + cracks(6, 4, 0, 300, W, 1300, '#4f8a80')
    s += '<path d="M2700,400 L3460,400 L2600,1500 L1700,1500 Z" fill="#fff3d0" opacity="0.12"/>'
    s += '</svg>'
    return s


def chair_front_svg():
    c = BUAR; ch = CHAIR
    return poly([(ch['x0'] + 30, ch['seat']), (ch['x1'] - 30, ch['seat']), (ch['x1'] - 30, ch['floor']), (ch['x0'] + 30, ch['floor'])], c['chair'], 6) + \
        taper([(ch['x0'] + 60, ch['seat'] + 40), (ch['x1'] - 60, ch['seat'] + 40)], 5, c['chair2'])


# ------------------------------------------------------------------ props in the world
TRUNK = dict(x0=520, x1=1240, top=1380, floor=1760)


def trunk_back_svg():
    """open lid + inside back wall (drawn BEHIND the actor's hands)."""
    t = TRUNK
    s = poly([(t['x0'] + 10, t['top']), (t['x1'] - 10, t['top']), (t['x1'] + 30, t['top'] - 330), (t['x0'] - 30, t['top'] - 330)], '#3f6f9a', 7)
    s += poly([(t['x0'] + 40, t['top'] - 40), (t['x1'] - 40, t['top'] - 40), (t['x1'] - 10, t['top'] - 290), (t['x0'] + 10, t['top'] - 290)], '#2f587c', 4)
    s += poly([(t['x0'], t['top']), (t['x1'], t['top']), (t['x1'] - 20, t['top'] + 60), (t['x0'] + 20, t['top'] + 60)], '#1e2a36', 6)
    return s


def trunk_front_svg():
    """front wall (drawn OVER the hands: the wrists disappear inside the trunk, they are not cut off)."""
    t = TRUNK
    s = poly([(t['x0'], t['top'] + 30), (t['x1'], t['top'] + 30), (t['x1'], t['floor']), (t['x0'], t['floor'])], '#4f82b0', 7)
    for y in (t['top'] + 110, t['floor'] - 90):
        s += poly([(t['x0'], y), (t['x1'], y), (t['x1'], y + 28), (t['x0'], y + 28)], '#c9a24a', 4)
    s += f'<rect x="{(t["x0"] + t["x1"]) / 2 - 40}" y="{t["top"] + 50}" width="80" height="90" rx="10" fill="#d9b14d" stroke="{INK}" stroke-width="5"/>'
    return s


def junk_svg(t, t0):
    """objects thrown out of the trunk on arcs (old saree, a shoe, a cassette, a sock) - one every 0.35 s."""
    out = ''
    items = [('#c0392b', 'cloth'), ('#3a2a22', 'shoe'), ('#222', 'cass'), ('#e3a72f', 'cloth'), ('#8e44ad', 'sock'), ('#2c3e50', 'cass'), ('#16a085', 'cloth')]
    for k, (col, kind) in enumerate(items):
        u = t - (t0 + k * 0.34)
        if u < 0 or u > 1.4:
            continue
        x = 880 + (1 if k % 2 else -1) * (260 + 120 * k % 3) * u
        y = 1350 - 900 * u + 1100 * u * u
        a = u * 540 * (1 if k % 2 else -1)
        if kind == 'cloth':
            g = f'<path d="M-70,-30 Q0,-60 70,-30 Q90,20 60,40 Q0,10 -60,40 Q-90,10 -70,-30 Z" fill="{col}" stroke="{INK}" stroke-width="5"/>'
        elif kind == 'shoe':
            g = f'<path d="M-60,-10 L10,-30 Q60,-10 60,20 L-60,20 Z" fill="{col}" stroke="{INK}" stroke-width="5"/>'
        elif kind == 'cass':
            g = f'<rect x="-50" y="-30" width="100" height="60" rx="6" fill="{col}" stroke="{INK}" stroke-width="5"/><circle cx="-20" cy="0" r="10" fill="#eee"/><circle cx="20" cy="0" r="10" fill="#eee"/>'
        else:
            g = f'<path d="M-20,-50 L20,-50 L20,20 L50,30 L40,50 L-20,40 Z" fill="{col}" stroke="{INK}" stroke-width="5"/>'
        out += f'<g transform="translate({f(x)},{f(y)}) rotate({f(a)})">{g}</g>'
    return out


BOARD = dict(x=2550, y=760, w=1000, h=640)


def board_svg(t, lines):
    """easel blackboard; lines = [(t_appear, text, colour)] - chalk text writes on over 0.4 s."""
    b = BOARD
    s = taper([(b['x'] + 120, b['y'] + b['h']), (b['x'] + 40, b['y'] + b['h'] + 380)], 26, '#6e4a2e') + \
        taper([(b['x'] + b['w'] - 120, b['y'] + b['h']), (b['x'] + b['w'] - 40, b['y'] + b['h'] + 380)], 26, '#6e4a2e')
    s += poly([(b['x'] - 30, b['y'] - 30), (b['x'] + b['w'] + 30, b['y'] - 30), (b['x'] + b['w'] + 30, b['y'] + b['h'] + 30), (b['x'] - 30, b['y'] + b['h'] + 30)], '#8a5a3a', 7)
    s += f'<rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" fill="#2f4a3a"/>'
    for k, (ta, text, col, size) in enumerate(lines):
        if t < ta:
            continue
        u = min(1.0, (t - ta) / 0.4)
        n = max(1, int(len(text) * u))
        s += f'<text x="{b["x"] + 50}" y="{b["y"] + 120 + k * 150}" font-family="DejaVu Sans" font-weight="bold" font-size="{size}" fill="{col}">{text[:n]}</text>'
    return s


def stool_svg(x, floor_y, seat_h, w=230):
    return (f'<rect x="{f(x - w / 2)}" y="{f(floor_y - seat_h - 14)}" width="{w}" height="34" rx="10" fill="#8a5a3a" stroke="{INK}" stroke-width="6"/>'
            f'<path d="M{f(x - w / 2 + 25)},{f(floor_y - seat_h + 20)} L{f(x - w / 2 + 5)},{f(floor_y)} M{f(x + w / 2 - 25)},{f(floor_y - seat_h + 20)} L{f(x + w / 2 - 5)},{f(floor_y)}" '
            f'stroke="{INK}" stroke-width="18" stroke-linecap="round"/>'
            f'<path d="M{f(x - w / 2 + 25)},{f(floor_y - seat_h + 20)} L{f(x - w / 2 + 5)},{f(floor_y)} M{f(x + w / 2 - 25)},{f(floor_y - seat_h + 20)} L{f(x + w / 2 - 5)},{f(floor_y)}" '
            f'stroke="#7a4e32" stroke-width="10" stroke-linecap="round"/>')
