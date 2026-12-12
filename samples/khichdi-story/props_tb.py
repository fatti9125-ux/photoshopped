"""Props for "Teen Bahuon Ki Paanch Din Wali Rasoi", drawn in the same painted-cartoon style as props.py
(3x supersampled, dark outline, flat steel shading).

tiffin(w, tiers=3, open_top=True)   steel tiffin carrier, lid set beside it, the top box open and EMPTY
bucket(w)                            steel balti, empty, seen slightly from above
tap(w, t, air=(t0,t1), drop=t0)      brass wall tap; at `air` a puff comes out of the spout, at `drop` one drop falls
"""
import math, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from props import SS, OUT, _ell, _hgrad_mask, _shape_mask, _down

STEEL = (184, 188, 196, 255)


def _steel_layer(W, H, x0, x1, base=(184, 188, 196), dark=0.55, hi=0.0):
    """cylinder shading across [x0, x1]: dark left edge, bright highlight a third in, darker right edge"""
    lay = Image.new('RGBA', (W, H), base + (255,))
    m = _hgrad_mask(W, H, [(0, dark), (x0 / W, dark), ((x0 + (x1 - x0) * 0.28) / W, hi), ((x0 + (x1 - x0) * 0.55) / W, 0.18),
                           (x1 / W, dark), (1, dark)])
    lay.alpha_composite(Image.fromarray(np.dstack([np.zeros((H, W)) + 30, np.zeros((H, W)) + 34, np.zeros((H, W)) + 48, m * 150]).astype(np.uint8), 'RGBA'))
    return lay


@functools.lru_cache(maxsize=16)
def tiffin(w, tiers=3, open_top=True):
    W = w * SS; rx = W * 0.25; ry = rx * 0.34; th = rx * 0.62; cx = W * 0.32
    top = W * 0.30; H = int(top + tiers * th + ry + W * 0.06)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.009))
    # carrier frame (two side rods + handle) drawn behind
    rod = (150, 152, 160, 255)
    for sx in (-1, 1):
        x = cx + sx * (rx + W * 0.025)
        d.line([x, top - W * 0.05, x, top + tiers * th + ry * 0.2], fill=OUT, width=lw * 3)
        d.line([x, top - W * 0.05, x, top + tiers * th + ry * 0.2], fill=rod, width=lw * 2)
    d.arc([cx - rx - W * 0.025, top - W * 0.25, cx + rx + W * 0.025, top + W * 0.10], 180, 360, fill=OUT, width=lw * 3)
    d.arc([cx - rx - W * 0.025, top - W * 0.25, cx + rx + W * 0.025, top + W * 0.10], 180, 360, fill=rod, width=lw * 2)
    # stacked boxes, bottom first
    for k in range(tiers - 1, -1, -1):
        y0 = top + k * th
        body = _shape_mask((W, H), lambda md: (md.rectangle([cx - rx, y0, cx + rx, y0 + th], fill=255),
                                               md.ellipse([cx - rx, y0 + th - ry, cx + rx, y0 + th + ry], fill=255)))
        img.paste(_steel_layer(W, H, cx - rx, cx + rx), (0, 0), body)
        d.line([cx - rx, y0, cx - rx, y0 + th], fill=OUT, width=lw); d.line([cx + rx, y0, cx + rx, y0 + th], fill=OUT, width=lw)
        d.arc([cx - rx, y0 + th - ry, cx + rx, y0 + th + ry], 0, 180, fill=OUT, width=lw)
        d.arc([cx - rx, y0 + th * 0.18 - ry, cx + rx, y0 + th * 0.18 + ry], 8, 172, fill=(120, 124, 134, 255), width=max(2, lw // 2))   # rim bead
    # top: open, empty (steel floor visible, a few dry crumbs)
    _ell(d, cx, top, rx, ry, fill=(206, 210, 218, 255), outline=OUT, width=lw)
    if open_top:
        _ell(d, cx, top + ry * 0.12, rx * 0.90, ry * 0.80, fill=(118, 122, 132, 255))
        _ell(d, cx + rx * 0.05, top + ry * 0.22, rx * 0.70, ry * 0.52, fill=(150, 154, 164, 255))
        _ell(d, cx - rx * 0.30, top + ry * 0.05, rx * 0.22, ry * 0.12, fill=(230, 232, 238, 200))
        for (u, v) in ((0.15, 0.3), (-0.2, 0.45), (0.35, 0.15)):
            _ell(d, cx + rx * u, top + ry * v, W * 0.006, W * 0.004, fill=(170, 120, 60, 255))
    # lid lying beside, leaning on the box
    lx, ly = cx + rx * 1.55, top + tiers * th + ry * 0.35
    d.chord([lx - rx * 0.95, ly - ry * 0.9, lx + rx * 0.95, ly + ry * 0.9 + rx * 0.16], 0, 180, fill=(150, 154, 162, 255), outline=OUT, width=lw)
    _ell(d, lx, ly, rx * 0.95, ry * 0.9, fill=(214, 218, 226, 255), outline=OUT, width=lw)
    _ell(d, lx, ly, rx * 0.40, ry * 0.36, outline=(140, 144, 154, 255), width=lw)
    _ell(d, lx - rx * 0.35, ly - ry * 0.3, rx * 0.2, ry * 0.14, fill=(255, 255, 255, 190))
    return _down(img, w)


@functools.lru_cache(maxsize=8)
def bucket(w):
    W = w * SS; rx = W * 0.40; ry = rx * 0.30; h = W * 0.62; cx = W / 2; top = rx * 0.95
    H = int(top + h + ry * 0.8 + W * 0.04); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA')
    lw = max(3, int(W * 0.008)); rb = rx * 0.80
    body = _shape_mask((W, H), lambda md: (md.polygon([(cx - rx, top), (cx + rx, top), (cx + rb, top + h), (cx - rb, top + h)], fill=255),
                                           md.ellipse([cx - rb, top + h - ry * 0.8, cx + rb, top + h + ry * 0.8], fill=255)))
    img.paste(_steel_layer(W, H, cx - rx, cx + rx), (0, 0), body)
    d.line([cx - rx, top, cx - rb, top + h], fill=OUT, width=lw); d.line([cx + rx, top, cx + rb, top + h], fill=OUT, width=lw)
    d.arc([cx - rb, top + h - ry * 0.8, cx + rb, top + h + ry * 0.8], 0, 180, fill=OUT, width=lw)
    for f in (0.3, 0.72):                                                        # pressed rings
        rr = rx + (rb - rx) * f
        d.arc([cx - rr, top + h * f - ry * 0.85, cx + rr, top + h * f + ry * 0.85], 5, 175, fill=(126, 130, 140, 255), width=lw)
    _ell(d, cx, top, rx, ry, fill=(214, 218, 226, 255), outline=OUT, width=lw)               # rim
    _ell(d, cx, top + ry * 0.06, rx * 0.93, ry * 0.86, fill=(112, 116, 126, 255))           # empty inside
    _ell(d, cx, top + ry * 0.30, rb * 0.80, ry * 0.45, fill=(146, 150, 160, 255))
    _ell(d, cx - rx * 0.4, top - ry * 0.1, rx * 0.18, ry * 0.12, fill=(255, 255, 255, 170))
    # handle
    d.arc([cx - rx * 0.98, top - rx * 0.9, cx + rx * 0.98, top + rx * 0.55], 195, 345, fill=OUT, width=lw * 3)
    d.arc([cx - rx * 0.98, top - rx * 0.9, cx + rx * 0.98, top + rx * 0.55], 195, 345, fill=(160, 164, 172, 255), width=lw * 2)
    return _down(img, w)


def tap(w, t, air=(1e9, 1e9), drop=1e9):
    """wall tap (pipe from the left, spout pointing down). Returns (RGBA, spout tip xy in output px)."""
    W = w * SS; H = int(W * 2.2); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.02))
    brass, brass_d, brass_h = (196, 150, 58, 255), (140, 98, 30, 255), (246, 214, 130, 255)
    py = W * 0.50; ph = W * 0.13
    d.rectangle([0, py - ph / 2, W * 0.55, py + ph / 2], fill=brass, outline=OUT, width=lw)          # pipe
    d.rectangle([0, py - ph / 2 + lw, W * 0.55, py - ph * 0.1], fill=brass_h)
    d.rectangle([W * 0.08, py - ph * 0.75, W * 0.16, py + ph * 0.75], fill=brass_d, outline=OUT, width=lw)   # wall flange
    _ell(d, W * 0.62, py, W * 0.12, W * 0.12, fill=brass, outline=OUT, width=lw)                       # valve body
    d.rectangle([W * 0.585, py - W * 0.34, W * 0.655, py - W * 0.11], fill=brass_d, outline=OUT, width=lw)
    d.rounded_rectangle([W * 0.44, py - W * 0.40, W * 0.80, py - W * 0.31], radius=W * 0.04, fill=(170, 40, 40, 255), outline=OUT, width=lw)  # handle
    sx0, sx1 = W * 0.64, W * 0.78                                                                      # spout bends down
    d.rounded_rectangle([sx0, py - ph / 2, W * 0.86, py + ph / 2], radius=ph / 2, fill=brass, outline=OUT, width=lw)
    d.rectangle([W * 0.76, py, W * 0.86, py + W * 0.22], fill=brass, outline=OUT, width=lw)
    d.rectangle([W * 0.775, py + lw, W * 0.80, py + W * 0.20], fill=brass_h)
    tip = (W * 0.81, py + W * 0.22)
    _ell(d, tip[0], tip[1], W * 0.05, W * 0.02, fill=(60, 40, 20, 255))
    fx = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fx, 'RGBA')
    a0, a1 = air
    if a0 <= t < a1 + 0.6:                                                    # a dry puff of air: dust curls
        u = (t - a0) / (a1 + 0.6 - a0)
        for k in range(4):
            r = W * (0.04 + 0.10 * u + 0.025 * k); yy = tip[1] + W * (0.08 + 0.30 * u + 0.06 * k)
            xx = tip[0] + W * 0.05 * math.sin(k * 1.9 + u * 6)
            _ell(fd, xx, yy, r, r * 0.8, fill=(235, 232, 225, int(150 * (1 - u) * (1 - 0.2 * k))))
        fx = fx.filter(ImageFilter.GaussianBlur(W * 0.02))
    img.alpha_composite(fx)
    if t >= drop - 0.8:                                                        # one drop swells at the tip, then falls
        if t < drop:
            r = W * 0.035 * min(1.0, (t - drop + 0.8) / 0.8); dy = 0
        else:
            r = W * 0.035; dy = 0.5 * 9.8 * (t - drop) ** 2 * W * 1.4
        if tip[1] + dy < H - r * 2:
            dd = ImageDraw.Draw(img, 'RGBA'); y = tip[1] + r + dy
            dd.polygon([(tip[0], y - r * 2.2), (tip[0] - r, y), (tip[0] + r, y)], fill=(170, 210, 240, 235))
            _ell(dd, tip[0], y, r, r, fill=(170, 210, 240, 235), outline=(70, 110, 150, 255), width=max(2, lw // 2))
            _ell(dd, tip[0] - r * 0.35, y - r * 0.3, r * 0.3, r * 0.3, fill=(255, 255, 255, 230))
    out = _down(img, w); k = w / W
    return out, (tip[0] * k, tip[1] * k)
