"""Body1.fla body (with its own frame-by-frame hand loops) re-coloured to a Drive costume palette,
plus a Faces.fla head (FlaHead) seated on its neck."""
import io, re, functools
import numpy as np, cairosvg
from PIL import Image, ImageFilter
import xflrender as X
from flarig import skin_mask

BODY1 = '/tmp/claude-0/-home-user-photoshopped/a44d032e-bbd7-556a-9a3f-06a5c52efb16/scratchpad/fla/Body1'

class Body1:
    def __init__(self, sym, cmap, scale=2.5, nloop=11):
        self.D = X.Doc(BODY1); self.D.extend = True; self.sym = sym; self.cmap = {k.upper(): v for k, v in cmap.items()}; self.sc = scale
        # fixed box = union over the loop
        boxes = []
        for f in range(nloop):
            im = self._r(f, (-1500, -1500, 3000, 3000), 0.2); b = im.getchannel('A').getbbox(); boxes.append(b)
        x0 = min(b[0] for b in boxes) / 0.2 - 1500; y0 = min(b[1] for b in boxes) / 0.2 - 1500
        x1 = max(b[2] for b in boxes) / 0.2 - 1500; y1 = max(b[3] for b in boxes) / 0.2 - 1500
        self.box = (x0 - 20, y0 - 20, x1 - x0 + 40, y1 - y0 + 40)

    def _r(self, f, box, sc):
        s = self.D.svg(self.sym, f, box)
        s = re.sub(r'#[0-9A-Fa-f]{6}', lambda m: self.cmap.get(m.group(0).upper(), m.group(0)), s)
        return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(), scale=sc, unsafe=True))).convert('RGBA')

    @functools.lru_cache(maxsize=64)
    def frame(self, f):
        return self._r(f, self.box, self.sc)

    def neck(self):
        a = np.array(self.frame(0)); m = a[..., 3] > 128; top = int(np.argmax(m.any(1)))
        sk = skin_mask(a); rows = [np.where(sk[top + k])[0] for k in range(3, int(12 * self.sc))]
        rows = [r for r in rows if len(r)]
        w = float(np.median([r.max() - r.min() for r in rows])); x = float(np.mean([r.mean() for r in rows]))
        return top, x, w

class Dressed:
    """body frames + FlaHead placed on the neck (chin over the neck stub)"""
    def __init__(self, body, head, ratio=2.6, drop=0.35, dx=0.0, s=None):
        self.B, self.H = body, head
        top, nx, nw = body.neck()
        base = np.array(head.base); sk = skin_mask(base); A = head.anchors()
        mx = int(A['mouth'][0]); ys = np.where(sk[:, max(0, mx - 30):mx + 30].any(1))[0]; chin = ys.max()
        xs = np.where(sk.any(0))[0]; fw = np.percentile(xs, 98) - np.percentile(xs, 2)
        cx = np.where(sk[chin - int(0.04 * base.shape[0]):chin + 1].any(0))[0].mean()
        self.s = s if s else ratio * nw / fw
        self.ox = nx - cx * self.s + dx * nw; self.oy = top + drop * nw - chin * self.s
        self.pivot = (nx, top + drop * nw)
        self.pad = int(head.size[1] * self.s)
        self.head_cache = {}

    def head_img(self, **st):
        k = tuple(sorted(st.items()))
        if k not in self.head_cache:
            h = self.H.frame(**st); self.head_cache[k] = h.resize((int(h.width * self.s), int(h.height * self.s)), Image.LANCZOS)
        return self.head_cache[k]

    def compose(self, bf, tilt=0.0, **st):
        b = self.B.frame(bf); P = self.pad
        can = Image.new('RGBA', (b.width + 2 * P, b.height + P), (0, 0, 0, 0)); can.alpha_composite(b, (P, P))
        h = self.head_img(**st)
        lay = Image.new('RGBA', can.size, (0, 0, 0, 0)); lay.paste(h, (int(round(P + self.ox)), int(round(P + self.oy))), h)
        if abs(tilt) > 1e-3:
            lay = lay.rotate(-tilt, resample=Image.BICUBIC, center=(P + self.pivot[0], P + self.pivot[1]))
        # soft jaw shadow on the neck so the head sits on it (only where the body is)
        sh_a = lay.getchannel('A')
        off = Image.new('L', can.size, 0); off.paste(sh_a, (int(0.04 * self.pad), int(0.035 * self.pad)))
        off = off.filter(ImageFilter.GaussianBlur(0.02 * self.pad))
        off = Image.fromarray((np.array(off, dtype=np.float32) * (np.array(can.getchannel('A'), dtype=np.float32) / 255) * 0.30).astype(np.uint8))
        shade = Image.new('RGBA', can.size, (150, 70, 30, 0)); shade.putalpha(off)
        can.alpha_composite(shade)
        can.alpha_composite(lay)
        return can, (P, P)
