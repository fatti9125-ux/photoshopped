"""Two-arm forearm kit for a standing sprite (both arms, one body), kept in sprite coordinates.

For each side: the forearm + hand is cut from the character's own drawing (snapped along its ink lines), the body
behind it is refilled where something must be there (cloth/trousers, never the background), and the piece is split
at the cuff into sleeve + original hand so a gesture can swap the hand for a library hand shape.

spec (json):
  base, pad,
  arms: { L|R: { remove, remove_seeds, remove_exclude_pts, remove_dark_px, elbow, cuff (two points: the cuff's
                 bottom line), shoulder (cap polygon: upper sleeve drawn over the joint), fills[], disc, extend_under } }
out: <prefix>_body.png, <prefix>_{L,R}_sleeve.png, <prefix>_{L,R}_hand.png, <prefix>_{L,R}_cap.png, <prefix>.json
All images share one padded canvas (sprite + pad on every side).

usage: python3 arm2_kit.py spec.json out_prefix big-lama.pt
"""
import sys, os, json
import numpy as np
from scipy import ndimage
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from arm_kit import load, poly_mask, snap_region, repaint, save


def side_line_mask(hw, p0, p1, below=True):
    """pixels on one side of the line p0-p1 (below = the side away from the elbow, i.e. larger y)."""
    yy, xx = np.mgrid[0:hw[0], 0:hw[1]].astype(np.float32)
    (x0, y0), (x1, y1) = p0, p1
    s = (x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0)
    return s > 0 if below else s <= 0


def build(spec, root, lama):
    base = load(os.path.join(root, spec['base'])); pad = int(spec.get('pad', 300))
    baseP = np.pad(base, ((pad, pad), (pad, pad), (0, 0))); hw = baseP.shape[:2]
    def sh(pts): return [[p[0] + pad, p[1] + pad] for p in pts]
    body = baseP.copy(); out = {}; meta = dict(pad=pad, size=[base.shape[1], base.shape[0]], arms={})
    rems = {}
    for side, a in spec['arms'].items():
        exc = []
        for x, y, tol in a.get('remove_exclude_pts', []):
            c = np.median(baseP[y + pad - 3:y + pad + 4, x + pad - 3:x + pad + 4, :3].reshape(-1, 3), 0); exc.append([*c, tol])
        seeds = list(a['remove_seeds'])
        for x0, y0, x1, y1 in a.get('seed_lines', []):     # a seed every 3 px (ribbed cuffs, separate fingers)
            n = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) / 3))
            seeds += [[x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n] for i in range(n + 1)]
        rem = snap_region(baseP, sh(a['remove']), sh(seeds), exclude=exc, dark_px=int(a.get('remove_dark_px', 6)))
        rems[side] = rem
    for side, a in spec['arms'].items():
        rem = rems[side]
        kept = (baseP[..., 3] > 128) & ~rem
        for o in rems.values():
            if o is not rem: kept &= ~o
        seam = ndimage.binary_dilation(kept, iterations=int(a.get('seam_overlap', 3))) & rem
        if a.get('shoulder'): seam &= poly_mask(hw, sh(a['shoulder']))     # overlap only at the joint
        body[..., 3] *= ~(rem & ~seam)
        halo = poly_mask(hw, sh(a['remove'])) & (baseP[..., 3] < 200) & ~ndimage.binary_dilation((baseP[..., 3] > 200) & ~rem, iterations=2)
        body[..., 3][halo] = 0
    for side, a in spec['arms'].items():
        rem = rems[side]
        keep = poly_mask(hw, sh(a['shoulder'])) & ~rem if a.get('shoulder') else None
        for fd in a.get('fills', []):
            body = repaint(body, rem, hw, sh(fd['poly']), dict(fd, keep=keep), sh(fd['ink']) if fd.get('ink') else None, lama, pad)
            if fd.get('ink'):       # nothing may stay outside the new edge (specks of the old hand / outline)
                ys = [p[1] + pad for p in fd['poly']]; yy = np.arange(hw[0])[:, None]
                band = (yy >= min(ys)) & (yy <= max(ys))
                out_side = band & ndimage.binary_dilation(rem, iterations=8) & ~poly_mask(hw, sh(fd['poly']))
                ink_m = np.zeros(hw, bool)
                from PIL import ImageDraw as _D
                im_ = Image.new('L', (hw[1], hw[0]), 0); _D.Draw(im_).line([tuple(p) for p in sh(fd['ink'])], fill=255, width=int(fd.get('ink_w', 5)) + 2)
                out_side &= ~(np.array(im_) > 0)
                if a.get('shoulder'): out_side &= ~poly_mask(hw, sh(a['shoulder']))
                body[..., 3][out_side] = 0
    # drop specks the cut left detached from the body (bits of outline, a fingertip pixel)
    lab, n = ndimage.label(body[..., 3] > 40)
    if n > 1:
        sz = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1)); big = sz.max()
        for i, z in enumerate(sz):
            if z < max(400, 0.002 * big): body[..., 3][lab == i + 1] = 0
    # round elbow cap (sleeve texture + its outline arc), drawn OVER the forearm so the forearm's straight cut
    # tucks under it; the arc fades in with the bend at runtime, so the rest pose stays the original drawing
    elbows = {}
    for side, a in spec['arms'].items():
        if not a.get('elbow_end'): continue
        rem = rems[side]; ex, ey = a['elbow'][0] + pad, a['elbow'][1] + pad
        rx, ry = a['elbow_end']
        yy, xx = np.mgrid[0:hw[0], 0:hw[1]].astype(np.float32)
        e = np.sqrt(((xx - ex) / rx) ** 2 + ((yy - ey) / ry) ** 2)
        inside = (yy >= ey - 1) & (baseP[..., 3] > 200) & rem
        soft = np.clip((1 - e) * min(rx, ry) / 1.2 + 0.5, 0, 1) * inside
        fill = baseP.copy(); fill[..., 3] = 255 * soft
        ring = np.clip(1 - np.abs(e - 1) * min(rx, ry) / a.get('elbow_ink', 2.4), 0, 1) * (yy >= ey) * ndimage.binary_dilation(baseP[..., 3] > 200, iterations=2)
        ink = np.zeros_like(baseP); ink[..., :3] = np.array(a.get('ink_rgb', [22, 20, 40]), np.float32); ink[..., 3] = 255 * ring
        elbows[side] = (fill, ink)
    for side, a in spec['arms'].items():
        rem = rems[side]; el = (a['elbow'][0] + pad, a['elbow'][1] + pad)
        src = baseP.copy(); alpha = rem.astype(np.float32)
        if a.get('shoulder') and a.get('extend_under'):
            under = poly_mask(hw, sh(a['shoulder'])) & (baseP[..., 3] > 200) & ~rem
            ext = ndimage.binary_dilation(rem, iterations=int(a['extend_under'])) & under & ~rem
            _, (iy, ix) = ndimage.distance_transform_edt(~rem, return_indices=True)
            src[ext, :3] = src[iy[ext], ix[ext], :3]; src[ext, 3] = 255
            alpha = np.maximum(alpha, ext.astype(np.float32))
        if a.get('disc'):
            yy, xx = np.mgrid[0:hw[0], 0:hw[1]]
            dist = np.sqrt((xx - el[0]) ** 2 + (yy - el[1]) ** 2)
            disc = np.clip((a['disc'] - dist) / a.get('disc_feather', 10.0), 0, 1) * (baseP[..., 3] > 20)
            if a.get('disc_poly'): disc *= ndimage.gaussian_filter(poly_mask(hw, sh(a['disc_poly'])).astype(np.float32), 2.0)
            alpha = np.maximum(alpha, disc)
        alpha = ndimage.gaussian_filter(alpha, 0.6)
        piece = src.copy(); piece[..., 3] = src[..., 3] * alpha
        c0, c1 = sh(a['cuff'])
        below = side_line_mask(hw, c0, c1) if c0[0] < c1[0] else ~side_line_mask(hw, c0, c1)
        hm = ndimage.gaussian_filter(below.astype(np.float32), 0.7)
        hand = piece.copy(); hand[..., 3] *= hm
        sleeve = piece.copy(); sleeve[..., 3] *= 1 - hm
        cap = np.zeros_like(body)
        if a.get('shoulder'):
            cm = ndimage.gaussian_filter(poly_mask(hw, sh(a['shoulder'])).astype(np.float32), 1.2)
            cap = body.copy(); cap[..., 3] *= cm * ~rem
        out[side] = (sleeve, hand, cap) + (elbows.get(side, (None, None)))
        ys, xs = np.where(hand[..., 3] > 128)
        wrist = [(c0[0] + c1[0]) / 2, (c0[1] + c1[1]) / 2]
        meta['arms'][side] = dict(elbow=list(el), wrist=wrist, hand_box=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
    return body, out, meta


if __name__ == '__main__':
    spec_path, prefix, lama = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = json.load(open(spec_path)); root = spec.get('root', os.path.dirname(spec_path))
    body, out, meta = build(spec, root, lama)
    save(body, prefix + '_body.png')
    for s, (sl, hd, cp, ef, ei) in out.items():
        save(sl, f'{prefix}_{s}_sleeve.png'); save(hd, f'{prefix}_{s}_hand.png'); save(cp, f'{prefix}_{s}_cap.png')
        if ef is not None: save(ef, f'{prefix}_{s}_elbow.png'); save(ei, f'{prefix}_{s}_elbowink.png'); meta['arms'][s]['elbow_layer'] = True
    json.dump(meta, open(prefix + '.json', 'w'), indent=1, default=float)
    print('arm2 kit', prefix, meta)
