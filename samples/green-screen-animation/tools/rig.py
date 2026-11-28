"""Cutout-puppet rig built from one green-screen character sheet (parts produced by parse_sheet.py + find_face.py).

Follows .claude/skills/hindi-cartoon-animation/SKILL.md:
  * mouths = sprite swaps held 4-6 frames, REST at phrase breaks
  * blink  = 7 frames (half, half, closed x3, half, half) on a ~57-60 frame timer
  * talking head sway 2-3 deg, idle drift, breathing lift ~0.6 % of height
  * walk   = 15 frames per step / 30-frame cycle, body rises at the passing position
"""
import json, math
import numpy as np
from PIL import Image
from scipy import ndimage

POSES = ['stand_neutral', 'stand_talk', 'sit_floor', 'sit_sofa']
BLINK = ['half', 'half', 'closed', 'closed', 'closed', 'half', 'half']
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

class Character:
    def __init__(self, d):
        self.d = d; self.rig = json.load(open(f'{d}/rig.json'))
        eyes = {k: split_pair(load(f'{d}/eyes_{k}.png')) for k in ('open', 'half', 'closed')}
        self.mouth_src = {k: load(f'{d}/mouth_{k}.png') for k in ('REST', 'A', 'E', 'O', 'U', 'MBP')}
        self._fix_mouths()
        self.poses = {}
        for p in POSES:
            self.poses[p] = self._prep_pose(p, eyes)
        self.walk = self._prep_walk()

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
                self.rig[p]['mouth'] = dict(x0=cx - w / 2, x1=cx + w / 2, y0=cy - h / 2, y1=cy + h / 2, how='lips+anchored', orig_c=M['orig_c'])

    # ---------------- per-pose preparation ----------------
    def _prep_pose(self, p, eyes):
        img = load(f'{self.d}/{p}.png'); r = self.rig[p]; H, W = img.shape[:2]
        L, R = r['eyeL'], r['eyeR']; M = r['mouth']
        lc = ((L['x0'] + L['x1']) / 2, (L['y0'] + L['y1']) / 2); rc = ((R['x0'] + R['x1']) / 2, (R['y0'] + R['y1']) / 2)
        dist = rc[0] - lc[0]
        # eye sprites, fitted per eye (the far eye in 3/4 view is narrower)
        eye_sp = {}
        for st in ('half', 'closed'):
            lst = []
            for side, box in ((0, L), (1, R)):
                o = eyes['open'][side]; kx = (box['x1'] - box['x0']) / o.shape[1]; ky = (box['y1'] - box['y0']) / o.shape[0]
                s = eyes[st][side]
                lst.append((resize(s, s.shape[1] * kx * 1.08, s.shape[0] * ky * 1.08), ((box['x0'] + box['x1']) / 2, (box['y0'] + box['y1']) / 2)))
            eye_sp[st] = lst
        # mouth sprites: scale from detected lips, else from the eye-pair scale
        rest = self.mouth_src['REST']
        eye_pair_w = R['x1'] - L['x0']
        if M.get('how', '').startswith('lips'): km = (M['x1'] - M['x0']) / rest.shape[1]
        else: km = eye_pair_w * 0.40 / rest.shape[1]
        km = float(np.clip(km, eye_pair_w * 0.40 / rest.shape[1], eye_pair_w * 0.60 / rest.shape[1]))
        mc = ((M['x0'] + M['x1']) / 2, (M['y0'] + M['y1']) / 2)
        if M.get('how', '').startswith('moustache'): mc = (mc[0], mc[1] + rest.shape[0] * km * 0.35)   # mouth sits just under the moustache
        mouths = {k: resize(v, v.shape[1] * km, v.shape[0] * km) for k, v in self.mouth_src.items()}
        # clean face: remove the drawn mouth so smaller sprites leave no remnants
        mw = rest.shape[1] * km; mh = max(rest.shape[0] * km, mw * 0.35)
        yy, xx = np.mgrid[0:H, 0:W]
        dark = img[..., :3].max(-1) < 75
        skin = np.array(r.get('skin', [230, 180, 150]), np.float32)
        nonskin = np.sqrt(((img[..., :3] - skin) ** 2).sum(-1)) > 60
        lipc = np.array(self.rig.get('lip_colour', [200, 30, 40]), np.float32)
        hole = np.zeros((H, W), bool)
        centres = [mc] + ([tuple(M['orig_c'])] if M.get('orig_c') and M.get('how', '').endswith('anchored') else [])
        for c0 in centres:   # erase the drawn mouth both where the sprite goes and where the sheet drew it
            hole |= ((((xx - c0[0]) / (mw * 0.72)) ** 2 + ((yy - c0[1]) / (mh * 1.25)) ** 2) < 1) & (yy > c0[1] - mh * 1.0)
            # the drawn mouth may be bigger (open mouth on the gesture pose): every non-skin pixel near it
            near = (((xx - c0[0]) / (mw * 0.95)) ** 2 + ((yy - c0[1]) / (mw * 0.55)) ** 2 < 1) & (yy > c0[1] - mw * 0.20)
            hole |= ndimage.binary_dilation(near & nonskin & (img[..., 3] > 200), iterations=2) & near
            around = ((xx - c0[0]) / (mw * 1.15)) ** 2 + ((yy - c0[1]) / (mw * 0.8)) ** 2 < 1
            lipm = around & (np.sqrt(((img[..., :3] - lipc) ** 2).sum(-1)) < 85) & (img[..., 3] > 200)
            hole |= ndimage.binary_dilation(lipm, iterations=3) & around
        # moustache overlay: dark hair pixels around/above the mouth, redrawn (soft edge) over the mouth sprite
        mo_reg = (np.abs(xx - mc[0]) < mw * 1.3) & (yy > mc[1] - dist * 0.45) & (yy < mc[1] + mh * 0.9) & (img[..., 3] > 200)
        mx = img[..., :3].max(-1); mn = img[..., :3].min(-1)
        hairness = np.maximum(np.clip((115 - mx) / 45, 0, 1),                                   # black moustache
                              np.clip((34 - (mx - mn)) / 10, 0, 1) * (mx > 120) * (yy < mc[1] - mh * 0.1))   # grey moustache
        must = img.copy(); must[..., 3] = np.where(mo_reg, hairness * 255, 0)
        has_moustache = ((must[..., 3] > 128) & (yy < mc[1] - mh * 0.1)).sum() > dist * dist * 0.05   # hair ABOVE the mouth
        fill = hole & (img[..., 3] > 200)
        if has_moustache: fill = fill | (mo_reg & (hairness > 0.3))     # repaint skin under the moustache too (no dark bleed)
        clean = diffuse_fill(img, fill)
        chin = lc[1] + dist * 1.55; neck = lc[1] + dist * 2.05
        return dict(img=img, clean=clean, eyes=eye_sp, mouths=mouths, mc=mc, must=must if has_moustache else None,
                    face=((lc[0] + rc[0]) / 2, (lc[1] + rc[1]) / 2), dist=dist, chin=chin, neck=neck, H=H, W=W)

    # ---------------- face state ----------------
    def face(self, p, mouth='REST', eye='open'):
        P = self.poses[p]; out = P['clean'].copy()
        paste(out, P['mouths'][mouth], *P['mc'])
        if P['must'] is not None:
            a = P['must'][..., 3:4] / 255; out[..., :3] = P['must'][..., :3] * a + out[..., :3] * (1 - a)
        if eye != 'open':
            for sp, c in P['eyes'][eye]: paste(out, sp, *c)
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
        out = np.stack([ndimage.map_coordinates(img[..., c], [sy, sx], order=1, mode='constant', cval=0) for c in range(4)], -1)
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
            handish = ndimage.binary_dilation(handish, iterations=3)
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
            return np.stack([ndimage.map_coordinates(layer[..., c], [sy, sx], order=1) for c in range(4)], -1)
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
        return np.stack([ndimage.map_coordinates(src[..., c], [sy, sx], order=1) for c in range(4)], -1)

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
