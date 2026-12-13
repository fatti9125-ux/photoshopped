"""Kitchen props for Teen Bahuon, built from Google's open-source Noto Emoji vectors (SVG, Apache-2.0 / OFL, see
props_noto/LICENSE_noto_emoji_OFL.txt; source github.com/googlefonts/noto-emoji, 2D/svg).

The SVGs in props_noto/ are rendered with cairosvg and only arranged / lightly re-coloured here:

    old_kadhai(w)          🍲 pot of food, steam removed, the sabzi turned dry, dark and stale (last night's)
    tap(w, t, air, drop)   🚰 wall tap (glass cut off): a dry puff of air, then one drop  -> (RGBA, spout tip xy)
    bucket(w)              🪣 plastic balti (empty)
    laundry_basket(w)      🧺 basket heaped with 👚 blouse, 👕 shirt, 🧣 muffler
    calendar(w)            🗓 spiral calendar, five boxes in a row ringed red, a 🔑 in the first
    milk_bill(w)           🧾 receipt (the milk bill)
"""
import os, math, functools, io
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SVG = os.path.join(HERE, 'props_noto')


@functools.lru_cache(maxsize=32)
def _svg(code, size=1024):
    import cairosvg
    png = cairosvg.svg2png(url=os.path.join(SVG, f'emoji_u{code}.svg'), output_width=size, output_height=size, unsafe=True)
    return Image.open(io.BytesIO(png)).convert('RGBA')


def _crop(im):
    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    return im.crop(bb)


def _fit(im, w):
    return im.resize((max(1, int(w)), max(1, int(round(im.height * w / im.width)))), Image.LANCZOS)


# ------------------------------------------------------------------ last night's kadhai
DRY = {'#F7B03A': '#76482A', '#FFE36A': '#805A2C', '#D64C12': '#54281A', '#7F594B': '#422A1E', '#FE8D00': '#683A1C',
       '#92A51E': '#565428', '#FBE0BC': '#94683C', '#FBE0AF': '#90643A'}


@functools.lru_cache(maxsize=8)
def old_kadhai(w):
    """🍲 with the steam path dropped and the sabzi colours swapped for dry, dark, stale ones; a dried crust ring
    and a few cracks drawn on top"""
    import cairosvg, re
    s = open(os.path.join(SVG, 'emoji_u1f372.svg')).read()
    s = re.sub(r'<path style="opacity:0.6;fill:#EAEAEA;"[^>]*/>', '', s)          # the steam
    for k, v in DRY.items(): s = s.replace(f'fill:{k};', f'fill:{v};')
    img = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), output_width=1024, output_height=1024))).convert('RGBA')
    a = np.array(img).astype(np.float32); rgb = a[..., :3]
    sat = rgb.max(-1) - rgb.min(-1)
    food = (a[..., 3] > 200) & (sat > 18)
    fm = food.astype(np.uint8)
    edge = fm & (cv2.erode(fm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (37, 37))) == 0)
    rgb[edge > 0] = (60, 34, 16)                                                      # dried crust at the pot wall
    wall = (a[..., 3] > 200) & (np.abs(rgb - 47).max(-1) < 4)
    near = cv2.dilate(fm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (71, 71))) > 0
    rng = np.random.default_rng(11); stain = np.zeros((1024, 1024), np.uint8)
    for _ in range(30):
        x = int(rng.uniform(180, 850)); y = int(rng.uniform(340, 470))
        cv2.ellipse(stain, (x, y), (int(rng.uniform(12, 34)), int(rng.uniform(5, 12))), 0, 0, 360, 1, -1)
    rgb[(stain > 0) & wall & near] = (72, 46, 28)                                     # old splashes on the wall
    img = Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA'); dr = ImageDraw.Draw(img)
    fys, fxs = np.where(food & (edge == 0))
    for _ in range(10):                                                               # dry cracks
        i = int(rng.integers(len(fys))); x, y = float(fxs[i]), float(fys[i]); pts = [(x, y)]; ang = rng.uniform(0, math.pi)
        for _ in range(4):
            ang += rng.uniform(-0.7, 0.7); x += 24 * math.cos(ang); y += 10 * math.sin(ang)
            if not (0 <= int(y) < 1024 and 0 <= int(x) < 1024) or not food[int(y), int(x)]: break
            pts.append((x, y))
        if len(pts) > 1: dr.line(pts, fill=(46, 26, 12, 255), width=4)
    return _fit(_crop(img), w)


# ------------------------------------------------------------------ tap
@functools.lru_cache(maxsize=8)
def _tap_base(w):
    im = _svg('1f6b0', 1024).crop((0, 0, 1024, 545))
    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox(); im = im.crop(bb)
    s = w / im.width
    tip = ((224 - bb[0]) * s, (540 - bb[1]) * s)
    return _fit(im, w), tip


def tap(w, t, air=(1e9, 1e9), drop=1e9, fall=600):
    """the Noto tap; `fall` = px the drop falls before it is gone (into the bucket). Returns (RGBA, tip)"""
    base, tip = _tap_base(int(w))
    W, H = base.width, int(base.height + fall)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0)); img.alpha_composite(base)
    a0, a1 = air
    if a0 <= t < a1 + 0.6:                                     # dry puff of air: pale curls from the spout
        fx = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fx, 'RGBA')
        u = (t - a0) / (a1 + 0.6 - a0)
        for k in range(4):
            r = W * (0.03 + 0.07 * u + 0.018 * k); yy = tip[1] + W * (0.05 + 0.22 * u + 0.05 * k)
            xx = tip[0] + W * 0.04 * math.sin(k * 1.9 + u * 6)
            fd.ellipse([xx - r, yy - r * 0.8, xx + r, yy + r * 0.8], fill=(238, 236, 230, int(160 * (1 - u) * (1 - 0.2 * k))))
        img.alpha_composite(fx.filter(ImageFilter.GaussianBlur(W * 0.015)))
    if t >= drop - 0.8:                                        # one drop swells at the tip, then falls
        r = W * 0.022 * (min(1.0, (t - drop + 0.8) / 0.8) if t < drop else 1.0)
        dy = 0 if t < drop else 0.5 * 9.8 * (t - drop) ** 2 * W * 1.6
        if dy < fall - r * 2 and r > 0.5:
            d = ImageDraw.Draw(img, 'RGBA'); x, y = tip[0], tip[1] + r + dy
            d.ellipse([x - r, y - r, x + r, y + r * 1.3], fill=(120, 190, 240, 235), outline=(40, 110, 170, 255), width=max(1, int(r * 0.25)))
            d.polygon([(x - r * 0.7, y - r * 0.4), (x, y - r * 2.0), (x + r * 0.7, y - r * 0.4)], fill=(120, 190, 240, 235))
            d.ellipse([x - r * 0.45, y - r * 0.2, x - r * 0.05, y + r * 0.3], fill=(255, 255, 255, 200))
    return img, tip


# ------------------------------------------------------------------ bucket, bill
@functools.lru_cache(maxsize=8)
def bucket(w): return _fit(_crop(_svg('1faa3')), w)


@functools.lru_cache(maxsize=8)
def milk_bill(w): return _fit(_crop(_svg('1f9fe')), w)


# ------------------------------------------------------------------ laundry basket
@functools.lru_cache(maxsize=8)
def laundry_basket(w):
    bk = _svg('1f9fa', 1024)
    lay = Image.new('RGBA', (1024, 1024), (0, 0, 0, 0))
    lay.alpha_composite(bk)
    # clothes heaped inside: muffler at the back, shirt, the blouse on top hanging over the rim
    for code, size, xy, rot in (('1f9e3', 430, (300, 160), 18), ('1f455', 430, (470, 170), -14), ('1f45a', 470, (250, 200), 8)):
        c = _svg(code, 1024).resize((size, size), Image.LANCZOS).rotate(rot, resample=Image.BICUBIC, expand=True)
        lay.alpha_composite(c, xy)
    a = np.array(bk); front = np.array(lay)
    rows = np.arange(1024)[:, None] >= 440                    # basket front (rim + weave) goes back over the clothes
    m = rows & (a[..., 3] > 0)
    front[m] = a[m]
    return _fit(_crop(Image.fromarray(front)), w)


# ------------------------------------------------------------------ calendar
@functools.lru_cache(maxsize=8)
def calendar(w):
    im = _svg('1f5d3', 1024).copy(); d = ImageDraw.Draw(im)
    xs = [132, 236, 339, 442, 546, 649, 752, 855]; ys = [360, 458, 556, 654, 753, 851]
    r = 2                                                     # third row: five days in a row ringed red
    for c in range(5):
        x0, x1, y0, y1 = xs[c], xs[c + 1], ys[r], ys[r + 1]
        d.ellipse([x0 + 6, y0 + 6, x1 - 6, y1 - 6], outline=(214, 24, 30, 255), width=11)
    key = _svg('1f511', 1024).resize((72, 72), Image.LANCZOS)
    im.alpha_composite(key, (xs[0] + 16, ys[r] + 14))
    return _fit(_crop(im), w)


if __name__ == '__main__':
    import sys
    sh = Image.new('RGBA', (2400, 700), (190, 200, 180, 255)); x = 20
    for im in (old_kadhai(500), tap(400, 29.5, drop=29.4)[0], bucket(360), laundry_basket(480), calendar(420), milk_bill(260)):
        sh.alpha_composite(im, (x, 40)); x += im.width + 30
    sh.convert('RGB').save(sys.argv[1])
