"""Talking mouths built from the character's OWN lips (one lip set, same size, same corners).

Reference behaviour (30-min reference episode, frame by frame): every talking mouth is the same pair of lips as
the closed mouth — same width, same corners, same colour. Opening = the lower lip drops (most at the middle, corners
stay pinned), the upper lip lifts a little, and the gap shows the mouth: upper teeth band, dark inside, tongue.
"O"/"U" pull the corners in. The closed lips never show behind an open mouth because nothing is pasted over them:
the lips themselves move.

Women: red lips (upper + lower, split along the dark lip line).
Men: the upper lip is under the moustache; the lower lip drops below it and the moustache stays on top.
Clean-shaven men ('m' with no moustache over the box): pale lips found by a weaker colour step ('p').

usage (library):  L = LipSet(rgba_float32, (x0, y0, x1, y1) box around the lips, 'f'|'m')
                  L.patches -> {viseme: (rgba float32, x, y)}  (drop-in for Face2.mouths)
                  L.draw(img, viseme)   (in place, sprite coords)
"""
import numpy as np, cv2
from scipy import ndimage

# viseme -> (drop d, lift du, x-scale sx, teeth fraction, tongue)   d/du in units of lip thickness T
SHAPES = {
    'SOFT': (0.22, 0.05, 1.00, 0.55, 0.0),
    'E':    (0.40, 0.07, 1.04, 0.72, 0.0),
    'FV':   (0.30, 0.04, 1.02, 0.80, 0.0),
    'A':    (0.72, 0.12, 1.00, 0.34, 0.45),
    'L':    (0.55, 0.10, 1.00, 0.36, 0.55),
    'O':    (0.78, 0.12, 0.80, 0.22, 0.35),
    'U':    (0.40, 0.06, 0.72, 0.00, 0.0),
}


def _lum(rgb): return rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114


class LipSet:
    def __init__(self, img, box, kind='f', margin=None):
        self.kind = kind
        x0, y0, x1, y1 = [int(round(v)) for v in box]
        bw, bh = x1 - x0, y1 - y0
        m = margin or max(14, int(bh * 0.6))
        H, W = img.shape[:2]
        self.X0, self.Y0 = max(0, x0 - m), max(0, y0 - m)
        self.X1, self.Y1 = min(W, x1 + m), min(H, y1 + m + bh)      # extra room below: the lower lip drops
        reg = img[self.Y0:self.Y1, self.X0:self.X1].astype(np.float32)
        self.base = reg
        rgb = reg[..., :3]; L = _lum(rgb); rg = rgb[..., 0] - rgb[..., 1]
        h, w = L.shape
        inbox = np.zeros((h, w), bool); inbox[y0 - self.Y0:y1 - self.Y0, x0 - self.X0:x1 - self.X0] = True
        # skin reference: bright pixels of the region
        sk = (reg[..., 3] > 200) & (L > np.percentile(L[reg[..., 3] > 200], 55))
        skL, skRG = np.median(L[sk]), np.median(rg[sk])
        self.must = np.zeros((h, w), np.float32)
        if kind == 'm':   # clean-shaven man: no moustache over the mouth -> his lips are found like a woman's
            hair = (L < 75) & (rg < 60) & (reg[..., 3] > 200)
            top = np.zeros_like(inbox); top[y0 - self.Y0:y0 - self.Y0 + max(3, int(bh * 0.4)), x0 - self.X0:x1 - self.X0] = True
            if (top & hair).sum() < 0.04 * top.sum(): kind = self.kind = 'p'
        if kind == 'f':
            lip = inbox & (rg > skRG + 45) & (L < skL - 30)
            if lip.sum() < 0.04 * inbox.sum(): kind = self.kind = 'p'     # elder / unpainted lips
            else:   # only around the solid red of the lips (pink chin shading / outline fringe are not lips)
                core = lip & (rg > skRG + 0.65 * (np.percentile(rg[lip], 98) - skRG))   # the strongest red only
                lb, ln = ndimage.label(core)
                if ln:
                    sz = ndimage.sum(np.ones_like(lb), lb, range(1, ln + 1))
                    big = [i + 1 for i in range(ln) if sz[i] >= 0.25 * sz.max()]
                    ys_, xs_ = np.where(np.isin(lb, big))
                    box_ = np.zeros_like(lip); box_[max(0, ys_.min() - 6):ys_.max() + 7, max(0, xs_.min() - 5):xs_.max() + 6] = True
                    lip &= box_
        if kind == 'p':   # unpainted (brownish) lips: darker than the skin, still warm
            lip = inbox & (L < skL - 45) & (rg > skRG - 40)
        elif kind == 'm':
            hair = (L < 75) & (rg < 60) & (reg[..., 3] > 200)
            lab_h, nh = ndimage.label(hair)
            if nh:   # the moustache = hair blobs reaching into the top of the box (not the collar/scarf below)
                top = np.zeros_like(inbox); top[y0 - self.Y0:y0 - self.Y0 + max(3, int(bh * 0.4)), x0 - self.X0:x1 - self.X0] = True
                ids = np.unique(lab_h[top & hair]); ids = ids[ids > 0]
                hair = np.isin(lab_h, ids)
            self.must = cv2.GaussianBlur(np.clip((120 - L) / 45, 0, 1) * ndimage.binary_dilation(hair, iterations=2), (0, 0), 0.6)
            score = (rg - skRG) + 0.5 * (skL - L)
            lip = inbox & (score > 16) & (L > 55) & ~ndimage.binary_dilation(hair, iterations=1)
        # never the drawing's outer edge: the outline's coloured fringe next to the jaw is not lips
        lip &= ndimage.binary_erosion(reg[..., 3] > 200, iterations=6)
        lip = ndimage.binary_opening(lip, iterations=1)
        lab, n = ndimage.label(ndimage.binary_closing(lip, iterations=3))
        if n == 0: raise ValueError('no lips found')
        sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        main = lab == (1 + int(np.argmax(sizes)))
        # a stray patch glued on by the closing (outline fringe at the jaw, a red earring) shows as a thin neck:
        # an opening at about half the lip height cuts it off; keep the largest part
        r = max(2, int(0.18 * (np.ptp(np.where(main)[0]) + 1)))
        core = ndimage.binary_opening(main, structure=np.ones((3, 3)), iterations=r)
        cl_, cn = ndimage.label(core)
        if cn > 1:
            cs = ndimage.sum(np.ones_like(cl_), cl_, range(1, cn + 1))
            keep = cl_ == (1 + int(np.argmax(cs)))
            main &= ndimage.binary_dilation(keep, iterations=r + 1)
        lip = ndimage.binary_fill_holes(main)
        if kind in 'fp':  # thin tails (the jaw outline, chin shading strokes) off: keep the thick body of the lips
            body = ndimage.binary_opening(lip, iterations=3)
            bl, bn = ndimage.label(body)
            if bn:
                bs = ndimage.sum(np.ones_like(bl), bl, range(1, bn + 1))
                lip &= ndimage.binary_dilation(bl == 1 + int(np.argmax(bs)), iterations=3)
        if kind in 'fp':   # the dark corner tips belong to the lips (they move with them)
            lip |= ndimage.binary_dilation(lip, iterations=4) & (L < skL - 35) & inbox
        if kind == 'm':
            # men: the mouth line is the moustache's lower edge between the lip corners; the lower lip is a lens
            # of the man's own pixels under it (detection only gives the corners: lip vs chin shading is too soft)
            ys, xs = np.where(lip)
            cl, cr = int(np.percentile(xs, 1)) - 3, int(np.percentile(xs, 99)) + 3
            hb = np.full(w, np.nan); mm = self.must > 0.5
            for x in range(cl, cr + 1):
                r = np.where(mm[:, x])[0]
                if len(r): hb[x] = r.max() + 1
            ux = np.arange(cl, cr + 1); ok = ~np.isnan(hb[ux])
            self.seam = np.polyval(np.polyfit(ux[ok], hb[ux][ok], 2), np.arange(w)).astype(np.float32)
            self.cl, self.cr = cl, cr
            self.cx = (cl + cr) / 2.0; self.hw = (cr - cl) / 2.0
            Tm = 0.26 * (cr - cl)
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            bott = self.seam[None, :] + Tm * self._prof(xx) ** 0.5
            lipA = np.clip(bott - yy + 0.5, 0, 1.0) * np.clip(yy - self.seam[None, :] + 2.5, 0, 1) * (np.abs(xx - self.cx) <= self.hw)
            lipA = np.minimum(lipA, np.clip((bott - yy) / 2.5, 0, 1))           # soft lower edge: skin into skin
            self.lipA = lipA * (reg[..., 3] / 255)
            lip = lipA > 0.5
            self.T = Tm * 1.6
        else:
            self.lipA = cv2.GaussianBlur(lip.astype(np.float32), (0, 0), 0.7) * (reg[..., 3] / 255)
            ys, xs = np.where(lip)
            self.cl, self.cr = xs.min(), xs.max()
            self.cx = (self.cl + self.cr) / 2.0; self.hw = (self.cr - self.cl) / 2.0
            top = np.full(w, np.nan); bot = np.full(w, np.nan); seam = np.full(w, np.nan)
            for x in range(self.cl, self.cr + 1):
                c = ys[xs == x]
                if not len(c): continue
                top[x], bot[x] = c.min(), c.max()
                a, b = int(c.min() + (c.max() - c.min()) * 0.25), int(c.max() - (c.max() - c.min()) * 0.15)
                seam[x] = a + int(np.argmin(L[a:b + 1, x])) if b > a else (c.min() + c.max()) / 2
            ux = np.arange(self.cl, self.cr + 1); ok = ~np.isnan(seam[ux])
            wgt = (bot[ux] - top[ux] + 1)[ok]
            self.seam = np.polyval(np.polyfit(ux[ok], seam[ux][ok], 2, w=wgt), np.arange(w)).astype(np.float32)
            self.T = float(np.nanmax(bot - top))
        self.lip = lip
        self.clean = self._clean(reg, lip, L, skL)
        yy = np.arange(h, dtype=np.float32)[:, None]
        self.up = self.lipA * np.clip(self.seam[None, :] - yy + 0.5, 0, 1)
        self.lo = self.lipA * np.clip(yy - self.seam[None, :] + 0.5, 0, 1)
        self.patches = {k: self._make(k) for k in SHAPES}

    def _clean(self, reg, lip, L, skL):
        """the face with the lips painted out as smooth skin (shows only where the corners pull in)"""
        hole = ndimage.binary_dilation(lip, iterations=3) & (self.must < 0.5)
        valid = ~hole & (reg[..., 3] > 200) & (L > skL - 45)
        rgb = reg[..., :3].copy(); acc = np.zeros_like(rgb); wsum = np.zeros(L.shape, np.float32)
        for s in (3, 6, 12, 24):
            v = valid.astype(np.float32)
            a = cv2.GaussianBlur(rgb * v[..., None], (0, 0), s); ws = cv2.GaussianBlur(v, (0, 0), s)
            take = (wsum < 1e-3) & (ws > 0.02)
            acc[take] = a[take] / ws[take, None]; wsum[take] = 1
        out = reg.copy()
        k = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 1.2)[..., None]
        out[..., :3] = reg[..., :3] * (1 - k) + acc * k
        return out

    def _prof(self, xs):
        u = np.clip(np.abs(xs - self.cx) / max(self.hw, 1), 0, 1)
        return (1 - u * u) ** 0.8

    def _make(self, k):
        d, du, sx, teeth, tongue = SHAPES[k]
        T = self.T; d *= T; du *= T if self.kind in 'fp' else 0.0
        if self.kind == 'm': sx = 1 - (1 - sx) * 0.5
        h, w = self.lipA.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        xs = self.cx + (xx - self.cx) / sx
        p = self._prof(xs)
        seam = np.interp(xs, np.arange(w), self.seam)
        inside = np.abs(xs - self.cx) <= self.hw
        # mouth interior between the moved lips
        ti, bi = seam - du * p, seam + d * p
        a_in = np.clip(yy - ti + 1.0, 0, 1) * np.clip(bi - yy + 1.0, 0, 1) * inside
        hgt = np.maximum(bi - ti, 1e-3); v = np.clip((yy - ti) / hgt, 0, 1)
        dark = np.array([58, 14, 20], np.float32) if self.kind == 'f' else np.array([62, 26, 26], np.float32)
        deep = np.array([92, 26, 34], np.float32) if self.kind == 'f' else np.array([96, 42, 40], np.float32)
        col = dark[None, None] * (1 - v[..., None] * 0.6) + deep[None, None] * (v[..., None] * 0.6)
        if tongue > 0:
            tg = np.clip((v - (1 - tongue)) / 0.12, 0, 1) * np.clip(1 - np.abs(xs - self.cx) / (self.hw * 0.62), 0, 1) ** 0.5
            col = col * (1 - tg[..., None]) + np.array([196, 84, 92], np.float32) * tg[..., None]
        if teeth > 0:
            tw = 0.82 if teeth < 0.5 else 0.9
            te = np.clip((teeth * hgt - (yy - ti)) / 1.2, 0, 1) * np.clip((self.hw * tw - np.abs(xs - self.cx)) / 2.0, 0, 1)
            shade = 1 - 0.12 * np.clip(np.abs(xs - self.cx) / self.hw, 0, 1) - 0.10 * np.clip((yy - ti) / max(teeth * hgt.max(), 1), 0, 1)
            col = col * (1 - te[..., None]) + (np.array([250, 248, 242], np.float32) * shade[..., None]) * te[..., None]
        out = self.clean.copy()
        out[..., :3] = out[..., :3] * (1 - a_in[..., None]) + col * a_in[..., None]
        # the lips, moved
        for lay, dy in ((self.up, -du), (self.lo, d)):
            mx = xs.astype(np.float32); my = (yy - dy * p).astype(np.float32)
            src = np.dstack([self.base[..., :3] * lay[..., None], lay])
            wv = cv2.remap(src, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0).clip(0, None)
            a = np.clip(wv[..., 3:4], 0, 1)
            c = wv[..., :3] / np.maximum(a, 1e-4)
            out[..., :3] = out[..., :3] * (1 - a) + c.clip(0, 255) * a
        if self.must.any():   # moustache stays on top
            m = self.must[..., None]
            out[..., :3] = out[..., :3] * (1 - m) + self.base[..., :3] * m
        out[..., 3] = self.base[..., 3]
        diff = np.abs(out[..., :3] - self.base[..., :3]).max(-1) > 0.5
        alpha = cv2.GaussianBlur(ndimage.binary_dilation(diff, iterations=3).astype(np.float32), (0, 0), 1.0)
        out[..., 3] = alpha * self.base[..., 3]
        return out.astype(np.float32), self.X0, self.Y0

    def draw(self, img, k, dx=0, dy=0):
        if k not in self.patches: return img
        im, x, y = self.patches[k]; h, w = im.shape[:2]; x += dx; y += dy
        dst = img[y:y + h, x:x + w]; a = im[..., 3:4] / 255
        dst[..., :3] = dst[..., :3] * (1 - a) + im[..., :3] * a
        return img
