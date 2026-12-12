"""Cutout-puppet rig built from one green-screen character sheet (parts produced by parse_sheet.py + find_face.py).

Follows .claude/skills/hindi-cartoon-animation/SKILL.md:
  * mouths = sprite swaps held 4-6 frames, REST at phrase breaks
  * blink  = 10 frames, lid slides down in steps (30/60/85 %), closed x3, opens over 4 frames; ~60 frame timer
  * talking head sway 2-3 deg, idle drift, breathing lift ~0.6 % of height
  * walk   = 15 frames per step / 30-frame cycle, body rises at the passing position
"""
import json, math
import os
import numpy as np
from PIL import Image
from scipy import ndimage

POSES = ['stand_neutral', 'stand_talk', 'sit_floor', 'sit_sofa']
BLINK = [0.3, 0.6, 0.85, 1.0, 1.0, 1.0, 0.85, 0.62, 0.38, 0.15]   # 10-frame eased blink, measured on the reference
LID = {'open': 0.0, 'half': 0.5, 'lid45': 0.45, 'lid80': 0.8, 'closed': 1.0}
ANCHOR = {'stand_neutral': 0.56, 'stand_talk': 0.56, 'sit_floor': 0.80, 'sit_sofa': 0.56}   # breathing pivot (fraction of height)

def load(p): return np.array(Image.open(p).convert('RGBA')).astype(np.float32)

def split_pair(rgba):
    lab, n = ndimage.label(ndimage.binary_dilation(rgba[..., 3] > 100, iterations=2))
    sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
    keep = list(np.argsort(sizes)[::-1][:2] + 1)
    parts = []
    for k in keep:
        sl = ndimage.find_objects(lab)[k - 1]; c = rgba[sl].copy(); c[..., 3] *= (lab[sl] == k); parts.append((sl[1].start, c))
    parts.sort(key=lambda t: t[0]); return [c for _, c in parts]

def resize(rgba, w, h):
    return np.array(Image.fromarray(rgba.clip(0, 255).astype(np.uint8)).resize((max(1, int(round(w))), max(1, int(round(h)))), Image.LANCZOS)).astype(np.float32)

def paste(dst, src, cx, cy):
    """alpha-composite src centred at (cx,cy) onto dst (both float RGBA)."""
    h, w = src.shape[:2]; x0 = int(round(cx - w / 2)); y0 = int(round(cy - h / 2))
    X0, Y0 = max(0, x0), max(0, y0); X1, Y1 = min(dst.shape[1], x0 + w), min(dst.shape[0], y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    s = src[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; d = dst[Y0:Y1, X0:X1]
    a = s[..., 3:4] / 255
    d[..., :3] = s[..., :3] * a + d[..., :3] * (1 - a)
    d[..., 3:4] = np.maximum(d[..., 3:4], s[..., 3:4])

def hq_remap(img, sy, sx):
    """Cubic resampling on premultiplied alpha (no dark/green fringes, much less softening than bilinear)."""
    a = img[..., 3:4] / 255.0
    pre = np.concatenate([img[..., :3] * a, img[..., 3:4]], -1)
    out = np.stack([ndimage.map_coordinates(pre[..., c], [sy, sx], order=3, mode='constant', cval=0, prefilter=True) for c in range(4)], -1)
    out = np.clip(out, 0, 255); al = out[..., 3:4]
    out[..., :3] = np.where(al > 0.5, out[..., :3] * 255.0 / np.maximum(al, 1e-3), 0)
    return np.clip(out, 0, 255)

def inpaint_skin(img, hole):
    """Biharmonic inpainting (smooth airbrush gradients) on a window around the hole."""
    from skimage.restoration import inpaint_biharmonic
    out = img.copy()
    if not hole.any(): return out
    ys, xs = np.where(hole); m = 12
    y0, y1, x0, x1 = max(0, ys.min() - m), ys.max() + m + 1, max(0, xs.min() - m), xs.max() + m + 1
    win = out[y0:y1, x0:x1, :3] / 255.0; hl = hole[y0:y1, x0:x1] | (out[y0:y1, x0:x1, 3] < 250)
    hl &= ndimage.binary_dilation(hole[y0:y1, x0:x1], iterations=m)   # only fill near the mouth, not outside the face
    res = inpaint_biharmonic(win, hl, channel_axis=-1)
    out[y0:y1, x0:x1, :3] = np.where(hole[y0:y1, x0:x1, None], np.clip(res * 255.0, 0, 255), out[y0:y1, x0:x1, :3])
    return out

def diffuse_fill(img, hole, iters=250):
    """fill hole pixels by repeated neighbour averaging (smooth skin patch), on a window around the hole."""
    out = img.copy()
    if not hole.any(): return out
    ys, xs = np.where(hole); m = 6
    y0, y1, x0, x1 = max(0, ys.min() - m), ys.max() + m + 1, max(0, xs.min() - m), xs.max() + m + 1
    win = out[y0:y1, x0:x1, :3].copy(); hl = hole[y0:y1, x0:x1]; known = ~hl & (out[y0:y1, x0:x1, 3] > 250) & (out[y0:y1, x0:x1, 1] <= out[y0:y1, x0:x1, 0])   # opaque, not green-tinted
    win[hl] = 0
    for _ in range(iters):
        acc = np.zeros_like(win); cnt = np.zeros(hl.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            acc += np.roll(np.roll(win * known[..., None], dy, 0), dx, 1); cnt += np.roll(np.roll(known, dy, 0), dx, 1)
        upd = (hl | ~known) & (cnt > 0) & ~known & hl
        if not upd.any(): break
        win[upd] = acc[upd] / cnt[upd][:, None]; known = known | upd
    for _ in range(20):   # relax the filled area so it blends with the airbrushed skin
        acc = sum(np.roll(np.roll(win, dy, 0), dx, 1) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))) / 4
        win[hl] = acc[hl]
    out[y0:y1, x0:x1, :3] = win
    return out

def eye_parts(img, box, px, glasses=False, ref=False):
    """Painted eye -> mask (white + iris + its own outline), per-column top/bottom, lash thickness, and a
    'skin under the lid' image made by biharmonic inpainting of the eye from the surrounding painted skin."""
    from skimage.restoration import inpaint_biharmonic
    H, W = img.shape[:2]
    bw, bh = box['x1'] - box['x0'], box['y1'] - box['y0']
    x0, x1 = int(max(0, box['x0'] - bw * 0.25)), int(min(W, box['x1'] + bw * 0.25))
    y0, y1 = int(max(0, box['y0'] - bh * 0.35)), int(min(H, box['y1'] + bh * 0.35))
    reg = img[y0:y1, x0:x1]; rgb = reg[..., :3]; op = reg[..., 3] > 200
    mx, mn = rgb.max(-1), rgb.min(-1)
    white = op & (mn > 175) & (mx - mn < 60)
    lab, n = ndimage.label(ndimage.binary_closing(np.pad(white, 20), iterations=int(6 * px))[20:-20, 20:-20])
    if n == 0: return None
    sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)); core = lab == int(np.argmax(sizes)) + 1
    # local skin tone from a ring around the eye (excluding dark brows/lashes and whites)
    ring = ndimage.binary_dilation(core, iterations=int(bh * 0.6)) & ~ndimage.binary_dilation(core, iterations=int(bh * 0.35))
    sk = ring & op & (mx > 120) & (mx - mn > 40)
    skin = np.median(rgb[sk], axis=0) if sk.sum() > 20 else np.array([240, 180, 140.0])
    d = np.sqrt(((rgb - skin) ** 2).sum(-1))
    lim = np.zeros_like(core)
    gx = 0.0 if glasses else 0.08; gy = 0.0 if glasses else 0.12
    lx0, lx1 = int(box['x0'] - x0 - bw * gx), int(box['x1'] - x0 + bw * gx)
    ly0, ly1 = int(box['y0'] - y0 - bh * gy), int(box['y1'] - y0 + bh * gy)
    lim[max(0, ly0):ly1, max(0, lx0):lx1] = True
    E = ndimage.binary_propagation(core, mask=op & (d > 70) & lim)
    E = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(E, 10), iterations=3)[10:-10, 10:-10])
    dark = op & (mx < 110)
    if glasses:   # lens tint confuses colour masks: eye = white + grey iris (rim is saturated brown), fitted ellipse
        iris = op & (mx < 150) & (mx - mn < 45)
        G = ndimage.binary_propagation(core, mask=(core | iris | white) & ndimage.binary_dilation(core, iterations=int(bh * 0.9)))
        G = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(G, 10), iterations=int(3 * px))[10:-10, 10:-10])
        gy, gx = np.where(G)
        ecx, ecy = (gx.min() + gx.max()) / 2, (gy.min() + gy.max()) / 2
        erx, ery = (gx.max() - gx.min()) / 2 + 2 * px, (gy.max() - gy.min()) / 2 + 2 * px
        yy_, xx_ = np.mgrid[0:E.shape[0], 0:E.shape[1]]
        E = ((xx_ - ecx) / erx) ** 2 + ((yy_ - ecy) / ery) ** 2 <= 1
        lim = ndimage.binary_dilation(E, iterations=int(4 * px))
    if ref:   # flat reference art: the eye opening is whatever its own black outline encloses
        from skimage.morphology import convex_hull_image
        outl = op & (mx < 80)
        closed_ = ndimage.binary_closing(np.pad(outl, 30), iterations=max(2, int(bh * 0.08)))[30:-30, 30:-30]
        filled = ndimage.binary_fill_holes(closed_ | (core & lim))
        lab2, n2 = ndimage.label(filled & lim)
        best = None
        for k in range(1, n2 + 1):
            m = lab2 == k
            if (m & core).any() and (best is None or m.sum() > best.sum()): best = m
        E = best if best is not None else core
        E = ndimage.binary_opening(E, iterations=max(2, int(bh * 0.10))) | (core & lim)      # cut hair-strand protrusions
        ref_hull = ndimage.binary_erosion(E, iterations=max(2, int(bh * 0.08)))     # inside the outline
        if ref_hull.sum() < 20: ref_hull = core
    # the eye OPENING = what the black outline encloses, minus the outline itself (measured where white meets it)
    from skimage.morphology import convex_hull_image as _hull
    labw, nw = ndimage.label(white & lim); O = None
    if nw:
        szw = ndimage.sum(np.ones(labw.shape), labw, range(1, nw + 1)); seedw = labw == int(np.argmax(szw)) + 1
        cyw = np.where(seedw.any(1))[0].mean()
        D = op & (mx < np.where(np.arange(mx.shape[0])[:, None] < cyw, 72, 125))   # brown lower outline counts
        near = ndimage.binary_dilation(_hull(seedw), iterations=max(3, int(bh * 1.0))) & lim
        F = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad((D | white | seedw) & near, 4), iterations=1)[4:-4, 4:-4])
        cyw = np.where(seedw.any(1))[0].mean()
        tr, br = [], []
        for c in np.where(seedw.any(0))[0]:
            fy = np.where(F[:, c])[0]; wy = np.where(seedw[:, c])[0]
            if len(fy) == 0: continue
            if D[fy.min():wy.min(), c].all() and wy.min() > fy.min(): tr.append(wy.min() - fy.min())
            if D[wy.max() + 1:fy.max() + 1, c].all() and fy.max() > wy.max(): br.append(fy.max() - wy.max())
        lt = float(np.median(tr)) if tr else 3.0 * px; bt = float(np.median(br)) if br else 2.0 * px
        dist = ndimage.distance_transform_edt(np.pad(F, 1))[1:-1, 1:-1]
        thick = np.where(np.arange(F.shape[0])[:, None] < cyw, lt, bt) * 0.8
        I = F & (dist > thick)
        labi, ni = ndimage.label(I)
        if ni:
            ov = ndimage.sum(seedw, labi, range(1, ni + 1)); I = labi == int(np.argmax(ov)) + 1
            I = ndimage.binary_opening(I, iterations=1) | (seedw & I)
            I = _hull(I) & ndimage.binary_dilation(I, iterations=2)
            I = ndimage.binary_fill_holes(I)
            I |= ndimage.binary_dilation(seedw, iterations=1) & ~D
            I = ndimage.binary_fill_holes(I)
            O = I if I.sum() > 20 else None
    E = ndimage.binary_dilation(E, iterations=max(1, int(0.75 * px)))   # include the anti-aliased outline edge
    cols = np.where(E.any(0))[0]
    if len(cols) < 4: return None
    a_ = max(2, int(2.5 * px))
    top = np.zeros(len(cols)); bot = np.zeros(len(cols)); bs = np.zeros(len(cols), int); lw = np.zeros(len(cols), int)
    above = np.zeros((len(cols), 3)); below = np.zeros((len(cols), 3))
    for i, cx in enumerate(cols):
        yy = np.where(E[:, cx])[0]; t0, b0 = yy.min(), yy.max(); h = b0 - t0 + 1
        top[i], bot[i] = t0, b0
        seg = dark[t0:t0 + max(2, int(h * 0.5)), cx]
        idx = np.where(seg)[0]
        if len(idx):
            s0 = idx[0]; e0 = s0
            while e0 + 1 < len(seg) and seg[e0 + 1]: e0 += 1
            bs[i], lw[i] = t0 + s0, e0 - s0 + 1
        else:
            bs[i], lw[i] = t0, max(2, int(1.5 * px))
        above[i] = rgb[max(0, t0 - a_), cx]; below[i] = rgb[min(rgb.shape[0] - 1, b0 + a_), cx]
    if glasses:   # lid colour = skin seen through the lens (rim pixels around the eye are not skin)
        lens_skin = op & lim & ~E & (mx > 140) & (mx - mn > 35) & (d < 60)
        sc = np.median(rgb[lens_skin], axis=0) if lens_skin.sum() > 20 else skin
        above[:] = sc; below[:] = sc
    # smooth sampled skin along the eye so the lid has no vertical streaks
    sg = max(1.5, 2.0 * px)
    above = ndimage.gaussian_filter1d(above, sg, axis=0, mode='nearest'); below = ndimage.gaussian_filter1d(below, sg, axis=0, mode='nearest')
    above = above * 0.45 + skin[None, :] * 0.55; below = below * 0.45 + skin[None, :] * 0.55   # lid = face skin tone, not eyeshadow
    lwm = float(np.median(lw[(lw > 0) & (lw < np.percentile(lw, 60) + 1)])) if (lw > 0).any() else 3.0
    # smooth contours: lid starts under the original upper lash line and closes onto the bottom contour
    upper = ndimage.gaussian_filter1d(np.minimum(bs + lw, top + (bot - top) * 0.35).astype(float), sg * 3.0, mode="nearest")
    lower = ndimage.gaussian_filter1d(bot.astype(float) - 0.3 * lwm, sg * 3.0, mode="nearest")
    # converge the two contours into the eye corners (no square ends)
    n_ = len(cols); ii = (np.arange(n_) + 0.5) / n_
    wnd = np.clip(np.sin(np.pi * ii) * 1.6, 0, 1) ** 0.7
    mid = (upper + lower) / 2
    upper = mid + (upper - mid) * wnd; lower = mid + (lower - mid) * wnd
    lash_px = rgb[dark & E]
    lash_col = np.median(lash_px, axis=0) if len(lash_px) else np.array([30, 20, 20.0])
    # gaze: the eye interior (inside the outline) and the sclera colour, for moving the iris
    interior = ndimage.binary_erosion(ref_hull, iterations=1) if ref else ndimage.binary_erosion(E, iterations=max(2, int(lwm * 0.9)))
    scl = rgb[white & interior]
    sclera = np.median(scl, axis=0) if len(scl) > 10 else np.array([250, 250, 250.0])
    return dict(cols=cols + x0, upper=upper + y0, lower=lower + y0, lwm=lwm, lash=lash_col, above=above, below=below,
                interior=interior, white=white & interior, off=(x0, y0), sclera=sclera,
                Emask=E, Omask=O, skin=_cheek_skin(rgb, op, E, skin), ref=ref)

def _cheek_skin(rgb, op, E, fallback):
    ys, xs = np.where(E)
    if len(ys) == 0: return fallback
    h = ys.max() - ys.min() + 1
    band = np.zeros_like(E); band[min(rgb.shape[0] - 1, ys.max() + int(h * 0.35)):min(rgb.shape[0], ys.max() + int(h * 0.9)), xs.min():xs.max() + 1] = True
    mx, mn = rgb.max(-1), rgb.min(-1)
    sk = band & op & (mx > 150) & (mx - mn > 35)
    return np.percentile(rgb[sk], 60, axis=0) if sk.sum() > 30 else fallback

def gaze_shift(img, E, g, px):
    """move the iris (with its highlights) as one solid shape inside its own eye; g in [-1, 1]; no wrap-around"""
    if E is None or abs(g) < 1e-3 or 'interior' not in E: return img
    from skimage.morphology import convex_hull_image
    x0, y0 = E['off']; inter = E['interior']; h, w = inter.shape
    reg = img[y0:y0 + h, x0:x0 + w]; rgb = reg[..., :3]; mn = rgb.min(-1)
    dark = inter & (mn < 150)
    lab_, n_ = ndimage.label(dark)
    if n_ == 0: return img
    sz = ndimage.sum(np.ones(lab_.shape), lab_, range(1, n_ + 1)); core = lab_ == int(np.argmax(sz)) + 1
    iris = convex_hull_image(core) & inter                       # includes the white highlight dots
    if iris.sum() < 20: return img
    xs = np.where(iris.any(0))[0]; iw = xs.max() - xs.min() + 1
    hx = np.where(inter.any(0))[0]
    room = (hx.max() - xs.max()) if g > 0 else (xs.min() - hx.min())
    dx = int(round(np.sign(g) * min(abs(g) * iw * 0.30, max(0, room - 3))))
    if dx == 0: return img
    out = img.copy(); o = out[y0:y0 + h, x0:x0 + w]
    o[..., :3] = np.where(iris[..., None], E['sclera'], o[..., :3])
    sh_m = np.zeros_like(iris); sh_rgb = np.zeros_like(rgb)
    if dx > 0: sh_m[:, dx:] = iris[:, :-dx]; sh_rgb[:, dx:] = rgb[:, :-dx]
    else: sh_m[:, :dx] = iris[:, -dx:]; sh_rgb[:, :dx] = rgb[:, -dx:]
    sh_m &= inter
    o[..., :3] = np.where(sh_m[..., None], sh_rgb, o[..., :3])
    ring = inter & ~ndimage.binary_erosion(inter, iterations=max(2, int(iw * 0.08)))   # keep the drawn outline edge
    o[..., :3] = np.where((ring & (mn < 120))[..., None], rgb, o[..., :3])
    return out

def eyelid_ref(img, E, t, px):
    """Reference blink (frame-by-frame study of the 5-bahu video): a flat lid in the face's own skin tone (a touch
    rosier) slides down INSIDE the eye opening. The drawn lash line and outline are never painted over, and no
    extra dark stroke is drawn. t in [0, 1] = fraction of the opening covered."""
    if E is None or t <= 0 or E.get('Omask') is None: return img
    x0, y0 = E['off']; O = E['Omask']; h, w = O.shape
    cols = np.where(O.any(0))[0]
    if len(cols) < 4: return img
    top = np.array([np.where(O[:, c])[0].min() for c in cols], float); bot = np.array([np.where(O[:, c])[0].max() for c in cols], float)
    sg = max(0.8, len(cols) * 0.02)
    top = ndimage.gaussian_filter1d(top, sg, mode='nearest') - 0.8; bot = ndimage.gaussian_filter1d(bot, sg, mode='nearest') + 1.3
    L = top + (bot - top) * float(np.clip(t, 0, 1))
    T = np.full(w, 1e9); T[cols] = top; LL = np.full(w, -1e9); LL[cols] = L
    yy = np.arange(h)[:, None] + 0.5
    Od = ndimage.binary_dilation(O, iterations=max(1, int(round(0.8 * px))))
    soft = ndimage.gaussian_filter(Od.astype(np.float32), 0.7)
    cover = np.clip(np.minimum(yy - T[None] + 0.5, LL[None] - yy + 0.5), 0, 1) * np.clip(soft * 1.6, 0, 1)
    out = img.copy(); reg = out[y0:y0 + h, x0:x0 + w]; rgb = reg[..., :3]
    skin = np.asarray(E['skin'], np.float32)
    lidc = np.clip(skin * np.array([0.985, 0.925, 0.935], np.float32), 0, 255)
    g = np.clip((yy - T[None]) / max(2.0, (bot - top).max()), 0, 1)
    shade = 1 - 0.07 * (1 - g) - 0.05 * np.clip(1 - (LL[None] - yy) / max(1.5, 1.6 * px), 0, 1) * (t < 0.999)
    col = lidc[None, None] * shade[..., None]
    reg[..., :3] = col * cover[..., None] + rgb * (1 - cover[..., None])
    return out

eyelid = eyelid_ref

class Character:
    def __init__(self, d):
        self.d = d; self.rig = json.load(open(f'{d}/rig.json'))
        self.px = float(self.rig.get('scale_from_low', 1.0))   # pixel-size factor vs the 3840-wide tuning
        import os
        self.ovr = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overrides.json'))).get(os.path.basename(d.rstrip('/')), {})
        try: eyes = {k: split_pair(load(f'{d}/eyes_{k}.png')) for k in ('open', 'half', 'closed')}
        except Exception: eyes = None
        if eyes is not None and any(len(v) < 2 for v in eyes.values()): eyes = None   # lids are built from the pose's own eyes
        self.mouth_src = {k: load(f'{d}/mouth_{k}.png') for k in ('REST', 'A', 'E', 'O', 'U', 'MBP')}
        self._fix_mouths()
        self.poses = {}
        for p in POSES:
            self.poses[p] = self._prep_pose(p, eyes)
        self.walk = self._prep_walk()
        self.gesture = self._prep_gesture()
        self.arms = {p: self._prep_arm(p) for p in POSES}
        # puppet arm kits (prep_kit_char.py): body + forearm pieces cut from the character's own drawings
        self.kits = {}
        for p in POSES:
            kp = f'{d}/kit_{p}.json'
            if os.path.exists(kp):
                K = json.load(open(kp)); K['down'] = load(f'{d}/kit_{p}_down.png')
                K['up'] = K['down'] if K.get('up_is_down') else load(f'{d}/kit_{p}_up.png')
                K['cap'] = load(f'{d}/kit_{p}_cap.png')
                for k in ('down', 'up'):                                  # crop box of each piece (+ swing room)
                    a = K[k][..., 3] > 2; ys, xs = np.where(a)
                    ex, ey = K['elbow']; R = float(np.sqrt((xs - ex) ** 2 + (ys - ey) ** 2).max()) + 6 if len(xs) else 0
                    K[k + '_R'] = R
                self.kits[p] = K; self.arms[p] = None

    def _fix_mouths(self):
        """Mouth position must agree across poses (measured relative to the eyes, in eye-distance units).
        The gesture pose is drawn with an OPEN mouth whose centre sits lower than the lips, so it always takes the
        closed-lip position from the other poses; the drawn open mouth is still erased where it really is (orig_c)."""
        rel = {}
        for p in POSES:
            r = self.rig[p]; L, R, M = r['eyeL'], r['eyeR'], r['mouth']
            ex = ((L['x0'] + L['x1']) / 2 + (R['x0'] + R['x1']) / 2) / 2; ey = ((L['y0'] + L['y1']) / 2 + (R['y0'] + R['y1']) / 2) / 2
            d = (R['x0'] + R['x1']) / 2 - (L['x0'] + L['x1']) / 2
            M['orig_c'] = [(M['x0'] + M['x1']) / 2, (M['y0'] + M['y1']) / 2]
            rel[p] = (((M['x0'] + M['x1']) / 2 - ex) / d, ((M['y0'] + M['y1']) / 2 - ey) / d, (M['x1'] - M['x0']) / d, ex, ey, d, M.get('how', ''))
        closed = [p for p in ('stand_neutral', 'sit_floor', 'sit_sofa') if rel[p][6].startswith('lips')]
        if len(closed) < 2: return            # moustached faces: mouth is anchored under the moustache instead
        mx = np.median([rel[p][0] for p in closed]); my = np.median([rel[p][1] for p in closed]); mw = np.median([rel[p][2] for p in closed])
        for p, (rx, ry, rw, ex, ey, d, how) in rel.items():
            if p == 'stand_talk' or abs(rx - mx) > 0.12 or abs(ry - my) > 0.12:
                M = self.rig[p]['mouth']; w = mw * d; h = max(2, M['y1'] - M['y0'])
                cx, cy = ex + mx * d, ey + my * d
                lpc = M.get('lip_pose_colour') or next((self.rig[q]['mouth'].get('lip_pose_colour') for q in closed if self.rig[q]['mouth'].get('lip_pose_colour')), None)
                self.rig[p]['mouth'] = dict(x0=cx - w / 2, x1=cx + w / 2, y0=cy - h / 2, y1=cy + h / 2, how='lips+anchored', orig_c=M['orig_c'], lip_pose_colour=lpc)

    def _recolour(self, spr):
        """Shift the sprite's lip pixels to the lip colour drawn on the poses (teeth, tongue and mouth interior untouched)."""
        if not self.ovr.get('match_pose_lips'): return spr
        tgt = [self.rig[p]['mouth'].get('lip_pose_colour') for p in ('stand_neutral', 'sit_floor', 'sit_sofa')]
        tgt = [t for t in tgt if t]
        if not tgt: return spr
        tgt = np.median(np.array(tgt), axis=0); src = np.array(self.rig['lip_colour'], np.float32)
        if np.sqrt(((tgt - src) ** 2).sum()) < 35: return spr
        out = spr.copy(); rgb = out[..., :3]
        lip = (np.sqrt(((rgb - src) ** 2).sum(-1)) < 110) & (rgb.min(-1) < 190) & (rgb.max(-1) > 45) & (out[..., 3] > 0)
        ratio = (tgt + 8) / (src + 8)
        rgb[lip] = np.clip(rgb[lip] * ratio, 0, 255)
        return out

    # ---------------- per-pose preparation ----------------
    def _prep_pose(self, p, eyes):
        img = load(f'{self.d}/{p}.png'); r = self.rig[p]; H, W = img.shape[:2]
        L, R = r['eyeL'], r['eyeR']; M = r['mouth']
        lc = ((L['x0'] + L['x1']) / 2, (L['y0'] + L['y1']) / 2); rc = ((R['x0'] + R['x1']) / 2, (R['y0'] + R['y1']) / 2)
        dist = rc[0] - lc[0]
        # eye sprites, fitted per eye (the far eye in 3/4 view is narrower)
        skin_c = np.array(r.get('skin', [230, 180, 150]), np.float32)
        gl = self.ovr.get('glasses', False)
        rf = self.rig.get('style') == 'ref'
        emasks = [eye_parts(img, L, self.px, gl, rf), eye_parts(img, R, self.px, gl, rf)]
        eye_sp = {}
        for st in (('half', 'closed') if eyes is not None else ()):
            lst = []
            for side, box in ((0, L), (1, R)):
                o = eyes['open'][side]; kx = (box['x1'] - box['x0']) / o.shape[1]; ky = (box['y1'] - box['y0']) / o.shape[0]
                s = eyes[st][side]
                lst.append((resize(s, s.shape[1] * kx * 1.08, s.shape[0] * ky * 1.08), ((box['x0'] + box['x1']) / 2, (box['y0'] + box['y1']) / 2)))
            eye_sp[st] = lst
        # mouth sprites: scale from detected lips, else from the eye-pair scale
        rest = self.mouth_src['REST']
        eye_pair_w = R['x1'] - L['x0']
        if M.get('how', '').startswith('lips'): km = (M['x1'] - M['x0']) / rest.shape[1] * 1.2   # sprite lips are drawn narrower than the pose lips
        else: km = eye_pair_w * 0.40 / rest.shape[1]
        km = float(np.clip(km, eye_pair_w * 0.36 / rest.shape[1], eye_pair_w * 0.70 / rest.shape[1]))
        mc = ((M['x0'] + M['x1']) / 2, (M['y0'] + M['y1']) / 2)
        if M.get('how', '').startswith('moustache'): mc = (mc[0], mc[1] + rest.shape[0] * km * 0.35)   # mouth sits just under the moustache
        mouths = {k: resize(v, v.shape[1] * km, v.shape[0] * km) for k, v in self.mouth_src.items()}
        # clean face: remove the drawn mouth so smaller sprites leave no remnants
        mw = rest.shape[1] * km; mh = max(rest.shape[0] * km, mw * 0.35)
        yy, xx = np.mgrid[0:H, 0:W]
        dark = img[..., :3].max(-1) < 75
        skin = np.array(r.get('skin', [230, 180, 150]), np.float32)
        nonskin = np.sqrt(((img[..., :3] - skin) ** 2).sum(-1)) > 60
        lipc = np.array((M.get('lip_pose_colour') if self.ovr.get('match_pose_lips') else None) or self.rig.get('lip_colour', [200, 30, 40]), np.float32)
        hole = np.zeros((H, W), bool)
        centres = [mc] + ([tuple(M['orig_c'])] if M.get('orig_c') and M.get('how', '').endswith('anchored') else [])
        op = img[..., 3] > 200
        lipness = np.sqrt(((img[..., :3] - skin) ** 2).sum(-1))
        for c0 in centres:   # erase the drawn mouth both where the sprite goes and where the sheet drew it
            # the drawn lips = non-skin region grown from the mouth centre (stops at skin, so the nose stays)
            box = (np.abs(xx - c0[0]) < mw * 1.0) & (yy > c0[1] - mw * 0.42) & (yy < c0[1] + mw * 0.6)
            if self.rig.get('style') == 'ref':
                Mb = M; box = (xx > Mb['x0'] - mw * 0.12) & (xx < Mb['x1'] + mw * 0.12) & (yy > Mb['y0'] - mh * 0.15) & (yy < Mb['y1'] + mh * 0.3)
            seed = (((xx - c0[0]) / (mw * 0.12)) ** 2 + ((yy - c0[1]) / (mh * 0.25)) ** 2 < 1) & (lipness > 45) & op
            lips = ndimage.binary_propagation(seed, mask=(lipness > 45) & op & box) if seed.any() else np.zeros((H, W), bool)
            lips = ndimage.binary_closing(lips, iterations=max(1, int(2 * self.px)))
            hole |= ndimage.binary_dilation(lips, iterations=max(2, int(3 * self.px)))
            # where the sprite will sit, also clear a small core (the sprite's own outline covers it)
            hole |= ((((xx - c0[0]) / (mw * 0.55)) ** 2 + ((yy - c0[1]) / (mh * 0.9)) ** 2 < 1) & (box if self.rig.get('style') == 'ref' else True))
        # moustache overlay: dark hair pixels around/above the mouth, redrawn (soft edge) over the mouth sprite
        mo_reg = (np.abs(xx - mc[0]) < mw * 1.3) & (yy > mc[1] - dist * 0.45) & (yy < mc[1] + mh * 0.9) & (img[..., 3] > 200)
        mx = img[..., :3].max(-1); mn = img[..., :3].min(-1)
        hairness = np.maximum(np.clip((115 - mx) / 45, 0, 1),                                   # black moustache
                              np.clip((34 - (mx - mn)) / 10, 0, 1) * (mx > 120) * (yy < mc[1] - mh * 0.1))   # grey moustache
        must = img.copy(); must[..., 3] = np.where(mo_reg, hairness * 255, 0)
        has_moustache = ((must[..., 3] > 128) & (yy < mc[1] - mh * 0.1)).sum() > dist * dist * 0.05   # hair ABOVE the mouth
        fill = hole & ndimage.binary_erosion(img[..., 3] > 250, iterations=max(3, int(5 * self.px)))   # never touch the face silhouette
        if has_moustache: fill = fill | (mo_reg & (hairness > 0.3))     # repaint skin under the moustache too (no dark bleed)
        clean = inpaint_skin(img, fill)
        chin = lc[1] + dist * 1.55; neck = lc[1] + dist * 2.05
        return dict(img=img, clean=clean, eyes=eye_sp, emasks=emasks, mouths=mouths, mc=mc, must=must if has_moustache else None,
                    face=((lc[0] + rc[0]) / 2, (lc[1] + rc[1]) / 2), dist=dist, chin=chin, neck=neck, H=H, W=W)

    # ---------------- face state ----------------
    def face(self, p, mouth='REST', eye='open', gaze=0.0):
        P = self.poses[p]
        if mouth == 'REST' and p != 'stand_talk' and not self.rig[p].get('open_mouth_art'):
            out = P['img'].copy()                      # original artwork, untouched
        else:
            out = P['clean'].copy()
            paste(out, P['mouths'][mouth], *P['mc'])
            if P['must'] is not None:
                a = P['must'][..., 3:4] / 255; out[..., :3] = P['must'][..., :3] * a + out[..., :3] * (1 - a)
        if gaze:
            for em in P['emasks']: out = gaze_shift(out, em, gaze, self.px)
        t = LID.get(eye, 0.0) if isinstance(eye, str) else float(eye)
        if t > 0:
            for em in P['emasks']: out = (eyelid_ref if (em is not None and em.get('ref')) else eyelid)(out, em, t, self.px)
        return out

    # ---------------- warp: head sway + breathing ----------------
    def warp(self, p, img, head_deg=0.0, breath=0.0, head_dy=0.0):
        P = self.poses[p]; H, W = img.shape[:2]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        piv = (P['face'][0], P['neck'])
        w = np.clip((P['neck'] - yy) / max(1.0, P['neck'] - P['chin']), 0, 1); w = w * w * (3 - 2 * w)
        th = -math.radians(head_deg) * w
        sx = piv[0] + (xx - piv[0]) * np.cos(th) - (yy - piv[1]) * np.sin(th)
        sy = piv[1] + (xx - piv[0]) * np.sin(th) + (yy - piv[1]) * np.cos(th)
        anchor = ANCHOR[p] * H; sh = P['neck'] + P['dist'] * 0.5
        lift = breath * np.clip((anchor - yy) / max(1.0, anchor - sh), 0, 1) + head_dy * w
        sy = sy + lift
        return hq_remap(img, sy, sx)

    # ---------------- gesture arm: raise from rest / lower back to rest ----------------
    @staticmethod
    def feet_anchor(img):
        a = img[..., 3] > 128; rows = np.where(a.any(1))[0]; yb = rows.max()
        band = a[int(yb - (yb - rows.min()) * 0.04):yb + 1]
        return float(np.where(band.any(0))[0].mean()), float(yb + 1)

    def _prep_gesture(self):
        """Cut the raised forearm+hand out of the gesture pose (pixels not present in the neutral pose once both are
        aligned by the feet) and find its elbow pivot. The arm swings down about the pivot and hands over to the neutral
        pose (arm hanging like the other hand) mid-swing, as cutout rigs do."""
        A = self.poses['stand_talk']['img']; B = self.poses['stand_neutral']['img']
        ax, ay = self.feet_anchor(A); bx, by = self.feet_anchor(B)
        dx, dy = int(round(ax - bx)), int(round(ay - by))
        H, W = A.shape[:2]; Bm = np.zeros((H, W), bool)
        hb, wb = B.shape[:2]
        ys0, xs0 = max(0, dy), max(0, dx); ys1, xs1 = min(H, dy + hb), min(W, dx + wb)
        Bm[ys0:ys1, xs0:xs1] = B[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx, 3] > 128
        Bd = ndimage.binary_dilation(Bm, iterations=int(10 * self.px))
        moving = (A[..., 3] > 128) & ~Bd
        lab, n = ndimage.label(moving)
        if n == 0: return None
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))
        k = int(np.argmax(sizes)) + 1
        if sizes[k - 1] < (A[..., 3] > 128).sum() * 0.01: return None
        comp = lab == k
        # pivot: where the moving part joins the body
        join = comp & ndimage.binary_dilation(Bd, iterations=int(3 * self.px))
        ys, xs = np.where(join if join.any() else comp)
        if not join.any():
            i = np.argmin(np.abs(xs - ax)); ys, xs = ys[i:i + 1], xs[i:i + 1]
        if join.any():   # swing from the SHOULDER: top of the junction between arm and body
            top = ys <= np.percentile(ys, 15)
            piv = (float(xs[top].mean()), float(ys[top].mean()))
        else:
            piv = (float(xs.mean()), float(ys.mean()))
        # include the arm a little past the join so the swinging piece keeps its elbow
        near = ((np.mgrid[0:H, 0:W][1] - piv[0]) ** 2 + (np.mgrid[0:H, 0:W][0] - piv[1]) ** 2) < (0.04 * H) ** 2
        mask = ndimage.binary_dilation(comp, iterations=int(3 * self.px)) & (A[..., 3] > 0)
        mask |= near & ndimage.binary_dilation(comp, iterations=int(0.04 * H)) & (A[..., 3] > 128) & ~Bm
        cy, cx = ndimage.center_of_mass(comp)
        # only the outward side of the shoulder swings (body-side pixels would rotate up into a spike)
        side = np.sign(cx - piv[0]) or -1.0
        xx_ = np.mgrid[0:H, 0:W][1]
        mask &= (xx_ - piv[0]) * side >= -2
        a0 = math.degrees(math.atan2(cy - piv[1], cx - piv[0]))
        delta = ((90.0 - a0 + 180) % 360) - 180          # rotate toward hanging straight down
        return dict(mask=mask, pivot=piv, delta=delta, offset=(dx, dy))

    def gesture_arm(self, img, t):
        """img: gesture-pose face-state image. t=0 arm in gesture, t=1 arm swung most of the way down."""
        G = self.gesture
        if G is None or t <= 0: return img
        m = G['mask'][..., None]
        body = img.copy(); body[..., 3:4] *= ~m
        arm = img * m
        th = math.radians(G['delta'] * 0.8 * t); px, py = G['pivot']
        H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        sx = px + (xx - px) * math.cos(-th) - (yy - py) * math.sin(-th)
        sy = py + (xx - px) * math.sin(-th) + (yy - py) * math.cos(-th)
        arm = hq_remap(arm, sy, sx)
        a = arm[..., 3:4] / 255
        body[..., :3] = arm[..., :3] * a + body[..., :3] * (1 - a); body[..., 3:4] = np.maximum(body[..., 3:4], arm[..., 3:4])
        return body

    # ---------------- elbow joint rig for an arm drawn raised (palm-up talking pose) ----------------
    def _prep_arm(self, p):
        """Find the forearm+hand that sticks out of the body silhouette (morphological opening at forearm width
        removes it), its elbow joint (where it meets the body) and the angle that lowers it to rest.
        Returns None when the pose has no raised arm."""
        img = self.poses[p]['img']; H, W = img.shape[:2]; a = img[..., 3] > 128
        r = max(6, int(W * 0.09)); k = 2
        sm = a[::k, ::k]; rr = r // k
        yy_, xx_ = np.mgrid[-rr:rr + 1, -rr:rr + 1]; st = (xx_ ** 2 + yy_ ** 2) <= rr * rr
        body = ndimage.binary_opening(np.pad(sm, rr), structure=st)[rr:-rr, rr:-rr]
        body = np.kron(body, np.ones((k, k), bool))[:H, :W]
        prot = a & ~ndimage.binary_dilation(body, iterations=max(3, int(W * 0.006)))
        lab, n = ndimage.label(prot)
        if n == 0: return None
        sz = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)); kk = int(np.argmax(sz)) + 1
        comp = lab == kk; cy, cx = ndimage.center_of_mass(comp)
        if sz[kk - 1] < a.sum() * 0.008 or not (H * 0.15 < cy < H * 0.65): return None
        # elbow: middle of the cut where the forearm leaves the body
        join = comp & ndimage.binary_dilation(body, iterations=max(6, int(W * 0.012)))
        if join.sum() < 5: return None
        jy, jx = np.where(join); piv = (float(jx.mean()), float(jy.mean()))
        jr = 0.5 * max(np.ptp(jx), np.ptp(jy)) + 2
        Y, X = np.mgrid[0:H, 0:W]
        disc = ((X - piv[0]) ** 2 + (Y - piv[1]) ** 2 <= jr * jr) & a
        piece = (ndimage.binary_dilation(comp, iterations=2) & (img[..., 3] > 0)) | disc
        side = 1.0 if piv[0] > np.where(a.any(0))[0].mean() else -1.0
        a0 = math.degrees(math.atan2(cy - piv[1], cx - piv[0]))
        seated = p.startswith('sit')
        target = (90 - 38 * side) if seated else (90 + 6 * side)       # seated: onto the knee; standing: hang at the side
        delta = ((target - a0 + 180) % 360) - 180
        reach = float(np.sqrt(((X[piece] - piv[0]) ** 2 + (Y[piece] - piv[1]) ** 2).max())) + 4
        # body without the forearm (outside the silhouette there is nothing behind it)
        cutm = ndimage.binary_dilation(comp, iterations=2) & ~disc
        bodyimg_a = (~cutm).astype(np.float32)
        return dict(piece=piece, cut=bodyimg_a, pivot=piv, delta=delta, reach=reach, side=side)

    def arm_pose(self, p, img, deg):
        """rotate the forearm+hand about the elbow by deg (0 = as drawn). Positive delta direction lowers it."""
        A = self.arms.get(p)
        if A is None or abs(deg) < 0.05: return img
        H, W = img.shape[:2]; px_, py_ = A['pivot']; R = A['reach']
        x0, x1 = int(max(0, px_ - R)), int(min(W, px_ + R + 1)); y0, y1 = int(max(0, py_ - R)), int(min(H, py_ + R + 1))
        out = img.copy(); out[..., 3] *= A['cut']
        piece = img * A['piece'][..., None]
        th = math.radians(deg)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        sx = px_ + (xx - px_) * math.cos(th) + (yy - py_) * math.sin(th)
        sy = py_ - (xx - px_) * math.sin(th) + (yy - py_) * math.cos(th)
        rot = hq_remap(piece, sy, sx)
        o = out[y0:y1, x0:x1]; al = rot[..., 3:4] / 255
        o[..., :3] = rot[..., :3] * al + o[..., :3] * (1 - al); o[..., 3:4] = np.maximum(o[..., 3:4], rot[..., 3:4])
        return out

    # ---------------- arm kit: forearm pieces pinned at the elbow ----------------
    def kit_pose(self, p, img, t, extra_deg=0.0):
        """t: 0 = arm at rest as drawn on the body pose, 1 = gesture. Swap kits (down/up pieces) rotate the lowered
        piece half way, hand over to the raised piece and rotate that home; lift kits rotate one piece by `lift` deg.
        extra_deg adds a small sway about the elbow. The cap layer (shoulder / cuff) is drawn over the piece."""
        K = self.kits.get(p)
        if K is None: return img
        t = min(1.0, max(0.0, float(t)))
        if 'lift' in K:
            piece, ang = K['down'], K['lift'] * t + extra_deg; R = K['down_R']
        elif t < 0.5:
            piece, ang = K['down'], -K['down_swing'] * (t / 0.5) + extra_deg * t; R = K['down_R']
        else:
            piece, ang = K['up'], -K['up_swing'] * ((1 - t) / 0.5) + extra_deg * t; R = K['up_R']
        out = img.copy(); H, W = img.shape[:2]; ex, ey = K['elbow']
        x0, x1 = int(max(0, ex - R)), int(min(W, ex + R + 1)); y0, y1 = int(max(0, ey - R)), int(min(H, ey + R + 1))
        sub = piece[y0:y1, x0:x1]
        if abs(ang) > 0.01:
            import cv2
            pm = sub.copy(); pm[..., :3] *= pm[..., 3:4] / 255
            M = cv2.getRotationMatrix2D((ex - x0, ey - y0), ang, 1.0)
            w = cv2.warpAffine(pm, M, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            w[..., 3] = w[..., 3].clip(0, 255); a = w[..., 3:4] / 255
            w[..., :3] = np.where(a > 1e-4, w[..., :3] / np.maximum(a, 1e-4), 0); sub = w.clip(0, 255)
        o = out[y0:y1, x0:x1]
        for lay in (sub, K['cap'][y0:y1, x0:x1]):
            al = lay[..., 3:4] / 255
            o[..., :3] = lay[..., :3] * al + o[..., :3] * (1 - al); o[..., 3:4] = lay[..., 3:4] + o[..., 3:4] * (1 - al)
        return out

    # ---------------- walking rig from stand_neutral ----------------
    def _prep_walk(self):
        img = self.poses['stand_neutral']['img']; H, W = img.shape[:2]; a = img[..., 3] > 128
        crotch = None
        for y in range(int(H * 0.50), int(H * 0.90)):
            row = a[y]; xs = np.where(row)[0]
            if len(xs) < 2: continue
            inner = row[xs.min():xs.max() + 1]
            runs = np.diff(np.concatenate([[0], (~inner).astype(int), [0]]))
            starts, ends = np.where(runs == 1)[0], np.where(runs == -1)[0]
            gaps = [(s, e) for s, e in zip(starts, ends) if e - s >= 2]
            mid = [(s + xs.min(), e + xs.min()) for s, e in gaps if abs((s + e) / 2 + xs.min() - (xs.min() + xs.max()) / 2) < (xs.max() - xs.min()) * 0.25]
            if mid:
                # confirm the gap persists for the lower legs
                yb = int(H * 0.9); s0, e0 = mid[0]; c = int((s0 + e0) / 2)
                if not a[yb, max(0, c - 1):c + 2].any() or y < H * 0.75:
                    crotch = (y, (s0 + e0) / 2); break
        mode = 'legs' if crotch is not None and crotch[0] < H * 0.78 else 'skirt'
        info = dict(mode=mode, H=H, W=W)
        if mode == 'legs':
            cy, cx = crotch; pivot_y = cy - H * 0.05
            rows = a[int(H * 0.75):]; cols = np.where(rows.any(0))[0]          # include the feet
            lx0, lx1 = cols.min() - 4, cols.max() + 4
            yy, xx = np.mgrid[0:H, 0:W]
            skin = np.array(self.rig['stand_neutral'].get('skin', [230, 180, 150]), np.float32)
            handish = (np.sqrt(((img[..., :3] - skin) ** 2).sum(-1)) < 60) & (yy < H * 0.75)
            handish = ndimage.binary_dilation(handish, iterations=int(3 * self.px))
            leg = (yy >= pivot_y) & (xx >= lx0) & (xx <= lx1) & ~handish
            left = img.copy(); left[..., 3] *= leg & (xx < cx)
            right = img.copy(); right[..., 3] *= leg & (xx >= cx)
            torso = img.copy(); torso[..., 3] *= ~leg | (yy < cy + H * 0.02)
            info.update(left=left, right=right, torso=torso, pivL=((lx0 + cx) / 2, pivot_y), pivR=((cx + lx1) / 2, pivot_y), hip=pivot_y)
        else:
            info.update(hip=H * 0.55)
        return info

    def walk_frame(self, phase, img):
        """img: stand_neutral face-state image. phase in radians (2*pi per 30-frame cycle). Returns RGBA."""
        Wk = self.walk; H, W = img.shape[:2]
        swing = 14.0 * math.sin(phase); bob = H * 0.009 * math.cos(phase) ** 2
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        def rot(layer, piv, deg):
            t = math.radians(deg)
            sx = piv[0] + (xx - piv[0]) * math.cos(t) - (yy - piv[1]) * math.sin(t)
            sy = piv[1] + (xx - piv[0]) * math.sin(t) + (yy - piv[1]) * math.cos(t)
            return hq_remap(layer, sy, sx)
        if Wk['mode'] == 'legs':
            m = img[..., 3:4] > 0
            left = img * (Wk['left'][..., 3:4] > 0); right = img * (Wk['right'][..., 3:4] > 0); torso = img * (Wk['torso'][..., 3:4] > 0)
            out = np.zeros_like(img)
            # facing screen-left: the forward leg swings toward -x (positive angle in this rotation convention)
            for layer in (rot(right, Wk['pivR'], -swing), rot(left, Wk['pivL'], swing)):
                a = layer[..., 3:4] / 255; out[..., :3] = layer[..., :3] * a + out[..., :3] * (1 - a); out[..., 3:4] = np.maximum(out[..., 3:4], layer[..., 3:4])
            a = torso[..., 3:4] / 255; out[..., :3] = torso[..., :3] * a + out[..., :3] * (1 - a); out[..., 3:4] = np.maximum(out[..., 3:4], torso[..., 3:4])
            src = out; sy = yy + bob; sx = xx
        else:
            hip = Wk['hip']; f = np.clip((yy - hip) / (H - hip), 0, 1) ** 1.6
            sway = W * 0.06 * math.sin(phase) * f
            # gentle body rock around the hips
            rock = math.radians(1.2 * math.sin(phase)); up = np.clip((hip - yy) / hip, 0, 1)
            sway = sway + (yy - hip) * 0 + up * (hip - yy) * math.tan(rock)
            feet = yy > H * 0.93; cxm = W * 0.5
            lift = H * 0.02
            dyL = -lift * max(0.0, math.sin(phase)); dyR = -lift * max(0.0, -math.sin(phase))
            sx = xx + sway; sy = yy + bob + np.where(feet, np.where(xx < cxm, -dyL, -dyR), 0)
            src = img
        return hq_remap(src, sy, sx)

# ---------------- timing helpers (skill) ----------------
def blink_state(f, offset, period=60):
    k = (f - offset) % period
    return BLINK[k] if k < len(BLINK) else 'open'

def lip_track(n, seed, start=0, end=None):
    rng = np.random.default_rng(seed); end = n if end is None else end
    seq = ['REST'] * n; f = start; last = 'REST'; since = 0
    pool = ['A', 'E', 'O', 'U', 'MBP', 'E', 'A']
    while f < end:
        if since >= rng.integers(24, 34): shape, hold, since = 'REST', 4, 0
        else:
            shape = last
            while shape == last: shape = pool[rng.integers(len(pool))]
            hold = int(rng.integers(4, 7)); since += hold
        for i in range(f, min(f + hold, end)): seq[i] = shape
        last = shape; f += hold
    return seq
