"""FLA head rig: renders a Faces.fla head (painted bitmaps + vector eyes/brows/mouth) with controllable
blink frame, mouth shape, brow pose and iris gaze, and fits it onto a Drive character body."""
import sys, io, functools
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
sys.path.insert(0, '/home/user/photoshopped/samples/green-screen-animation/tools')
import numpy as np, cairosvg
from PIL import Image
from scipy import ndimage
import xflrender as X
from find_face import find_eyes

FACES = '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad/fla/Faces'

class FlaHead:
    def __init__(self, sym, eyes, mouth, brows, iris='Layer_2', flip=False, scale=0.5):
        self.D = X.Doc(FACES); self.D.hidden = True; self.cmap = {}
        self.sym = 'Duplicate Items Folder/' + sym
        self.eyes, self.mouth, self.brows, self.iris, self.flip, self.sc = eyes, mouth, brows, iris, flip, scale
        fl = self.flip; self.flip = False
        lo = self._r((-4000, -4000, 8000, 8000), 0.05, {}, {}, None); self.flip = fl
        b = lo.getchannel('A').getbbox(); x0, y0, x1, y1 = [v / 0.05 - 4000 for v in b]
        self.box = (x0 - 80, y0 - 80, x1 - x0 + 160, y1 - y0 + 160)
        self.base = self._r(self.box, scale, {}, {}, 'base')
        self.size = self.base.size

    def _r(self, box, sc, force, shift, mode):
        D = self.D; D.force = force; D.layer_shift = shift; D.mode = mode
        s = D.svg(self.sym, 0, box)
        for k, v in self.cmap.items(): s = s.replace(k, v).replace(k.lower(), v)
        im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), scale=sc, unsafe=True))).convert('RGBA')
        D.force = {}; D.layer_shift = {}; D.mode = None
        if self.flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
        return im

    @functools.lru_cache(maxsize=4096)
    def features(self, blink=0, mouth=0, brow=0, gaze=0.0):
        force = {e: blink for e in self.eyes}; force[self.mouth] = mouth
        for b in self.brows: force[b] = brow
        g = -gaze if self.flip else gaze          # gaze in screen terms: + = looks to viewer's right
        shift = {(self.eyes[0], self.iris): (g, 0), (self.eyes[1], self.iris): (-g, 0)}
        return self._r(self.box, self.sc, force, shift, 'features')

    def frame(self, **st):
        im = self.base.copy(); im.alpha_composite(self.features(**st)); return im

    def anchors(self):
        im = np.array(self.frame()).astype(np.float32)
        f = np.array(self.features()).astype(np.float32)
        white = (f[..., 3] > 200) & (f[..., :3].min(-1) > 215)
        lab, n = ndimage.label(ndimage.binary_closing(white, iterations=4))
        sz = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)); ks = np.argsort(sz)[::-1][:2] + 1
        boxes = []
        for k in ks:
            ys, xs = np.where(lab == k); boxes.append(dict(x0=int(xs.min()), x1=int(xs.max()), y0=int(ys.min()), y1=int(ys.max())))
        L, R = sorted(boxes, key=lambda b: b['x0']); skin = None
        ec = (((L['x0'] + L['x1']) / 2 + (R['x0'] + R['x1']) / 2) / 2, ((L['y0'] + L['y1']) / 2 + (R['y0'] + R['y1']) / 2) / 2)
        return dict(L=L, R=R, eye=ec, mouth=mouth_centre(im, ec, (R['x1'] - L['x0'])), skin=skin)

def mouth_centre(im, ec, ew):
    """centre of the red-lip blob below the eyes"""
    y0 = int(ec[1] + ew * 0.25); y1 = int(ec[1] + ew * 1.1); x0 = int(max(0, ec[0] - ew * 0.6)); x1 = int(ec[0] + ew * 0.6)
    rgb = im[y0:y1, x0:x1, :3]; a = im[y0:y1, x0:x1, 3] > 200
    red = a & (rgb[..., 0] > 120) & (rgb[..., 0] - rgb[..., 1] > 70) & (rgb[..., 0] - rgb[..., 2] > 50)
    lab, n = ndimage.label(red)
    if not n: raise RuntimeError('no lips')
    sz = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)); k = int(np.argmax(sz)) + 1
    ys, xs = np.where(lab == k)
    return (x0 + xs.mean(), y0 + ys.mean(), x0 + xs.min(), x0 + xs.max(), y0 + ys.max())

def drive_anchors(img, frac):
    im = np.array(img).astype(np.float32)
    (L, R), skin = find_eyes(im, frac)
    ec = (((L['x0'] + L['x1']) / 2 + (R['x0'] + R['x1']) / 2) / 2, ((L['y0'] + L['y1']) / 2 + (R['y0'] + R['y1']) / 2) / 2)
    return dict(L=L, R=R, eye=ec, mouth=mouth_centre(im, ec, (R['x1'] - L['x0'])), skin=skin)

def skin_mask(a):
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    return (a[..., 3] > 200) & (r > 150) & (r - b > 35) & (r >= g) & (g >= b)

class Fitted:
    """FLA head fitted on one Drive pose image (all in Drive pixel space)."""
    def __init__(self, head, body_img, frac, sc=0.93, dx=0.0, dy=0.0, cut=0.30, behind_fade=(0.35, 1.0), braid_over=False):
        self.H = head; A = head.anchors(); Dd = drive_anchors(body_img, frac)
        em = A['mouth'][1] - A['eye'][1]; dm = Dd['mouth'][1] - Dd['eye'][1]
        self.s = s = dm / em * sc
        base = np.array(head.base)
        mx = int(A['mouth'][0]); sk = skin_mask(base)
        ys = np.where(sk[:, max(0, mx - 25):mx + 25].any(1))[0]
        self.chin_h = ys.max()
        self.ox = Dd['eye'][0] - A['eye'][0] * s + dx * dm
        self.oy = Dd['eye'][1] - A['eye'][1] * s + dy * dm + (1 - sc) * (A['mouth'][1] - A['eye'][1]) * s * 0.0
        # keep mouth height: shift so the FLA mouth lands on the Drive mouth row
        self.oy = Dd['mouth'][1] - A['mouth'][1] * s + dy * dm
        self.chin = self.oy + self.chin_h * s
        self.pivot = (self.ox + A['mouth'][0] * s, self.chin)
        # ---- remove the Drive head (face, ears, earrings, hair above the neck) but keep clothing + braid
        b = np.array(body_img).copy(); Hh, Ww = b.shape[:2]
        cut_y = int(Dd['mouth'][1] + cut * dm)
        rgb = b[..., :3].astype(int); lum = rgb.mean(-1)
        skin_d = skin_mask(b) & (rgb[..., 2] > 80)
        rows = np.arange(Hh)[:, None]
        face_x = np.where(skin_d[int(Dd['eye'][1]):cut_y].any(0))[0]
        fx0, fx1 = (face_x.min(), face_x.max()) if len(face_x) else (0, Ww)
        hair = (lum < 85) & (b[..., 3] > 128)
        xs = np.arange(Ww)[None, :]
        side = (xs < fx0 + 0.15 * dm) | (xs > fx1 - 0.15 * dm)
        cand = hair & (rows > Dd['eye'][1] + 0.5 * dm) & side
        # keep only hair blobs that continue below the cut (the braid), not earring outlines
        lab, n = ndimage.label(ndimage.binary_closing(cand | (hair & (rows >= cut_y)), iterations=2))
        keep_ids = set(np.unique(lab[cut_y:cut_y + int(0.6 * dm)][hair[cut_y:cut_y + int(0.6 * dm)]])) - {0}
        braid_keep = np.isin(lab, list(keep_ids)) & (b[..., 3] > 0) & (rows < cut_y)
        top = b.copy(); top[..., 3] = np.where(braid_keep, b[..., 3], 0)
        self.braid_top = Image.fromarray(top)                     # drawn over the new head (not over its face)
        b[..., 3] = np.where(rows < cut_y, 0, b[..., 3])
        self.body = Image.fromarray(b)
        self.cut_y = cut_y
        # ---- FLA hair below the chin goes BEHIND the body and fades out
        Hb = base.shape[0]; yy = np.arange(Hb)[:, None].astype(np.float32)
        split = self.chin_h + 0.06 * em
        k0 = self.chin_h + behind_fade[0] * em; k1 = self.chin_h + behind_fade[1] * em
        xx = np.arange(base.shape[1])[None, :].astype(np.float32)
        braid_side = (xx < A['mouth'][0] - 0.35 * em) if not head.flip else (xx > A['mouth'][0] + 0.35 * em)
        ramp = np.clip((split + 0.45 * em - yy) / (0.45 * em), 0, 1)
        self.front_a = np.where(yy < split, 1.0, np.where(braid_side, ramp, 0.0)).astype(np.float32)
        self.back_a = np.clip((k1 - yy) / (k1 - k0), 0, 1) * (yy >= split - 2)
        fmk = ndimage.binary_dilation(ndimage.binary_fill_holes(sk), iterations=6)
        fa = np.zeros(base.shape, np.uint8); fa[..., 3] = fmk * 255
        self.face_mask = Image.fromarray(fa)
        self.braid_over = braid_over
        self.dm = dm; self.A = A; self.Dd = Dd

    def _scaled(self, im):
        s = self.s
        return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)

    def _place(self, size, h, tilt, hdx, hdy):
        px, py = self.pivot[0] - self.ox, self.pivot[1] - self.oy
        layer = Image.new('RGBA', size, (0, 0, 0, 0))
        if abs(tilt) > 1e-3:
            big = Image.new('RGBA', (h.width * 3, h.height * 3), (0, 0, 0, 0)); big.paste(h, (h.width, h.height))
            big = big.rotate(-tilt, resample=Image.BICUBIC, center=(px + h.width, py + h.height))
            layer.paste(big, (int(round(self.ox + hdx - h.width)), int(round(self.oy + hdy - h.height))), big)
        else:
            layer.paste(h, (int(round(self.ox + hdx)), int(round(self.oy + hdy))), h)
        return layer

    def compose(self, tilt=0.0, hdx=0.0, hdy=0.0, body=None, **st):
        body = self.body if body is None else body
        im = np.array(self.H.frame(**st)).astype(np.float32)
        fr = im.copy(); fr[..., 3] *= self.front_a
        bk = im.copy(); bk[..., 3] *= self.back_a
        fr = self._scaled(Image.fromarray(fr.astype(np.uint8))); bk = self._scaled(Image.fromarray(bk.astype(np.uint8)))
        can = self._place(body.size, bk, tilt, hdx, hdy)
        can.alpha_composite(body)
        can.alpha_composite(self._place(body.size, fr, tilt, hdx, hdy))
        if body is self.body and self.braid_over:
            fm = self._place(body.size, self._scaled(self.face_mask), tilt, hdx, hdy)
            bt = np.array(self.braid_top).astype(np.float32)
            bt[..., 3] *= 1 - np.array(fm)[..., 3] / 255.0
            can.alpha_composite(Image.fromarray(bt.astype(np.uint8)))
        return can
