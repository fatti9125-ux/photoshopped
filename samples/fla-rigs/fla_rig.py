"""Drive Adobe Animate character rigs (.fla / XFL) without Animate: pose x mouth x eyes -> SVG -> PNG.

Built on xfl2svg (PluieElectrique/xfl2svg, MIT), which converts XFL vector shapes and symbols to SVG. Added here:
  * motion-tween interpolation (classic tweens between keyframes, with Animate's acceleration ease), decomposing
    the matrices so rotations stay rigid and the transformation point travels in a straight line
  * per-render overrides: force any symbol to a given frame (mouth set -> mouth shape, blink symbol -> eye state)
  * rig discovery for the "Animation Ki Duniya"-style rigs in this project: poses = instances on the main stage,
    mouth set = 29-frame / 6-key symbol (the lip-sync shapes), blink = symbol whose layer has a run of 1-frame keys

Usage:
  python3 fla_rig.py <xfl_dir> --inspect                 # list poses, mouth sets, blink symbols
  python3 fla_rig.py <xfl_dir> --sheet out.png           # contact sheet: every pose, every mouth, eyes closed
Library use: see Rig.svg() / render_pngs().
"""
import hashlib
import sys, os, re, math, json, glob, copy, subprocess, functools
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__))
XFL2SVG = os.environ.get('XFL2SVG') or next((d for d in (
    os.path.join(os.environ.get('SCR', '/tmp'), 'ext', 'xfl2svg'), '/opt/anim/xfl2svg')
    if os.path.isdir(os.path.join(d, 'xfl2svg'))), '/opt/anim/xfl2svg')
sys.path.insert(0, XFL2SVG)
import warnings; warnings.filterwarnings('ignore')
from xfl2svg.xfl_reader import XflReader
from xfl2svg.svg_renderer import SvgRenderer
from xfl2svg.color_effect import ColorEffect
from xfl2svg.util import unescape_entities, get_matrix

_setup_timeline = XflReader.setup_timeline
def _safe_setup_timeline(self, layers):
    # a library symbol with no <layers> (an empty symbol) would crash xfl2svg; treat it as an empty timeline
    if layers is None or len(layers) == 0:
        from xfl2svg.xfl_reader import Timeline
        return Timeline(ET.Element('layers'), 0)
    return _setup_timeline(self, layers)
XflReader.setup_timeline = _safe_setup_timeline

# ---------------- matrix helpers ----------------
def _m(el):
    a, b, c, d, tx, ty = (float(v) for v in get_matrix(el)); return [a, b, c, d, tx, ty]

def _tpoint(el):
    for ch in el:
        if ch.tag.endswith('transformationPoint') and len(ch):
            return float(ch[0].get('x', 0)), float(ch[0].get('y', 0))
    return 0.0, 0.0

def _apply(m, p): return (m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5])

def _decomp(m):
    a, b, c, d = m[:4]
    return dict(sx=math.hypot(a, b), sy=math.hypot(c, d), rx=math.atan2(b, a), ry=math.atan2(-c, d))

def _lerp_angle(a, b, u):
    d = (b - a + math.pi) % (2 * math.pi) - math.pi; return a + d * u

def interp_matrix(m0, m1, p, u):
    """Animate-style motion tween: interpolate scale/rotation/skew, move the transformation point linearly."""
    A, B = _decomp(m0), _decomp(m1)
    sx = A['sx'] + (B['sx'] - A['sx']) * u; sy = A['sy'] + (B['sy'] - A['sy']) * u
    rx = _lerp_angle(A['rx'], B['rx'], u); ry = _lerp_angle(A['ry'], B['ry'], u)
    a, b, c, d = sx * math.cos(rx), sx * math.sin(rx), -sy * math.sin(ry), sy * math.cos(ry)
    w0, w1 = _apply(m0, p), _apply(m1, p); wx, wy = w0[0] + (w1[0] - w0[0]) * u, w0[1] + (w1[1] - w0[1]) * u
    return [a, b, c, d, wx - (a * p[0] + c * p[1]), wy - (b * p[0] + d * p[1])]

def ease_accel(u, acc):
    """Animate classic-tween ease: acceleration -100 (ease in) .. 100 (ease out)."""
    k = acc / 100.0; return u + k * (u - u * u)

def _set_matrix(el, m):
    el2 = copy.deepcopy(el)
    if len(el2) and el2[0].tag.endswith('matrix'):
        M = el2[0][0]
    else:
        ns = el.tag.split('}')[0] + '}' if el.tag.startswith('{') else ''
        mx = ET.Element(ns + 'matrix'); M = ET.SubElement(mx, ns + 'Matrix'); el2.insert(0, mx)
    for k, v in zip('a b c d tx ty'.split(), m): M.set(k, f'{v:.6f}')
    return el2

# ---------------- Animate bitmaps (bin/*.dat) ----------------
def decode_dat(path):
    """Animate lossless bitmap: 0x0503, stride, width, height, 4x u32 frame (twips), hasAlpha, compressed, then
    [u16 length][zlib bytes] chunks. Pixels are premultiplied ARGB, row stride = width * 4."""
    import struct, zlib
    from PIL import Image
    d = open(path, 'rb').read()
    if d[:2] == b'\xff\xd8':                              # JPEG bitmap (isJPEG="true"): the .dat is the raw JPEG file
        import io
        return Image.open(io.BytesIO(d)).convert('RGBA')
    sig, stride, w, h = struct.unpack('<HHHH', d[:8]); assert sig == 0x0503, f'unsupported bitmap {path}'
    has_alpha = d[24]; i = 26; buf = bytearray()
    while i + 2 <= len(d):
        n = struct.unpack('<H', d[i:i + 2])[0]; i += 2
        if n == 0: break
        buf += d[i:i + n]; i += n
    px = zlib.decompress(bytes(buf))
    import numpy as np
    a = np.frombuffer(px, np.uint8)[:stride * h].reshape(h, stride)[:, :w * 4].reshape(h, w, 4).astype(np.float32)
    A = a[..., 0:1] if has_alpha else np.full((h, w, 1), 255, np.float32)
    rgb = a[..., 1:4] * (255.0 / np.maximum(A, 1)) if has_alpha else a[..., 1:4]       # un-premultiply
    return Image.fromarray(np.dstack([rgb.clip(0, 255), A]).astype(np.uint8), 'RGBA')

# ---------------- renderer with tweens + overrides ----------------
class RigRenderer(SvgRenderer):
    bitmap_color = False   # apply instance colour effects (alpha, tint) to bitmaps; off for the video renderer

    def __init__(self, reader, overrides=None, hide=()):
        super().__init__(reader); self.ov = overrides or {}; self.hide = tuple(hide)

    def _render_element(self, element, id, frame_offset, color_effect, inside_mask):
        if self.hide and unescape_entities(element.get('libraryItemName') or '').startswith(self.hide): return {}, []
        if element.tag.endswith('DOMBitmapInstance'):
            png = getattr(self.xfl_reader, 'bitmap_png', lambda n: None)(unescape_entities(element.get('libraryItemName')))
            if png is None: return {}, []
            from PIL import Image
            w, h = Image.open(png).size
            img = ET.Element('image', {'width': str(w), 'height': str(h), 'href': 'file://' + png, 'preserveAspectRatio': 'none'})
            m = get_matrix(element); g = ET.Element('g', {'transform': f"matrix({', '.join(m)})"}); g.append(img)
            mul, off = color_effect.multiplier, color_effect.offset
            if self.bitmap_color and (tuple(mul), tuple(off)) != ((1, 1, 1, 1), (0, 0, 0, 0)):
                vals = ' '.join(f'{v:g}' for v in (mul[0], 0, 0, 0, off[0], 0, mul[1], 0, 0, off[1], 0, 0, mul[2], 0, off[2], 0, 0, 0, mul[3], off[3]))
                fid = 'bc' + hashlib.md5(vals.encode()).hexdigest()[:10]
                f = ET.Element('filter', {'id': fid, 'color-interpolation-filters': 'sRGB', 'x': '0', 'y': '0', 'width': '1', 'height': '1'})
                ET.SubElement(f, 'feColorMatrix', {'type': 'matrix', 'values': vals})
                img.set('filter', f'url(#{fid})'); return {fid: f}, [g]
            return {}, [g]
        if element.tag.endswith('DOMSymbolInstance'):
            name = unescape_entities(element.get('libraryItemName'))
            if name in self.ov:
                if not inside_mask and element[-1].tag.endswith('color'):
                    color_effect = color_effect @ ColorEffect.from_xfl(element[-1][0])
                defs, body = self._render_timeline(name, self.ov[name], color_effect, inside_mask)
                m = get_matrix(element)
                if m is not None and m != ['1', '0', '0', '1', '0', '0']:
                    g = ET.Element('g', {'transform': f"matrix({', '.join(m)})"}); g.extend(body); body = [g]
                return defs, body
        return super()._render_element(element, id, frame_offset, color_effect, inside_mask)

    def _render_layer(self, layer, frame_idx, id, color_effect, inside_mask):
        if len(layer) == 0 or frame_idx >= layer[0].get(self.xfl_reader.LAYER_LEN): return {}, []
        frames = layer[0]; i = 0
        for j, fr in enumerate(frames):
            idx = int(fr.get('index')); dur = int(fr.get('duration', 1))
            if idx <= frame_idx < idx + dur: i = j; break
        frame = frames[i]; index = int(frame.get('index')); dur = int(frame.get('duration', 1)); off = frame_idx - index
        els = [e for e in frame if e.tag.endswith('elements')]
        els = list(els[0]) if els else []
        # motion tween: interpolate toward the next keyframe's matching instance
        if frame.get('tweenType') == 'motion' and off > 0 and i + 1 < len(frames):
            nxt = [e for e in frames[i + 1] if e.tag.endswith('elements')]
            nxt = list(nxt[0]) if nxt else []
            u = ease_accel(off / dur, float(frame.get('acceleration', 0)))
            out = []
            for k, e in enumerate(els):
                if e.tag.endswith('DOMSymbolInstance') and k < len(nxt) and nxt[k].get('libraryItemName') == e.get('libraryItemName'):
                    e = _set_matrix(e, interp_matrix(_m(e), _m(nxt[k]), _tpoint(e), u))
                out.append(e)
            els = out
        defs, body = {}, []
        for k, e in enumerate(els):
            d, b = self._render_element(e, f'{id}_{k}', off, color_effect, inside_mask); defs.update(d); body.extend(b)
        return defs, body

# ---------------- rig discovery ----------------
class Rig:
    def __init__(self, xfl_dir):
        self.dir = xfl_dir; self.reader = XflReader(xfl_dir)
        docx = open(os.path.join(xfl_dir, 'DOMDocument.xml'), encoding='utf-8').read()
        self.bitmaps = {unescape_entities(n): h for n, h in re.findall(r'<DOMBitmapItem name="([^"]*)"[^>]*?bitmapDataHRef="([^"]*)"', docx)}
        bdir = os.path.join(os.environ.get('SCR', '/tmp'), 'fla_bitmaps', os.path.basename(os.path.normpath(xfl_dir))); os.makedirs(bdir, exist_ok=True)
        def bitmap_png(name):
            h = self.bitmaps.get(name)
            if not h: return None
            out = os.path.join(bdir, re.sub(r'[^A-Za-z0-9]+', '_', h) + '.png')
            if not os.path.exists(out): decode_dat(os.path.join(xfl_dir, 'bin', h)).save(out)
            return out
        self.reader.bitmap_png = bitmap_png
        self.info = {}
        for f in glob.glob(os.path.join(xfl_dir, 'LIBRARY', '**', '*.xml'), recursive=True):
            x = open(f, encoding='utf-8').read(); name = unescape_entities(os.path.relpath(f, os.path.join(xfl_dir, 'LIBRARY'))[:-4])
            layers = []
            for lm in re.finditer(r'<DOMLayer [^>]*?name="([^"]*)"(.*?)</DOMLayer>', x, re.S):
                fr = [dict(re.findall(r'(\w+)="([^"]*)"', a)) for a in re.findall(r'<DOMFrame ([^>]*)>', lm.group(2))]
                layers.append([(int(q['index']), int(q.get('duration', 1))) for q in fr])
            n = max([i + d for L in layers for i, d in L] or [0])
            self.info[name] = dict(frames=n, layers=layers, refs=set(unescape_entities(r) for r in re.findall(r'libraryItemName="([^"]*)"', x)))
        doc = open(os.path.join(xfl_dir, 'DOMDocument.xml'), encoding='utf-8').read()
        self.poses = [p for p in (unescape_entities(n) for n in re.findall(r'<DOMSymbolInstance [^>]*libraryItemName="([^"]*)"', doc)) if p in self.info]
        # mouth sets: 1 layer, 29 frames, 6 keys (keys = the mouth shapes)
        self.mouths = {}
        for n, v in self.info.items():                 # mouth sets: a layer keyed exactly every ~5 frames (5 or 6 shapes)
            if not (22 <= v['frames'] <= 30): continue
            for L in v['layers']:
                ks = [i for i, d in L]
                if ks in ([0, 4, 9, 14, 19], [0, 4, 9, 14, 19, 24]): self.mouths[n] = ks; break
        # blink symbols: some layer has >= 6 consecutive 1-frame keys starting after frame 0
        self.blinks = {}
        for n, v in self.info.items():
            if not (15 <= v['frames'] <= 200) or n in self.mouths: continue
            for L in v['layers']:
                run = [i for i, d in L if d == 1 and i > 0]
                if len(run) >= 6 and run[-1] - run[0] == len(run) - 1:
                    mid = run[len(run) // 2]; self.blinks[n] = dict(open=0, half=run[1], closed=mid); break

    def nested(self, root, pred, seen=None):
        seen = seen if seen is not None else set(); out = set()
        for r in self.info.get(root, {}).get('refs', ()):
            if r in seen: continue
            seen.add(r)
            if pred(r): out.add(r)
            out |= self.nested(r, pred, seen)
        return out

    def overrides(self, pose, mouth=None, eye=None):
        """mouth: 0..5 (shape index in the mouth set) or None (as drawn); eye: 'open'|'half'|'closed'|None."""
        ov = {}
        if mouth is not None:
            for m in self.nested(pose, lambda r: r in self.mouths): ov[m] = self.mouths[m][min(mouth, len(self.mouths[m]) - 1)]
        if eye is not None:
            for b in self.nested(pose, lambda r: r in self.blinks): ov[b] = self.blinks[b][eye]
        return ov

    def svg(self, pose, frame=0, mouth=None, eye=None, scale=2.0, size=(1600, 2000), origin=(800, 1800), hide=()):
        """hide: library-name prefixes left out of the drawing (e.g. a chair baked into a sitting pose)"""
        r = RigRenderer(self.reader, self.overrides(pose, mouth, eye), hide or getattr(self, 'hide', ()))
        defs, body = r._render_timeline(pose, frame, ColorEffect(), False, 'symbol')
        W, H = size
        svg = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'version': '1.1', 'width': f'{W}px', 'height': f'{H}px', 'viewBox': f'0 0 {W} {H}'})
        de = ET.SubElement(svg, 'defs'); de.extend(copy.deepcopy(list(defs.values())))
        g = ET.SubElement(svg, 'g', {'transform': f'matrix({scale},0,0,{scale},{origin[0]},{origin[1]})'}); g.extend(copy.deepcopy(body))
        return ET.tostring(svg, encoding='unicode')

def pose_box(rig, pose, nsamp=6, tmpdir='/tmp'):
    """Local-space bounding box of a pose over its timeline (sampled), via a coarse render. Cached on the rig."""
    key = ('box', pose)
    if key in rig.__dict__.setdefault('_cache', {}): return rig._cache[key]
    from PIL import Image
    n = max(1, rig.info[pose]['frames']); fr = sorted(set(int(i) for i in [k * (n - 1) / max(1, nsamp - 1) for k in range(nsamp)]))
    sc, C = 0.2, 1200
    jobs = [(rig.svg(pose, f, scale=sc, size=(C, C), origin=(C / 2, C / 2)), os.path.join(tmpdir, f'_box{i}.png')) for i, f in enumerate(fr)]
    render_pngs(jobs, C, C)
    bb = None
    for _, f in jobs:
        b = Image.open(f).getchannel('A').getbbox()
        if b: bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
    box = tuple((v - C / 2) / sc for v in bb) if bb else (-300, -600, 300, 0)
    rig._cache[key] = box; return box

def fit(rig, pose, height_px, pad=40, tmpdir='/tmp'):
    """scale, canvas size and origin so the whole pose (all sampled frames) fits at the given pixel height."""
    x0, y0, x1, y1 = pose_box(rig, pose, tmpdir=tmpdir); sc = height_px / max(1.0, y1 - y0)
    W, H = int((x1 - x0) * sc + 2 * pad), int((y1 - y0) * sc + 2 * pad)
    return dict(scale=sc, size=(W, H), origin=(pad - x0 * sc, pad - y0 * sc))

def render_pngs(jobs, w, h):
    """jobs: [(svg_text, out_png)] -> PNGs with alpha, via headless Chromium (one browser for the batch)."""
    tmp = []
    for k, (s, out) in enumerate(jobs):
        p = out[:-4] + '.svg'; open(p, 'w').write(s); tmp.append([p, out])
    lst = os.path.join(os.path.dirname(jobs[0][1]), f'_jobs_{os.getpid()}_{id(jobs)}.json'); json.dump(tmp, open(lst, 'w'))
    subprocess.run(['node', os.path.join(HERE, 'svglist2png.js'), lst, str(w), str(h)], check=True)
    for p, _ in tmp: os.remove(p)

def contact_sheet(rig, out, cell=(520, 700), scale=1.0, tmpdir='/tmp'):
    from PIL import Image, ImageDraw
    jobs = [(rig.svg(p, 0, scale=scale, size=(1400, 1400), origin=(700, 380)), os.path.join(tmpdir, f'_pose{i}.png')) for i, p in enumerate(rig.poses)]
    render_pngs(jobs, 1400, 1400)
    tiles = []
    for (_, f), p in zip(jobs, rig.poses):
        im = Image.open(f).convert('RGBA'); bb = im.getchannel('A').getbbox() or (0, 0, 10, 10); im = im.crop(bb)
        im.thumbnail((cell[0] - 20, cell[1] - 50)); t = Image.new('RGB', cell, 'white'); t.paste(im, ((cell[0] - im.width) // 2, 10), im)
        ImageDraw.Draw(t).text((10, cell[1] - 30), p.split('/')[-1][:40], fill=(0, 0, 0)); tiles.append(t)
    cols = 5; rows = (len(tiles) + cols - 1) // cols; sheet = Image.new('RGB', (cell[0] * cols, cell[1] * rows), 'white')
    for i, t in enumerate(tiles): sheet.paste(t, ((i % cols) * cell[0], (i // cols) * cell[1]))
    sheet.save(out); return sheet

if __name__ == '__main__':
    d = sys.argv[1]; rig = Rig(d)
    if '--inspect' in sys.argv:
        print('poses:', rig.poses); print('mouth sets:', {k: v for k, v in rig.mouths.items()}); print('blinks:', rig.blinks)
        for p in rig.poses: print(' ', p, 'frames', rig.info[p]['frames'], 'mouths', len(rig.nested(p, lambda r: r in rig.mouths)), 'blinks', len(rig.nested(p, lambda r: r in rig.blinks)))
    if '--sheet' in sys.argv:
        out = sys.argv[sys.argv.index('--sheet') + 1]; contact_sheet(rig, out, tmpdir=os.path.dirname(os.path.abspath(out))); print('sheet', out)
