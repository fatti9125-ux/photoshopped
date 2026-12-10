"""Convert a painted character cut-out into the flat 2D vector look of the reference cartoons.

Pipeline:
  1. edge-preserving flatten (mean-shift style: repeated bilateral smoothing) removes airbrush gradients
  2. colour quantisation per character (k-means in Lab) -> a small flat palette like hand-made vector art
  3. vtracer (github.com/visioncortex/vtracer) traces the flat image into colour-filled vector shapes
  4. render the SVG at the requested resolution (resvg) -> razor-sharp at any zoom
  5. thin, even dark outline around the silhouette and between strong colour regions
  6. soft cheek blush and nose highlight kept from the original (the only shading the reference uses)
Usage: python3 flat_vector.py <in.png> <out.png> [scale=1.0] [colors=28]
"""
import sys, io
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

def bilateral(rgb, alpha, iters=6, sigma_s=3, sigma_r=22.0):
    """cheap edge-preserving flatten: guided box smoothing restricted to similar colours"""
    x = rgb.astype(np.float32)
    for _ in range(iters):
        blur = ndimage.uniform_filter(x, size=(2 * sigma_s + 1, 2 * sigma_s + 1, 1))
        diff = np.sqrt(((blur - x) ** 2).sum(-1, keepdims=True))
        w = np.exp(-(diff / sigma_r) ** 2)
        x = x * (1 - w) + blur * w
    return x

def kmeans_palette(rgb, mask, k, seed=0):
    from skimage.color import rgb2lab, lab2rgb
    pts = rgb[mask].reshape(-1, 3) / 255.0
    lab = rgb2lab(pts[None])[0]
    rng = np.random.default_rng(seed)
    sample = lab[rng.choice(len(lab), min(len(lab), 60000), replace=False)]
    C = sample[rng.choice(len(sample), k, replace=False)]
    for _ in range(18):
        d = ((sample[:, None, :] - C[None]) ** 2).sum(-1); lbl = d.argmin(1)
        for j in range(k):
            m = lbl == j
            if m.any(): C[j] = sample[m].mean(0)
    # assign all pixels
    out = np.zeros_like(lab); step = 400000
    for i in range(0, len(lab), step):
        d = ((lab[i:i + step, None, :] - C[None]) ** 2).sum(-1); out[i:i + step] = C[d.argmin(1)]
    res = rgb.copy().astype(np.float32); res[mask] = np.clip(lab2rgb(out[None])[0] * 255, 0, 255)
    return res

def flat_vector(img, scale=1.0, colors=28, outline=(38, 24, 20), skin=None):
    import vtracer, resvg_py
    a = np.array(img.convert('RGBA')); rgb = a[..., :3]; al = a[..., 3]; mask = al > 128
    H, W = al.shape
    flat = bilateral(rgb, al)
    # keep very dark line art crisp (outlines, hair strands, eyes) from the original
    dark = rgb.max(-1) < 70
    flat[dark] = rgb[dark]
    q = kmeans_palette(flat.clip(0, 255), mask & ~dark, colors)
    q[dark] = rgb[dark]
    q = ndimage.median_filter(q.astype(np.uint8), size=(3, 3, 1))
    rgba = np.dstack([q, np.where(mask, 255, 0).astype(np.uint8)])
    buf = io.BytesIO(); Image.fromarray(rgba, 'RGBA').save(buf, 'PNG')
    cfg = vtracer.Config(mode='spline', hierarchical='stacked', clustering='color-cluster', color_precision=7, layer_difference=10,
                         filter_speckle=6, corner_threshold=55, length_threshold=4.0, max_iterations=10, splice_threshold=45, path_precision=4)
    svg = cfg.convert_bytes(buf.getvalue())
    OW, OH = int(round(W * scale)), int(round(H * scale))
    svg = svg.replace(f'width="{W}" height="{H}"', f'width="{OW}" height="{OH}" viewBox="0 0 {W} {H}"', 1)
    png = bytes(resvg_py.svg_to_bytes(svg_string=svg))
    out = Image.open(io.BytesIO(png)).convert('RGBA').resize((OW, OH), Image.LANCZOS) if Image.open(io.BytesIO(png)).size != (OW, OH) else Image.open(io.BytesIO(png)).convert('RGBA')
    # silhouette: crisp traced vector alpha, clipped to the original silhouette (removes stray specks)
    A0 = np.array(Image.fromarray(al).resize((OW, OH), Image.LANCZOS))
    o = np.array(out)
    keep = ndimage.binary_dilation(A0 > 40, iterations=max(1, int(round(scale))))
    o[..., 3] = np.where(keep, o[..., 3], 0)
    A = Image.fromarray(o[..., 3])
    # thin even outline around the silhouette
    m = np.array(A) > 128
    ring = ndimage.binary_dilation(m, iterations=max(1, int(round(2 * scale)))) & ~ndimage.binary_erosion(m, iterations=max(1, int(round(1.5 * scale))))
    ring &= np.array(A) > 20
    o[ring, :3] = outline
    # skin keeps the reference's soft gradient shading (heavily smoothed original, no banding)
    if skin is not None:
        orig = np.array(img.convert('RGB').resize((OW, OH), Image.LANCZOS)).astype(np.float32)
        sk = (np.sqrt(((orig - np.array(skin, np.float32)) ** 2).sum(-1)) < 75) & (orig.max(-1) > 90)
        sk &= (np.sqrt(((o[..., :3].astype(np.float32) - np.array(skin, np.float32)) ** 2).sum(-1)) < 80)   # traced skin too: never over a vector line
        sk = ndimage.binary_opening(sk, iterations=2) & (np.array(A) > 200)
        sk = ndimage.binary_erosion(sk, iterations=max(1, int(round(1.5 * scale))))
        sm = np.stack([ndimage.gaussian_filter(np.where(sk, orig[..., c], 0), 3 * scale) for c in range(3)], -1)
        wt = ndimage.gaussian_filter(sk.astype(np.float32), 3 * scale)[..., None]
        smooth = sm / np.maximum(wt, 1e-3)
        fe = ndimage.gaussian_filter(sk.astype(np.float32), 1.0 * scale)[..., None]
        o[..., :3] = (o[..., :3] * (1 - fe) + smooth * fe).clip(0, 255).astype(np.uint8)
        return Image.fromarray(o, 'RGBA')
    # blush + nose highlight: keep the original's soft reddish shading lightly on the skin
    orig = np.array(img.convert('RGB').resize((OW, OH), Image.LANCZOS)).astype(np.float32)
    redness = np.clip((orig[..., 0] - orig[..., 2]) - (o[..., 0].astype(np.float32) - o[..., 2]), 0, 60) / 60
    blush = ndimage.gaussian_filter(redness, 6 * scale) * 0.35
    o[..., 1] = np.clip(o[..., 1] - blush * 40, 0, 255); o[..., 2] = np.clip(o[..., 2] - blush * 30, 0, 255)
    return Image.fromarray(o, 'RGBA')

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    sc = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0; k = int(sys.argv[4]) if len(sys.argv) > 4 else 28
    skin = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else None
    flat_vector(Image.open(src), sc, k, skin=skin).save(dst)
    print('ok', dst)
