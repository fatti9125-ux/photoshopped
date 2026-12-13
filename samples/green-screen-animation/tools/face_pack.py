"""Extract a character's face pack (Eye Blink + Talking Mouths groups) from its layers PSD.

The Half Blink / Closed eye layers carry a brown smudge where the open eye was painted out; it is repainted as
smooth skin (only thick blobs: lash lines and the lid crease are thin and are kept).

usage: python3 face_pack.py layers.psd out_dir
out: eye_<state>_<L|R>.png, mouth_<n>.png, face.json  (positions in sprite coords)
"""
import sys, os, json
import numpy as np, cv2
from PIL import Image
from psd_tools import PSDImage

MOUTH = {'Rest - Original': 'REST', 'A - Open': 'A', 'E - Smile': 'E', 'O - Round': 'O', 'U - Pucker': 'U',
         'F V - Teeth on Lip': 'FV', 'L - Tongue Up': 'L', 'Soft - Slightly Open': 'SOFT'}
EYE = {'Open': 'open', 'Half Blink': 'half', 'Closed': 'closed'}


def clean_lid(rgba, ref):
    """repaint thick dark-but-not-ink blobs of an eye layer as skin. ref: the same eye's Open layer (skin around it)"""
    a = rgba.astype(np.float32); rgb = a[..., :3]
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    solid = a[..., 3] > 200
    # skin reference: pixels of the layer that look like skin (bright, warm), smoothed heavily
    skin = solid & (lum > np.percentile(lum[solid], 60))
    est = cv2.GaussianBlur(np.where(skin[..., None], rgb, 0), (0, 0), 9)
    w = cv2.GaussianBlur(skin.astype(np.float32), (0, 0), 9)[..., None]
    est = est / np.maximum(w, 1e-3)
    est_l = est @ np.array([0.299, 0.587, 0.114], np.float32)
    dark = solid & (lum < est_l - 14) & (rgb.max(-1) > 70)                 # darker than skin, but not ink
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    blob = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_OPEN, k) > 0  # thick only (no lash / crease lines)
    blob = cv2.dilate(blob.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    blob &= solid & (rgb.max(-1) > 60)
    if not blob.any(): return rgba, 0
    m = cv2.GaussianBlur(blob.astype(np.float32), (0, 0), 1.5)[..., None]
    out = a.copy(); out[..., :3] = rgb * (1 - m) + est * m
    return out.clip(0, 255).astype(np.uint8), int(blob.sum())


def main(psd, out):
    os.makedirs(out, exist_ok=True)
    g = {x.name: x for x in PSDImage.open(psd)}
    meta = dict(eyes={}, mouths={})
    eb = {x.name: {l.name: l for l in x} for x in g['Eye Blink']}
    opens = {}
    for gname, st in EYE.items():
        for lname, l in eb[gname].items():
            s = 'L' if lname.startswith('Left') else 'R'
            im = np.array(l.topil().convert('RGBA'))
            if st == 'open': opens[s] = im
            n = 0
            if st != 'open': im, n = clean_lid(im, opens.get(s))
            Image.fromarray(im).save(f'{out}/eye_{st}_{s}.png')
            meta['eyes'][f'{st}_{s}'] = [l.left, l.top]
            if n: print('cleaned', st, s, n, 'px')
    for l in g['Talking Mouths']:
        k = MOUTH.get(l.name, l.name)
        l.topil().convert('RGBA').save(f'{out}/mouth_{k}.png'); meta['mouths'][k] = [l.left, l.top]
    json.dump(meta, open(f'{out}/face.json', 'w'), indent=1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
