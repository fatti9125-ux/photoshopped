"""Minimal Adobe Animate XFL renderer: DOMDocument / library symbols -> SVG -> PNG (cairosvg).

Supports: DOMShape edges (lines, quads) with solid / linear / radial fills and solid strokes, DOMGroup,
DOMSymbolInstance (nested timelines, graphic-symbol frame sync: loop / play once / single frame), DOMBitmapInstance,
layer order, hidden + guide layers skipped, colour transform (alpha / tint multipliers), shape tweens held at the
keyframe (or interpolated when both ends have the same edge structure), classic motion tweens interpolated (matrix lerp).

usage: python3 xflrender.py <xfl dir> <symbol name | @stage> <frame> <out.png> [scale]
"""
import sys, os, re, math, base64, io, functools
import xml.etree.ElementTree as ET

NS = '{http://ns.adobe.com/xfl/2008/}'
NUM = re.compile(r'#[0-9A-Fa-f]+(?:\.[0-9A-Fa-f]+)?|-?\d+(?:\.\d+)?(?:[eE]-?\d+)?')


def tag(e): return e.tag.replace(NS, '')


def num(t):
    if t.startswith('#'):
        if '.' in t:
            a, b = t[1:].split('.'); v = int(a, 16); v = v - (1 << 32) if v >= 1 << 31 else v
            if len(a) >= 6 and int(a, 16) >= 0x800000 and len(a) <= 6: v = int(a, 16) - (1 << 24)
            return (v + int(b, 16) / (16 ** len(b))) / 20.0
        v = int(t[1:], 16); return v / 20.0
    return float(t) / 20.0


def parse_edges(s):
    """-> list of pieces; piece = [(x0,y0), [('L',(x,y)) | ('Q',(cx,cy),(x,y))]]"""
    pieces = []; cur = None; i = 0; s = re.sub(r'S\d', '', s)
    toks = re.findall(r'[!|/\[\]]|#[0-9A-Fa-f]+(?:\.[0-9A-Fa-f]+)?|-?\d+(?:\.\d+)?', s)
    k = 0
    while k < len(toks):
        t = toks[k]
        if t == '!':
            p = (num(toks[k + 1]), num(toks[k + 2])); k += 3
            if cur is None or cur[-1] != p or True:
                cur_piece = [p, []]; pieces.append(cur_piece); cur = [p]
            continue
        if t in '|/':
            p = (num(toks[k + 1]), num(toks[k + 2])); k += 3
            pieces[-1][1].append(('L', p)); continue
        if t in '[]':
            c = (num(toks[k + 1]), num(toks[k + 2])); p = (num(toks[k + 3]), num(toks[k + 4])); k += 5
            pieces[-1][1].append(('Q', c, p)); continue
        k += 1
    return [pc for pc in pieces if pc[1]]


def piece_end(pc):
    return pc[1][-1][-1]


def reverse_piece(pc):
    pts = [pc[0]] + [seg[-1] for seg in pc[1]]
    segs = []
    for i in range(len(pc[1]) - 1, -1, -1):
        seg = pc[1][i]; start = pts[i]
        segs.append(('L', start) if seg[0] == 'L' else ('Q', seg[1], start))
    return [pts[-1], segs]


def key(p): return (round(p[0], 2), round(p[1], 2))


def link(pieces):
    """join pieces into closed loops by endpoints -> list of path strings"""
    pieces = list(pieces); out = []
    by_start = {}
    for i, pc in enumerate(pieces): by_start.setdefault(key(pc[0]), []).append(i)
    used = [False] * len(pieces)
    for i in range(len(pieces)):
        if used[i]: continue
        used[i] = True; loop = [pieces[i]]; start = key(pieces[i][0]); end = key(piece_end(pieces[i]))
        guard = 0
        while end != start and guard < 100000:
            guard += 1
            nxt = next((j for j in by_start.get(end, []) if not used[j]), None)
            if nxt is None: break
            used[nxt] = True; loop.append(pieces[nxt]); end = key(piece_end(pieces[nxt]))
        d = [f'M{loop[0][0][0]:.2f} {loop[0][0][1]:.2f}']
        for pc in loop:
            for seg in pc[1]:
                if seg[0] == 'L': d.append(f'L{seg[1][0]:.2f} {seg[1][1]:.2f}')
                else: d.append(f'Q{seg[1][0]:.2f} {seg[1][1]:.2f} {seg[2][0]:.2f} {seg[2][1]:.2f}')
        d.append('Z'); out.append(''.join(d))
    return out


def piece_path(pc):
    d = [f'M{pc[0][0]:.2f} {pc[0][1]:.2f}']
    for seg in pc[1]:
        if seg[0] == 'L': d.append(f'L{seg[1][0]:.2f} {seg[1][1]:.2f}')
        else: d.append(f'Q{seg[1][0]:.2f} {seg[1][1]:.2f} {seg[2][0]:.2f} {seg[2][1]:.2f}')
    return ''.join(d)


def matrix_of(e):
    m = e.find(f'{NS}matrix/{NS}Matrix')
    if m is None: return (1, 0, 0, 1, 0, 0)
    g = lambda k, d: float(m.get(k, d))
    return (g('a', 1), g('b', 0), g('c', 0), g('d', 1), g('tx', 0), g('ty', 0))


def mat_str(m): return 'matrix(%.6f %.6f %.6f %.6f %.3f %.3f)' % m


class Doc:
    def __init__(self, root):
        self.root = root; self.syms = {}; self.media = {}; self.gid = 0; self.defs = []
        dom = ET.parse(f'{root}/DOMDocument.xml').getroot()
        self.dom = dom
        self.W = float(dom.get('width', 550)); self.H = float(dom.get('height', 400))
        for b in dom.iter(f'{NS}DOMBitmapItem'):
            self.media[b.get('name')] = b
        for inc in dom.iter(f'{NS}Include'):
            self.syms[inc.get('href')[:-4]] = None

    @functools.lru_cache(maxsize=None)
    def symbol(self, name):
        p = f'{self.root}/LIBRARY/{name}.xml'
        t = ET.parse(p).getroot()
        return t.find(f'{NS}timeline/{NS}DOMTimeline')

    @functools.lru_cache(maxsize=None)
    def bitmap_uri(self, name):
        b = self.media[name]
        dat = f"{self.root}/bin/{b.get('bitmapDataHRef')}"
        png = dat[:-4] + '.png'
        if not os.path.exists(png):
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from fladat import decode
            decode(dat).save(png)
        from PIL import Image
        im = Image.open(png)
        return 'data:image/png;base64,' + base64.b64encode(open(png, 'rb').read()).decode(), im.size

    # ---------------- timeline ----------------
    def tl_length(self, tl):
        n = 1
        for L in tl.findall(f'{NS}layers/{NS}DOMLayer'):
            for f in L.findall(f'{NS}frames/{NS}DOMFrame'):
                n = max(n, int(f.get('index')) + int(f.get('duration', 1)))
        return n

    def layer_svg(self, tl, L, frame, depth):
        frs = L.findall(f'{NS}frames/{NS}DOMFrame')
        n_tl = self.tl_length(tl)
        lf = min(frame, n_tl - 1) if getattr(self, 'extend', False) else frame
        fr = None; nxt = None
        for i, f in enumerate(frs):
            s = int(f.get('index')); d = int(f.get('duration', 1))
            if s <= lf < s + d: fr = f; nxt = frs[i + 1] if i + 1 < len(frs) else None; break
        if fr is None: return ''
        u = (lf - int(fr.get('index'))) / max(1, int(fr.get('duration', 1)))
        els = fr.find(f'{NS}elements')
        if els is None: return ''
        nels = nxt.find(f'{NS}elements') if (fr.get('tweenType') in ('motion', 'shape') and nxt is not None) else None
        out = []
        for k, e in enumerate(els):
            e2 = None
            if nels is not None and k < len(nels) and tag(nels[k]) == tag(e): e2 = nels[k]
            out.append(self.element_svg(e, frame - int(fr.get('index')), depth, e2, u))
        return '\n'.join(o for o in out if o)

    def timeline_svg(self, tl, frame, depth=0, name=''):
        out = []
        base = name.split('/')[-1]
        layers = tl.findall(f'{NS}layers/{NS}DOMLayer')
        masks = {}
        for i, L in enumerate(layers):
            if L.get('layerType') == 'mask':
                self.white += 1
                body = self.layer_svg(tl, L, frame, depth)
                self.white -= 1
                self.gid += 1; mid = f'm{self.gid}'
                self.defs.append(f'<mask id="{mid}">{body}</mask>')
                masks[i] = mid
        for i in range(len(layers) - 1, -1, -1):
            L = layers[i]
            if L.get('layerType') in ('guide', 'folder', 'mask'): continue
            if L.get('visible') == 'false' and not getattr(self, 'hidden', False): continue
            body = self.layer_svg(tl, L, frame, depth)
            if not body: continue
            sh = getattr(self, 'layer_shift', {}).get((base, L.get('name')))
            if sh: body = f'<g transform="translate({sh[0]:.3f} {sh[1]:.3f})">{body}</g>'
            p = L.get('parentLayerIndex')
            if p is not None and int(p) in masks:
                body = f'<g mask="url(#{masks[int(p)]})">{body}</g>'
            out.append(body)
        return '\n'.join(out)

    def element_svg(self, e, local_frame, depth, e2=None, u=0.0):
        t = tag(e)
        if t == 'DOMShape': return self.shape_svg(e, e2, u)
        if t == 'DOMGroup':
            mem = e.find(f'{NS}members')
            inner = '\n'.join(self.element_svg(m, local_frame, depth) for m in (mem if mem is not None else []))
            return f'<g>{inner}</g>'
        if t == 'DOMSymbolInstance':
            if depth > 30: return ''
            name = e.get('libraryItemName'); tl = self.symbol(name)
            n = self.tl_length(tl)
            first = int(e.get('firstFrame', 0)); loop = e.get('loop', 'loop')
            if e.get('symbolType') == 'graphic' or e.get('loop'):
                if loop == 'single frame': f = first
                elif loop == 'play once': f = min(n - 1, first + local_frame)
                else: f = (first + local_frame) % n
            else:
                f = (self.global_frame) % n
            fo = getattr(self, 'force', {}).get(name.split('/')[-1])
            if fo is not None: f = fo % n
            if depth == 0 and getattr(self, 'mode', None) == 'base': return ''
            m = matrix_of(e)
            if e2 is not None:
                m2 = matrix_of(e2); m = tuple(a + (b - a) * u for a, b in zip(m, m2))
            inner = self.timeline_svg(tl, f, depth + 1, name)
            col = e.find(f'{NS}color/{NS}Color'); attr = ''
            if col is not None:
                am = float(col.get('alphaMultiplier', 1)); attr = f' opacity="{am:.3f}"' if am < 1 else ''
            return f'<g transform="{mat_str(m)}"{attr}>{inner}</g>'
        if t == 'DOMBitmapInstance':
            if depth == 0 and getattr(self, 'mode', None) == 'features': return ''
            uri, (w, h) = self.bitmap_uri(e.get('libraryItemName'))
            if self.white: return f'<g transform="{mat_str(matrix_of(e))}"><rect width="{w}" height="{h}" fill="#fff"/></g>'
            return f'<g transform="{mat_str(matrix_of(e))}"><image width="{w}" height="{h}" href="{uri}"/></g>'
        return ''

    def paint(self, f):
        """fill element (SolidColor / LinearGradient / RadialGradient) -> svg paint string"""
        c = list(f)[0] if len(f) else None
        if c is None: return 'none', 1.0
        if getattr(self, 'white', 0): return '#ffffff', 1.0
        t = tag(c)
        if t == 'SolidColor':
            return c.get('color', '#000000'), float(c.get('alpha', 1))
        if t in ('LinearGradient', 'RadialGradient'):
            self.gid += 1; gid = f'g{self.gid}'
            m = matrix_of(c)
            stops = ''.join(f'<stop offset="{float(s.get("ratio", 0)):.4f}" stop-color="{s.get("color", "#000000")}" stop-opacity="{float(s.get("alpha", 1)):.3f}"/>'
                            for s in c.findall(f'{NS}GradientEntry'))
            sp = {'reflect': 'reflect', 'repeat': 'repeat'}.get(c.get('spreadMethod', ''), 'pad')
            if t == 'LinearGradient':
                self.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="-819.2" y1="0" x2="819.2" y2="0" spreadMethod="{sp}" gradientTransform="{mat_str(m)}">{stops}</linearGradient>')
            else:
                fp = float(c.get('focalPointRatio', 0)) * 819.2
                self.defs.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="819.2" fx="{fp:.2f}" fy="0" spreadMethod="{sp}" gradientTransform="{mat_str(m)}">{stops}</radialGradient>')
            return f'url(#{gid})', 1.0
        if t == 'BitmapFill':
            return '#888888', 1.0
        return '#000000', 1.0

    def lerp_pieces(self, p1, p2, u):
        if len(p1) != len(p2): return None
        L = lambda a, b: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        def asq(start, seg):
            if seg[0] == 'Q': return seg[1], seg[2]
            return ((start[0] + seg[1][0]) / 2, (start[1] + seg[1][1]) / 2), seg[1]
        out = []
        for a, b in zip(p1, p2):
            if len(a[1]) != len(b[1]): return None
            segs = []; sa = a[0]; sb = b[0]
            for x, y in zip(a[1], b[1]):
                if x[0] == y[0] == 'L': segs.append(('L', L(x[1], y[1])))
                else:
                    cx, ex = asq(sa, x); cy, ey = asq(sb, y); segs.append(('Q', L(cx, cy), L(ex, ey)))
                sa = x[-1]; sb = y[-1]
            out.append([L(a[0], b[0]), segs])
        return out

    def shape_svg(self, e, e2=None, u=0.0):
        fills = {}; strokes = {}
        for fs in e.findall(f'{NS}fills/{NS}FillStyle'): fills[fs.get('index')] = self.paint(fs)
        for ss in e.findall(f'{NS}strokes/{NS}StrokeStyle'):
            st = list(ss)[0]; f = st.find(f'{NS}fill')
            col, al = self.paint(f) if f is not None else ('#000000', 1.0)
            w = float(st.get('weight', 1))
            if st.get('solidStyle') == 'hairline': w = max(w, 0.6)
            strokes[ss.get('index')] = (col, al, w, st.get('caps', 'round'), st.get('joints', 'round'))
        fp = {k: [] for k in fills}; sp = {k: [] for k in strokes}
        eds2 = e2.findall(f'{NS}edges/{NS}Edge') if e2 is not None else None
        eds1 = e.findall(f'{NS}edges/{NS}Edge')
        if eds2 is not None and len(eds2) != len(eds1): eds2 = None
        for k, ed in enumerate(eds1):
            s = ed.get('edges')
            if not s: continue
            pcs = parse_edges(s)
            if eds2 is not None and u > 0 and eds2[k].get('edges'):
                lp = self.lerp_pieces(pcs, parse_edges(eds2[k].get('edges')), u)
                if lp is not None: pcs = lp
            f0, f1, st = ed.get('fillStyle0'), ed.get('fillStyle1'), ed.get('strokeStyle')
            for pc in pcs:
                if f1 in fp: fp[f1].append(pc)
                if f0 in fp and f0 != f1: fp[f0].append(reverse_piece(pc))
                if st in sp: sp[st].append(pc)
        out = []
        for k in sorted(fp, key=int):
            if not fp[k]: continue
            col, al = fills[k]
            d = ' '.join(link(fp[k]))
            out.append(f'<path d="{d}" fill="{col}" fill-opacity="{al:.3f}" fill-rule="evenodd" stroke="{col if col.startswith("#") else "none"}" stroke-opacity="{al:.3f}" stroke-width="0.35"/>')
        for k in sorted(sp, key=int):
            if not sp[k]: continue
            col, al, w, cap, jn = strokes[k]
            cap = {'none': 'butt', 'square': 'square'}.get(cap, 'round'); jn = {'miter': 'miter', 'bevel': 'bevel'}.get(jn, 'round')
            d = ' '.join(piece_path(pc) for pc in sp[k])
            out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-opacity="{al:.3f}" stroke-width="{w:.2f}" stroke-linecap="{cap}" stroke-linejoin="{jn}"/>')
        m = matrix_of(e)
        body = '\n'.join(out)
        return f'<g transform="{mat_str(m)}">{body}</g>' if m != (1, 0, 0, 1, 0, 0) else body

    def svg(self, what, frame, box=None):
        self.defs = []; self.gid = 0; self.white = 0; self.global_frame = frame
        if what == '@stage':
            tl = self.dom.find(f'{NS}timelines/{NS}DOMTimeline'); box = box or (0, 0, self.W, self.H)
        else:
            tl = self.symbol(what)
        body = self.timeline_svg(tl, frame, 0, what)
        if box is None: box = (-2000, -2000, 4000, 4000)
        x, y, w, h = box
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}">'
                f'<defs>{"".join(self.defs)}</defs>{body}</svg>')


def render(root, what, frame, out=None, scale=1.0, box=None, autocrop=True):
    import cairosvg
    from PIL import Image
    D = Doc(root)
    s = D.svg(what, frame, box)
    png = cairosvg.svg2png(bytestring=s.encode(), scale=scale, unsafe=True)
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    if autocrop and what != '@stage':
        bb = im.getchannel('A').getbbox()
        if bb: im = im.crop(bb)
    if out: im.save(out)
    return im


if __name__ == '__main__':
    root, what, frame, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    sc = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
    im = render(root, what, frame, out, sc)
    print(out, im.size)
