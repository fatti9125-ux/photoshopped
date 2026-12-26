"""One-silhouette limbs: the arm (upper + fore + palm) is a single unioned outline with a softened elbow,
so no joint seam or ball shows. The sleeve is one tube whose outline is dropped where it runs into the shirt at the shoulder."""
import numpy as np
from shapely.geometry import Polygon, Point, MultiPolygon, LineString, MultiLineString, GeometryCollection
from shapely.ops import unary_union
from cz3 import INK, f


def G(poly):
    g = Polygon(poly)
    return g if g.is_valid else g.buffer(0)


def _rings(g):
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        return [p for p in g.geoms if isinstance(p, Polygon)]
    return []


def gpath(g):
    d = ''
    for p in _rings(g):
        for ring in [p.exterior] + list(p.interiors):
            c = list(ring.coords)
            if len(c) < 3:
                continue
            d += 'M' + ' L'.join(f'{f(x)},{f(y)}' for x, y in c) + ' Z '
    return d


def lpath(g):
    if g.is_empty:
        return ''
    if isinstance(g, LineString):
        ls = [g]
    elif isinstance(g, (MultiLineString, GeometryCollection)):
        ls = [x for x in g.geoms if isinstance(x, LineString)]
    else:
        return ''
    return ''.join('M' + ' L'.join(f'{f(x)},{f(y)}' for x, y in l.coords) + ' ' for l in ls if len(l.coords) > 1)


def closing(g, k):
    return g.buffer(k, 12).buffer(-k, 12) if k > 0 else g


def shaded(ctx, g, fill, shade, r, k=0.22):
    """fill + contour-following cel shadow (shade colour, then base colour shifted toward the light, clipped)."""
    d = gpath(g)
    if not d:
        return ''
    if shade is None:
        return f'<path d="{d}" fill="{fill}" fill-rule="evenodd"/>'
    cid = ctx.id()
    lx, ly = ctx.light
    from shapely.affinity import translate
    d2 = gpath(translate(g, lx * k * r, ly * k * r))
    return (f'<clipPath id="q{cid}"><path d="{d}"/></clipPath><path d="{d}" fill="{shade}"/>'
            f'<g clip-path="url(#q{cid})"><path d="{d2}" fill="{fill}"/></g>')


def rim(g, lw):
    d = gpath(g)
    return f'<path d="{d}" fill="{INK}" stroke="{INK}" stroke-width="{f(2 * lw)}" stroke-linejoin="round"/>' if d else ''


def stroke(lines, lw):
    d = lpath(lines)
    return f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{f(2 * lw)}" stroke-linejoin="round" stroke-linecap="round"/>' if d else ''


def unite(polys):
    return unary_union([G(p) for p in polys if len(p) > 2])


def ring(g, lw):
    """outline as a filled band OUTSIDE the shape (no ink under the fill): a clipped re-draw of it shows no seam."""
    d = gpath(g.buffer(lw, 8).difference(g))
    return f'<path d="{d}" fill="{INK}" fill-rule="evenodd"/>' if d else ''
