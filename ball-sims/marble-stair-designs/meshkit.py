"""Triangle-mesh building blocks for ../marble-raytrace-kit/meshtrace.c: materials with object ids, beveled prisms
(wedges, hexagons, stars), cylinders, rings and oriented boxes. Units are marble radii (R = 1), y is up.

    M = Mesh()
    m = M.mat(albedo_lin, gloss, rough, oid)
    M.prism(outline_full, outline_inset, y_top, thickness, bevel, m)     # any star-shaped outline in x/z
    M.write("mesh.bin")
"""
import math
import struct

import numpy as np

# ===================================================================== SETTINGS (shipped values)
ARC_STEP = math.radians(4.0)     # angle per facet on arcs and cylinders
# ================================================================= END SETTINGS


class Mesh:
    def __init__(self):
        self.mats = []
        self.tris = []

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
        ax = [np.asarray(a, float) for a in axes]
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
            self.flatquad(*[k[i] for i in f], m)

    def segment_box(self, p0, p1, half_w, half_h, m, up=(0.0, 1.0, 0.0)):
        """A beam of rectangular section from p0 to p1 (centre line), its height axis as close to `up` as possible."""
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        a = p1 - p0
        L = np.linalg.norm(a)
        a /= L
        side = np.cross(a, up)
        if np.linalg.norm(side) < 1e-6:
            side = np.cross(a, (1.0, 0.0, 0.0))
        side /= np.linalg.norm(side)
        h = np.cross(side, a)
        self.box(0.5 * (p0 + p1), (a, h, side), (L / 2, half_h, half_w), m)

    def cylinder(self, c, r, y0, y1, m, cap_top=True, cap_bot=False, step=ARC_STEP):
        cx, cz = c
        n = max(12, int(math.ceil(2 * math.pi / step)))
        up, dn = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            p = lambda a, y: (cx + r * math.cos(a), y, cz + r * math.sin(a))
            r0, r1 = (math.cos(a0), 0.0, math.sin(a0)), (math.cos(a1), 0.0, math.sin(a1))
            self.quad(p(a0, y0), p(a1, y0), p(a1, y1), p(a0, y1), r0, r1, r1, r0, m)
            if cap_top:
                self.tri((cx, y1, cz), p(a1, y1), p(a0, y1), up, up, up, m)
            if cap_bot:
                self.tri((cx, y0, cz), p(a0, y0), p(a1, y0), dn, dn, dn, m)

    def sphere(self, c, r, m, n=20, squash=1.0, y_min=None):
        """A sphere (or, squashed, an ellipsoid with a vertical half-axis r * squash) with smooth normals; parts below
        y_min are left out."""
        cx, cy, cz = c
        nl = max(8, n)
        for i in range(nl // 2):
            t0, t1 = math.pi * i / (nl // 2), math.pi * (i + 1) / (nl // 2)
            if y_min is not None and cy + r * squash * math.cos(t0) < y_min:
                continue
            for j in range(nl):
                a0, a1 = 2 * math.pi * j / nl, 2 * math.pi * (j + 1) / nl
                q = []
                for t, a in ((t0, a0), (t0, a1), (t1, a1), (t1, a0)):
                    d = (math.sin(t) * math.cos(a), math.cos(t), math.sin(t) * math.sin(a))
                    nn = np.array([d[0], d[1] / squash, d[2]])
                    nn /= np.linalg.norm(nn)
                    q.append(((cx + r * d[0], cy + r * squash * d[1], cz + r * d[2]), tuple(nn)))
                if i > 0:
                    self.tri(q[0][0], q[1][0], q[2][0], q[0][1], q[1][1], q[2][1], m)
                if i < nl // 2 - 1:
                    self.tri(q[0][0], q[2][0], q[3][0], q[0][1], q[2][1], q[3][1], m)

    def lathe(self, c, profile, m, step=ARC_STEP):
        """A turned shape: profile is a list of (radius, y) from bottom outside to top and back down inside; smooth
        normals from the profile's direction (its left side, seen going along it, faces out)."""
        cx, cz = c
        n = max(24, int(math.ceil(2 * math.pi / step)))
        pr = [np.array(p, float) for p in profile]
        seg = [(pr[i + 1] - pr[i]) / (np.linalg.norm(pr[i + 1] - pr[i]) + 1e-9) for i in range(len(pr) - 1)]
        sn = [np.array([d[1], -d[0]]) for d in seg]
        for i in range(len(pr) - 1):
            def nrm(k, own):
                if not 0 <= k < len(sn) or sn[k] @ own < 0.8:      # a hard edge keeps each side's own normal
                    return own
                v = sn[k] + own
                return v / np.linalg.norm(v)
            na, nb = nrm(i - 1, sn[i]), nrm(i + 1, sn[i])
            (r0, y0), (r1, y1) = pr[i], pr[i + 1]
            for j in range(n):
                a0, a1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
                P = lambda r, y, a: (cx + r * math.cos(a), y, cz + r * math.sin(a))
                N = lambda v, a: (v[0] * math.cos(a), v[1], v[0] * math.sin(a))
                if r0 > 1e-6:
                    self.tri(P(r0, y0, a0), P(r0, y0, a1), P(r1, y1, a1), N(na, a0), N(na, a1), N(nb, a1), m)
                if r1 > 1e-6:
                    self.tri(P(r0, y0, a0), P(r1, y1, a1), P(r1, y1, a0), N(na, a0), N(nb, a1), N(nb, a0), m)

    def ring_tray(self, c, r_in, r_out, wall, y_floor, y_top, m, step=ARC_STEP):
        """A round dish: floor disc from r_in to r_out, an outer wall `wall` thick up to y_top, open at r_in
        (a pole stands there)."""
        cx, cz = c
        n = max(24, int(math.ceil(2 * math.pi / step)))
        up = (0.0, 1.0, 0.0)
        ro2 = r_out + wall
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            P = lambda r, a, y: (cx + r * math.cos(a), y, cz + r * math.sin(a))
            rad0, rad1 = (math.cos(a0), 0.0, math.sin(a0)), (math.cos(a1), 0.0, math.sin(a1))
            inn0, inn1 = tuple(-v for v in rad0), tuple(-v for v in rad1)
            self.quad(P(r_in, a0, y_floor), P(r_in, a1, y_floor), P(r_out, a1, y_floor), P(r_out, a0, y_floor),
                      up, up, up, up, m)
            self.quad(P(r_out, a0, y_top), P(r_out, a1, y_top), P(r_out, a1, y_floor), P(r_out, a0, y_floor),
                      inn0, inn1, inn1, inn0, m)
            self.quad(P(r_out, a0, y_top), P(ro2, a0, y_top), P(ro2, a1, y_top), P(r_out, a1, y_top), up, up, up, up, m)
            self.quad(P(ro2, a0, 0.0), P(ro2, a1, 0.0), P(ro2, a1, y_top), P(ro2, a0, y_top), rad0, rad1, rad1, rad0, m)

    def prism(self, full, inset, y_top, th, bevel, m_top, m_side=None, smooth_sides=None, centre=None):
        """A beveled slab: `inset` (the top face outline, star-shaped around `centre`) at y_top, a chamfer down to
        `full` (the side outline) at y_top - bevel, vertical sides to y_top - th, and a bottom face. Outlines are
        lists of (x, z), counter-clockwise seen from above, with the same number of points. smooth_sides[i] gives
        point i's outward side normal (x, z) for curved sides; None uses flat facets."""
        n = len(full)
        full = [np.array([p[0], p[1]], float) for p in full]
        inset = [np.array([p[0], p[1]], float) for p in inset]
        cen = np.mean(inset, axis=0) if centre is None else np.asarray(centre, float)
        yb = y_top - bevel
        y0 = y_top - th
        m_side = m_top if m_side is None else m_side
        up, dn = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
        c3 = (cen[0], y_top, cen[1])
        for i in range(n):
            j = (i + 1) % n
            a, b = inset[i], inset[j]
            self.tri(c3, (b[0], y_top, b[1]), (a[0], y_top, a[1]), up, up, up, m_top)
            fa, fb = full[i], full[j]
            if bevel > 0:
                self.flatquad((a[0], y_top, a[1]), (b[0], y_top, b[1]), (fb[0], yb, fb[1]), (fa[0], yb, fa[1]),
                              m_top)
            if smooth_sides is not None:
                na = (smooth_sides[i][0], 0.0, smooth_sides[i][1])
                nb = (smooth_sides[j][0], 0.0, smooth_sides[j][1])
                self.quad((fa[0], yb, fa[1]), (fb[0], yb, fb[1]), (fb[0], y0, fb[1]), (fa[0], y0, fa[1]),
                          na, nb, nb, na, m_side)
            else:
                self.flatquad((fa[0], yb, fa[1]), (fb[0], yb, fb[1]), (fb[0], y0, fb[1]), (fa[0], y0, fa[1]), m_side)
            self.tri((cen[0], y0, cen[1]), (fa[0], y0, fa[1]), (fb[0], y0, fb[1]), dn, dn, dn, m_side)

    def extrude(self, outline, origin, eu, ev, depth, m, bevel=0.0, inset_outline=None):
        """A flat shape standing in any plane: `outline` (u, v) points star-shaped around their mean, placed at
        origin + u*eu + v*ev and extruded `depth` both ways along eu x ev; with `bevel`, the faces use
        `inset_outline` and chamfer out to `outline`."""
        o = np.asarray(origin, float)
        eu, ev = np.asarray(eu, float), np.asarray(ev, float)
        en = np.cross(eu, ev)
        en /= np.linalg.norm(en)
        out = [np.asarray(p, float) for p in outline]
        ins = out if inset_outline is None else [np.asarray(p, float) for p in inset_outline]
        n = len(out)
        P = lambda p, s: o + p[0] * eu + p[1] * ev + s * en
        cen = np.mean(ins, axis=0)
        h = depth
        for sgn in (1.0, -1.0):
            nn = sgn * en
            c = P(cen, sgn * h)
            for i in range(n):
                j = (i + 1) % n
                self.tri(c, P(ins[i], sgn * h), P(ins[j], sgn * h), nn, nn, nn, m)
                if bevel > 0:
                    self.flatquad(P(ins[i], sgn * h), P(ins[j], sgn * h), P(out[j], sgn * (h - bevel)),
                                  P(out[i], sgn * (h - bevel)), m)
        hb = h - bevel
        for i in range(n):
            j = (i + 1) % n
            self.flatquad(P(out[i], hb), P(out[j], hb), P(out[j], -hb), P(out[i], -hb), m)

    def write(self, path):
        with open(path, "wb") as f:
            f.write(struct.pack("ii", len(self.tris), len(self.mats)))
            f.write(np.array(self.mats, np.float32).tobytes())
            f.write(np.array(self.tris, np.float32).tobytes())


# --------------------------------------------------------------------------------------------- outlines
def _ccw(points):
    """Counter-clockwise seen from above (+y): the shoelace sum on (x, z) is negative for that, since z points at
    the viewer when looking down."""
    s = 0.0
    for i in range(len(points)):
        x0, z0 = points[i]
        x1, z1 = points[(i + 1) % len(points)]
        s += x0 * z1 - x1 * z0
    return points if s < 0 else points[::-1]


def wedge(ri, ro, a0, a1, inset=0.0, centre=(0.0, 0.0), n=None):
    """Annular sector from angle a0 to a1 (radians, x = r cos a, z = r sin a) between radii ri and ro; with
    `inset`, the outline moved inward by that distance on every side (for a bevel). Returns (outline, normals)."""
    cx, cz = centre
    if n is None:
        n = max(3, int(math.ceil((a1 - a0) / ARC_STEP)) + 1)
    rO, rI = ro - inset, ri + inset
    pts, nrm = [], []
    for i in range(n):                                   # outer arc a0 -> a1
        r = rO
        lo, hi = a0 + math.asin(min(1.0, inset / r)), a1 - math.asin(min(1.0, inset / r))
        a = lo + (hi - lo) * i / (n - 1)
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
        nrm.append((math.cos(a), math.sin(a)))
    for i in range(n):                                   # inner arc a1 -> a0
        r = rI
        lo, hi = a0 + math.asin(min(1.0, inset / r)), a1 - math.asin(min(1.0, inset / r))
        a = hi - (hi - lo) * i / (n - 1)
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
        nrm.append((-math.cos(a), -math.sin(a)))
    if _ccw(pts) is not pts:
        pts, nrm = pts[::-1], nrm[::-1]
    return pts, nrm


def polygon(cx, cz, radius, sides, rot=0.0, inset=0.0):
    """Regular polygon (circumradius `radius`) moved inward by `inset` on every side."""
    apothem = radius * math.cos(math.pi / sides) - inset
    rr = apothem / math.cos(math.pi / sides)
    pts = [(cx + rr * math.cos(rot + 2 * math.pi * i / sides), cz + rr * math.sin(rot + 2 * math.pi * i / sides))
           for i in range(sides)]
    return _ccw(pts)


def star(cx, cz, r_out, r_in, points=5, rot=0.0):
    pts = []
    for i in range(2 * points):
        r = r_out if i % 2 == 0 else r_in
        a = rot + math.pi * i / points
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return _ccw(pts)
