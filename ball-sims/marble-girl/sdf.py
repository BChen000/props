"""sdf: signed distance fields in numpy, meshed with marching cubes, with skin weights and ambient occlusion taken
from the same primitives. Every organic part of the marble girl (head, hair, hoodie, hands, joggers, shoes) is a
Shape: primitives smooth-unioned in order, then smooth subtractions and intersections, then optional surface detail.
Each added primitive names the bone it belongs to, so a vertex's weights come from how close it lies to each
primitive (exp(-distance / tau)), which blends joints the way the surface itself blends.

  s = Shape('hand_L', voxel=0.001)
  s.add(capsule(a, b, r), bone='index_01.L', k=0.008)
  mesh = s.mesh()          # dict(v, f, w: {bone: weights}, d: distances)
"""
import numpy as np


# --------------------------------------------------------------------------- primitives (vectorised over P (N,3))
def _n(x):
    return np.sqrt(np.einsum('...i,...i->...', x, x))


def sphere(c, r):
    c = np.asarray(c, float)
    return lambda P: _n(P - c) - r


def ellipsoid(c, rad, R=None):
    """IQ's bound for an ellipsoid; R (3x3) rotates the ellipsoid's axes (columns) into world."""
    c, rad = np.asarray(c, float), np.asarray(rad, float)

    def f(P):
        q = P - c
        if R is not None:
            q = q @ np.asarray(R)
        q = q / rad
        k0 = _n(q)
        k1 = _n(q / rad)
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
    return f


def capsule(a, b, r):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ba = b - a
    bb = ba @ ba

    def f(P):
        pa = P - a
        h = np.clip(pa @ ba / bb, 0.0, 1.0)
        return _n(pa - h[:, None] * ba) - r
    return f


def round_cone(a, b, r1, r2):
    """IQ's exact round cone: sphere r1 at a, sphere r2 at b, tangent cone between."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ba = b - a
    l2 = ba @ ba
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2

    def f(P):
        pa = P - a
        y = pa @ ba
        z = y - l2
        v = pa * l2 - np.outer(y, ba)
        x2 = np.einsum('ij,ij->i', v, v)
        y2 = y * y * l2
        z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d3 = (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1
        d1 = np.sqrt(x2 + z2) * il2 - r2
        d2 = np.sqrt(x2 + y2) * il2 - r1
        out = np.where(np.sign(y) * a2 * y2 < k, d2, d3)
        out = np.where(np.sign(z) * a2 * z2 > k, d1, out)
        return out
    return f


def round_box(c, half, r, R=None):
    c, half = np.asarray(c, float), np.asarray(half, float)

    def f(P):
        q = P - c
        if R is not None:
            q = q @ np.asarray(R)
        q = np.abs(q) - (half - r)
        return _n(np.maximum(q, 0.0)) + np.minimum(q.max(axis=1), 0.0) - r
    return f


def torus(c, rmaj, rmin, R=None, sy=1.0):
    """Torus around local z; R rotates local into world (columns = local axes). sy squashes the ring in local y."""
    c = np.asarray(c, float)

    def f(P):
        q = P - c
        if R is not None:
            q = q @ np.asarray(R)
        ring = np.sqrt(q[:, 0] ** 2 + (q[:, 1] / sy) ** 2) - rmaj
        return np.sqrt(ring ** 2 + q[:, 2] ** 2) - rmin
    return f


def plane(n, o):
    """Half-space: negative on the side n points away from (distance to the plane through o)."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    o = np.asarray(o, float)
    return lambda P: (P - o) @ n


def cyl_y(c, r, h):
    """A capped cylinder along world z (named for history), radius r, half height h."""
    c = np.asarray(c, float)

    def f(P):
        q = P - c
        d = np.stack([np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - r, np.abs(q[:, 2]) - h], 1)
        return np.minimum(d.max(1), 0) + _n(np.maximum(d, 0))
    return f


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def rot(axis, ang):
    """3x3 rotation matrix about a world axis (radians)."""
    axis = np.asarray(axis, float)
    axis = axis / np.linalg.norm(axis)
    x, y, z = axis
    c, s = np.cos(ang), np.sin(ang)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def frame(xdir, zhint):
    """Columns: local x along xdir, local z as close to zhint as possible, y = z cross x."""
    x = np.asarray(xdir, float)
    x = x / np.linalg.norm(x)
    z = np.asarray(zhint, float)
    z = z - x * (z @ x)
    z = z / np.linalg.norm(z)
    y = np.cross(z, x)
    return np.stack([x, y, z], 1)


# --------------------------------------------------------------------------- shapes
class Shape:
    def __init__(self, name, voxel, pad=0.01):
        self.name, self.voxel, self.pad = name, voxel, pad
        self.adds, self.ops, self.details = [], [], []
        self.bounds = None

    def add(self, f, bone, k=0.0, tau=None, solid=True):
        """solid=False: a weight-only primitive (pulls skin weights toward `bone` without changing the shape)."""
        self.adds.append(dict(f=f, bone=bone, k=k, tau=tau, solid=solid))
        return self

    def sub(self, f, k=0.0):
        self.ops.append(('sub', f, k))
        return self

    def inter(self, f, k=0.0):
        self.ops.append(('int', f, k))
        return self

    def detail(self, fn):
        """fn(P, d) -> d: a surface detail (grooves, ribs) applied after the booleans."""
        self.details.append(fn)
        return self

    def set_bounds(self, lo, hi):
        self.bounds = (np.asarray(lo, float), np.asarray(hi, float))
        return self

    def prim_d(self, P, solid_only=False):
        return [a['f'](P) for a in self.adds if a['solid'] or not solid_only]

    def eval(self, P, with_prims=False):
        adds = [a for a in self.adds if a['solid']]
        ds = [a['f'](P) for a in adds]
        d = ds[0]
        for a, di in zip(adds[1:], ds[1:]):
            d = smin(d, di, a['k'])
        for kind, f, k in self.ops:
            if kind == 'sub':
                d = smax(d, -f(P), k)
            else:
                d = smax(d, f(P), k)
        for fn in self.details:
            d = fn(P, d)
        return (d, ds) if with_prims else d

    def grid(self):
        lo, hi = self.bounds
        lo, hi = lo - self.pad, hi + self.pad
        n = np.maximum(np.ceil((hi - lo) / self.voxel).astype(int) + 1, 2)
        return lo, n

    def volume(self, chunk=400000):
        lo, n = self.grid()
        xs = [lo[i] + np.arange(n[i]) * self.voxel for i in range(3)]
        vol = np.empty(tuple(n), np.float32)
        nyz = n[1] * n[2]
        Y, Z = np.meshgrid(xs[1], xs[2], indexing='ij')
        YZ = np.stack([Y.ravel(), Z.ravel()], 1)
        step = max(1, chunk // nyz)
        for i0 in range(0, n[0], step):
            i1 = min(n[0], i0 + step)
            X = np.repeat(xs[0][i0:i1], nyz)
            P = np.column_stack([X, np.tile(YZ, (i1 - i0, 1))])
            vol[i0:i1] = self.eval(P).reshape(i1 - i0, n[1], n[2])
        return vol, lo

    def mesh(self, keep='largest', min_tris=200):
        from skimage import measure
        vol, lo = self.volume()
        v, f, _, _ = measure.marching_cubes(vol, 0.0, spacing=(self.voxel,) * 3)
        v = v + lo
        f = f[:, ::-1].copy()                       # outward-facing winding for Blender
        v, f = clean_components(v, f, keep, min_tris)
        return dict(v=v.astype(np.float64), f=f.astype(np.int64))

    def weights(self, v, taus=None, default_tau=0.012, top=4):
        """{bone: (N,) weights} from the distance to each added primitive."""
        ds = self.prim_d(v)
        acc = {}
        for a, d in zip(self.adds, ds):
            tau = a['tau'] or default_tau
            w = np.exp(-np.maximum(d, 0.0) / tau)
            acc[a['bone']] = np.maximum(acc.get(a['bone'], 0), w) if a['bone'] in acc else w
        bones = list(acc)
        W = np.stack([acc[b] for b in bones], 1)
        if W.shape[1] > top:                        # keep the strongest `top` per vertex
            idx = np.argsort(-W, axis=1)[:, top:]
            np.put_along_axis(W, idx, 0.0, axis=1)
        W = W / np.maximum(W.sum(1, keepdims=True), 1e-12)
        return {b: W[:, i] for i, b in enumerate(bones)}


def clean_components(v, f, keep='largest', min_tris=200):
    """Drop small loose pieces of a marching-cubes mesh."""
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    n = len(v)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    nc, lab = connected_components(A, directed=False)
    ft = lab[f[:, 0]]
    counts = np.bincount(ft, minlength=nc)
    if keep == 'largest':
        good = np.zeros(nc, bool)
        good[np.argmax(counts)] = True
    else:
        good = counts >= min_tris
    fk = f[good[ft]]
    used = np.unique(fk)
    remap = -np.ones(n, np.int64)
    remap[used] = np.arange(len(used))
    return v[used], remap[fk]


def smooth_weights(f, n, W, iters=4, lam=0.5):
    """Laplacian smoothing of per-vertex weight columns over the mesh graph."""
    import scipy.sparse as sp
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    A.data[:] = 1.0
    deg = np.asarray(A.sum(1)).ravel()
    for _ in range(iters):
        W = (1 - lam) * W + lam * (A @ W) / np.maximum(deg[:, None], 1)
    return W / np.maximum(W.sum(1, keepdims=True), 1e-12)


def vertex_normals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    vn = np.zeros_like(v)
    for i in range(3):
        np.add.at(vn, f[:, i], fn)
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


def sdf_ao(field, v, nrm, steps=(0.004, 0.010, 0.020, 0.035, 0.055), strength=1.0):
    """Ambient occlusion from a signed distance field (IQ): how much the field closes in along the normal."""
    occ = np.zeros(len(v))
    sca = 1.0
    for h in steps:
        d = field(v + nrm * h)
        occ += (h - np.minimum(d, h)) * sca
        sca *= 0.75
    return np.clip(1.0 - strength * occ / sum(steps) * 3.0, 0.0, 1.0)


def laplacian_smooth(v, f, iters=2, lam=0.5, fixed=None):
    import scipy.sparse as sp
    n = len(v)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr()
    A.data[:] = 1.0
    deg = np.asarray(A.sum(1)).ravel()[:, None]
    v = v.copy()
    for i in range(iters):
        for l in (lam, -lam - 0.02):              # Taubin: shrink then inflate
            avg = (A @ v) / np.maximum(deg, 1)
            dv = l * (avg - v)
            if fixed is not None:
                dv[fixed] = 0
            v = v + dv
    return v
