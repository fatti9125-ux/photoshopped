"""Face for a pack character: blinks built from the character's own eye, mouths from the pack.

- the eye opening is found in the original sprite (inside the pack's eye-layer box) and repainted as smooth skin
  (the closed lid);
- partial blinks: that skin lid slides down, its edge following the eye's own upper/lower contour, with a soft
  lid line;
- fully closed: the smooth lid plus the pack's closed-eye line/lashes (only its dark lines, not its skin patch, so
  no box edge shows);
- mouths: the pack's Talking Mouths layers (REST = untouched original).
"""
import json
import numpy as np, cv2
from PIL import Image

BLINK = [0.45, 0.8, 1.0, 1.0, 1.0, 0.8, 0.45]     # per frame (≈ 8-frame blink incl. the open frame after it)


def _lum(rgb): return rgb @ np.array([0.299, 0.587, 0.114], np.float32)


def _own_opening(reg, approx):
    """the eye opening of the drawing itself near the pack's (registered) opening: whites + iris + pupil, i.e.
    everything around the whites that is not skin, closed up and cut to the eye's own outline"""
    rgb = reg[..., :3]; lum = _lum(rgb); sat = rgb.max(-1) - rgb.min(-1); al = reg[..., 3] > 200
    near = cv2.dilate(approx.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0
    white = near & al & (lum > 175) & (sat < 55)
    if white.sum() < 12: return None
    skin = (lum > 128) & ((rgb[..., 0] - rgb[..., 2]) > 40) & (sat > 45)
    from scipy import ndimage
    cand = near & al & ~skin
    lab, n = ndimage.label(cand)
    ids = np.unique(lab[white]); ids = ids[ids > 0]
    reg_m = np.isin(lab, ids)
    # thin things (lashes, glasses rims, hair strands) off; the opening is thick
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    body = cv2.morphologyEx(reg_m.astype(np.uint8), cv2.MORPH_OPEN, k) > 0
    lab2, n2 = ndimage.label(body)
    ids2 = np.unique(lab2[white & body]); ids2 = ids2[ids2 > 0]
    if not len(ids2): return None
    o = ndimage.binary_fill_holes(np.isin(lab2, ids2))
    # sanity: about the pack eye's size
    if not (0.45 * approx.sum() < o.sum() < 2.2 * approx.sum()): return None
    return o


class Face2:
    def __init__(self, sprite, face_dir, pad=0, own=False):
        """sprite: RGBA float array of the ORIGINAL standing sprite (unpadded); pad: offset of the canvas the
        face will be drawn on (arm2 kits use a padded canvas).
        own=True: the eye opening is taken from THIS drawing (pose drawings whose pack was moved on with
        face_register.py: the eye may look another way than the pack's, so the pack only says where the eye is)"""
        self.pad = pad
        m = json.load(open(f'{face_dir}/face.json'))
        self.eyes = {}
        for s in 'LR':
            x0, y0 = m['eyes'][f'open_{s}']
            op = np.array(Image.open(f'{face_dir}/eye_open_{s}.png').convert('RGBA')).astype(np.float32)
            cl = np.array(Image.open(f'{face_dir}/eye_closed_{s}.png').convert('RGBA')).astype(np.float32)
            h, w = op.shape[:2]
            M = 10; X0, Y0 = max(0, x0 - M), max(0, y0 - M)
            reg = sprite[Y0:y0 + h + M, X0:x0 + w + M].copy()
            rgb = reg[..., :3]
            # eye opening = where the pack's Open (the original eye) and Closed (skin) layers differ strongly
            diff = np.abs(op[..., :3] - cl[..., :3]).max(-1) * (op[..., 3] > 200) * (cl[..., 3] > 200)
            e0 = (diff > 48).astype(np.uint8)
            e0 = cv2.morphologyEx(e0, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
            n, lab, st, _ = cv2.connectedComponentsWithStats(e0)
            # only the shape(s) at the eye's centre: hair strands inside the box are separate shapes off to a side
            keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 0.08 * max(st[1:, cv2.CC_STAT_AREA])
                    and abs(st[i, 0] + st[i, 2] / 2 - w / 2) < 0.22 * w]
            if not keep: keep = [1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))]
            e0 = np.isin(lab, keep)
            from scipy import ndimage
            e0 = ndimage.binary_fill_holes(e0)
            eye = np.zeros(reg.shape[:2], bool); ox, oy = x0 - X0, y0 - Y0
            eye[oy:oy + h, ox:ox + w] = e0
            shift = (0, 0)
            if own:
                o = _own_opening(reg, eye)
                if o is not None:
                    a0 = np.argwhere(eye).mean(0); a1 = np.argwhere(o).mean(0)
                    shift = (int(round(a1[1] - a0[1])), int(round(a1[0] - a0[0])))
                    eye = o
            # hair next to the eye: thick dark areas reaching the crop border (pupils are inside the eye,
            # lashes are thin) - the pack's closed layer paints skin over it, but the lid must not
            dk = (_lum(rgb) < 135).astype(np.uint8)
            thick = cv2.morphologyEx(dk, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
            n2, lab2 = cv2.connectedComponents(thick)
            edge_ids = set(np.unique(np.concatenate([lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]]))) - {0}
            hair = cv2.dilate(np.isin(lab2, list(edge_ids)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            # never the eye itself: the hull of its whites (+ margin) holds iris and lashes
            sat = rgb.max(-1) - rgb.min(-1)
            white = ((_lum(rgb) > 185) & (sat < 45) & eye).astype(np.uint8)
            if white.sum() > 10:
                hull = cv2.convexHull(np.argwhere(white)[:, ::-1].astype(np.int32))
                prot = np.zeros_like(white); cv2.fillConvexPoly(prot, hull, 1)
                prot = cv2.dilate(prot, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0
                hair &= ~prot
            eye &= ~hair
            eye = cv2.dilate(eye.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            eye &= ~hair
            # skin-only fill: hair/brow pixels near the eye must not feed the lid colour
            near = cv2.dilate(eye.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0
            darkn = near & (_lum(reg[..., :3]) < 115) & ~eye
            # the lid covers the opening plus its lash outline, with a feathered rim (no oval edge)
            # (beyond the lash line only skin is covered: hair next to an eye corner stays as drawn)
            near5 = cv2.dilate(eye.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
            far9 = cv2.dilate(eye.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) > 0
            hair_edge = hair
            hair = cv2.dilate(((_lum(rgb) < 140) & ~near5).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            cover = (near5 | (far9 & ~hair)) & ~hair_edge
            hole = cv2.dilate((cover | darkn).astype(np.uint8), np.ones((5, 5), np.uint8))
            # hair / brow / lashes next to the hole must not bleed into the lid: show the inpaint plain skin there
            # (socket shading stays: only ink-dark pixels and the border hair are replaced, by nearby skin)
            src = reg[..., :3].copy()
            lum = _lum(rgb); skin_l = np.percentile(lum[near & (reg[..., 3] > 200)], 75)
            valid = ((lum >= max(100.0, 0.68 * skin_l)) & ~hair_edge & ~(hole > 0)).astype(np.float32)
            den = cv2.GaussianBlur(valid, (0, 0), 6)
            num = cv2.GaussianBlur(src * valid[..., None], (0, 0), 6)
            fill = np.where((den > 0.02)[..., None], num / np.maximum(den, 1e-3)[..., None],
                            np.median(rgb[valid > 0.5], 0) if valid.sum() > 20 else src)
            bad = (valid < 0.5) & ~(hole > 0)
            src[bad] = fill[bad]
            lid = cv2.inpaint(src.clip(0, 255).astype(np.uint8), hole, 9, cv2.INPAINT_TELEA).astype(np.float32)
            lid = cv2.GaussianBlur(lid, (0, 0), 2.0) * 0.6 + lid * 0.4
            # tone: the skin right around the eye (the socket shading), never lighter than it
            ring = (cv2.dilate(hole, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0) & ~(hole > 0)
            ring &= (_lum(rgb) > 115) & (reg[..., 3] > 200)
            if ring.sum() > 20:
                k = np.median(rgb[ring], 0) / np.maximum(np.median(lid[cover], 0), 1)
                lid *= np.clip(k, 0.85, 1.05)
            lid *= 0.98                                    # a lid is a touch darker than the brow bone
            coverF = cv2.GaussianBlur(cover.astype(np.float32), (0, 0), 1.6) * cover + cover * 0
            coverF = np.maximum(coverF, eye.astype(np.float32))
            ys, xs = np.where(eye)
            top = np.full(eye.shape[1], np.nan); bot = np.full(eye.shape[1], np.nan)
            ux = np.unique(xs)
            for x in ux:
                c = ys[xs == x]; top[x], bot[x] = c.min(), c.max()
            # smooth contours (lash spikes and pixel steps would make a jagged lid edge)
            wgt = np.array([(xs == x).sum() for x in ux], np.float32)
            pt = np.polyfit(ux, top[ux], 2, w=np.sqrt(wgt)); pb = np.polyfit(ux, bot[ux], 2, w=np.sqrt(wgt))
            top[ux] = np.polyval(pt, ux); bot[ux] = np.polyval(pb, ux)
            # closed-eye ink from the pack: dark thin lines only
            cl_rgb = cl[..., :3]; cl_l = _lum(cl_rgb)
            sk_l = cv2.GaussianBlur(np.where((cl[..., 3] > 200)[..., None], cl_rgb, 0), (0, 0), 8) / np.maximum(cv2.GaussianBlur((cl[..., 3] > 200).astype(np.float32), (0, 0), 8)[..., None], 1e-3)
            ink_a = np.clip((_lum(sk_l) - cl_l - 30) / 70, 0, 1) * (cl[..., 3] / 255)
            thick = cv2.morphologyEx((ink_a > 0.3).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
            ink_a[cv2.dilate(thick.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 0
            ink = np.zeros((*eye.shape, 4), np.float32)
            ink[oy:oy + h, ox:ox + w, :3] = cl_rgb; ink[oy:oy + h, ox:ox + w, 3] = ink_a * 255
            if shift != (0, 0):         # the closed line sits on this drawing's eye, not on the pack's
                ink = np.roll(ink, shift, axis=(1, 0))
            self.eyes[s] = dict(org=(X0, Y0), eye=eye, lid=lid, top=top, bot=bot, ink=ink, reg=reg, cover=coverF)
        self.mouths = {}
        for k, (x, y) in m['mouths'].items():
            if k == 'REST': continue
            self.mouths[k] = (np.array(Image.open(f'{face_dir}/mouth_{k}.png').convert('RGBA')).astype(np.float32), x, y)

    def look(self, canvas, frac, dx=0, dy=0):
        """eye line: slide iris + pupil sideways inside the drawing's own eye opening (in place).
        frac -1 .. 1: the iris centre goes to the left .. right end of the room it has (0 = middle).
        Only the inside of the opening changes; the outline and lashes stay as drawn."""
        P = self.pad
        for s, E in self.eyes.items():
            X0, Y0 = E['org']; X0 += P + dx; Y0 += P + dy
            eye = E['eye']; H, W = eye.shape
            dst = canvas[Y0:Y0 + H, X0:X0 + W]
            inner = cv2.erode(eye.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
            rgb = dst[..., :3]; lum = _lum(rgb); sat = rgb.max(-1) - rgb.min(-1)
            white = inner & (lum > 175) & (sat < 55)
            iris = inner & ~white
            if white.sum() < 10 or iris.sum() < 10: continue
            xs = np.where(inner.any(0))[0]; ix = np.where(iris.any(0))[0]
            iw = ix.max() - ix.min(); room = (xs.max() - xs.min()) - iw
            cx_now = (ix.min() + ix.max()) / 2; cx_new = (xs.min() + xs.max()) / 2 + frac * room / 2
            sh = int(round(cx_new - cx_now))
            if sh == 0: continue
            scl = np.median(rgb[white], 0)
            src = dst.copy()
            dst[..., :3][iris] = scl                                  # clear the old iris to plain white
            M = np.float32([[1, 0, sh], [0, 1, 0]])
            moved = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR)
            mi = cv2.warpAffine(iris.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
            a = (mi * inner)[..., None]
            dst[..., :3] = dst[..., :3] * (1 - a) + moved[..., :3] * a
        return canvas

    def draw(self, canvas, t=0.0, mouth='REST', dx=0, dy=0):
        """draw eyes at lid closure t (0 open .. 1 closed) and a mouth onto canvas (in place)"""
        P = self.pad
        if t > 0.02:
            for s, E in self.eyes.items():
                X0, Y0 = E['org']; X0 += P + dx; Y0 += P + dy
                eye, lid = E['eye'], E['lid']; H, W = eye.shape
                yy = np.arange(H, dtype=np.float32)[:, None]
                top = np.nan_to_num(E['top'], nan=1e9)[None, :]; bot = np.nan_to_num(E['bot'], nan=-1e9)[None, :]
                if t >= 0.999:
                    cov = E['cover']; edge = None
                else:
                    edge = top + (bot - top + 2) * t
                    cov = cv2.GaussianBlur(np.clip(edge - yy + 0.5, 0, 1) * eye, (0, 0), 0.7)
                    cov = np.maximum(cov, np.clip(edge - yy + 0.5, 0, 1) * E['cover'] * (yy < top + 1))  # lash line rides on the lid
                dst = canvas[Y0:Y0 + H, X0:X0 + W]
                dst[..., :3] = dst[..., :3] * (1 - cov[..., None]) + lid * cov[..., None]
                if edge is not None:            # lid line along the moving edge
                    d = np.abs(yy - edge)
                    line = np.clip(1.6 - d, 0, 1) * cv2.dilate(eye.astype(np.uint8), np.ones((3, 3), np.uint8)) * min(1.0, t * 3)
                    col = np.array([60, 35, 30], np.float32)
                    dst[..., :3] = dst[..., :3] * (1 - 0.85 * line[..., None]) + col * 0.85 * line[..., None]
                else:
                    a = E['ink'][..., 3:4] / 255
                    dst[..., :3] = dst[..., :3] * (1 - a) + E['ink'][..., :3] * a
        if mouth != 'REST' and mouth in self.mouths:
            im, x, y = self.mouths[mouth]
            h, w = im.shape[:2]; x += P + dx; y += P + dy
            dst = canvas[y:y + h, x:x + w]; a = im[..., 3:4] / 255
            dst[..., :3] = dst[..., :3] * (1 - a) + im[..., :3] * a
        return canvas
