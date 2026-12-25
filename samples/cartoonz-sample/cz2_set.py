"""Original sets for the host-format sample (world 3840x2160): host room (day), hostel room (night), corridor (night).
Painted look: flat colour + grime spots + one light source; vignette added at composite time."""
import math
import numpy as np
from cz_char import cr_path, shape, line, f, INK

W, H = 3840, 2160
LW = 7.0


def grime(seed, n, x0, y0, x1, y1, col='#000', op=0.10):
    rng = np.random.RandomState(seed); out = ''
    for _ in range(n):
        x = rng.uniform(x0, x1); y = rng.uniform(y0, y1); r = rng.uniform(4, 26)
        out += f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(r)}" ry="{f(r*rng.uniform(0.5,1))}" fill="{col}" opacity="{f(op*rng.uniform(0.4,1))}"/>'
    return out


def cracks(seed, n, x0, y0, x1, y1, col='#6b5d4a'):
    rng = np.random.RandomState(seed); out = ''
    for _ in range(n):
        x = rng.uniform(x0, x1); y = rng.uniform(y0, y1); d = f'M{f(x)},{f(y)}'
        for k in range(4):
            x += rng.uniform(-40, 40); y += rng.uniform(10, 50); d += f' L{f(x)},{f(y)}'
        out += line(d, 3, col, extra='opacity="0.55"')
    return out


def host_room_svg():
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="#a8c6d6"/>'                      # powder-blue wall
    s += f'<rect y="1640" width="{W}" height="{H-1640}" fill="#8a6a4e"/>'          # wooden floor
    for x in range(-200, W, 260):
        s += line(f'M{x},1640 L{x - 300},{H}', 3, '#6f533b')
    s += line(f'M0,1640 L{W},1640', 6, INK) + f'<rect y="1600" width="{W}" height="40" fill="#7f9db0"/>' + line(f'M0,1600 L{W},1600', 4, INK)
    # window (left) with curtains, morning sky
    s += shape('M380,360 h760 v760 h-760 Z', '#8a6a46', LW)
    s += '<rect x="420" y="400" width="680" height="680" fill="#dff0f5"/>'
    s += shape(cr_path([(420, 860), (600, 780), (820, 840), (1100, 760), (1100, 1080), (420, 1080)], k=0.6), '#bcd7b4')
    s += line('M760,400 L760,1080', 14, '#8a6a46') + line('M420,740 L1100,740', 14, '#8a6a46')
    for sx, d in ((330, 1), (1190, -1)):
        s += shape(cr_path([(sx - 60*d, 330), (sx + 110*d, 330), (sx + 70*d, 800), (sx + 120*d, 1180), (sx - 70*d, 1180), (sx - 40*d, 760)], k=0.5), '#e0794f', LW * 0.8)
        for k in range(3):
            s += line(f'M{sx + (k*40 - 20)*d},360 Q{sx + (k*40 - 30)*d},760 {sx + (k*40 - 10)*d},1160', 3, '#b85a36')
    s += shape('M260,310 h1040 v28 h-1040 Z', '#5d4630', LW * 0.6)
    # rocket poster + doodle poster
    s += shape('M2680,330 h420 v560 h-420 Z', '#f4efe3', LW * 0.8)
    s += shape(cr_path([(2890, 420), (2960, 560), (2950, 720), (2830, 720), (2820, 560)], k=0.5), '#e04f4f', LW * 0.7)
    s += f'<circle cx="2890" cy="590" r="38" fill="#7ac7e8" stroke="{INK}" stroke-width="5"/>'
    s += shape('M2830,700 l-50,90 l70,-30 Z', '#f2c33c', 5) + shape('M2950,700 l50,90 l-70,-30 Z', '#f2c33c', 5)
    s += shape('M3220,420 h300 v380 h-300 Z', '#f6d96b', LW * 0.7)
    s += line('M3260,520 q60,-60 120,0 t120,0', 6, '#7b5ea7') + line('M3260,640 L3480,640', 6, '#7b5ea7') + line('M3260,700 L3420,700', 6, '#7b5ea7')
    # shelf with trophy, books, a small globe
    s += shape('M1500,560 h900 v34 h-900 Z', '#8d6b45', LW)
    x = 1540
    for w_, h_, c in [(60, 220, '#d24a3c'), (50, 190, '#3d7ab8'), (70, 240, '#e8b32c'), (55, 200, '#4d9a5a')]:
        s += shape(f'M{x},560 v-{h_} h{w_} v{h_} Z', c, 5); x += w_ + 6
    s += shape(cr_path([(1900, 560), (1910, 480), (1870, 420), (1950, 380), (2030, 420), (1990, 480), (2000, 560)], k=0.5), '#e9b93c', LW * 0.8)
    s += f'<circle cx="2240" cy="470" r="80" fill="#5fb0d8" stroke="{INK}" stroke-width="{LW}"/>' + shape(cr_path([(2200, 420), (2260, 410), (2280, 470), (2230, 520), (2190, 480)], k=0.6), '#7fc36b', 4)
    # bed (right) with patterned sheet
    s += shape('M2700,1260 h1200 v380 h-1200 Z', '#e7c86a', LW)
    for k in range(9):
        s += f'<circle cx="{2770 + k*130}" cy="1420" r="28" fill="#d97a4f" opacity="0.7"/>'
    s += shape(cr_path([(2760, 1260), (2800, 1140), (3060, 1130), (3100, 1250)], closed=False, k=0.6) + ' Z', '#f4f1e8', LW * 0.8)
    s += shape('M2660,1080 h70 v560 h-70 Z', '#6f533b', LW * 0.8)
    # school bag on floor (left)
    s += shape(cr_path([(560, 1660), (590, 1420), (820, 1400), (860, 1660)], k=0.5), '#3f6fb0', LW)
    s += shape('M610,1520 h200 v90 h-200 Z', '#2f5590', LW * 0.6)
    s += grime(11, 90, 0, 0, W, 1600) + cracks(3, 6, 0, 0, W, 1500)
    # sunbeam from the window across the wall and floor
    s += '<path d="M1100,400 L1100,1080 L2900,2160 L2000,2160 Z" fill="#fff3c4" opacity="0.30"/>'
    s += '<path d="M420,400 L1100,400 L2600,1640 L1500,1640 Z" fill="#fff3c4" opacity="0.18"/>'
    s += '</svg>'
    return s


def hostel_room_svg():
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="#3f4772"/>'
    s += f'<rect y="1660" width="{W}" height="{H-1660}" fill="#2c3152"/>' + line(f'M0,1660 L{W},1660', 6, INK)
    for x in range(-300, W + 400, 320):
        s += line(f'M{x},1660 L{x - 260},{H}', 3, '#262a47')
    # window with moon + grille
    s += shape('M1560,300 h700 v640 h-700 Z', '#2b2f4c', LW)
    s += '<rect x="1600" y="340" width="620" height="560" fill="#1c2340"/>'
    s += f'<circle cx="2050" cy="500" r="90" fill="#f4efd0"/>'
    for k in range(1, 6):
        s += line(f'M{1600 + k*103},340 L{1600 + k*103},900', 8, '#55597a')
    # wall clock at 3:00
    s += f'<circle cx="2700" cy="420" r="110" fill="#e9e3cf" stroke="{INK}" stroke-width="{LW}"/>' + line('M2700,420 L2700,340', 9) + line('M2700,420 L2770,420', 9)
    for a in range(12):
        r = math.radians(a * 30)
        s += f'<circle cx="{f(2700 + 88*math.sin(r))}" cy="{f(420 - 88*math.cos(r))}" r="6" fill="{INK}"/>'
    # posters
    s += shape('M780,360 h360 v460 h-360 Z', '#6a5f8f', LW * 0.7) + shape('M830,420 h260 v200 h-260 Z', '#8d83b3', 4)
    s += shape('M3200,380 h320 v420 h-320 Z', '#6d7b5a', LW * 0.7)
    # bed (left): frame, mattress, pillow
    s += shape('M200,1240 h1300 v420 h-1300 Z', '#5a4a6e', LW)
    s += shape('M240,1180 h1220 v120 h-1220 Z', '#8c88b0', LW * 0.8)
    s += shape('M160,900 h70 v760 h-70 Z', '#4a3b5c', LW * 0.8)
    s += shape(cr_path([(260, 1180), (300, 1030), (620, 1020), (660, 1170)], closed=False, k=0.6) + ' Z', '#cfd3e6', LW * 0.8)
    # study table (right) with hot plate, noodle packets, bottle, books
    s += shape('M2600,1220 h1000 v40 h-1000 Z', '#6b5040', LW)
    s += shape('M2640,1260 h50 v400 h-50 Z', '#5a4236', LW * 0.7) + shape('M3510,1260 h50 v400 h-50 Z', '#5a4236', LW * 0.7)
    s += shape('M2700,1180 h300 v40 h-300 Z', '#30343d', LW * 0.7)
    s += f'<ellipse cx="2850" cy="1176" rx="110" ry="14" fill="#c0392b" opacity="0.6"/>'
    for k, x in enumerate((3100, 3180, 3150)):
        y = 1220 - 34 * (k == 2)
        s += shape(f'M{x},{y} l20,-34 h110 l20,34 Z', '#f2c33c', 5) + line(f'M{x + 40},{y - 17} h70', 4, '#d24a3c')
    s += shape('M3420,1220 v-170 q0,-30 30,-30 h20 q30,0 30,30 v170 Z', '#6fa8c9', LW * 0.6)
    s += grime(21, 110, 0, 0, W, 1660, '#000', 0.16) + cracks(9, 7, 0, 0, W, 1500, '#2a2f4c')
    # moonlight beam
    s += '<path d="M1600,340 L2220,340 L2900,1660 L1300,1660 Z" fill="#cfe0ff" opacity="0.10"/>'
    s += '</svg>'
    return s


def corridor_svg():
    VPx, VPy = 1920, 980
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    s += f'<rect width="{W}" height="{H}" fill="#2a3150"/>'
    # end wall with window
    ex0, ey0, ex1, ey1 = 1600, 700, 2240, 1260
    s += shape(f'M{ex0},{ey0} L{ex1},{ey0} L{ex1},{ey1} L{ex0},{ey1} Z', '#1f2540', LW * 0.6)
    s += '<rect x="1820" y="800" width="200" height="240" fill="#141a30"/>' + f'<circle cx="1950" cy="870" r="34" fill="#e8e4c8"/>'
    s += line('M1920,800 L1920,1040', 6, '#3a4166') + line('M1820,920 L2020,920', 6, '#3a4166')
    # floor, ceiling, side walls (one-point perspective)
    s += shape(f'M0,{H} L{ex0},{ey1} L{ex1},{ey1} L{W},{H} Z', '#3b3f5e')
    s += shape(f'M0,0 L{ex0},{ey0} L{ex1},{ey0} L{W},0 Z', '#232946')
    s += shape(f'M0,0 L{ex0},{ey0} L{ex0},{ey1} L0,{H} Z', '#343c63')
    s += shape(f'M{W},0 L{ex1},{ey0} L{ex1},{ey1} L{W},{H} Z', '#2f3659')
    # floor tiles
    for k in range(1, 12):
        t = (k / 12) ** 2
        y = ey1 + (H - ey1) * t; xl = ex0 * (1 - t); xr = ex1 + (W - ex1) * t
        s += line(f'M{f(xl)},{f(y)} L{f(xr)},{f(y)}', 2.5, '#2b2f4a')
    for k in range(-8, 9):
        s += line(f'M{f(VPx + k*80)},{ey1} L{f(VPx + k*480)},{H}', 2.5, '#2b2f4a')
    # doors on both walls
    for k, t in enumerate((0.10, 0.42, 0.66)):
        for side in (-1, 1):
            def P(tt, v):   # tt along the wall (0 near, 1 far), v height 0..1 (floor..top)
                if side < 0:
                    x = ex0 * tt; top = ey0 * tt; bot = H + (ey1 - H) * tt
                else:
                    x = W + (ex1 - W) * tt; top = ey0 * tt; bot = H + (ey1 - H) * tt
                return (x, bot + (top - bot) * v)
            a, b = t, t + 0.13
            pts = [P(a, 0.0), P(b, 0.0), P(b, 0.62), P(a, 0.62)]
            d = 'M' + ' L'.join(f'{f(x)},{f(y)}' for x, y in pts) + ' Z'
            s += shape(d, '#4a3a3a', LW * (1 - t * 0.6))
            n = P(a + 0.02, 0.66)
            s += f'<text x="{f(n[0])}" y="{f(n[1])}" font-family="DejaVu Sans" font-weight="bold" font-size="{f(60*(1-t))}" fill="#8a8fb0">{10 + k*2 + (side > 0)}</text>'
    # dead tube lights on the ceiling
    for t in (0.2, 0.5):
        y = ey0 * t; x0_ = VPx - 260 * (1 - t) - 40; x1_ = VPx + 260 * (1 - t) + 40
        s += shape(f'M{f(x0_)},{f(y + 20)} L{f(x1_)},{f(y + 20)} L{f(x1_)},{f(y + 50)} L{f(x0_)},{f(y + 50)} Z', '#5a6080', 4)
    s += grime(33, 120, 0, 0, W, H, '#000', 0.18)
    s += '</svg>'
    return s
