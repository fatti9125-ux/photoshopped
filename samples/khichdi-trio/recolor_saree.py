"""Make a second character from a sheet cut-out by recolouring only the saree (green hues -> a target hue).
Skin, blouse (blue), bangles (pink/red), hair, gold and the outline keep their colours; shading is kept by
moving hue only and scaling saturation. Usage: python3 recolor_saree.py <src_parts> <dst_parts> <target_hue_deg> [sat_mul]"""
import sys, os, shutil, glob
import numpy as np
from PIL import Image
src, dst, hue = sys.argv[1], sys.argv[2], float(sys.argv[3]) / 360; smul = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
os.makedirs(dst, exist_ok=True)
for f in glob.glob(f'{src}/*'):
    name = os.path.basename(f)
    if not name.endswith('.png') or name.startswith(('eyes_', 'mouth_')): shutil.copy(f, f'{dst}/{name}'); continue
    im = Image.open(f).convert('RGBA'); a = np.array(im)
    hsv = np.array(im.convert('RGB').convert('HSV')).astype(np.float32) / 255
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    green = (h > 0.19) & (h < 0.48) & (s > 0.22) & (v > 0.12)
    w = np.clip((s - 0.22) / 0.12, 0, 1) * green                      # soft edge on low-saturation pixels
    h2 = np.where(green, hue, h); s2 = np.clip(s * np.where(green, smul, 1), 0, 1)
    v2 = np.where(green, np.clip(v * 0.95, 0, 1), v)
    rgb2 = np.array(Image.fromarray((np.dstack([h2, s2, v2]) * 255).astype(np.uint8), 'HSV').convert('RGB')).astype(np.float32)
    out = a.astype(np.float32); out[..., :3] = rgb2 * w[..., None] + out[..., :3] * (1 - w[..., None])
    Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA').save(f'{dst}/{name}')
print('recoloured', dst)
