"""Mid-level shapes several packs share: frames, handles, knobs, legs, cords and the like (metres, Z up)."""
import math

import numpy as np

from .core import (Mesh, join, box_at, rbox, lathe, cylinder, tube, sweep, bezier, extrude, rotz)


def rbox_at(x0, y0, z0, x1, y1, z1, r, seg=3):
    return rbox(x1 - x0, y1 - y0, z1 - z0, r, seg, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def frame(w, h, t, d, c=(0, 0, 0), r=0.0):
    """A rectangular frame (picture or window frame) in the XZ plane, w x h outside, bar width t, depth d (Y)."""
    cx, cy, cz = c
    parts = [
        box_at(cx - w / 2, cy - d / 2, cz + h / 2 - t, cx + w / 2, cy + d / 2, cz + h / 2),
        box_at(cx - w / 2, cy - d / 2, cz - h / 2, cx + w / 2, cy + d / 2, cz - h / 2 + t),
        box_at(cx - w / 2, cy - d / 2, cz - h / 2 + t, cx - w / 2 + t, cy + d / 2, cz + h / 2 - t),
        box_at(cx + w / 2 - t, cy - d / 2, cz - h / 2 + t, cx + w / 2, cy + d / 2, cz + h / 2 - t),
    ]
    if r > 0:
        parts = [rbox(*(m.v.max(0) - m.v.min(0)), r, 2, (m.v.max(0) + m.v.min(0)) / 2) for m in parts]
    return join(*parts)


def pull_handle(w, standoff=0.025, r=0.006, c=(0, 0, 0), seg=10):
    """A bar handle on two legs, in the XZ plane sticking out toward -Y (drawer and door pulls)."""
    k = min(standoff * 0.6, w * 0.2)
    path = np.vstack([
        [(-w / 2, 0.004, 0)],
        bezier((-w / 2, 0.0, 0), (-w / 2, -standoff, 0), (-w / 2, -standoff, 0), (-w / 2 + k, -standoff, 0), 6)[1:],
        bezier((w / 2 - k, -standoff, 0), (w / 2, -standoff, 0), (w / 2, -standoff, 0), (w / 2, 0.0, 0), 6),
        [(w / 2, 0.004, 0)],
    ])
    return tube(path, r, seg).moved(c)


def cup_pull(w, h, c=(0, 0, 0)):
    """A bin/cup pull (filing cabinets): a shallow curved shell facing -Y."""
    prof = np.array([(-w / 2, 0), (w / 2, 0), (w / 2 * 0.9, -h * 0.25), (w * 0.35, -h * 0.55), (0, -h * 0.62),
                     (-w * 0.35, -h * 0.55), (-w / 2 * 0.9, -h * 0.25)])
    m = extrude(prof, 0.018, -0.009)               # in XY, z from -0.009 to 0.009
    m = m.rx(90)                                    # lay the outline in XZ: depth along Y
    return m.moved(c)


def knob(r, h, c=(0, 0, 0), seg=24, facing="-y"):
    """A round knob (mushroom), base at c, sticking out toward -Y (or +Z with facing='+z')."""
    prof = [(0, 0), (r * 0.55, 0), (r * 0.5, h * 0.35), (r * 0.95, h * 0.6), (r, h * 0.8), (r * 0.8, h), (0, h)]
    m = lathe(prof, seg)
    if facing == "-y":
        m = m.rx(90)
    return m.moved(c)


def tapered_leg(h, r0, r1, c=(0, 0, 0), seg=16, foot=None):
    """A round leg tapering from r0 (top) to r1 (bottom), standing on the floor at c."""
    prof = [(0, 0), (r1, 0), (r1 * 1.02, h * 0.02), (r0, h * 0.94), (r0 * 1.05, h * 0.97), (r0, h), (0, h)]
    return lathe(prof, seg).moved(c)


def square_leg(h, w0, w1, c=(0, 0, 0)):
    """A square leg tapering from w0 (top) to w1 (bottom)."""
    from .core import loft
    def sq(w, z):
        return np.array([(-w / 2, -w / 2, z), (w / 2, -w / 2, z), (w / 2, w / 2, z), (-w / 2, w / 2, z)])
    return loft([sq(w1, 0), sq(w0, h)]).moved(c)


def caster(r, c=(0, 0, 0)):
    """An office-chair caster: a small wheel under a fork, its axle at height r."""
    wheel = cylinder(r, r * 0.8, 16, -r * 0.4).ry(90).moved((0, 0, r))
    fork = box_at(-r * 0.55, -r * 0.5, r * 0.6, r * 0.55, r * 0.5, r * 2.1)
    return join(wheel, fork).moved(c)


def cord(p0, p1, sag=0.1, r=0.004, n=24, seg=8):
    """A rope, cable or string hanging between two points with a parabolic sag."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    s = np.linspace(0, 1, n)[:, None]
    pts = p0 * (1 - s) + p1 * s
    pts[:, 2] -= sag * 4 * s[:, 0] * (1 - s[:, 0])
    return tube(pts, r, seg)


def helix_path(r, pitch, turns, n_per_turn=48, c=(0, 0, 0), a0=0.0, z_dir=1.0):
    n = max(2, int(turns * n_per_turn) + 1)
    a = a0 + np.linspace(0, 2 * math.pi * turns, n)
    z = np.linspace(0, pitch * turns, n) * z_dir
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), c[2] + z]


def coil_cord(p0, p1, coil_r=0.008, wire_r=0.0022, turns=None, n_per_turn=16):
    """A coiled telephone cord between two points (a helix around the straight line)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    turns = turns or max(3, int(L / (coil_r * 1.4)))
    t = (p1 - p0) / L
    a = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(t, a)
    u /= np.linalg.norm(u)
    w = np.cross(t, u)
    n = turns * n_per_turn + 1
    s = np.linspace(0, 1, n)
    ang = 2 * math.pi * turns * s
    pts = p0 + np.outer(s * L, t) + coil_r * (np.outer(np.cos(ang), u) + np.outer(np.sin(ang), w))
    return tube(pts, wire_r, 6)


def screw_head(r, c=(0, 0, 0), facing="-y"):
    m = lathe([(0, 0), (r, 0), (r * 0.9, r * 0.35), (0, r * 0.45)], 12)
    if facing == "-y":
        m = m.rx(90)
    return m.moved(c)


def slab_arc(r_in, r_out, z0, z1, a0, a1, seg=24):
    """A curved slab: the part of a thick-walled cylinder between angles a0 and a1 (degrees), with closed ends."""
    path_a = np.radians(np.linspace(a0, a1, seg + 1))
    rm, t = (r_in + r_out) / 2, (r_out - r_in)
    path = np.c_[rm * np.cos(path_a), rm * np.sin(path_a), np.zeros_like(path_a)]
    prof = np.array([(-t / 2, z0), (t / 2, z0), (t / 2, z1), (-t / 2, z1)])
    # sweep's x axis is the right of travel; travelling CCW, right is outward
    return sweep(prof, path, mode="up")


def stripes_on_cylinder(r, z0, z1, n, seg=32, width_frac=0.5):
    """Spiral-free horizontal bands on a cylinder wall (barber or warning stripes)."""
    bands = []
    for k in range(n):
        a = z0 + (z1 - z0) * k / n
        b = a + (z1 - z0) / n * width_frac
        bands.append(lathe([(r, a), (r, b)], seg))
    return join(*bands)


def ring_of(mesh_fn, n, radius, z=0.0, phase=0.0):
    out = []
    for k in range(n):
        a = phase + 2 * math.pi * k / n
        out.append(mesh_fn(k).rotated(rotz(a)).moved((radius * math.cos(a), radius * math.sin(a), z)))
    return join(*out)


def beam(p0, p1, sx, sy, up=(0, 0, 1)):
    """A box beam from p0 to p1 with a sx (sideways) by sy (up-ish) cross-section."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    t = p1 - p0
    L = np.linalg.norm(t)
    t /= L
    side = np.cross(t, up)
    if np.linalg.norm(side) < 1e-6:
        side = np.cross(t, [1.0, 0, 0])
    side /= np.linalg.norm(side)
    n = np.cross(side, t)
    v = []
    for a in (0.0, L):
        for ss, nn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(p0 + t * a + side * ss * sx / 2 + n * nn * sy / 2)
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    m = Mesh(np.array(v), f)
    return m if m.volume() > 0 else m.flipped()
