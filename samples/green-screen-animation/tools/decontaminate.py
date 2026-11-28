"""Remove green-screen spill from cut-out edges.

Every semi-transparent / edge pixel (within BAND px of the background) takes its RGB from the nearest fully
opaque pixel at least INSET px inside the silhouette. Alpha is untouched (soft edges stay soft), interior colours
are untouched (green sarees stay green); only the keyed rim, which carried the backdrop green, is replaced.
Usage: python3 decontaminate.py <parts_dir> [<parts_dir> ...]
"""
import sys, glob, os
import numpy as np
from PIL import Image
from scipy import ndimage

BAND, INSET = 8, 9

def clean(path):
    im = np.array(Image.open(path).convert('RGBA')).astype(np.int16)
    a = im[..., 3]
    if (a < 250).sum() == 0: return False
    edge_dist = ndimage.distance_transform_edt(a >= 128)
    band = (edge_dist <= BAND) & (a > 0)
    inner = edge_dist > INSET
    if not inner.any(): return False
    _, (iy, ix) = ndimage.distance_transform_edt(~inner, return_indices=True)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    ref = im[iy, ix, :3]
    ref_green = ref[..., 1] > np.maximum(ref[..., 0], ref[..., 2]) + 12      # the real colour here is green (saree)
    spill = band & (g > np.maximum(r, b) + 4) & ~ref_green
    out = im.copy()
    # replace hue but keep the pixel's own brightness (anti-aliased outline shading stays)
    lum = (r + g + b) / 3.0; rl = ref.sum(-1) / 3.0 + 1e-3
    rep = np.clip(ref * (lum / rl)[..., None], 0, 255)
    out[..., :3] = np.where(spill[..., None], rep, im[..., :3])
    # on green references (saree rims) only pull extreme key-green back toward the reference hue
    hard = band & ref_green & (g > np.maximum(r, b) + 60) & (a < 250)
    out[..., :3] = np.where(hard[..., None], ref, out[..., :3])
    Image.fromarray(out.astype(np.uint8), 'RGBA').save(path)
    return True

if __name__ == '__main__':
    for d in sys.argv[1:]:
        n = 0
        for p in sorted(glob.glob(os.path.join(d, '*.png'))):
            n += clean(p)
        print(os.path.basename(d.rstrip('/')), 'cleaned', n)
