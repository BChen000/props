"""Tile outlines for the path designs (pathbase.tile_shape): every function returns a counter-clockwise outline
(x, z) whose point count doesn't depend on `inset`, so a full outline and its inset version can be paired by
meshkit's prism."""
import math

import meshkit as MK


def _rot(cx, cz, rot, pts):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + x * c - z * s, cz + x * s + z * c) for x, z in pts]


def rrect(cx, cz, hx, hz, rad, rot=0.0, inset=0.0, n=6):
    """A rounded rectangle, half sizes hx (along rot) and hz, corner radius rad."""
    hx, hz = hx - inset, hz - inset
    r = max(0.04, rad - inset)
    pts = []
    for qx, qz, a0 in ((1, 1, 0.0), (-1, 1, 0.5 * math.pi), (-1, -1, math.pi), (1, -1, 1.5 * math.pi)):
        ox, oz = qx * (hx - r), qz * (hz - r)
        for i in range(n):
            a = a0 + 0.5 * math.pi * i / (n - 1)
            pts.append((ox + r * math.cos(a), oz + r * math.sin(a)))
    return MK._ccw(_rot(cx, cz, rot, pts))


def pill(cx, cz, half_len, rad, rot=0.0, inset=0.0, n=12):
    """A stadium (capsule outline): straight sides 2 * half_len long along rot, round ends of radius rad."""
    return rrect(cx, cz, half_len + rad, rad, rad, rot, inset, n)


def heart(cx, cz, size, rot=0.0, inset=0.0, n=56):
    """A heart about 2 * size across, its point at angle rot (radians, in the x-z plane)."""
    raw = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        raw.append((x, y))
    mx = sum(p[0] for p in raw) / n
    my = sum(p[1] for p in raw) / n
    k = size / 16.5 * max(0.2, (size - inset) / size)
    pts = [(-(y - my) * k, (x - mx) * k) for x, y in raw]      # the point (y = -17) faces +x before turning
    return MK._ccw(_rot(cx, cz, rot, pts))


def key(r_in, r_out, ang, half_w, inset=0.0):
    """A piano key that sticks out of a pole: a long rectangle from radius r_in to r_out along angle ang."""
    c, s = math.cos(ang), math.sin(ang)
    a, b, w = r_in + inset, r_out - inset, half_w - inset
    pts = [(a * c - w * s, a * s + w * c), (b * c - w * s, b * s + w * c),
           (b * c + w * s, b * s - w * c), (a * c + w * s, a * s - w * c)]
    return MK._ccw(pts)
