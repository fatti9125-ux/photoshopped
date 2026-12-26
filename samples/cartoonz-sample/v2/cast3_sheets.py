"""3-min episode cast sheets: lineup with scale (all five), and a 26-expression chart per character.
Run: python3 cast3_sheets.py <outdir>"""
import io, os, sys
import cairosvg
from PIL import Image
from cz3 import f
from cz3_char import build, CAST
from cz3_poses import FACES

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
BG = '#ece6d8'; TXT = '#5d4f47'


def png(svg, path, w, h):
    Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=w, output_height=h))).convert('RGB').save(path, quality=92)


def label(x, y, t, size=30, anchor='start', weight='bold'):
    return f'<text x="{f(x)}" y="{f(y)}" font-family="DejaVu Sans" font-size="{size}" font-weight="{weight}" fill="{TXT}" text-anchor="{anchor}">{t}</text>'


def lineup():
    W, H = 3200, 1750; gy = 1580; sc = 380
    s = f'<rect width="{W}" height="{H}" fill="{BG}"/>' + label(60, 90, 'Cast lineup at true scale: Bunty, Mamaji, Papa, Mummy, Bua', 54)
    s += label(60, 140, 'Same scale for everyone. Each has his/her own head block, body mass, height and costume.', 26, weight='normal')
    cast = [('bunty', 20, 'happy'), ('mamaji', -15, 'smug'), ('papa', 15, 'calm'), ('mummy', -10, 'happy'), ('bua', 20, 'laughing')]
    for k, (cid, yw, fc) in enumerate(cast):
        x = 360 + k * 620
        svg, _ = build(cid, x, gy, sc, {'yaw': yw}, dict(FACES[fc]), uid=f'L{k}')
        s += f'<ellipse cx="{x}" cy="{gy + 6}" rx="{sc * 0.5}" ry="{sc * 0.07}" fill="#000" opacity="0.10"/>' + svg
        s += label(x, gy + 100, CAST[cid].name.upper(), 34, 'middle')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{s}</svg>', W, H


def expr(cid, sc):
    names = list(FACES)
    cols = 7; rows = (len(names) + cols - 1) // cols
    cw, chh = 440, 470
    W, H = cols * cw + 60, rows * chh + 160
    s = f'<rect width="{W}" height="{H}" fill="{BG}"/>' + label(40, 80, f'{CAST[cid].name}: {len(names)} expressions (lids, brows, eye size, jaw and mouth change together)', 44)
    for k, nm in enumerate(names):
        cx = 30 + (k % cols) * cw + cw / 2; cy = 160 + (k // cols) * chh
        c = CAST[cid]
        _, inf = build(cid, 0, 0, sc, {'yaw': 12}, dict(FACES[nm]), uid='tmp')
        hx, hy = inf['ctx'].sp(inf['head'])
        svg, _ = build(cid, cx - hx, cy + 190 - hy, sc, {'yaw': 12, 'head': (0, 0, 0)}, dict(FACES[nm]), uid=f'E{cid}{k}')
        s += f'<g><clipPath id="cp{cid}{k}"><rect x="{cx - cw / 2 + 8}" y="{cy}" width="{cw - 16}" height="{chh - 60}" rx="14"/></clipPath>'
        s += f'<rect x="{cx - cw / 2 + 8}" y="{cy}" width="{cw - 16}" height="{chh - 60}" rx="14" fill="#f6f1e6"/>'
        s += f'<g clip-path="url(#cp{cid}{k})">{svg}</g></g>' + label(cx, cy + chh - 25, nm.upper(), 26, 'middle')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">{s}</svg>', W, H


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    svg, W, H = lineup(); png(svg, os.path.join(OUT, 'Cast3_lineup.jpg'), W, H)
    which = sys.argv[2].split(',') if len(sys.argv) > 2 else ['bunty', 'mamaji', 'papa', 'mummy', 'bua']
    for cid in which:
        svg, W, H = expr(cid, {'bunty': 330, 'mamaji': 300, 'papa': 290, 'mummy': 310, 'bua': 300}[cid])
        png(svg, os.path.join(OUT, f'{CAST[cid].name}_expressions26.jpg'), W, H)
    print('ok')
