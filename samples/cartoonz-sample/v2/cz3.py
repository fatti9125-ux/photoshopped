"""Cartoonz v2 character construction engine (original designs).

Every character is built as a small 3D construction (ellipsoid / tapered-capsule masses on a skeleton), projected
orthographically and drawn as 2D cel art:
  * all masses of one body part share ONE merged outline (rims first, fills after) -> no joint seams;
  * the silhouette is slightly irregular (seeded wobble), so it reads drawn, not vector-perfect;
  * one cel shadow tone follows the real contour away from the scene light;
  * true views come from body / head yaw (front, 3/4, profile, rear-3/4, rear) - features are placed on the head
    surface and appear, compress or vanish with the turn; nothing is a front body with pupils slid sideways;
  * arms and legs are two-bone IK chains with fixed lengths (no stretching), hands are 3D palms + fingers + thumb,
    so palm / thumb side follow the wrist automatically.
Units: 1.0 ~ one head height.  y down, z toward camera, x screen-right at yaw 0.
"""
import math, hashlib
import numpy as np

INK = '#2a1e24'


def f(v):
    return f'{v:.1f}'


def Rx(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def V(*a):
    return np.array(a, dtype=float)


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def seed_of(key):
    return int(hashlib.md5(key.encode()).hexdigest()[:8], 16)


# ------------------------------------------------------------------ 2D primitives
def wob_ellipse(cx, cy, rx, ry, ang, key, amp=0.018, n=44):
    rng = np.random.RandomState(seed_of(key) % (2 ** 31))
    ph = rng.uniform(0, 6.28, 3)
    ca, sa = math.cos(ang), math.sin(ang); pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1 + amp * (0.55 * math.sin(3 * t + ph[0]) + 0.3 * math.sin(5 * t + ph[1]) + 0.25 * math.sin(2 * t + ph[2]))
        x, y = rx * k * math.cos(t), ry * k * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def capsule2d(p1, r1, p2, r2, key='', amp=0.0, n=14, flat=False):
    (x1, y1), (x2, y2) = p1, p2
    dx, dy = x2 - x1, y2 - y1; d = math.hypot(dx, dy)
    if d < abs(r1 - r2) + 1e-6:
        r, (cx, cy) = (r1, p1) if r1 >= r2 else (r2, p2)
        return wob_ellipse(cx, cy, r, r, 0, key or 'c', amp)
    a = math.atan2(dy, dx); b = math.acos(max(-1, min(1, (r1 - r2) / d)))
    pts = []
    for i in range(n + 1):        # back cap around p1
        t = a + b + (2 * math.pi - 2 * b) * i / n
        pts.append((x1 + r1 * math.cos(t), y1 + r1 * math.sin(t)))
    if flat:                      # open garment end: straight cut instead of a round cap
        for t in (a - b, a + b):
            pts.append((x2 + r2 * math.cos(t), y2 + r2 * math.sin(t)))
    else:
        for i in range(n + 1):        # front cap around p2
            t = a - b + 2 * b * i / n
            pts.append((x2 + r2 * math.cos(t), y2 + r2 * math.sin(t)))
    if amp:
        rng = np.random.RandomState(seed_of(key) % (2 ** 31)); ph = rng.uniform(0, 6.28)
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        pts = [(cx + (x - cx) * (1 + amp * math.sin(i * 0.9 + ph)), cy + (y - cy) * (1 + amp * math.sin(i * 0.9 + ph))) for i, (x, y) in enumerate(pts)]
    return pts


def P(pts):
    return 'M' + ' L'.join(f'{f(x)},{f(y)}' for x, y in pts) + ' Z'


def taper(pts, w, ink=INK, ends=0.15):
    """filled tapered brush stroke along a polyline (hand-drawn interior line)."""
    pts = [np.array(p, float) for p in pts]
    if len(pts) < 2:
        return ''
    n = len(pts); L, R = [], []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        d = unit(b - a); nrm = np.array([-d[1], d[0]])
        t = i / (n - 1)
        k = min(1.0, t / ends, (1 - t) / ends) if ends > 0 else 1.0
        hw = w * 0.5 * (0.25 + 0.75 * max(0.0, k))
        L.append(p + nrm * hw); R.append(p - nrm * hw)
    poly = L + R[::-1]
    return f'<path d="{P(poly)}" fill="{ink}"/>'


def bez(p0, p1, p2, n=12):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in np.linspace(0, 1, n)]


# ------------------------------------------------------------------ projection of 3D masses
def proj_ellipsoid(C, R, radii):
    Q = R @ np.diag(1.0 / np.square(radii)) @ R.T
    M = Q[:2, :2] - np.outer(Q[:2, 2], Q[2, :2]) / Q[2, 2]
    w, v = np.linalg.eigh(M)
    rx, ry = 1 / math.sqrt(max(w[0], 1e-9)), 1 / math.sqrt(max(w[1], 1e-9))
    ang = math.atan2(v[1, 0], v[0, 0])
    return rx, ry, ang


class Part:
    __slots__ = ('poly', 'fill', 'shade', 'z', 'r', 'noshade')

    def __init__(self, poly, fill, shade, z, r, noshade=False):
        self.poly, self.fill, self.shade, self.z, self.r, self.noshade = poly, fill, shade, z, r, noshade


class Ctx:
    """camera/scale context: world (units) -> screen px."""

    def __init__(self, ox, oy, s, light=(-0.55, -0.83), lw=None, uid='x'):
        self.ox, self.oy, self.s = ox, oy, s
        self.light = unit(np.array(light, float))
        self.lw = lw if lw is not None else 0.0105 * s
        self.uid = uid; self.n = 0

    def sp(self, p):
        return (self.ox + p[0] * self.s, self.oy + p[1] * self.s)

    def id(self):
        self.n += 1
        return f'{self.uid}_{self.n}'


def ell_part(ctx, C, R, radii, fill, shade, key, amp=0.018, noshade=False):
    rx, ry, ang = proj_ellipsoid(C, R, np.array(radii, float))
    cx, cy = ctx.sp(C)
    return Part(wob_ellipse(cx, cy, rx * ctx.s, ry * ctx.s, ang, key, amp), fill, shade, C[2], max(rx, ry) * ctx.s, noshade)


def cap_part(ctx, A, ra, B, rb, fill, shade, key='', amp=0.0, flat=False):
    pa, pb = ctx.sp(A), ctx.sp(B)
    return Part(capsule2d(pa, ra * ctx.s, pb, rb * ctx.s, key, amp, flat=flat), fill, shade, (A[2] + B[2]) / 2, (ra + rb) / 2 * ctx.s)


def group(ctx, parts, lw=None, shade_k=0.20, extra=''):
    """one merged-outline body part: all rims, then fills per colour layer with a contour-following cel shadow."""
    if not parts:
        return ''
    lw = ctx.lw if lw is None else lw
    out = ''.join(f'<path d="{P(p.poly)}" fill="{INK}" stroke="{INK}" stroke-width="{f(2 * lw)}" stroke-linejoin="round"/>' for p in parts)
    i = 0
    while i < len(parts):
        j = i
        while j < len(parts) and parts[j].fill == parts[i].fill and parts[j].shade == parts[i].shade:
            j += 1
        lay = parts[i:j]
        if lay[0].noshade or lay[0].shade is None:
            out += ''.join(f'<path d="{P(p.poly)}" fill="{p.fill}"/>' for p in lay)
        else:
            cid = ctx.id()
            out += f'<clipPath id="k{cid}">' + ''.join(f'<path d="{P(p.poly)}"/>' for p in lay) + '</clipPath>'
            out += ''.join(f'<path d="{P(p.poly)}" fill="{p.shade}"/>' for p in lay)
            lx, ly = ctx.light
            out += f'<g clip-path="url(#k{cid})">' + ''.join(
                f'<path d="{P([(x + lx * shade_k * p.r, y + ly * shade_k * p.r) for x, y in p.poly])}" fill="{p.fill}"/>' for p in lay) + '</g>'
        i = j
    return out + extra


# ------------------------------------------------------------------ IK
def ik2(S, T, a, b, pole):
    d = T - S; dist = np.linalg.norm(d)
    dist = max(abs(a - b) + 1e-4, min(a + b - 1e-4, dist))
    u = unit(d)
    ca = (a * a + dist * dist - b * b) / (2 * a * dist); sa = math.sqrt(max(0.0, 1 - ca * ca))
    v = pole - u * np.dot(pole, u)
    if np.linalg.norm(v) < 1e-6:
        v = np.array([0.0, 0.0, -1.0]) - u * u[2]
    v = unit(v)
    E = S + u * a * ca + v * a * sa
    W = E + unit(S + u * dist - E) * b
    return E, W
