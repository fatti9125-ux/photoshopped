"""Replace the open palm of a sheet's talking pose (stand_talk) with a hand sprite from the hand sheet.
The palm = skin pixels of the raised arm beyond the bangle; the sprite is skin-matched to the character, given a
dark outline like the sheet art, scaled to the palm's height and attached at the wrist (bangle edge).
Usage: python3 swap_hand.py <src_parts> <dst_parts> <hand.png>"""
import sys, os, shutil, glob
import numpy as np
from PIL import Image
from scipy import ndimage
src, dst, hand = sys.argv[1:4]
if os.path.abspath(src) != os.path.abspath(dst):
    os.makedirs(dst, exist_ok=True)
    for f in glob.glob(f'{src}/*'): shutil.copy(f, dst)
im = np.array(Image.open(f'{src}/stand_talk.png').convert('RGBA')).astype(np.float32)
H, W = im.shape[:2]; rgb = im[..., :3]; op = im[..., 3] > 200
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
# bangle on the raised arm: the left-most strongly pink/red blob in the upper half
pink = op & (r > 170) & (g < 110) & (b > 60) & (r - g > 90)
pink[int(H * 0.5):] = False; pink[:, int(W * 0.5):] = False
lab, n = ndimage.label(ndimage.binary_closing(pink, iterations=2))
objs = ndimage.find_objects(lab); bg_ = min(range(n), key=lambda i: objs[i][1].start)
by0, by1 = objs[bg_][0].start, objs[bg_][0].stop; bx0 = objs[bg_][1].start
# palm: opaque pixels left of the bangle, in a band around it
yy, xx = np.mgrid[0:H, 0:W]
band = (xx < bx0 + 1) & (yy > by0 - (by1 - by0) * 2.2) & (yy < by1 + (by1 - by0) * 2.2)
palm = band & (im[..., 3] > 10)
lab2, n2 = ndimage.label(palm); sz = ndimage.sum(palm, lab2, range(1, n2 + 1)); palm = lab2 == (np.argmax(sz) + 1)
ys, xs = np.where(palm); ph = ys.max() - ys.min() + 1
skin = np.median(rgb[palm & op & (r > 150)], axis=0)
# erase the palm
out = im.copy(); out[..., 3] = np.where(ndimage.binary_dilation(palm, iterations=1), 0, out[..., 3])
# sprite: skin match + outline, scaled to the palm height
h = np.array(Image.open(hand).convert('RGBA')).astype(np.float32)
ha = h[..., 3] > 128; hs = ha & (h[..., :3].mean(-1) > 170)
h[..., :3] = np.clip(h[..., :3] * ((skin + 5) / (np.median(h[..., :3][hs], axis=0) + 5)), 0, 255)
k = ph * 1.08 / h.shape[0]
hi = Image.fromarray(h.clip(0, 255).astype(np.uint8), 'RGBA').resize((int(h.shape[1] * k), int(h.shape[0] * k)), Image.LANCZOS)
h = np.array(hi).astype(np.float32)
ol = ndimage.binary_dilation(h[..., 3] > 100, iterations=2)
line = np.zeros_like(h); line[..., :3] = (45, 25, 15); line[..., 3] = ndimage.gaussian_filter(ol.astype(np.float32), 0.6) * 255
a1 = h[..., 3:4] / 255; comp = line.copy(); comp[..., :3] = h[..., :3] * a1 + line[..., :3] * (1 - a1); comp[..., 3] = np.maximum(line[..., 3], h[..., 3])
# attach: sprite's right (wrist) edge tucked under the bangle, centred on the bangle row
cy = (by0 + by1) / 2; L = int(bx0 + 4 - comp.shape[1]); T = int(cy - comp.shape[0] * 0.42)
pad = max(0, -L); L += pad
if pad: out = np.pad(out, ((0, 0), (pad, 0), (0, 0)))
sub = out[T:T + comp.shape[0], L:L + comp.shape[1]]; ca = comp[..., 3:4] / 255
sub[..., :3] = comp[..., :3] * ca + sub[..., :3] * (1 - ca); sub[..., 3] = np.maximum(sub[..., 3], comp[..., 3])
# re-draw the bangle on top so the join hides under it
bang = ndimage.binary_dilation(lab == bg_ + 1, iterations=2); bang = np.pad(bang, ((0, 0), (pad, 0))) if pad else bang
out[bang] = np.pad(im, ((0, 0), (pad, 0), (0, 0)))[bang] if pad else im[bang]
Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA').save(f'{dst}/stand_talk.png')
print('hand swapped: palm h', ph, 'bangle x', bx0, 'pad', pad)
