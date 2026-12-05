"""Triangle-mesh builder for meshtrace.c sets (Y up, Z toward the camera, marble radius = 1 unit).

    M = Mesh()
    wood = M.mat(srgb2lin((150, 100, 60)), gloss, rough, object_id)      # glass=1.0 for clear glass
    M.mark("part")                                                        # named parts, for 3D models
    M.aabox(mn, mx, wood); M.box(centre, axes, half, m); M.segment_box(p0, p1, half_w, half_h, m)
    M.tube(p0, p1, r, m); M.lathe((x, z), [(r, y), ...], m); M.disc(c, normal, r, m); M.annulus(...)
    M.extrude(outline_xy, z0, z1, m)                                      # a flat outline pushed along z
    M.write(path)

The file format is the one meshtrace.c reads: two int32 counts, then the materials (alb rgb, gloss, rough, object
id, glass) and the triangles (3 corners, 3 normals, material index), all float32.
"""
import math
import struct

import numpy as np


class Mesh:
    def __init__(self):
        self.mats, self.tris = [], []
        self.marks = []

    def mark(self, name):
        self.marks.append((name, len(self.tris)))

    def mat(self, alb, gloss, rough, oid, glass=0.0):
        self.mats.append((*map(float, alb), float(gloss), float(rough), float(oid), float(glass)))
        return len(self.mats) - 1

    def tri(self, a, b, c, na, nb, nc, m):
        self.tris.append((*a, *b, *c, *na, *nb, *nc, float(m)))

    def quad(self, a, b, c, d, na, nb, nc, nd, m):
        self.tri(a, b, c, na, nb, nc, m)
        self.tri(a, c, d, na, nc, nd, m)

    def flatquad(self, a, b, c, d, m):
        n = np.cross(np.subtract(b, a), np.subtract(c, a))
        n = n / (np.linalg.norm(n) + 1e-12)
        self.quad(a, b, c, d, n, n, n, n, m)

    def flattri(self, a, b, c, m):
        n = np.cross(np.subtract(b, a), np.subtract(c, a))
        n = n / (np.linalg.norm(n) + 1e-12)
        self.tri(a, b, c, n, n, n, m)

    def box(self, center, axes, half, m):
        c = np.asarray(center, float)
        ax = [np.asarray(a, float) / np.linalg.norm(a) for a in axes]
        hx, hy, hz = half
        k = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    k[(sx, sy, sz)] = c + sx * hx * ax[0] + sy * hy * ax[1] + sz * hz * ax[2]
        faces = [((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)),
                 ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)), ((-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)),
                 ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1))]
        for f in faces:
            pts = [k[q] for q in f]
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            n /= np.linalg.norm(n) + 1e-12
            if np.dot(n, np.mean(pts, 0) - c) < 0:
                pts = pts[::-1]
            self.flatquad(*pts, m)

    def aabox(self, mn, mx, m):
        mn, mx = np.asarray(mn, float), np.asarray(mx, float)
        self.box((mn + mx) / 2, ((1, 0, 0), (0, 1, 0), (0, 0, 1)), (mx - mn) / 2, m)

    def segment_box(self, p0, p1, half_w, half_h, m, up=(0.0, 1.0, 0.0)):
        """A box along p0 -> p1, half_w across (perpendicular to up) and half_h along up."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        d = p1 - p0
        ln = np.linalg.norm(d)
        a = d / ln
        u = np.asarray(up, float)
        u = u - a * np.dot(u, a)
        u /= np.linalg.norm(u)
        w = np.cross(a, u)
        self.box((p0 + p1) / 2, (a, u, w), (ln / 2, half_h, half_w), m)

    def tube(self, p0, p1, r, m, n=24, caps=False, inside=False, r1=None):
        """A round tube (or cone with r1) from p0 to p1; inside=True faces the normals inward (a pipe's bore)."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        r1 = r if r1 is None else r1
        ax = p1 - p0
        ln = np.linalg.norm(ax)
        ax /= ln
        u = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        slope = (r - r1) / ln
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            d0 = math.cos(a0) * u + math.sin(a0) * v
            d1 = math.cos(a1) * u + math.sin(a1) * v
            n0 = d0 + slope * ax
            n1 = d1 + slope * ax
            n0 /= np.linalg.norm(n0)
            n1 /= np.linalg.norm(n1)
            if inside:
                self.quad(p0 + r * d1, p1 + r1 * d1, p1 + r1 * d0, p0 + r * d0, -n1, -n1, -n0, -n0, m)
            else:
                self.quad(p0 + r * d0, p1 + r1 * d0, p1 + r1 * d1, p0 + r * d1, n0, n0, n1, n1, m)
            if caps:
                self.tri(p1, p1 + r1 * d0, p1 + r1 * d1, ax, ax, ax, m)
                self.tri(p0, p0 + r * d1, p0 + r * d0, -ax, -ax, -ax, m)

    def lathe(self, center, prof, m, n=36, a0=0.0, a1=2 * math.pi):
        """prof: [(radius, y)] turned around the vertical axis through center (x, z), from angle a0 to a1."""
        cx, cz = center
        for k in range(n):
            t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
            for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
                dr, dy = r1 - r0, y1 - y0
                nr, ny = dy, -dr
                ln = math.hypot(nr, ny) + 1e-12
                nr, ny = nr / ln, ny / ln
                q = lambda r, y, a: (cx + r * math.cos(a), y, cz + r * math.sin(a))
                nn = lambda a: (nr * math.cos(a), ny, nr * math.sin(a))
                self.quad(q(r0, y0, t0), q(r1, y1, t0), q(r1, y1, t1), q(r0, y0, t1), nn(t0), nn(t0), nn(t1), nn(t1),
                          m)

    def lathe_axis(self, origin, axis, prof, m, n=36):
        """Like lathe, around any axis: prof is [(radius, distance along axis)]."""
        o = np.asarray(origin, float)
        ax = np.asarray(axis, float)
        ax /= np.linalg.norm(ax)
        u = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        for k in range(n):
            t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            d0 = math.cos(t0) * u + math.sin(t0) * v
            d1 = math.cos(t1) * u + math.sin(t1) * v
            for (r0, s0), (r1, s1) in zip(prof[:-1], prof[1:]):
                dr, ds = r1 - r0, s1 - s0
                nr, ns = ds, -dr
                ln = math.hypot(nr, ns) + 1e-12
                nr, ns = nr / ln, ns / ln
                self.quad(o + s0 * ax + r0 * d0, o + s1 * ax + r1 * d0, o + s1 * ax + r1 * d1, o + s0 * ax + r0 * d1,
                          nr * d0 + ns * ax, nr * d0 + ns * ax, nr * d1 + ns * ax, nr * d1 + ns * ax, m)

    def disc(self, c, normal, r, m, n=48):
        c = np.asarray(c, float)
        nz = np.asarray(normal, float)
        nz /= np.linalg.norm(nz)
        u = np.cross(nz, [0, 1, 0] if abs(nz[1]) < 0.9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(nz, u)
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            self.tri(c, c + r * (math.cos(a0) * u + math.sin(a0) * v), c + r * (math.cos(a1) * u + math.sin(a1) * v),
                     nz, nz, nz, m)

    def annulus(self, c, normal, r0, r1, m, n=48):
        c = np.asarray(c, float)
        nz = np.asarray(normal, float)
        nz /= np.linalg.norm(nz)
        u = np.cross(nz, [0, 1, 0] if abs(nz[1]) < 0.9 else [1, 0, 0])
        u /= np.linalg.norm(u)
        v = np.cross(nz, u)
        for k in range(n):
            a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
            e0 = math.cos(a0) * u + math.sin(a0) * v
            e1 = math.cos(a1) * u + math.sin(a1) * v
            self.quad(c + r0 * e0, c + r1 * e0, c + r1 * e1, c + r0 * e1, nz, nz, nz, nz, m)

    def extrude(self, outline, z0, z1, m, m_side=None, caps=True):
        """A flat outline [(x, y)] (any winding, convex or not) pushed from z0 back to z1 along z: front and back
        faces (fan-free ear clipping) and the side walls."""
        pts = [tuple(map(float, p)) for p in outline]
        if _area(pts) < 0:
            pts = pts[::-1]
        ms = m if m_side is None else m_side
        nf = len(pts)
        for i in range(nf):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % nf]
            dx, dy = xb - xa, yb - ya
            ln = math.hypot(dx, dy) + 1e-12
            nrm = (dy / ln, -dx / ln, 0.0)
            self.quad((xa, ya, z1), (xb, yb, z1), (xb, yb, z0), (xa, ya, z0), nrm, nrm, nrm, nrm, ms)
        if caps:
            zf, zb = max(z0, z1), min(z0, z1)
            for a, b, c in _ear_clip(pts):
                self.tri((*a, zf), (*b, zf), (*c, zf), (0, 0, 1), (0, 0, 1), (0, 0, 1), m)
                self.tri((*a, zb), (*c, zb), (*b, zb), (0, 0, -1), (0, 0, -1), (0, 0, -1), m)

    def write(self, path):
        with open(path, "wb") as f:
            f.write(struct.pack("ii", len(self.tris), len(self.mats)))
            f.write(np.array(self.mats, np.float32).tobytes())
            f.write(np.array(self.tris, np.float32).tobytes())


def _area(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))


def _ear_clip(pts):
    """Triangles of a simple counter-clockwise polygon."""
    idx = list(range(len(pts)))
    out = []

    def inside(p, a, b, c):
        def s(p1, p2, p3):
            return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
        d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))

    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = pts[i0], pts[i1], pts[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12:
                continue
            if any(inside(pts[j], a, b, c) for j in idx if j not in (i0, i1, i2)):
                continue
            out.append((a, b, c))
            idx.pop(k)
            break
    if len(idx) == 3:
        out.append(tuple(pts[i] for i in idx))
    return out


def arch_outline(x0, x1, y_spring, rise, n=40):
    """A segmental arch from (x0, y_spring) over to (x1, y_spring), rising `rise` at its middle: points on the arc."""
    half = (x1 - x0) / 2
    r = (half * half + rise * rise) / (2 * rise)
    cx, cy = (x0 + x1) / 2, y_spring + rise - r
    a0 = math.atan2(y_spring - cy, x1 - cx)
    a1 = math.pi - a0
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
