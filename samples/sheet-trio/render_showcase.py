"""Pose showcase for the three sheet characters (W1 green saree, W2 purple saree, M1 orange shirt).

Uses the green-screen-animation rig (sheet art, own eyes/mouth sprites) and adds the two lying poses:
  * lie_awake : breathing + blinks (eyes found with a tilt-tolerant pair search, lids from the painted eye)
  * lie_asleep: slow, deeper sleep breathing + drifting "z z Z"
Segments (all three characters side by side, 30 fps, 1920x1080):
  1 standing idle (silent breathing)  2 talking with hand gesture  3 floor sitting idle  4 floor sitting talking
  5 stool sitting idle  6 lying awake  7 lying asleep
Talking lips are the sheet's own mouth sprites on a 4-6 frame swap track (no audio).

Usage: python3 render_showcase.py <out.mp4> [--green]  (parts/ made by parse_sheet.py + find_face.py, see README)
"""
import sys, os, math, subprocess, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'green-screen-animation', 'tools'))
from rig import Character, blink_state, lip_track, eye_parts, hq_remap, inpaint_skin, resize, paste, split_pair

OW, OH, FPS = 1920, 1080, 30
CHARS = [('W1', 'Woman, green saree'), ('W2', 'Woman, purple saree'), ('M1', 'Man, orange shirt')]
COLS = [330, 960, 1590]
FLOOR = 930
GREEN = '--green' in sys.argv
STILLS = next(({int(x) for x in a.split('=')[1].split(',')} for a in sys.argv if a.startswith('--stills=')), None)   # debug: save these frames as PNG
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_R = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'

# ---------------- lying poses ----------------
def lie_eyes(img):
    """Two eye boxes on a tilted face: white blobs with a dark iris, in the head area, paired by distance (any angle)."""
    H, W = img.shape[:2]; reg = img[:int(H * 0.7), :int(W * 0.45)]
    rgb = reg[..., :3]; a = reg[..., 3] > 200; mx, mn = rgb.max(-1), rgb.min(-1)
    white = a & (mn > 170) & (mx - mn < 60)
    lab, n = ndimage.label(ndimage.binary_closing(np.pad(white, 8), iterations=5)[8:-8, 8:-8])
    c = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        area = int((lab[sl] == i + 1).sum())
        if area < 60 or (rgb[sl].max(-1) < 95).mean() < 0.1: continue
        c.append(dict(x0=sl[1].start, y0=sl[0].start, x1=sl[1].stop, y1=sl[0].stop, area=area,
                      cx=(sl[1].start + sl[1].stop) / 2, cy=(sl[0].start + sl[0].stop) / 2))
    best, bs = None, -1
    for i in range(len(c)):
        for j in range(i + 1, len(c)):
            A, B = c[i], c[j]; ew = max(A['x1'] - A['x0'], B['x1'] - B['x0'])
            d = math.hypot(A['cx'] - B['cx'], A['cy'] - B['cy'])
            if not (1.0 * ew < d < 3.5 * ew): continue
            s = (A['area'] + B['area']) * min(A['area'], B['area']) / max(A['area'], B['area'])
            if s > bs: bs, best = s, (A, B)
    return list(best) if best else []

# ---------------- blinks from the sheet's own eye sprites ----------------
STATE = {'lid45': 'half', 'lid80': 'half', 'half': 'half', 'closed': 'closed'}

def skin_match(spr, target):
    """Shift the sprite's skin-coloured pixels to the face skin next to the eye (dark lashes untouched)."""
    out = spr.copy(); rgb = out[..., :3]; a = out[..., 3] > 200; mx = rgb.max(-1)
    sk = a & (mx > 150) & (rgb[..., 0] > rgb[..., 2] + 25)
    if sk.sum() < 10: return out
    src = np.median(rgb[sk], axis=0); w = np.clip((mx - 90) / 60, 0, 1)[..., None]
    rgb[:] = np.clip(rgb * (1 - w) + rgb * ((target + 5) / (src + 5)) * w, 0, 255); return out

def skin_fill(img, hole, skin, sigma):
    """Fill the hole with a smooth skin field averaged only from nearby skin-coloured pixels (no brow/lash smear)."""
    out = img.copy(); ys, xs = np.where(hole)
    if not len(ys): return out
    m = int(sigma * 4); y0, y1 = max(0, ys.min() - m), min(img.shape[0], ys.max() + m); x0, x1 = max(0, xs.min() - m), min(img.shape[1], xs.max() + m)
    reg = img[y0:y1, x0:x1, :3]; h = hole[y0:y1, x0:x1]
    valid = (~h) & (img[y0:y1, x0:x1, 3] > 200) & (np.sqrt(((reg - skin) ** 2).sum(-1)) < 48)
    fill = np.zeros_like(reg); got = np.zeros(h.shape, bool)
    for sg in (sigma, sigma * 2, sigma * 4):
        den = ndimage.gaussian_filter(valid.astype(np.float32), sg)
        num = np.dstack([ndimage.gaussian_filter(reg[..., c] * valid, sg) for c in range(3)])
        ok = (den > 0.02) & ~got
        fill[ok] = num[ok] / den[ok, None]; got |= ok
    fill[~got] = skin
    r = out[y0:y1, x0:x1, :3]; r[h] = fill[h]; return out

def blink_layers(img, emasks, sprites, angle=0.0):
    """Per blink state, an RGBA layer: the painted eye is replaced by inpainted skin, then the sheet's half/closed
    eye sprite is fitted to the eye's own size (closed = only its lash line, the classic cartoon closed eye)."""
    H, W = img.shape[:2]; hole = np.zeros((H, W), bool); boxes = []
    for E in emasks:
        if E is None: continue
        for i, x in enumerate(E['cols']):
            y0 = int(E['upper'][i] - 1.6 * E['lwm'] - 2); y1 = int(E['lower'][i] + 1.2 * E['lwm'] + 2)
            hole[max(0, y0):min(H, y1), max(0, x - 1):min(W, x + 2)] = True
        boxes.append((E['cols'].min(), min(E['upper']) - E['lwm'], E['cols'].max() + 1, max(E['lower']) + E['lwm'],
                      np.median(np.concatenate([E['above'], E['below']]), axis=0)))
    if not boxes: return None
    hole = ndimage.binary_dilation(hole, iterations=3) & (img[..., 3] > 200)
    # skin tone per eye: brighter half of the skin-like pixels in a ring around the eye (socket shading excluded)
    rgb = img[..., :3]; mx = rgb.max(-1)
    skinlike = (img[..., 3] > 200) & (rgb[..., 0] > rgb[..., 1]) & (rgb[..., 1] > rgb[..., 2]) & (mx > 140) & (rgb[..., 0] - rgb[..., 2] > 30)
    yy, xx = np.mgrid[0:H, 0:W]
    for j, b in enumerate(boxes):
        eh = max(4, b[3] - b[1])
        ring = skinlike & ~hole & (xx > b[0] - 2 * eh) & (xx < b[2] + 2 * eh) & (yy > b[1] - 1.2 * eh) & (yy < b[3] + 2.5 * eh)
        if ring.sum() > 20:
            px = rgb[ring]; br = px.sum(-1); boxes[j] = b[:4] + (np.median(px[br >= np.median(br)], axis=0),)
    sig = max(3.0, float(np.median([b[3] - b[1] for b in boxes])) * 0.6)
    clean = img
    for b in boxes:                                                   # each eye filled with its own surrounding skin tone
        yy, xx = np.mgrid[0:H, 0:W]; near = (xx > b[0] - 12) & (xx < b[2] + 12) & (yy > b[1] - 12) & (yy < b[3] + 12)
        clean = skin_fill(clean, hole & near, b[4], sig)
    soft = ndimage.gaussian_filter(ndimage.binary_dilation(hole, iterations=2).astype(np.float32), 2.2)[..., None]
    order = sorted(range(len(boxes)), key=lambda i: boxes[i][0])      # left eye first (sprite pair is left, right)
    layers = {}
    for st in ('half', 'closed'):
        L = clean.copy()
        for side, i in enumerate(order):
            x0, y0, x1, y1, skin = boxes[i]; spr = sprites[st][side]; o = sprites['open'][side]
            k = (x1 - x0) * 1.12 / o.shape[1]
            s = resize(spr, spr.shape[1] * k, spr.shape[0] * k)
            if st == 'closed':                                        # keep the lash line only (lower part, dark pixels)
                rgb = s[..., :3]; yy = np.arange(s.shape[0])[:, None] / s.shape[0]
                s = s.copy(); s[..., 3] *= np.clip((110 - rgb.max(-1)) / 50, 0, 1) * (yy > 0.42)
            else: s = skin_match(s, skin)
            if abs(angle) > 0.5:
                pi = Image.fromarray(s.clip(0, 255).astype(np.uint8), 'RGBA').rotate(-angle, Image.BICUBIC, expand=True)
                s = np.array(pi).astype(np.float32)
            cy = (y0 + y1) / 2 + (0.12 * (y1 - y0) if st == 'closed' else 0)
            paste(L, s, (x0 + x1) / 2, cy)
        layers[st] = (L, soft)
    return layers

def apply_blink(img, layers, eye):
    st = STATE.get(eye) if isinstance(eye, str) else None
    if not layers or st is None: return img
    L, soft = layers[st]; out = img.copy()
    out[..., :3] = L[..., :3] * soft + img[..., :3] * (1 - soft); return out

class Lying:
    def __init__(self, ch, d, pose, sprites, eyes=True):
        self.img = np.array(Image.open(f'{d}/{pose}.png').convert('RGBA')).astype(np.float32)
        H, W = self.img.shape[:2]; self.H, self.W = H, W
        boxes = lie_eyes(self.img) if eyes else []
        self.em = [eye_parts(self.img, b, ch.px) for b in boxes]
        ang = math.degrees(math.atan2(boxes[1]['cy'] - boxes[0]['cy'], boxes[1]['cx'] - boxes[0]['cx'])) if len(boxes) == 2 else 0.0
        if len(boxes) == 2 and boxes[1]['cx'] < boxes[0]['cx']: ang = math.degrees(math.atan2(boxes[0]['cy'] - boxes[1]['cy'], boxes[0]['cx'] - boxes[1]['cx']))
        self.layers = blink_layers(self.img, self.em, sprites, ang) if self.em else None
        a = self.img[..., 3] > 128
        rows = np.where(a.any(1))[0]; self.bottom = rows.max() + 1
        # per-column top of the silhouette (the breathing lift fades from there down to the floor contact)
        self.top = np.array([np.argmax(a[:, x]) if a[:, x].any() else H for x in range(W)], np.float32)
        self.cache = {}
    def frame(self, eye, breath, chest=(0.22, 0.62)):
        key = eye
        if key not in self.cache:
            self.cache[key] = apply_blink(self.img, self.layers, eye)
        img = self.cache[key]
        if abs(breath) < 1e-3: return img
        H, W = self.H, self.W
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        u = np.clip((xx / W - chest[0]) / (chest[1] - chest[0]), 0, 1)
        bump = np.sin(np.pi * u) ** 2                                       # ribcage / belly region only
        span = np.maximum(1.0, self.bottom - self.top[None, :])
        w = np.clip((self.bottom - yy) / span, 0, 1)                        # 1 at the body's top edge, 0 on the floor
        return hq_remap(img, yy + breath * bump * w, xx)

# ---------------- output ----------------
def writer(path):
    return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS),
                             '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '15', '-preset', 'slow',
                             '-movflags', '+faststart', path], stdin=subprocess.PIPE)

def background():
    if GREEN: return Image.new('RGB', (OW, OH), (0, 255, 0))
    y = np.linspace(0, 1, OH)[:, None, None]
    top, mid, flo = np.array([246, 238, 222.]), np.array([236, 222, 196.]), np.array([214, 190, 150.])
    g = np.where(y < FLOOR / OH, top + (mid - top) * (y / (FLOOR / OH)), mid + (flo - mid) * np.clip((y - FLOOR / OH) * 6, 0, 1))
    bg = Image.fromarray(np.broadcast_to(g, (OH, OW, 3)).astype(np.uint8))
    d = ImageDraw.Draw(bg); d.line([(0, FLOOR + 6), (OW, FLOOR + 6)], fill=(196, 170, 128), width=3)
    return bg

def shadow(canvas, cx, w):
    if GREEN: return
    sh = Image.new('L', (int(w * 1.2) + 60, 70), 0); ImageDraw.Draw(sh).ellipse([30, 23, sh.width - 30, 47], fill=90)
    from PIL import ImageFilter
    sh = sh.filter(ImageFilter.GaussianBlur(8)); dark = Image.new('RGB', sh.size, (120, 95, 60))
    canvas.paste(dark, (int(cx - sh.width / 2), FLOOR - 35), sh)

def place(canvas, rgba, cx, scale, anchor_x, bottom):
    im = Image.fromarray(rgba.clip(0, 255).astype(np.uint8), 'RGBA')
    im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    canvas.paste(im, (int(round(cx - anchor_x * scale)), int(round(FLOOR - bottom * scale))), im)
    return im.width

def zzz(d, x, y, f, scale):
    for k in range(3):
        ph = ((f + k * 30) % 90) / 90
        a = int(255 * math.sin(math.pi * ph))
        size = int((22 + 16 * ph + k * 4) * scale / 0.55)
        font = ImageFont.truetype(FONT, size)
        d.text((x + 40 * ph * scale / 0.55 + k * 6, y - 90 * ph * scale / 0.55), 'Z' if k == 2 else 'z', font=font, fill=(60, 70, 140, a))

def main(out):
    chars = []
    for cid, label in CHARS:
        d = os.path.join(HERE, 'parts', cid); ch = Character(d)
        seed = zlib.crc32(cid.encode()) % 1000
        spr = {k: split_pair(np.array(Image.open(f'{d}/eyes_{k}.png').convert('RGBA')).astype(np.float32)) for k in ('open', 'half', 'closed')}
        blinks = {p: blink_layers(ch.poses[p]['img'], ch.poses[p]['emasks'], spr) for p in ch.poses}
        chars.append(dict(id=cid, label=label, ch=ch, boff=seed % 57, seed=seed, cache={}, blinks=blinks,
                          awake=Lying(ch, d, 'lie_awake', spr), asleep=Lying(ch, d, 'lie_asleep', spr, eyes=False),
                          anch={p: ch.feet_anchor(ch.poses[p]['img']) for p in ch.poses}))
    def face(c, p, m, e):
        k = (p, m, e)
        if k not in c['cache']: c['cache'][k] = apply_blink(c['ch'].face(p, m, 'open'), c['blinks'][p], e)
        return c['cache'][k]

    SEG = [('1  Idle  -  silent breathing', 'stand', 150), ('2  Talking  -  with hand gesture', 'gesture', 180),
           ('3  Sitting on the floor  -  idle', 'floor_idle', 150), ('4  Sitting on the floor  -  talking', 'floor_talk', 150),
           ('5  Sitting on a stool  -  idle', 'stool_idle', 150), ('6  Lying down  -  awake', 'lie_awake', 150),
           ('7  Lying down  -  asleep', 'lie_asleep', 180)]
    total = sum(s[2] for s in SEG)
    for c in chars:
        c['lips'] = lip_track(total, c['seed'], start=0)
    bg = background(); w = writer(out) if STILLS is None else None
    ft = ImageFont.truetype(FONT, 46); fl = ImageFont.truetype(FONT_R, 28)
    easeout = lambda u: 1 - (1 - max(0, min(1, u))) ** 2
    easein = lambda u: max(0, min(1, u)) ** 2
    F0 = 0
    for title, kind, n in SEG:
        for f in range(n):
            g = F0 + f
            if STILLS is not None and g not in STILLS: continue
            canvas = bg.copy(); d = ImageDraw.Draw(canvas, 'RGBA')
            for c, cx in zip(chars, COLS):
                ch = c['ch']; eye = blink_state(g, c['boff'])
                head = 1.5 * math.sin(2 * math.pi * g / 180)
                talk_head = head + (2.0 * math.sin(2 * math.pi * g / 26) if kind in ('gesture', 'floor_talk') else 0)
                def pose(p, mouth, hd=head, img=None):
                    P = ch.poses[p]; br = P['H'] * 0.006 * (0.5 - 0.5 * math.cos(2 * math.pi * g / 90))
                    im = ch.warp(p, img if img is not None else face(c, p, mouth, eye), head_deg=hd, breath=br)
                    ax, _ = c['anch'][p]; bot = np.where(P['img'][..., 3].max(1) > 20)[0].max() + 1
                    s = 0.80 if p.startswith('stand') else 0.76
                    shadow(canvas, cx, P['W'] * s * 0.55); place(canvas, im, cx, s, ax, bot)
                if kind == 'stand': pose('stand_neutral', 'REST')
                elif kind == 'gesture':
                    RAISE, LOWER = 20, n - 30
                    mouth = c['lips'][g] if RAISE + 5 <= f < LOWER else 'REST'
                    if f < RAISE or f >= LOWER + 6: pose('stand_neutral', 'REST')
                    else:
                        t = 1 - easeout((f - RAISE + 1) / 7) if f < RAISE + 7 else (easein((f - LOWER + 1) / 6) if f >= LOWER else 0.0)
                        pose('stand_talk', mouth, talk_head, ch.gesture_arm(face(c, 'stand_talk', mouth, eye), t))
                elif kind == 'floor_idle': pose('sit_floor', 'REST')
                elif kind == 'floor_talk': pose('sit_floor', c['lips'][g] if 8 <= f < n - 8 else 'REST', talk_head)
                elif kind == 'stool_idle': pose('sit_sofa', 'REST')
                else:
                    L = c['awake'] if kind == 'lie_awake' else c['asleep']; s = 0.52
                    if kind == 'lie_awake': img = L.frame(eye, L.H * 0.010 * (0.5 - 0.5 * math.cos(2 * math.pi * g / 90)))
                    else: img = L.frame('open', L.H * 0.018 * (0.5 - 0.5 * math.cos(2 * math.pi * g / 120)))
                    shadow(canvas, cx, L.W * s * 0.9)
                    place(canvas, img, cx, s, L.W / 2, L.bottom)
                    if kind == 'lie_asleep': zzz(d, cx - L.W * s * 0.32, FLOOR - L.bottom * s - 10, g, s)
                tw = d.textlength(c['label'], font=fl); d.text((cx - tw / 2, FLOOR + 40), c['label'], font=fl, fill=(70, 55, 40) if not GREEN else (0, 0, 0))
            # title bar (fades in over the first 8 frames of each segment)
            a = min(1.0, (f + 1) / 8)
            d.rounded_rectangle([OW / 2 - 560, 36, OW / 2 + 560, 112], 18, fill=(40, 28, 20, int(200 * a)))
            tw = d.textlength(title, font=ft); d.text((OW / 2 - tw / 2, 48), title, font=ft, fill=(255, 236, 170, int(255 * a)))
            if STILLS is not None:
                if g in STILLS: canvas.convert('RGB').save(f'{out}_{g:04d}.png')
            else: w.stdin.write(canvas.convert('RGB').tobytes())
        F0 += n
        print(title, 'done', flush=True)
    if w: w.stdin.close(); w.wait()

if __name__ == '__main__':
    main(sys.argv[1])
