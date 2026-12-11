"""Prepare a reference-style character (single transparent pose PNGs) for the rig.

  * super-resolution: Real-ESRGAN anime x4 on colour (edge colours extended into the transparent area first, so the
    backdrop never bleeds in) and on the alpha channel, then stored at OUT_SCALE x (default 2x) -> close-ups stay crisp
  * poses mapped to the rig slots: stand_neutral, stand_talk, sit_floor, sit_sofa
  * face rig: eyes from the sclera detector, lips from the red-lip blob (moustache fallback for men), skin colour
  * six mouth sprites drawn in the reference style (flat vector shapes in the character's own lip colour)

Usage: python3 prep_ref_char.py <model.pth> <out_dir> stand_neutral=<png> [stand_talk=<png>] [sit_floor=<png>] [sit_sofa=<png>]
"""
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__))
import find_face as ff

OUT_SCALE = float(os.environ.get('OUT_SCALE', '2.0'))
SLOTS = ['stand_neutral', 'stand_talk', 'sit_floor', 'sit_sofa']

def sr_rgba(net, im):
    import sr_sheet, torch
    a = np.array(im.convert('RGBA')); rgb = a[..., :3].astype(np.float32); al = a[..., 3]
    solid = al > 200
    _, (iy, ix) = ndimage.distance_transform_edt(~solid, return_indices=True)
    ext = rgb[iy, ix]                                                     # extend edge colours outward
    ext = np.where(solid[..., None], rgb, ext)
    up = sr_sheet.upscale(net, Image.fromarray(ext.clip(0, 255).astype(np.uint8)))
    aup = sr_sheet.upscale(net, Image.fromarray(np.dstack([al, al, al]))).convert('L')
    W, H = int(round(im.width * OUT_SCALE)), int(round(im.height * OUT_SCALE))
    up = up.resize((W, H), Image.LANCZOS); aup = aup.resize((W, H), Image.LANCZOS)
    out = up.convert('RGBA'); out.putalpha(aup)
    return out

def crop_to_content(im, pad=12):
    bb = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    x0, y0, x1, y1 = bb
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))

def find_lips(im_arr, eyes):
    L, R = eyes
    lc = ((L['x0'] + L['x1']) / 2, (L['y0'] + L['y1']) / 2); rc = ((R['x0'] + R['x1']) / 2, (R['y0'] + R['y1']) / 2)
    dist = rc[0] - lc[0]; ey = (lc[1] + rc[1]) / 2; cx = (lc[0] + rc[0]) / 2
    x0, x1 = int(cx - dist * 0.75), int(cx + dist * 0.75); y0, y1 = int(ey + dist * 0.55), int(ey + dist * 1.45)
    reg = im_arr[y0:y1, x0:x1]; r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
    red = (reg[..., 3] > 200) & (r > 110) & (r - g > 105) & (g < 95) & (r - b > 80)
    lab, n = ndimage.label(ndimage.binary_closing(red, iterations=2))
    if n:
        sizes = ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1)); k = int(np.argmax(sizes)) + 1
        if sizes[k - 1] > dist * dist * 0.02:
            sl = ndimage.find_objects(lab)[k - 1]
            col = np.median(reg[..., :3][lab == k], axis=0)
            return dict(x0=x0 + sl[1].start, y0=y0 + sl[0].start, x1=x0 + sl[1].stop, y1=y0 + sl[0].stop, how='lips'), col
    m = ff.find_mouth(im_arr, eyes, np.array([150, 70, 60.0]))         # moustache / geometry fallback
    return m, np.array([150, 80, 70.0])

def draw_mouths(lip_w, lip_col, out_dir, female=True):
    """six mouth shapes, reference style: flat lips, dark interior, white teeth, tongue; lips span 83% of the canvas"""
    S = 4; W = int(lip_w / 0.83); H = int(W * 0.8)
    lip = tuple(int(v) for v in lip_col); dark_lip = tuple(int(v * 0.62) for v in lip_col)
    inner = (70, 18, 22); teeth = (250, 248, 244); tongue = (214, 86, 92); line = (60, 22, 20)
    cx, cy = W * S / 2, H * S / 2; w = lip_w * S / 2
    shapes = {}
    def canvas(): return Image.new('RGBA', (W * S, H * S), (0, 0, 0, 0))
    def closed(d, smile=0.0, press=False):
        top = [(cx - w, cy), (cx - w * 0.5, cy - w * 0.22), (cx - w * 0.12, cy - w * 0.26), (cx, cy - w * 0.18),
               (cx + w * 0.12, cy - w * 0.26), (cx + w * 0.5, cy - w * 0.22), (cx + w, cy)]
        mid = [(cx + w, cy), (cx, cy + w * (0.06 + smile))][::-1] + [(cx - w, cy)]
        bot_h = w * (0.18 if press else 0.30)
        d.polygon(top + [(cx, cy + w * (0.03 + smile))], fill=lip + (255,))
        d.chord([cx - w * 0.92, cy - bot_h + w * smile, cx + w * 0.92, cy + bot_h + w * smile], 0, 180, fill=dark_lip + (255,) if female else lip + (255,))
        d.line([(cx - w, cy), (cx - w * 0.4, cy + w * (0.04 + smile)), (cx, cy + w * (0.06 + smile)), (cx + w * 0.4, cy + w * (0.04 + smile)), (cx + w, cy)],
               fill=line + (255,), width=int(S * max(2, lip_w * 0.035)), joint='curve')
    def opened(d, ow, oh, show_teeth=True, show_tongue=True):
        box = [cx - w * ow, cy - w * oh * 0.45, cx + w * ow, cy + w * oh]
        d.ellipse([box[0] - w * 0.1, box[1] - w * 0.16, box[2] + w * 0.1, box[3] + w * 0.16], fill=lip + (255,))
        d.ellipse(box, fill=inner + (255,))
        if show_teeth: d.chord([box[0] + w * 0.05, box[1], box[2] - w * 0.05, box[1] + (box[3] - box[1]) * 0.55], 180, 360, fill=teeth + (255,))
        if show_tongue: d.chord([cx - w * ow * 0.6, cy + w * oh * 0.25, cx + w * ow * 0.6, box[3] + w * oh * 0.4], 180, 360, fill=tongue + (255,))
        d.ellipse(box, outline=line + (255,), width=int(S * max(2, lip_w * 0.03)))
    im = canvas(); closed(ImageDraw.Draw(im)); shapes['REST'] = im
    im = canvas(); closed(ImageDraw.Draw(im), press=True); shapes['MBP'] = im
    im = canvas(); opened(ImageDraw.Draw(im), 0.80, 0.55); shapes['A'] = im
    im = canvas(); opened(ImageDraw.Draw(im), 0.85, 0.30, True, False); shapes['E'] = im
    im = canvas(); opened(ImageDraw.Draw(im), 0.42, 0.55, False, True); shapes['O'] = im
    im = canvas(); opened(ImageDraw.Draw(im), 0.28, 0.30, False, False); shapes['U'] = im
    for k, im in shapes.items():
        im.filter(ImageFilter.GaussianBlur(S * 0.4)).resize((W, H), Image.LANCZOS).save(f'{out_dir}/mouth_{k}.png')

def rerig(out):
    """re-detect face boxes + redraw mouths for an already prepared folder (no SR)"""
    parts = json.load(open(f'{out}/parts.json')); rig = {}
    for slot in SLOTS:
        im = Image.open(f'{out}/{slot}.png'); arr = np.array(im).astype(np.float32)
        eyes, skin = ff.find_eyes(arr, 0.22 if slot.startswith('stand') else 0.25)
        mouth, lipc = find_lips(arr, eyes)
        mb = arr[int(mouth['y0']):int(mouth['y1']), int(mouth['x0']):int(mouth['x1'])]
        inside = (mb[..., :3].max(-1) < 90) | (mb[..., :3].min(-1) > 225)      # dark mouth interior or teeth = drawn open
        open_art = bool(inside.mean() > 0.06)
        rig[slot] = dict(eyeL=eyes[0], eyeR=eyes[1], mouth=mouth, skin=[float(v) for v in skin], size=[im.width, im.height], lip=[float(v) for v in lipc], open_mouth_art=open_art)
        print(slot, 'open-mouth art' if open_art else 'closed lips', 'mouth', mouth.get('how'), int(mouth['x1'] - mouth['x0']), 'x', int(mouth['y1'] - mouth['y0']))
    lipc = np.median(np.array([r['lip'] for r in rig.values()]), axis=0)
    mw = np.median([r['mouth']['x1'] - r['mouth']['x0'] for r in rig.values()])
    draw_mouths(mw, lipc, out, rig['stand_neutral']['mouth'].get('how') == 'lips')
    rig['lip_colour'] = [float(v) for v in lipc]; rig['scale_from_low'] = OUT_SCALE * 1.0; rig['style'] = 'ref'
    json.dump(rig, open(f'{out}/rig.json', 'w'), indent=1, default=float)

def main():
    model, out = sys.argv[1], sys.argv[2]
    args = dict(a.split('=', 1) for a in sys.argv[3:])
    args.setdefault('stand_talk', args['stand_neutral']); args.setdefault('sit_floor', args.get('sit_sofa', args['stand_neutral']))
    args.setdefault('sit_sofa', args['sit_floor'])
    os.makedirs(out, exist_ok=True)
    import sr_sheet, torch
    torch.set_num_threads(int(os.environ.get('SR_THREADS', '4')))
    net = sr_sheet.load(model); done = {}
    parts = {'work_size': [0, 0]}; rig = {}
    for slot in SLOTS:
        src = args[slot]
        if src not in done:
            done[src] = crop_to_content(sr_rgba(net, crop_to_content(Image.open(src))))
        im = done[src]; im.save(f'{out}/{slot}.png', compress_level=3)
        parts[slot] = {'bbox': [0, 0, im.width, im.height]}
        arr = np.array(im).astype(np.float32)
        eyes, skin = ff.find_eyes(arr, 0.22 if slot.startswith('stand') else 0.25)
        mouth, lipc = find_lips(arr, eyes)
        rig[slot] = dict(eyeL=eyes[0], eyeR=eyes[1], mouth=mouth, skin=[float(v) for v in skin], size=[im.width, im.height], lip=[float(v) for v in lipc])
        print(slot, 'eyes', [(int(e['x0']), int(e['y0'])) for e in eyes], 'mouth', mouth.get('how'))
    lips = [r['lip'] for r in rig.values()]; lipc = np.median(np.array(lips), axis=0)
    mw = np.median([r['mouth']['x1'] - r['mouth']['x0'] for r in rig.values()])
    female = rig['stand_neutral']['mouth'].get('how') == 'lips'
    draw_mouths(mw, lipc, out, female)
    for e in ('open', 'half', 'closed'): Image.new('RGBA', (8, 4), (0, 0, 0, 0)).save(f'{out}/eyes_{e}.png')   # unused: lids come from the pose
    rig['lip_colour'] = [float(v) for v in lipc]; rig['scale_from_low'] = OUT_SCALE * 1.0; rig['style'] = 'ref'
    parts['work_size'] = [7680, 4320]
    json.dump(parts, open(f'{out}/parts.json', 'w'), indent=1); json.dump(rig, open(f'{out}/rig.json', 'w'), indent=1, default=float)
    print(os.path.basename(out), 'ready')

if __name__ == '__main__':
    if sys.argv[1] == '--rerig': rerig(sys.argv[2])
    else: main()
