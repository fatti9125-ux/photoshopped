"""Pose compositor for arm2 kits + a talking-arm pose pack (Arm Pivots.csv + hand library PSD).

The arm art is the character's own (arm2_kit pieces); the pack supplies the pose angles (forearm rotation at the
elbow, read from its shoulder/elbow/wrist pivots) and the hand shapes (Palm Up, Point, ...), scaled to the size of
the character's own hand.
"""
import csv, json, math, os
import numpy as np, cv2
from PIL import Image

HAND_TURN = {'Point': 90}   # library Point hands point across the wrist
POSE_HAND = {'02 Palm Up L': 'Palm Up', '03 Palm Up R': 'Palm Up', '04 Point L': 'Point', '05 Point R': 'Point',
             '06 Explain Both': 'Palm Up', '07 Low Extend L': 'Flat', '08 Low Extend R': 'Flat', '09 Palm Out': 'Flat',
             '10 Forearm to Chest': 'Flat', '13 Seated Palm Up': 'Palm Up'}


def load(p): return np.array(Image.open(p).convert('RGBA')).astype(np.float32)


_BOX = {}


def _bbox(src):
    """non-empty box of a layer (cached for the kit's fixed layers)"""
    k = (id(src), src.shape)
    if k not in _BOX or _BOX[k][0] is not src:
        ys, xs = np.where(src[..., 3] > 2)
        b = None if not len(xs) else (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
        _BOX[k] = (src, b)
    return _BOX[k][1]


def rot_paste(dst, src, piv_src, piv_dst, deg, scale=1.0):
    """composite src (RGBA float, premultiplied on the fly) rotated by deg (image-space, + = clockwise) about
    piv_src, landing piv_src on piv_dst, over dst (in place)"""
    b = _bbox(src)
    if b is None: return
    x0, y0, x1, y1 = b
    crop = src[y0:y1, x0:x1].copy(); crop[..., :3] *= crop[..., 3:4] / 255
    px, py = piv_src[0] - x0, piv_src[1] - y0
    R = math.hypot(max(px, crop.shape[1] - px), max(py, crop.shape[0] - py)) * scale + 4
    M = cv2.getRotationMatrix2D((float(px), float(py)), -float(deg), float(scale))
    ox, oy = int(math.floor(piv_dst[0] - R)), int(math.floor(piv_dst[1] - R)); n = int(2 * R) + 2
    M[0, 2] += piv_dst[0] - px - ox; M[1, 2] += piv_dst[1] - py - oy
    w = cv2.warpAffine(crop, M, (n, n), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    w = np.clip(w, 0, 255)
    H, W = dst.shape[:2]
    a0x, a0y, a1x, a1y = max(0, ox), max(0, oy), min(W, ox + n), min(H, oy + n)
    if a1x <= a0x or a1y <= a0y: return
    s = w[a0y - oy:a1y - oy, a0x - ox:a1x - ox]; d = dst[a0y:a1y, a0x:a1x]
    a = s[..., 3:4] / 255
    d[..., :3] = s[..., :3] + d[..., :3] * (d[..., 3:4] / 255) * (1 - a)
    d[..., 3:4] = s[..., 3:4] + d[..., 3:4] * (1 - a)
    d[..., :3] = np.where(d[..., 3:4] > 1e-3, d[..., :3] / np.maximum(d[..., 3:4] / 255, 1e-3), 0)


def over(dst, src, k=1.0):
    """src over dst (in place), src alpha scaled by k; only inside src's non-empty box"""
    b = _bbox(src)
    if b is None: return
    x0, y0, x1, y1 = b; s = src[y0:y1, x0:x1]; d = dst[y0:y1, x0:x1]
    a = s[..., 3:4] / 255 * k; da = d[..., 3:4] / 255
    oa = a + da * (1 - a)
    d[..., :3] = np.where(oa > 1e-3, (s[..., :3] * a + d[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-3), 0)
    d[..., 3:4] = oa * 255


class Kit2:
    def __init__(self, prefix, pack_csv, pack_name, layers_psd):
        self.meta = json.load(open(prefix + '.json')); pad = self.meta['pad']
        self.body = load(prefix + '_body.png')
        self.side = {}
        for s in 'LR':
            self.side[s] = dict(sleeve=load(f'{prefix}_{s}_sleeve.png'), hand=load(f'{prefix}_{s}_hand.png'),
                                cap=load(f'{prefix}_{s}_cap.png'), **self.meta['arms'][s])
            if self.side[s].get('elbow_layer'):
                self.side[s]['elbow_fill'] = load(f'{prefix}_{s}_elbow.png'); self.side[s]['elbow_ink'] = load(f'{prefix}_{s}_elbowink.png')
        rows = [r for r in csv.DictReader(open(pack_csv, encoding='utf-8-sig')) if r['character'] == pack_name]
        ox = float(rows[0]['source_sprite_x'])
        self.piv = {(r['pose'], r['screen_side']): {k: float(r[k]) - (ox if k.endswith('_x') else 0) for k in
                    ('shoulder_x', 'shoulder_y', 'elbow_x', 'elbow_y', 'wrist_x', 'wrist_y')} for r in rows}
        self.poses = sorted({k[0] for k in self.piv})
        # pack hands (sprite coords) -> anchored at the pack's rest wrist, scaled to this character's hand
        from psd_tools import PSDImage
        lg = {g.name: g for g in PSDImage.open(layers_psd)}
        self.hands = {}
        for g in lg['Hand Library']:
            for l in g:
                s = 'L' if l.name.startswith('Left') else 'R'
                im = np.array(l.topil().convert('RGBA')).astype(np.float32)
                self.hands[(g.name, s)] = (im, l.left, l.top)
        # library hands are drawn wrist-up: anchor = top centre of the drawing, a little inside so the cuff
        # overlaps the wrist
        self.anchor = {}
        for (typ, s), (im, lx, ly) in self.hands.items():
            ys, xs = np.where(im[..., 3] > 128); top = ys.min()
            row = xs[ys < top + 6]
            self.anchor[(typ, s)] = (float(row.mean()), float(top + 8))
        for s in 'LR':
            im, lx, ly = self.hands[('Rest', s)]
            ys, xs = np.where(im[..., 3] > 128)
            hb = self.side[s]['hand_box']
            self.side[s]['hand_scale'] = (hb[3] - hb[1] + 1) / (ys.max() - ys.min() + 1)
        self.pad = pad

    def fore_delta(self, pose, s):
        """forearm rotation (deg, image space, + clockwise) of `pose` relative to the pack's rest pose"""
        def ang(p): return math.degrees(math.atan2(p['wrist_y'] - p['elbow_y'], p['wrist_x'] - p['elbow_x']))
        d = ang(self.piv[(pose, s)]) - ang(self.piv[('01 Rest', s)])
        return (d + 180) % 360 - 180

    def hand_for(self, pose, s):
        if pose in ('01 Rest', '12 Seated on Lap'): return None
        if pose.endswith(' L') or pose.endswith(' R'):
            if not pose.endswith(' ' + s): return None
        if abs(self.fore_delta(pose, s)) < 8: return None
        return POSE_HAND.get(pose)

    def render(self, ang, hand, body=None):
        """ang: {'L': deg, 'R': deg} forearm rotation; hand: {'L': None|'Palm Up'|..., ...}; returns padded RGBA"""
        out = (self.body if body is None else body).copy()
        for s in 'LR':
            A = self.side[s]; el = A['elbow']; d = ang.get(s, 0.0)
            th = math.radians(d); wx, wy = A['wrist'][0] - el[0], A['wrist'][1] - el[1]
            wr = (el[0] + wx * math.cos(th) - wy * math.sin(th), el[1] + wx * math.sin(th) + wy * math.cos(th))
            h = hand.get(s)
            if h is None:
                rot_paste(out, A['hand'], el, el, d)
            else:                                   # library hand under the cuff, turned with the forearm
                im, lx, ly = self.hands[(h, s)]
                ex = HAND_TURN.get(h, 0) * (1 if s == 'L' else -1)   # finger along the forearm
                rot_paste(out, im, self.anchor[(h, s)], wr, d + ex, A['hand_scale'])
            rot_paste(out, A['sleeve'], el, el, d)
            over(out, A['cap'])
            if 'elbow_fill' in A and abs(d) > 0.5:
                over(out, A['elbow_fill'])
                over(out, A['elbow_ink'], min(1.0, abs(d) / 25.0))
        return out
