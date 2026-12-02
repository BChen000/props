"""Low-poly set pieces for the 3D conspiracy episodes, in the style of ../lowpoly-sets (numpy + meshkit, Z up, metres,
the front faces -Y). Each returns meshkit meshes, or (mesh, per-face colours) where colour varies across faces.

  heightfield(xs, ys, zf, colf)    a faceted ground from a height function, with per-face colours from a colour function
  conifer(seed, h)                 a spruce or cedar: stacked jagged cones on a trunk -> (mesh, cols)
  scatter(parts, pts)              many copies of a (mesh, cols) placed at (x, y, z, yaw, scale) -> one (mesh, cols)
  ridge_tent(l, w, h)              an A-frame ridge tent (canvas, end walls), its cut flap and the dark slit behind it
  logs(n)                          a burned-out campfire: charred logs in a star
  fallen_trunk(l, r)               a bare, fallen tree trunk along +X
  lattice(path, w)                 not here: see ship pieces in the episodes
"""
import math
import numpy as np
import kitpaths  # noqa: F401
from meshkit import M, join, rotx, roty, rotz, box, plane, loft, ring, cyl, uvsphere, jitter


def nfaces(m):
    return sum(len(f) - 2 for f in m.f)


def heightfield(xs, ys, zf, colf=None, col=(0.5, 0.5, 0.5)):
    """Triangles of a grid over xs x ys with z = zf(X, Y); colf(cx, cy, cz, nz) -> (n,3) colours per triangle."""
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    Z = zf(X, Y)
    nx, ny = len(xs), len(ys)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    f = []
    for i in range(nx - 1):
        for j in range(ny - 1):
            a = i * ny + j
            b, c, d = a + ny, a + ny + 1, a + 1
            if (i + j) % 2:
                f += [(a, b, c), (a, c, d)]
            else:
                f += [(a, b, d), (b, c, d)]
    m = M(v, f)
    if colf is None:
        return m, np.tile(np.asarray(col, float), (len(f), 1))
    F = np.array(f)
    P = v[F]
    cen = P.mean(1)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    return m, colf(cen[:, 0], cen[:, 1], cen[:, 2], np.abs(n[:, 2]))


def noise2(X, Y, seed=0, octaves=((0.02, 1.0), (0.05, 0.45), (0.13, 0.2), (0.31, 0.08))):
    """Cheap smooth noise: sums of rotated sines (enough for low-poly ground)."""
    g = np.random.default_rng(seed)
    out = np.zeros_like(X, float)
    for f, a in octaves:
        for k in range(3):
            th = g.uniform(0, math.pi); ph = g.uniform(0, 6.3)
            out += a / 3 * np.sin(f * (X * math.cos(th) + Y * math.sin(th)) * 2 * math.pi + ph)
    return out


def conifer(seed=0, h=9.0, tiers=5, r0=0.32, green=(0.05, 0.11, 0.07), trunk=(0.10, 0.06, 0.04), snow=0.0, cedar=False, n=9):
    """A spruce (or a broader, flatter-topped cedar): jagged cone tiers on a trunk. Returns (mesh, cols)."""
    g = np.random.default_rng(seed)
    parts, cols = [], []

    def put(m, c):
        parts.append(m); cols.extend([c] * nfaces(m))
    tr = cyl(h * 0.035, h * 0.022, h * 0.35, 6 if n > 6 else 4, 0, caps=False)
    put(tr, trunk)
    base = h * 0.16
    for k in range(tiers):
        u = k / max(tiers - 1, 1)
        z0 = base + (h - base) * u * 0.78
        rad = h * r0 * (1.0 - 0.72 * u) * (1.25 if cedar else 1.0)
        th = (h - base) * (0.34 if not cedar else 0.26)
        rr = ring(n, rad, rad, z0, phase=g.uniform(0, 1))
        rr[:, :2] *= (1 + g.uniform(-0.18, 0.18, n))[:, None]
        rr[:, 2] -= g.uniform(0, 0.12 * th, n)
        top = np.array([[g.normal(0, 0.03 * rad), g.normal(0, 0.03 * rad), z0 + th]])
        m = loft([rr, np.repeat(top, n, 0)], True, False)
        c = np.array(green) * (0.85 + 0.3 * g.random())
        if snow > 0:
            c = c * (1 - snow) + np.array([0.62, 0.66, 0.74]) * snow * (0.6 + 0.4 * u)
        put(m, tuple(c))
    m = join(*parts)
    return m, np.array(cols)


def scatter(proto, pts):
    """proto: (mesh, cols) or a list of them (cycled); pts: rows of (x, y, z, yaw_rad, scale). Returns one (mesh, cols)."""
    protos = proto if isinstance(proto, list) else [proto]
    ms, cs = [], []
    for k, (x, y, z, yaw, s) in enumerate(pts):
        m, c = protos[k % len(protos)]
        ms.append(m.scaled((s, s, s)).rotated(rotz(yaw)).moved((x, y, z)))
        cs.append(c)
    return join(*ms), np.concatenate(cs)


def ridge_tent(l=4.0, w=1.8, h=1.15, cut=True):
    """An A-frame ridge tent along X, front (downhill) slope facing -Y. Returns dict: canvas, ends, ropes, slit, flap.
    The flap is a triangle hinged at its top edge, at FLAP_HINGE (local), opening outwards about +X."""
    hw = w / 2
    v = np.array([(-l / 2, -hw, 0), (l / 2, -hw, 0), (l / 2, 0, h), (-l / 2, 0, h), (l / 2, hw, 0), (-l / 2, hw, 0)], float)
    canvas = M(v, [(0, 1, 2, 3), (3, 2, 4, 5)])
    ends = M(np.array([(-l / 2, -hw, 0), (-l / 2, 0, h), (-l / 2, hw, 0), (l / 2, -hw, 0), (l / 2, 0, h), (l / 2, hw, 0)], float),
             [(0, 2, 1), (3, 4, 5)])
    poles = join(cyl(0.02, 0.02, h + 0.15, 4, 0).moved((-l / 2 - 0.02, 0, 0)), cyl(0.02, 0.02, h + 0.15, 4, 0).moved((l / 2 + 0.02, 0, 0)))
    out = dict(canvas=canvas, ends=ends, poles=poles)
    if cut:
        # a long diagonal slash in the front slope (dark, just under the canvas) and a loose flap hinged above it
        def on_slope(x, s_):
            return np.array([x, -hw * (1 - s_), h * s_])
        a, b = 0.15, 1.55
        p0, p1 = on_slope(a, 0.22), on_slope(b, 0.62)
        up = on_slope(0, 0.1) - on_slope(0, 0.0); up /= np.linalg.norm(up)
        wv = up * 0.055
        mid = (p0 + p1) / 2
        slit = M(np.array([p0, mid - wv, p1, mid + wv]) + [0, -0.012, 0], [(0, 1, 2, 3)])
        flap = M(np.array([p0 + up * 0.02, p1 + up * 0.02, mid + up * 0.02 - up * 0.30 + (p1 - p0) * 0.12]) + [0, -0.02, 0], [(0, 1, 2)])
        out.update(slit=slit, flap=flap, flap_hinge=(p0 + up * 0.02, p1 + up * 0.02))
    return out


def logs(n=5, r=0.06, ln=0.8, seed=3):
    g = np.random.default_rng(seed)
    ms = []
    for k in range(n):
        a = 2 * math.pi * k / n + g.uniform(-0.2, 0.2)
        m = cyl(r, r * 0.8, ln, 6, 0).rotated(roty(math.pi / 2 - 0.25)).rotated(rotz(a)).moved((0.0, 0.0, 0.05))
        ms.append(jitter(m, 0.01, k))
    return join(*ms)


def fallen_trunk(l=8.0, r=0.16, seed=0, stubs=4, sides=6):
    g = np.random.default_rng(seed)
    m = cyl(r, r * 0.55, l, sides, 0, caps=stubs > 0).rotated(roty(math.pi / 2))
    st = [cyl(0.03, 0.01, 0.5, 4, 0).rotated(rotx(g.uniform(-1, 1))).moved((x, 0, 0)) for x in g.uniform(0.3 * l, 0.9 * l, stubs)]
    return join(m, *st) if st else m


def standing_snag(h=7.0, r=0.17, seed=0):
    """A dead, stripped trunk still standing (the Tunguska 'telegraph pole' forest at ground zero)."""
    g = np.random.default_rng(seed)
    m = cyl(r, r * 0.4, h, 6, 0)
    stubs = [cyl(0.04, 0.01, 0.6, 4, 0).rotated(rotx(g.uniform(0.6, 1.2))).rotated(rotz(g.uniform(0, 6.3))).moved((0, 0, z))
             for z in g.uniform(0.4 * h, 0.9 * h, 3)]
    return join(m, *stubs)
