"""Extra props for the full Khichdi story: khichdi thali, katori, Maa's masala bowl, burnt kadhai, steel dabba, paneer
bowl, rupee notes and sky clouds. Same painted look as khichdi-story/props.py (outlined shapes, soft highlights),
drawn at 3x and downsampled."""
import math, functools, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'khichdi-story'))
import props as P
from props import _ell, _rng, _down, _heap, _peppercorns, _khichdi_surface, _shape_mask, OUT

SS = 3

def _steel_dish(d, img, cx, cy, rx, ry, lw, deep=0.0):
    if deep: d.chord([cx - rx, cy - ry, cx + rx, cy + ry + deep], 0, 180, fill=(150, 152, 160, 255), outline=OUT, width=lw)
    _ell(d, cx, cy + ry * 0.10, rx, ry, fill=(122, 124, 132, 255), outline=OUT, width=lw)
    _ell(d, cx, cy, rx, ry, fill=(208, 211, 219, 255), outline=OUT, width=lw)
    _ell(d, cx, cy + ry * 0.03, rx * 0.86, ry * 0.82, fill=(180, 184, 194, 255))
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); _ell(ImageDraw.Draw(sh), cx - rx * 0.35, cy - ry * 0.35, rx * 0.35, ry * 0.22, fill=(255, 255, 255, 130))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(rx * 0.06)))

def _burn(img, cx, cy, rx, ry, k=0.75, seed=7):
    """darken a khichdi surface: scorched brown-black with charred specks"""
    a = np.asarray(img, np.float32).copy(); H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
    m = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) < 1
    tgt = np.array([62, 40, 22], np.float32); a[m, :3] = a[m, :3] * (1 - k) + tgt * k
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(out, 'RGBA'); r = _rng(seed)
    for _ in range(int(rx * ry / 90)):
        ang = r.uniform(0, 2 * math.pi); rr = math.sqrt(r.uniform(0, 1)) * 0.92
        x, y = cx + rx * rr * math.cos(ang), cy + ry * rr * math.sin(ang); s = r.uniform(0.01, 0.03) * rx
        _ell(d, x, y, s, s * 0.7, fill=(18, 12, 8, 230))
    return out

@functools.lru_cache(maxsize=16)
def plate(w, kind='khichdi'):
    """steel thali seen from the front, with a heap of khichdi (or burnt khichdi / an empty plate) and a spoon"""
    W = w * SS; H = int(W * 0.46); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.008))
    cx, cy, rx, ry = W / 2, H * 0.55, W * 0.47, W * 0.17
    _steel_dish(d, img, cx, cy, rx, ry, lw)
    if kind != 'empty':
        kx, ky, krx, kry = cx - rx * 0.12, cy - ry * 0.12, rx * 0.5, ry * 0.62
        dome = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(dome)
        _ell(dd, kx, ky + kry * 0.2, krx, kry, fill=(150, 110, 40, 255))
        img.alpha_composite(dome)
        img.alpha_composite(_khichdi_surface(W, H, krx * 0.96, kry * 0.92, kx, ky, seed=int(w) % 7 + 1))
        if kind == 'burnt': img = _burn(img, kx, ky, krx, kry * 1.1); d = ImageDraw.Draw(img, 'RGBA')
        # small katori of dahi / achaar at the right
        _ell(d, cx + rx * 0.58, cy - ry * 0.05, rx * 0.16, ry * 0.28, fill=(205, 208, 216, 255), outline=OUT, width=lw)
        _ell(d, cx + rx * 0.58, cy - ry * 0.03, rx * 0.13, ry * 0.21, fill=(196, 64, 30, 255) if kind != 'burnt' else (240, 236, 226, 255))
        # spoon
        d.line([cx + rx * 0.05, cy + ry * 0.45, cx + rx * 0.42, cy + ry * 0.62], fill=OUT, width=int(W * 0.022))
        d.line([cx + rx * 0.05, cy + ry * 0.45, cx + rx * 0.42, cy + ry * 0.62], fill=(214, 216, 224, 255), width=int(W * 0.013))
        _ell(d, cx + rx * 0.02, cy + ry * 0.42, rx * 0.07, ry * 0.12, fill=(214, 216, 224, 255), outline=OUT, width=lw)
    return _down(img, w)

@functools.lru_cache(maxsize=8)
def katori(w, full=True):
    W = w * SS; H = int(W * 0.72); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.02))
    cx, cy, rx = W / 2, H * 0.32, W * 0.46; ry = rx * 0.36
    d.chord([cx - rx, cy - ry * 2.5, cx + rx, cy + ry * 2.5], 0, 180, fill=(168, 170, 178, 255), outline=OUT, width=lw)
    _ell(d, cx, cy, rx, ry, fill=(218, 221, 229, 255), outline=OUT, width=lw)
    if full: img.alpha_composite(_khichdi_surface(W, H, rx * 0.86, ry * 0.78, cx, cy + ry * 0.05, seed=3))
    else: _ell(d, cx, cy + ry * 0.05, rx * 0.86, ry * 0.78, fill=(150, 152, 160, 255))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([cx - rx * 0.8, cy + ry * 0.9, cx - rx * 0.45, cy + ry * 2.2], fill=(255, 255, 255, 110))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(rx * 0.05)))
    return _down(_trim_bottom(img), w)

def _trim_bottom(img):
    bb = img.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    return img.crop((0, 0, img.width, bb[3])) if bb else img

@functools.lru_cache(maxsize=8)
def masala_bowl(w):
    """Maa's brass bowl with her secret masala: bhuni ajwain, haldi, kali mirch, a lump of gud"""
    W = w * SS; H = int(W * 0.95); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.014))
    cx, cy, rx = W / 2, H * 0.52, W * 0.46; ry = rx * 0.34
    d.chord([cx - rx, cy - ry * 2.6, cx + rx, cy + ry * 2.6], 0, 180, fill=(176, 120, 36, 255), outline=OUT, width=lw)        # brass body
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse([cx - rx * 0.75, cy + ry * 0.5, cx - rx * 0.3, cy + ry * 2.0], fill=(255, 226, 140, 140))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(rx * 0.06)))
    _ell(d, cx, cy, rx, ry, fill=(226, 172, 70, 255), outline=OUT, width=lw)
    _ell(d, cx, cy + ry * 0.04, rx * 0.88, ry * 0.8, fill=(120, 72, 24, 255))
    u = rx * 0.26
    _heap(d, img, cx - rx * 0.36, cy + ry * 0.05, u * 1.25, u * 0.42, (226, 160, 18), (252, 214, 90), (180, 110, 10), 1, None)          # haldi
    _heap(d, img, cx + rx * 0.22, cy - ry * 0.02, u * 1.35, u * 0.48, (128, 112, 70), (176, 160, 110), (90, 78, 44), 2,
          ([(96, 84, 50), (160, 146, 98), (70, 60, 36)], (u * 0.05, u * 0.09)))                                                      # ajwain
    _peppercorns(d, [(cx - rx * 0.05 + u * 0.5 * math.cos(k * 2.1) * (k % 3), cy + ry * 0.45 + u * 0.2 * math.sin(k * 2.1) * (k % 3)) for k in range(9)], u * 0.16)
    return _down(_trim_bottom(img), w)

@functools.lru_cache(maxsize=8)
def kadhai_burnt(w):
    im, (rcx, rcy), _ = P.kadhai(w)
    rx = w * 0.40 * 0.86; ry = rx * 0.42 * 0.76 / 0.86 * 0.86
    return _burn(im, rcx, rcy + w * 0.40 * 0.42 * 0.14, rx, ry * 1.05, k=0.82)

@functools.lru_cache(maxsize=8)
def kadhai_empty(w):
    im, (rcx, rcy), _ = P.kadhai(w)
    rx = w * 0.40 * 0.86; ry = w * 0.40 * 0.42 * 0.76
    a = np.asarray(im, np.float32).copy(); H, W = a.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
    cy = rcy + w * 0.40 * 0.42 * 0.14; m = (((xx - rcx) / rx) ** 2 + ((yy - cy) / (ry * 1.05)) ** 2) < 1
    a[m, :3] = np.array([44, 42, 47]) + (a[m, :3] - a[m, :3].mean(0)) * 0.08
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(out, 'RGBA')
    _ell(d, rcx - rx * 0.3, cy - ry * 0.2, rx * 0.35, ry * 0.25, fill=(120, 118, 126, 90))
    for k in range(7):                                                         # a few scraped grains left at the edge
        ang = 0.4 + k * 0.33; _ell(d, rcx + rx * 0.85 * math.cos(ang), cy + ry * 0.8 * math.sin(ang), w * 0.008, w * 0.006, fill=(190, 150, 70, 255))
    return out

@functools.lru_cache(maxsize=8)
def dabba(w):
    """steel patila full of khichdi (what Meera carries to the mela)"""
    W = w * SS; H = int(W * 0.9); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.012))
    cx, cy, rx = W / 2, H * 0.30, W * 0.42; ry = rx * 0.32; h = H * 0.52
    d.rectangle([cx - rx, cy, cx + rx, cy + h], fill=(176, 178, 188, 255))
    _ell(d, cx, cy + h, rx, ry, fill=(176, 178, 188, 255))
    d.line([cx - rx, cy, cx - rx, cy + h], fill=OUT, width=lw); d.line([cx + rx, cy, cx + rx, cy + h], fill=OUT, width=lw)
    d.arc([cx - rx, cy + h - ry, cx + rx, cy + h + ry], 0, 180, fill=OUT, width=lw)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sh).rectangle([cx - rx * 0.7, cy + h * 0.1, cx - rx * 0.45, cy + h * 0.95], fill=(255, 255, 255, 120))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(rx * 0.05)))
    for s in (-1, 1):                                                                                    # side handles
        d.arc([cx + s * rx - rx * 0.16, cy + h * 0.15, cx + s * rx + rx * 0.16, cy + h * 0.45], 90 if s < 0 else -90, 270 if s < 0 else 90, fill=OUT, width=int(W * 0.02))
    _ell(d, cx, cy, rx, ry, fill=(220, 222, 230, 255), outline=OUT, width=lw)
    img.alpha_composite(_khichdi_surface(W, H, rx * 0.9, ry * 0.82, cx, cy + ry * 0.04, seed=5))
    return _down(img, w)

@functools.lru_cache(maxsize=4)
def paneer_bowl(w):
    W = w * SS; H = int(W * 0.62); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.014))
    cx, cy, rx = W / 2, H * 0.35, W * 0.46; ry = rx * 0.34
    d.chord([cx - rx, cy - ry * 2.6, cx + rx, cy + ry * 2.6], 0, 180, fill=(196, 198, 206, 255), outline=OUT, width=lw)   # body hangs from the rim's middle line
    _ell(d, cx, cy, rx, ry, fill=(220, 222, 230, 255), outline=OUT, width=lw)
    _ell(d, cx, cy + ry * 0.05, rx * 0.86, ry * 0.8, fill=(206, 104, 40, 255))
    r = _rng(9)
    for _ in range(9):
        x = cx + r.uniform(-0.6, 0.6) * rx; y = cy + r.uniform(-0.45, 0.45) * ry; s = rx * 0.1
        d.rectangle([x - s, y - s * 0.6, x + s, y + s * 0.6], fill=(248, 240, 220, 255), outline=(150, 90, 40, 255), width=lw // 2)
    d.line([cx - rx * 0.5, cy - ry * 0.2, cx + rx * 0.4, cy + ry * 0.1], fill=(250, 250, 240, 200), width=int(W * 0.01))
    return _down(_trim_bottom(img), w)

@functools.lru_cache(maxsize=4)
def money(w, value=50):
    W = w * SS; H = int(W * 0.47); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(2, int(W * 0.012))
    col = {20: (214, 170, 80), 50: (110, 200, 196), 100: (170, 150, 210), 500: (180, 180, 170)}.get(value, (140, 190, 140))
    d.rounded_rectangle([lw, lw, W - lw, H - lw], radius=int(W * 0.03), fill=col + (255,), outline=OUT, width=lw)
    d.rounded_rectangle([W * 0.06, H * 0.12, W * 0.94, H * 0.88], radius=int(W * 0.02), outline=(255, 255, 255, 150), width=lw)
    _ell(d, W * 0.72, H * 0.5, W * 0.12, H * 0.28, fill=(255, 255, 255, 90))
    d.text((W * 0.12, H * 0.18), str(value), fill=(40, 40, 40, 255), font_size=int(H * 0.45))
    return _down(img, w)

@functools.lru_cache(maxsize=16)
def cloud(w, seed=0):
    """soft painted cumulus: white puffs, a lavender-grey belly, blurred edges"""
    W = w; H = int(w * 0.45); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); r = _rng(100 + seed)
    for k in range(14):
        x = W * r.uniform(0.15, 0.85); y = H * r.uniform(0.45, 0.7); s = W * r.uniform(0.08, 0.17)
        _ell(d, x, y, s, s * 0.8, fill=(250, 251, 255, 235))
    _ell(d, W * 0.5, H * 0.8, W * 0.38, H * 0.12, fill=(205, 212, 232, 200))
    for k in range(6):
        x = W * r.uniform(0.25, 0.75); y = H * r.uniform(0.3, 0.5); s = W * r.uniform(0.05, 0.1)
        _ell(d, x, y, s, s * 0.8, fill=(255, 255, 255, 255))
    return img.filter(ImageFilter.GaussianBlur(max(2, w * 0.012)))

if __name__ == '__main__':
    out = sys.argv[1]; sheet = Image.new('RGBA', (2600, 1300), (120, 80, 50, 255)); x = 20
    for im in (plate(500), plate(500, 'burnt'), katori(260), masala_bowl(300), kadhai_burnt(500)):
        sheet.alpha_composite(im, (x, 20)); x += im.width + 20
    x = 20
    for im in (dabba(400), paneer_bowl(400), money(260, 20), money(260, 50), cloud(700, 1)):
        sheet.alpha_composite(im, (x, 650)); x += im.width + 20
    sheet.convert('RGB').save(out)

@functools.lru_cache(maxsize=8)
def mudha(w):
    """cane mudha (village stool, knee height) seen from the front: woven hourglass body, round padded top"""
    W = w * SS; H = int(W * 1.05); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.012))
    cx = W / 2; top, bot = H * 0.14, H * 0.93; rx_t, rx_m, ry = W * 0.46, W * 0.30, W * 0.13
    pts = []
    for k in range(25):
        u = k / 24; y = top + (bot - top) * u; r = rx_m + (rx_t - rx_m) * (2 * u - 1) ** 2; pts.append((cx - r, y))
    pts += [(2 * cx - x, y) for x, y in reversed(pts)]
    d.polygon(pts, fill=(196, 150, 84, 255), outline=OUT, width=lw)
    for k in range(1, 12):                                                         # woven cane diagonals
        y = top + (bot - top) * k / 12; u = k / 12; r = rx_m + (rx_t - rx_m) * (2 * u - 1) ** 2
        d.line([cx - r * 0.95, y, cx + r * 0.95, y], fill=(150, 104, 52, 200), width=max(1, lw // 2))
    for s in (-1, 1):
        for k in range(-4, 5):
            d.line([cx + k * W * 0.07, top + ry * 0.5, cx + k * W * 0.07 + s * W * 0.05, bot - ry * 0.3], fill=(168, 120, 62, 120), width=max(1, lw // 2))
    _ell(d, cx, bot, rx_t * 0.98, ry * 0.8, fill=(160, 112, 58, 255), outline=OUT, width=lw)
    _ell(d, cx, top, rx_t, ry, fill=(150, 60, 50, 255), outline=OUT, width=lw)                 # cloth-covered seat
    _ell(d, cx - rx_t * 0.2, top - ry * 0.25, rx_t * 0.5, ry * 0.35, fill=(190, 92, 78, 170))
    return _down(img, w)

@functools.lru_cache(maxsize=8)
def chowki(w):
    """low wooden chowki (a little table a thali is set on), front view"""
    W = w * SS; H = int(W * 0.42); img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, 'RGBA'); lw = max(3, int(W * 0.010))
    th = H * 0.16; d.polygon([(W * 0.06, H * 0.02), (W * 0.94, H * 0.02), (W * 0.99, th), (W * 0.01, th)], fill=(150, 96, 52, 255), outline=OUT, width=lw)
    d.rectangle([W * 0.01, th, W * 0.99, th + H * 0.10], fill=(118, 72, 38, 255), outline=OUT, width=lw)
    for x in (0.05, 0.85):
        d.rectangle([W * x, th + H * 0.10, W * (x + 0.10), H * 0.98], fill=(124, 78, 40, 255), outline=OUT, width=lw)
    d.line([W * 0.08, H * 0.06, W * 0.6, H * 0.06], fill=(200, 150, 100, 160), width=lw)
    return _down(img, w)
