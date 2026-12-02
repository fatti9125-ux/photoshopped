"""Locate eyes (sclera blobs) and mouth (lip colour taken from the sheet's own REST sprite) on every pose."""
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage

OVR = {}
POSES = ['stand_neutral', 'stand_talk', 'sit_floor', 'sit_sofa']
HEAD_FRAC = {'stand_neutral': 0.22, 'stand_talk': 0.22, 'sit_floor': 0.36, 'sit_sofa': 0.30}

def load(p): return np.array(Image.open(p).convert('RGBA')).astype(np.float32)

def find_eyes(im, frac, wmin=200, wspread=40):
    H, W = im.shape[:2]; h = int(H * frac)
    rgb = im[:h, ..., :3]; a = im[:h, ..., 3] > 200
    mx, mn = rgb.max(-1), rgb.min(-1)
    white = a & (mn > wmin) & (mx - mn < wspread)
    # sclera blobs: fill holes so the iris is included
    lab, n = ndimage.label(ndimage.binary_closing(np.pad(white, 8), iterations=7)[8:-8, 8:-8])   # bridge across the iris
    cands = []
    for i, sl in enumerate(ndimage.find_objects(lab)):
        ys, xs = sl; bh, bw = ys.stop - ys.start, xs.stop - xs.start
        area = (lab[sl] == i + 1).sum()
        if area < 40 or bw < 8: continue
        if not (0.4 < bw / max(bh, 1) < 4.5): continue
        # an eye sits inside the face: its surroundings must be mostly skin (rejects grey/white hair, teeth)
        ry0, ry1 = max(0, ys.start - bh), ys.stop + bh; rx0, rx1 = max(0, xs.start - bh), xs.stop + bh
        ring = rgb[ry0:ry1, rx0:rx1].reshape(-1, 3); ra = a[ry0:ry1, rx0:rx1].reshape(-1)
        r_, g_, b_ = ring[:, 0], ring[:, 1], ring[:, 2]
        skinlike = ra & (r_ > 140) & (r_ >= g_) & (g_ >= b_) & (r_ - b_ > 35)
        if skinlike.mean() < 0.3: continue
        # must contain a dark iris/pupil (rejects hair flowers, teeth, white cloth)
        if (rgb[sl][..., :3].max(-1) < 95).mean() < 0.06: continue
        cands.append(dict(x0=xs.start, y0=ys.start, x1=xs.stop, y1=ys.stop, area=int(area), cy=(ys.start + ys.stop) / 2))
    # merge pieces of one eye split by a large iris (small horizontal gap, overlapping rows)
    merged = True
    while merged:
        merged = False
        for i in range(len(cands)):
            for j in range(i + 1, len(cands)):
                A, B = cands[i], cands[j]; hh = max(A['y1'] - A['y0'], B['y1'] - B['y0'])
                gap = max(A['x0'], B['x0']) - min(A['x1'], B['x1'])
                vov = min(A['y1'], B['y1']) - max(A['y0'], B['y0'])
                if gap < hh * 0.6 and vov > hh * 0.4:
                    cands[i] = dict(x0=min(A['x0'], B['x0']), y0=min(A['y0'], B['y0']), x1=max(A['x1'], B['x1']), y1=max(A['y1'], B['y1']),
                                    area=A['area'] + B['area'], cy=(min(A['y0'], B['y0']) + max(A['y1'], B['y1'])) / 2)
                    cands.pop(j); merged = True; break
            if merged: break
    best, bs = None, -1
    for i in range(len(cands)):
        for j in range(len(cands)):
            A, B = cands[i], cands[j]
            if A['x1'] > B['x0']: continue                                   # A left of B
            dy = abs(A['cy'] - B['cy']); size = min(A['area'], B['area']) / max(A['area'], B['area'])
            gap = B['x0'] - A['x1']; ew = max(A['x1'] - A['x0'], B['x1'] - B['x0'])
            if dy > ew * 0.8 or gap > ew * 4.0: continue
            sc = (A['area'] + B['area']) * size
            if sc > bs: bs, best = sc, (A, B)
    if best is None: raise RuntimeError('eyes not found')
    # skin colour sampled just below the eyes
    A_, B_ = best; eh = max(A_['y1'] - A_['y0'], B_['y1'] - B_['y0'])
    sy0, sy1 = int(max(A_['y1'], B_['y1']) + eh * 0.4), int(max(A_['y1'], B_['y1']) + eh * 1.0)
    patch = rgb[sy0:sy1, A_['x0']:B_['x1']].reshape(-1, 3); skin = np.median(patch, axis=0)
    nonskin = a & (np.sqrt(((rgb - skin) ** 2).sum(-1)) > 70)
    out = []
    for e in best:
        bw = e['x1'] - e['x0']; bh = e['y1'] - e['y0']
        win = np.zeros_like(nonskin)
        win[max(0, e['y0'] - int(bh * 0.35)):e['y1'] + int(bh * 0.35), max(0, e['x0'] - int(bh * 1.1)):e['x1'] + int(bh * 1.1)] = True
        seed = (lab == lab[(e['y0'] + e['y1']) // 2, (e['x0'] + e['x1']) // 2]) if lab[(e['y0'] + e['y1']) // 2, (e['x0'] + e['x1']) // 2] else np.zeros_like(win)
        seed[e['y0']:e['y1'], e['x0']:e['x1']] |= white[e['y0']:e['y1'], e['x0']:e['x1']]
        reg = ndimage.binary_propagation(seed & win, mask=(nonskin | seed) & win)
        ys, xs = np.where(reg)
        gx0, gx1, gy0, gy1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        # cap growth (glasses rims, lashes touching the other eye): eye box stays near the sclera blob
        mw_, mh_ = max(bw * 1.15, bh * 1.55), bh * 1.3
        cx_ = (e['x0'] + e['x1']) / 2; cy_ = (e['y0'] + e['y1']) / 2
        gcx = np.clip((gx0 + gx1) / 2, cx_ - bh * 0.5, cx_ + bh * 0.5)
        gx0, gx1 = max(gx0, gcx - mw_ / 2), min(gx1, gcx + mw_ / 2)
        gy0, gy1 = max(gy0, cy_ - mh_ / 2), min(gy1, cy_ + mh_ / 2)
        out.append(dict(x0=int(gx0), y0=int(gy0), x1=int(gx1), y1=int(gy1)))
    return out, skin

def lip_colour(mrest):
    a = mrest[..., 3] > 200; return np.median(mrest[..., :3][a], axis=0)

def find_mouth(im, eyes, lipc, skin=None, match_pose=False):
    """Lip-coloured blob in a window under the nose; for moustached men fall back to just under the moustache."""
    L, R = eyes
    lc = ((L['x0'] + L['x1']) / 2, (L['y0'] + L['y1']) / 2); rc = ((R['x0'] + R['x1']) / 2, (R['y0'] + R['y1']) / 2)
    dist = rc[0] - lc[0]; ey = (lc[1] + rc[1]) / 2
    x0 = int(L['x0']); x1 = int(R['x1']); y0 = int(ey + dist * 0.55); y1 = int(ey + dist * 1.35)
    rgb = im[y0:y1, x0:x1, :3]; a = im[y0:y1, x0:x1, 3] > 200
    d = np.sqrt(((rgb - lipc) ** 2).sum(-1))
    lab, n = ndimage.label(ndimage.binary_closing(a & (d < 45), iterations=2))
    if n:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)); k = int(np.argmax(sizes)) + 1
        if sizes[k - 1] > dist * dist * 0.02:
            sl = ndimage.find_objects(lab)[k - 1]
            mx_ = x0 + (sl[1].start + sl[1].stop) / 2
            if abs(mx_ - (lc[0] + rc[0]) / 2) < dist * 0.45 and (sl[1].stop - sl[1].start) < dist * 1.1:
                box = dict(x0=x0 + sl[1].start, y0=y0 + sl[0].start, x1=x0 + sl[1].stop, y1=y0 + sl[0].stop, how='lips')
                if skin is not None:
                    # 2nd pass with the pose's OWN lip colour (sheet sprites can be a different shade, e.g. F02)
                    bw = box['x1'] - box['x0']; pad = int(bw * 0.35)
                    X0, X1 = max(0, box['x0'] - pad), box['x1'] + pad; Y0, Y1 = max(0, box['y0'] - pad), box['y1'] + pad
                    reg = im[Y0:Y1, X0:X1]; rr = reg[..., :3]
                    nons = (np.sqrt(((rr - skin) ** 2).sum(-1)) > 45) & (rr.max(-1) > 70) & (reg[..., 3] > 200) & (rr[..., 0] - rr[..., 1] > 60)
                    if nons.sum() > 10:
                        own = np.median(rr[nons], axis=0)
                        m2 = (np.sqrt(((rr - own) ** 2).sum(-1)) < 50) & (reg[..., 3] > 200)
                        lab2, n2 = ndimage.label(ndimage.binary_closing(m2, iterations=2))
                        if n2:
                            sz = ndimage.sum(np.ones(lab2.shape), lab2, range(1, n2 + 1)); k2 = int(np.argmax(sz)) + 1
                            s2 = ndimage.find_objects(lab2)[k2 - 1]
                            if match_pose and (s2[1].stop - s2[1].start) >= bw:
                                box.update(x0=X0 + s2[1].start, x1=X0 + s2[1].stop, y0=Y0 + s2[0].start, y1=Y0 + s2[0].stop)
                        box['lip_pose_colour'] = [float(v) for v in own]
                return box
    mxv, mnv = rgb.max(-1), rgb.min(-1)
    dark = a & ((mxv < 70) | ((mxv - mnv < 28) & (mxv < 235) & (mxv > 120)))   # black or grey moustache
    lab, n = ndimage.label(dark)
    if n:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)); k = int(np.argmax(sizes)) + 1
        sl = ndimage.find_objects(lab)[k - 1]; cx = x0 + (sl[1].start + sl[1].stop) / 2; yb = y0 + sl[0].stop
        w = dist * 0.55
        if sizes[k - 1] > dist * dist * 0.04 and abs(cx - (lc[0] + rc[0]) / 2) < dist * 0.45: return dict(x0=int(cx - w / 2), y0=int(yb - dist * 0.12), x1=int(cx + w / 2), y1=int(yb + dist * 0.12), how='moustache')
    cx = (lc[0] + rc[0]) / 2; cy = ey + dist * 0.95; w = dist * 0.55
    return dict(x0=int(cx - w / 2), y0=int(cy - dist * 0.1), x1=int(cx + w / 2), y1=int(cy + dist * 0.1), how='geometry')

def main(d):
    global OVR
    import os
    allo = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overrides.json')))
    OVR = allo.get(os.path.basename(d.rstrip('/')), {})
    lipc = lip_colour(load(f'{d}/mouth_REST.png'))
    rig = {'lip_colour': lipc.tolist()}
    for p in POSES:
        im = load(f'{d}/{p}.png')
        for wmin, wspread in ((200, 40), (185, 50), (170, 60)):   # small/soft sheets: relax the sclera test only on failure
            try: eyes, skin = find_eyes(im, HEAD_FRAC[p], wmin, wspread); break
            except RuntimeError:
                if wmin == 170: raise
        mouth = find_mouth(im, eyes, lipc, skin, OVR.get('match_pose_lips', False))
        rig[p] = dict(eyeL=eyes[0], eyeR=eyes[1], mouth=mouth, skin=skin.tolist(), size=[im.shape[1], im.shape[0]])
    json.dump(rig, open(f'{d}/rig.json', 'w'), indent=1, default=int)
    print(d.split('/')[-1], 'ok')

if __name__ == '__main__':
    main(sys.argv[1])
