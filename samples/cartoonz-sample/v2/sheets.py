"""Approval sheets for the v2 cast: full-body 8-view turnaround, pose bank, face/mouth/hand charts, interaction frame.
Run: python3 sheets.py <outdir>"""
import io, os, sys, math
import cairosvg
from PIL import Image
from cz3 import INK, f, V, Ry, Rx, Rz, unit, Ctx
from cz3_char import build, CAST, hand_parts, mouth_svg, eye_svg
from cz3 import group
from cz3_poses import POSES, FACES, VISEMES

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
BG = '#ece6d8'
TXT = '#5d4f47'


def png(svg, path, w, h):
    Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=w, output_height=h))).convert('RGB').save(path, quality=92)


def label(x, y, t, size=30, anchor='start', weight='bold', col=TXT):
    return f'<text x="{f(x)}" y="{f(y)}" font-family="DejaVu Sans" font-size="{size}" font-weight="{weight}" fill="{col}" text-anchor="{anchor}">{t}</text>'


def turnaround(cid, scale, title, note):
    yaws = [(0, 'FRONT'), (-45, '3/4 LEFT'), (-90, 'PROFILE LEFT'), (-135, 'REAR 3/4 LEFT'), (180, 'REAR'), (135, 'REAR 3/4 RIGHT'), (90, 'PROFILE RIGHT'), (45, '3/4 RIGHT')]
    W, H = 3200, 1350
    gy = 1180
    s = f'<rect width="{W}" height="{H}" fill="{BG}"/>' + label(60, 90, title, 54) + label(60, 140, note, 26, weight='normal')
    c = CAST[cid]
    top = gy - scale * (c.hip_h + c.sh_y + c.neck_len + 1.0)
    for k in range(4):   # head-height guide lines
        yy = gy - k * scale
        s += f'<line x1="40" y1="{f(yy)}" x2="{W-40}" y2="{f(yy)}" stroke="#cfc6b4" stroke-width="2" stroke-dasharray="10 10"/>' + label(44, yy - 8, f'{k} H', 20, weight='normal')
    for k, (yw, nm) in enumerate(yaws):
        x = 250 + k * 385
        svg, _ = build(cid, x, gy, scale, {'yaw': yw}, {'mouth': 'rest', 'look': None}, uid=f'{cid}t{k}')
        s += f'<ellipse cx="{x}" cy="{gy + 6}" rx="{scale * 0.42}" ry="{scale * 0.06}" fill="#000" opacity="0.10"/>' + svg
        s += label(x, gy + 90, nm, 28, 'middle')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{s}</svg>', W, H


FACEMAP = {'talk_palm': ('calm', 'a'), 'talk_two': ('happy', 'e'), 'chest_self': ('smug', 'smirk'), 'pinch': ('skeptical', 'rest'),
           'point_up': ('surprise', 'o'), 'point_out': ('calm', 'a'), 'point_down': ('furious', 'a'), 'fold_arms': ('skeptical', 'rest'),
           'hands_hips': ('smug', 'smirk'), 'clasp': ('embarrassed', 'e'), 'fear': ('terrified', 'scream'), 'anger': ('furious', 'clench'),
           'sad': ('sobbing', 'frown'), 'laugh': ('laughing', 'laugh'), 'smug': ('smug', 'smirk'), 'sit': ('calm', 'rest'),
           'sit_talk': ('happy', 'a'), 'crouch': ('confused', 'frown'), 'walk_a': ('calm', 'rest'), 'walk_b': ('calm', 'rest'),
           'run': ('terrified', 'scream'), 'phone': ('deadpan', 'rest'), 'reach': ('surprise', 'o'), 'think': ('confused', 'u')}
YAW = {'point_out': 30, 'walk_a': 75, 'walk_b': 75, 'run': 80, 'sit': 25, 'sit_talk': 35, 'crouch': 40, 'reach': 50, 'phone': 20,
       'fold_arms': -25, 'anger': 40, 'sad': -20, 'laugh': -15, 'fear': -20}


def chair(x, y, seat, sc, w=0.62):
    sh = seat * sc; hw = w * sc / 2
    return (f'<rect x="{f(x - hw)}" y="{f(y - sh - 12)}" width="{f(2 * hw)}" height="24" rx="6" fill="#8a5a3a" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="{f(x - hw + 10)}" y="{f(y - sh + 10)}" width="18" height="{f(sh - 10)}" fill="#7a4e32" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="{f(x + hw - 28)}" y="{f(y - sh + 10)}" width="18" height="{f(sh - 10)}" fill="#7a4e32" stroke="{INK}" stroke-width="4"/>')


def pose_sheet(cid, scale, title):
    names = list(POSES)
    cols = 7; rows = (len(names) + cols - 1) // cols
    cw, ch = 440, 600 if cid == 'bunty' else 640
    W, H = cols * cw, rows * ch + 150
    s = f'<rect width="{W}" height="{H}" fill="{BG}"/>' + label(40, 80, title, 50)
    c = CAST[cid]
    for k, nm in enumerate(names):
        x = (k % cols) * cw + cw / 2; y = 150 + (k // cols) * ch + ch - 50
        pose = dict(POSES[nm]); pose['yaw'] = YAW.get(nm, 25)
        fn, mo = FACEMAP.get(nm, ('calm', 'rest'))
        face = dict(FACES[fn]); face['mouth'] = mo
        if pose.get('sit'):
            s += chair(x, y, getattr(c, 'seat_h', c.hip_h * 0.58), scale)
        svg, _ = build(cid, x, y, scale, pose, face, uid=f'{cid}p{k}')
        s += f'<ellipse cx="{f(x)}" cy="{f(y + 4)}" rx="{scale * 0.40}" ry="{scale * 0.05}" fill="#000" opacity="0.10"/>' + svg
        s += label((k % cols) * cw + 16, 150 + (k // cols) * ch + 36, f'{k + 1:02d} {nm.replace("_", " ")}', 26)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{s}</svg>', W, H


def head_cell(cid, cx, cy, size, face, yaw=15, pitch=0):
    """render the head big inside a cell: build at large scale, then shift so the head centre lands at (cx,cy)."""
    sc = size
    svg, info = build(cid, 0, 0, sc, {'yaw': yaw, 'head': (0, pitch, 0)}, face, uid=f'h{cid}{cx:.0f}{cy:.0f}')
    hx, hy = info['ctx'].sp(info['head'])
    return f'<g transform="translate({f(cx - hx)},{f(cy - hy + size * 0.05)})">{svg}</g>'


def face_sheet(cid, title):
    W, H = 3200, 2350
    s = f'<rect width="{W}" height="{H}" fill="{BG}"/>' + label(40, 80, title, 50)
    cw = 3200 / 8
    s += label(40, 150, 'EXPRESSIONS (eyes, lids, brows, cheeks, jaw and mouth change together)', 30)
    exprs = list(FACES)
    for k, nm in enumerate(exprs):
        cx = (k % 7) * (W / 7) + W / 14; cy = 330 + (k // 7) * 420
        clip = f'c{cid}{k}'
        s += f'<clipPath id="{clip}"><rect x="{f(cx - W / 14 + 10)}" y="{f(cy - 190)}" width="{f(W / 7 - 20)}" height="370" rx="20"/></clipPath>'
        s += f'<rect x="{f(cx - W / 14 + 10)}" y="{f(cy - 190)}" width="{f(W / 7 - 20)}" height="370" rx="20" fill="#f6f1e6"/>'
        s += f'<g clip-path="url(#{clip})">' + head_cell(cid, cx, cy + 20, 255, FACES[nm], yaw=12 if k % 2 else -12) + '</g>'
        s += label(cx, cy + 215, nm.upper(), 26, 'middle')
    s += label(40, 1250, '12 MOUTH SHAPES (lip-sync set, teeth/tongue inside, cheek and chin kept)', 30)
    c = CAST[cid]
    for k, v in enumerate(VISEMES):
        cx = (k % 12) * (W / 12) + W / 24; cy = 1380
        ctx = Ctx(0, 0, 1, uid=f'mv{k}'); ctx.lw = 5
        s += f'<rect x="{f(cx - W / 24 + 8)}" y="{cy - 90}" width="{f(W / 12 - 16)}" height="170" rx="16" fill="{c.skin}"/>'
        s += mouth_svg(v, (cx, cy - 10), (1, 0), (0, 1), 190, 5, 1.0, c.teeth, ctx)
        s += label(cx, cy + 120, v.upper(), 24, 'middle')
    s += label(40, 1580, 'BLINK / LIDS', 30)
    ctx = Ctx(0, 0, 1, uid='bl'); ctx.lw = 5
    for k, st in enumerate(['open', 'half', 'closed', 'half', 'open', 'squint', 'sleepy', 'wide', 'angry', 'sad', 'happy', 'tiny']):
        cx = 110 + k * 160; cy = 1700
        s += f'<rect x="{cx - 75}" y="{cy - 70}" width="150" height="140" rx="14" fill="{c.skin}"/>'
        s += eye_svg(cx, cy, 58, 42, 0.0, st, (0.2, 0.0), c.lid, 5, ctx)
        s += label(cx, cy + 105, st, 22, 'middle', 'normal')
    s += label(40, 1880, 'HANDS (3D palm + fingers + thumb: thumb side follows the wrist)', 30)
    kinds = [('relax', (-1, 0, 0.3)), ('open', (0, 0, 1)), ('palmup', (0, -1, 0.4)), ('point', (0, 0, 1)), ('fist', (0, 0, 1)), ('grip', (-1, 0, 0.2)),
             ('pinch', (0, 0, 1)), ('flat', (0, 0, -1)), ('open', (0, 0, -1)), ('fist', (1, 0, 0))]
    for k, (kd, n) in enumerate(kinds):
        cx = 140 + k * 300; cy = 2050
        ctx = Ctx(cx, cy, 520, uid=f'hd{k}')
        fd = V(0.25, -1, 0.0) if kd in ('point', 'open', 'palmup') else V(0.1, 1, 0.1)
        W0 = V(0, 0.06, 0) if fd[1] < 0 else V(0, -0.10, 0)
        hb, hf = hand_parts(ctx, c, W0, fd, V(*n), 1, kd, f'hc{k}')
        s += group(ctx, hb) + group(ctx, hf)
        s += label(cx, cy + 170, kd + (' back' if n[2] < 0 else ''), 22, 'middle', 'normal')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{s}</svg>', W, H


if __name__ == '__main__' and len(sys.argv) <= 2:
    os.makedirs(OUT, exist_ok=True)
    jobs = [
        ('Bunty_v2_turnaround.jpg', turnaround('bunty', 300, 'BUNTY (narrator) - v2 full-body turnaround',
                                               'Original design. 8 true views from one construction: head, torso, hips, feet and eye/nose/mouth placement turn together. ~2.5 heads tall, head wider than shoulders.')),
        ('Mamaji_v2_turnaround.jpg', turnaround('mamaji', 225, 'MAMAJI (the forwarder) - v2 full-body turnaround',
                                                'Original design. Adult/stout family: tall wedge head, projecting nose, round glasses, belly, long-sleeve kurta. ~3.4 heads tall.')),
        ('Bunty_v2_poses.jpg', pose_sheet('bunty', 215, 'BUNTY - 25 full-body poses (not mouth swaps): talk, point, fold, hips, fear, anger, sit, crouch, walk, run, phone, reach')),
        ('Mamaji_v2_poses.jpg', pose_sheet('mamaji', 160, 'MAMAJI - 25 full-body poses')),
        ('Bunty_v2_face_mouth_hands.jpg', face_sheet('bunty', 'BUNTY - expressions, 12 mouths, lids/blink, hands')),
    ]
    for name, (svg, w, h) in jobs:
        png(svg, os.path.join(OUT, name), w, h)
        print(name)


def interaction():
    """approval still: Mamaji shows Bunty his phone; they face each other, eye lines locked, feet planted in one floor plane."""
    import cz3_sets as Z
    import numpy as np
    from cz3_poses import arm
    cam = (640, 560, 2650); W, H = 1920, 1080
    bg = np.asarray(Z.render_plate(Z.living_svg(), cam, W, H)).astype(np.float32)
    sc = 400; gy = 1960
    bx, mx = 1480, 2380
    bh = (bx + 0.1 * sc, gy - 2.05 * sc); mh = (mx - 0.2 * sc, gy - 2.95 * sc)
    lookb = ((mh[0] - bx) / sc, (mh[1] - gy) / sc, 0.2); lookm = ((bh[0] - mx) / sc, (bh[1] - gy) / sc, 0.2)
    import cz3_char as C
    C.PHONE_SCREEN['col'] = '#ff8fc4'
    mpose = dict(yaw=-58, lean=8, head=(0, 6, -4),
                 armR=arm((0.08, 0.22, 0.86), pole=(0.4, 1.0, -0.3), palm=(0.0, 0.1, 1.0), hand='grip', prop='phone', fdir=(0.05, -1.0, 0.1)),
                 armL=arm((0.36, 0.56, -0.04), pole=(1.0, -0.2, -0.3), palm=(-0.8, 0.0, -0.5), hand='fist'),
                 legL=dict(foot=(0.14, 0.05)), legR=dict(foot=(0.12, 0.10)))
    bpose = dict(POSES['fold_arms'], yaw=52, lean=-6, head=(4, -8, 5), legL=dict(foot=(0.13, 0.02)), legR=dict(foot=(0.11, -0.05)))
    sm, _ = build('mamaji', mx, gy, sc, mpose, dict(FACES['happy'], mouth='a', look=lookm), uid='im')
    sb, _ = build('bunty', bx, gy, sc, bpose, dict(FACES['skeptical'], look=lookb), uid='ib')
    sh = (f'<ellipse cx="{bx}" cy="{gy + 4}" rx="{sc * 0.42}" ry="{sc * 0.06}" fill="#000" opacity="0.15"/>'
          f'<ellipse cx="{mx}" cy="{gy + 4}" rx="{sc * 0.48}" ry="{sc * 0.07}" fill="#000" opacity="0.15"/>')
    x0, y0, cw = cam
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="{x0} {y0} {cw} {cw * H / W}">{sh}{sb}{sm}</svg>'
    lay = np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert('RGBA')).astype(np.float32)
    a = lay[..., 3:4] / 255.0
    im = bg * (1 - a) + lay[..., :3] * a
    return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))


if __name__ == '__main__' and len(sys.argv) > 2 and sys.argv[2] == 'interaction':
    interaction().save(os.path.join(OUT, 'Bunty_Mamaji_v2_interaction.jpg'), quality=92)
