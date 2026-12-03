"""meshes: small parametric meshes in numpy (swept tubes, rounded-rectangle sweeps, lathes, ribbed rings, spheres)
for the marble girl's hard parts: headphones, drawstrings, cuffs, waistband, the marble patch."""
import numpy as np


def _grid_faces(nu, nv, wrap_u=True, wrap_v=False):
    f = []
    uu = nu if wrap_u else nu - 1
    vv = nv if wrap_v else nv - 1
    for i in range(vv):
        for j in range(uu):
            a = i * nu + j
            b = i * nu + (j + 1) % nu
            c = ((i + 1) % nv) * nu + (j + 1) % nu
            d = ((i + 1) % nv) * nu + j
            f += [(a, b, c), (a, c, d)]
    return np.array(f, np.int64)


def frames_along(pts, up=(0, 0, 1)):
    """Rotation-minimising frames (tangent, normal, binormal) along a polyline."""
    pts = np.asarray(pts, float)
    t = np.gradient(pts, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = np.zeros_like(t)
    u = np.asarray(up, float)
    n0 = u - t[0] * (u @ t[0])
    if np.linalg.norm(n0) < 1e-6:
        n0 = np.cross(t[0], [1, 0, 0])
    n[0] = n0 / np.linalg.norm(n0)
    for i in range(1, len(pts)):
        v = n[i - 1] - t[i] * (n[i - 1] @ t[i])
        n[i] = v / max(np.linalg.norm(v), 1e-9)
    b = np.cross(t, n)
    return t, n, b


def sweep(pts, profile, up=(0, 0, 1), cap=True, frames=None):
    """Sweep a closed 2D profile (K,2) in the (normal, binormal) plane along pts (M,3). Returns v, f."""
    pts = np.asarray(pts, float)
    t, n, b = frames if frames is not None else frames_along(pts, up)
    prof = np.asarray(profile, float)
    K, M = len(prof), len(pts)
    if callable(getattr(prof, '__call__', None)):
        pass
    v = (pts[:, None, :] + prof[None, :, 0, None] * n[:, None, :] + prof[None, :, 1, None] * b[:, None, :])
    v = v.reshape(-1, 3)
    f = _grid_faces(K, M, wrap_u=True, wrap_v=False)
    if cap:
        c0, c1 = len(v), len(v) + 1
        v = np.vstack([v, pts[0], pts[-1]])
        cf = [(c0, (j + 1) % K, j) for j in range(K)] + [(c1, (M - 1) * K + j, (M - 1) * K + (j + 1) % K)
                                                         for j in range(K)]
        f = np.vstack([f, np.array(cf, np.int64)])
    return v, f


def sweep_var(pts, profiles, up=(0, 0, 1), cap=True):
    """Like sweep, with one profile per point (M,K,2)."""
    pts = np.asarray(pts, float)
    t, n, b = frames_along(pts, up)
    P = np.asarray(profiles, float)
    M, K = P.shape[:2]
    v = pts[:, None, :] + P[:, :, 0, None] * n[:, None, :] + P[:, :, 1, None] * b[:, None, :]
    v = v.reshape(-1, 3)
    f = _grid_faces(K, M, wrap_u=True, wrap_v=False)
    if cap:
        c0, c1 = len(v), len(v) + 1
        v = np.vstack([v, pts[0], pts[-1]])
        cf = [(c0, (j + 1) % K, j) for j in range(K)] + [(c1, (M - 1) * K + j, (M - 1) * K + (j + 1) % K)
                                                         for j in range(K)]
        f = np.vstack([f, np.array(cf, np.int64)])
    return v, f


def circle(r, k=16):
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    return np.stack([np.cos(a) * r, np.sin(a) * r], 1)


def rounded_rect(w, h, r, k=6):
    """Closed rounded rectangle, width w (first axis), height h, corner radius r, k points per corner."""
    pts = []
    cs = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]
    for cx, cy, a0 in cs:
        for a in np.linspace(np.radians(a0), np.radians(a0 + 90), k):
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(pts)


def lathe(profile, axis_o, axis_d, k=48, ref=(0, 0, 1)):
    """Revolve profile points (r, h) around an axis through axis_o along axis_d. Open profile, closed revolution."""
    d = np.asarray(axis_d, float)
    d /= np.linalg.norm(d)
    e1 = np.asarray(ref, float) - d * (np.asarray(ref, float) @ d)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(d, e1)
    prof = np.asarray(profile, float)
    a = np.linspace(0, 2 * np.pi, k, endpoint=False)
    ring = np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2      # (k,3)
    v = (np.asarray(axis_o, float) + prof[:, None, 1, None] * d + prof[:, None, 0, None] * ring[None]).reshape(-1, 3)
    f = _grid_faces(k, len(prof), wrap_u=True, wrap_v=False)
    return v, f


def uv_sphere(c, r, nu=24, nv=14):
    th = np.linspace(0, np.pi, nv)
    ph = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    v = np.array([[np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)] for t in th for p in ph]) * r + c
    f = _grid_faces(nu, nv, wrap_u=True, wrap_v=False)
    # collapse the degenerate pole rows' zero-area triangles: Blender merges them on cleanup
    return v, f


def merge(*parts):
    vs, fs, off = [], [], 0
    for v, f in parts:
        vs.append(v)
        fs.append(f + off)
        off += len(v)
    return np.vstack(vs), np.vstack(fs)
