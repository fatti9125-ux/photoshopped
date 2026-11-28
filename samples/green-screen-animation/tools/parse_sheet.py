"""Key a green-screen character sheet and cut it into poses + eye/mouth sprites.

Layout (all sheets): row 1 = stand_neutral, stand_talk, sit_floor; row 2 = sit_sofa, lie_awake, lie_asleep;
bottom strip = eyes open/half/closed (pairs) then mouths REST, A, E, O, U, MBP.
Usage: python3 parse_sheet.py <sheet.webp> <out_dir> [work_width=3840]
"""
import sys, os, json
import numpy as np
from PIL import Image
from scipy import ndimage

def key_green(rgb):
    """Colour-distance key against the sampled backdrop green (safe for green sarees/kurtas)."""
    f = rgb.astype(np.float32)
    border = np.concatenate([f[:20].reshape(-1, 3), f[-20:].reshape(-1, 3), f[:, :20].reshape(-1, 3), f[:, -20:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    d = np.sqrt(((f - bg) ** 2).sum(-1))
    a = np.clip((d - 70) / (130 - 70), 0, 1)
    a[ndimage.binary_opening(a > 0.02, iterations=2) == 0] = 0
    # despill only on the soft edge band, so green costumes keep their colour
    edge = ndimage.binary_dilation(a < 0.5, iterations=3) & (a > 0)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    g = np.where(edge, np.minimum(g, np.maximum(r, b) * 1.05), g)
    return np.dstack([r, g, b, a * 255]).clip(0, 255).astype(np.uint8)

def components(alpha, dil, ycut=None):
    m = ndimage.binary_dilation(alpha > 128, iterations=dil)
    if ycut is not None: m[ycut - 3:ycut + 3] = False
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    res = []
    for i, sl in enumerate(objs):
        area = int(((lab[sl] == i + 1) & (alpha[sl] > 128)).sum())
        if area < 400: continue
        res.append(dict(y0=sl[0].start, y1=sl[0].stop, x0=sl[1].start, x1=sl[1].stop, area=area, lab=i + 1))
    return res, lab

def main(sheet, out, ww=3840):
    os.makedirs(out, exist_ok=True)
    im = Image.open(sheet).convert('RGB')
    im = im.resize((ww, ww * im.height // im.width), Image.LANCZOS)
    rgba = key_green(np.array(im)); A = rgba[..., 3]
    H, W = A.shape
    meta = {'work_size': [W, H]}
    strip_y = int(H * 0.86)
    # ---- body poses (above the strip) ----
    # separate the two pose rows at the emptiest scanline (feet of row 1 can touch heads of row 2)
    band = np.arange(int(H * 0.38), int(H * 0.55)); ycut = int(band[np.argmin((A[band] > 128).sum(1))])
    PA = np.where(np.arange(H)[:, None] < strip_y, A, 0); PA[ycut - 3:ycut + 3] = 0
    comps, lab = components(PA, dil=int(W * 0.004), ycut=ycut)
    lab[ycut - 3:ycut + 3] = 0
    comps = [c for c in comps if c['area'] > W * H * 0.004]
    rows = [[c for c in comps if c['y1'] <= ycut + 4], [c for c in comps if c['y0'] >= ycut - 4]]
    names = [['stand_neutral', 'stand_talk', 'sit_floor'], ['sit_sofa', 'lie_awake', 'lie_asleep']]
    for row, nm in zip(rows, names):
        row.sort(key=lambda c: c['x0'])
        assert len(row) == 3, (sheet, [len(r) for r in rows])
        for c, n in zip(row, nm):
            sl = (slice(c['y0'], c['y1']), slice(c['x0'], c['x1']))
            crop = rgba[sl].copy(); crop[..., 3] = np.where(lab[sl] == c['lab'], crop[..., 3], 0)
            Image.fromarray(crop).save(f'{out}/{n}.png'); meta[n] = dict(bbox=[c['x0'], c['y0'], c['x1'], c['y1']])
    # ---- strip sprites ----
    SA = np.where(np.arange(H)[:, None] >= strip_y, A, 0)
    comps, lab = components(SA, dil=int(W * 0.003))
    slots = [0.081, 0.222, 0.359, 0.484, 0.581, 0.674, 0.768, 0.851, 0.9375]   # fixed strip layout
    sn = ['eyes_open', 'eyes_half', 'eyes_closed', 'mouth_REST', 'mouth_A', 'mouth_E', 'mouth_O', 'mouth_U', 'mouth_MBP']
    groups = {i: [] for i in range(9)}
    for c in comps:
        cx = (c['x0'] + c['x1']) / 2 / W
        groups[int(np.argmin([abs(cx - s0) for s0 in slots]))].append(c)
    for i, n in enumerate(sn):
        g = groups[i]; assert g, (sheet, n)
        big = max(c['area'] for c in g); g = [c for c in g if c['area'] >= 0.15 * big]   # drop stray specks
        x0 = min(c['x0'] for c in g); x1 = max(c['x1'] for c in g); y0 = min(c['y0'] for c in g); y1 = max(c['y1'] for c in g)
        sl = (slice(y0, y1), slice(x0, x1)); keep = np.isin(lab[sl], [c['lab'] for c in g])
        crop = rgba[sl].copy(); crop[..., 3] = np.where(keep, crop[..., 3], 0)
        Image.fromarray(crop).save(f'{out}/{n}.png'); meta[n] = dict(bbox=[int(x0), int(y0), int(x1), int(y1)])
    json.dump(meta, open(f'{out}/parts.json', 'w'), indent=1)
    print(os.path.basename(sheet), 'ok')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3840)
