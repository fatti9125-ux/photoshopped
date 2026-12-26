"""V3 prop contact: a phone is a real 3D slab held in the actual hand.

The grip is defined in PHONE coordinates (centre P, long axis u, width axis v pointing at the holding hand's edge,
screen normal s).  The hand frame (wrist, finger direction, palm normal, thumb points) is solved FROM the phone, the
arm IK reaches that wrist, and if the arm cannot reach, the phone is moved with the hand (the prop never drifts
away from the grip).  Layers are split per grip: palm-back / fingers / phone / thumb, ordered by which face of the
phone the camera sees, so the phone can never sit inside a sleeve or behind the shoulder.
"""
import math
import numpy as np
from shapely.geometry import MultiPoint, Polygon
from cz3 import INK, f, unit, V

PHONE = dict(h=1.18, w=0.60, d=0.08)       # in hand lengths (c.hand): ~1.9 palm lengths tall, ~1 palm wide
BACK = '#30343f'
EDGE = '#555b6b'
BEZEL = '#16181f'


def phone_dims(c):
    L = c.hand
    return PHONE['h'] * L, PHONE['w'] * L, PHONE['d'] * L


def phone_frame(P, s, up, side_dir):
    """orthonormal phone frame. s = screen normal, up = long-axis hint, side_dir = direction the v (grip) edge must face."""
    s = unit(np.asarray(s, float))
    up = np.asarray(up, float)
    u = up - s * np.dot(up, s)
    if np.linalg.norm(u) < 1e-6:
        u = np.array([0.0, 0.0, -1.0]) - s * s[2]
    u = unit(u)
    v = unit(np.cross(u, s))
    if np.dot(v, np.asarray(side_dir)) < 0:
        v = -v
    return u, v, s


def phone_axes(u, v, g):
    """(screen-up axis, width axis) of the device. 'side' grip: hand on a long edge; 'bottom': hand on the short bottom edge."""
    return (-v, u) if g.get('edge') == 'bottom' else (u, v)


def hand_from_phone(c, P, u, v, s, g):
    """solve the holding hand from the phone (edge grip: palm on the back edge, fingers across the back, thumb on the
    screen edge).  v points at the gripped edge.  Returns wrist, finger dir, palm normal, thumb-side dir, (thumb_mid, thumb_tip)."""
    L = c.hand
    h, w, d = phone_dims(c)
    ev, eu = (h / 2, w / 2) if g.get('edge') == 'bottom' else (w / 2, h / 2)
    a = math.radians(g.get('a', 35.0))
    fdir = unit(-v * math.cos(a) + u * math.sin(a))
    n = s.copy()                                     # palm faces the phone back
    yk = g.get('yk', -0.20)                          # where along the gripped edge the knuckles sit (fraction of its length)
    K = P + v * (ev + g.get('kv', -0.11) * L) + u * (yk * 2 * eu) - s * (0.5 * d + 0.086 * L)
    W = K - fdir * 0.48 * L
    t = unit(np.cross(n, fdir))
    if np.dot(t, u) < 0:
        t = -t
    tm = P + v * (ev + 0.07 * L) + u * ((yk - 0.10) * 2 * eu) + s * 0.0
    tt = P + v * (ev - 0.10 * L) + u * ((yk + 0.04) * 2 * eu) + s * (0.5 * d + 0.075 * L)
    if g.get('tap') is not None:                     # thumb pad ON the screen at (x, y) in half-extents (texting)
        tx, ty = g['tap']
        tt = P + v * (tx * ev) + u * (ty * eu) + s * (0.5 * d + 0.07 * L)
        tm = P + v * (ev + 0.02 * L) + u * ((ty - 0.25) * eu) + s * (0.5 * d + 0.12 * L)
    return W, fdir, n, t, (tm, tt)


def _rounded(pts, r):
    g = MultiPoint([tuple(p) for p in pts]).convex_hull
    if not isinstance(g, Polygon):
        return g.buffer(max(0.6, r * 0.3))
    if r <= 0.5:
        return g
    mw = 2 * g.area / max(g.length, 1e-6)
    r = min(r, mw * 0.9)
    return g.buffer(-r, 8).buffer(r, 8) if r > 0.5 else g


def _path(g):
    if g.is_empty:
        return ''
    gs = [g] if isinstance(g, Polygon) else [x for x in getattr(g, 'geoms', []) if isinstance(x, Polygon)]
    return ''.join('M' + ' L'.join(f'{f(x)},{f(y)}' for x, y in p.exterior.coords) + ' Z ' for p in gs)


def _mat(ctx, O, ax, ay):
    """svg matrix mapping unit (x,y) -> world O + ax*x + ay*y projected."""
    ox, oy = ctx.sp(O)
    return f'matrix({f(ax[0] * ctx.s)},{f(ax[1] * ctx.s)},{f(ay[0] * ctx.s)},{f(ay[1] * ctx.s)},{f(ox)},{f(oy)})'


def screen_ui(kind, col):
    """content drawn in unit screen coords (0..1 x 0..1, y down). fills only."""
    if kind == 'flower':
        s = '<rect width="1" height="1" fill="#2a1838"/>'
        for k in range(8):
            a = k * math.pi / 4
            s += f'<ellipse cx="{f(0.5 + 0.17 * math.cos(a))}" cy="{f(0.42 + 0.17 * math.sin(a) * 0.62)}" rx="0.12" ry="0.075" fill="#ff5fa8" transform="rotate({f(math.degrees(a))},{f(0.5 + 0.17 * math.cos(a))},{f(0.42 + 0.17 * math.sin(a) * 0.62)})"/>'
        s += '<circle cx="0.5" cy="0.42" r="0.08" fill="#ffd23f"/><rect x="0.15" y="0.72" width="0.7" height="0.07" rx="0.03" fill="#ffd23f"/>'
        return s
    if kind == 'chat':
        return ('<rect width="1" height="1" fill="#efe7da"/><rect width="1" height="0.14" fill="#2f7f7c"/>'
                '<rect x="0.08" y="0.22" width="0.62" height="0.13" rx="0.04" fill="#ffffff"/><rect x="0.30" y="0.42" width="0.62" height="0.13" rx="0.04" fill="#d6f5c8"/>'
                '<rect x="0.08" y="0.62" width="0.55" height="0.13" rx="0.04" fill="#ffffff"/>')
    if kind == 'forward':
        return ('<rect width="1" height="1" fill="#efe7da"/><rect width="1" height="0.14" fill="#2f7f7c"/>'
                '<rect x="0.08" y="0.22" width="0.84" height="0.26" rx="0.05" fill="#ffffff"/><rect x="0.18" y="0.62" width="0.64" height="0.16" rx="0.08" fill="#2fb35a"/>')
    return f'<rect width="1" height="1" fill="{col}"/>'


def phone_svg(ctx, c, P, u, v, s, screen=('glow', '#bfe3f2'), lw=None):
    """projected slab: rounded silhouette + edge band + the face the camera sees (back with camera bump, or screen)."""
    h, w, d = phone_dims(c)
    lw = lw or ctx.lw
    corners = [P + u * a * h / 2 + v * b * w / 2 + s * e * d / 2 for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)]
    pts = [ctx.sp(p) for p in corners]
    r = 0.11 * w * ctx.s
    sil = _rounded(pts, r)
    out = f'<path d="{_path(sil)}" fill="{EDGE}" stroke="{INK}" stroke-width="{f(lw * 1.6)}" stroke-linejoin="round"/>'
    sz = s[2]
    if abs(sz) > 0.12:
        e = 1 if sz > 0 else -1
        Fc = P + s * e * d / 2
        face = _rounded([ctx.sp(Fc + u * a * h / 2 + v * b * w / 2) for a in (-1, 1) for b in (-1, 1)], r)
        right = unit(np.cross(s, u))          # screen-right as seen by someone facing the screen
        if e > 0:
            out += f'<path d="{_path(face)}" fill="{BEZEL}"/>'
            iw, ih = w * 0.86, h * 0.88
            O = Fc - right * iw / 2 + u * ih / 2 + u * (-0.01 * h)
            kind, col = screen if isinstance(screen, tuple) else ('glow', screen)
            out += f'<g transform="{_mat(ctx, O, right * iw, -u * ih)}">{screen_ui(kind, col)}</g>'
        else:
            out += f'<path d="{_path(face)}" fill="{BACK}"/>'
            # camera bump: top corner, on the left as seen from behind
            O = Fc + u * (h / 2 - 0.06 * h) + right * (w / 2 - 0.07 * w)
            bw, bh = 0.34 * w, 0.26 * h
            out += (f'<g transform="{_mat(ctx, O, -right * bw, -u * bh)}"><rect width="1" height="1" rx="0.25" fill="#454b5a"/>'
                    f'<circle cx="0.32" cy="0.3" r="0.18" fill="#12141a"/><circle cx="0.32" cy="0.72" r="0.18" fill="#12141a"/></g>')
            hl = [ctx.sp(Fc + u * a * h * 0.42 + v * b * w * 0.40) for a, b in ((0.9, -1), (0.9, -0.55), (-0.9, 0.2), (-0.9, -0.25))]
            out += f'<path d="M{" L".join(f"{f(x)},{f(y)}" for x, y in hl)} Z" fill="#ffffff" opacity="0.06"/>'
    return out


def contact_check(ctx, c, P, u, v, s, Wr, W_target):
    """returns the wrist-to-socket gap in screen px (0 when the hand reached the grip)."""
    return float(np.linalg.norm(np.array(ctx.sp(Wr)) - np.array(ctx.sp(W_target))))
