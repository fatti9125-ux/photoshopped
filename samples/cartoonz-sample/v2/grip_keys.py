"""V3 grip keyframes: full-body + close-up sheets for the phone action chain
(reach -> finger contact -> grasp -> lift -> read -> text -> call -> show -> place down -> release).
usage: python3 grip_keys.py <outdir>"""
import io, os, sys, math
import numpy as np, cairosvg
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cz3_char import build, CAST
from cz3_poses import POSES, FACES, arm
from cz3 import f, INK

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
TBL = dict(x1=-0.605, top=-0.643)                       # bedside table edge / top in Bunty seated root units (matches the room set)
TABLE_P = (TBL['x1'] + 0.03 - 0.177, TBL['top'] - 0.013, 0.22)   # phone lies flat, its bottom edge just over the table lip (fingers fit under)
TABLE_G = dict(at=TABLE_P, s=(0.0, -1.0, 0.36), up=(0.0, 0.0, -1.0), aim=0.0, a=12.0, yk=0.0, kv=-0.11, curl='phone', edge='bottom', side_dir=(1.0, 0.0, 0.0))


def G(**k):
    d = dict(TABLE_G); d.update(k); return d


def H(**k):       # a held phone posed in the actor's body frame (turns with the yaw); bottom-edge grip
    d = dict(frame='body', s=(0.0, 0.0, -1.0), up=(1.0, 0.0, 0.0), aim=0.0, a=12.0, yk=0.0, kv=-0.02, curl='wrap', edge='bottom', side_dir=(0.0, 1.0, 0.0))
    d.update(k); return d


def HS(**k):      # side-edge grip (call / over-shoulder texting)
    d = dict(frame='body', s=(0.0, 0.0, -1.0), up=(0.0, -1.0, 0.0), aim=0.0, a=25.0, yk=-0.22, kv=0.0, curl='wrap', edge='side', side_dir=None)
    d.update(k); return d


SIT = POSES['sit']
LOOK_T = (TABLE_P[0], TABLE_P[1], TABLE_P[2])
READ_P = (-0.22, -0.86, 0.46)
KEYS = {  # name: (pose, face)
    '1 REACH': (dict(SIT, yaw=-55, lean=12, head=(-14, 8, 0), armR=dict(grip=G(hold=0.0, off=(0.22, 0.02, 0.10)), pole=(0.4, 0.6, -0.6))),
                dict(FACES['surprise'], look=LOOK_T)),
    '2 FINGER CONTACT': (dict(SIT, yaw=-58, lean=16, head=(-14, 10, 0), armR=dict(grip=G(hold=0.55), pole=(0.4, 0.6, -0.6))),
                         dict(FACES['terrified'], mouth='clench', look=LOOK_T)),
    '3 GRASP + LIFT': (dict(SIT, yaw=-45, lean=14, head=(-8, 12, 0), armR=dict(grip=G(hold=1.0, at=(-0.45, -0.80, 0.32), s=(0.3, -0.7, -0.5), up=(0.3, 0.0, -1.0), side_dir=(0.6, 0.8, 0.0), kv=-0.06),
                                                                            pole=(0.4, 0.6, -0.6))),
                       dict(FACES['confused'], look=(-0.45, -0.80, 0.32))),
    '4 READ (back to camera)': (dict(SIT, yaw=-22, head=(0, 22, 0), armR=dict(grip=H(at=READ_P, aim=0.35),
                                                                                pole=(0.5, 1.0, -0.2))),
                                dict(FACES['confused'], eyes='squint', look=READ_P)),
    '5 TEXT (over shoulder, thumb on screen)': (dict(SIT, yaw=152, head=(0, 22, 0), armR=dict(grip=HS(at=(-0.24, -0.80, 0.46), aim=0.45, tap=(0.30, 0.05), curl='phone', a=35.0, kv=-0.11, screen=('chat', '#efe7da')), pole=(0.5, 1.0, -0.2))),
                                                 dict(FACES['deadpan'], look=READ_P)),
    '6 CALL (phone to ear)': (dict(SIT, yaw=-20, head=(8, 0, 4), armR=dict(grip=HS(frame='root', at=(-0.50, -1.38, 0.10), s=(0.8, 0.0, -0.6), up=(0.25, -1.0, 0.45), a=40.0, yk=-0.10, curl='phone', kv=-0.11),
                                                                              pole=(0.6, 1.2, -0.2))),
                              dict(FACES['calm'], mouth='a', look='cam')),
    '7 SHOW SCREEN (to camera)': (dict(SIT, yaw=-14, lean=6, head=(6, 2, 4), armR=dict(grip=H(at=(-0.34, -0.92, 0.50), s=(0.05, 0.10, 1.0), screen=('flower', '#ff8fc4')), pole=(0.5, 1.0, -0.2))),
                                  dict(FACES['deadpan'], look='cam')),
    '8 PLACE DOWN + RELEASE': (dict(SIT, yaw=-55, lean=12, head=(-14, 8, 0), armR=dict(grip=G(hold=0.25, off=(0.10, -0.10, 0.06)), pole=(0.4, 0.6, -0.6))),
                               dict(FACES['calm'], look=LOOK_T)),
}


def scene(cid, pose, face, ox, oy, sc, uid, table=True):
    face = dict(face)
    for side in ('armL', 'armR'):
        g = pose.get(side, {}).get('grip')
        if g and g.get('frame') == 'body' and isinstance(face.get('look'), tuple) and len(face['look']) == 3:
            from cz3 import Ry, V
            face['look'] = tuple(Ry(pose.get('yaw', 0.0)) @ V(*face['look']))
    svg, info = build(cid, ox, oy, sc, pose, face, uid=uid)
    k = CAST[cid].hip_h * 0.58 / 0.406
    bed = (f'<rect x="{f(ox - 0.35 * sc * k)}" y="{f(oy - 0.42 * sc * k)}" width="{f(1.2 * sc * k)}" height="{f(0.42 * sc * k)}" fill="#6d7fae" stroke="{INK}" stroke-width="5"/>'
           f'<rect x="{f(ox - 0.35 * sc * k)}" y="{f(oy - 0.50 * sc * k)}" width="{f(1.2 * sc * k)}" height="{f(0.10 * sc * k)}" rx="12" fill="#e9eef8" stroke="{INK}" stroke-width="5"/>')
    if cid == 'mamaji':
        bed = bed.replace('#6d7fae', '#a8443c').replace('#e9eef8', '#c25a4e')
    tb = ''
    if table:
        x1 = ox + TBL['x1'] * sc; top = oy + TBL['top'] * sc
        tb = (f'<path d="M{f(x1 - 0.62 * sc)},{f(top)} L{f(x1)},{f(top)} L{f(x1)},{f(oy)} L{f(x1 - 0.62 * sc)},{f(oy)} Z" fill="#5a3d2c" stroke="{INK}" stroke-width="5"/>'
              f'<path d="M{f(x1 - 0.66 * sc)},{f(top - 0.10 * sc)} L{f(x1 - 0.04 * sc)},{f(top - 0.10 * sc)} L{f(x1)},{f(top)} L{f(x1 - 0.62 * sc)},{f(top)} Z" fill="#7a5640" stroke="{INK}" stroke-width="5"/>')
    return bed + tb + svg, info


def render(svg, w, h, bg='#e9e2d3'):
    s = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="{bg}"/>{svg}</svg>'
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode()))).convert('RGB')


def font(sz):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def sheet(cid, keys, name, sc=300, cw=560, chh=700, cols=4, zoom=2.4):
    full, close, gaps = [], [], []
    for k, (nm, (pose, face)) in enumerate(keys.items()):
        ox, oy = cw * 0.62, chh - 40
        svg, info = scene(cid, pose, face, ox, oy, sc, f'k{k}', table=('REACH' in nm or 'CONTACT' in nm or 'PLACE' in nm or 'LIFT' in nm))
        big = render(svg, cw, chh)
        full.append((nm, big))
        gaps.append((nm, info['grip_gap']))
        px, py = info['phone'] if info['phone'] else (ox, oy - sc)
        # close-up: re-render at zoom around the phone (vector, not an upscale)
        cs = 520
        svg2, _ = scene(cid, pose, face, (ox - px) * zoom + cs / 2, (oy - py) * zoom + cs / 2, sc * zoom, f'z{k}',
                        table=('REACH' in nm or 'CONTACT' in nm or 'PLACE' in nm or 'LIFT' in nm))
        close.append((nm, render(svg2, cs, cs)))
    rows = math.ceil(len(full) / cols)
    out = Image.new('RGB', (cols * cw, rows * (chh + 60) + 90), '#f4f1ea')
    d = ImageDraw.Draw(out)
    d.text((24, 22), f'{name}: phone grip keyframes, full body (V3 contact rules)', font=font(38), fill='#1d2b33')
    for i, (nm, im) in enumerate(full):
        x, y = (i % cols) * cw, 90 + (i // cols) * (chh + 60)
        out.paste(im, (x + 6, y))
        d.text((x + 16, y + chh + 10), nm, font=font(28), fill='#1d2b33')
    out.save(os.path.join(OUT, f'{name}_grip_keys_fullbody.jpg'), quality=92)
    cw2 = 520
    out = Image.new('RGB', (cols * (cw2 + 12), rows * (cw2 + 60) + 90), '#f4f1ea')
    d = ImageDraw.Draw(out)
    d.text((24, 22), f'{name}: grip close-ups (palm-back / phone / front fingers + thumb)', font=font(36), fill='#1d2b33')
    for i, (nm, im) in enumerate(close):
        x, y = (i % cols) * (cw2 + 12), 90 + (i // cols) * (cw2 + 60)
        out.paste(im, (x + 6, y))
        d.text((x + 16, y + cw2 + 10), nm, font=font(26), fill='#1d2b33')
    out.save(os.path.join(OUT, f'{name}_grip_keys_closeup.jpg'), quality=92)
    return gaps


MP = (-0.32, -1.16, 0.62)
MKEYS = {
    '1 READ (one hand, back to camera)': (dict(SIT, yaw=18, head=(0, 22, 0), armR=dict(grip=HS(at=MP, aim=0.35), pole=(0.5, 1.0, -0.2))),
                                          dict(FACES['smug'], look=MP)),
    '2 TEXT (two hands, both edges)': (dict(SIT, yaw=14, head=(0, 24, 0), armR=dict(grip=HS(at=(-0.08, -1.12, 0.62), aim=0.35), pole=(0.5, 1.0, -0.2)),
                                            armL=dict(grip=dict(ref=True, a=25.0, yk=-0.22, kv=0.0, curl='wrap'), pole=(0.5, 1.0, -0.2))),
                                       dict(FACES['happy'], look=(-0.08, -1.12, 0.62))),
    '3 TAP (thumb on screen, over shoulder)': (dict(SIT, yaw=150, head=(0, 22, 0), armR=dict(grip=HS(at=(-0.30, -1.16, 0.60), aim=0.45, tap=(0.30, 0.0), curl='phone', a=35.0, kv=-0.11,
                                                                                                    screen=('forward', '#efe7da')), pole=(0.5, 1.0, -0.2))),
                                               dict(FACES['smug'], look=(-0.30, -1.16, 0.60))),
    '4 SHOW SCREEN (to camera)': (dict(SIT, yaw=10, lean=4, head=(6, 0, 4), armR=dict(grip=H(at=(-0.46, -1.30, 0.66), s=(0.05, 0.10, 1.0), screen=('forward', '#efe7da')),
                                                                                       pole=(0.5, 1.0, -0.2))),
                                  dict(FACES['smug'], look='cam', brows=(0.6, 0.0, 1.2))),
}

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    print(sheet('bunty', KEYS, 'Bunty'))
    print(sheet('mamaji', MKEYS, 'Mamaji', sc=245, zoom=2.6))
