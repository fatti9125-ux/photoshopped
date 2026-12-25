"""Original kitchen set (world 3840x2160), drawn as vector + world-locked paint texture.
Frontal room: plaster wall with stains, teal tile dado, counter with sink/tap and stove, shelf of steel pots,
window light from the left, old fridge, curtained doorway, perspective floor tiles.  Table + tiffins are a
separate foreground layer (they occlude the seated men)."""
import io, math
import numpy as np, cairosvg
from PIL import Image
from cz_char import cr_path, shape, line, f, INK

W, H = 3840, 2160
VP = (1920, 900)
BASE = 1480            # wall/floor line
COUNTER = 1130         # counter top
LW = 7.0


def persp_floor():
    out = shape(f'M0,{BASE} L{W},{BASE} L{W},{H} L0,{H} Z', '#a9a98a')
    # tiles: rows (horizontal lines spaced by perspective) and columns converging to VP
    ys = []
    y = BASE
    k = 34
    while y < H:
        ys.append(y); y += k; k *= 1.32
    for i, y0 in enumerate(ys[:-1]):
        y1 = ys[i + 1]
        for j in range(-30, 31):
            def X(y, j):
                return VP[0] + (j * 170) * (y - VP[1]) / (BASE - VP[1])
            if (i + j) % 2 == 0:
                out += shape(f'M{f(X(y0, j))},{f(y0)} L{f(X(y0, j + 1))},{f(y0)} L{f(X(y1, j + 1))},{f(y1)} L{f(X(y1, j))},{f(y1)} Z', '#b9b796')
    for y in ys:
        out += line(f'M0,{f(y)} L{W},{f(y)}', 2.2, '#7d7b62')
    for j in range(-30, 31):
        x0 = VP[0] + j * 170; x1 = VP[0] + j * 170 * (H - VP[1]) / (BASE - VP[1])
        out += line(f'M{f(x0)},{BASE} L{f(x1)},{H}', 2.2, '#7d7b62')
    return out


def kitchen_svg():
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    # wall
    s += f'<rect width="{W}" height="{BASE}" fill="#e6dbb4"/>'
    s += f'<rect y="0" width="{W}" height="70" fill="#d9cda2"/>' + line(f'M0,70 L{W},70', 4, '#a89a70')
    # tile dado
    s += f'<rect y="840" width="{W}" height="{BASE - 840}" fill="#a7cfc9"/>'
    for y in range(840, BASE, 82):
        s += line(f'M0,{y} L{W},{y}', 2.5, '#7fa9a3')
    for i, y in enumerate(range(840, BASE, 82)):
        for x in range(-60 + (i % 2) * 60, W, 120):
            s += line(f'M{x},{y} L{x},{y + 82}', 2.5, '#7fa9a3')
    s += line(f'M0,840 L{W},840', 5, '#6e968f')
    # window (centre-left) with winter morning sky
    wx, wy, ww, wh = 1480, 230, 520, 520
    s += shape(f'M{wx-28},{wy-28} h{ww+56} v{wh+56} h-{ww+56} Z', '#8a6a46', LW)
    s += f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="#cfe3ec"/>'
    s += shape(cr_path([(wx, wy + wh * 0.72), (wx + 140, wy + wh * 0.62), (wx + 300, wy + wh * 0.70), (wx + ww, wy + wh * 0.60), (wx + ww, wy + wh), (wx, wy + wh)], k=0.6), '#b4cbbb')
    s += shape(f'M{wx},{wy + wh*0.80} L{wx + ww},{wy + wh*0.76} L{wx + ww},{wy + wh} L{wx},{wy + wh} Z', '#9fb7a6')
    for i in range(1, 4):
        s += line(f'M{wx + ww*i/4},{wy} L{wx + ww*i/4},{wy + wh}', 12, '#8a6a46')
    s += line(f'M{wx},{wy + wh/2} L{wx + ww},{wy + wh/2}', 12, '#8a6a46')
    s += shape(f'M{wx},{wy} h{ww} v{wh} h-{ww} Z', 'none', LW)
    s += shape(f'M{wx-50},{wy + wh + 28} h{ww + 100} v26 h-{ww + 100} Z', '#9b7a52', LW * 0.8)
    # shelf with steel pots (left)
    sx0, sx1, sy = 380, 1330, 520
    s += shape(f'M{sx0},{sy} L{sx1},{sy} L{sx1},{sy + 34} L{sx0},{sy + 34} Z', '#8d6b45', LW)
    for bx in (430, 1240):
        s += shape(f'M{bx},{sy + 34} l40,0 l-40,60 Z', '#7a5a38', LW * 0.7)
    x = 420
    for kk, (w, h) in enumerate([(150, 120), (110, 160), (170, 90), (120, 130), (90, 190), (160, 110)]):
        col = '#c9ced3' if kk % 2 == 0 else '#b5bcc3'
        s += shape(cr_path([(x, sy), (x + 6, sy - h * 0.92), (x + w * 0.5, sy - h), (x + w - 6, sy - h * 0.92), (x + w, sy)], k=0.4), col, LW * 0.8)
        s += line(f'M{x + w*0.25},{sy - h*0.7} L{x + w*0.25},{sy - h*0.2}', 6, '#eef1f3')
        x += w + 18
    # counter (left) with cabinet face
    cx0, cx1 = 260, 1420
    s += shape(f'M{cx0},{COUNTER} L{cx1},{COUNTER} L{cx1 + 20},{COUNTER + 46} L{cx0 - 20},{COUNTER + 46} Z', '#7f8a86', LW)
    s += shape(f'M{cx0 - 10},{COUNTER + 46} L{cx1 + 10},{COUNTER + 46} L{cx1 + 10},{BASE} L{cx0 - 10},{BASE} Z', '#9a7650', LW)
    for dx in range(cx0 + 20, cx1, 290):
        s += shape(f'M{dx},{COUNTER + 80} h250 v{BASE - COUNTER - 120} h-250 Z', '#a8845c', LW * 0.6)
        s += shape(f'M{dx + 205},{COUNTER + 200} h14 v70 h-14 Z', '#5d4630', LW * 0.4)
    s += shape(f'M{cx0 - 10},{COUNTER + 46} L{cx1 + 10},{COUNTER + 46} L{cx1 + 10},{COUNTER + 70} L{cx0 - 10},{COUNTER + 70} Z', '#6f5135')
    # sink + tap (left end of counter)
    s += shape(f'M330,{COUNTER - 6} L640,{COUNTER - 6} L620,{COUNTER + 30} L350,{COUNTER + 30} Z', '#b9c1c7', LW * 0.8)
    s += shape(f'M360,{COUNTER - 6} L610,{COUNTER - 6} L596,{COUNTER + 18} L374,{COUNTER + 18} Z', '#8e989f')
    tx = 485
    s += shape(f'M{tx-14},{COUNTER - 6} L{tx-14},{COUNTER - 150} Q{tx-14},{COUNTER - 200} {tx + 40},{COUNTER - 200} L{tx + 92},{COUNTER - 200} L{tx + 92},{COUNTER - 168} L{tx + 40},{COUNTER - 168} Q{tx + 16},{COUNTER - 168} {tx + 16},{COUNTER - 140} L{tx + 16},{COUNTER - 6} Z', '#c9cfd4', LW * 0.8)
    s += shape(f'M{tx + 70},{COUNTER - 168} L{tx + 92},{COUNTER - 168} L{tx + 90},{COUNTER - 140} L{tx + 72},{COUNTER - 140} Z', '#aeb6bc', LW * 0.6)
    s += shape(f'M{tx - 32},{COUNTER - 120} h50 v-22 h-50 Z', '#d6534f', LW * 0.6)     # tap handle
    # stove + pressure cooker + kadhai
    s += shape(f'M780,{COUNTER - 60} L1300,{COUNTER - 60} L1310,{COUNTER} L770,{COUNTER} Z', '#3e4448', LW)
    for bx in (900, 1180):
        s += f'<ellipse cx="{bx}" cy="{COUNTER - 66}" rx="80" ry="14" fill="#25292c" stroke="{INK}" stroke-width="4"/>'
    s += shape(cr_path([(820, COUNTER - 70), (826, COUNTER - 230), (900, COUNTER - 248), (974, COUNTER - 230), (980, COUNTER - 70)], k=0.4), '#c3c9ce', LW)
    s += shape(f'M856,{COUNTER - 250} h88 v-26 h-88 Z', '#2c2f33', LW * 0.7)
    s += shape(f'M880,{COUNTER - 276} h40 v-40 h-40 Z', '#2c2f33', LW * 0.6)
    s += shape(f'M974,{COUNTER - 220} l120,-24 l6,22 l-120,24 Z', '#2c2f33', LW * 0.6)
    s += shape(cr_path([(1080, COUNTER - 80), (1110, COUNTER - 150), (1250, COUNTER - 150), (1280, COUNTER - 80)], closed=False, k=0.5) + ' Z', '#4f4f52', LW)
    s += shape(f'M1080,{COUNTER - 152} h200 v-12 h-200 Z', '#77777b', LW * 0.6)
    # spice tins on counter
    for i, (x, c) in enumerate([(1330, '#d24a3c'), (1372, '#e8b32c'), (690, '#3d8a58')]):
        s += shape(f'M{x},{COUNTER} v-70 h34 v70 Z', c, LW * 0.6)
    # calendar
    s += shape('M2330,300 h230 v300 h-230 Z', '#f4efe3', LW * 0.8)
    s += shape('M2330,300 h230 v90 h-230 Z', '#c8483f', LW * 0.6)
    for r in range(4):
        for cc in range(5):
            s += f'<rect x="{2350 + cc*42}" y="{420 + r*42}" width="28" height="26" fill="#d9d2c0"/>'
    s += f'<circle cx="2445" cy="285" r="9" fill="{INK}"/>'
    # old fridge (right of centre)
    fx0, fx1, fy0 = 2180, 2620, 760
    s += shape(f'M{fx0},{fy0} Q{fx0},{fy0 - 40} {fx0 + 40},{fy0 - 40} L{fx1 - 40},{fy0 - 40} Q{fx1},{fy0 - 40} {fx1},{fy0} L{fx1},{BASE - 10} L{fx0},{BASE - 10} Z', '#bfd8d4', LW)
    s += shape(f'M{fx0},{fy0 + 300} L{fx1},{fy0 + 300}', 'none', LW * 0.8)
    s += shape(f'M{fx0 + 30},{fy0 + 80} h22 v160 h-22 Z', '#8d9ea0', LW * 0.5)
    s += shape(f'M{fx0 + 30},{fy0 + 360} h22 v220 h-22 Z', '#8d9ea0', LW * 0.5)
    s += shape(f'M{fx0},{fy0} L{fx0 + 90},{fy0} L{fx0 + 90},{BASE - 10} L{fx0},{BASE - 10} Z', '#a9c4c0')
    s += shape(f'M{fx0},{fy0} Q{fx0},{fy0 - 40} {fx0 + 40},{fy0 - 40} L{fx1 - 40},{fy0 - 40} Q{fx1},{fy0 - 40} {fx1},{fy0} L{fx1},{BASE - 10} L{fx0},{BASE - 10} Z', 'none', LW)
    s += shape(f'M{fx0 + 120},{fy0 - 40} h80 v-60 h-80 Z', '#e9a23b', LW * 0.6)     # a box on the fridge
    # curtained doorway (right)
    dx0, dx1, dy0 = 2900, 3420, 320
    s += shape(f'M{dx0 - 40},{dy0 - 40} L{dx1 + 40},{dy0 - 40} L{dx1 + 40},{BASE} L{dx0 - 40},{BASE} Z', '#8a6a46', LW)
    s += f'<rect x="{dx0}" y="{dy0}" width="{dx1 - dx0}" height="{BASE - dy0}" fill="#3d3550"/>'
    for i in range(5):
        x0 = dx0 + i * (dx1 - dx0) / 5
        s += shape(cr_path([(x0 - 4, dy0), (x0 + 108, dy0), (x0 + 96, BASE - 260), (x0 + 112, BASE), (x0 - 8, BASE), (x0 + 6, BASE - 300)], k=0.5), '#c0464f' if i % 2 == 0 else '#a83b45', LW * 0.6)
        s += line(f'M{x0 + 50},{dy0 + 40} Q{x0 + 40},{dy0 + 500} {x0 + 56},{BASE - 40}', 3, '#7d2a33')
    s += shape(f'M{dx0 - 20},{dy0 - 10} h{dx1 - dx0 + 40} v26 h-{dx1 - dx0 + 40} Z', '#5d4630', LW * 0.6)
    # wall clock + switch board
    s += f'<circle cx="3640" cy="420" r="92" fill="#f4efe3" stroke="{INK}" stroke-width="{LW}"/>' + line('M3640,420 L3640,350', 7) + line('M3640,420 L3690,440', 7)
    s += shape('M3600,900 h110 v140 h-110 Z', '#f2ecdf', LW * 0.7)
    s += shape('M3620,930 h28 v44 h-28 Z', '#d0c8b4', 3) + shape('M3662,930 h28 v44 h-28 Z', '#d0c8b4', 3)
    # wall base strip + floor
    s += shape(f'M0,{BASE - 22} L{W},{BASE - 22} L{W},{BASE} L0,{BASE} Z', '#8d8468', 3)
    s += persp_floor()
    s += line(f'M0,{BASE} L{W},{BASE}', 5, INK)
    # window light: soft diagonal beam on wall and floor (one source, from the window)
    s += f'<path d="M1480,750 L2000,750 L2700,{BASE} L2700,{H} L1600,{H} L1420,{BASE} Z" fill="#fff6d8" opacity="0.18"/>'
    s += '</svg>'
    return s


def texture(img, x0, y0, sx):
    """world-locked paint texture: soft stains + fine grain (3-8 % contrast). img: HxWx3 float, x0/y0 world of pixel 0, sx world px per pixel."""
    h, w = img.shape[:2]
    X = x0 + np.arange(w)[None, :] * sx
    Y = y0 + np.arange(h)[:, None] * sx
    st = (np.sin(X / 233.0 + np.sin(Y / 171.0) * 1.7) * np.sin(Y / 197.0 + np.cos(X / 311.0) * 1.3)
          + 0.6 * np.sin(X / 91.0 + Y / 133.0) * np.sin(Y / 77.0 - X / 159.0))
    st = st / 1.6
    wall = (Y < BASE).astype(np.float32)
    m = 1.0 - 0.045 * np.clip(st, 0, 1) * wall - 0.02 * np.clip(st, -1, 0) * -1
    xi = np.arange(w)[None, :].astype(np.int64); yi = np.arange(h)[:, None].astype(np.int64)
    hsh = ((xi * 73856093) ^ (yi * 19349663)) & 0xFFFF
    grain = (hsh / 65535.0 - 0.5) * 0.035
    out = img * (m + grain)[..., None]
    # a few dark speckles / cracks on the plaster
    return np.clip(out, 0, 255)


def render_bg(cam, ow, oh):
    """cam = (x0, y0, w) world rect (h = w*oh/ow).  Returns RGB PIL image ow x oh."""
    x0, y0, cw = cam; ch = cw * oh / ow
    svg = kitchen_svg().replace(f'viewBox="0 0 {W} {H}"', f'viewBox="{f(x0)} {f(y0)} {f(cw)} {f(ch)}"').replace(f'width="{W}" height="{H}"', f'width="{ow}" height="{oh}"', 1)
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    a = texture(a, x0, y0, cw / ow)
    return Image.fromarray(a.astype(np.uint8))


# ------------------------------------------------------------------ foreground: table + tiffins
TABLE = dict(x0=1060, x1=2940, top=1470, front=1560, leg=1900)


def tiffin_svg(x, y, s=1.0, state='closed', lid_lift=0.0):
    """steel tiffin carrier (3 tiers). y = bottom.  state closed|open (top box open, empty)."""
    w = 120 * s; th = 58 * s
    out = ''
    for i in range(3):
        yy = y - (i + 1) * th
        out += shape(f'M{f(x - w/2)},{f(yy)} L{f(x + w/2)},{f(yy)} L{f(x + w/2)},{f(yy + th)} L{f(x - w/2)},{f(yy + th)} Z', '#c7cdd2' if i % 2 == 0 else '#b8bfc5', 5 * s)
        out += line(f'M{f(x - w/2 + 14*s)},{f(yy + 10*s)} L{f(x - w/2 + 14*s)},{f(yy + th - 10*s)}', 6 * s, '#eef1f3')
    top = y - 3 * th
    out += line(f'M{f(x - w/2 - 8*s)},{f(y - 10*s)} L{f(x - w/2 - 8*s)},{f(top - 40*s)} Q{f(x)},{f(top - 110*s)} {f(x + w/2 + 8*s)},{f(top - 40*s)} L{f(x + w/2 + 8*s)},{f(y - 10*s)}', 9 * s, INK)
    out += line(f'M{f(x - w/2 - 8*s)},{f(y - 10*s)} L{f(x - w/2 - 8*s)},{f(top - 40*s)} Q{f(x)},{f(top - 110*s)} {f(x + w/2 + 8*s)},{f(top - 40*s)} L{f(x + w/2 + 8*s)},{f(y - 10*s)}', 4 * s, '#9aa3aa')
    if state == 'open':
        out += f'<ellipse cx="{f(x)}" cy="{f(top)}" rx="{f(w/2)}" ry="{f(16*s)}" fill="#6f777d" stroke="{INK}" stroke-width="{f(5*s)}"/>'
        out += f'<ellipse cx="{f(x)}" cy="{f(top + 4*s)}" rx="{f(w/2 - 10*s)}" ry="{f(10*s)}" fill="#596066"/>'
        ly = top - 60 * s - lid_lift
        out += f'<ellipse cx="{f(x + w*0.9)}" cy="{f(ly + 60*s)}" rx="{f(w/2)}" ry="{f(14*s)}" fill="#d2d7db" stroke="{INK}" stroke-width="{f(5*s)}"/>'
    else:
        out += f'<ellipse cx="{f(x)}" cy="{f(top)}" rx="{f(w/2)}" ry="{f(14*s)}" fill="#d2d7db" stroke="{INK}" stroke-width="{f(5*s)}"/>'
    return out


def table_svg(tiffins):
    T = TABLE
    out = ''
    # contact shadow on floor
    out += f'<ellipse cx="{(T["x0"]+T["x1"])/2}" cy="{T["leg"] + 10}" rx="{(T["x1"]-T["x0"])*0.55}" ry="40" fill="#000" opacity="0.18"/>'
    for lx in (T['x0'] + 60, T['x1'] - 100):
        out += shape(f'M{lx},{T["front"]} h40 v{T["leg"] - T["front"]} h-40 Z', '#7a5636', LW)
    out += shape(f'M{T["x0"] + 40},{T["top"]} L{T["x1"] - 40},{T["top"]} L{T["x1"]},{T["front"]} L{T["x0"]},{T["front"]} Z', '#a87b4f', LW)
    out += shape(f'M{T["x0"]},{T["front"]} L{T["x1"]},{T["front"]} L{T["x1"]},{T["front"] + 60} L{T["x0"]},{T["front"] + 60} Z', '#8a6240', LW)
    for i in range(1, 6):
        xx = T['x0'] + 80 + i * (T['x1'] - T['x0'] - 160) / 6
        out += line(f'M{f(xx)},{T["top"] + 12} L{f(xx + 30)},{T["front"] - 12}', 2.5, '#8a6240')
    for t in tiffins:
        out += tiffin_svg(**t)
    return out


def contact_shadow(x, y, w):
    return f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(w)}" ry="{f(w*0.16)}" fill="#000" opacity="0.20"/>'


def exterior_svg():
    """Winter-morning mohalla house front (original)."""
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += '<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9d6d8"/><stop offset="1" stop-color="#edeee2"/></linearGradient></defs>'
    s += f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    # far fog-faded rooftops
    for x0, w, h in [(0, 520, 760), (480, 420, 640), (2900, 520, 700), (3380, 460, 820)]:
        s += f'<rect x="{x0}" y="{1700 - h}" width="{w}" height="{h}" fill="#cdd3cc"/>'
        s += f'<rect x="{x0 + 60}" y="{1700 - h - 70}" width="110" height="70" fill="#c3c9c2"/>'
    # neighbour houses
    s += shape(f'M300,700 L1120,700 L1120,1700 L300,1700 Z', '#d9a9a0', LW)
    s += shape(f'M300,700 L1120,700 L1120,760 L300,760 Z', '#c48f86', LW * 0.7)
    s += shape('M480,900 h260 v280 h-260 Z', '#5f7f8c', LW * 0.8) + line('M610,900 L610,1180', 8, '#8a6a46')
    s += shape('M820,1260 h220 v440 h-220 Z', '#7b6a5a', LW * 0.8)
    s += shape(f'M2720,620 L3560,620 L3560,1700 L2720,1700 Z', '#b9c99f', LW)
    s += shape(f'M2720,620 L3560,620 L3560,690 L2720,690 Z', '#9fb184', LW * 0.7)
    s += shape('M2900,860 h300 v300 h-300 Z', '#5f7f8c', LW * 0.8) + line('M3050,860 L3050,1160', 8, '#7a5a38')
    s += shape('M3260,1240 h220 v460 h-220 Z', '#6d5d6f', LW * 0.8)
    # main house (straw plaster, mauve door, blue shutters)
    s += shape('M1100,560 L2740,560 L2740,1700 L1100,1700 Z', '#e5c778', LW)
    s += shape('M1060,500 L2780,500 L2780,580 L1060,580 Z', '#cfae5e', LW)
    s += shape('M1100,1080 L2740,1080 L2740,1120 L1100,1120 Z', '#cfae5e', LW * 0.8)
    s += shape('M2560,580 L2740,580 L2740,1700 L2560,1700 Z', '#cdb064')            # shadow side, light from left
    # roof water tank + pipe
    s += shape(cr_path([(1340, 500), (1350, 300), (1460, 280), (1570, 300), (1580, 500)], k=0.4), '#2f3a3a', LW)
    for y in (350, 420):
        s += line(f'M1352,{y} Q1460,{y + 14} 1576,{y}', 4, '#506060')
    s += line('M1560,480 L1700,480 L1700,560', 14, '#7f8a86')
    # upper windows with shutters
    for wx in (1300, 1980):
        s += shape(f'M{wx},700 h360 v300 h-360 Z', '#3e5160', LW)
        s += shape(f'M{wx - 120},690 h120 v320 h-120 Z', '#52768a', LW * 0.8)
        s += shape(f'M{wx + 360},690 h120 v320 h-120 Z', '#52768a', LW * 0.8)
        for k in range(1, 6):
            s += line(f'M{wx - 110},{690 + k*53} L{wx - 10},{690 + k*53}', 3, '#3f5d6e') + line(f'M{wx + 370},{690 + k*53} L{wx + 470},{690 + k*53}', 3, '#3f5d6e')
        for k in range(1, 4):
            s += line(f'M{wx + k*90},700 L{wx + k*90},1000', 6, '#2a2f33')
    # door + steps + nameplate + tulsi pot
    s += shape('M1740,1220 h360 v480 h-360 Z', '#806766', LW)
    s += line('M1920,1220 L1920,1700', 6, INK) + f'<circle cx="1890" cy="1470" r="12" fill="#e2a92b" stroke="{INK}" stroke-width="4"/>'
    s += shape('M1700,1180 h440 v40 h-440 Z', '#9b7a52', LW * 0.7)
    s += shape('M1690,1700 h460 v40 h-460 Z', '#b5ab95', LW * 0.7) + shape('M1660,1740 h520 v40 h-520 Z', '#a89e88', LW * 0.7)
    s += shape('M2180,1300 h150 v70 h-150 Z', '#f4efe3', LW * 0.6)
    s += shape('M1320,1560 L1460,1560 L1440,1700 L1340,1700 Z', '#b5543c', LW * 0.8)
    for a in range(-3, 4):
        s += shape(cr_path([(1390, 1560), (1390 + a * 30, 1480 - abs(a) * 10), (1398 + a * 34, 1440 - abs(a) * 12)], closed=False, k=0.5), 'none', 9, '#4d7a3f')
    # clothesline on the terrace with a BLUE sweater drying (story foreshadow)
    s += line('M1640,470 Q2100,520 2560,470', 4, INK)
    s += shape(cr_path([(2180, 500), (2340, 500), (2360, 540), (2310, 548), (2300, 640), (2220, 640), (2210, 548), (2160, 540)], k=0.4), '#2f6fc4', LW * 0.8)
    s += shape('M1900,492 h120 v140 h-120 Z', '#d9534f', LW * 0.7)
    # electric pole + wires
    s += shape('M760,180 h40 v1560 h-40 Z', '#6f6a62', LW * 0.8)
    s += shape('M680,240 h200 v24 h-200 Z', '#6f6a62', LW * 0.6)
    for y0, y1 in ((246, 330), (246, 300)):
        s += line(f'M0,{y0 + 40} Q380,{y0 + 120} 780,{y0}', 3, INK) + line(f'M780,{y0} Q2300,{y1 + 160} {W},{y1}', 3, INK)
    # street
    s += shape(f'M0,1700 L{W},1700 L{W},{H} L0,{H} Z', '#b9b19a')
    s += shape(f'M0,1700 L{W},1700 L{W},1740 L0,1740 Z', '#9d9580', 3)
    s += line(f'M0,1900 Q1900,1880 {W},1910', 3, '#9d9580')
    s += line(f'M0,1700 L{W},1700', 5, INK)
    s += '</svg>'
    return s


def render_plate(svg_fn, cam, ow, oh):
    x0, y0, cw = cam; ch = cw * oh / ow
    svg = svg_fn().replace(f'viewBox="0 0 {W} {H}"', f'viewBox="{f(x0)} {f(y0)} {f(cw)} {f(ch)}"').replace(f'width="{W}" height="{H}"', f'width="{ow}" height="{oh}"', 1)
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGB')
    a = texture(np.asarray(im).astype(np.float32), x0, y0, cw / ow)
    return Image.fromarray(a.astype(np.uint8))
