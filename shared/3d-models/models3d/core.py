"""Geometry core of shared/3d-models: polygon meshes in numpy and the primitives every model is built from.

Conventions (the same as ../../lowpoly-gl and ../../../kids-songs/lowpoly-sets): metres, Z up, a model's front faces
-Y, faces wind counter-clockwise seen from outside. A Mesh has .v (n, 3), .f (polygons as index tuples) and optional
per-face .uv, and its tris() matches meshkit.M, so meshkit.add(name, mesh, colour) takes it as it is.
"""
import math

import numpy as np

EPS = 1e-12


class Mesh:
    def __init__(self, v, f, uv=None):
        self.v = np.asarray(v, np.float64).reshape(-1, 3)
        self.f = [tuple(int(i) for i in ff) for ff in f]
        self.uv = uv

    def copy(self):
        return Mesh(self.v.copy(), list(self.f), None if self.uv is None else [list(u) for u in self.uv])

    def moved(self, t):
        m = self.copy()
        m.v += np.asarray(t, float)
        return m

    def scaled(self, s, about=(0, 0, 0)):
        s = np.broadcast_to(np.asarray(s, float), (3,))
        a = np.asarray(about, float)
        m = self.copy()
        m.v = (m.v - a) * s + a
        return m.flipped() if np.prod(s) < 0 else m

    def rotated(self, R, about=(0, 0, 0)):
        a = np.asarray(about, float)
        m = self.copy()
        m.v = (m.v - a) @ np.asarray(R, float).T + a
        return m

    def rx(self, deg, about=(0, 0, 0)):
        return self.rotated(rotx(math.radians(deg)), about)

    def ry(self, deg, about=(0, 0, 0)):
        return self.rotated(roty(math.radians(deg)), about)

    def rz(self, deg, about=(0, 0, 0)):
        return self.rotated(rotz(math.radians(deg)), about)

    def flipped(self):
        m = self.copy()
        m.f = [ff[::-1] for ff in m.f]
        if m.uv is not None:
            m.uv = [u[::-1] for u in m.uv]
        return m

    def tris(self):
        tri, tuv = [], []
        for k, ff in enumerate(self.f):
            for j in range(1, len(ff) - 1):
                tri.append((ff[0], ff[j], ff[j + 1]))
                if self.uv is not None:
                    u = self.uv[k]
                    tuv.append((u[0], u[j], u[j + 1]))
        tri = np.array(tri, np.int64).reshape(-1, 3)
        return tri, (np.array(tuv, np.float64) if self.uv is not None else None)

    def bounds(self):
        return self.v.min(0), self.v.max(0)

    def volume(self):
        """Signed volume (positive for a closed mesh whose faces point out)."""
        tri, _ = self.tris()
        p = self.v[tri]
        return float(np.einsum("ij,ij->i", p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() / 6.0)


def join(*ms):
    ms = [m for m in ms if m is not None and len(m.f)]
    if not ms:
        return Mesh(np.zeros((0, 3)), [])
    v, f, uvs, off = [], [], [], 0
    has_uv = all(m.uv is not None for m in ms)
    for m in ms:
        v.append(m.v)
        f += [tuple(i + off for i in ff) for ff in m.f]
        if has_uv:
            uvs += m.uv
        off += len(m.v)
    return Mesh(np.concatenate(v), f, uvs if has_uv else None)


def rotx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def roty(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot_between(a, b):
    """Rotation matrix turning unit vector a onto unit vector b."""
    a = np.asarray(a, float) / np.linalg.norm(a)
    b = np.asarray(b, float) / np.linalg.norm(b)
    v, c = np.cross(a, b), float(np.dot(a, b))
    if c < -1 + 1e-9:
        p = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 1.0, 0])
        p -= a * np.dot(p, a)
        p /= np.linalg.norm(p)
        return 2 * np.outer(p, p) - np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


# ------------------------------------------------------------------------------------------------- primitives
def box(sx, sy, sz, c=(0, 0, 0)):
    x, y, z = sx / 2, sy / 2, sz / 2
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return Mesh(np.array(v) + c, f)


def box_at(x0, y0, z0, x1, y1, z1):
    return box(x1 - x0, y1 - y0, z1 - z0, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def rrect(hx, hy, r, seg=4):
    """Rounded rectangle outline (CCW), half sizes hx, hy, corner radius r (4 * (seg + 1) points)."""
    r = min(r, hx, hy)
    pts = []
    for cx, cy, a0 in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        for j in range(seg + 1):
            a = math.radians(a0 + 90 * j / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return np.array(pts)


def rbox(sx, sy, sz, r, seg=4, c=(0, 0, 0)):
    """Box with rounded edges and corners (radius r), centred on c."""
    r = min(r, sx / 2, sy / 2, sz / 2)
    hx, hy, hz = sx / 2 - r, sy / 2 - r, sz / 2 - r
    rings = []
    for j in range(seg + 1):
        phi = -math.pi / 2 + math.pi / 2 * j / seg
        rings.append((-hz + r * math.sin(phi), r * math.cos(phi)))
    for j in range(seg + 1):
        phi = math.pi / 2 * j / seg
        rings.append((hz + r * math.sin(phi), r * math.cos(phi)))
    loops = []
    for z, rho in rings:
        pts = []
        for cx, cy, a0 in ((hx, hy, 0), (-hx, hy, 90), (-hx, -hy, 180), (hx, -hy, 270)):
            for k in range(seg + 1):
                a = math.radians(a0 + 90 * k / seg)
                pts.append((cx + rho * math.cos(a), cy + rho * math.sin(a), z))
        loops.append(np.array(pts))
    return loft(loops).moved(c)


def loft(rings, cap0=True, cap1=True):
    """Rings (each (n, 3), same n, CCW seen from +Z), bottom to top; quads between them, fan caps."""
    n = len(rings[0])
    v = np.concatenate([np.asarray(r, float) for r in rings])
    f = []
    for r in range(len(rings) - 1):
        for i in range(n):
            a, b = r * n + i, r * n + (i + 1) % n
            f.append((a, b, b + n, a + n))
    if cap0:
        c = len(v)
        v = np.vstack([v, np.asarray(rings[0]).mean(0)])
        f += [(c, (i + 1) % n, i) for i in range(n)]
    if cap1:
        c = len(v)
        v = np.vstack([v, np.asarray(rings[-1]).mean(0)])
        base = (len(rings) - 1) * n
        f += [(c, base + i, base + (i + 1) % n) for i in range(n)]
    m = Mesh(v, f)
    if cap0 and cap1 and m.volume() < 0:
        m = m.flipped()
    return m


def lathe(profile, seg=32, a0=0.0, a1=None, phase=0.0):
    """Surface of revolution about Z. profile: (r, z) points; walking along it, the outside is on the right
    (so a solid goes up its outer wall and down its inner wall). Points with r == 0 sit on the axis."""
    full = a1 is None
    if full:
        angs = phase + np.linspace(0, 2 * math.pi, seg, endpoint=False)
    else:
        angs = np.linspace(a0, a1, seg + 1)
    m = len(angs)
    verts, rings = [], []
    for r, z in profile:
        if r < 1e-9:
            rings.append([len(verts)])
            verts.append((0.0, 0.0, z))
        else:
            rings.append(list(range(len(verts), len(verts) + m)))
            verts += [(r * math.cos(a), r * math.sin(a), z) for a in angs]
    f = []
    nseg = m if full else m - 1
    for A, B in zip(rings[:-1], rings[1:]):
        for i in range(nseg):
            j = (i + 1) % m
            if len(A) > 1 and len(B) > 1:
                f.append((A[i], A[j], B[j], B[i]))
            elif len(A) == 1 and len(B) > 1:
                f.append((A[0], B[j], B[i]))
            elif len(A) > 1 and len(B) == 1:
                f.append((A[i], A[j], B[0]))
    m = Mesh(np.array(verts), f)
    if full and profile[0][0] < 1e-9 and profile[-1][0] < 1e-9 and m.volume() < 0:
        m = m.flipped()                       # closed solid walked the wrong way round: face it outward
    return m


def cylinder(r, h, seg=24, z0=0.0, r1=None):
    r1 = r if r1 is None else r1
    prof = [(0, z0), (r, z0), (r1, z0 + h), (0, z0 + h)] if r1 > 1e-9 else [(0, z0), (r, z0), (0, z0 + h)]
    return lathe(prof, seg)


def tube_ring(r_out, r_in, h, seg=32, z0=0.0):
    """A pipe section / ring: outer wall up, top annulus, inner wall down, bottom annulus."""
    return lathe([(r_in, z0), (r_out, z0), (r_out, z0 + h), (r_in, z0 + h), (r_in, z0)], seg)


def sphere(r, seg=24, rings=None, c=(0, 0, 0)):
    rings = rings or max(4, seg // 2)
    prof = [(r * math.sin(math.pi * k / rings), -r * math.cos(math.pi * k / rings)) for k in range(rings + 1)]
    prof[0], prof[-1] = (0.0, -r), (0.0, r)
    return lathe(prof, seg).moved(c)


def torus(R, r, seg=32, segr=12, phase=0.0):
    prof = [(R + r * math.cos(a), r * math.sin(a)) for a in np.linspace(-math.pi, math.pi, segr + 1)]
    # walk the tube's cross-section clockwise (outside on the right): reverse the CCW circle
    prof = prof[::-1]
    return lathe(prof, seg, phase=phase)


def capsule(r, h, seg=16, c=(0, 0, 0)):
    """Vertical capsule: total height h (>= 2r), bottom at c's z - h/2."""
    k = max(2, seg // 4)
    prof = []
    for j in range(k + 1):
        a = -math.pi / 2 + math.pi / 2 * j / k
        prof.append((r * math.cos(a), -h / 2 + r + r * math.sin(a)))
    for j in range(k + 1):
        a = math.pi / 2 * j / k
        prof.append((r * math.cos(a), h / 2 - r + r * math.sin(a)))
    prof[0] = (0.0, -h / 2)
    prof[-1] = (0.0, h / 2)
    return lathe(prof, seg).moved(c)


def icosphere(r=1.0, subdiv=1, c=(0, 0, 0)):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    v = [np.array(p, float) / np.linalg.norm(p) for p in v]
    for _ in range(subdiv):
        cache, nf = {}, []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in cache:
                p = v[a] + v[b]
                v.append(p / np.linalg.norm(p))
                cache[key] = len(v) - 1
            return cache[key]
        for a, b, cc in f:
            ab, bc, ca = mid(a, b), mid(b, cc), mid(cc, a)
            nf += [(a, ab, ca), (b, bc, ab), (cc, ca, bc), (ab, bc, ca)]
        f = nf
    return Mesh(np.array(v) * r + c, f)


def quad(p0, p1, p2, p3, uv=True):
    """One quad p0..p3 (CCW seen from the side it faces); UVs 0..1 with p0 at (0, 0) and p1 at (1, 0)."""
    m = Mesh(np.array([p0, p1, p2, p3], float), [(0, 1, 2, 3)])
    if uv:
        m.uv = [[(0, 0), (1, 0), (1, 1), (0, 1)]]
    return m


def panel(w, h, c=(0, 0, 0), facing="-y"):
    """A flat rectangle with 0..1 UVs (u right, v up as seen from its front): for pictures, labels and screens."""
    x, z = w / 2, h / 2
    if facing == "-y":
        m = quad((-x, 0, -z), (x, 0, -z), (x, 0, z), (-x, 0, z))
    elif facing == "+z":
        m = quad((-x, -z, 0), (x, -z, 0), (x, z, 0), (-x, z, 0))
    else:
        raise ValueError(facing)
    return m.moved(c)


# ------------------------------------------------------------------------------------------- 2D polygons
def poly_area(p):
    p = np.asarray(p, float)
    return 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


def ccw(p):
    p = np.asarray(p, float)
    return p if poly_area(p) > 0 else p[::-1]


def triangulate(outer, holes=()):
    """Triangles (index triples into concat(outer, *holes)) of a polygon with holes, CCW seen from +Z."""
    import mapbox_earcut as earcut
    outer = ccw(outer)
    holes = [ccw(h)[::-1] for h in holes]
    pts = np.concatenate([outer] + holes) if holes else outer
    ends = np.cumsum([len(outer)] + [len(h) for h in holes]).astype(np.uint32)
    idx = earcut.triangulate_float64(np.ascontiguousarray(pts, np.float64), ends).reshape(-1, 3)
    out = []
    for a, b, c in idx:
        pa, pb, pc = pts[a], pts[b], pts[c]
        cr = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])
        out.append((int(a), int(b), int(c)) if cr >= 0 else (int(a), int(c), int(b)))
    return pts, out


def extrude(outer, h, z0=0.0, holes=(), cap0=True, cap1=True):
    """Prism of a 2D polygon (with optional holes) from z0 to z0 + h."""
    outer = ccw(outer)
    holes = [ccw(hh)[::-1] for hh in holes]
    loops = [outer] + holes
    pts = np.concatenate(loops)
    n = len(pts)
    v = np.vstack([np.c_[pts, np.full(n, z0)], np.c_[pts, np.full(n, z0 + h)]])
    f, off = [], 0
    for lp in loops:
        k = len(lp)
        for i in range(k):
            a, b = off + i, off + (i + 1) % k
            f.append((a, b, b + n, a + n))
        off += k
    _, tri = triangulate(outer, [hh[::-1] for hh in holes])
    if cap1:
        f += [(a + n, b + n, c + n) for a, b, c in tri]
    if cap0:
        f += [(a, c, b) for a, b, c in tri]
    return Mesh(v, f)


def circle2d(r, n=32, c=(0, 0), phase=0.0):
    a = phase + np.linspace(0, 2 * math.pi, n, endpoint=False)
    return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a)]


def star2d(r_out, r_in, n=5, phase=math.pi / 2):
    pts = []
    for k in range(2 * n):
        r = r_out if k % 2 == 0 else r_in
        a = phase + math.pi * k / n
        pts.append((r * math.cos(a), r * math.sin(a)))
    return np.array(pts)


def offset2d(p, d):
    """Moves every vertex of a CCW polygon outward by d along its mitred normal (fine for gentle shapes)."""
    p = ccw(p)
    prev, nxt = np.roll(p, 1, 0), np.roll(p, -1, 0)
    e1 = p - prev
    e2 = nxt - p
    n1 = np.c_[e1[:, 1], -e1[:, 0]] / (np.linalg.norm(e1, axis=1, keepdims=True) + EPS)
    n2 = np.c_[e2[:, 1], -e2[:, 0]] / (np.linalg.norm(e2, axis=1, keepdims=True) + EPS)
    nm = n1 + n2
    nm /= np.linalg.norm(nm, axis=1, keepdims=True) + EPS
    cosh = np.clip(np.einsum("ij,ij->i", nm, n1), 0.35, 1.0)
    return p + nm * (d / cosh)[:, None]


def extrude_bevel(outer, h, bevel, z0=0.0, seg=3):
    """Prism with a rounded bevel on its top edge (the outline shrinks by `bevel` over the bevel's height)."""
    outer = ccw(outer)
    rings = [np.c_[outer, np.full(len(outer), z0)], np.c_[outer, np.full(len(outer), z0 + h - bevel)]]
    for j in range(1, seg + 1):
        a = math.pi / 2 * j / seg
        ring = offset2d(outer, -bevel * (1 - math.cos(a)))
        rings.append(np.c_[ring, np.full(len(outer), z0 + h - bevel + bevel * math.sin(a))])
    m = loft(rings, cap0=False, cap1=False)
    n = len(outer)
    _, tri = triangulate(rings[-1][:, :2])
    top0 = len(rings) - 1
    f = list(m.f) + [(top0 * n + a, top0 * n + b, top0 * n + c) for a, b, c in tri] + [(a, c, b) for a, b, c in tri]
    return Mesh(m.v, f)


# ------------------------------------------------------------------------------------------------ sweeps
def path_frames(path, up=(0, 0, 1), mode="up"):
    """Tangent, side (right of travel) and normal (section up) along a polyline. mode 'up' keeps the section
    upright against `up` (tracks); 'pt' parallel-transports it (cables, tubes, strings)."""
    p = np.asarray(path, float)
    n = len(p)
    t = np.zeros_like(p)
    t[1:-1] = p[2:] - p[:-2]
    t[0] = p[1] - p[0]
    t[-1] = p[-1] - p[-2]
    t /= np.linalg.norm(t, axis=1, keepdims=True) + EPS
    up = np.asarray(up, float)
    side = np.zeros_like(p)
    if mode == "up":
        last = None
        for k in range(n):
            s = np.cross(t[k], up)
            if np.linalg.norm(s) < 1e-6:
                s = last if last is not None else np.cross(t[k], [1.0, 0, 0])
            s = s / np.linalg.norm(s)
            side[k] = last = s
    else:
        s = np.cross(t[0], up)
        if np.linalg.norm(s) < 1e-6:
            s = np.cross(t[0], [1.0, 0, 0])
        s /= np.linalg.norm(s)
        side[0] = s
        for k in range(1, n):
            R = rot_between(t[k - 1], t[k])
            s = R @ side[k - 1]
            s -= t[k] * np.dot(s, t[k])
            side[k] = s / np.linalg.norm(s)
    nrm = np.cross(side, t)
    return t, side, nrm


def sweep(profile, path, closed=True, caps=True, mode="up", up=(0, 0, 1), scale=None, closed_path=False):
    """Sweeps a 2D section along a 3D polyline. profile: (m, 2) points, x to the right of travel and y up, CCW for
    a solid (closed) section. scale: optional per-path-point factor."""
    prof = np.asarray(profile, float)
    if closed:
        prof = ccw(prof)
    path = np.asarray(path, float)
    t, side, nrm = path_frames(path, up, mode)
    if closed_path:
        caps = False
    sc = np.ones(len(path)) if scale is None else np.broadcast_to(np.asarray(scale, float), (len(path),))
    m = len(prof)
    rings = [path[k] + sc[k] * (prof[:, :1] * side[k] + prof[:, 1:2] * nrm[k]) for k in range(len(path))]
    v = np.concatenate(rings)
    f = []
    nk = len(path) if closed_path else len(path) - 1
    nj = m if closed else m - 1
    for k in range(nk):
        k2 = (k + 1) % len(path)
        for j in range(nj):
            j2 = (j + 1) % m
            f.append((k * m + j, k2 * m + j, k2 * m + j2, k * m + j2))
    if closed and caps:
        _, tri = triangulate(prof)
        last = (len(path) - 1) * m
        f += [(a, b, c) for a, b, c in tri]
        f += [(last + a, last + c, last + b) for a, b, c in tri]
    return Mesh(v, f)


def tube(path, r, seg=12, caps=True, closed_path=False, scale=None):
    return sweep(circle2d(r, seg), path, True, caps, mode="pt", closed_path=closed_path, scale=scale)


def arc_path(radius, a0, a1, n, c=(0, 0, 0), z0=0.0, z1=None):
    """Points on a horizontal arc (degrees, CCW from +X), optionally climbing or dropping from z0 to z1."""
    z1 = z0 if z1 is None else z1
    a = np.radians(np.linspace(a0, a1, n))
    z = np.linspace(z0, z1, n)
    return np.c_[c[0] + radius * np.cos(a), c[1] + radius * np.sin(a), c[2] + z]


def bezier(p0, p1, p2, p3, n=24):
    s = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    return (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3


def resample(path, step):
    """Even spacing along a polyline (keeps both ends)."""
    p = np.asarray(path, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    n = max(2, int(math.ceil(d[-1] / step)) + 1)
    s = np.linspace(0, d[-1], n)
    return np.c_[[np.interp(s, d, p[:, i]) for i in range(3)]].T


def path_length(path):
    p = np.asarray(path, float)
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


# --------------------------------------------------------------------------------------------- helpers
def jitter(m, amt, seed=0, keep_z0=True):
    """Random vertex offsets (organic shapes). Shared vertices move together, so the surface stays closed."""
    r = np.random.default_rng(seed)
    out = m.copy()
    d = r.normal(0, amt, out.v.shape)
    if keep_z0:
        d[np.abs(out.v[:, 2]) < 1e-9, 2] = 0
    out.v += d
    return out


def weld(m, tol=1e-7):
    """Merges vertices closer than tol (so smooth shading sees across seams)."""
    key = np.round(m.v / tol).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    f = []
    for ff in m.f:
        g = [int(inv[i]) for i in ff]
        h = [g[0]] + [g[i] for i in range(1, len(g)) if g[i] != g[i - 1]]
        if len(h) > 2 and h[0] == h[-1]:
            h = h[:-1]
        if len(set(h)) >= 3:
            f.append(tuple(h))
    return Mesh(m.v[first], f)


def radial(m, n, phase_deg=0.0):
    """n copies of a mesh turned about Z."""
    return join(*[m.rz(phase_deg + 360.0 * k / n) for k in range(n)])


def text_outlines(s, size=1.0, family="DejaVu Sans", weight="bold"):
    """Glyph outlines of a string from matplotlib's bundled fonts (no font file needed): [(outer, [holes])], in
    metres with the text's cap height about `size`, centred on the origin."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    tp = TextPath((0, 0), s, size=1.0, prop=FontProperties(family=family, weight=weight))
    polys = [np.asarray(p, float) for p in tp.to_polygons(closed_only=True) if len(p) >= 3]
    polys = [p[:-1] if np.allclose(p[0], p[-1]) else p for p in polys]
    polys = [p for p in polys if abs(poly_area(p)) > 1e-8]
    if not polys:
        return []
    allp = np.concatenate(polys)
    lo, hi = allp.min(0), allp.max(0)
    k = size / 0.73   # DejaVu caps are about 0.73 em tall
    polys = [(p - (lo + hi) / 2) * k for p in polys]

    def inside(pt, poly):
        x, y = pt
        c = False
        for i in range(len(poly)):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % len(poly)]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1:
                c = not c
        return c
    depth = [sum(inside(p[0], q) for j, q in enumerate(polys) if j != i) for i, p in enumerate(polys)]
    outers = [i for i, d in enumerate(depth) if d % 2 == 0]
    out = []
    for i in outers:
        holes = [polys[j] for j, d in enumerate(depth) if d == depth[i] + 1 and inside(polys[j][0], polys[i])]
        out.append((polys[i], holes))
    return out


def text_mesh(s, size=1.0, depth=0.1, family="DejaVu Sans", weight="bold"):
    """Extruded 3D text lying in XY (reads from +Z), z from 0 to depth. Stand it up with .rx(90)."""
    parts = [extrude(o, depth, 0.0, holes=hh) for o, hh in text_outlines(s, size, family, weight)]
    return join(*parts)


def text_panel(s, size, depth, family="DejaVu Sans", weight="bold"):
    """3D text standing up and reading from the front (-Y): x along the line, z up, from y = -depth to y = 0."""
    return text_mesh(s, size, depth, family, weight).rx(90).moved((0, 0, 0))


def puff(outline, thickness, res=48, power=0.5):
    """An inflated, cushion-like solid from a 2D outline (like a 3D emoji): flat on z = 0 at the rim, domed to
    +-thickness/2 in the middle. outline: (n, 2) polygon; res: interior samples across its width."""
    from scipy.spatial import Delaunay
    outline = ccw(np.asarray(outline, float))
    lo, hi = outline.min(0), outline.max(0)
    step = float(max(hi - lo)) / res
    seg = np.roll(outline, -1, 0) - outline
    L = np.linalg.norm(seg, axis=1)
    bnd = []
    for p, d, l in zip(outline, seg, L):
        k = max(1, int(math.ceil(l / step)))
        bnd += [p + d * j / k for j in range(k)]
    bnd = np.array(bnd)
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], step * 0.9), np.arange(lo[1], hi[1], step * 0.9))
    pts = np.c_[gx.ravel(), gy.ravel()]
    pts[:, 0] += (np.round((pts[:, 1] - lo[1]) / (step * 0.9)) % 2) * step * 0.45

    def dist_to_boundary(q):
        a = outline
        b = np.roll(outline, -1, 0)
        ab = b - a
        t = np.clip(((q[:, None, :] - a[None]) * ab[None]).sum(-1) / (ab ** 2).sum(-1)[None], 0, 1)
        proj = a[None] + t[..., None] * ab[None]
        return np.linalg.norm(q[:, None, :] - proj, axis=-1).min(1)

    def inside(q):
        x, y = q[:, 0][:, None], q[:, 1][:, None]
        x1, y1 = outline[:, 0][None], outline[:, 1][None]
        x2, y2 = np.roll(outline[:, 0], -1)[None], np.roll(outline[:, 1], -1)[None]
        c = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-30) + x1)
        return c.sum(1) % 2 == 1

    pts = pts[inside(pts)]
    pts = pts[dist_to_boundary(pts) > step * 0.45]
    allp = np.vstack([bnd, pts])
    tri = Delaunay(allp).simplices
    cen = allp[tri].mean(1)
    tri = tri[inside(cen)]
    d = np.r_[np.zeros(len(bnd)), dist_to_boundary(pts)]
    z = thickness / 2 * (d / max(d.max(), 1e-12)) ** power
    n = len(allp)
    v = np.vstack([np.c_[allp, z], np.c_[allp, -z]])
    nb = len(bnd)
    f = []
    for a, b, c in tri:
        pa, pb, pc = allp[a], allp[b], allp[c]
        cr = (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0])
        if cr < 0:
            b, c = c, b
        f.append((a, b, c))
        f.append(tuple((i if i < nb else i + n) for i in (a, c, b)))
    return Mesh(v, f)
