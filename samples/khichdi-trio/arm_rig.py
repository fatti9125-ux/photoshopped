"""3-joint cutout arm (shoulder -> elbow -> wrist -> hand) built from a sheet's talking pose.

The raised arm of stand_talk (rig.Character.gesture mask) is split at the elbow and at the wrist (the bangle):
  upper arm  : rotates about the shoulder (the rig's existing raise/lower swing, eased)
  forearm    : rotates about the elbow (bend / extend, wave)
  hand       : rotates about the wrist; either the sheet's own open palm, or a hand sprite from the hand sheet
               (scaled to the wrist thickness, skin-matched, outlined like the sheet art), always attached to the forearm.
Pieces overlap at the joints (round caps) so bending never opens a gap; the forearm and its bangle are drawn over the
hand so the wrist seam is hidden. Ported timing ideas from the JSFL packs: eases (AnJsflScript 05.补间具体), wave/
shake keys (02.头部 一键摇头 / 丝滑摇头), 30-frame Sine flutter (07.优化 裙带飘动).
"""
import math
import numpy as np
from PIL import Image
from scipy import ndimage
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'green-screen-animation', 'tools'))
from rig import hq_remap

def _rot_remap(img, piv, deg):
    if abs(deg) < 1e-3: return img
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); th = math.radians(-deg); px, py = piv
    sx = px + (xx - px) * math.cos(th) - (yy - py) * math.sin(th)
    sy = py + (xx - px) * math.sin(th) + (yy - py) * math.cos(th)
    return hq_remap(img, sy, sx)

def _rot_pt(p, piv, deg):
    th = math.radians(deg); x, y = p[0] - piv[0], p[1] - piv[1]
    return (piv[0] + x * math.cos(th) - y * math.sin(th), piv[1] + x * math.sin(th) + y * math.cos(th))

def _over(dst, src):
    a = src[..., 3:4] / 255; dst[..., :3] = src[..., :3] * a + dst[..., :3] * (1 - a); dst[..., 3:4] = np.maximum(dst[..., 3:4], src[..., 3:4]); return dst

class ArmRig:
    def __init__(self, ch, hand_sprites=None):
        self.ch = ch; G = ch.gesture; assert G is not None
        img = ch.poses['stand_talk']['img']; H, W = img.shape[:2]; self.H, self.W = H, W
        arm = G['mask'] & (img[..., 3] > 0); S = G['pivot']
        rgb = img[..., :3]; r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        # wrist = the bangle on this arm (pink/red band); fallback: 80 % along the arm toward its far end
        pink = arm & (r > 160) & (g < 120) & (r - g > 80)
        yy, xx = np.mgrid[0:H, 0:W]
        far = np.unravel_index(np.argmax(np.where(arm, (xx - S[0]) ** 2 + (yy - S[1]) ** 2, -1)), arm.shape)
        tip = (float(far[1]), float(far[0]))
        if pink.sum() > 30:
            lab, n = ndimage.label(ndimage.binary_closing(pink, iterations=2)); sz = ndimage.sum(pink, lab, range(1, n + 1))
            bm = lab == (np.argmax(sz) + 1); by, bx = np.where(bm); wr = (float(bx.mean()), float(by.mean())); self.bangle = bm
        else:
            wr = (S[0] + 0.8 * (tip[0] - S[0]), S[1] + 0.8 * (tip[1] - S[1])); self.bangle = np.zeros((H, W), bool)
        # elbow = arm centre-line point farthest from the shoulder-wrist line (the bend), found on the distance ridge
        dt = ndimage.distance_transform_edt(arm)
        sx, sy = S; wx, wy = wr; L = math.hypot(wx - sx, wy - sy); ux, uy = (wx - sx) / L, (wy - sy) / L
        along = (xx - sx) * ux + (yy - sy) * uy; perp = (xx - sx) * (-uy) + (yy - sy) * ux
        ridge = arm & (dt >= np.maximum(2, 0.6 * ndimage.maximum_filter(dt, size=9))) & (along > 0.2 * L) & (along < 0.8 * L)
        if ridge.any():
            ys, xs = np.where(ridge); pp = perp[ys, xs]; i = int(np.argmax(np.abs(pp))) if np.abs(pp).max() > 0.05 * L else int(np.argmin(np.abs(along[ys, xs] - 0.5 * L)))
            el = (float(xs[i]), float(ys[i]))
        else: el = (sx + 0.5 * (wx - sx), sy + 0.5 * (wy - sy))
        if not self.bangle.any():                              # no bangle (men): wrist ~70 % of the way elbow -> fingertips
            wr = (el[0] + 0.70 * (tip[0] - el[0]), el[1] + 0.70 * (tip[1] - el[1]))
            ys_, xs_ = np.where(arm); i = int(np.argmin((xs_ - wr[0]) ** 2 + (ys_ - wr[1]) ** 2)); wr = (float(xs_[i]), float(ys_[i]))
            ring = arm & ((xx - wr[0]) ** 2 + (yy - wr[1]) ** 2 < 400)
            if ring.any(): yy_, xx_ = np.where(ring & (dt >= dt[ring].max() * 0.8)); wr = (float(xx_.mean()), float(yy_.mean()))
        self.S, self.E, self.Wr, self.tip = S, el, wr, tip
        self.thick = float(max(dt[int(wr[1]), int(wr[0])], 0.5 * dt[arm & ((xx - wr[0]) ** 2 + (yy - wr[1]) ** 2 < 900)].max()) * 2) or 10.0
        # split pixels: hand = beyond the wrist line (perpendicular to the forearm through the bangle's far edge)
        fx, fy = wr[0] - el[0], wr[1] - el[1]; fl = math.hypot(fx, fy); fx, fy = fx / fl, fy / fl
        self.fdir = (fx, fy)
        if self.bangle.any():
            by, bx = np.where(self.bangle); cut = float(((bx - wr[0]) * fx + (by - wr[1]) * fy).max())
        else: cut = 0.0
        beyond = ((xx - wr[0]) * fx + (yy - wr[1]) * fy) > cut - 1
        self.hand_mask = arm & beyond
        def segd(a, b):                                        # distance of every pixel to the bone segment a-b
            vx, vy = b[0] - a[0], b[1] - a[1]; t = np.clip(((xx - a[0]) * vx + (yy - a[1]) * vy) / (vx * vx + vy * vy), 0, 1)
            return np.hypot(xx - a[0] - t * vx, yy - a[1] - t * vy)
        fore_side = segd(el, wr) < segd(S, el)                 # nearer bone wins (works for acute elbow angles too)
        self.fore_mask = arm & ~beyond & fore_side
        self.upper_mask = arm & ~beyond & ~fore_side
        cap = (xx - el[0]) ** 2 + (yy - el[1]) ** 2 < (self.thick * 0.9) ** 2
        self.fore_mask |= cap & arm & ~beyond                  # round elbow cap travels with the forearm ...
        self.upper_mask |= cap & arm & ~beyond                 # ... and the upper arm keeps one too, under it: no gap when bending
        self.cut = cut
        self.sprites = {}
        if hand_sprites:
            skin = np.median(rgb[self.hand_mask & (img[..., 3] > 200) & (r > 150)], axis=0) if (self.hand_mask & (r > 150)).sum() > 20 else np.array([240, 185, 150.])
            for name, path in hand_sprites.items(): self.sprites[name] = self._prep_sprite(path, skin)

    def _prep_sprite(self, path, skin):
        """sprite drawn pointing LEFT with the wrist at its right edge; returns RGBA (skin-matched + dark outline)."""
        h = np.array(Image.open(path).convert('RGBA')).astype(np.float32)
        ha = h[..., 3] > 128; hs = ha & (h[..., :3].mean(-1) > 170)
        h[..., :3] = np.clip(h[..., :3] * ((skin + 5) / (np.median(h[..., :3][hs], axis=0) + 5)), 0, 255)
        k = self.thick * (1.45 if self.bangle.any() else 1.95) / h.shape[0]   # fist height vs wrist thickness (bare wrists measure thinner)
        h = np.array(Image.fromarray(h.clip(0, 255).astype(np.uint8), 'RGBA').resize((max(2, int(h.shape[1] * k)), max(2, int(h.shape[0] * k))), Image.LANCZOS)).astype(np.float32)
        ol = ndimage.binary_dilation(h[..., 3] > 100, iterations=max(1, int(round(self.thick / 14))))
        ol[:, int(h.shape[1] * 0.85):] = h[:, int(h.shape[1] * 0.85):, 3] > 100     # no outline across the wrist cut
        line = np.zeros_like(h); line[..., :3] = (40, 22, 14); line[..., 3] = ndimage.gaussian_filter(ol.astype(np.float32), 0.6) * 255
        return _over(line, h)

    def _sprite_layer(self, name, wrist_pt, direction_deg):
        """place sprite: its wrist (right-edge centre) at wrist_pt, pointing along direction_deg (image angle)."""
        s = self.sprites[name]; sh, sw = s.shape[:2]
        im = Image.fromarray(s.clip(0, 255).astype(np.uint8), 'RGBA')
        rot = -(direction_deg - 180.0)                           # sprite points at 180 deg (left)
        big = Image.new('RGBA', (sw * 2 + 4, sw * 2 + 4), (0, 0, 0, 0)); big.paste(im, (sw + 2 - sw + int(sw * 0.06), sw + 2 - sh // 2))
        big = big.rotate(rot, Image.BICUBIC, center=(sw + 2, sw + 2))
        lay = Image.new('RGBA', (self.W, self.H), (0, 0, 0, 0))
        lay.alpha_composite(big, dest=(int(round(wrist_pt[0] - (sw + 2))), int(round(wrist_pt[1] - (sw + 2))))) if True else None
        return np.array(lay).astype(np.float32)

    def render(self, img, lower_t=0.0, elbow=0.0, wrist=0.0, hand='palm'):
        """img: stand_talk face-state image. lower_t: 0 gesture .. 1 swung down (rig's shoulder swing).
        elbow: degrees the forearm bends (+ = toward the body / up). wrist: hand rotation. hand: 'palm' or a sprite name."""
        G = self.ch.gesture; m = G['mask']
        body = img.copy(); body[..., 3] *= ~m
        upper = img * self.upper_mask[..., None]; fore = img * self.fore_mask[..., None]
        handp = img * self.hand_mask[..., None] if hand == 'palm' else None
        side = 1 if (self.tip[0] - self.S[0]) < 0 else -1          # arm reaching left: positive elbow = rotate clockwise
        eb = elbow * side; wd = wrist * side
        # forearm + hand about the elbow, then hand about the (moved) wrist
        fore = _rot_remap(fore, self.E, eb); wr1 = _rot_pt(self.Wr, self.E, eb)
        if handp is not None:
            handp = _rot_remap(_rot_remap(handp, self.E, eb), wr1, wd)
        else:
            d = math.degrees(math.atan2(self.fdir[1], self.fdir[0])) + eb + wd
            back = (0.35 if self.bangle.any() else 0.55) * self.thick
            wp = (wr1[0] - self.fdir[0] * 0 + math.cos(math.radians(d)) * (self.cut - back), wr1[1] + math.sin(math.radians(d)) * (self.cut - back))
            handp = self._sprite_layer(hand, wp, d)
        if self.bangle.any(): arm = _over(_over(upper, handp), fore)   # forearm + bangle over the hand: the bangle hides the seam
        else: arm = _over(_over(upper, fore), handp)                   # bare wrist: hand over the forearm end, its cuff edge hides the cut
        th = G['delta'] * 0.8 * lower_t
        if abs(th) > 1e-3: arm = _rot_remap(arm, self.S, th)
        return _over(body, arm)
