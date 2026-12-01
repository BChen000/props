"""Low-poly ships, planes and sea pieces for the 3D conspiracy episodes (numpy + meshkit; Z up, metres). Ships and planes
point their bow or nose along -Y, like the people and the man. Each builder returns a dict of named meshes, so an episode
can colour and light the parts separately.

  hull(l, beam, depth, sheer)      a ship's hull lofted from stations (a fine bow, a full midship, a rounded stern)
  liner(l, funnels)                a four-funnel 1910s ocean liner (hull, white upper works, funnels, masts, portholes strip)
  warship(l)                       a WWII destroyer escort (hull, superstructure, mast, funnel, guns)
  cruiser(l)                       a 1911 armoured cruiser with a ram bow (for the collision)
  freighter(l)                     a cargo ship / tanker (hull, bridge aft, deck cranes)
  avenger()                        a WWII single-engine torpedo bomber
  mariner()                        a WWII twin-engine gull-wing flying boat
  propeller(r, blades)             a big ship's propeller
  mine()                           a horned naval mine
  iceberg(seed, s)                 a faceted iceberg
  ocean_grid(size, n)              (xs, ys) for a dynamic water mesh, see ocean_mesh()
  ocean_mesh(xs, ys, t, amp)       triangle soup of a wavy sea at time t (positions, normals) for Renderer.set_dynamic
  bolt(p0, p1, seed)               a jagged lightning bolt as a thin tube
"""
import math
import numpy as np
import kitpaths  # noqa: F401
from meshkit import M, join, rotx, roty, rotz, box, plane, loft, ring, cyl, uvsphere, tube, jitter


def _station(beam, depth, fullness, n=10, deck=0.0):
    """A hull cross-section: points from the port deck edge down round the keel to the starboard deck edge."""
    pts = []
    for k in range(n + 1):
        a = math.pi * k / n
        x = -math.cos(a) * beam / 2
        y = -math.sin(a) * depth
        # fullness 0 = V-shaped, 1 = boxy
        xf = np.sign(x) * (abs(x) / (beam / 2 + 1e-9)) ** (1 - 0.6 * fullness) * beam / 2 if beam > 0 else 0.0
        yf = -depth * (math.sin(a) ** (1 - 0.7 * fullness))
        pts.append((xf, yf + deck))
    return pts


def hull(l=100.0, beam=12.0, depth=8.0, sheer=1.5, n=10):
    """Hull along -Y (bow at y = -l/2), keel at z = 0, deck edges at z = depth (+ sheer towards the ends). The loft closes
    each section across the top, which makes the deck."""
    rings = []
    for u in np.linspace(-0.5, 0.5, 15):
        t = abs(u) * 2
        if u < 0:                       # bow half: narrows to a stem
            w, full = beam * (1 - t ** 2.2), 0.2 + 0.7 * (1 - t)
        else:                           # stern half: narrows less
            w, full = beam * (1 - 0.55 * t ** 3), 0.3 + 0.6 * (1 - t)
        w = max(w, 0.02 * beam)
        d = depth * (1 - (0.06 * t if u > 0 else 0.0))
        z_deck = depth + sheer * t ** 2
        sec = _station(w, d, full, n)
        rings.append(np.array([(px, u * l, z_deck + pz) for px, pz in sec], float))
    m = loft(rings, True, True)
    v = m.v.copy()
    v[:, 2] -= v[:, 2].min()
    return M(v, m.f)


def liner(l=88.0, funnels=4):
    """A 1910s four-funnel liner, scaled down (about 88 m here; the real one was 269 m). Bow along -Y."""
    beam, depth = l * 0.105, l * 0.075
    h = hull(l, beam, depth, sheer=l * 0.012)
    out = dict(hull=h)
    top = h.v[:, 2].max()
    zt = depth
    out['white'] = join(box(beam * 0.84, l * 0.62, depth * 0.30, (0, l * 0.02, zt + depth * 0.15)),
                        box(beam * 0.72, l * 0.48, depth * 0.24, (0, l * 0.04, zt + depth * 0.42)),
                        box(beam * 0.5, l * 0.08, depth * 0.2, (0, -l * 0.22, zt + depth * 0.62)))
    fz = zt + depth * 0.54
    fun, caps = [], []
    for k in range(funnels):
        y = -l * 0.17 + k * l * 0.12
        f = cyl(beam * 0.11, beam * 0.10, depth * 0.75, 10, fz).scaled((1.0, 1.35, 1.0)).rotated(rotx(0.12), about=(0, y, fz)).moved((0, y, 0))
        fun.append(f)
        caps.append(cyl(beam * 0.112, beam * 0.105, depth * 0.17, 10, fz + depth * 0.62).scaled((1.0, 1.35, 1.0)).rotated(rotx(0.12), about=(0, y, fz)).moved((0, y, 0)))
    out['funnels'] = join(*fun)
    out['funnel_tops'] = join(*caps)
    out['masts'] = join(cyl(0.18, 0.12, depth * 2.0, 5, zt).moved((0, -l * 0.36, 0)), cyl(0.18, 0.12, depth * 1.8, 5, zt).moved((0, l * 0.36, 0)))
    out['windows'] = join(*[box(0.02, l * 0.80, 0.25, (sx * (beam * 0.5 - 0.02), l * 0.0, depth * 0.78)) for sx in (-1, 1)])
    out['band'] = join(*[box(0.03, l * 0.86, 0.35, (sx * (beam * 0.5 + 0.005), 0, depth * 0.98)) for sx in (-1, 1)])
    return out


def warship(l=60.0):
    """A WWII destroyer escort, bow along -Y."""
    beam, depth = l * 0.115, l * 0.07
    h = hull(l, beam, depth, sheer=l * 0.03)
    zt = depth
    return dict(hull=h,
                sup=join(box(beam * 0.55, l * 0.18, depth * 0.55, (0, -l * 0.08, zt + depth * 0.27)),
                         box(beam * 0.45, l * 0.08, depth * 0.5, (0, -l * 0.12, zt + depth * 0.75)),
                         box(beam * 0.5, l * 0.12, depth * 0.35, (0, l * 0.12, zt + depth * 0.17))),
                funnel=cyl(beam * 0.12, beam * 0.10, depth * 0.7, 8, zt + depth * 0.5).scaled((1, 1.6, 1)).moved((0, l * 0.02, 0)),
                mast=join(cyl(0.12, 0.08, depth * 1.9, 5, zt + depth).moved((0, -l * 0.10, 0)), box(beam * 0.5, 0.12, 0.12, (0, -l * 0.10, zt + depth * 2.3))),
                guns=join(cyl(0.9, 0.9, 0.6, 8, zt).moved((0, -l * 0.30, 0)), box(0.25, 3.2, 0.25, (0, -l * 0.30 - 1.6, zt + 0.4)),
                          cyl(0.9, 0.9, 0.6, 8, zt).moved((0, l * 0.30, 0)), box(0.25, 3.2, 0.25, (0, l * 0.30 + 1.6, zt + 0.4))))


def cruiser(l=70.0):
    beam, depth = l * 0.12, l * 0.075
    h = hull(l, beam, depth, sheer=l * 0.01)
    zt = depth
    ram = M(np.array([(-beam * 0.2, -l * 0.5 + 0.5, depth * 0.15), (beam * 0.2, -l * 0.5 + 0.5, depth * 0.15), (0, -l * 0.5 - 3.5, depth * 0.2),
                      (0, -l * 0.5 + 0.5, depth * 0.55)]), [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)])
    return dict(hull=join(h, ram),
                sup=join(box(beam * 0.5, l * 0.2, depth * 0.5, (0, -l * 0.1, zt + 0.25 * depth)), box(beam * 0.5, l * 0.12, depth * 0.4, (0, l * 0.15, zt + 0.2 * depth))),
                funnel=join(*[cyl(beam * 0.09, beam * 0.08, depth * 0.9, 8, zt + depth * 0.4).moved((0, y, 0)) for y in (-l * 0.02, l * 0.06)]),
                guns=join(cyl(1.0, 1.0, 0.7, 8, zt).moved((0, -l * 0.32, 0)), box(0.3, 4.0, 0.3, (0, -l * 0.32 - 2.0, zt + 0.45))))


def freighter(l=70.0, tanker=False):
    beam, depth = l * 0.14, l * 0.08
    h = hull(l, beam, depth, sheer=l * 0.01)
    zt = depth
    out = dict(hull=h, bridge=join(box(beam * 0.8, l * 0.12, depth * 0.9, (0, l * 0.36, zt + depth * 0.45)),
                                   box(beam * 0.6, l * 0.07, depth * 0.4, (0, l * 0.34, zt + depth * 1.1))),
               funnel=cyl(beam * 0.1, beam * 0.09, depth * 0.7, 8, zt + depth).moved((0, l * 0.42, 0)))
    if not tanker:
        out['cranes'] = join(*[join(cyl(0.2, 0.2, depth * 1.4, 5, zt).moved((0, y, 0)), box(0.2, depth * 1.5, 0.2, (0, y + depth * 0.6, zt + depth * 1.0)).rotated(rotx(0.6), about=(0, y, zt + depth * 1.3)))
                               for y in (-l * 0.25, -l * 0.05, l * 0.15)])
        out['cargo'] = join(*[box(beam * 0.7, l * 0.12, depth * 0.35, (0, y, zt + depth * 0.18)) for y in (-l * 0.30, -l * 0.15, 0.0, l * 0.15)])
    else:
        out['pipes'] = join(*[box(0.2, l * 0.7, 0.2, (sx * beam * 0.12, -l * 0.05, zt + 0.3)) for sx in (-1, 0, 1)])
    return out


def avenger(s=1.0):
    """A TBM Avenger: fat fuselage, mid wings, big glasshouse canopy, a ball turret behind it. Nose along -Y, about 12 m long."""
    rs = [(-6.0, 0.62, 0.62, 0.0), (-4.8, 0.78, 0.80, 0.05), (-2.5, 0.82, 0.92, 0.1), (0.5, 0.70, 0.80, 0.15), (3.5, 0.40, 0.45, 0.25),
          (5.8, 0.12, 0.15, 0.35)]
    rings = []
    for y, rx, rz, z in rs:
        rr = ring(10, rx, rz, 0.0)
        rings.append(np.stack([rr[:, 0], np.full(10, y), rr[:, 1] + z], 1))
    fus = loft(rings, True, True)
    wing = M(np.array([(-8.2, -2.2, 0.0), (8.2, -2.2, 0.0), (8.2, -0.9, 0.05), (-8.2, -0.9, 0.05), (-1.0, -3.5, -0.1), (1.0, -3.5, -0.1),
                       (1.0, 0.2, -0.1), (-1.0, 0.2, -0.1)]),
             [(4, 5, 6, 7), (0, 4, 7, 3), (5, 1, 2, 6)])
    wing = join(box(16.4, 2.0, 0.25, (0, -1.8, -0.15)))
    tail = join(box(5.6, 1.1, 0.12, (0, 5.0, 0.35)), box(0.12, 1.6, 2.2, (0, 5.2, 1.3)))
    canopy = join(box(0.9, 3.4, 0.6, (0, -1.4, 0.95)), uvsphere(8, 6, 0.42).moved((0, 1.0, 1.0)))
    prop = cyl(1.6, 1.6, 0.05, 14, 0).rotated(rotx(math.pi / 2)).moved((0, -6.15, 0.0))
    under = box(1.0, 4.0, 0.5, (0, -1.0, -0.75))
    sc = (s, s, s)
    return dict(body=join(fus, wing, tail, under).scaled(sc), canopy=canopy.scaled(sc), prop=prop.scaled(sc))


def mariner(s=1.0):
    """A PBM Mariner: a deep boat hull, gull wings with two engines, twin tail fins. Nose along -Y, about 24 m long."""
    rs = [(-12, 0.3, 0.8, 1.0), (-10.5, 1.2, 1.8, 1.0), (-6, 1.6, 2.3, 1.0), (2, 1.5, 2.2, 1.1), (7, 0.9, 1.3, 1.6), (12, 0.3, 0.5, 2.4)]
    rings = []
    for y, rx, rz, z in rs:
        rr = ring(10, rx, rz, 0.0)
        rings.append(np.stack([rr[:, 0], np.full(10, y), rr[:, 1] + z], 1))
    hullm = loft(rings, True, True)
    gull = []
    for sx in (-1, 1):
        gull.append(box(5.0, 3.0, 0.4, (0, 0, 0)).rotated(roty(-sx * 0.45)).moved((sx * 2.2, -2.0, 4.2)))
        gull.append(box(11.0, 2.6, 0.35, (sx * 10.0, -2.0, 5.3)))
        gull.append(cyl(0.75, 0.6, 3.6, 10, 0).rotated(rotx(math.pi / 2)).moved((sx * 4.6, -2.2, 5.0)))
        gull.append(box(0.3, 1.2, 1.0, (sx * 14.5, -1.8, 4.6)))
    tail = join(box(9.0, 2.0, 0.25, (0, 11.0, 3.0)).rotated(roty(0.0)), *[box(0.2, 2.2, 3.0, (sx * 4.3, 11.3, 4.2)) for sx in (-1, 1)])
    props = join(*[cyl(1.8, 1.8, 0.05, 14, 0).rotated(rotx(math.pi / 2)).moved((sx * 4.6, -4.1, 5.0)) for sx in (-1, 1)])
    sc = (s, s, s)
    return dict(body=join(hullm, *gull, tail).scaled(sc), props=props.scaled(sc),
                canopy=box(1.4, 2.0, 0.5, (0, -8.0, 3.2)).scaled(sc))


def propeller(r=3.5, blades=3):
    parts = [cyl(r * 0.18, r * 0.14, r * 0.5, 10, -r * 0.25).rotated(rotx(math.pi / 2))]
    for k in range(blades):
        a = 2 * math.pi * k / blades
        bl = M(np.array([(0.0, 0.0, r * 0.15), (r * 0.35, -0.12 * r, r * 0.5), (r * 0.42, 0.05 * r, r * 1.0), (0.05 * r, 0.12 * r, r * 0.9),
                         (-0.05 * r, 0.0, r * 0.2)]), [(0, 1, 2, 3, 4)])
        bl = join(bl, M(bl.v + [0, 0.06 * r, 0], [f[::-1] for f in bl.f]))
        parts.append(bl.rotated(roty(a)))
    return join(*parts)


def mine():
    m = [uvsphere(12, 8, 0.6)]
    for d in ((0, 0, 1), (0.8, 0, 0.6), (-0.8, 0, 0.6), (0, 0.8, 0.6), (0, -0.8, 0.6), (0.6, 0.6, 0), (-0.6, -0.6, 0)):
        d = np.array(d, float); d /= np.linalg.norm(d)
        m.append(tube([d * 0.55, d * 0.85], 0.06, 5))
    return join(*m)


def iceberg(seed=0, s=1.0):
    g = np.random.default_rng(seed)
    sp = uvsphere(10, 7, 1.0)
    v = sp.v.copy()
    v *= g.uniform(0.75, 1.25, (len(v), 1))
    v[:, 2] = np.where(v[:, 2] > 0, v[:, 2] * 1.6, v[:, 2] * 0.6)
    v[:, :2] *= np.where(v[:, 2:3] > 1.0, 0.6, 1.0)
    return M(v * s, sp.f)


def ocean_grid(size=400.0, n=60, center=(0.0, 0.0)):
    xs = np.linspace(-size / 2, size / 2, n) + center[0]
    ys = np.linspace(-size / 2, size / 2, n) + center[1]
    return xs, ys


WAVES = [((0.035, 0.012), 1.0, 1.1), ((-0.02, 0.04), 0.7, 1.6), ((0.07, -0.05), 0.35, 2.3), ((0.11, 0.08), 0.18, 3.1)]


def ocean_z(X, Y, t, amp=1.0):
    z = np.zeros_like(X, float)
    for (kx, ky), a, w in WAVES:
        z += a * amp * np.sin(2 * math.pi * (kx * X + ky * Y) + w * t)
    return z


def ocean_mesh(xs, ys, t, amp=1.0, col=(0.03, 0.08, 0.12), offset=(0.0, 0.0, 0.0)):
    """Triangle soup of the sea at time t: dict(pos, nrm, uv, col) for Renderer.set_dynamic."""
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    Z = ocean_z(X, Y, t, amp)
    V = np.stack([X, Y, Z], -1) + np.asarray(offset, float)
    a, b, c, d = V[:-1, :-1], V[1:, :-1], V[1:, 1:], V[:-1, 1:]
    T1 = np.stack([a, b, c], -2).reshape(-1, 3, 3); T2 = np.stack([a, c, d], -2).reshape(-1, 3, 3)
    P = np.concatenate([T1, T2])
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    N = np.repeat(n[:, None], 3, 1)
    cc = np.broadcast_to(np.asarray(col, np.float32), (len(P) * 3, 3))
    return dict(pos=P.reshape(-1, 3).astype(np.float32), nrm=N.reshape(-1, 3).astype(np.float32),
                uv=np.zeros((len(P) * 3, 2), np.float32), col=np.ascontiguousarray(cc, dtype=np.float32))


def bolt(p0, p1, seed=0, r=0.6, n=14):
    g = np.random.default_rng(seed)
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    pts = [p0 + (p1 - p0) * k / n + (g.normal(0, 1, 3) * np.linalg.norm(p1 - p0) * 0.04 if 0 < k < n else 0) for k in range(n + 1)]
    return tube(np.array(pts), r, 4)
