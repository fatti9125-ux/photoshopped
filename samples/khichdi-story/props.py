"""Painted-style story props, drawn procedurally at 3x supersampling (crisp at any size).

kadhai(w)                 iron kadhai full of bajra khichdi (3/4 top view), RGBA + rim centre
thali_spices(w, show)     steel thali: gud, haldi, ajwain, kali mirch, adrak, ghee katori
tadka_pan(w, t, events)   small kadhai with ghee; adrak goes red over time; gud / mirch / ajwain / haldi drop in
dibbi(w, lid)             small round masala tin, lid 0 = open (masala visible) .. 1 = closed
"""
import math, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 3
OUT = (34, 22, 14, 255)

def _rng(seed): return np.random.default_rng(seed)

def _lin(c0, c1, t): return tuple(int(round(a + (b - a) * t)) for a, b in zip(c0, c1))

def _ell(d, cx, cy, rx, ry, **kw): d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], **kw)

def _vgrad(w, h, stops):
    """vertical gradient image (RGBA) from list of (pos, rgba)"""
    ys = np.linspace(0, 1, h)[:, None]; out = np.zeros((h, w, 4), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (ys >= p0) & (ys <= p1); t = np.clip((ys - p0) / max(1e-6, p1 - p0), 0, 1)
        col = np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * t[..., None]
        out = np.where(m[..., None], np.broadcast_to(col, (h, 1, 4)), out)
    return Image.fromarray(out.astype(np.uint8), 'RGBA')

def _hgrad_mask(w, h, stops):
    xs = np.linspace(0, 1, w)[None, :]; out = np.zeros((1, w), np.float32)
    for (p0, v0), (p1, v1) in zip(stops, stops[1:]):
        m = (xs >= p0) & (xs <= p1); t = np.clip((xs - p0) / max(1e-6, p1 - p0), 0, 1)
        out = np.where(m, v0 + (v1 - v0) * t, out)
    return np.repeat(out, h, 0)

def _shape_mask(size, draw_fn):
    m = Image.new('L', size, 0); draw_fn(ImageDraw.Draw(m)); return m

def _fill(base, mask, fill_img):
    base.paste(fill_img, (0, 0), mask) if isinstance(fill_img, Image.Image) else base.paste(fill_img, (0, 0), mask)

def _down(img, w):
    return img.resize((w, round(img.height * w / img.width)), Image.LANCZOS)

# ------------------------------------------------------------------ khichdi texture
def _khichdi_surface(W, H, rx, ry, cx, cy, seed=4):
    """bajra khichdi: olive-gold mash, haldi warmth, millet grains, ghee pools, ginger shreds"""
    S = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(S, 'RGBA'); r = _rng(seed)
    _ell(d, cx, cy, rx, ry, fill=(196, 150, 60, 255))
    # soft lighting: lighter towards back-left, darker front-right rim
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    _ell(gd, cx - rx * 0.25, cy - ry * 0.3, rx * 0.7, ry * 0.6, fill=(235, 196, 110, 150))
    S.alpha_composite(g.filter(ImageFilter.GaussianBlur(rx * 0.25)))
    # mounds
    for _ in range(26):
        a = r.uniform(0, 2 * math.pi); rr = math.sqrt(r.uniform(0, 1)) * 0.8
        x, y = cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a); s = r.uniform(0.10, 0.2) * rx
        m = Image.new('RGBA', (W, H), (0, 0, 0, 0)); md = ImageDraw.Draw(m)
        _ell(md, x, y + s * 0.15, s, s * 0.45, fill=(128, 86, 30, 110)); _ell(md, x - s * 0.1, y - s * 0.12, s * 0.8, s * 0.35, fill=(246, 206, 112, 140))
        S.alpha_composite(m.filter(ImageFilter.GaussianBlur(s * 0.25)))
    # millet grains
    for _ in range(int(rx * ry / 260)):
        a = r.uniform(0, 2 * math.pi); rr = math.sqrt(r.uniform(0, 1)) * 0.97
        x, y = cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a); s = r.uniform(0.012, 0.02) * rx
        tone = [(168, 132, 62), (214, 176, 96), (150, 118, 54), (226, 194, 120)][int(r.integers(4))]
        _ell(d, x, y, s, s * 0.8, fill=tone + (235,)); _ell(d, x - s * 0.3, y - s * 0.3, s * 0.35, s * 0.3, fill=(250, 235, 180, 200))
    # ginger shreds
    for _ in range(9):
        a = r.uniform(0, 2 * math.pi); rr = r.uniform(0.1, 0.7)
        x, y = cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a); L = rx * r.uniform(0.05, 0.09); ang = r.uniform(0, math.pi)
        d.line([x - L * math.cos(ang), y - L * math.sin(ang) * 0.5, x + L * math.cos(ang), y + L * math.sin(ang) * 0.5], fill=(240, 214, 150, 255), width=max(2, int(rx * 0.018)))
    # ghee pools + dollop
    for _ in range(7):
        a = r.uniform(0, 2 * math.pi); rr = r.uniform(0.15, 0.75)
        x, y = cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a); s = rx * r.uniform(0.04, 0.08)
        _ell(d, x, y, s, s * 0.5, fill=(250, 205, 60, 150)); _ell(d, x - s * 0.3, y - s * 0.15, s * 0.3, s * 0.13, fill=(255, 255, 230, 230))
    _ell(d, cx + rx * 0.05, cy - ry * 0.05, rx * 0.11, ry * 0.13, fill=(253, 215, 85, 255))
    _ell(d, cx + rx * 0.02, cy - ry * 0.10, rx * 0.05, ry * 0.05, fill=(255, 250, 215, 255))
    S = S.filter(ImageFilter.GaussianBlur(max(1, rx * 0.004)))
    clip = _shape_mask((W, H), lambda md: _ell(md, cx, cy, rx, ry, fill=255))
    S.putalpha(Image.fromarray(np.minimum(np.array(S.getchannel('A')), np.array(clip))))
    return S

@functools.lru_cache(maxsize=8)
def kadhai(w, seed=4):
    """returns (RGBA image, (rim_cx, rim_cy) in image px, (handle_left_xy, handle_right_xy))"""
    W = w * SS; rx = W * 0.40; ry = rx * 0.42; cx = W / 2; cy = ry + W * 0.06; depth = rx * 0.58
    H = int(cy + ry + depth + W * 0.05)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
    lw = max(3, int(W * 0.007))
    # outer bowl (front wall): bottom half-ellipse below the rim
    body = _shape_mask((W, H), lambda md: (md.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255),
                                           md.ellipse([cx - rx, cy - depth * 0.95, cx + rx, cy + depth + ry * 0.2], fill=255),
                                           md.rectangle([0, 0, W, cy], fill=0)))
    iron = Image.fromarray(np.dstack([np.full((H, W), 48), np.full((H, W), 46), np.full((H, W), 50), np.full((H, W), 255)]).astype(np.uint8), 'RGBA')
    sh = _hgrad_mask(W, H, [(0, 0.0), (0.22, 0.55), (0.32, 0.25), (0.6, 0.0), (1, 0.0)])
    hi = np.dstack([np.full((H, W), 140), np.full((H, W), 140), np.full((H, W), 150), (sh * 255)]).astype(np.uint8)
    iron.alpha_composite(Image.fromarray(hi, 'RGBA'))
    img.paste(iron, (0, 0), body)
    d.arc([cx - rx, cy - depth * 0.95, cx + rx, cy + depth + ry * 0.2], 0, 180, fill=OUT, width=lw)
    d.line([cx - rx, cy, cx - rx, cy + 1], fill=OUT, width=lw); d.line([cx + rx, cy, cx + rx, cy + 1], fill=OUT, width=lw)
    # ring handles
    hl, hr = (cx - rx * 1.06, cy + ry * 0.05), (cx + rx * 1.06, cy + ry * 0.05)
    for (hx, hy), s in ((hl, -1), (hr, 1)):
        bb = [hx - rx * 0.13, hy - ry * 0.32, hx + rx * 0.13, hy + ry * 0.32]
        d.arc(bb, 90 if s < 0 else -90, 270 if s < 0 else 90, fill=(30, 29, 32, 255), width=int(W * 0.022))
        d.arc(bb, 90 if s < 0 else -90, 270 if s < 0 else 90, fill=(95, 95, 102, 255), width=int(W * 0.007))
    # rim + inner wall
    _ell(d, cx, cy, rx, ry, fill=(70, 68, 74, 255), outline=OUT, width=lw)
    _ell(d, cx, cy, rx * 0.95, ry * 0.92, fill=(32, 30, 34, 255))
    inner = Image.new('RGBA', (W, H), (0, 0, 0, 0)); idr = ImageDraw.Draw(inner)
    _ell(idr, cx + rx * 0.2, cy + ry * 0.1, rx * 0.6, ry * 0.5, fill=(95, 92, 100, 120))
    img.alpha_composite(inner.filter(ImageFilter.GaussianBlur(rx * 0.12)), dest=(0, 0))
    img.alpha_composite(_khichdi_surface(W, H, rx * 0.86, ry * 0.76, cx, cy + ry * 0.14, seed))
    d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 200, 330, fill=(150, 150, 160, 255), width=max(2, int(W * 0.004)))
    out = _down(img, w); k = w / W
    return out, (cx * k, cy * k), ((hl[0] * k, hl[1] * k), (hr[0] * k, hr[1] * k))

# ------------------------------------------------------------------ spices
def _heap(d, img, cx, cy, rx, ry, base, light, dark, seed, speck=None):
    """spice mound: smooth dome over an elliptical base, painted light/dark, optional grain specks"""
    W, H = img.size; h = ry * 1.9; n = 48
    top = [(cx + rx * u, cy - h * max(0.0, 1 - u * u) ** 0.9) for u in np.linspace(-1, 1, n)]
    bot = [(cx + rx * u, cy + ry * 0.35 * math.sqrt(max(0.0, 1 - u * u))) for u in np.linspace(1, -1, n)]
    poly = top + bot
    m = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(m).polygon(poly, fill=base + (255,))
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    _ell(gd, cx - rx * 0.3, cy - h * 0.55, rx * 0.45, h * 0.35, fill=light + (200,)); _ell(gd, cx + rx * 0.5, cy - h * 0.05, rx * 0.45, h * 0.4, fill=dark + (170,))
    g = g.filter(ImageFilter.GaussianBlur(rx * 0.2)); al = np.minimum(np.array(g.getchannel('A')), np.array(m.getchannel('A'))); g.putalpha(Image.fromarray(al))
    m.alpha_composite(g)
    if speck:
        r = _rng(seed); sd = ImageDraw.Draw(m, 'RGBA'); M = np.array(m.getchannel('A'))
        for _ in range(int(rx * h * 0.05)):
            x, y = cx + r.uniform(-rx, rx), cy - r.uniform(-ry * 0.3, h)
            if 0 <= int(y) < H and 0 <= int(x) < W and M[int(y), int(x)] > 0:
                s_ = r.uniform(*speck[1]); col = speck[0][int(r.integers(len(speck[0])))]
                _ell(sd, x, y, s_, s_ * 0.7, fill=col + (255,))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); _ell(ImageDraw.Draw(sh), cx + rx * 0.1, cy + ry * 0.25, rx * 1.1, ry * 0.45, fill=(0, 0, 0, 70))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(rx * 0.12)))
    img.alpha_composite(m)
    d.line(poly + [poly[0]], fill=OUT, width=max(2, int(rx * 0.03)), joint='curve')

def _gud(d, img, cx, cy, s):
    top = [(cx - s, cy - s * 0.35), (cx - s * 0.1, cy - s * 0.75), (cx + s, cy - s * 0.45), (cx + s * 0.05, cy - s * 0.05)]
    front = [(cx - s, cy - s * 0.35), (cx + s * 0.05, cy - s * 0.05), (cx + s * 0.05, cy + s * 0.7), (cx - s, cy + s * 0.35)]
    side = [(cx + s * 0.05, cy - s * 0.05), (cx + s, cy - s * 0.45), (cx + s, cy + s * 0.3), (cx + s * 0.05, cy + s * 0.7)]
    lw = max(2, int(s * 0.05))
    d.polygon(front, fill=(150, 78, 22, 255), outline=OUT, width=lw); d.polygon(side, fill=(118, 58, 16, 255), outline=OUT, width=lw)
    d.polygon(top, fill=(196, 118, 44, 255), outline=OUT, width=lw)
    d.line([(cx - s * 0.6, cy - s * 0.45), (cx + s * 0.2, cy - s * 0.55)], fill=(226, 158, 80, 255), width=lw)

def _adrak(d, cx, cy, s, t_red=0.0):
    col = _lin((222, 186, 120), (168, 72, 28), t_red); dk = _lin((168, 128, 70), (110, 40, 14), t_red)
    lw = max(2, int(s * 0.07))
    for dx, dy, rr in ((0, 0, 1.0), (-0.75, -0.2, 0.62), (0.7, -0.35, 0.55), (0.25, 0.45, 0.5)):
        _ell(d, cx + dx * s, cy + dy * s * 0.6, rr * s * 0.62, rr * s * 0.42, fill=col + (255,), outline=OUT, width=lw)
    d.arc([cx - s * 0.5, cy - s * 0.25, cx + s * 0.4, cy + s * 0.25], 200, 330, fill=dk + (255,), width=lw)

def _peppercorns(d, pts, s):
    for x, y in pts:
        _ell(d, x, y, s, s, fill=(30, 24, 22, 255), outline=(12, 8, 6, 255), width=max(1, int(s * 0.15)))
        _ell(d, x - s * 0.35, y - s * 0.35, s * 0.3, s * 0.25, fill=(120, 110, 100, 255))

def _steel_bowl(d, img, cx, cy, rx, fill_col=None):
    ry = rx * 0.42; W, H = img.size; lw = max(2, int(rx * 0.04))
    d.chord([cx - rx, cy - ry, cx + rx, cy + ry * 2.2], 0, 180, fill=(170, 172, 180, 255), outline=OUT, width=lw)
    _ell(d, cx, cy, rx, ry, fill=(215, 218, 226, 255), outline=OUT, width=lw)
    _ell(d, cx, cy + ry * 0.05, rx * 0.86, ry * 0.8, fill=fill_col + (255,) if fill_col else (150, 152, 160, 255))
    if fill_col: _ell(d, cx - rx * 0.3, cy - ry * 0.2, rx * 0.25, ry * 0.18, fill=(255, 250, 220, 220))

@functools.lru_cache(maxsize=8)
def thali_spices(w):
    W = w * SS; H = int(W * 0.62); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
    cx, cy, rx, ry = W / 2, H * 0.55, W * 0.47, W * 0.2; lw = max(3, int(W * 0.005))
    _ell(d, cx, cy + ry * 0.12, rx, ry, fill=(120, 122, 130, 255), outline=OUT, width=lw)
    _ell(d, cx, cy, rx, ry, fill=(205, 208, 216, 255), outline=OUT, width=lw)
    _ell(d, cx, cy + ry * 0.02, rx * 0.86, ry * 0.84, fill=(178, 182, 192, 255))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); _ell(ImageDraw.Draw(sh), cx - rx * 0.3, cy - ry * 0.3, rx * 0.4, ry * 0.25, fill=(255, 255, 255, 120))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(rx * 0.08)))
    u = rx * 0.12
    _heap(d, img, cx - rx * 0.52, cy - ry * 0.05, u * 1.4, u * 0.55, (226, 160, 18), (252, 214, 90), (180, 110, 10), 1, None)            # haldi
    _heap(d, img, cx - rx * 0.08, cy - ry * 0.32, u * 1.3, u * 0.55, (128, 112, 70), (176, 160, 110), (90, 78, 44), 2,
          ([(96, 84, 50), (160, 146, 98), (70, 60, 36)], (u * 0.05, u * 0.09)))                                                        # ajwain
    _peppercorns(d, [(cx + rx * 0.35 + u * math.cos(k * 1.7) * (k % 4) * 0.35, cy - ry * 0.25 + u * 0.5 * math.sin(k * 1.7) * (k % 4) * 0.35) for k in range(16)], u * 0.16)  # kali mirch
    _gud(d, img, cx + rx * 0.05, cy + ry * 0.45, u * 0.95)                                                                             # gud
    _adrak(d, cx - rx * 0.5, cy + ry * 0.45, u * 0.8)                                                                                  # adrak
    _steel_bowl(d, img, cx + rx * 0.62, cy + ry * 0.3, u * 1.05, (246, 200, 60))                                                       # ghee katori
    return _down(img, w)

# ------------------------------------------------------------------ tadka pan
def tadka_pan(w, t, events):
    """t seconds since insert start; events: dict name -> drop time (gud, mirch, ajwain, haldi), 'red': (t0, t1)"""
    W = w * SS; rx = W * 0.44; ry = rx * 0.5; cx, cy = W / 2, ry + W * 0.08; H = int(cy + rx * 0.7)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.006)); r = _rng(9)
    d.chord([cx - rx * 0.98, cy - rx * 0.5, cx + rx * 0.98, cy + rx * 0.62], 0, 180, fill=(44, 42, 46, 255), outline=OUT, width=lw)
    _ell(d, cx, cy, rx, ry, fill=(72, 70, 76, 255), outline=OUT, width=lw)
    _ell(d, cx, cy, rx * 0.94, ry * 0.9, fill=(36, 34, 38, 255))
    # ghee
    _ell(d, cx, cy + ry * 0.08, rx * 0.84, ry * 0.74, fill=(214, 160, 40, 255))
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); _ell(ImageDraw.Draw(gl), cx - rx * 0.25, cy - ry * 0.1, rx * 0.45, ry * 0.3, fill=(255, 232, 140, 170))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(rx * 0.1)))
    r0, r1 = events.get('red', (0, 4)); tr = min(1.0, max(0.0, (t - r0) / max(1e-6, r1 - r0)))
    for k, (ax, ay) in enumerate([(-0.35, -0.1), (0.1, 0.18), (0.4, -0.15), (-0.05, -0.32), (-0.45, 0.25)]):
        _adrak(d, cx + ax * rx, cy + ay * ry, rx * 0.13, tr)
    def drop(t0):   # 0..1 fall progress, landed flag
        p = (t - t0) / 0.45; return min(1.0, max(0.0, p)), p >= 1.0
    if 'gud' in events:
        p, _ = drop(events['gud'])
        if p > 0: _gud(d, img, cx + rx * 0.15, cy + ry * 0.05 - (1 - p) ** 2 * H * 0.8, rx * 0.16)
    if 'mirch' in events:
        p, _ = drop(events['mirch'])
        if p > 0: _peppercorns(d, [(cx - rx * 0.2 + i * rx * 0.06, cy + ry * 0.35 - (1 - p) ** 2 * H * (0.7 + 0.05 * i) + (i % 3) * ry * 0.05) for i in range(9)], rx * 0.028)
    for name, col, n in (('ajwain', (120, 104, 62), 140), ('haldi', (236, 170, 20), 260)):
        if name in events:
            t0 = events[name]; rs = _rng(5 if name == 'ajwain' else 6)
            for i in range(n):
                delay = rs.uniform(0, 0.8); p = min(1.0, max(0.0, (t - t0 - delay) / 0.5))
                if p <= 0: continue
                fx, fy = cx + rs.normal(0, rx * 0.22), cy + rs.normal(0, ry * 0.25)
                y = fy - (1 - p) ** 2 * H * 0.7; s = rx * (0.012 if name == 'ajwain' else 0.008)
                _ell(d, fx, y, s, s * 0.8, fill=col + (255,))
    # sizzle bubbles
    for i in range(40):
        ph = (t * 1.7 + i * 0.137) % 1.0
        a = (i * 2.399) % (2 * math.pi); rr = math.sqrt((i * 0.618) % 1.0) * 0.8
        x, y = cx + rx * rr * math.cos(a), cy + ry * 0.08 + ry * 0.7 * rr * math.sin(a); s = rx * 0.018 * (0.4 + ph)
        _ell(d, x, y, s, s * 0.7, outline=(255, 248, 210, int(220 * (1 - ph))), width=max(1, int(s * 0.3)))
    return _down(img, w)

# ------------------------------------------------------------------ dibbi
def dibbi(w, lid=0.0):
    W = w * SS; rx = W * 0.30; ry = rx * 0.42; h = rx * 0.75; cx = W * 0.40; cy = W * 0.36
    H = int(cy + ry + h + W * 0.05); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.008))
    # body
    body = _shape_mask((W, H), lambda md: (md.rectangle([cx - rx, cy, cx + rx, cy + h], fill=255), md.ellipse([cx - rx, cy + h - ry, cx + rx, cy + h + ry], fill=255)))
    tin = Image.new('RGBA', (W, H), (176, 178, 186, 255))
    shm = _hgrad_mask(W, H, [(0, 0.35), ((cx - rx) / W, 0.35), ((cx - rx * 0.5) / W, 0.0), ((cx + rx * 0.1) / W, 0.25), ((cx + rx) / W, 0.55), (1, 0.55)])
    tin.alpha_composite(Image.fromarray(np.dstack([np.zeros((H, W)), np.zeros((H, W)), np.zeros((H, W)) + 20, shm * 140]).astype(np.uint8), 'RGBA'))
    img.paste(tin, (0, 0), body)
    d.line([cx - rx, cy, cx - rx, cy + h], fill=OUT, width=lw); d.line([cx + rx, cy, cx + rx, cy + h], fill=OUT, width=lw)
    d.arc([cx - rx, cy + h - ry, cx + rx, cy + h + ry], 0, 180, fill=OUT, width=lw)
    d.arc([cx - rx, cy + h * 0.45 - ry, cx + rx, cy + h * 0.45 + ry], 0, 180, fill=(120, 30, 30, 255), width=int(W * 0.03))   # painted band
    d.arc([cx - rx, cy + h * 0.45 - ry, cx + rx, cy + h * 0.45 + ry], 20, 160, fill=(230, 180, 60, 255), width=int(W * 0.008))
    # opening with masala
    _ell(d, cx, cy, rx, ry, fill=(200, 202, 210, 255), outline=OUT, width=lw)
    _ell(d, cx, cy + ry * 0.05, rx * 0.88, ry * 0.8, fill=(138, 62, 24, 255))
    rs = _rng(11)
    for _ in range(int(rx * ry * 0.05)):
        a = rs.uniform(0, 2 * math.pi); rr = math.sqrt(rs.uniform(0, 1)) * 0.85
        x, y = cx + rx * rr * math.cos(a), cy + ry * 0.05 + ry * 0.78 * rr * math.sin(a); s = rx * rs.uniform(0.012, 0.025)
        col = [(196, 120, 40), (90, 40, 16), (226, 170, 40), (120, 110, 64)][int(rs.integers(4))]
        _ell(d, x, y, s, s * 0.7, fill=col + (255,))
    # lid: slides from beside (open) to on top (closed)
    lo = (cx + rx * 1.25, cy + h * 0.95); lc = (cx, cy - ry * 0.18)
    e = lid * lid * (3 - 2 * lid); lx, ly = lo[0] + (lc[0] - lo[0]) * e, lo[1] + (lc[1] - lo[1]) * e
    lry = ry * (1.0 if e > 0.5 else 1.0)
    d.chord([lx - rx * 1.04, ly - lry, lx + rx * 1.04, ly + lry + rx * 0.16], 0, 180, fill=(150, 152, 160, 255), outline=OUT, width=lw)
    _ell(d, lx, ly, rx * 1.04, lry, fill=(214, 216, 224, 255), outline=OUT, width=lw)
    _ell(d, lx, ly, rx * 0.5, lry * 0.45, outline=(160, 40, 40, 255), width=int(W * 0.012))
    _ell(d, lx - rx * 0.4, ly - lry * 0.3, rx * 0.22, lry * 0.15, fill=(255, 255, 255, 200))
    return _down(img, w)

# ------------------------------------------------------------------ mudha (woven cane stool, as in the reference)
@functools.lru_cache(maxsize=16)
def mudha(w):
    W = w * SS; H = int(W * 1.05); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
    lw = max(3, int(W * 0.012)); cx = W / 2; top, bot = H * 0.10, H * 0.92; rx_t, rx_m, ry = W * 0.46, W * 0.30, W * 0.13
    body = []
    for k in range(41):
        u = k / 40; y = top + (bot - top) * u; rx = rx_m + (rx_t - rx_m) * abs(1 - 2 * u) ** 1.6; body.append((cx - rx, y))
    body += [(2 * cx - x, y) for x, y in body[::-1]]
    d.polygon(body, fill=(186, 140, 78, 255))
    # cane weave: criss-cross strands clipped to the body
    weave = Image.new('RGBA', (W, H), (0, 0, 0, 0)); wd = ImageDraw.Draw(weave)
    for i in range(-20, 40):
        x = i * W * 0.045
        wd.line([(x, top), (x + W * 0.5, bot)], fill=(140, 98, 48, 255), width=max(2, int(W * 0.012)))
        wd.line([(x + W * 0.5, top), (x, bot)], fill=(214, 176, 112, 255), width=max(2, int(W * 0.010)))
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).polygon(body, fill=255)
    img.paste(weave, (0, 0), Image.fromarray(np.minimum(np.array(mask), np.array(weave.getchannel('A')))))
    for yy, col in ((top + (bot - top) * 0.5, (120, 30, 30, 255)), (top + (bot - top) * 0.46, (40, 110, 160, 255)), (top + (bot - top) * 0.54, (40, 110, 160, 255))):
        rx = rx_m + (rx_t - rx_m) * abs(1 - 2 * ((yy - top) / (bot - top))) ** 1.6
        d.line([(cx - rx, yy), (cx + rx, yy)], fill=col, width=int(W * 0.022))
    shade = Image.fromarray((np.clip(_hgrad_mask(W, H, [(0, 0.35), (0.3, 0.0), (0.7, 0.1), (1, 0.45)]), 0, 1) * 160).astype(np.uint8))
    sh = Image.new('RGBA', (W, H), (60, 30, 10, 255)); sh.putalpha(Image.fromarray(np.minimum(np.array(shade), np.array(mask))))
    img.alpha_composite(sh)
    d.line(body + [body[0]], fill=OUT, width=lw)
    _ell(d, cx, top, rx_t, ry, fill=(206, 162, 98, 255), outline=OUT, width=lw)
    _ell(d, cx, top + ry * 0.1, rx_t * 0.86, ry * 0.75, fill=(176, 128, 70, 255))
    d.chord([cx - rx_t, bot - ry, cx + rx_t, bot + ry], 0, 180, fill=(150, 106, 56, 255), outline=OUT, width=lw)
    return _down(img, w)

# ------------------------------------------------------------------ aroma wisps
def wisps(size, t, src, n=5, Z=1.0, color=(255, 236, 190)):
    """drifting aroma ribbons from src (x, y) in output px, travelling up-left"""
    W, H = size; lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay, 'RGBA')
    for k in range(n):
        ph = (t * 0.12 + k / n) % 1.0
        pts = []
        for j in range(30):
            u = j / 29; s = ph + u * 0.35
            x = src[0] - s * 900 * Z + math.sin(s * 9 + k * 1.7 + t * 0.8) * 60 * Z
            y = src[1] - s * 520 * Z + math.cos(s * 7 + k) * 25 * Z
            pts.append((x, y))
        a = int(120 * math.sin(math.pi * ph))
        d.line(pts, fill=color + (a,), width=max(2, int(9 * Z)), joint='curve')
    return lay.filter(ImageFilter.GaussianBlur(max(2, 5 * Z)))

if __name__ == '__main__':
    import sys
    out = sys.argv[1]
    k, _, _ = kadhai(900); th = thali_spices(1100); tp = tadka_pan(800, 6.0, {'red': (0, 4), 'gud': 4.5, 'mirch': 5.0, 'ajwain': 5.2, 'haldi': 5.3})
    db0 = dibbi(600, 0.0); db1 = dibbi(600, 1.0)
    sheet = Image.new('RGBA', (2400, 1400), (120, 80, 50, 255))
    sheet.alpha_composite(k, (20, 20)); sheet.alpha_composite(th, (1000, 20)); sheet.alpha_composite(tp, (20, 720))
    sheet.alpha_composite(db0, (900, 760)); sheet.alpha_composite(db1, (1550, 760))
    sheet.convert('RGB').save(out)
