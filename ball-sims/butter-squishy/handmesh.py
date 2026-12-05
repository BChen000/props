"""Procedural hands for HANDS=1: a right hand modelled as a smooth signed-distance blend (round-cone finger
segments, a padded palm, thenar and hypothenar pads, knuckles, wrist and forearm), meshed once with marching
cubes in a relaxed rest pose, simplified, then skinned to the hands.py skeleton with dual-quaternion skinning
every frame. Nails are separate curved plates riding the last bone of each finger. The left hand is the mirror.
Run:  python3 handmesh.py  -> build/hand_rest.npz (+ build/hand_check.png)"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import settings as C
import hands as H

REST = {'index': (3.0, 14, 18, 9), 'middle': (0.0, 15, 20, 10), 'ring': (-2.0, 26, 36, 20),
        'pinky': (-4.0, 30, 40, 22), 'thumb': (-18.0, -8.0, 28.0, 26.0)}
STEP = 0.0009
PATH = os.path.join(C.BUILD, 'hand_rest.npz')
PARENT = {'index0': 'root', 'index1': 'index0', 'index2': 'index1', 'middle0': 'root', 'middle1': 'middle0',
          'middle2': 'middle1', 'ring0': 'root', 'ring1': 'ring0', 'ring2': 'ring1', 'pinky0': 'root',
          'pinky1': 'pinky0', 'pinky2': 'pinky1', 'thumb0': 'root', 'thumb1': 'thumb0', 'thumb2': 'thumb1'}
BONES = ['root'] + list(PARENT.keys())


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


def round_cone(P, a, b, r0, r1, Fr=None, flat=1.0):
    """Capsule with a linearly tapering radius; flat < 1 squashes it along the bone frame's z (back of the finger)."""
    ab = b - a
    L2 = ab @ ab
    t = np.clip(((P - a) @ ab) / L2, 0, 1)
    q = P - (a + t[:, None] * ab)
    if Fr is not None and flat != 1.0:
        qz = q @ Fr[:, 2]
        d = np.sqrt(np.maximum(np.sum(q * q, 1) - qz * qz, 0) + (qz / flat) ** 2)
    else:
        d = np.linalg.norm(q, axis=1)
    return d - (r0 + (r1 - r0) * t)


def ellipsoid(P, c, r):
    q = (P - c) / r
    k0 = np.linalg.norm(q, axis=1)
    k1 = np.linalg.norm(q / r, axis=1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def rbox(P, c, h, r):
    q = np.abs(P - c) - (np.asarray(h) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(np.max(q, axis=1), 0) - r


def hand_sdf(P, bones):
    B = {n: (a, b, r0, r1, Fr) for n, a, b, r0, r1, Fr in bones}
    fingers = None
    for f in H.FINGERS:
        d = None
        for k in range(3):
            a, b, r0, r1, Fr = B[f"{f}{k}"]
            dk = round_cone(P, a, b, r0, r1, Fr, flat=0.90)
            d = dk if d is None else smin(d, dk, 0.0025)
        fingers = d if fingers is None else smin(fingers, d, 0.0012)
    th = None
    for k in range(3):
        a, b, r0, r1, Fr = B[f"thumb{k}"]
        dk = round_cone(P, a, b, r0, r1, Fr, flat=0.90)
        th = dk if th is None else smin(th, dk, 0.003)
    palm = rbox(P, np.array([0.045, -0.003, -0.0015]), (0.036, 0.029, 0.0098), 0.0085)
    for f, rr in (('index', 0.0108), ('middle', 0.0110), ('ring', 0.0104), ('pinky', 0.0094)):
        m = np.array(H.MCP[f])
        palm = smin(palm, round_cone(P, np.array([0.016, m[1] * 0.55, -0.001]), m - np.array([0.004, 0, -0.001]), rr * 0.9, rr), 0.008)
        palm = smin(palm, ellipsoid(P, m + np.array([-0.002, 0.0, 0.0045]), np.array([0.0085, 0.0088, 0.0072])), 0.004)
    palm = smin(palm, ellipsoid(P, np.array([0.030, 0.021, -0.010]), np.array([0.027, 0.016, 0.012])), 0.008)
    palm = smin(palm, ellipsoid(P, np.array([0.030, -0.027, -0.008]), np.array([0.028, 0.012, 0.0095])), 0.008)
    arm_a, arm_b = np.array([0.012, -0.003, -0.002]), np.array([-0.17, -0.003, -0.004])
    ab = arm_b - arm_a
    t = np.clip(((P - arm_a) @ ab) / (ab @ ab), 0, 1)
    q = P - (arm_a + t[:, None] * ab)
    hw = 0.0265 + 0.008 * t
    ht = 0.0185 + 0.007 * t
    arm = np.sqrt((q[:, 0] / ht) ** 2 + (q[:, 1] / hw) ** 2 + (q[:, 2] / ht) ** 2) * ht - ht
    palm = smin(palm, arm, 0.012)
    d = smin(palm, fingers, 0.0050)
    d = smin(d, th, 0.0075)
    return d


def build():
    from skimage import measure
    import fast_simplification as FS
    bones = H.fk(REST)
    lo = np.array([-0.13, -0.070, -0.075])
    hi = np.array([0.205, 0.105, 0.040])
    n = np.ceil((hi - lo) / STEP).astype(int) + 1
    xs = lo[0] + np.arange(n[0]) * STEP
    ys = lo[1] + np.arange(n[1]) * STEP
    zs = lo[2] + np.arange(n[2]) * STEP
    vol = np.zeros((n[0], n[1], n[2]), np.float32)
    Yg, Zg = np.meshgrid(ys, zs, indexing='ij')
    for i, x in enumerate(xs):
        P = np.stack([np.full(Yg.size, x), Yg.ravel(), Zg.ravel()], 1)
        vol[i] = hand_sdf(P, bones).reshape(Yg.shape)
    vol[0] = np.maximum(vol[0], 0.001)
    verts, faces, normals, _ = measure.marching_cubes(vol, 0.0, spacing=(STEP, STEP, STEP))
    verts = verts + lo
    faces = faces[:, ::-1].copy()
    print('mc', len(verts), 'verts', len(faces), 'faces')
    v2, f2 = FS.simplify(verts.astype(np.float32), faces.astype(np.int32), target_reduction=0.72)
    v2 = v2.astype(np.float64)
    v2 = taubin(v2, f2, 8)
    print('simplified', len(v2), 'verts', len(f2), 'faces')
    W = weights(v2, bones)
    nails = nail_meshes(bones)
    np.savez(PATH, V=v2, F=f2, W=W, nails_V=np.array([nv for nv, nf, b in nails], dtype=object),
             nails_F=np.array([nf for nv, nf, b in nails], dtype=object), nails_B=np.array([b for nv, nf, b in nails]))
    return v2, f2, W


def taubin(V, F, it):
    import scipy.sparse as sp
    n = len(V)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    A = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    A = ((A + A.T) > 0).astype(float)
    deg = np.asarray(A.sum(1)).ravel()
    Lm = sp.diags(1 / np.maximum(deg, 1)) @ A
    for _ in range(it):
        V = V + 0.5 * (Lm @ V - V)
        V = V - 0.53 * (Lm @ V - V)
    return V


def weights(V, bones):
    B = {n: (a, b, r0, r1, Fr) for n, a, b, r0, r1, Fr in bones}
    idx = {n: i for i, n in enumerate(BONES)}
    nb = len(BONES)
    best = np.full(len(V), 1e9)
    which = np.zeros(len(V), np.int64)
    s_along = np.zeros(len(V))
    for n in PARENT:
        a, b, r0, r1, Fr = B[n]
        ab = b - a
        L = np.linalg.norm(ab)
        t = np.clip(((V - a) @ ab) / (L * L), 0, 1)
        d = np.linalg.norm(V - (a + t[:, None] * ab), axis=1) - (r0 + (r1 - r0) * t)
        s = (V - a) @ (ab / L)
        better = d < best
        best[better] = d[better]
        which[better] = idx[n]
        s_along[better] = s[better]
    # vertices closer to the palm or arm than to any finger stay on the root
    palm_d = np.full(len(V), 1e9)
    for n, a, b, r0, r1, Fr in bones:
        if n.startswith('palm'):
            ab = b - a
            t = np.clip(((V - a) @ ab) / (ab @ ab), 0, 1)
            palm_d = np.minimum(palm_d, np.linalg.norm(V - (a + t[:, None] * ab), axis=1) - r0)
    W = np.zeros((len(V), nb))
    for i in range(len(V)):
        bi = which[i]
        name = BONES[bi]
        par = PARENT[name]
        r0 = B[name][2]
        delta = 0.55 * r0 if par != 'root' else 0.75 * r0
        sv = s_along[i]
        wb = np.clip((sv + delta) / (2 * delta), 0, 1)
        wb = wb * wb * (3 - 2 * wb)
        if par == 'root' and palm_d[i] < best[i] - 0.002:
            wb = 0.0
        W[i, bi] += wb
        W[i, idx[par]] += 1 - wb
    return W


def nail_meshes(bones):
    out = []
    B = {n: (a, b, r0, r1, Fr) for n, a, b, r0, r1, Fr in bones}
    for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        name = f + '2'
        a, b, r0, r1, Fr = B[name]
        L = np.linalg.norm(b - a)
        nu, nvv = 14, 13
        verts = []
        for layer, off in ((0, 0.0002), (1, 0.00065)):
            for i in range(nu):
                u = i / (nu - 1)
                x = L * (0.30 + 0.72 * u)
                rr = r0 + (r1 - r0) * min(1.0, x / L)
                half = math.radians(62) * (0.78 + 0.22 * math.sin(math.pi * min(1, u * 1.15)))
                if u < 0.12:
                    half *= 0.6 + 0.4 * (u / 0.12)
                for j in range(nvv):
                    v = -1 + 2 * j / (nvv - 1)
                    th = v * half
                    ell = 1.0 / math.sqrt((math.cos(th) / 0.90) ** 2 + math.sin(th) ** 2)
                    rad = rr * ell + off
                    dip = 0.0
                    if x > L:
                        dip = (x - L) * 0.55
                    p = a + Fr[:, 0] * x + (Fr[:, 2] * math.cos(th) + Fr[:, 1] * math.sin(th)) * rad - Fr[:, 2] * dip
                    verts.append(p)
        verts = np.array(verts)
        faces = []
        per = nu * nvv
        for i in range(nu - 1):
            for j in range(nvv - 1):
                q = [i * nvv + j, (i + 1) * nvv + j, (i + 1) * nvv + j + 1, i * nvv + j + 1]
                faces.append([per + k for k in q])
                faces.append(q[::-1])
        for i in range(nu - 1):
            for j in (0, nvv - 1):
                a0, a1 = i * nvv + j, (i + 1) * nvv + j
                faces.append([a0, a1, per + a1, per + a0] if j == 0 else [a1, a0, per + a0, per + a1])
        for j in range(nvv - 1):
            for i in (0, nu - 1):
                a0, a1 = i * nvv + j, i * nvv + j + 1
                faces.append([a1, a0, per + a0, per + a1] if i == 0 else [a0, a1, per + a1, per + a0])
        out.append((verts, np.array(faces), BONES.index(name)))
    return out


# ---------------- dual-quaternion skinning ----------------
def qmul(a, b):
    w1, x1, y1, z1 = np.moveaxis(a, -1, 0)
    w2, x2, y2, z2 = np.moveaxis(b, -1, 0)
    return np.stack([w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2], -1)


def mat2q(R):
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def bone_dq(rest, posed):
    """Dual quaternions (nb, 8) taking rest hand-local points to posed hand-local points, per BONES order."""
    Rb = {n: (a, Fr) for n, a, b, r0, r1, Fr in rest}
    Pb = {n: (a, Fr) for n, a, b, r0, r1, Fr in posed}
    out = np.zeros((len(BONES), 8))
    for i, n in enumerate(BONES):
        if n == 'root':
            out[i] = [1, 0, 0, 0, 0, 0, 0, 0]
            continue
        a0, F0 = Rb[n]
        a1, F1 = Pb[n]
        R = F1 @ F0.T
        t = a1 - R @ a0
        q = mat2q(R)
        tq = np.array([0, *t])
        d = 0.5 * qmul(tq, q)
        out[i, :4] = q
        out[i, 4:] = d
    return out


def dqs(V, W, DQ):
    q0 = DQ[:, :4]
    ref = q0[0]
    sign = np.where((q0 @ ref) < 0, -1.0, 1.0)
    DQs = DQ * sign[:, None]
    b = W @ DQs
    r = b[:, :4]
    d = b[:, 4:]
    nr = np.linalg.norm(r, axis=1, keepdims=True)
    r = r / nr
    d = d / nr
    w, x, y, z = r.T
    Rm = np.empty((len(V), 3, 3))
    Rm[:, 0, 0] = 1 - 2 * (y * y + z * z); Rm[:, 0, 1] = 2 * (x * y - z * w); Rm[:, 0, 2] = 2 * (x * z + y * w)
    Rm[:, 1, 0] = 2 * (x * y + z * w); Rm[:, 1, 1] = 1 - 2 * (x * x + z * z); Rm[:, 1, 2] = 2 * (y * z - x * w)
    Rm[:, 2, 0] = 2 * (x * z - y * w); Rm[:, 2, 1] = 2 * (y * z + x * w); Rm[:, 2, 2] = 1 - 2 * (x * x + y * y)
    rc = np.stack([r[:, 0], -r[:, 1], -r[:, 2], -r[:, 3]], 1)
    t = 2 * qmul(d, rc)[:, 1:]
    return np.einsum('vij,vj->vi', Rm, V) + t


def load():
    d = np.load(PATH, allow_pickle=True)
    return {k: d[k] for k in d.files}


if __name__ == '__main__':
    import time
    t = time.time()
    V, F, W = build()
    print('built in', round(time.time() - t, 1), 's')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(14, 6))
    for k, (el, az) in enumerate(((60, -90), (10, -30))):
        ax = fig.add_subplot(1, 2, k + 1, projection='3d')
        nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        shade = np.clip(nrm @ np.array([0.3, -0.4, 0.86]), 0.15, 1)
        pc = Poly3DCollection(V[F], facecolors=np.stack([shade, shade * 0.85, shade * 0.75], 1), edgecolors='none')
        ax.add_collection3d(pc)
        ax.set_xlim(-0.05, 0.2); ax.set_ylim(-0.12, 0.13); ax.set_zlim(-0.12, 0.13)
        ax.view_init(el, az)
        ax.set_axis_off()
    plt.tight_layout()
    plt.savefig(os.path.join(C.BUILD, 'hand_check.png'), dpi=80)


# ---------------- Blender objects ----------------
class Hands:
    """Both hands as Blender meshes, posed per frame from choreo.py."""

    def __init__(self):
        import bpy
        import scene as S
        import choreo as CH
        self.bpy = bpy
        self.CH = CH
        d = load()
        self.V = d['V']
        self.F = d['F']
        self.W = d['W']
        self.nV = [np.asarray(v, float) for v in d['nails_V']]
        self.nF = [np.asarray(f, int) for f in d['nails_F']]
        self.nB = [int(b) for b in d['nails_B']]
        self.rest = H.fk(REST)
        skin = self.skin_material(S)
        nail = self.nail_material(S)
        self.objects = []
        self.hand_obs = {}
        self.nail_obs = {}
        blush = self.blush()
        for side in (-1, 1):
            F = self.F if side > 0 else self.F[:, ::-1]
            ob = S.mesh_obj("Hand" + ("L" if side < 0 else "R"), self.V, F, smooth=True)
            ob.data.materials.append(skin)
            at = ob.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
            at.data.foreach_set('vector', self.V.astype(np.float32).ravel())
            bl = ob.data.attributes.new('blush', 'FLOAT', 'POINT')
            bl.data.foreach_set('value', blush.astype(np.float32))
            self.hand_obs[side] = ob
            self.objects.append(ob)
            nv = np.concatenate(self.nV)
            nf = []
            off = 0
            for v, f in zip(self.nV, self.nF):
                ff = f + off
                nf.append(ff if side > 0 else ff[:, ::-1])
                off += len(v)
            nob = S.mesh_obj("Nails" + ("L" if side < 0 else "R"), nv, np.concatenate(nf), smooth=True)
            nob.data.materials.append(nail)
            self.nail_obs[side] = nob
            self.objects.append(nob)

    def blush(self):
        b = np.zeros(len(self.V))
        for n, a, bb, r0, r1, Fr in self.rest:
            if n.startswith('palm'):
                continue
            for p, rad in ((a + Fr[:, 2] * r0 * 0.8, 0.007), (bb, 0.008)):
                d = np.linalg.norm(self.V - p, axis=1)
                b = np.maximum(b, np.exp(-(d / rad) ** 2))
        for f in H.FINGERS:
            p = np.array(H.MCP[f]) + np.array([0, 0, 0.008])
            d = np.linalg.norm(self.V - p, axis=1)
            b = np.maximum(b, 0.8 * np.exp(-(d / 0.009) ** 2))
        return b

    def skin_material(self, S):
        m, nt, out = S.new_mat("Skin")
        L = nt.links.new
        at = S.node(nt, 'ShaderNodeAttribute', (-1200, 0)); at.attribute_name = 'rest'
        bl = S.node(nt, 'ShaderNodeAttribute', (-1200, 300)); bl.attribute_name = 'blush'
        nz = S.node(nt, 'ShaderNodeTexNoise', (-900, -200))
        nz.inputs['Scale'].default_value = 900.0
        nz.inputs['Detail'].default_value = 2.0
        L(at.outputs['Vector'], nz.inputs['Vector'])
        nz2 = S.node(nt, 'ShaderNodeTexNoise', (-900, 100))
        nz2.inputs['Scale'].default_value = 60.0
        nz2.inputs['Detail'].default_value = 3.0
        L(at.outputs['Vector'], nz2.inputs['Vector'])
        c1 = S.node(nt, 'ShaderNodeMix', (-600, 200), data_type='RGBA')
        c1.inputs['A'].default_value = (*S.srgb2lin((0.88, 0.68, 0.55)), 1)
        c1.inputs['B'].default_value = (*S.srgb2lin((0.84, 0.63, 0.50)), 1)
        L(nz2.outputs['Fac'], c1.inputs['Factor'])
        c2 = S.node(nt, 'ShaderNodeMix', (-400, 200), data_type='RGBA')
        L(c1.outputs['Result'], c2.inputs['A'])
        c2.inputs['B'].default_value = (*S.srgb2lin((0.85, 0.54, 0.47)), 1)
        fm = S.node(nt, 'ShaderNodeMath', (-600, 400), operation='MULTIPLY')
        L(bl.outputs['Fac'], fm.inputs[0]); fm.inputs[1].default_value = 0.55
        L(fm.outputs[0], c2.inputs['Factor'])
        b = S.node(nt, 'ShaderNodeBsdfPrincipled', (0, 0))
        L(c2.outputs['Result'], b.inputs['Base Color'])
        b.subsurface_method = 'BURLEY'
        b.inputs['Subsurface Weight'].default_value = 0.85
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.38, 0.22)
        b.inputs['Subsurface Scale'].default_value = 0.0035
        b.inputs['Roughness'].default_value = 0.5
        b.inputs['Specular IOR Level'].default_value = 0.42
        bm = S.node(nt, 'ShaderNodeBump', (-200, -200))
        bm.inputs['Strength'].default_value = 0.12
        bm.inputs['Distance'].default_value = 0.0002
        L(nz.outputs['Fac'], bm.inputs['Height'])
        L(bm.outputs['Normal'], b.inputs['Normal'])
        L(b.outputs[0], out.inputs[0])
        return m

    def nail_material(self, S):
        m, nt, out = S.new_mat("Nail")
        b = S.node(nt, 'ShaderNodeBsdfPrincipled', (0, 0))
        b.inputs['Base Color'].default_value = (*S.srgb2lin((0.95, 0.78, 0.74)), 1)
        b.inputs['Roughness'].default_value = 0.22
        b.inputs['Coat Weight'].default_value = 0.6
        b.inputs['Coat Roughness'].default_value = 0.08
        b.subsurface_method = 'BURLEY'
        b.inputs['Subsurface Weight'].default_value = 0.25
        b.inputs['Subsurface Scale'].default_value = 0.001
        nt.links.new(b.outputs[0], out.inputs[0])
        return m

    def pose_world(self, side, t):
        pose, yaw, pitch, roll, Wt = self.CH.hand_state(side, t)
        Rm = H.hand_rot(side, yaw, pitch, roll)
        S_ = np.diag([1.0, -1.0 if side < 0 else 1.0, 1.0])
        DQ = bone_dq(self.rest, H.fk(pose))
        Vl = dqs(self.V, self.W, DQ)
        M = Rm @ S_
        Vw = Vl @ M.T + Wt
        nails = []
        for v, b in zip(self.nV, self.nB):
            Wn = np.zeros((len(v), len(BONES)))
            Wn[:, b] = 1.0
            nails.append(dqs(v, Wn, DQ) @ M.T + Wt)
        return Vw, np.concatenate(nails)

    def pose(self, f):
        t = f / C.FPS
        pts = []
        for side in (-1, 1):
            Vw, Nw = self.pose_world(side, t)
            ob = self.hand_obs[side]
            ob.data.vertices.foreach_set('co', Vw.astype(np.float32).ravel())
            ob.data.update()
            nob = self.nail_obs[side]
            nob.data.vertices.foreach_set('co', Nw.astype(np.float32).ravel())
            nob.data.update()
            # keep only what can be in frame for the render region
            pts.append(Vw[::3])
        P = np.concatenate(pts)
        return P[(P[:, 1] > -0.40)]
