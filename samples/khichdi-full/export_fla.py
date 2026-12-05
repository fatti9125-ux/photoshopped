#!/usr/bin/env python3
"""Export the khichdi story as Adobe Animate documents (.fla), split into parts.

Every part is a self-contained .fla (Animate 2022+, 1920x1080, 30 fps):
  * Library/Rigs/<rig>/...   the original character rigs, copied symbol by symbol with their bitmaps (only what is used)
  * Library/Rigs/<rig>/Variants/...  pose copies with the mouth fixed to one shape (lip-sync), eyes shut (sleep) or the
    chair taken out (Hariprasad's seated pose). Built exactly like the renderer's overrides.
  * Library/Shots/K###     one graphic symbol per shot, in world coordinates (3840x2160 plate): background, fog,
    furniture, props, characters (talk / idle / hold poses, lip-sync keys, walks, eating lean, coughs), steam and fire
  * Library/FX, Props, BG, Text  loops (steam, smoke, flame) and painted bitmaps
  * Scene 1: the shots in order on one layer; the camera is the shot instance's transform (keys + classic tweens),
    then text, vignette and dips to black above. An empty "Audio" layer takes the part's WAV (add_audio.jsfl).

  SCR=... VO=... python3 export_fla.py [--parts 3] [--only 1]
"""
import os, sys, re, io, html, math, zlib, struct, zipfile, hashlib, shutil, subprocess, uuid, functools, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import render_full as R
from render_full import CAST, MET, FPS, OW, OH, SHOTS, TURNS
import props, props2
from fla_rig import Rig, render_pngs
from xfl2svg.util import unescape_entities

OUT = os.path.join(R.SCR, 'fla_export')
VIDEO = os.environ.get('VIDEO', os.path.join(R.SCR, 'khichdi_full_v8.mp4'))
XMLNS = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns="http://ns.adobe.com/xfl/2008/"'
STAMP = '1781000000'
STORY = R.Full()                                    # mouth visemes per role (same as the video) and painted props
NTOT = STORY.n


def xa(s): return html.escape(s, quote=True)
def fnum(v):
    s = f'{v:.4f}'.rstrip('0').rstrip('.')
    return '0' if s in ('', '-0') else s
def safe(s): return re.sub(r'[^A-Za-z0-9 _-]+', '_', s).strip()


# ---------------- Animate bitmap data (bin/*.dat) ----------------
def dat_lossless(im):
    """the inverse of fla_rig.decode_dat: 0x0503 header, premultiplied ARGB, zlib, split in 2048-byte chunks"""
    im = im.convert('RGBA'); w, h = im.size; a = np.asarray(im).astype(np.uint32)
    al = a[..., 3]; has_alpha = bool((al < 255).any())
    rgb = (a[..., :3] * al[..., None] + 127) // 255 if has_alpha else a[..., :3]
    argb = np.dstack([al, rgb[..., 0], rgb[..., 1], rgb[..., 2]]).astype(np.uint8)
    raw = zlib.compress(argb.tobytes(), 6)
    head = struct.pack('<HHHH4IBB', 0x0503, w * 4, w, h, 0, w * 20, 0, h * 20, int(has_alpha), 1)
    return head + b''.join(struct.pack('<H', len(c)) + c for c in (raw[i:i + 2048] for i in range(0, len(raw), 2048)))


# ---------------- rigs ----------------
def canon(raw): return unescape_entities(html.unescape(raw))

class RigLib:
    """one character .fla (unzipped XFL): symbol files, bitmap items, refs, mouth sets and blink symbols"""
    def __init__(self, rig):
        self.rig = rig; self.dir = os.path.join(R.FLA, rig); self.R = Rig(self.dir)
        doc = open(os.path.join(self.dir, 'DOMDocument.xml'), encoding='utf-8').read()
        self.files = {}
        for raw in re.findall(r'<Include href="([^"]*)"', doc):
            rel = html.unescape(raw); self.files[unescape_entities(rel[:-4])] = (raw, rel)
        self.bitmaps = {}
        for tag in re.findall(r'<DOMBitmapItem [^>]*>', doc):
            self.bitmaps[unescape_entities(re.search(r' name="([^"]*)"', tag).group(1))] = tag
        self.rawname = {}
        self.names = set(self.R.info) | set(self.bitmaps)
        for v in self.R.info.values():                     # refs written with escaped entities (&amp;#042) -> library names
            v['refs'] = {r if r in self.names else canon(r) for r in v['refs']}

    def ref(self, raw):
        u = unescape_entities(raw); return u if u in self.names else canon(raw)

    def xml(self, n):
        x = open(os.path.join(self.dir, 'LIBRARY', self.files[n][1]), encoding='utf-8').read()
        self.rawname[n] = re.search(r'<DOMSymbolItem\b[^>]*?\sname="([^"]*)"', x).group(1)
        return x

    def closure(self, roots):
        out, st = set(), list(roots)
        while st:
            n = st.pop()
            if n in out: continue
            out.add(n)
            if n in self.R.info: st.extend(self.R.info[n]['refs'])
        return out

    def mouth_leaves(self, pose): return sorted(self.R.nested(pose, lambda r: r in self.R.mouths))
    def blink_leaves(self, pose): return sorted(self.R.nested(pose, lambda r: r in self.R.blinks))

RIGS = {}
def riglib(rig):
    if rig not in RIGS: RIGS[rig] = RigLib(rig)
    return RIGS[rig]


# ---------------- the document ----------------
class Doc:
    def __init__(self, name):
        self.name = name; self.dir = os.path.join(OUT, name)
        shutil.rmtree(self.dir, ignore_errors=True)
        os.makedirs(os.path.join(self.dir, 'LIBRARY')); os.makedirs(os.path.join(self.dir, 'bin'))
        self.folders = set(); self.media = []; self.includes = []; self.items = {}; self._vsrc = {}; self.nid = 0; self.ndat = 0
        self.warn = set()

    def iid(self): self.nid += 1; return f'6b{self.nid:06x}-{self.nid:08x}'
    def dat(self): self.ndat += 1; return f'M {self.ndat} {STAMP}.dat'
    def _folders(self, raw):
        p = raw.split('/')[:-1]
        for k in range(1, len(p) + 1): self.folders.add('/'.join(p[:k]))

    def bitmap(self, name, im, jpeg=False, quality=90):
        """a bitmap item from a PIL image; returns its (raw) library name"""
        raw = xa(name)
        if raw in self.items: return raw
        self.items[raw] = 'bitmap'; self._folders(raw); dn = self.dat(); w, h = im.size; p = os.path.join(self.dir, 'bin', dn)
        if jpeg:
            b = io.BytesIO(); im.convert('RGB').save(b, 'JPEG', quality=quality, subsampling=0); open(p, 'wb').write(b.getvalue())
            self.media.append(f'<DOMBitmapItem name="{raw}" itemID="{self.iid()}" sourceLastImported="{STAMP}" allowSmoothing="true" quality="{quality}" '
                              f'href="{raw}" bitmapDataHRef="{dn}" frameRight="{w * 20}" frameBottom="{h * 20}" isJPEG="true"/>')
        else:
            open(p, 'wb').write(dat_lossless(im))
            self.media.append(f'<DOMBitmapItem name="{raw}" itemID="{self.iid()}" sourceLastImported="{STAMP}" allowSmoothing="true" useImportedJPEGData="false" '
                              f'compressionType="lossless" originalCompressionType="lossless" quality="90" href="{raw}" bitmapDataHRef="{dn}" '
                              f'frameRight="{w * 20}" frameBottom="{h * 20}"/>')
        return raw

    def symbol(self, name, layers_xml, stype='graphic'):
        raw = xa(name)
        self.items[raw] = 'symbol'; self._folders(raw); rel = name + '.xml'
        p = os.path.join(self.dir, 'LIBRARY', rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8').write(
            f'<DOMSymbolItem {XMLNS} name="{raw}" itemID="{self.iid()}" symbolType="{stype}" lastModified="{STAMP}">\n<timeline>\n'
            f'<DOMTimeline name="{xa(name.split("/")[-1])}">\n<layers>\n{layers_xml}\n</layers>\n</DOMTimeline>\n</timeline>\n</DOMSymbolItem>\n')
        self.includes.append(f'<Include href="{xa(rel)}" loadImmediate="false" itemID="{self.iid()}" lastModified="{STAMP}"/>')
        return raw

    def wrap(self, bmp_raw, name, m=(1, 0, 0, 1, 0, 0)):
        """a one-frame graphic symbol holding a bitmap (bitmaps take no colour effects; symbols do)"""
        raw = xa(name)
        if raw in self.items: return raw
        return self.symbol(name, layer_xml('bitmap', [(0, 1, ('bmp', bmp_raw, None, 0, 1, m, None, None), False)]))

    # ---- rig symbols ----
    def rig_items(self, rl, roots):
        pre = f'Rigs/{rl.rig}/'
        for n in rl.closure(roots):
            if n in rl.R.info:
                if pre + n in self.items.get('_rig', set()): continue
                self.items.setdefault('_rig', set()).add(pre + n)
                raw, rel = rl.files[n]; x = rl.xml(n)
                x = re.sub(r'(<DOMSymbolItem\b[^>]*?\sname=")', lambda m: m.group(1) + pre, x, count=1)
                x = re.sub(r'(<DOMSymbolItem\b[^>]*?\sitemID=")[^"]*', lambda m: m.group(1) + self.iid(), x, count=1)
                x = x.replace('libraryItemName="', 'libraryItemName="' + pre)
                p = os.path.join(self.dir, 'LIBRARY', 'Rigs', rl.rig, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
                open(p, 'w', encoding='utf-8').write(x)
                self.includes.append(f'<Include href="{pre}{raw}" loadImmediate="false" itemID="{self.iid()}" lastModified="{STAMP}"/>')
                self._folders(pre + rl.rawname[n]); self.items[pre + rl.rawname[n]] = 'symbol'
            elif n in rl.bitmaps:
                if pre + n in self.items.get('_rig', set()): continue
                self.items.setdefault('_rig', set()).add(pre + n)
                tag = rl.bitmaps[n]; old = re.search(r'bitmapDataHRef="([^"]*)"', tag).group(1); dn = self.dat()
                shutil.copy(os.path.join(rl.dir, 'bin', old), os.path.join(self.dir, 'bin', dn))
                tag = re.sub(r' name="', ' name="' + pre, tag, count=1); tag = re.sub(r' href="', ' href="' + pre, tag, count=1)
                tag = re.sub(r'itemID="[^"]*"', f'itemID="{self.iid()}"', tag); tag = tag.replace(f'bitmapDataHRef="{old}"', f'bitmapDataHRef="{dn}"')
                tag = re.sub(r'\ssourceExternalFilepath="[^"]*"', '', tag)
                self.media.append(tag); self._folders(re.search(r' name="([^"]*)"', tag).group(1))
            else:
                self.warn.add(f'{rl.rig}: {n} is neither a symbol nor a bitmap')

    def pose(self, rig, pose, mouth=None, sleep=False):
        """library name of a pose: the rig's own symbol, or a variant (chair hidden / mouth shape / eyes shut)"""
        rl = riglib(rig); base, hide = R.split_pose(pose); self.rig_items(rl, [base])
        ov = {}
        if mouth is not None or sleep:
            for m in rl.mouth_leaves(base): ks = rl.R.mouths[m]; ov[m] = ks[min(mouth or 0, len(ks) - 1)]
        if sleep:
            for b in rl.blink_leaves(base): ov[b] = rl.R.blinks[b]['closed']
        if not ov and not hide: return f'Rigs/{rig}/' + rl.rawname[base]
        tag = ' '.join(x for x in (('nochair' if hide else ''), ('sleep' if sleep else (f'm{mouth}' if ov else ''))) if x)
        return self.variant(rl, base, ov, hide, tag)

    def variant(self, rl, base, ov, drop, tag):
        pre = f'Rigs/{rl.rig}/'; vname = lambda n: f'{pre}Variants/{safe(n)} {tag}'
        key = vname(base)
        if key in self.items: return key
        memo = {}
        def reaches(n):
            if n in memo: return memo[n]
            memo[n] = False; refs = rl.R.info.get(n, {}).get('refs', ())
            memo[n] = any(c in ov or reaches(c) or any(c.startswith(d) for d in drop) for c in refs); return memo[n]
        D = [n for n in rl.closure([base]) if n in rl.R.info and reaches(n)] + ([base] if base not in memo else [])
        D = list(dict.fromkeys(D))
        for n in D:
            if vname(n) in self.items:   # shared by another pose's variant with the same tag
                assert self._vsrc.get(vname(n)) == (rl.rig, n), f'variant name clash: {vname(n)}'
                continue
            self._vsrc[vname(n)] = (rl.rig, n)
            x = rl.xml(n)
            if drop:
                def kill(m):
                    ref = rl.ref(m.group(1)); return '' if any(ref.startswith(d) for d in drop) else m.group(0)
                x = re.sub(r'<DOMSymbolInstance\b[^>]*?libraryItemName="([^"]*)"[^>]*?(?:/>|>.*?</DOMSymbolInstance>)', kill, x, flags=re.S)
            def fix(m):
                t = m.group(0); rawref = re.search(r'libraryItemName="([^"]*)"', t).group(1); ref = rl.ref(rawref)
                new = xa(vname(ref)) if ref in D else pre + rawref
                t = t.replace(f'libraryItemName="{rawref}"', f'libraryItemName="{new}"', 1)
                if ref in ov:
                    t = re.sub(r'\s(?:loop|firstFrame|lastFrame)="[^"]*"', '', t)
                    t = t.replace(f'libraryItemName="{new}"', f'libraryItemName="{new}" loop="single frame" firstFrame="{ov[ref]}"', 1)
                return t
            x = re.sub(r'<DOM(?:Symbol|Bitmap)Instance\b[^>]*>', fix, x)
            x = re.sub(r'(<DOMSymbolItem\b[^>]*?\sname=")[^"]*', lambda m: m.group(1) + xa(vname(n)), x, count=1)
            x = re.sub(r'(<DOMSymbolItem\b[^>]*?\sitemID=")[^"]*', lambda m: m.group(1) + self.iid(), x, count=1)
            rel = vname(n) + '.xml'; p = os.path.join(self.dir, 'LIBRARY', rel); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(x)
            self.includes.append(f'<Include href="{xa(rel)}" loadImmediate="false" itemID="{self.iid()}" lastModified="{STAMP}"/>')
            self.items[vname(n)] = 'symbol'; self._folders(vname(n))
        return key

    # ---- write ----
    def write(self, scene_layers, nframes):
        hrefs = [canon(re.search(r'href="([^"]*)"', i).group(1)) for i in self.includes]
        dup = {h for h in hrefs if hrefs.count(h) > 1}
        assert not dup, f'duplicate library symbols: {sorted(dup)[:5]}'
        folders = ''.join(f'<DOMFolderItem name="{f}" itemID="{self.iid()}"/>\n' for f in sorted(self.folders))
        doc = (f'<DOMDocument {XMLNS} backgroundColor="#000000" width="1920" height="1080" frameRate="30" currentTimeline="1" xflVersion="22.02" '
               f'creatorInfo="Adobe Animate" platform="Windows" versionInfo="Saved by Animate Windows 22.0 build 191" majorVersion="22" buildNumber="191" '
               f'nextSceneIdentifier="2" playOptionsPlayLoop="false" playOptionsPlayPages="false" playOptionsPlayFrameActions="false" '
               f'filetypeGUID="DD0DDBBF-5BEF-45B2-9F24-A3048D2A676F" fileGUID="{uuid.uuid4().hex.upper()}">\n'
               f'<folders>\n{folders}</folders>\n<media>\n' + '\n'.join(self.media) + '\n</media>\n<symbols>\n' + '\n'.join(self.includes) +
               f'\n</symbols>\n<timelines>\n<DOMTimeline name="Scene 1">\n<layers>\n{scene_layers}\n</layers>\n</DOMTimeline>\n</timelines>\n</DOMDocument>\n')
        open(os.path.join(self.dir, 'DOMDocument.xml'), 'w', encoding='utf-8').write(doc)
        tpl = os.path.join(R.FLA, 'young_boy')
        ps = open(os.path.join(tpl, 'PublishSettings.xml'), encoding='utf-8').read().replace('young boy', self.name).replace('young_boy', self.name)
        open(os.path.join(self.dir, 'PublishSettings.xml'), 'w', encoding='utf-8').write(ps)
        open(os.path.join(self.dir, 'MobileSettings.xml'), 'w').close()
        os.makedirs(os.path.join(self.dir, 'META-INF'), exist_ok=True); open(os.path.join(self.dir, 'META-INF', 'metadata.xml'), 'w').close()
        open(os.path.join(self.dir, 'mimetype'), 'w').write('application/vnd.adobe.xfl')
        open(os.path.join(self.dir, self.name + '.xfl'), 'w').write('PROXY-CS5')

    def zip(self, path):
        with zipfile.ZipFile(path, 'w') as z:
            z.write(os.path.join(self.dir, 'mimetype'), 'mimetype', zipfile.ZIP_STORED)
            for root, _, files in os.walk(self.dir):
                for f in sorted(files):
                    p = os.path.join(root, f); rel = os.path.relpath(p, self.dir).replace(os.sep, '/')
                    if rel == 'mimetype': continue
                    z.write(p, rel, zipfile.ZIP_STORED if rel.startswith('bin/') else zipfile.ZIP_DEFLATED)


# ---------------- timeline XML ----------------
# a state is None (empty) or (kind, item, loop, firstFrame, nframes, matrix6, colour4 | None, transformation point | None)
# kind: 'sym' (graphic instance) / 'bmp' (bitmap instance) / 'rect' (item = (x0, y0, x1, y1) filled shape, for masks)
def el_xml(s):
    kind, item, loop, ff, nfr, m, col, tp = s
    if kind == 'rect':
        x0, y0, x1, y1 = (int(round(v * 20)) for v in item)
        return (f'<DOMShape><fills><FillStyle index="1"><SolidColor color="#000000"/></FillStyle></fills><edges>'
                f'<Edge fillStyle1="1" edges="!{x0} {y0}|{x1} {y0}!{x1} {y0}|{x1} {y1}!{x1} {y1}|{x0} {y1}!{x0} {y1}|{x0} {y0}"/></edges></DOMShape>')
    a, b, c, d, tx, ty = m
    mx = ' '.join(f'{k}="{fnum(v)}"' for k, v, dflt in (('a', a, 1), ('b', b, 0), ('c', c, 0), ('d', d, 1), ('tx', tx, 0), ('ty', ty, 0)) if abs(v - dflt) > 1e-6)
    inner = f'<matrix><Matrix {mx}/></matrix>' if mx else '<matrix><Matrix/></matrix>'
    if kind == 'bmp': return f'<DOMBitmapInstance libraryItemName="{item}">{inner}</DOMBitmapInstance>'
    if tp: inner += f'<transformationPoint><Point x="{fnum(tp[0])}" y="{fnum(tp[1])}"/></transformationPoint>'
    if col:
        cs = ' '.join(f'{k}="{fnum(v)}"' for k, v in zip(('redMultiplier', 'greenMultiplier', 'blueMultiplier', 'alphaMultiplier'), col) if abs(v - 1) > 1e-4)
        if cs: inner += f'<color><Color {cs}/></color>'
    ffs = f' firstFrame="{ff}"' if ff else ''
    return f'<DOMSymbolInstance libraryItemName="{item}" symbolType="graphic" loop="{loop}"{ffs}>{inner}</DOMSymbolInstance>'

LCOL = ['#4FFF4F', '#FF4FFF', '#4FFFFF', '#FF800A', '#9933CC', '#00FFFF', '#FF00FF', '#808080']
def layer_xml(name, keys, extra='', n=[0]):
    n[0] += 1; fr = []
    for start, dur, st, tw in keys:
        if isinstance(st, list): els = ''.join(el_xml(s) for s in st)
        else: els = el_xml(st) if st else ''
        tws = ' tweenType="motion" motionTweenSnap="true" keyMode="22017"' if tw else ' keyMode="9728"'
        fr.append(f'<DOMFrame index="{start}" duration="{dur}"{tws}><elements>{els}</elements></DOMFrame>')
    return f'<DOMLayer name="{xa(name)}" color="{LCOL[n[0] % len(LCOL)]}"{extra}><frames>\n' + '\n'.join(fr) + '\n</frames></DOMLayer>'

def vec(s):
    return np.array(list(s[5]) + list(s[6] or (1, 1, 1, 1)), np.float64)
def ident(p, q): return p[0] == q[0] and p[1] == q[1] and p[2] == q[2] and p[7] == q[7] and (p[6] is None) == (q[6] is None) and p[0] != 'rect'
def cont(p, q):
    if p[2] == 'single frame': return q[3] == p[3]
    if p[2] == 'loop': return q[3] == (p[3] + 1) % p[4]
    if p[2] == 'play once': return q[3] == p[3] + 1
    return True

def compress(st, tol=0.5, maxseg=90):
    """per-frame states -> keyframes (start, duration, state, classic tween?) with linear classic tweens where the
    transform / colour moves along a straight line"""
    n = len(st); keys = []; i = 0
    TOL = np.array([0.002] * 4 + [tol] * 2 + [0.01] * 4)
    V = [vec(s) if s and s[0] != 'rect' else None for s in st]
    def close(u, v): return u is None and v is None or (u is not None and v is not None and (np.abs(u - v) <= TOL).all())
    def linear(k, m):
        d = V[m] - V[k]
        for j in range(k + 1, m):
            if not (np.abs(V[j] - (V[k] + d * (j - k) / (m - k))) <= TOL).all(): return False
        return True
    while i < n:
        s = st[i]
        if s is None:
            j = i
            while j < n and st[j] is None: j += 1
            keys.append((i, j - i, None, False)); i = j; continue
        if s[0] == 'rect':
            j = i
            while j + 1 < n and st[j + 1] == s: j += 1
            keys.append((i, j - i + 1, s, False)); i = j + 1; continue
        e = i
        while e + 1 < n and st[e + 1] is not None and ident(s, st[e + 1]) and cont(st[e], st[e + 1]): e += 1
        k = i
        while k <= e:
            m = k
            while m + 1 <= e and close(V[m + 1], V[k]): m += 1
            if m > k or k == e:
                keys.append((k, m - k + 1, st[k], False)); k = m + 1; continue
            m = k + 1
            while m + 1 <= e and m + 1 - k <= maxseg and linear(k, m + 1): m += 1
            keys.append((k, m - k, st[k], True)); k = m
            if k == e: keys.append((k, 1, st[k], False)); k += 1
        i = e + 1
    return keys


# ---------------- geometry ----------------
def M(a=1, b=0, c=0, d=1, tx=0, ty=0): return np.array([[a, c, tx], [b, d, ty], [0, 0, 1]], np.float64)
def m6(A): return (A[0, 0], A[1, 0], A[0, 1], A[1, 1], A[0, 2], A[1, 2])
def rot_about(px, py, deg):
    """PIL-style rotation (counter-clockwise on screen) by deg about (px, py)"""
    r = math.radians(deg); cs, sn = math.cos(r), math.sin(r)
    return M(tx=px, ty=py) @ M(cs, -sn, sn, cs) @ M(tx=-px, ty=-py)
def img_place(x, y, w_world, im):
    """bottom-centre placement of an image drawn at im.width px for w_world world px"""
    k = w_world / im.width; return m6(M(k, 0, 0, k, x - w_world / 2, y - im.height * k))


# ---------------- painted assets ----------------
@functools.lru_cache(maxsize=None)
def soft_ellipse(col=(40, 25, 12), alpha=80):
    im = Image.new('RGBA', (300, 80), col + (0,)); m = Image.new('L', (300, 80), 0)
    ImageDraw.Draw(m).ellipse([25, 15, 275, 65], fill=alpha); im.putalpha(m.filter(ImageFilter.GaussianBlur(7))); return im
SH_BOX = (25, 15, 275, 65)
def ellipse_m(x0, y0, x1, y1):
    sx, sy = (x1 - x0) / (SH_BOX[2] - SH_BOX[0]), (y1 - y0) / (SH_BOX[3] - SH_BOX[1])
    return m6(M(sx, 0, 0, sy, x0 - SH_BOX[0] * sx, y0 - SH_BOX[1] * sy))

PROP_RES = {'plate': 800, 'plate_burnt': 800, 'plate_empty': 800, 'katori': 360, 'katori_stack': 400, 'dabba': 560, 'paneer': 560, 'dibbi': 320,
            'money20': 320, 'money50': 320, 'kadhai_static': 1000, 'kadhai_burnt': 1000, 'masala_bowl': 480, 'chowki': 700,
            'sack_bajra': 700, 'sack_ghee': 700}
@functools.lru_cache(maxsize=None)
def prop_im(kind):
    if kind == 'phone':
        im = Image.new('RGBA', (40, 72), (0, 0, 0, 0)); ImageDraw.Draw(im).rounded_rectangle([1, 1, 38, 70], radius=7, fill=(30, 32, 40, 255), outline=(10, 10, 12, 255), width=2)
        return im
    return STORY.prop_image(kind, PROP_RES.get(kind, 600)).convert('RGBA')

def fx_frames_steam(spread=60.0, smoke=False):
    """one steam (or black smoke) loop: 43 frames at 15 fps, world px, the source at (0, 0)"""
    Z = 0.5; frames = []
    for i in range(43):
        t = i / 15.0; c = Image.new('RGBA', (OW, OH), (0, 0, 0, 0))
        c = STORY.add_steam(c, t, [(1920, 2000, spread)], 0, 0, Z)
        if smoke:
            r, g, b, al = c.split()
            c = Image.merge('RGBA', (r.point(lambda v: v * 0.30), g.point(lambda v: v * 0.28), b.point(lambda v: v * 0.27), al.point(lambda v: min(255, v * 2.6))))
        frames.append(c)
    bb = [f.getchannel('A').getbbox() for f in frames]; bb = [b for b in bb if b]
    box = (min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb))
    return [f.crop(box) for f in frames], m6(M(1 / Z, 0, 0, 1 / Z, (box[0] - 960) / Z, (box[1] - 1000) / Z)), 2

def fx_frames_flame():
    """fire tongues for w = 100 world px: 21 frames (one flicker period at 30 fps), the source at (0, 0)"""
    frames = []
    for i in range(21):
        c = Image.new('RGBA', (640, 640), (0, 0, 0, 0)); c = STORY.add_flame(c, i / 30.0, (320, 520, 200), 0, 0, 1.0); frames.append(c)
    bb = [f.getchannel('A').getbbox() for f in frames]; box = (min(b[0] for b in bb), min(b[1] for b in bb), max(b[2] for b in bb), max(b[3] for b in bb))
    return [f.crop(box) for f in frames], m6(M(0.5, 0, 0, 0.5, (box[0] - 320) * 0.5, (box[1] - 520) * 0.5)), 1

@functools.lru_cache(maxsize=1)
def fog_field():
    """the renderer's drifting fog noise (world grid, 1 cell = 4 world px)"""
    rng = np.random.default_rng(5); n = rng.random((60, 240)).astype(np.float32)
    n = np.array(Image.fromarray((n * 255).astype(np.uint8)).resize((1920, 540), Image.BICUBIC).filter(ImageFilter.GaussianBlur(18)), np.float32) / 255
    n = np.clip((n - 0.30) * 2.4, 0, 1); return np.hstack([n, n])

class Assets:
    """library items shared by the shots of one document"""
    def __init__(self, doc): self.doc = doc; self._fx = {}

    def fx_sym(self, kind):
        if kind in self._fx: return self._fx[kind]
        frames, m, hold = fx_frames_flame() if kind == 'flame' else fx_frames_steam(60.0 if kind == 'steam' else 150.0, kind == 'smoke')
        keys = []
        for i, f in enumerate(frames):
            b = self.doc.bitmap(f'FX/{kind}/{kind}_{i:02d}', f); keys.append((i * hold, hold, ('bmp', b, None, 0, 1, m, None, None), False))
        self._fx[kind] = (self.doc.symbol(f"FX/{kind}", layer_xml(kind, keys)), len(frames) * hold); return self._fx[kind]

    def fx(self, kind, x, y, scale, seed):
        """a looping FX instance as a static state"""
        it, n = self.fx_sym(kind); off = zlib.crc32(f'{seed}'.encode()) % n
        return ('sym', it, 'loop', off, n, m6(M(scale, 0, 0, scale, x, y)), None, None)

    def shadow(self): return self.doc.bitmap('FX/shadow', soft_ellipse())
    def prop(self, kind):
        return self.doc.bitmap(f'Props/{kind}', prop_im(kind)), prop_im(kind)
    def bg(self, name):
        return self.doc.bitmap(f'BG/{name}', STORY.bg(name), jpeg=True)


# ---------------- states of one element over a shot ----------------
def ensure_state_png(rig, pose, pf):
    for mo in range(6):
        for e in ('open', 'half', 'closed'):
            p = R.state_png(rig, pose, pf, mo, e)
            if os.path.exists(p): return p
    p = R.state_png(rig, pose, pf, 0, 'open'); base, hide = R.split_pose(pose); m = MET[f'{rig}|{pose}']; rr = riglib(rig).R
    rr.hide = hide; svg = rr.svg(base, pf, scale=m['scale'], size=tuple(m['size']), origin=tuple(m['origin'])); rr.hide = ()
    render_pngs([(svg, p)], *m['size']); return p

class ShotBuilder:
    def __init__(self, doc, assets, sh, F0, n):
        self.doc, self.A, self.sh, self.F0, self.n = doc, assets, sh, F0, n
        self.tracks = []                      # (z, order, name, states, mask rect | None)
        self.order = 0

    def add(self, z, name, states, mask=None):
        self.order += 1; self.tracks.append((z, self.order, name, states, mask))
    def static(self, z, name, st): self.add(z, name, [st] * self.n)

    def times(self): return [((self.F0 + i), (self.F0 + i) / FPS) for i in range(self.n)]

    # ---- people ----
    def actor(self, a):
        z = a.get('z', a['floor']); c = CAST[a['role']]; role = a['role']
        seq = STORY.mouths.get(role)
        act, shadow, held, steam_h, overlay, phone, steam_rel = ([None] * self.n for _ in range(7))
        mask_rect = None
        for i, (F, t) in enumerate(self.times()):
            b = R.live(a, t)
            if b is None: continue
            if b['mode'] == 'lie':
                act[i] = self.lying(b, F, t); continue
            rig, pose, pf, mouth, eye = R.actor_state(STORY, b, F, t)
            idle, talk_ = R.poses_of(b)
            hold_pose = c.get('hold', (None,))[0]
            single = 'freeze' in b or (b['mode'] == 'stand' and 'hold' in c and R.holding(b, t) is not None)
            use_mouth = seq is not None and pose in (talk_, hold_pose)
            item = self.doc.pose(rig, pose, mouth=R.mouth_key(seq, F) if use_mouth else None)
            mt = MET[f'{rig}|{pose}']; sc = mt['scale']; ox, oy = mt['origin']; ax, ay = mt['anchor']; W = mt['size'][0]
            k = R.kpx(b, pose); flip = R.facing(b) != c['native']; H = b['H']
            X_, Yf = b['x'] + b.get('dx', 0), R.feet_y(b)
            ang, ddx, ddy = 0.0, 0.0, 0.0; fwd = 1 if R.facing(b) == 'right' else -1
            if b.get('cough'):
                for c0 in R.COUGHS:
                    for dt in R.COUGH_DT:
                        u = (t - c0 - dt) / 0.32
                        if 0 <= u < 1: j = math.sin(math.pi * u) ** 2; ang -= fwd * 1.4 * j; ddy += 0.003 * H * j
            if b.get('_walking') and b['mode'] not in ('walk', 'cycle'): ddy -= abs(math.sin(t * math.pi * 2.2)) * 0.018 * H
            if 'eat_at' in b and b['eat_at'][0] <= t < b['eat_at'][1]: ang -= fwd * 3.0 * abs(math.sin((t - b['eat_at'][0]) * 2.5))
            if b.get('eat'):
                ph_ = (t + zlib.crc32(role.encode()) % 7 * 0.37) % 3.4
                j = math.sin(math.pi * min(1.0, ph_ / 1.0)) if ph_ < 1.0 else 0.0; ang -= fwd * 4.0 * j; ddy += 0.006 * H * j
            S_ = k * sc
            if not flip: base = M(S_, 0, 0, S_, X_ + ddx + k * (ox - ax), Yf + ddy + k * (oy - ay))
            else: base = M(-S_, 0, 0, S_, X_ + ddx + k * (ax - ox), Yf + ddy + k * (oy - ay))
            A_ = rot_about(X_, b['floor'], ang) @ base if ang else base
            col = tuple(b['tint']) + (1.0,) if b.get('tint') else None
            tp = ((ax - ox) / sc, (ay - oy) / sc)
            st = ('sym', item, 'single frame' if single else 'loop', pf, mt['frames'], m6(A_), col, tp)
            act[i] = st
            if b.get('shadow', True):
                rx = H * 0.2; shadow[i] = ('bmp', self.A.shadow(), None, 0, 1, ellipse_m(X_ - rx, b['floor'] - rx * 0.16, X_ + rx, b['floor'] + rx * 0.16), None, None)
            hp = R.holding(b, t)
            Lw = X_ + ddx - (W - ax if flip else ax) * k; Tw = Yf + ddy - ay * k
            if hp and 'hold' in c and pose == c['hold'][0]:
                px, py, rc = R.palm_grip(ensure_state_png(rig, pose, pf), c['native'])
                if flip: px = W - px; rc = (W - rc[2], rc[1], W - rc[0], rc[3])
                wx, wy = Lw + px * k, Tw + py * k
                held[i], steam_h[i] = self.prop_state(hp['kind'], wx, wy + hp.get('sink', 0.022) * H, hp.get('w', 0.10) * H, hp.get('steam'), role)
                if not ang and hp.get('w', 0.10) <= 0.11:
                    overlay[i] = st; mask_rect = mask_rect or (Lw + rc[0] * k, Tw + rc[1] * k, Lw + rc[2] * k, Tw + rc[3] * k)
            elif hp:
                hold = dict(dict(fx=0.17, fy=0.50), **hp); sg = (1 if c['native'] == 'right' else -1) * (1 if R.facing(b) == c['native'] else -1)
                x = X_ + hold['fx'] * H * sg; y = Yf - hold['fy'] * H
                held[i], steam_h[i] = self.prop_state(hold['kind'], x, y + hold['w'] * H * 0.30, hold['w'] * H, hold.get('steam'), role)
            if b.get('phone'):
                hb, _ = R.boxes(b); px = hb[2] if R.facing(b) == 'left' else hb[0]; py = (hb[1] + hb[3]) / 2
                im = prop_im('phone'); kk = 0.035 * H / im.width
                phone[i] = ('bmp', self.A.prop('phone')[0], None, 0, 1, m6(M(kk, 0, 0, kk, px - 0.0175 * H, py - 0.0325 * H)), None, None)
            if 'steam_rel' in b:
                fx_, fy_ = b['steam_rel']; sg = -1 if flip else 1
                steam_rel[i] = self.A.fx('steam', X_ + fx_ * H * sg, b['floor'] + fy_ * H, 1.0, role)
        clip = None
        if a.get('clip_y') is not None and a['mode'] != 'tablesit':
            clip = (a['x'] - 1.5 * a['H'], -400, a['x'] + 1.5 * a['H'], a['clip_y'])
        self.add(z, f'{role} shadow', shadow)
        self.add(z, role, act, mask=clip)
        self.add(z, f'{role} holds', held)
        if mask_rect: self.add(z, f'{role} fingers', overlay, mask=mask_rect)
        self.add(z, f'{role} steam', steam_h)
        self.add(z, f'{role} phone', phone)
        self.add(z, f'{role} steam2', steam_rel)

    def lying(self, b, F, t):
        rig, pose, pf, mouth, eye = R.actor_state(STORY, b, F, t); c = CAST[b['role']]; mt = MET[f'{rig}|{pose}']
        item = self.doc.pose(rig, pose, sleep=bool(b.get('sleep')))
        sc = mt['scale']; ox, oy = mt['origin']; ax, ay = mt['anchor']; W0 = mt['size'][0]; hb = mt['head']
        hx, hy = ax + (hb[0] + hb[2]) / 2, ay + (hb[1] + hb[3]) / 2
        A_ = M(sc, 0, 0, sc, ox, oy)                                        # symbol -> pose image px
        if c['native'] == 'left': A_ = M(-1, 0, 0, 1, W0, 0) @ A_; hx = W0 - hx
        A_ = M(0, -1, 1, 0, 0, W0) @ A_; hx, hy = hy, W0 - hx                # PIL rotate(90, expand): (x, y) -> (y, W0 - x)
        s = R.kpx(b, pose); A_ = M(s, 0, 0, s, b['x'] - hx * s, b['floor'] - hy * s) @ A_
        col = tuple(b['tint']) + (1.0,) if b.get('tint') else None
        return ('sym', item, 'single frame', 0, mt['frames'], m6(A_), col, None)

    def quilt(self, a):
        q = a['quilt']; H = a['H']; xa_, xb = a['x'] + 0.10 * H, q['x1']; yb = a['floor'] + 0.16 * H; top = []
        for u in np.linspace(0, 1, 40):
            lift = 0.10 + 0.06 * math.sin(math.pi * min(1.0, u * 1.6)) ** 1.5 + 0.03 * math.exp(-((u - 0.82) / 0.08) ** 2)
            top.append((xa_ + (xb - xa_) * u, a['floor'] - lift * H))
        poly = [(xa_ - 0.02 * H, a['floor'] + 0.02 * H)] + top + [(xb + 0.03 * H, a['floor'] - 0.02 * H), (xb + 0.05 * H, yb), (xa_ - 0.03 * H, yb)]
        x0, y0 = int(min(p[0] for p in poly)) - 20, int(min(p[1] for p in poly)) - 20; x1, y1 = int(max(p[0] for p in poly)) + 20, int(max(p[1] for p in poly)) + 20
        lay = Image.new('RGBA', (x1 - x0, y1 - y0), (0, 0, 0, 0)); d = ImageDraw.Draw(lay, 'RGBA'); P = lambda x, y: (x - x0, y - y0); lw = max(2, int(0.005 * H))
        col = np.array(q['color'], np.float32) * (np.array(a['tint']) if a.get('tint') else 1)
        d.polygon([P(*p) for p in poly], fill=tuple(int(v) for v in col) + (255,), outline=(40, 12, 14, 255), width=lw)
        d.line([P(x, y + 0.02 * H) for x, y in top[2:-2]], fill=tuple(int(min(255, v * 1.25 + 20)) for v in col) + (140,), width=max(2, int(0.02 * H)), joint='curve')
        d.polygon([P(xa_ - 0.03 * H, a['floor'] + 0.05 * H), P(xb + 0.045 * H, a['floor'] + 0.05 * H), P(xb + 0.05 * H, yb), P(xa_ - 0.03 * H, yb)], fill=(0, 0, 0, 55))
        r_ = max(1.5, 0.008 * H)
        for u in np.linspace(0.06, 0.96, 12):
            for v in (0.35, 0.7):
                xx, yy = P(xa_ + (xb - xa_) * u, a['floor'] - 0.06 * H + v * 0.2 * H); d.ellipse([xx - r_, yy - r_, xx + r_, yy + r_], fill=q['trim'] + (220,))
        d.line([P(xa_ - 0.03 * H, yb - 0.012 * H), P(xb + 0.05 * H, yb - 0.012 * H)], fill=q['trim'] + (255,), width=max(2, int(0.012 * H)))
        key = hashlib.md5(lay.tobytes()).hexdigest()[:8]
        self.static(a.get('z', a['floor']) + 0.5, f'{a["role"]} razai', ('bmp', self.doc.bitmap(f'Props/razai_{key}', lay), None, 0, 1, m6(M(tx=x0, ty=y0)), None, None))

    # ---- things ----
    def prop_state(self, kind, x, y, w, steam, seed):
        it, im = self.A.prop(kind); st = ('bmp', it, None, 0, 1, img_place(x, y, w, im), None, None)
        sm = None
        if steam or kind in ('plate', 'katori', 'dabba'):
            sm = self.A.fx('steam', x, y - w * 0.25, 0.6 if kind in ('plate', 'katori') else 1.0, f'{seed}{kind}')
        return st, sm

    def prop(self, a):
        z = a.get('z', a['floor']); pst, shs, sms = [None] * self.n, [None] * self.n, [None] * self.n
        for i, (F, t) in enumerate(self.times()):
            if 'vis' in a and not (a['vis'][0] <= t < a['vis'][1]): continue
            x, y = (R.path_xy(a['path'], t) if 'path' in a else (a['x'], a['floor']))
            pst[i], sms[i] = self.prop_state(a['kind'], x, y, a['w'], a.get('steam'), f'{a["kind"]}{a["x"]}')
            if a.get('shadow', True) and not a['kind'].startswith('money'):
                im = prop_im(a['kind']); h = im.height * a['w'] / im.width; L, T = x - a['w'] / 2, y - h
                shs[i] = ('bmp', self.A.shadow(), None, 0, 1, ellipse_m(L + a['w'] * 0.06, T + h * 0.82, L + a['w'] * 0.94, T + h * 1.04), None, None)
        self.add(z, f'{a["kind"]} shadow', shs); self.add(z, a['kind'], pst); self.add(z, f'{a["kind"]} steam', sms)

    def world_image(self, a, im, wx, wy, name):
        key = hashlib.md5(im.tobytes()).hexdigest()[:8]
        self.static(a.get('z', a['floor']), name, ('bmp', self.doc.bitmap(f'Props/{name}_{key}', im), None, 0, 1,
                                                  m6(M(1 / R.WSS, 0, 0, 1 / R.WSS, wx, wy)), None, None))

    def chulha(self, a):
        z = a.get('z', a['floor']); w = a['w']; x, fl = a['x'], a['floor']
        im, ox, chh, logs = STORY.chulha_img(int(round(w * 2))); iw, ih = im.width / 2, chh / 2; L, T = x - iw / 2, fl - ih
        self.static(z, 'chulha shadow', ('bmp', self.A.shadow(), None, 0, 1, ellipse_m(L + iw * 0.1, T + ih * 0.88, L + iw * 0.9, T + ih * 1.08), None, None))
        self.static(z, 'fire', self.A.fx('flame', x, fl - w * 0.50, w * 0.40 / 100, 'c1'))
        self.static(z, 'chulha', ('bmp', self.doc.bitmap(f'Props/chulha_{im.width}', im), None, 0, 1, m6(M(0.5, 0, 0, 0.5, L, T)), None, None))
        self.static(z, 'logs', ('bmp', self.doc.bitmap(f'Props/logs_{logs.width}', logs), None, 0, 1,
                                m6(M(0.5, 0, 0, 0.5, x - 0.45 * logs.width / 2, fl - 0.7 * logs.height / 2)), None, None))
        self.static(z, 'fire front', self.A.fx('flame', x + w * 0.02, fl - w * 0.04, w * 0.34 / 100, 'c2'))
        kw = w * 0.78; kind = 'kadhai_burnt' if a.get('burnt') else 'kadhai_static'; it, kim = self.A.prop(kind); kk = kw / kim.width
        self.static(z, 'kadhai', ('bmp', it, None, 0, 1, m6(M(kk, 0, 0, kk, x - kw / 2, fl - w * 0.58 - kim.height * kk * 0.55)), None, None))
        self.static(z, 'steam', self.A.fx('smoke' if a.get('burnt') else 'steam', x, fl - w * 0.75, 1.0, 'ch'))

    def hearth(self, a):
        z = a.get('z', a['floor'])
        for j, (hx, hy) in enumerate(a['holes']): self.static(z, 'fire', self.A.fx('flame', hx, hy, a['fw'] / 100, f'h{j}'))
        kx, ky, kw = a['kadhai']; kind = 'kadhai_burnt' if a.get('burnt') else 'kadhai_static'; it, kim = self.A.prop(kind)
        self.static(z, 'kadhai', ('bmp', it, None, 0, 1, img_place(kx, ky, kw, kim), None, None))
        self.static(z, 'steam', self.A.fx('smoke' if a.get('burnt') else 'steam', kx, ky - kw * 0.35, 1.0, 'hk'))

    def occluder(self, a):
        bx0, by0, bx1, by1 = a['box']; crop = STORY.bg(self.sh['bg']).crop((bx0, by0, bx1, by1)).convert('RGBA')
        self.static(a.get('z', a['floor']), 'occluder', ('bmp', self.doc.bitmap(f'Props/occluder_{self.sh["bg"]}_{bx0}_{by0}', crop), None, 0, 1, m6(M(tx=bx0, ty=by0)), None, None))

    # ---- the set ----
    def fog(self, band, li):
        t0 = self.F0 / FPS; sp = 26 + 14 * li; start = (t0 * sp + 900 * li) % 3840
        c0 = int(start / 4); n = fog_field()[:, c0:c0 + 1500]
        yw = (np.arange(540) + 0.5) * 4; bk = np.exp(-((yw - band['y']) / band['th']) ** 2)[:, None]
        al = (n * 0.75 + 0.25) * bk * band['a']
        lay = np.dstack([np.full(al.shape, 236), np.full(al.shape, 240), np.full(al.shape, 246), al * 255]).clip(0, 255).astype(np.uint8)
        it = self.doc.bitmap(f'FX/fog_{self.sh["setname"]}_{li}_{int(t0)}', Image.fromarray(lay, 'RGBA'))
        sts = [('bmp', it, None, 0, 1, m6(M(4, 0, 0, 4, -(start - c0 * 4) - sp * (F / FPS - t0), 0)), None, None) for F, _ in self.times()]
        self.add(-1e6 + li, f'fog {li}', sts)

    def clouds(self, cl):
        r = np.random.default_rng(cl['seed'])
        for k in range(cl['n']):
            w = r.uniform(520, 1150); u0 = r.uniform(-400, 4200); sp = r.uniform(8, 22); wy = r.uniform(90, cl['ymax'])
            im = props2.cloud(int(w / 8) * 8 + 8, k % 6 + cl['seed']); it = self.doc.bitmap(f'FX/cloud_{k % 6 + cl["seed"]}_{im.width}', im)
            sym = self.doc.wrap(it, f'FX/cloud_{k % 6 + cl["seed"]}_{im.width} sym') if cl.get('a', 1) < 1 else None
            sts = []
            for F, t in self.times():
                wx = (u0 + t * sp) % 4600 - 400; m = m6(M(tx=wx - im.width / 2, ty=wy - im.height / 2))
                sts.append(('sym', sym, 'single frame', 0, 1, m, (1, 1, 1, cl['a']), None) if sym else ('bmp', it, None, 0, 1, m, None, None))
            self.add(-2e6 + k, f'cloud {k}', sts)

    def glow(self, g):
        gx, gy, gr = g; W_, H_ = 512, 358; yy, xx = np.mgrid[0:H_, 0:W_]
        r = np.sqrt(((xx - W_ / 2) / (W_ / 2)) ** 2 + ((yy - H_ / 2) / (H_ / 2)) ** 2); al = np.clip(1 - r, 0, 1) ** 1.6 * 0.30
        im = Image.fromarray(np.dstack([np.full(al.shape, 255), np.full(al.shape, 150), np.full(al.shape, 60), al * 255]).astype(np.uint8), 'RGBA')
        it = self.doc.bitmap('FX/glow', im); s = 2 * gr / W_
        self.static(1e7, 'fire glow', ('bmp', it, None, 0, 1, m6(M(s, 0, 0, s, gx - gr, gy - 0.7 * gr)), None, None))

    def build(self, name):
        sh = self.sh
        self.static(-3e6, 'background', ('bmp', self.A.bg(sh['bg']), None, 0, 1, (1, 0, 0, 1, 0, 0), None, None))
        if sh.get('clouds'): self.clouds(sh['clouds'])
        for li, band in enumerate(sh.get('fog', [])): self.fog(band, li)
        for j, (sx, sy, sp) in enumerate(sh.get('smoke', [])): self.static(-0.9e6, 'chimney smoke', self.A.fx('steam', sx, sy, 1.0, f'sm{j}'))
        for a in sh.get('actors', []):
            r = a['role']
            if r == '_prop': self.prop(a)
            elif r == '_chulha': self.chulha(a)
            elif r == '_hearth': self.hearth(a)
            elif r == '_occluder': self.occluder(a)
            elif r == '_chair': im, wx, wy = R.dining_chair(a); self.world_image(a, im, a['x'] + wx, a['floor'] + wy, 'chair')
            elif r == '_dtable': im, wx, wy = R.dining_table(a); self.world_image(a, im, wx, wy, 'dining_table')
            elif r in CAST:
                self.actor(a)
                if a.get('quilt'): self.quilt(a)
            else: self.doc.warn.add(f'unhandled element {r}')
        for j, (bx, by, bs) in enumerate(sh.get('blacksmoke', [])): self.static(2e7, 'black smoke', self.A.fx('smoke', bx, by, 1.0, f'bs{j}'))
        if 'glow' in sh: self.glow(sh['glow'])
        return self.symbol(name)

    def symbol(self, name):
        tr = sorted((t for t in self.tracks if any(s is not None for s in t[3])), key=lambda t: (t[0], t[1]))
        # merge runs of static single-state tracks without masks into one layer (bottom to top)
        layers = []
        for z, o, nm, sts, mask in tr:
            static = mask is None and all(s == sts[0] for s in sts) and sts[0] is not None
            if static and layers and layers[-1][3] == 'static' and layers[-1][2] is None:
                layers[-1][1].append(sts[0]); layers[-1][0] = layers[-1][0] if len(layers[-1][0]) > 30 else layers[-1][0] + ' + ' + nm
            elif static: layers.append([nm, [sts[0]], None, 'static'])
            else: layers.append([nm, sts, mask, 'track'])
        xml = []; idx = 0
        for nm, sts, mask, kind in reversed(layers):                                       # XFL lists the top layer first
            if kind == 'static': keys = [(0, self.n, sts, False)]
            else: keys = compress(sts)
            if mask:
                xml.append(layer_xml(f'{nm} mask', [(0, self.n, ('rect', mask, None, 0, 1, None, None, None), False)], ' layerType="mask" locked="true"'))
                xml.append(layer_xml(nm, keys, f' parentLayerIndex="{idx}" locked="true"')); idx += 2
            else: xml.append(layer_xml(nm, keys)); idx += 1
        return self.doc.symbol(name, '\n'.join(xml))


# ---------------- full-screen inserts ----------------
def insert_symbol(doc, A, sh, F0, n, name):
    ins = sh['insert']; k = ins['kind']; dur = sh['t1'] - sh['t0']
    st = STORY; saved = (R.smooth, R.FADES, st.add_steam, props.wisps, st.black_smoke)
    R.smooth = lambda u: 0.0; R.FADES = []; st.add_steam = lambda c, *a, **kw: c; props.wisps = lambda size, *a, **kw: Image.new('RGBA', size, (0, 0, 0, 0))
    st.black_smoke = lambda c, *a, **kw: c
    try:
        keys, last, step = [], None, 3
        for i in range(0, n, step):
            im = st.insert_frame(sh, (F0 + i) / FPS); h = hashlib.md5(im.tobytes()).hexdigest()
            if h != last:
                it = doc.bitmap(f'Inserts/{name.split("/")[-1]}/{len(keys):03d}', im, jpeg=True, quality=88)
                if keys: keys[-1] = (keys[-1][0], i - keys[-1][0], keys[-1][2], False)
                keys.append((i, n - i, ('bmp', it, None, 0, 1, (1, 0, 0, 1, 0, 0), None, None), False)); last = h
    finally:
        R.smooth, R.FADES, st.add_steam, props.wisps, st.black_smoke = saved
    layers = []
    maxw, maxh = OW * 0.60, OH * 0.66
    ev = ins.get('events') or {'red': (0.1, 1.5), 'gud': 2.0, 'mirch': 2.6, 'ajwain': 3.2, 'haldi': 3.8}
    ref = {'tadka': lambda: props.tadka_pan(400, 0, ev), 'kadhai': lambda: props.kadhai(400)[0],
           'kadhai_burnt': lambda: props2.kadhai_burnt(400), 'dibbi': lambda: props.dibbi(400, 0.0), 'masala': lambda: props.thali_spices(400),
           'masala_bowl': lambda: props2.masala_bowl(400), 'kadhai_empty': lambda: props2.kadhai_empty(400)}.get(k)
    if ref:
        r_ = ref(); asp = r_.height / r_.width; pw = min(maxw, maxh / asp) / 1.06; ph = pw * asp
        if k in ('tadka', 'kadhai') or ins.get('steam'):
            layers.append(layer_xml('steam', [(0, n, A.fx('steam', OW / 2, OH / 2 - ph * 0.2, 1.0, name), False)]))
        if ins.get('blacksmoke'):
            layers.append(layer_xml('smoke', [(0, n, A.fx('smoke', OW / 2, OH / 2 - ph * 0.1, 1.0, name), False)]))
    layers.append(layer_xml('insert', keys))
    return doc.symbol(name, '\n'.join(layers))


# ---------------- text ----------------
def text_im(txt, size, y, color=(255, 214, 90)):
    ft = ImageFont.truetype(R.FONT, size); lay = Image.new('RGBA', (OW, OH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    w = d.textlength(txt, font=ft); x = (OW - w) / 2
    for dx, dy in [(-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)]: d.text((x + dx, y + dy), txt, font=ft, fill=(60, 20, 5, 255))
    d.text((x, y), txt, font=ft, fill=color + (255,)); bb = lay.getbbox(); return lay.crop(bb), bb[0], bb[1]


# ---------------- one part ----------------
def shot_frames(sh, i):
    f0 = math.ceil(sh['t0'] * FPS - 1e-9); f1 = NTOT if i == len(SHOTS) - 1 else math.ceil(SHOTS[i + 1]['t0'] * FPS - 1e-9)
    return f0, f1

def cam_m(sh, t):
    if sh['type'] == 'insert':
        z = 1.0 + 0.06 * R.smooth((t - sh['t0']) / max(1e-6, sh['t1'] - sh['t0'])); return m6(M(z, 0, 0, z, OW / 2 * (1 - z), OH / 2 * (1 - z)))
    u = R.lin((t - sh['t0']) / max(1e-6, sh['t1'] - sh['t0'])); x0, y0, x1, y1 = R.view_rect(R.lerp_cam(sh['cam0'], sh['cam1'], u)); Z = OW / (x1 - x0)
    return m6(M(Z, 0, 0, Z, -x0 * Z, -y0 * Z))

def build_part(p, P0, P1, name):
    doc = Doc(name); A = Assets(doc); n = P1 - P0
    shots_st = [None] * n; text_st = []; dark_st = [None] * n; fade_st = [None] * n
    for i, sh in enumerate(SHOTS):
        f0, f1 = shot_frames(sh, i)
        if f1 <= P0 or f0 >= P1: continue
        assert P0 <= f0 and f1 <= P1, 'a part must start and end on a cut'
        sid = f'K{i + 1:03d}'; nm = f'Shots/{sid} ' + (f'insert {sh["insert"]["kind"]}' if sh['type'] == 'insert' else sh['setname'])
        print(f'  {sid} {sh["t0"]:7.2f}-{sh["t1"]:7.2f} {sh["type"]:6s} {sh.get("setname", "")}', flush=True)
        it = insert_symbol(doc, A, sh, f0, f1 - f0, nm) if sh['type'] == 'insert' else ShotBuilder(doc, A, sh, f0, f1 - f0).build(nm)
        night = sh.get('night'); col = (night, min(1, night * 1.02), min(1, night * 1.18), 1.0) if night else None
        for f in range(f0, f1):
            shots_st[f - P0] = ('sym', it, 'play once', f - f0, f1 - f0, cam_m(sh, f / FPS), col, None)
            t = f / FPS
            if sh.get('dark') and t >= sh['dark'][0]:
                kk = sh['dark'][1] * R.smooth((t - sh['dark'][0]) / 1.2); dark_st[f - P0] = kk
    # dips to black and fades
    blk = doc.wrap(doc.bitmap('FX/black', Image.new('RGB', (16, 9), (0, 0, 0))), 'FX/black sym', m=(130, 0, 0, 130, -80, -45))
    for f in range(P0, P1):
        t = f / FPS
        for a_, b_, kind in R.FADES:
            if a_ <= t < b_:
                kk = (t - a_) / (b_ - a_); kk = kk if kind == 'in' else 1 - kk; al = 1 - max(0.0, min(1.0, kk))
                if al > 0.002: fade_st[f - P0] = ('sym', blk, 'single frame', 0, 1, (1, 0, 0, 1, 0, 0), (1, 1, 1, round(al, 4)), None)
    yy, xx = np.mgrid[0:270, 0:480]; r = np.sqrt(((xx - 240) / (480 * 0.55)) ** 2 + ((yy - 270 * 0.42) / (270 * 0.55)) ** 2)
    vig = Image.fromarray(np.dstack([np.zeros_like(r), np.zeros_like(r), np.zeros_like(r), np.clip(r * 1.1, 0, 1) ** 1.6 * 255]).astype(np.uint8), 'RGBA')
    vsym = None
    for i in range(n):
        if dark_st[i]:
            vsym = vsym or doc.wrap(doc.bitmap('FX/vignette', vig), 'FX/vignette sym', m=(4, 0, 0, 4, 0, 0))
            dark_st[i] = ('sym', vsym, 'single frame', 0, 1, (1, 0, 0, 1, 0, 0), (1, 1, 1, round(dark_st[i], 4)), None)
    # title and end card
    texts = []
    for i, sh in enumerate(SHOTS):
        f0, f1 = shot_frames(sh, i)
        if f1 <= P0 or f0 >= P1: continue
        if sh.get('title'): texts.append(('title', 'ठंड में ग़रीब बहू की सीक्रेट खिचड़ी', 92, 120, (255, 214, 90), f0, f1,
                                         lambda t: min(1, max(0, (t - 0.4) / 0.5)) * min(1, max(0, (R.TITLE_END - 0.3 - t) / 0.5))))
        if sh.get('endcard'):
            g = lambda t, s=sh: min(1, max(0, (t - s['t0'] - 1.0) / 0.6))
            texts.append(('endcard1', 'कमेंट में ज़रूर बताइए', 84, 110, (255, 236, 200), f0, f1, g))
            texts.append(('endcard2', 'मिलते हैं अगली कहानी में', 64, 230, (255, 214, 90), f0, f1, g))
    text_layers = {}
    for key, txt, size, y, color, f0, f1, alf in texts:
        im, x0, y0 = text_im(txt, size, y, color); sym = doc.wrap(doc.bitmap(f'Text/{key}', im), f'Text/{key} sym', m=(1, 0, 0, 1, x0, y0))
        st = text_layers.setdefault(key, [None] * n)
        for f in range(f0, f1):
            al = alf(f / FPS)
            if al > 0.002: st[f - P0] = ('sym', sym, 'single frame', 0, 1, (1, 0, 0, 1, 0, 0), (1, 1, 1, round(al, 4)), None)
    layers = [layer_xml('Audio (add_audio.jsfl)', [(0, n, None, False)]), layer_xml('Dip to black', compress(fade_st))]
    for key, st in text_layers.items(): layers.append(layer_xml(f'Text {key}', compress(st)))
    if any(dark_st): layers.append(layer_xml('Vignette', compress(dark_st)))
    layers.append(layer_xml('Shots (camera = shot transform)', compress(shots_st, tol=0.25)))
    doc.write('\n'.join(layers), n)
    return doc

def split_points(parts):
    """cut the story at the dips to black nearest to equal thirds"""
    cuts = [c for c in R.dip_cuts()]; pts = [0]
    for k in range(1, parts):
        goal = R.TOTAL * k / parts; c = min(cuts, key=lambda c: abs(c - goal))
        i = next(i for i, s in enumerate(SHOTS) if abs(s['t0'] - c) < 0.06); pts.append(shot_frames(SHOTS[i], i)[0])
    return pts + [NTOT]

ADD_AUDIO = r'''// Khichdi story: put this part's voice track on the "Audio" layer (run with the .fla open: Commands > Run Command...)
var doc = fl.getDocumentDOM();
if (!doc) { alert("Pehle part ki .fla kholein."); }
else {
  var wav = fl.browseForFileURL("open", "Is part ki WAV file chunein (Khichdi_PartN.wav)");
  if (wav) {
    var before = doc.library.items.length;
    doc.importFile(wav, true);
    var name = decodeURI(wav.substr(wav.lastIndexOf("/") + 1)), item = null;
    for (var i = 0; i < doc.library.items.length; i++) if (doc.library.items[i].name == name || doc.library.items[i].name.indexOf(name) >= 0) item = doc.library.items[i];
    var tl = doc.getTimeline(), L = -1;
    for (var j = 0; j < tl.layers.length; j++) if (tl.layers[j].name.indexOf("Audio") == 0) L = j;
    if (item && L >= 0) {
      tl.layers[L].frames[0].soundLibraryItem = item;
      tl.layers[L].frames[0].soundSync = "stream";
      fl.trace("Audio added: " + item.name);
    } else alert("Audio item ya Audio layer nahi mila: " + name);
  }
}
'''

def main():
    parts = int(sys.argv[sys.argv.index('--parts') + 1]) if '--parts' in sys.argv else 3
    only = int(sys.argv[sys.argv.index('--only') + 1]) if '--only' in sys.argv else None
    os.makedirs(OUT, exist_ok=True); pts = split_points(parts)
    print('parts at frames', pts, [round(p / FPS, 2) for p in pts])
    for p in range(parts):
        if only and p + 1 != only: continue
        name = f'Khichdi_Part{p + 1}'; P0, P1 = pts[p], pts[p + 1]
        print(f'{name}: {P0 / FPS:.2f}-{P1 / FPS:.2f} s ({P1 - P0} frames)', flush=True)
        doc = build_part(p, P0, P1, name); doc.zip(os.path.join(OUT, name + '.fla'))
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{P0 / FPS:.4f}', '-t', f'{(P1 - P0) / FPS:.4f}', '-i', VIDEO, '-vn', '-ac', '2', '-ar', '44100',
                        '-c:a', 'pcm_s16le', os.path.join(OUT, name + '.wav')], check=True)
        for w in sorted(doc.warn): print('  WARN', w)
        print(f'  -> {name}.fla {os.path.getsize(os.path.join(OUT, name + ".fla")) / 1e6:.1f} MB', flush=True)
    open(os.path.join(OUT, 'add_audio.jsfl'), 'w').write(ADD_AUDIO)

if __name__ == '__main__':
    main()
