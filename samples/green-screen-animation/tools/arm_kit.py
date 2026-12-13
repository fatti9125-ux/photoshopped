"""Cut a character into puppet parts for an elbow joint: a body without the gesture forearm, plus two forearm+hand
pieces taken from the character's OWN drawings (arm down / arm raised), both pinned to the same elbow.

Why two pieces: rotating one drawn hand to the other position turns the hand upside down (a palm-up hand lowered
to the side shows curled fingers pointing the wrong way). The rig rotates the lowered piece part of the way up,
swaps to the raised piece at the midpoint and rotates that the rest of the way, so each end shows a drawn hand.

Spec (JSON, coordinates in the source PNG pixels):
{
 "base": "file.png",                      # pose that supplies the body (and the face)
 "remove": [[x,y],...], "remove_seeds": [[x,y],...],   # polygon around the forearm to take off the base
 "fill": [[x,y],...] | null,              # part of the removed area that must become body again (inpainted, LaMa)
 "elbow": [x,y],                          # pivot in base coordinates
 "down": {"src": "file.png", "poly": [...], "seeds": [...], "elbow": [x,y], "scale": 1.0, "rot": 0.0, "flip": false,
          "cap": [[x,y],[x,y]]},          # cap = the cut line across the sleeve at the top (feathered)
 "up":   {... same keys ...},
 "down_swing": deg, "up_swing": deg       # rotation used mid-swap (sign = direction toward the other pose)
}
Pieces are cut along the drawn outlines: the polygon is only an outer limit, the region grows from the seeds and
stops at dark ink lines, so no sliver of cardigan or sari comes away with the arm.
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
import cv2

INK = 58            # max channel below this = drawn outline


def load(p):
    return np.array(Image.open(p).convert('RGBA')).astype(np.float32)


def poly_mask(shape, poly):
    m = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(m).polygon([tuple(map(float, p)) for p in poly], fill=255)
    return np.array(m) > 127


def snap_region(img, poly, seeds, grow=3, exclude=None, dark_px=10):
    """region inside poly reachable from seeds without crossing ink lines, plus the ink line itself.
    exclude: list of [r,g,b,tol] paint colours that never belong to the piece (the cloth under a hand), so a
    thin or broken outline cannot let the region leak onto it"""
    P = poly_mask(img.shape, poly); a = img[..., 3] > 20
    ink = img[..., :3].max(-1) < INK
    for r, g, b, tol in (exclude or []):
        P &= ~(np.abs(img[..., :3] - np.array([r, g, b], np.float32)).max(-1) < tol)
    seed = np.zeros(P.shape, bool)
    for x, y in seeds: seed[int(y), int(x)] = True
    reg = ndimage.binary_propagation(seed, mask=P & a & ~ink)
    reg = ndimage.binary_closing(reg, iterations=2) & P & a
    dk = img[..., :3].max(-1) < 115                                    # outline incl. its antialiased rim
    out = reg | (ndimage.binary_dilation(reg, iterations=dark_px) & dk & P & a)   # the outline belongs to the arm
    out = ndimage.binary_dilation(out, iterations=1) & P & a
    out = ndimage.binary_fill_holes(out) & P & a
    return out


def cap_ramp(shape, cap, inside_pt, width=9.0):
    """alpha ramp across the cut line `cap` (0 at the line -> 1 at `width` px toward inside_pt)"""
    (x0, y0), (x1, y1) = cap
    nx, ny = -(y1 - y0), (x1 - x0); L = math.hypot(nx, ny); nx, ny = nx / L, ny / L
    if (inside_pt[0] - x0) * nx + (inside_pt[1] - y0) * ny < 0: nx, ny = -nx, -ny
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32)
    d = (xx - x0) * nx + (yy - y0) * ny
    return np.clip(d / width, 0, 1)


def place(piece, src_elbow, dst_elbow, scale, rot, flip, out_hw):
    """similarity transform of an RGBA piece (premultiplied while resampling)"""
    pm = piece.copy(); pm[..., :3] *= pm[..., 3:4] / 255
    if flip:
        pm = pm[:, ::-1].copy(); src_elbow = (pm.shape[1] - 1 - src_elbow[0], src_elbow[1])
    M = cv2.getRotationMatrix2D((float(src_elbow[0]), float(src_elbow[1])), float(rot), float(scale))
    M[0, 2] += dst_elbow[0] - src_elbow[0]; M[1, 2] += dst_elbow[1] - src_elbow[1]
    w = cv2.warpAffine(pm, M, (out_hw[1], out_hw[0]), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    w[..., 3] = w[..., 3].clip(0, 255); a = w[..., 3:4] / 255
    w[..., :3] = np.where(a > 1e-4, w[..., :3] / np.maximum(a, 1e-4), 0)
    return w.clip(0, 255)


_LAMA = None
def lama_fill(img, hole, model_path, ref=None):
    """inpaint img (RGBA float) inside hole with big-LaMa, working on a padded crop around the hole"""
    global _LAMA
    import torch
    if _LAMA is None:
        _LAMA = torch.jit.load(model_path, map_location='cpu'); _LAMA.eval()
    ys, xs = np.where(hole); H, W = hole.shape
    m = int(max(np.ptp(xs), np.ptp(ys)) * 1.2) + 48
    x0, x1 = max(0, xs.min() - m), min(W, xs.max() + m + 1); y0, y1 = max(0, ys.min() - m), min(H, ys.max() + m + 1)
    crop = img[y0:y1, x0:x1, :3] / 255.0; hm = hole[y0:y1, x0:x1].astype(np.float32)
    # transparent context would read as black: fill it with nearby opaque colour first
    a = img[y0:y1, x0:x1, 3] > 200
    if ref is not None:   # context outside the cloth reads as the cloth colour (no dark ink/BG bleeding in)
        far = ~a | (np.abs(img[y0:y1, x0:x1, :3] - np.asarray(ref)).max(-1) > 70)
        far &= ~hole[y0:y1, x0:x1]
        crop = crop.copy(); crop[far] = np.asarray(ref, np.float32) / 255.0
    elif (~a).any():
        _, (iy, ix) = ndimage.distance_transform_edt(~a, return_indices=True); crop = crop[iy, ix]
    h, w = crop.shape[:2]; ph, pw = (8 - h % 8) % 8, (8 - w % 8) % 8
    x = torch.from_numpy(np.pad(crop, ((0, ph), (0, pw), (0, 0)), mode='edge')).permute(2, 0, 1)[None].float()
    mk = torch.from_numpy(np.pad(hm, ((0, ph), (0, pw))))[None, None].float()
    with torch.no_grad(): r = _LAMA(x, (mk > 0.5).float())
    r = r[0].permute(1, 2, 0).numpy()[:h, :w] * 255
    out = img.copy(); sub = out[y0:y1, x0:x1]
    sel = hole[y0:y1, x0:x1]; sub[..., :3][sel] = r[sel]; sub[..., 3][sel] = 255
    return out


def diffuse_fill(img, hole, dark=110, ref=None, tol=28):
    """crop to the hole (+ margin) and fill there; same result, a fraction of the work"""
    ys, xs = np.where(hole); m = 200; H, W = hole.shape
    y0, y1, x0, x1 = max(0, ys.min() - m), min(H, ys.max() + m + 1), max(0, xs.min() - m), min(W, xs.max() + m + 1)
    out = img.copy(); out[y0:y1, x0:x1] = _diffuse_fill(img[y0:y1, x0:x1], hole[y0:y1, x0:x1], dark, ref, tol)
    return out


def _diffuse_fill(img, hole, dark=110, ref=None, tol=28):
    """flat-art fill: harmonic (normalized-blur) fill from clean surrounding paint, ink pixels excluded, plus
    the fine cloth grain copied (high-pass) from a clean patch of the same body nearby"""
    out = img.copy(); rgb = img[..., :3]
    src = (img[..., 3] > 200) & (rgb.max(-1) > dark) & ~hole
    ring = ndimage.binary_dilation(hole, iterations=40) & src
    # only the dominant paint around the hole (drops polka dots, shading lines, other garments)
    med = np.median(rgb[ring], 0) if ref is None else np.asarray(ref, np.float32)
    ring &= np.abs(rgb - med).max(-1) < tol; src = src & (np.abs(rgb - med).max(-1) < tol)
    col = rgb * ring[..., None]; w = ring.astype(np.float32)
    known = ring.copy(); fill = np.zeros_like(rgb)
    cur_c, cur_w = col.copy(), w.copy()
    # grow inward ring by ring; each ring becomes a source for the next, so the fill stays continuous with the
    # cloth's own shading instead of jumping to a far average
    sig = 2.0
    for it in range(400):
        if not (hole & ~known).any(): break
        bc = np.stack([ndimage.gaussian_filter(cur_c[..., i], sig) for i in range(3)], -1)
        bw = ndimage.gaussian_filter(cur_w, sig)
        new = hole & ~known & (bw > 0.05)
        if not new.any():
            sig *= 1.5
            if sig > 200: break
            continue
        fill[new] = bc[new] / bw[new, None]
        known |= new; cur_c[new] = fill[new]; cur_w[new] = 1.0
    # smooth the fill a little inside the hole so the scale steps do not show
    fw = hole.astype(np.float32)
    fs = np.stack([ndimage.gaussian_filter(fill[..., i] * fw, 3) for i in range(3)], -1) / np.maximum(ndimage.gaussian_filter(fw, 3), 1e-3)[..., None]
    # grain: high-pass of a clean patch, shifted onto the hole
    hp = rgb - np.stack([ndimage.gaussian_filter(rgb[..., i], 4) for i in range(3)], -1)
    clean = src & ~ndimage.binary_dilation(rgb.max(-1) < dark + 40, iterations=6)
    ys, xs = np.where(hole); best = None
    for dy in range(-160, 161, 8):
        for dx in range(-160, 161, 8):
            yy, xx = ys + dy, xs + dx
            if yy.min() < 0 or xx.min() < 0 or yy.max() >= hole.shape[0] or xx.max() >= hole.shape[1]: continue
            ok = clean[yy, xx].mean()
            if ok > 0.96:
                v = np.abs(hp[yy, xx]).mean()
                if best is None or v < best[0]: best = (v, dy, dx)
    g = np.zeros_like(rgb)
    if best: g[ys, xs] = hp[ys + best[1], xs + best[2]] * clean[ys + best[1], xs + best[2]][:, None]
    out[..., :3][hole] = np.clip(fs[hole] + g[hole], 0, 255); out[..., 3][hole] = 255
    return out


def tile_fill(body, rem, fillm, fd):
    """fill the hole with the cloth right next to it, mirrored back and forth along `dir` (a direction in the
    drawing, e.g. [0, 1] = take the trousers below, [1, 0.3] = follow a sloping belt to the right).
    The drawn texture (knit dots, ribbing, a trouser edge with its outline) carries on unbroken.
    alpha 'copy' takes the source transparency too (the cloth edge comes along), 'solid' makes the hole opaque."""
    u = np.asarray(fd.get('dir', [0, 1]), np.float64); u = u / np.hypot(*u)
    per = int(fd.get('period', 30)); H, W = fillm.shape
    ys, xs = np.where(fillm); py, px = ys.astype(np.float64), xs.astype(np.float64)
    blocked = fillm | rem
    k = np.zeros(len(ys)); todo = np.ones(len(ys), bool)
    for step in range(1, 700):
        if not todo.any(): break
        cy = np.clip(np.round(py[todo] + u[1] * step).astype(int), 0, H - 1)
        cx = np.clip(np.round(px[todo] + u[0] * step).astype(int), 0, W - 1)
        out = ~blocked[cy, cx]
        idx = np.where(todo)[0][out]; k[idx] = step; todo[idx] = False
    k[todo] = 1
    m = (k - 1) % (2 * per); mir = np.where(m < per, m, 2 * per - 1 - m)
    sy = np.clip(np.round(py + u[1] * (k + mir)).astype(int), 0, H - 1)
    sx = np.clip(np.round(px + u[0] * (k + mir)).astype(int), 0, W - 1)
    bad = blocked[sy, sx]       # the source strip ran into another hole: use the first clean pixel
    sy = np.where(bad, np.clip(np.round(py + u[1] * k).astype(int), 0, H - 1), sy)
    sx = np.where(bad, np.clip(np.round(px + u[0] * k).astype(int), 0, W - 1), sx)
    if fd.get('band'):          # horizontal fill from a fixed clean strip of the cloth (no shading of the old arm)
        b0, b1 = fd['band']; pb = b1 - b0
        def mr(d): m = d % (2 * pb); return np.where(m < pb, m, 2 * pb - 1 - m)
        bx = np.where(xs < b0, b0 + mr(b0 - 1 - xs), b1 - 1 - mr(np.maximum(xs - b1, 0)))
        by = ys.copy()
        for r0, r1 in fd.get('band_skip', []):   # rows of the strip with shading on them: mirror the rows above
            r = (by >= r0) & (by < r1); by = np.where(r, 2 * r0 - 1 - by, by)
        ok = ~rem[by, bx]; sx = np.where(ok, bx, sx); sy = np.where(ok, by, sy)
    out = body.copy(); out[ys, xs] = body[sy, sx]
    if fd.get('alpha', 'copy') == 'solid': out[ys, xs, 3] = 255
    return out


def repaint(body, rem, hw, poly, fd, inkline, lama, pad):
    """one cloth region behind the removed forearm: `poly` bounds it (base coords, padded), `ink` is the hidden
    outline to redraw, `sample` a point on the same cloth (picks the paint colour), `grow` px of cast shadow
    around the old arm that is repainted too (the cloth print is kept)"""
    grow = int(fd.get('grow', 2))
    fillm = poly_mask(hw, poly) & ndimage.binary_dilation(rem, iterations=grow)
    if fd.get('whole'): fillm = poly_mask(hw, poly)            # repaint the whole region (cloth edge to cloth edge)
    if fd.get('keep') is not None: fillm &= ~fd['keep']        # never repaint the cuff / shoulder overlay
    ref = None
    if fd.get('sample'):
        x, y = fd['sample'][0] + pad, fd['sample'][1] + pad
        ref = np.median(body[y - 3:y + 4, x - 3:x + 4, :3].reshape(-1, 3), 0)
    if fd.get('mode') == 'tile':
        if fd.get('band'): fd = dict(fd, band=[b + pad for b in fd['band']], band_skip=[[a + pad, b + pad] for a, b in fd.get('band_skip', [])])
        body = tile_fill(body, rem, fillm, fd)
    elif fd.get('mode', 'diffuse') == 'lama':
        filled = lama_fill(body, fillm, lama, ref=ref)
        d = ndimage.distance_transform_edt(fillm); f = np.clip(d / max(grow, 1), 0, 1)
        f = np.where(rem & fillm, 1.0, f)[..., None]
        body = body * (1 - f) + filled * f
    else:
        # what counts as ink depends on the cloth: dark trousers are darker than the 110 used for light cloth
        dark = 110 if ref is None else min(110.0, 0.55 * float(np.max(ref)))
        filled = diffuse_fill(body, fillm, dark=dark, ref=ref, tol=fd.get('tol', 28))
        if fd.get('clone'):   # clone-stamp: the same cloth a little further along (texture, shading, print)
            if fd['clone'] == 'auto':   # nearest offset whose source has no ink lines and is solid cloth
                okc = (body[..., 3] > 250) & ~ndimage.binary_dilation(body[..., :3].max(-1) < dark, iterations=4) & ~ndimage.binary_dilation(rem, iterations=grow + 2)
                if ref is not None: okc &= np.abs(body[..., :3] - ref).max(-1) < fd.get('tol', 28) * 1.6
                if fd.get('print'):    # no print motifs in the source: a cloned dot cut by the hand outline would show
                    cn = body[..., :3] / np.maximum(body[..., :3].sum(-1, keepdims=True), 1)
                    for r, g, b, tc in fd['print']:
                        pn = np.array([r, g, b], np.float32) / (r + g + b)
                        okc &= ~ndimage.binary_dilation(np.abs(cn - pn).max(-1) < tc, iterations=3)
                ys, xs = np.where(fillm); best = None
                for ddy in range(-120, 125, 4):
                    for ddx in range(-120, 125, 4):
                        yy, xx = ys + ddy, xs + ddx
                        if yy.min() < 0 or xx.min() < 0 or yy.max() >= hw[0] or xx.max() >= hw[1]: continue
                        bad = (~okc[yy, xx]).mean() + 0.0004 * math.hypot(ddx, ddy)
                        if best is None or bad < best[0]: best = (bad, ddx, ddy)
                fd = dict(fd, clone=[best[1], best[2]]); print('clone offset', fd['clone'], 'bad %.3f' % best[0])
            dx, dy = fd['clone']; src_ok = (body[..., 3] > 250) & ~ndimage.binary_dilation(rem, iterations=grow + 2)
            sh_img = np.roll(body, (-dy, -dx), (0, 1)); sh_ok = np.roll(src_ok, (-dy, -dx), (0, 1))
            use = fillm & sh_ok
            filled[use] = sh_img[use]
        d = ndimage.distance_transform_edt(fillm); f = np.clip(d / max(grow, 1), 0, 1)
        f = np.where(rem, 1.0, f)
        ring = ndimage.binary_dilation(fillm, iterations=30) & ~fillm & (body[..., 3] > 200)
        med = ref if ref is not None else np.median(body[..., :3][ring], 0)
        # print = pixels whose hue differs from the cloth (dots); shadow is the same hue, only darker
        # (a shade of the cloth = cloth colour times k; anything not explained that way is print)
        c = body[..., :3]; mref = np.asarray(med, np.float32)
        k = (c @ mref) / max(float(mref @ mref), 1)
        resid = np.linalg.norm(c - k[..., None] * mref, axis=-1) / np.maximum(np.linalg.norm(c, axis=-1), 1)
        if fd.get('print'):   # explicit print colours (e.g. polka dots): only these survive the repaint band
            cn = c / np.maximum(c.sum(-1, keepdims=True), 1); prt = np.zeros(c.shape[:2], bool)
            for r, g, b, tc in fd['print']:
                pn = np.array([r, g, b], np.float32) / (r + g + b); prt |= np.abs(cn - pn).max(-1) < tc
            prt &= ~rem & (c.max(-1) > 90)
        else:
            prt = ~rem & (resid > float(fd.get('print_hue', 0.14))) & (c.max(-1) > 90)
        prt = ndimage.binary_dilation(ndimage.binary_opening(prt, iterations=2), iterations=2)
        f = np.where(prt, 0.0, f)
        f = ndimage.gaussian_filter(f, 1.0) * (fillm | rem)
        f = np.where(rem & fillm, 1.0, f)[..., None]
        body = body * (1 - f) + filled * f
    if inkline:
        ink = Image.new('L', (hw[1], hw[0]), 0)
        ImageDraw.Draw(ink).line([tuple(p) for p in inkline], fill=255, width=int(fd.get('ink_w', 5)), joint='curve')
        ink = ndimage.gaussian_filter(np.array(ink).astype(np.float32) / 255, 0.6)
        ink *= ndimage.binary_dilation(poly_mask(hw, poly) if fd.get('whole') or fd.get('ink_free') else rem, iterations=grow + 3)
        ink *= ndimage.binary_dilation(body[..., 3] > 128, iterations=3)
        col = np.array(fd.get('ink_rgb', [30, 22, 40]), np.float32)
        body[..., :3] = body[..., :3] * (1 - ink[..., None]) + col * ink[..., None]
        body[..., 3] = np.maximum(body[..., 3], ink * 255)
    return body


def build(spec, root, lama):
    base = load(os.path.join(root, spec['base'])); H, W = base.shape[:2]
    pad = int(spec.get('pad', 160))                                    # room for pieces that leave the base canvas
    def padc(a): return np.pad(a, ((pad, pad), (pad, pad), (0, 0)))
    def sh(pts): return [[p[0] + pad, p[1] + pad] for p in pts]
    baseP = padc(base); hw = baseP.shape[:2]
    elbow = (spec['elbow'][0] + pad, spec['elbow'][1] + pad)
    # ---- body: base minus the forearm, refilled where something must be behind it ----
    if spec.get('remove_snap', True):
        exc = list(spec.get('remove_exclude', []))
        for x, y, tol in spec.get('remove_exclude_pts', []):     # cloth colours sampled at points (median 7x7)
            c = np.median(baseP[y + pad - 3:y + pad + 4, x + pad - 3:x + pad + 4, :3].reshape(-1, 3), 0); exc.append([*c, tol])
        rem = snap_region(baseP, sh(spec['remove']), sh(spec['remove_seeds']), exclude=exc, dark_px=int(spec.get('remove_dark_px', 10)))
    else: rem = poly_mask(hw, sh(spec['remove'])) & (baseP[..., 3] > 0)
    # keep a thin band of the arm in the body along the seam (where the arm meets the kept body), so the
    # pieces overlap the body there and no hairline opens at rest
    kept = (baseP[..., 3] > 128) & ~rem
    seam = ndimage.binary_dilation(kept, iterations=int(spec.get('seam_overlap', 3))) & rem
    body = baseP.copy(); body[..., 3] *= ~(rem & ~seam)
    # anti-aliased halo of the removed arm's outline that the snap left outside it (faint ghost on the BG)
    solid = ndimage.binary_dilation((baseP[..., 3] > 200) & ~rem, iterations=2)
    halo = poly_mask(hw, sh(spec['remove'])) & (baseP[..., 3] < 200) & ~solid
    body[..., 3][halo] = 0
    # ---- repaint what was hidden behind the forearm ----
    fills = list(spec.get('fills', []))
    if spec.get('fill_contour'):        # legacy single fill: below a hidden silhouette edge (thigh top under a hand)
        c = spec['fill_contour']; big = 10000
        fills.append(dict(poly=[c[0], *c, [c[-1][0], big], [c[0][0], big]], ink=c, grow=spec.get('fill_grow', 2),
                          mode=spec.get('fill_mode', 'lama'), ink_w=spec.get('ink_w', 4)))
    elif spec.get('fill'):
        fills.append(dict(poly=spec['fill'], grow=spec.get('fill_grow', 2), mode=spec.get('fill_mode', 'lama')))
    keep = poly_mask(hw, sh(spec['shoulder'])) & ~rem if spec.get('shoulder') else None
    for fd in fills:
        fd = dict(fd, keep=keep)
        body = repaint(body, rem, hw, sh(fd['poly']), fd, sh(fd['ink']) if fd.get('ink') else None, lama, pad)
    # ---- pieces ----
    pieces = {}
    if spec.get('lift') is not None: spec = dict(spec, up=spec['down'], down_swing=0, up_swing=0)
    for k in ('down', 'up'):
        d = spec[k]
        if k == 'up' and spec.get('lift') is not None: pieces['up'] = pieces['down']; continue
        if d.get('same_as_removed'):
            src = baseP; reg = rem.copy(); se = elbow; scale, rot, flip = 1.0, 0.0, False
            cap = d.get('cap'); cap = sh(cap) if cap else None
            disc_r = d.get('disc', 0)
        else:
            src = padc(load(os.path.join(root, d['src'])))
            reg = snap_region(src, sh(d['poly']), sh(d['seeds'])) if d.get('snap', True) else (poly_mask(src.shape, sh(d['poly'])) & (src[..., 3] > 0))
            se = (d['elbow'][0] + pad, d['elbow'][1] + pad); scale, rot, flip = d.get('scale', 1.0), d.get('rot', 0.0), d.get('flip', False)
            cap = sh(d['cap']) if d.get('cap') else None
            disc_r = d.get('disc', 0)
        alpha = reg.astype(np.float32); shw = src.shape[:2]
        if d.get('extend_under') and src is baseP and spec.get('shoulder'):
            # grow the piece a little under the cuff/shoulder overlay (nearest-pixel colour), so when it rotates the
            # straight cut stays hidden under the overlay instead of showing as a hard edge
            under = poly_mask(hw, sh(spec['shoulder'])) & (baseP[..., 3] > 200) & ~rem
            ext = ndimage.binary_dilation(reg, iterations=int(d['extend_under'])) & under & ~reg
            _, (iy, ix) = ndimage.distance_transform_edt(~reg, return_indices=True)
            src = src.copy(); src[ext, :3] = src[iy[ext], ix[ext], :3]; src[ext, 3] = 255
            alpha = np.maximum(alpha, ext.astype(np.float32))
        if disc_r:                                                     # joint disc: round elbow that hides the seam
            yy, xx = np.mgrid[0:shw[0], 0:shw[1]]
            dist = np.sqrt((xx - se[0]) ** 2 + (yy - se[1]) ** 2)
            disc = np.clip((disc_r - dist) / d.get('disc_feather', 12.0), 0, 1) * (src[..., 3] > 20)
            if d.get('disc_poly'): disc *= ndimage.gaussian_filter(poly_mask(shw, sh(d['disc_poly'])).astype(np.float32), 2.0)
            alpha = np.maximum(alpha, disc.astype(np.float32))
        if cap is not None:
            ins = d.get('cap_inside'); ins = (ins[0] + pad, ins[1] + pad)
            alpha *= cap_ramp(shw, cap, ins, d.get('cap_width', 9.0))
        alpha = ndimage.gaussian_filter(alpha, 0.6)
        pc = src.copy(); pc[..., 3] = src[..., 3] * alpha
        if src is not baseP or scale != 1.0 or rot or flip:
            pc = place(pc, se, elbow, scale, rot, flip, hw)
        if d.get('clip_out'):                                          # base-coords region the piece may not cover
            cm = poly_mask(hw, sh(d['clip_out']))
            if d.get('clip_ink', True):                                # redraw the outline along the new edge
                ring = ndimage.binary_dilation(cm, iterations=4) & ~cm & (pc[..., 3] > 128)
                ink = ndimage.gaussian_filter(ring.astype(np.float32), 0.7)
                pc[..., :3] = pc[..., :3] * (1 - ink[..., None]) + np.array([38, 18, 20], np.float32) * ink[..., None]
            pc[..., 3] *= 1 - ndimage.gaussian_filter(cm.astype(np.float32), 0.8)
        pieces[k] = pc
    # shoulder cap: body pixels drawn again OVER the arm piece, so the piece's top tucks under the shoulder seam
    capl = np.zeros_like(body)
    if spec.get('shoulder'):
        cm = ndimage.gaussian_filter(poly_mask(hw, sh(spec['shoulder'])).astype(np.float32), 1.2)
        capl = body.copy(); capl[..., 3] *= cm * ~rem      # only real body pixels (never the refill under the arm)
    # ---- crop everything to the union ----
    union = (body[..., 3] > 4) | (pieces['down'][..., 3] > 4) | (pieces['up'][..., 3] > 4)
    ys, xs = np.where(union); m = 12
    x0, y0, x1, y1 = max(0, xs.min() - m), max(0, ys.min() - m), min(hw[1], xs.max() + m + 1), min(hw[0], ys.max() + m + 1)
    cr = lambda a: a[y0:y1, x0:x1]
    meta = dict(elbow=[elbow[0] - x0, elbow[1] - y0], down_swing=spec['down_swing'], up_swing=spec['up_swing'],
                sway=spec.get('sway', 4.0))
    if spec.get('lift') is not None: meta['lift'] = spec['lift']        # rotate-only joint: one piece, lifted by `lift` deg
    return cr(body), cr(pieces['down']), cr(pieces['up']), cr(capl), meta


def save(arr, p): Image.fromarray(arr.clip(0, 255).astype(np.uint8), 'RGBA').save(p, compress_level=3)


if __name__ == '__main__':
    spec_path, out_prefix, lama = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = json.load(open(spec_path)); root = spec.get('root', os.path.dirname(spec_path))
    body, down, up, capl, meta = build(spec, root, lama)
    save(body, out_prefix + '_body.png'); save(down, out_prefix + '_down.png'); save(up, out_prefix + '_up.png'); save(capl, out_prefix + '_cap.png')
    json.dump(meta, open(out_prefix + '_arm.json', 'w'), indent=1, default=float)
    print('kit', out_prefix, body.shape, meta)
