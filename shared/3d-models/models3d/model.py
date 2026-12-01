"""Parts, models and the model registry.

A Model is a list of Parts. A Part is a rigid piece with its own origin (pivot), for example a drawer, a lid or a
lamp arm, so an animation can slide or turn it; parts can hang off a parent part. Every Part holds one or more
(mesh, material) primitives, written in the model's coordinates. Models also carry named anchors (points worth
knowing, like a lamp's bulb or a board's pins), and marble track pieces carry sockets and the marble's centre line.
"""
import math

import numpy as np

from .core import join
from .materials import Material, mat

DEFAULT_SMOOTH = 35.0     # degrees: faces meeting at a sharper angle keep a hard edge


class Part:
    def __init__(self, name, pivot=(0, 0, 0), parent=None, smooth=None, motion=None):
        self.name = name
        self.prims = []                       # [(Mesh, Material)]
        self.pivot = np.asarray(pivot, float)
        self.parent = parent
        self.smooth = smooth
        self.motion = motion                  # hint for animators: dict(kind, axis, range)

    def mesh_count(self):
        """Triangles that go into the files (zero-area ones from collinear polygon corners are dropped)."""
        n = 0
        for m, _ in self.prims:
            tri, _ = m.tris()
            if len(tri):
                P = m.v[tri]
                n += int((np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-14).sum())
        return n


class Model:
    def __init__(self, name="model", smooth=DEFAULT_SMOOTH):
        self.name = name
        self.pack = ""
        self.desc = ""
        self.tags = []
        self.smooth = smooth
        self.parts = {}
        self.anchors = {}                     # name -> (x, y, z)
        self.sockets = []                     # [dict(name, pos, dir)] for marble track pieces
        self.path = None                      # (n, 3) marble centre line for track pieces
        self.guides = {}                      # name -> [(n, 3) point lists] that move with the model
        self.params = {}

    # ---------------------------------------------------------------------------------------------- building
    def part(self, name, pivot=None, parent=None, smooth=None, motion=None):
        if name not in self.parts:
            self.parts[name] = Part(name, (0, 0, 0) if pivot is None else pivot, parent, smooth, motion)
        p = self.parts[name]
        if pivot is not None:
            p.pivot = np.asarray(pivot, float)
        if parent is not None:
            p.parent = parent
        if smooth is not None:
            p.smooth = smooth
        if motion is not None:
            p.motion = motion
        return p

    def add(self, mesh, material, part="body", **kw):
        """Adds a mesh (model coordinates) with a material (name or Material) to a part."""
        if mesh is None or not len(mesh.f):
            return self
        m = material if isinstance(material, Material) else mat(material)
        p = self.part(part, **kw)
        for i, (old, om) in enumerate(p.prims):
            if om == m:
                p.prims[i] = (join(old, mesh), om)
                break
        else:
            p.prims.append((mesh, m))
        return self

    def anchor(self, name, pos):
        self.anchors[name] = tuple(float(x) for x in pos)
        return self

    def socket(self, name, pos, direction):
        d = np.asarray(direction, float)
        d = d / np.linalg.norm(d)
        self.sockets.append(dict(name=name, pos=tuple(float(x) for x in pos), dir=tuple(float(x) for x in d)))
        return self

    # ---------------------------------------------------------------------------------------------- queries
    def materials(self):
        out = {}
        for p in self.parts.values():
            for _, m in p.prims:
                out[m.name] = m
        return out

    def bounds(self):
        vs = [m.v for p in self.parts.values() for m, _ in p.prims if len(m.v)]
        if not vs:
            return np.zeros(3), np.zeros(3)
        v = np.concatenate(vs)
        return v.min(0), v.max(0)

    def size(self):
        lo, hi = self.bounds()
        return hi - lo

    def tri_count(self):
        return sum(p.mesh_count() for p in self.parts.values())

    def socket_by(self, name):
        for s in self.sockets:
            if s["name"] == name:
                return s
        raise KeyError(name)

    def part_order(self):
        """Parts with every parent before its children."""
        done, out = set(), []

        def visit(n):
            if n in done:
                return
            p = self.parts[n]
            if p.parent and p.parent in self.parts:
                visit(p.parent)
            done.add(n)
            out.append(n)
        for n in self.parts:
            visit(n)
        return out

    # ---------------------------------------------------------------------------------------------- editing
    def transformed(self, R=None, t=(0, 0, 0), name=None):
        """A copy turned by the 3x3 matrix R (about the origin) and moved by t."""
        R = np.eye(3) if R is None else np.asarray(R, float)
        t = np.asarray(t, float)
        out = Model(name or self.name, self.smooth)
        out.pack, out.desc, out.tags, out.params = self.pack, self.desc, list(self.tags), dict(self.params)
        for n, p in self.parts.items():
            q = Part(n, R @ p.pivot + t, p.parent, p.smooth, dict(p.motion) if p.motion else None)
            if q.motion and "axis" in q.motion:
                q.motion["axis"] = tuple(float(x) for x in R @ np.asarray(q.motion["axis"], float))
            q.prims = [(m.rotated(R).moved(t), mm) for m, mm in p.prims]
            out.parts[n] = q
        out.anchors = {k: tuple(R @ np.asarray(v) + t) for k, v in self.anchors.items()}
        out.sockets = [dict(name=s["name"], pos=tuple(R @ np.asarray(s["pos"]) + t),
                            dir=tuple(R @ np.asarray(s["dir"]))) for s in self.sockets]
        out.path = None if self.path is None else np.asarray(self.path) @ R.T + t
        out.guides = {k: [np.asarray(a) @ R.T + t for a in v] for k, v in self.guides.items()}
        return out

    def merge(self, other, prefix):
        """Adds another model's parts (renamed prefix + name), anchors and sockets."""
        for n, p in other.parts.items():
            q = Part(prefix + n, p.pivot, (prefix + p.parent) if p.parent else None, p.smooth, p.motion)
            q.prims = list(p.prims)
            if q.smooth is None and other.smooth != self.smooth:
                q.smooth = other.smooth
            self.parts[q.name] = q
        for k, v in other.anchors.items():
            self.anchors[prefix + k] = v
        for s in other.sockets:
            self.sockets.append(dict(s, name=prefix + s["name"]))
        for k, v in other.guides.items():
            self.guides.setdefault(k, []).extend(v)
        return self

    def on_floor(self):
        """Moves the model so its lowest point sits at z = 0 (x and y unchanged)."""
        lo, _ = self.bounds()
        return self.transformed(t=(0, 0, -lo[2]))

    def info(self):
        lo, hi = self.bounds()
        return dict(
            name=self.name, pack=self.pack, desc=self.desc, tags=list(self.tags),
            size_m=[round(float(x), 4) for x in hi - lo],
            bounds_m=[[round(float(x), 4) for x in lo], [round(float(x), 4) for x in hi]],
            tris=int(self.tri_count()),
            parts=[dict(name=n, parent=p.parent, pivot=[round(float(x), 4) for x in p.pivot],
                        materials=[m.name for _, m in p.prims],
                        **({"motion": p.motion} if p.motion else {})) for n, p in self.parts.items()],
            materials=sorted(self.materials()),
            anchors={k: [round(float(x), 4) for x in v] for k, v in self.anchors.items()},
            sockets=[dict(name=s["name"], pos=[round(float(x), 4) for x in s["pos"]],
                          dir=[round(float(x), 4) for x in s["dir"]]) for s in self.sockets],
            params=self.params,
        )


# ---------------------------------------------------------------------------------------------- normals
def corner_arrays(mesh, smooth_deg):
    """Triangles of a mesh with per-corner positions, normals and UVs, dropping degenerate triangles.
    smooth_deg: neighbouring faces closer than this angle share a smooth normal; 0 shades every face flat.
    UVs: the mesh's own (per face) if it has them, otherwise a box projection in metres."""
    tri, tuv = mesh.tris()
    if not len(tri):
        z = np.zeros((0, 3))
        return z, z, np.zeros((0, 2)), np.zeros((0,), np.int64)
    v = mesh.v
    P = v[tri]
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(fn, axis=1)
    keep = area > 1e-14
    tri, P, fn, area = tri[keep], P[keep], fn[keep], area[keep]
    if tuv is not None:
        tuv = tuv[keep]
    fnu = fn / area[:, None]
    T = len(tri)
    if smooth_deg <= 0 or T == 0:
        N = np.repeat(fnu[:, None, :], 3, 1)
    else:
        cosl = math.cos(math.radians(smooth_deg))
        cv = tri.reshape(-1)
        ct = np.repeat(np.arange(T), 3)
        order = np.argsort(cv, kind="stable")
        cvs, cts = cv[order], ct[order]
        nC = len(cvs)
        new = np.r_[True, cvs[1:] != cvs[:-1]]
        gid = np.cumsum(new) - 1
        gstart = np.flatnonzero(new)
        gsize = np.diff(np.r_[gstart, nC])
        cnt = gsize[gid]
        total = int(cnt.sum())
        rep = np.repeat(np.arange(nC), cnt)
        startpos = np.r_[0, np.cumsum(cnt)[:-1]]
        k = np.arange(total) - np.repeat(startpos, cnt)
        partner = np.repeat(gstart[gid], cnt) + k
        ti, tj = cts[rep], cts[partner]
        ok = np.einsum("ij,ij->i", fnu[ti], fnu[tj]) >= cosl
        acc = np.zeros((nC, 3))
        w = fn[tj[ok]]
        for d in range(3):
            acc[:, d] = np.bincount(rep[ok], weights=w[:, d], minlength=nC)
        acc /= np.linalg.norm(acc, axis=1, keepdims=True) + 1e-30
        Ns = np.zeros((nC, 3))
        Ns[order] = acc
        N = Ns.reshape(T, 3, 3)
    if tuv is not None:
        UV = tuv
    else:
        ax = np.argmax(np.abs(fnu), axis=1)
        UV = np.zeros((T, 3, 2))
        for a, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))):
            sel = ax == a
            UV[sel, :, 0] = P[sel][:, :, i]
            UV[sel, :, 1] = P[sel][:, :, j]
    return P, N, UV, tri


def indexed(mesh, smooth_deg, with_uv=True):
    """Deduplicated vertex arrays for one primitive: pos (V, 3), nrm (V, 3), uv (V, 2), idx (3T,)."""
    P, N, UV, tri = corner_arrays(mesh, smooth_deg)
    if not len(tri):
        return None
    vid = tri.reshape(-1).astype(np.float64)
    if not with_uv:
        UV = np.zeros_like(UV)
    key = np.c_[vid, np.round(N.reshape(-1, 3), 5), np.round(UV.reshape(-1, 2), 6)]
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    pos = P.reshape(-1, 3)[first]
    nrm = N.reshape(-1, 3)[first]
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    uv = UV.reshape(-1, 2)[first]
    return pos, nrm, uv, inv.astype(np.uint32)


# ---------------------------------------------------------------------------------------------- registry
REGISTRY = {}


def model(name, pack, desc, tags=(), variants=None):
    """Registers a builder: @model('desk_lamp', 'detective', 'An office desk lamp ...'). The builder takes keyword
    parameters (all optional) and returns a Model. variants: {suffix: kwargs} exported as extra GLB files."""
    def deco(fn):
        REGISTRY[name] = dict(fn=fn, pack=pack, desc=desc, tags=list(tags), variants=dict(variants or {}))
        return fn
    return deco


def build(name, **kw):
    if name not in REGISTRY:
        raise KeyError(f"unknown model {name!r}; try models3d.names()")
    r = REGISTRY[name]
    m = r["fn"](**kw)
    m.name = name
    m.pack, m.desc, m.tags = r["pack"], r["desc"], list(r["tags"])
    m.params = {k: (list(v) if isinstance(v, tuple) else v) for k, v in kw.items()}
    return m


def names(pack=None):
    return [n for n, r in REGISTRY.items() if pack is None or r["pack"] == pack]


def packs():
    out = []
    for r in REGISTRY.values():
        if r["pack"] not in out:
            out.append(r["pack"])
    return out
