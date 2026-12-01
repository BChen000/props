"""geo: indexed triangle meshes with smooth normals, UVs and vertex colours for toon3d.

A mesh is a dict: pos (N,3), nrm (N,3), uv (N,2), col (N,3) float32 and idx (M,3) int32. Z is up, a person faces -Y.
Every builder returns a fresh mesh; combine with merge(), place with xform(), colour with paint().
"""
import math

import numpy as np


def mesh(pos, nrm, uv, idx, col=None):
    pos = np.asarray(pos, np.float32).reshape(-1, 3)
    n = len(pos)
    return dict(pos=pos, nrm=np.asarray(nrm, np.float32).reshape(-1, 3), uv=np.asarray(uv, np.float32).reshape(-1, 2),
                col=np.ones((n, 3), np.float32) if col is None else np.broadcast_to(np.asarray(col, np.float32),
                                                                                   (n, 3)).copy(),
                idx=np.asarray(idx, np.int32).reshape(-1, 3))


def merge(*ms):
    ms = [m for m in ms if m is not None and len(m['pos'])]
    out, off = {k: [] for k in ('pos', 'nrm', 'uv', 'col', 'idx')}, 0
    for m in ms:
        for k in ('pos', 'nrm', 'uv', 'col'):
            out[k].append(m[k])
        out['idx'].append(m['idx'] + off)
        off += len(m['pos'])
    return {k: np.concatenate(v).astype(np.int32 if k == 'idx' else np.float32) for k, v in out.items()}


def xform(m, M):
    M = np.asarray(M, np.float64)
    out = dict(m)
    p = np.c_[m['pos'], np.ones(len(m['pos']))] @ M.T
    out['pos'] = p[:, :3].astype(np.float32)
    nm = np.linalg.inv(M[:3, :3]).T
    n = m['nrm'] @ nm.T
    out['nrm'] = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).astype(np.float32)
    if np.linalg.det(M[:3, :3]) < 0:
        out['idx'] = m['idx'][:, ::-1].copy()
    return out


def paint(m, rgb):
    out = dict(m)
    out['col'] = np.broadcast_to(np.asarray(rgb, np.float32), m['pos'].shape).copy()
    return out


def hexrgb(h):
    """'#RRGGBB' -> linear-ish float RGB in 0..1 (sRGB values; toon3d linearises)."""
    if not isinstance(h, str):
        return tuple(float(v) for v in h)
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


# ------------------------------------------------------------------ matrices
def T(x=0.0, y=0.0, z=0.0):
    if not np.isscalar(x):
        x, y, z = x
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def S(x, y=None, z=None):
    y = x if y is None else y
    z = x if z is None else z
    return np.diag([x, y, z, 1.0])


def Rx(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[1:3, 1:3] = [[c, -s], [s, c]]
    return m


def Ry(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    return m


def Rz(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[:2, :2] = [[c, -s], [s, c]]
    return m


def chain(*ms):
    out = np.eye(4)
    for m in ms:
        out = out @ m
    return out


def frame_to(z_axis, origin=(0, 0, 0)):
    """A matrix whose local +Z points along z_axis, at origin."""
    z = np.asarray(z_axis, float)
    z = z / np.linalg.norm(z)
    up = np.array([0, 0, 1.0]) if abs(z[2]) < 0.95 else np.array([1.0, 0, 0])
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, origin
    return m


# ------------------------------------------------------------------ primitives
def grid_surface(P, N, U, wrap_u=False):
    """Triangulates a (nv, nu) grid of points. P, N: (nv, nu, 3), U: (nv, nu, 2)."""
    nv, nu = P.shape[:2]
    ii = np.arange(nv * nu).reshape(nv, nu)
    a, b, c, d = ii[:-1, :-1], ii[:-1, 1:], ii[1:, :-1], ii[1:, 1:]
    idx = np.concatenate([np.stack([a, c, b], -1).reshape(-1, 3), np.stack([b, c, d], -1).reshape(-1, 3)])
    return mesh(P.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2), idx)


def sphere(r=1.0, nu=48, nv=32):
    """UV sphere: u = longitude from -Y (front) going round towards +X, v = 0 at the top pole."""
    v = np.linspace(0, 1, nv + 1)
    u = np.linspace(0, 1, nu + 1)
    th = v[:, None] * math.pi
    ph = u[None, :] * 2 * math.pi
    N = np.stack([np.sin(th) * np.sin(ph), -np.sin(th) * np.cos(ph), np.cos(th) * np.ones_like(ph)], -1)
    U = np.stack([np.broadcast_to(u[None, :], (nv + 1, nu + 1)), np.broadcast_to(v[:, None], (nv + 1, nu + 1))], -1)
    return grid_surface(N * r, N, U)


def lathe(prof, n=48, sx=1.0, sy=1.0, u0=0.0, close_top=True, close_bottom=True):
    """Revolves a profile [(radius, z), ...] (top to bottom or bottom to top) about Z. sx, sy squash the cross
    section. u runs round the body starting at the front (-Y), v along the profile's arc length."""
    prof = np.asarray(prof, float)
    r, z = prof[:, 0], prof[:, 1]
    seg = np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))]
    vv = seg / max(seg[-1], 1e-9)
    dr, dz = np.gradient(r), np.gradient(z)
    # outward normal in the (r, z) plane, oriented away from the axis
    nr, nz = dz, -dr
    flip = np.sign(np.sum(nr * (r > 1e-6))) if np.any(r > 1e-6) else 1.0
    nr, nz = nr * flip, nz * flip
    ln = np.maximum(np.hypot(nr, nz), 1e-9)
    nr, nz = nr / ln, nz / ln
    u = np.linspace(0, 1, n + 1)
    ph = (u[None, :] + u0) * 2 * math.pi
    P = np.stack([r[:, None] * np.sin(ph) * sx, -r[:, None] * np.cos(ph) * sy, z[:, None] * np.ones_like(ph)], -1)
    N = np.stack([nr[:, None] * np.sin(ph) / sx, -nr[:, None] * np.cos(ph) / sy, nz[:, None] * np.ones_like(ph)], -1)
    N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
    U = np.stack([np.broadcast_to(u[None, :], P.shape[:2]), np.broadcast_to(vv[:, None], P.shape[:2])], -1)
    m = grid_surface(P, N, U)
    if z[0] > z[-1]:                         # profile given top to bottom: triangles face outward already
        pass
    else:
        m['idx'] = m['idx'][:, ::-1].copy()
    return m


def tube(pts, rad, n=12, caps=True, vmax=1.0):
    """A tube along a polyline pts (K,3) with radius rad (scalar or K values), parallel-transport frames, and
    rounded end caps. Used for arms, legs, rails, cables and poles."""
    pts = np.asarray(pts, float)
    K = len(pts)
    rad = np.broadcast_to(np.asarray(rad, float), (K,))
    tang = np.gradient(pts, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    ref = np.array([0, 0, 1.0]) if abs(tang[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    nrm = np.cross(tang[0], ref)
    nrm /= np.linalg.norm(nrm)
    frames = []
    for k in range(K):
        if k:
            nrm = nrm - tang[k] * np.dot(nrm, tang[k])
            nrm /= max(np.linalg.norm(nrm), 1e-9)
        frames.append((nrm.copy(), np.cross(tang[k], nrm)))
    a = np.linspace(0, 2 * math.pi, n + 1)
    P = np.zeros((K, n + 1, 3))
    N = np.zeros((K, n + 1, 3))
    for k in range(K):
        e1, e2 = frames[k]
        d = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2
        P[k] = pts[k] + rad[k] * d
        N[k] = d
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    U = np.stack([np.broadcast_to(a[None, :] / (2 * math.pi), (K, n + 1)),
                  np.broadcast_to((seg / max(seg[-1], 1e-9) * vmax)[:, None], (K, n + 1))], -1)
    m = grid_surface(P, N, U)
    m['idx'] = m['idx'][:, ::-1].copy()
    if caps:
        parts = [m]
        for end, sgn in ((0, -1), (K - 1, 1)):
            cap = sphere(1.0, n, max(4, n // 2))                 # a small sphere closes each end
            cap = xform(cap, chain(frame_to(tang[end] * sgn, pts[end]), S(rad[end])))
            parts.append(cap)
        m = merge(*parts)
    return m


def box(sx, sy, sz, center=(0, 0, 0)):
    """A box with hard edges (24 vertices), UVs per face in metres (so world-scaled textures tile evenly)."""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    faces = [((1, 0, 0), (0, 1, 0), (0, 0, 1), hx, sy, sz), ((-1, 0, 0), (0, -1, 0), (0, 0, 1), hx, sy, sz),
             ((0, 1, 0), (-1, 0, 0), (0, 0, 1), hy, sx, sz), ((0, -1, 0), (1, 0, 0), (0, 0, 1), hy, sx, sz),
             ((0, 0, 1), (1, 0, 0), (0, 1, 0), hz, sx, sy), ((0, 0, -1), (1, 0, 0), (0, -1, 0), hz, sx, sy)]
    P, N, U, I = [], [], [], []
    for k, (n, uax, vax, d, su, sv) in enumerate(faces):
        n, uax, vax = np.array(n, float), np.array(uax, float), np.array(vax, float)
        c = n * d
        hu, hv = su / 2, sv / 2
        for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            P.append(c + uax * du * hu + vax * dv * hv)
            N.append(n)
            U.append(((du + 1) / 2 * su, (dv + 1) / 2 * sv))
        b = 4 * k
        I += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
    m = mesh(np.array(P) + np.asarray(center, float), N, U, I)
    return m


def rbox(sx, sy, sz, r=0.03, n=5, center=(0, 0, 0)):
    """A rounded box: smooth corners of radius r (cartoon furniture, crates, signs). UVs in metres per face."""
    h = np.array([sx, sy, sz], float) / 2
    r = float(min(r, *(h * 0.98)))
    inner = h - r

    def samples(hh, ii):
        band = ii + (hh - ii) * np.sin(np.linspace(0, math.pi / 2, n + 1))[1:]
        return np.r_[-band[::-1], -ii, ii, band] if ii > 1e-6 else np.r_[-band[::-1], 0.0, band]
    parts = []
    for ax in range(3):
        a1, a2 = [i for i in range(3) if i != ax]
        g1, g2 = samples(h[a1], inner[a1]), samples(h[a2], inner[a2])
        A, B = np.meshgrid(g1, g2)
        for sg in (-1, 1):
            Q = np.zeros(A.shape + (3,))
            Q[..., ax] = sg * h[ax]
            Q[..., a1] = A
            Q[..., a2] = B
            C = np.clip(Q, -inner, inner)
            D = Q - C
            D /= np.maximum(np.linalg.norm(D, axis=-1, keepdims=True), 1e-12)
            P = C + D * r
            U = np.stack([P[..., a1] + h[a1], P[..., a2] + h[a2]], -1)
            m = grid_surface(P, D, U)
            tri = m['pos'][m['idx']]
            fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            if np.sum(fn[:, ax] * sg) < 0:
                m['idx'] = m['idx'][:, ::-1].copy()
            parts.append(m)
    m = merge(*parts)
    m['pos'] += np.asarray(center, np.float32)
    return m


def cylinder(r, h, n=32, caps=True, z0=0.0, r2=None):
    """A cylinder (or a cone frustum with r2) standing on z0, with hard-edged caps."""
    r2 = r if r2 is None else r2
    a = np.linspace(0, 2 * math.pi, n + 1)
    slope = (r - r2) / h
    P, N, U = [], [], []
    for z, rr in ((z0 + h, r2), (z0, r)):
        for k, ang in enumerate(a):
            P.append((rr * math.sin(ang), -rr * math.cos(ang), z))
            nn = np.array([math.sin(ang), -math.cos(ang), slope])
            N.append(nn / np.linalg.norm(nn))
            U.append((k / n, 0.0 if z > z0 else 1.0))
    I = []
    for k in range(n):
        I += [(k, n + 1 + k, k + 1), (k + 1, n + 1 + k, n + 2 + k)]
    parts = [mesh(P, N, U, I)]
    if caps:
        for z, rr, s in ((z0 + h, r2, 1), (z0, r, -1)):
            if rr <= 0:
                continue
            Pc = [(0, 0, z)] + [(rr * math.sin(t), -rr * math.cos(t), z) for t in a]
            Uc = [(0.5, 0.5)] + [(0.5 + 0.5 * math.sin(t), 0.5 - 0.5 * math.cos(t)) for t in a]
            Ic = [(0, k + 1, k + 2) if s > 0 else (0, k + 2, k + 1) for k in range(n)]
            parts.append(mesh(Pc, [(0, 0, s)] * len(Pc), Uc, Ic))
    return merge(*parts)


def disc(r, n=40, z=0.0):
    a = np.linspace(0, 2 * math.pi, n + 1)
    P = [(0, 0, z)] + [(r * math.sin(t), -r * math.cos(t), z) for t in a]
    U = [(0.5, 0.5)] + [(0.5 + 0.5 * math.sin(t), 0.5 - 0.5 * math.cos(t)) for t in a]
    return mesh(P, [(0, 0, 1)] * len(P), U, [(0, k + 1, k + 2) for k in range(n)])


def torus(R, r, n=48, m=16):
    u = np.linspace(0, 2 * math.pi, n + 1)
    v = np.linspace(0, 2 * math.pi, m + 1)
    U_, V_ = np.meshgrid(u, v)
    N = np.stack([np.cos(V_) * np.sin(U_), -np.cos(V_) * np.cos(U_), np.sin(V_)], -1)
    C = np.stack([R * np.sin(U_), -R * np.cos(U_), np.zeros_like(U_)], -1)
    UV = np.stack([U_ / (2 * math.pi), V_ / (2 * math.pi)], -1)
    mm = grid_surface(C + r * N, N, UV)
    mm['idx'] = mm['idx'][:, ::-1].copy()
    return mm


def plane(sx, sy, nx=1, ny=1, center=(0, 0, 0), uv_m=True):
    """A flat XY plane facing +Z. With uv_m the UVs are in metres."""
    x = np.linspace(-sx / 2, sx / 2, nx + 1)
    y = np.linspace(-sy / 2, sy / 2, ny + 1)
    X, Y = np.meshgrid(x, y)
    P = np.stack([X, Y, np.zeros_like(X)], -1) + np.asarray(center, float)
    N = np.broadcast_to(np.array([0, 0, 1.0]), P.shape)
    U = np.stack([X + sx / 2, Y + sy / 2], -1) if uv_m else np.stack([(X + sx / 2) / sx, (Y + sy / 2) / sy], -1)
    m = grid_surface(P, N, U)
    m['idx'] = m['idx'][:, ::-1].copy()
    return m


def quad(w, h, center=(0, 0, 0), facing='-y'):
    """A vertical rectangle facing -Y (towards the default camera), UV 0..1 (for signs, posters, screens)."""
    hw, hh = w / 2, h / 2
    P = np.array([(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)]) + np.asarray(center, float)
    m = mesh(P, [(0, -1, 0)] * 4, [(0, 0), (1, 0), (1, 1), (0, 1)], [(0, 1, 2), (0, 2, 3)])
    return m


def ellipsoid(rx, ry, rz, nu=32, nv=20):
    return xform(sphere(1.0, nu, nv), S(rx, ry, rz))


def capsule(a, b, r, n=16):
    return tube([a, b], r, n=n, caps=True)


def extrude(poly, depth, center=(0, 0, 0)):
    """Extrudes a simple 2D polygon (in X-Z, counter-clockwise) along +Y by depth (signs, cut-outs, arrows)."""
    poly = np.asarray(poly, float)
    if _area(poly) < 0:
        poly = poly[::-1]
    tris = _earclip(poly)
    n = len(poly)
    P, N, U, I = [], [], [], []
    for y, s in ((0.0, -1), (depth, 1)):
        base = len(P)
        for x, z in poly:
            P.append((x, y, z))
            N.append((0, s, 0))
            U.append((x, z))
        for t in tris:
            I.append((base + t[0], base + t[1], base + t[2]) if s < 0 else (base + t[0], base + t[2], base + t[1]))
    for k in range(n):
        (x0, z0), (x1, z1) = poly[k], poly[(k + 1) % n]
        nn = np.array([z1 - z0, 0, -(x1 - x0)])
        nn = nn / max(np.linalg.norm(nn), 1e-9)
        b = len(P)
        P += [(x0, 0, z0), (x1, 0, z1), (x1, depth, z1), (x0, depth, z0)]
        N += [tuple(nn)] * 4
        U += [(0, 0), (1, 0), (1, 1), (0, 1)]
        I += [(b, b + 2, b + 1), (b, b + 3, b + 2)]
    return mesh(np.array(P) + np.asarray(center, float), N, U, I)


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def _earclip(p):
    idx = list(range(len(p)))
    tris = []
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = p[i0], p[i1], p[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 0:
                continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                if _inside(p[j], a, b, c):
                    ok = False
                    break
            if ok:
                tris.append((i0, i1, i2))
                idx.pop(k)
                break
        else:
            break
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def _inside(pt, a, b, c):
    def s(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = s(pt, a, b), s(pt, b, c), s(pt, c, a)
    return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))


def bezier(p0, p1, p2, n=12):
    """Points on a quadratic Bezier (rubber-hose limbs)."""
    t = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = (np.asarray(v, float) for v in (p0, p1, p2))
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2


def recompute_normals(m):
    """Smooth vertex normals from the triangles (for meshes built by displacement)."""
    p, I = m['pos'].astype(np.float64), m['idx']
    fn = np.cross(p[I[:, 1]] - p[I[:, 0]], p[I[:, 2]] - p[I[:, 0]])
    n = np.zeros_like(p)
    for k in range(3):
        np.add.at(n, I[:, k], fn)
    m = dict(m)
    m['nrm'] = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(np.float32)
    return m
