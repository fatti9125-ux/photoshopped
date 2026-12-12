"""Prepare a puppet character from an arm kit (arm_kit.py output) for the rig.

All kit layers share one canvas, so they are cropped with ONE box (union of the layers plus room for the arm to
swing), super-resolved (Real-ESRGAN anime, stored at OUT_SCALE x) and the face rig is built on the body layer.
The cap layer is the body itself under a mask, so it reuses the body's SR pixels (no seam between them).

Output per slot: <slot>.png (body), kit_<slot>_down.png, kit_<slot>_up.png, kit_<slot>_cap.png, kit_<slot>.json
(elbow in output pixels, swings / lift). Slots not given reuse the first kit (all four rig slots must exist).

Usage: python3 prep_kit_char.py <model.pth> <out_dir> sit_floor=<kit_prefix> [stand_neutral=<kit_prefix> ...]
"""
import sys, os, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
import find_face as ff
import prep_ref_char as prc

NO_SR = os.environ.get('NO_SR') == '1'        # native resolution (enough when shots stay at <= ~1:1 on the art)
OUT_SCALE = 1.0 if NO_SR else prc.OUT_SCALE
SLOTS = prc.SLOTS


def sr_piece(net, im):
    """SR only the opaque part of a mostly-empty layer, pasted back on a full-size canvas"""
    bb = im.getchannel('A').point(lambda v: 255 if v > 4 else 0).getbbox()
    W, H = int(round(im.width * OUT_SCALE)), int(round(im.height * OUT_SCALE))
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if bb is None: return out
    m = 16; x0, y0, x1, y1 = max(0, bb[0] - m), max(0, bb[1] - m), min(im.width, bb[2] + m), min(im.height, bb[3] + m)
    up = im.crop((x0, y0, x1, y1)) if NO_SR else prc.sr_rgba(net, im.crop((x0, y0, x1, y1)))
    out.paste(up.resize((int(round((x1 - x0) * OUT_SCALE)), int(round((y1 - y0) * OUT_SCALE))), Image.LANCZOS),
              (int(round(x0 * OUT_SCALE)), int(round(y0 * OUT_SCALE))))
    return out


def prep_kit(net, prefix):
    L = {k: Image.open(f'{prefix}_{k}.png').convert('RGBA') for k in ('body', 'down', 'up', 'cap')}
    meta = json.load(open(f'{prefix}_arm.json'))
    # one crop box for every layer, with room for the swinging piece
    union = None
    for k in ('body', 'down', 'up'):
        bb = L[k].getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
        union = bb if union is None else (min(union[0], bb[0]), min(union[1], bb[1]), max(union[2], bb[2]), max(union[3], bb[3]))
    pad = 90
    box = (union[0] - pad, union[1] - pad, union[2] + pad, union[3] + pad)
    C = {k: v.crop(box) for k, v in L.items()}                 # PIL pads out-of-range with transparent
    body = C['body'].copy() if NO_SR else prc.sr_rgba(net, C['body'])
    same = np.array_equal(np.asarray(C['down']), np.asarray(C['up']))
    down = sr_piece(net, C['down']); up = down if same else sr_piece(net, C['up'])
    # cap = body pixels under a mask: take the SR body and the cap/body alpha ratio
    ba = np.asarray(C['body'].getchannel('A'), np.float32); ca = np.asarray(C['cap'].getchannel('A'), np.float32)
    ratio = Image.fromarray((np.clip(ca / np.maximum(ba, 1), 0, 1) * 255).astype(np.uint8)).resize(body.size, Image.BILINEAR)
    cap = body.copy(); cap.putalpha(Image.fromarray((np.asarray(body.getchannel('A'), np.float32) * np.asarray(ratio, np.float32) / 255).astype(np.uint8)))
    kx = body.width / C['body'].width; ky = body.height / C['body'].height
    ex, ey = meta['elbow']
    km = dict(meta, elbow=[(ex - box[0]) * kx, (ey - box[1]) * ky])
    return body, down, up, cap, km


def main():
    model, out = sys.argv[1], sys.argv[2]
    args = dict(a.split('=', 1) for a in sys.argv[3:])
    first = next(iter(args.values()))
    for s in SLOTS: args.setdefault(s, first)
    os.makedirs(out, exist_ok=True)
    if NO_SR: net = None
    else:
        import sr_sheet, torch
        torch.set_num_threads(int(os.environ.get('SR_THREADS', '4')))
        net = sr_sheet.load(model)
    done = {}
    parts = {'work_size': [7680, 4320]}; rig = {}
    for slot in SLOTS:
        pre = args[slot]
        if pre not in done: done[pre] = prep_kit(net, pre)
        body, down, up, cap, km = done[pre]
        body.save(f'{out}/{slot}.png', compress_level=3)
        down.save(f'{out}/kit_{slot}_down.png', compress_level=3)
        if up is not down: up.save(f'{out}/kit_{slot}_up.png', compress_level=3)
        else: km['up_is_down'] = True
        cap.save(f'{out}/kit_{slot}_cap.png', compress_level=3)
        json.dump(km, open(f'{out}/kit_{slot}.json', 'w'), indent=1, default=float)
        parts[slot] = {'bbox': [0, 0, body.width, body.height]}
        arr = np.array(body).astype(np.float32)
        eyes, skin = ff.find_eyes(arr, 0.22 if slot.startswith('stand') else 0.25)
        mouth, lipc = prc.find_lips(arr, eyes)
        my0, my1 = int(mouth['y0']), int(mouth['y1'])
        mb = arr[int(my0 + 0.3 * (my1 - my0)):my1 + 4, int(mouth['x0']):int(mouth['x1'])]   # below the moustache line
        open_art = bool(((mb[..., :3].max(-1) < 90) | (mb[..., :3].min(-1) > 225)).mean() > 0.06)   # mouth drawn open
        rig[slot] = dict(eyeL=eyes[0], eyeR=eyes[1], mouth=mouth, skin=[float(v) for v in skin], size=[body.width, body.height],
                         lip=[float(v) for v in lipc], open_mouth_art=open_art)
        print(slot, 'eyes', [(int(e['x0']), int(e['y0'])) for e in eyes], 'mouth', mouth.get('how'), 'open-art' if open_art else '')
    lipc = np.median(np.array([r['lip'] for r in rig.values()]), axis=0)
    mw = np.median([r['mouth']['x1'] - r['mouth']['x0'] for r in rig.values()])
    prc.draw_mouths(mw, lipc, out, rig[SLOTS[0]]['mouth'].get('how') == 'lips')
    for e in ('open', 'half', 'closed'): Image.new('RGBA', (8, 4), (0, 0, 0, 0)).save(f'{out}/eyes_{e}.png')
    rig['lip_colour'] = [float(v) for v in lipc]; rig['scale_from_low'] = OUT_SCALE * 1.0; rig['style'] = 'ref'
    json.dump(parts, open(f'{out}/parts.json', 'w'), indent=1); json.dump(rig, open(f'{out}/rig.json', 'w'), indent=1, default=float)
    print(os.path.basename(out), 'ready')


if __name__ == '__main__':
    main()
