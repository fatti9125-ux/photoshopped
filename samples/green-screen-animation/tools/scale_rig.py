"""Transfer a verified rig.json from a lower-resolution parse to a full-resolution parse of the same sheet.

Coordinates go crop(low) -> sheet(low) -> sheet(full) -> crop(full) using both parts.json files, so the eye/mouth
boxes that were checked visually are reused exactly instead of being re-detected.
Usage: python3 scale_rig.py <low_parts_dir> <full_parts_dir>
"""
import sys, json

low, full = sys.argv[1], sys.argv[2]
L = json.load(open(f'{low}/parts.json')); F = json.load(open(f'{full}/parts.json'))
k = F['work_size'][0] / L['work_size'][0]
rig = json.load(open(f'{low}/rig.json'))
out = {'lip_colour': rig['lip_colour'], 'scale_from_low': k}
for p, r in rig.items():
    if not isinstance(r, dict) or 'eyeL' not in r: continue
    lx, ly = L[p]['bbox'][:2]; fx, fy = F[p]['bbox'][:2]
    X = lambda x: (x + lx) * k - fx
    Y = lambda y: (y + ly) * k - fy
    def box(b):
        nb = dict(b); nb['x0'], nb['x1'], nb['y0'], nb['y1'] = X(b['x0']), X(b['x1']), Y(b['y0']), Y(b['y1'])
        if 'orig_c' in b: nb['orig_c'] = [X(b['orig_c'][0]), Y(b['orig_c'][1])]
        return nb
    out[p] = dict(eyeL=box(r['eyeL']), eyeR=box(r['eyeR']), mouth=box(r['mouth']), skin=r['skin'],
                  size=[F[p]['bbox'][2] - F[p]['bbox'][0], F[p]['bbox'][3] - F[p]['bbox'][1]])
json.dump(out, open(f'{full}/rig.json', 'w'), indent=1)
print(full.rstrip('/').split('/')[-1], 'rig scaled x%.3f' % k)
