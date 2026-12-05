"""Geometry of the butter squishy: the simulation lattice (hex cells split into tets), its boundary quads,
a 2-level Catmull-Clark subdivision written as one sparse matrix (render surface = S2 @ boundary nodes),
and the wax coat cut into Voronoi shards with wiggly crack lines.
Run:  python3 geom.py   -> build/geom.npz (+ build/geom_shards.png, a quick look at the shard layout)"""
import os, sys, math
import numpy as np
import scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as C


def node_id(i, j, k):
    return (i * (C.NY + 1) + j) * (C.NZ + 1) + k


def rounded_project(p, half, r):
    lo = np.array([-half[0] + r, -half[1] + r, r])
    hi = np.array([half[0] - r, half[1] - r, 2 * half[2] - r])
    q = np.clip(p, lo, hi)
    d = p - q
    n = np.linalg.norm(d, axis=-1, keepdims=True)
    return np.where(n > 1e-9, q + r * d / np.maximum(n, 1e-12), p)


def build_lattice():
    xs = np.linspace(-C.BL / 2, C.BL / 2, C.NX + 1)
    ys = np.linspace(-C.BW / 2, C.BW / 2, C.NY + 1)
    zs = np.linspace(0.0, C.BH, C.NZ + 1)
    I, J, K = np.meshgrid(np.arange(C.NX + 1), np.arange(C.NY + 1), np.arange(C.NZ + 1), indexing='ij')
    P = np.stack([xs[I], ys[J], zs[K]], -1).reshape(-1, 3)
    half = np.array([C.BL / 2, C.BW / 2, C.BH / 2])
    depth = np.minimum.reduce([I, C.NX - I, J, C.NY - J, K, C.NZ - K]).reshape(-1).astype(float)
    Pr = rounded_project(P, half, C.CORNER_R)
    w = np.clip(1.0 - depth / 2.5, 0, 1)[:, None] ** 1.5
    P = P + (Pr - P) * w
    tets = []
    for i in range(C.NX):
        for j in range(C.NY):
            for k in range(C.NZ):
                c = {}
                for dx in (0, 1):
                    for dy in (0, 1):
                        for dz in (0, 1):
                            c[(dx, dy, dz)] = node_id(i + dx, j + dy, k + dz)
                if (i + j + k) % 2 == 0:
                    A, B, Cc, D = c[0, 0, 0], c[1, 1, 0], c[1, 0, 1], c[0, 1, 1]
                    tets += [(A, B, Cc, D), (c[1, 0, 0], A, B, Cc), (c[0, 1, 0], A, B, D), (c[0, 0, 1], A, Cc, D), (c[1, 1, 1], B, Cc, D)]
                else:
                    A, B, Cc, D = c[1, 0, 0], c[0, 1, 0], c[0, 0, 1], c[1, 1, 1]
                    tets += [(A, B, Cc, D), (c[0, 0, 0], A, B, Cc), (c[1, 1, 0], A, B, D), (c[1, 0, 1], A, Cc, D), (c[0, 1, 1], B, Cc, D)]
    T = np.array(tets, np.int64)
    X = P[T]
    Dm = np.stack([X[:, 1] - X[:, 0], X[:, 2] - X[:, 0], X[:, 3] - X[:, 0]], -1)
    det = np.linalg.det(Dm)
    flip = det < 0
    T[flip] = T[flip][:, [0, 2, 1, 3]]
    X = P[T]
    Dm = np.stack([X[:, 1] - X[:, 0], X[:, 2] - X[:, 0], X[:, 3] - X[:, 0]], -1)
    vol = np.linalg.det(Dm) / 6.0
    assert vol.min() > 0, vol.min()
    return P, T, Dm, vol, depth.reshape(-1)


def boundary_quads():
    quads = []
    for i in range(C.NX):
        for j in range(C.NY):
            quads.append((node_id(i, j, C.NZ), node_id(i + 1, j, C.NZ), node_id(i + 1, j + 1, C.NZ), node_id(i, j + 1, C.NZ)))
            quads.append((node_id(i, j, 0), node_id(i, j + 1, 0), node_id(i + 1, j + 1, 0), node_id(i + 1, j, 0)))
    for i in range(C.NX):
        for k in range(C.NZ):
            quads.append((node_id(i, 0, k), node_id(i + 1, 0, k), node_id(i + 1, 0, k + 1), node_id(i, 0, k + 1)))
            quads.append((node_id(i, C.NY, k), node_id(i, C.NY, k + 1), node_id(i + 1, C.NY, k + 1), node_id(i + 1, C.NY, k)))
    for j in range(C.NY):
        for k in range(C.NZ):
            quads.append((node_id(0, j, k), node_id(0, j, k + 1), node_id(0, j + 1, k + 1), node_id(0, j + 1, k)))
            quads.append((node_id(C.NX, j, k), node_id(C.NX, j + 1, k), node_id(C.NX, j + 1, k + 1), node_id(C.NX, j, k + 1)))
    return np.array(quads, np.int64)


def fix_orientation(V, F):
    c = V.mean(0)
    a, b, cc, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]
    n = np.cross(cc - a, d - b)
    out = (a + b + cc + d) / 4 - c
    bad = np.sum(n * out, 1) < 0
    F = F.copy()
    F[bad] = F[bad][:, ::-1]
    return F


def cc_matrix(nv, F):
    """One Catmull-Clark step on a closed quad mesh as a sparse (nv'+ne+nf, nv) matrix and the new faces."""
    nf = len(F)
    e = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2)
    key = np.sort(e, 1)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(nf, 4)
    ne = len(uniq)
    fidx = np.repeat(np.arange(nf), 4)
    Fm = sp.csr_matrix((np.full(nf * 4, 0.25), (fidx, F.ravel())), shape=(nf, nv))
    ef = [[] for _ in range(ne)]
    for f in range(nf):
        for s in range(4):
            ef[inv[f, s]].append(f)
    ef = np.array(ef, np.int64)
    assert ef.shape == (ne, 2), "mesh must be closed and manifold"
    Ev = sp.csr_matrix((np.full(ne * 2, 0.25), (np.repeat(np.arange(ne), 2), uniq.ravel())), shape=(ne, nv))
    Ef = sp.csr_matrix((np.full(ne * 2, 0.25), (np.repeat(np.arange(ne), 2), ef.ravel())), shape=(ne, nf))
    Em = Ev + Ef @ Fm
    val = np.bincount(uniq.ravel(), minlength=nv).astype(float)
    vf = sp.csr_matrix((np.ones(nf * 4), (F.ravel(), fidx)), shape=(nv, nf))
    vfn = np.asarray(vf.sum(1)).ravel()
    Q = sp.diags(1.0 / vfn) @ vf @ Fm
    adj = sp.csr_matrix((np.ones(ne * 2), (uniq.ravel(), uniq[:, ::-1].ravel())), shape=(nv, nv))
    R = sp.diags(0.5 / val) @ (adj + sp.diags(val))
    n = val
    Vm = sp.diags(1.0 / n) @ (Q + 2 * R) + sp.diags((n - 3) / n)
    S = sp.vstack([Vm, Em, Fm]).tocsr()
    a, b, c, d = F.T
    eab, ebc, ecd, eda = (nv + inv[:, s] for s in range(4))
    fc = nv + ne + np.arange(nf)
    NF = np.concatenate([np.stack([a, eab, fc, eda], 1), np.stack([b, ebc, fc, eab], 1),
                         np.stack([c, ecd, fc, ebc], 1), np.stack([d, eda, fc, ecd], 1)])
    return S, NF


def vertex_normals_op(nv, F):
    nf = len(F)
    return sp.csr_matrix((np.ones(nf * 4), (F.ravel(), np.repeat(np.arange(nf), 4))), shape=(nv, nf))


def normals(V, F, A):
    a, b, c, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]
    fn = np.cross(c - a, d - b)
    vn = A @ fn
    return vn / np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)


def value_noise3(p, scale, seed):
    """Smooth 3D value noise (trilinear-interpolated random lattice with smoothstep)."""
    rng = np.random.default_rng(seed)
    G = rng.random((64, 64, 64))
    q = p / scale + 17.3
    i0 = np.floor(q).astype(int)
    f = q - i0
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * G[(i0[:, 0] + dx) % 64, (i0[:, 1] + dy) % 64, (i0[:, 2] + dz) % 64]
    return out


def make_shards(V2, F2, rng):
    """Voronoi cells on the rest surface with noise-warped distances, so crack lines wiggle."""
    area_n = np.cross(V2[F2[:, 2]] - V2[F2[:, 0]], V2[F2[:, 3]] - V2[F2[:, 1]])
    fa = 0.5 * np.linalg.norm(area_n, axis=1)
    fc = V2[F2].mean(1)
    cdf = np.cumsum(fa) / fa.sum()
    seeds = []
    tries = 0
    while len(seeds) < C.N_SHARDS and tries < 200000:
        tries += 1
        f = np.searchsorted(cdf, rng.random())
        p = fc[f]
        dmin = C.SHARD_MIN_D * (0.75 + 0.5 * rng.random())
        if all(np.linalg.norm(p - s) > dmin for s in seeds):
            seeds.append(p)
    S = np.array(seeds)
    warp = np.stack([value_noise3(fc, 0.006, 11 + k) for k in range(3)], 1) - 0.5
    warp2 = np.stack([value_noise3(fc, 0.0022, 31 + k) for k in range(3)], 1) - 0.5
    pw = fc + 0.0022 * warp + 0.0009 * warp2
    d = np.linalg.norm(pw[:, None, :] - S[None, :, :], axis=2)
    wgt = (0.004 * rng.random(len(S))) ** 2
    owner = np.argmin(d * d - wgt[None, :], 1)
    nf = len(F2)
    e = np.stack([F2, np.roll(F2, -1, 1)], -1).reshape(-1, 2)
    key = np.sort(e, 1)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(nf, 4)
    ef = [[] for _ in range(len(uniq))]
    for f in range(nf):
        for s in range(4):
            ef[inv[f, s]].append(f)
    ef = np.array(ef)
    nb = [[] for _ in range(nf)]
    for f1, f2 in ef:
        nb[f1].append(f2)
        nb[f2].append(f1)
    for it in range(3):
        changed = 0
        for s in range(len(S)):
            fs = np.where(owner == s)[0]
            if len(fs) == 0:
                continue
            fset = set(fs.tolist())
            seen = set()
            comps = []
            for f0 in fs:
                if f0 in seen:
                    continue
                stack = [f0]
                comp = []
                seen.add(f0)
                while stack:
                    f = stack.pop()
                    comp.append(f)
                    for g in nb[f]:
                        if g in fset and g not in seen:
                            seen.add(g)
                            stack.append(g)
                comps.append(comp)
            if len(comps) > 1:
                comps.sort(key=len, reverse=True)
                for comp in comps[1:]:
                    for f in comp:
                        others = [owner[g] for g in nb[f] if owner[g] != s]
                        if others:
                            owner[f] = max(set(others), key=others.count)
                            changed += 1
        for f in range(nf):
            same = sum(owner[g] == owner[f] for g in nb[f])
            if same <= 1:
                others = [owner[g] for g in nb[f] if owner[g] != owner[f]]
                owner[f] = max(set(others), key=others.count)
                changed += 1
        if changed == 0:
            break
    used = np.unique(owner)
    remap = -np.ones(len(S), int)
    remap[used] = np.arange(len(used))
    owner = remap[owner]
    return owner, S[used], uniq, ef


def objarr(lst):
    a = np.empty(len(lst), dtype=object)
    for i, x in enumerate(lst):
        a[i] = x
    return a


def build():
    rng = np.random.default_rng(C.SEED)
    P, T, Dm, vol, depth = build_lattice()
    Q = boundary_quads()
    bnodes = np.unique(Q)
    bmap = -np.ones(len(P), np.int64)
    bmap[bnodes] = np.arange(len(bnodes))
    F0 = fix_orientation(P[bnodes], bmap[Q])
    S1, F1 = cc_matrix(len(bnodes), F0)
    S2b, F2 = cc_matrix(S1.shape[0], F1)
    S2 = (S2b @ S1).tocsr()
    V2 = S2 @ P[bnodes]
    A2 = vertex_normals_op(len(V2), F2)
    N2 = normals(V2, F2, A2)
    owner, seeds, edges, ef = make_shards(V2, F2, rng)
    ns = owner.max() + 1
    # per shard: surface vertex set, faces (local), boundary edges oriented as in the owning quad
    sh_v, sh_f, sh_b = [], [], []
    for s in range(ns):
        fs = np.where(owner == s)[0]
        Fs = F2[fs]
        vs = np.unique(Fs)
        loc = {int(v): i for i, v in enumerate(vs)}
        sh_v.append(vs)
        sh_f.append(np.vectorize(loc.get)(Fs))
        bset = []
        own = set(fs.tolist())
        for f in fs:
            q = F2[f]
            for t in range(4):
                a, b = int(q[t]), int(q[(t + 1) % 4])
                bset.append((a, b))
        cnt = {}
        for a, b in bset:
            k = (min(a, b), max(a, b))
            cnt[k] = cnt.get(k, 0) + 1
        bd = [(loc[a], loc[b]) for a, b in bset if cnt[(min(a, b), max(a, b))] == 1]
        sh_b.append(np.array(bd, np.int64))
    # crack-line smoothing: each shard's boundary vertices slide along their crack line (junctions fixed),
    # written as a per-shard sparse operator on its own vertices so it holds for any deformed surface
    member = np.zeros(len(V2), np.int64)
    for s in range(ns):
        member[sh_v[s]] += 1
    sh_M = []
    for s in range(ns):
        n = len(sh_v[s])
        nbrs = [[] for _ in range(n)]
        for a, b in sh_b[s]:
            nbrs[a].append(b)
            nbrs[b].append(a)
        Sm = sp.lil_matrix((n, n))
        for i in range(n):
            gv = sh_v[s][i]
            if len(nbrs[i]) == 2 and member[gv] == 2:
                Sm[i, i] = 0.4
                Sm[i, nbrs[i][0]] = 0.3
                Sm[i, nbrs[i][1]] = 0.3
            else:
                Sm[i, i] = 1.0
        Sm = Sm.tocsr()
        M = Sm
        for _ in range(4):
            M = Sm @ M
        M = M.tocoo()
        sh_M.append(np.stack([M.row, M.col, M.data]).astype(np.float64))
    # lattice boundary node -> shard (level-2 vertex v < nb is the vertex point of boundary node v)
    nbn = len(bnodes)
    vf = vertex_normals_op(len(V2), F2)
    node_shard = np.zeros(nbn, np.int64)
    for v in range(nbn):
        fs = vf[v].indices
        o = owner[fs]
        node_shard[v] = np.bincount(o).argmax()
    # surface-layer tets (touching a boundary node) and which boundary nodes they touch
    isb = bmap[T] >= 0
    surf_tet = isb.any(1)
    print(f"lattice {len(P)} nodes, {len(T)} tets; boundary {nbn} nodes, {len(F0)} quads; render surface {len(V2)} verts, {len(F2)} quads; {ns} shards")
    os.makedirs(C.BUILD, exist_ok=True)
    np.savez_compressed(C.GEOM, P=P, T=T, Dm=Dm, vol=vol, depth=depth, bnodes=bnodes, bmap=bmap, F0=F0, F2=F2,
                        S2_data=S2.data, S2_ind=S2.indices, S2_ptr=S2.indptr, S2_shape=np.array(S2.shape),
                        V2=V2, N2=N2, owner=owner, seeds=seeds, node_shard=node_shard, surf_tet=surf_tet,
                        sh_v=objarr(sh_v), sh_f=objarr(sh_f), sh_b=objarr(sh_b), sh_M=objarr(sh_M))
    return dict(P=P, T=T, V2=V2, F2=F2, owner=owner, ns=ns)


def load():
    d = np.load(C.GEOM, allow_pickle=True)
    g = {k: d[k] for k in d.files}
    g['S2'] = sp.csr_matrix((g['S2_data'], g['S2_ind'], g['S2_ptr']), shape=tuple(g['S2_shape']))
    g['A2'] = vertex_normals_op(len(g['V2']), g['F2'])
    return g


if __name__ == '__main__':
    g = build()
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    V2, F2, owner = g['V2'], g['F2'], g['owner']
    rng = np.random.default_rng(3)
    cols = rng.random((owner.max() + 1, 3)) * 0.7 + 0.3
    fig = plt.figure(figsize=(14, 7))
    for k, (el, az) in enumerate(((35, -60), (-35, 120))):
        ax = fig.add_subplot(1, 2, k + 1, projection='3d')
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        pc = Poly3DCollection(V2[F2], facecolors=cols[owner], edgecolors='none')
        ax.add_collection3d(pc)
        ax.set_xlim(-0.085, 0.085); ax.set_ylim(-0.085, 0.085); ax.set_zlim(-0.06, 0.11)
        ax.view_init(el, az)
        ax.set_axis_off()
    plt.tight_layout()
    plt.savefig(os.path.join(C.BUILD, 'geom_shards.png'), dpi=80)
