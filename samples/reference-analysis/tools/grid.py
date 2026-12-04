"""full-res frames with a 10% grid, for normalized measurements.
usage: python3 grid.py <clip.mp4> <out.jpg> t1 t2 t3 ...   (clip-local seconds; up to 6 per sheet, 2 columns)"""
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw
clip, out, ts = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]]
ims = []
for t in ts:
    raw = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', f'{t:.3f}', '-i', clip, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    im = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(360, 640, 3)).resize((960, 540)); d = ImageDraw.Draw(im)
    for k in range(1, 10):
        x = 96 * k; y = 54 * k
        d.line([(x, 0), (x, 540)], fill=(255, 255, 0), width=1); d.line([(0, y), (960, y)], fill=(255, 255, 0), width=1)
        d.text((x + 2, 2), f'.{k}', fill=(255, 0, 0)); d.text((2, y + 2), f'.{k}', fill=(255, 0, 0))
    d.text((8, 520), f't={t:.3f}', fill=(255, 0, 0)); ims.append(im)
cols = 2 if len(ims) > 1 else 1; rows = (len(ims) + cols - 1) // cols
sh = Image.new('RGB', (960 * cols, 540 * rows), 'black')
for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 960, (i // cols) * 540))
sh.save(out, quality=85)
