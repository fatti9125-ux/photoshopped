"""Build a full-resolution flat-vector character set from SR parts: every pose + mouth sprite traced to vector and
rendered at SCALE x, plus parts.json / rig.json scaled to match (all rig geometry stays valid).
Usage: python3 make_flat_parts.py <partsSR/CID> <out/CID> [scale=2.0]
"""
import sys, os, json, shutil
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from flat_vector import flat_vector

src, dst = sys.argv[1], sys.argv[2]; sc = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
os.makedirs(dst, exist_ok=True)
rig = json.load(open(f'{src}/rig.json')); parts = json.load(open(f'{src}/parts.json'))
POSES = ['stand_neutral', 'stand_talk', 'sit_floor', 'sit_sofa']
for p in POSES:
    flat_vector(Image.open(f'{src}/{p}.png'), sc, 30, skin=rig[p]['skin']).save(f'{dst}/{p}.png', compress_level=3)
for m in ['REST', 'A', 'E', 'O', 'U', 'MBP']:
    flat_vector(Image.open(f'{src}/mouth_{m}.png'), sc, 16).save(f'{dst}/mouth_{m}.png')
for e in ['open', 'half', 'closed']:                       # kept for API compatibility (lids are built from the pose)
    im = Image.open(f'{src}/eyes_{e}.png'); im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS).save(f'{dst}/eyes_{e}.png')
def S(v): return v * sc
np_ = {'work_size': [S(parts['work_size'][0]), S(parts['work_size'][1])]}
for k, v in parts.items():
    if isinstance(v, dict) and 'bbox' in v: np_[k] = {'bbox': [S(x) for x in v['bbox']]}
json.dump(np_, open(f'{dst}/parts.json', 'w'), indent=1)
def box(b):
    nb = dict(b)
    for k in ('x0', 'x1', 'y0', 'y1'): nb[k] = S(b[k])
    if 'orig_c' in b: nb['orig_c'] = [S(b['orig_c'][0]), S(b['orig_c'][1])]
    return nb
nr = {'lip_colour': rig['lip_colour'], 'scale_from_low': rig.get('scale_from_low', 1.0) * sc}
for p in POSES:
    r = rig[p]; nr[p] = dict(eyeL=box(r['eyeL']), eyeR=box(r['eyeR']), mouth=box(r['mouth']), skin=r['skin'], size=[S(r['size'][0]), S(r['size'][1])])
json.dump(nr, open(f'{dst}/rig.json', 'w'), indent=1)
print(os.path.basename(dst), 'flat parts x%.1f' % sc)
