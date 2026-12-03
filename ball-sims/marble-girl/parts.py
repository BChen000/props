"""parts: the marble girl's body parts as signed distance shapes (organic parts) and parametric meshes (hard parts).
Every function returns the shape or mesh in the rest pose (A-pose, metres, Z up, facing -Y) with the bones that move
it. build_girl.py meshes them, weights them and binds them to the rig."""
import numpy as np

from sdf import (Shape, capsule, ellipsoid, frame, plane, rot, round_box, round_cone, smax, smin, sphere, torus,
                 cyl_y, _n)
from settings import (BANGS_Z, BLUSH, FACE, FACE_OPENING, FINGER_REST_CURL, FINGERS, FOREARM_DIR, HAND_FRAME_L, HEAD, J,  # noqa: E501
                      HAND_SCALE, PALM_LEN, THUMB)
import meshes as M

MX = np.array([-1.0, 1.0, 1.0])


def side_pt(p, s):
    return np.asarray(p, float) * (MX if s == 'R' else 1.0)


def joint(name, s):
    return side_pt(J[name + '_L'], s)


# --------------------------------------------------------------------------- head (skin) + neck
def face_surface_y(x, z, shape=None):
    """Where the face surface is (y) at (x, z)."""
    s = shape or head_shape(stage='bare')
    ys = np.linspace(-0.16, 0.0, 3201)
    P = np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1)
    return float(ys[np.argmax(s.eval(P) < 0)])


def head_shape(stage='full'):
    """A smooth porcelain head like the lofi art's: an oval face, round cheeks, a small pointed chin, a soft little
    nose (stage 'bare' leaves the nose off). The eyes and mouth are painted on (face_atlas.py)."""
    H = HEAD
    s = Shape('head', voxel=0.0010)
    s.add(ellipsoid(H['cranium_c'], H['cranium_r']), 'head', tau=0.02)
    s.add(ellipsoid(H['face_c'], H['face_r']), 'head', k=H['k_face'], tau=0.02)
    s.add(ellipsoid(H['jaw_c'], H['jaw_r']), 'head', k=H['k_jaw'], tau=0.02)
    s.add(sphere(H['chin_c'], H['chin_r']), 'head', k=H['k_chin'], tau=0.02)
    for sx in (-1, 1):
        s.add(sphere(np.array(H['cheek_c']) * [sx, 1, 1], H['cheek_r']), 'head', k=H['k_cheek'], tau=0.02)
    s.add(round_cone((0, 0.022, 1.075), (0, 0.016, 1.300), 0.043, 0.040), 'neck', k=0.026, tau=0.012)
    s.add(ellipsoid((0, 0.020, 1.120), (0.06, 0.05, 0.05)), 'chest', tau=0.015, solid=False)
    s.inter(plane((0, 0, -1), (0, 0, 1.060)))
    s.set_bounds((-0.12, -0.13, 1.055), (0.12, 0.135, 1.525))
    if stage == 'bare':
        return s
    from settings import NOSE
    bare = head_shape('bare')

    def on(p, out):
        y = face_surface_y(p[0], p[2], bare)
        return np.array([p[0], y - out, p[2]])
    b0, b1 = NOSE['bridge']
    s.add(capsule(on(b0, -0.0030), on(b1, 0.0020), NOSE['bridge_r']), 'head', k=0.010)
    s.add(sphere(on(NOSE['tip'], 0.0034), NOSE['tip_r']), 'head', k=0.008)
    for sx in (-1, 1):
        w = np.array(NOSE['wing']) * [sx, 1, 1]
        s.add(sphere(on(w, 0.0018), NOSE['wing_r']), 'head', k=0.006)
    return s


def face_uvs(v):
    """Painted-feature UVs on the head (head-space vertices): one 0..1 square per feature cell, front-projected
    (the right eye mirrored, so both outer corners match). Vertices behind the face get (-2, -2)."""
    out = {}
    back = v[:, 1] > -0.02
    for nm, cx, cz, cell, mirror in (('eye_L', FACE['eye_x'], FACE['eye_z'], FACE['eye_cell'], False),
                                     ('eye_R', -FACE['eye_x'], FACE['eye_z'], FACE['eye_cell'], True),
                                     ('mouth', 0.0, FACE['mouth_z'], FACE['mouth_cell'], False)):
        u = (v[:, 0] - cx) / cell
        u = (-u if mirror else u) + 0.5
        w = (v[:, 2] - cz) / cell + 0.5
        uv = np.stack([u, w], 1)
        uv[back] = -2.0
        out[nm] = uv
    return out


def face_blush(v):
    blush = np.zeros(len(v))
    for sx in (-1, 1):
        q = (v - [sx * BLUSH['x'], BLUSH['y'], BLUSH['z']]) / [BLUSH['rx'], 0.03, BLUSH['rz']]
        blush = np.maximum(blush, np.exp(-np.sum(q[:, [0, 2]] ** 2, 1) * 1.1) * (v[:, 1] < BLUSH['y'] + 0.02))
    return blush


# --------------------------------------------------------------------------- hair (rigid on the head)
BUN_C = np.array([0.0, 0.064, 1.560])          # a big bun at the back of the crown, like the art
BUN_R = 0.051
CROWN = np.array([0.0, 0.016, 1.420])


def face_outline():
    """(z grid, half-width) of the face seen from the front: face, cheeks, jaw and chin only (no cranium, no neck)."""
    H = HEAD
    s = Shape('face_outline', voxel=0.002)
    s.add(ellipsoid(H['face_c'], H['face_r']), 'head')
    s.add(ellipsoid(H['jaw_c'], H['jaw_r']), 'head', k=H['k_jaw'])
    s.add(sphere(H['chin_c'], H['chin_r']), 'head', k=H['k_chin'])
    for sx in (-1, 1):
        s.add(sphere(np.array(H['cheek_c']) * [sx, 1, 1], H['cheek_r']), 'head', k=H['k_cheek'])
    zs = np.arange(1.20, 1.43, 0.002)
    xs = np.linspace(0.0, 0.12, 601)
    hw = np.zeros(len(zs))
    for y in np.linspace(-0.13, -0.03, 21):
        X, Z = np.meshgrid(xs, zs)
        Pp = np.stack([X.ravel(), np.full(X.size, y), Z.ravel()], 1)
        ins = (s.eval(Pp) < 0).reshape(X.shape)
        hw = np.maximum(hw, np.where(ins.any(1), xs[np.clip(ins.shape[1] - 1 - np.argmax(ins[:, ::-1], 1), 0, None)], 0.0))
    i = int(np.argmax(hw))
    hw[i:] = hw[i]                       # above its widest point the opening keeps that width up to the fringe
    return zs, hw


_OUTLINE = None


def _face_opening(P):
    """The hole the face shows through: the face's own outline plus a margin (never narrower than the neck), from
    the fringe down past the chin, in front of y=-0.04. The fringe's lower edge hangs in pointed clumps."""
    global _OUTLINE
    if _OUTLINE is None:
        _OUTLINE = face_outline()
    zs, hw = _OUTLINE
    O = FACE_OPENING
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    a1, l1 = O['clump']
    a2, l2 = O['clump2']
    tri = lambda u: 1.0 - np.abs(2.0 * np.mod(u, 1.0) - 1.0)          # 0 at the gaps, 1 at a clump's tip
    tips = a1 * tri(x / l1 + 0.5) ** 1.6 + a2 * tri(x / l2 + 0.27) ** 1.6
    top = (z + tips) - BANGS_Z                                         # clump tips hang below BANGS_Z
    side = np.abs(x) - np.maximum(np.interp(z, zs, hw) + O['margin'], O['min_hw'])
    bottom = (BANGS_Z - 0.32) - z
    d2 = smax(smax(side, top, 0.004), bottom, 0.004)
    return np.maximum(d2, y + 0.040)


def _hair_grooves(P, d):
    """Soft wide clumps radiating from the crown (fine strands are in the material), a swirl on the bun."""
    q = P - CROWN
    phi = np.arctan2(q[:, 0], -q[:, 1])
    rad = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2)
    g = (0.5 + 0.5 * np.cos(16 * phi + 0.7 * np.sin(rad * 30) + 0.8 * np.sin(phi * 3))) ** 2
    amp = 0.0005 * np.clip((rad - 0.03) / 0.05, 0, 1)
    b = P - BUN_C
    bd = _n(b)
    bphi = np.arctan2(b[:, 0], -b[:, 1])
    gb = (0.5 + 0.5 * np.cos(7 * bphi + b[:, 2] * 80)) ** 2
    wb = np.clip((BUN_R + 0.015 - bd) / 0.015, 0, 1)
    near = np.abs(d) < 0.004
    out = d.copy()
    out[near] += ((1 - wb) * amp * g + wb * 0.0010 * gb)[near]
    return out


def hair_shape():
    s = Shape('hair', voxel=0.0011)
    s.add(ellipsoid(CROWN + [0, 0.004, 0], (0.114, 0.122, 0.128)), 'head')                    # a slim bob, like the art
    s.add(round_cone((0, 0.030, 1.290), (0, 0.022, 1.398), 0.104, 0.112), 'head', k=0.045)
    s.add(ellipsoid((0, 0.060, 1.330), (0.104, 0.096, 0.095)), 'head', k=0.04)
    s.add(sphere(BUN_C, BUN_R), 'head', k=0.014)
    n = np.array([0.0, 0.30, -1.0])
    s.inter(plane(n, (0, 0, 1.268)), k=0.012)                      # bob length, a little longer in front
    s.sub(_face_opening, k=0.0025)
    s.sub(lambda P: np.maximum(_n((P - [0, 0.028, 0])[:, :2]) - 0.064, P[:, 2] - 1.345), k=0.02)   # hollow round neck
    s.detail(_hair_grooves)
    s.set_bounds((-0.15, -0.14, 1.24), (0.15, 0.17, 1.63))
    return s


def hair_tie():
    """A pink band round the base of the bun."""
    c = BUN_C + np.array([0, -0.009, -0.040])
    import meshes as Mx
    a = np.radians(np.linspace(0, 360, 49)[:-1])
    ax = np.array([0, -0.22, 1.0])
    ax /= np.linalg.norm(ax)
    e1 = np.array([1.0, 0, 0])
    e2 = np.cross(ax, e1)
    pts = c + 0.0345 * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2)
    pts = np.vstack([pts, pts[:1]])
    return Mx.sweep(pts, Mx.circle(0.0045, 14), up=tuple(ax), cap=False)


def hair_tangent(v):
    """Hair direction at each vertex: from the crown downward, swirling on the bun."""
    q = v - CROWN
    t = np.stack([q[:, 0], q[:, 1], np.full(len(v), -0.05)], 1)
    t[:, 2] -= np.clip(-q[:, 2], 0, None) * 2.5
    b = v - BUN_C
    near_bun = _n(b) < BUN_R + 0.012
    tb = np.cross(b, [0, 0, 1.0])
    t[near_bun] = tb[near_bun]
    return t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)


# --------------------------------------------------------------------------- hoodie
def _bounded(fn_plane, c, r):
    """A cut that only acts within radius r of c."""
    c = np.asarray(c, float)
    return lambda P: np.maximum(fn_plane(P), _n(P - c) - r)


CUFF_LEN = 0.032


def _elbow_folds(P, d):
    """Soft rings of folds where the sleeves bunch at the elbows."""
    out = d.copy()
    for sd in 'LR':
        el, wr, sh = joint('elbow', sd), joint('wrist', sd), joint('arm', sd)
        ax = (wr - sh) / np.linalg.norm(wr - sh)
        q = P - el
        t = q @ ax
        w = np.exp(-(t / 0.055) ** 2) * (np.abs(d) < 0.004)
        out += w * 0.0016 * np.sin(t * 2 * np.pi / 0.026 + 1.3)
    return out


def hoodie_shape():
    s = Shape('hoodie', voxel=0.0024)
    s.add(ellipsoid((0, 0.012, 1.058), (0.117, 0.094, 0.156)), 'chest', tau=0.03)            # a slim body, like the art
    s.add(ellipsoid((0, 0.018, 1.140), (0.086, 0.080, 0.082)), 'chest', k=0.04, tau=0.03)     # sloping shoulders
    s.add(ellipsoid((0, 0.006, 0.928), (0.114, 0.090, 0.134)), 'spine', k=0.04, tau=0.03)
    s.add(ellipsoid((0, 0.008, 0.838), (0.117, 0.091, 0.088)), 'hips', k=0.04, tau=0.025)
    for sd in 'LR':
        sh, el, wr = joint('arm', sd), joint('elbow', sd), joint('wrist', sd)
        fd = wr - el
        fd /= np.linalg.norm(fd)
        cuff0 = wr - fd * (CUFF_LEN + 0.004)
        s.add(sphere(side_pt((0.106, 0.014, 1.108), sd), 0.046), 'shoulder.' + sd, k=0.045, tau=0.02)
        s.add(round_cone(sh, el, 0.045, 0.041), 'upper_arm.' + sd, k=0.028, tau=0.016)
        s.add(round_cone(el, cuff0 + fd * 0.004, 0.041, 0.037), 'forearm.' + sd, k=0.015, tau=0.016)
        s.sub(_bounded(lambda P, c=cuff0, d=fd: -((P - c) @ d), cuff0, 0.09), k=0.004)   # sleeve ends at the cuff
    # the hood, bunched in a thick roll round the neck and lying on the back
    R = rot([1, 0, 0], np.radians(-30))
    s.add(torus((0, 0.040, 1.172), 0.076, 0.031, R=R, sy=0.92), 'chest', k=0.03, tau=0.02)
    s.add(ellipsoid((0, 0.094, 1.118), (0.102, 0.044, 0.108), R=rot([1, 0, 0], np.radians(-12))), 'chest', k=0.03)
    s.add(ellipsoid((0, 0.080, 1.208), (0.082, 0.038, 0.048)), 'chest', k=0.03)       # the hood rising behind the neck
    s.sub(cyl_y((0, 0.018, 1.42), 0.050, 0.24), k=0.006)                      # neck hole
    s.sub(lambda P: np.where(np.abs(P[:, 0]) < 0.21, P[:, 2] - 0.792, 1.0), k=0.006)  # hem
    s.detail(_elbow_folds)
    s.set_bounds((-0.50, -0.17, 0.77), (0.50, 0.19, 1.29))
    return s


def hoodie_rest_field():
    """The hoodie's field without booleans (for AO and for laying the drawstrings on the chest)."""
    return hoodie_shape().eval


# --------------------------------------------------------------------------- hands
def _fk_chain(base, dirn, lens, curl_axis, curls):
    """Joint positions of a finger chain: each segment rotated by curls[i] about curl_axis relative to the last."""
    pts = [np.asarray(base, float)]
    d = np.asarray(dirn, float) / np.linalg.norm(dirn)
    for L, c in zip(lens, curls):
        d = rot(curl_axis, np.radians(c)) @ d
        pts.append(pts[-1] + d * L)
    return pts


def hand_local():
    """The left hand's joints in its own frame (x fingers, y pinky side, z back of the hand). Returns dict of
    bone -> (head, tail, z-axis hint pointing out of the palm) plus the primitive list."""
    bones, prims = {}, []
    palm_out = np.array([0, 0, -1.0])                                # palm faces -z
    for name, F in FINGERS.items():
        a = np.radians(F['spread'])
        dirn = np.array([np.cos(a), np.sin(a), 0.0])
        axis = np.cross(dirn, palm_out)                              # rotate toward the palm: about +axis
        axis = -axis
        pts = _fk_chain(F['base'], dirn, F['lens'], axis, [FINGER_REST_CURL] * 3)
        for i in range(3):
            bn = f'{name}_0{i + 1}'
            bones[bn] = (pts[i], pts[i + 1], palm_out)
            prims.append((round_cone(pts[i], pts[i + 1], F['r'][i], F['r'][i + 1]), bn, 0.006 if i == 0 else 0.003))
        # knuckle pad
    T = THUMB
    d0 = rot([0, 0, 1], np.radians(T['yaw'])) @ np.array([1.0, 0, 0])
    d0 = rot(np.cross(d0, [0, 0, 1]), np.radians(-T['pitch'])) @ d0
    d0 = d0 / np.linalg.norm(d0)
    th_palm = np.cross(d0, [0, 1.0, 0])                             # the thumb's pad faces the fingers
    th_palm = -th_palm / np.linalg.norm(th_palm)
    axis = np.cross(d0, th_palm)
    pts = _fk_chain(T['base'], d0, T['lens'], -axis, [0.0, T['curl'][0], T['curl'][1]])
    for i in range(3):
        bn = f'thumb_0{i + 1}'
        bones[bn] = (pts[i], pts[i + 1], th_palm)
        prims.append((round_cone(pts[i], pts[i + 1], T['r'][i], T['r'][i + 1]), bn, 0.010 if i == 0 else 0.003))
    bones['hand'] = (np.zeros(3), np.array([PALM_LEN, 0, 0.0]), palm_out)
    # palm, thenar and hypothenar pads, wrist
    prims += [
        (ellipsoid((0.042, 0.000, 0.000), (0.042, 0.037, 0.0155)), 'hand', 0.0),
        (ellipsoid((0.030, -0.019, -0.009), (0.031, 0.019, 0.0150), R=frame(d0, [0, 0, 1])), 'thumb_01', 0.008),
        (ellipsoid((0.040, 0.022, -0.004), (0.031, 0.015, 0.0130)), 'hand', 0.008),
        (ellipsoid((-0.004, 0.000, 0.000), (0.032, 0.0262, 0.0182)), 'hand', 0.012),
        (round_cone((-0.075, 0, 0.0), (-0.020, 0, 0.0), 0.0205, 0.0225), 'forearm', 0.012),
    ]
    return bones, prims


def hand_world(sd):
    """(bones in world {name.side: (head, tail, zhint)}, Shape) for one hand in the rest pose."""
    bones_l, prims = hand_local()
    F = HAND_FRAME_L
    o = J['wrist_L']

    hs = HAND_SCALE

    def w(p):
        return side_pt(o + F @ (np.asarray(p, float) * hs), sd)

    def wd(dv):
        return side_pt(F @ np.asarray(dv, float), sd)
    bones = {f'{k}.{sd}': (w(h), w(t), wd(z)) for k, (h, t, z) in bones_l.items()}
    s = Shape('hand_' + sd, voxel=0.0009)
    for f, bn, k in prims:
        if sd == 'L':
            fw = (lambda P, f=f: f(((P - o) @ F) / hs) * hs)
        else:
            fw = (lambda P, f=f: f((((P * MX) - o) @ F) / hs) * hs)
        s.add(fw, f'{bn}.{sd}', k=k, tau=0.006 if bn not in ('hand', 'forearm') else 0.012)
    # bounds: the bones plus the finger radius and a margin
    pts = np.array([p for h, t, _ in bones.values() for p in (h, t)] + [w([-0.075, 0, 0])])
    s.set_bounds(pts.min(0) - 0.028, pts.max(0) + 0.028)
    return bones, s


# --------------------------------------------------------------------------- joggers and sneakers
def pants_shape():
    s = Shape('pants', voxel=0.0028)
    s.add(ellipsoid((0, 0.012, 0.815), (0.110, 0.086, 0.088)), 'hips', tau=0.03)
    for sd in 'LR':
        hp, kn, an = joint('hip', sd), joint('knee', sd), joint('ankle', sd)
        s.add(round_cone(hp, kn, 0.064, 0.050), 'thigh.' + sd, k=0.035, tau=0.02)
        s.add(round_cone(kn, an + [0, 0, 0.03], 0.050, 0.042), 'shin.' + sd, k=0.015, tau=0.018)
        s.add(ellipsoid(an + [0, 0, 0.045], (0.045, 0.047, 0.028)), 'shin.' + sd, k=0.012, tau=0.018)  # bunched cuff
        s.sub(_bounded(lambda P: P[:, 2] - 0.088, an, 0.09), k=0.004)
    s.inter(plane((0, 0, 1), (0, 0, 0.88)), k=0.01)
    s.set_bounds((-0.20, -0.10, 0.06), (0.20, 0.14, 0.92))
    return s


def shoe_shape(sd):
    x = J['ankle_L'][0] * (1 if sd == 'L' else -1)
    s = Shape('shoe_' + sd, voxel=0.0016)
    s.add(ellipsoid((x, -0.036, 0.050), (0.047, 0.112, 0.048)), 'foot.' + sd)
    s.add(ellipsoid((x, -0.098, 0.036), (0.044, 0.050, 0.032)), 'toe.' + sd, k=0.03)
    s.add(round_box((x, -0.032, 0.013), (0.052, 0.124, 0.013), 0.011), 'foot.' + sd, k=0.006)
    s.add(cyl_y((x, 0.025, 0.09), 0.040, 0.04), 'foot.' + sd, k=0.02)              # collar round the ankle
    s.inter(plane((0, 0, -1), (0, 0, 0.0)))
    s.set_bounds((x - 0.07, -0.18, -0.01), (x + 0.07, 0.10, 0.15))
    return s


# --------------------------------------------------------------------------- headphones (rigid on the head)
CUP_C = np.array([0.146, 0.012, 1.372])       # x is moved onto the hair's side (headphones() finds it)
CUP_GAP = 0.020                                # cup centre to the hair surface
BAND_Y = -0.022


def headphones(hair_field):
    """(dict of name -> (v, f)) band, yokes, shells, cushions and pink caps, hugging the hair."""
    # band centre line: march out from the head centre until outside the hair, plus clearance
    c0 = np.array([0.0, BAND_Y, 1.395])
    pts = []
    for th in np.radians(np.linspace(-72, 72, 61)):
        d = np.array([np.sin(th), 0.0, np.cos(th)])
        rr = np.linspace(0.05, 0.30, 600)
        P = c0 + rr[:, None] * d
        hd = hair_field(P)
        i = np.argmax(hd > 0)
        pts.append(c0 + d * (rr[i] + 0.0095))
    pts = np.array(pts)
    # yokes: from the band's ends straight down into the cups
    out = {}
    end_r, end_l = pts[0], pts[-1]
    band_v, band_f = M.sweep(pts, M.rounded_rect(0.0175, 0.030, 0.0075), up=(0, 1, 0))
    out['band'] = (band_v, band_f)
    xs = np.linspace(0.05, 0.25, 801)
    side = hair_field(np.stack([xs, np.full_like(xs, CUP_C[1]), np.full_like(xs, CUP_C[2])], 1))
    cup = np.array([xs[np.argmax(side > 0)] + CUP_GAP, CUP_C[1], CUP_C[2]])
    for sd, e in (('L', end_l), ('R', end_r)):
        c = side_pt(cup, sd)
        sx = 1 if sd == 'L' else -1
        top = c + [0.012 * sx, 0, 0.044]
        yk = np.array([e, e * 0.4 + top * 0.6 + [0.004 * sx, 0, 0.004], top])
        out['yoke_' + sd] = M.sweep(np.array([yk[0], yk[1], yk[2]]), M.rounded_rect(0.013, 0.022, 0.006), up=(0, 1, 0))
        ax = np.array([sx, 0, 0.0])
        # shell: a rounded puck from the cushion out to the cap rim
        prof = [(0.0, 0.010), (0.030, 0.010), (0.045, 0.012), (0.051, 0.018), (0.052, 0.026), (0.049, 0.033),
                (0.040, 0.037), (0.030, 0.037)]
        sv, sf = M.lathe(prof, c - ax * 0.012, ax, k=56)
        out['shell_' + sd] = (sv, sf)
        cprof = [(0.0, 0.036), (0.020, 0.0368), (0.0285, 0.0372), (0.031, 0.034), (0.0300, 0.0300)]
        cv, cf = M.lathe(cprof[::-1], c - ax * 0.012, ax, k=56)
        out['cap_' + sd] = (cv, cf)
        kprof = [(0.020, 0.012), (0.044, 0.012), (0.048, 0.006), (0.046, -0.004), (0.040, -0.008), (0.028, -0.008),
                 (0.022, -0.004), (0.020, 0.004)]
        kv, kf = M.lathe(kprof, c - ax * 0.012, ax, k=56)
        out['cushion_' + sd] = (kv, kf)
    return out


# --------------------------------------------------------------------------- hoodie trims
def rib_ring(center, axis, rx, ry, length, ribs=56, depth=0.0011, ref=(0, 0, 1), k=8):
    """A ribbed elliptical band (cuff, waistband) around an axis."""
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    e1 = np.asarray(ref, float) - axis * (np.asarray(ref, float) @ axis)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(axis, e1)
    nu = ribs * 4
    a = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    hs = np.linspace(-0.5, 0.5, k) * length
    rows = []
    for i, h in enumerate(hs):
        bulge = 1.0 + 0.10 * (1 - (2 * h / length) ** 2)          # rounded band
        rib = 1.0 + depth * np.cos(a * ribs) / max(rx, ry)
        rr = rib * bulge
        rows.append(center + axis * h + (np.cos(a) * rx * rr)[:, None] * e1 + (np.sin(a) * ry * rr)[:, None] * e2)
    v = np.vstack(rows)
    f = M._grid_faces(nu, k, wrap_u=True, wrap_v=False)
    return v, f


def cuffs_and_band():
    out = {}
    for sd in 'LR':
        el, wr = joint('elbow', sd), joint('wrist', sd)
        fd = (wr - el) / np.linalg.norm(wr - el)
        c = wr - fd * (CUFF_LEN / 2 + 0.002)
        ref = side_pt(HAND_FRAME_L[:, 2], sd)
        out['cuff_' + sd] = rib_ring(c, fd, 0.0335, 0.0290, CUFF_LEN, ribs=30, ref=ref)
    out['waistband'] = rib_ring(np.array([0, 0.008, 0.792]), (0, 0, 1), 0.121, 0.095, 0.036, ribs=96,
                                ref=(1, 0, 0))
    return out


def drawstrings(field):
    """Two cords from the hood's front down the chest, resting on the hoodie surface, with aglets and grommets."""
    out = {}
    for sd in 'LR':
        sx = 1 if sd == 'L' else -1
        pts = []
        for i, z in enumerate(np.linspace(1.176, 1.030, 22)):
            x = sx * (0.036 + 0.006 * (1.176 - z) / 0.146)
            ys = np.linspace(-0.25, 0.05, 900)
            P = np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1)
            d = field(P)
            j = np.argmax(d < 0.0)
            pts.append([x, ys[j] - 0.0042, z])
        pts = np.array(pts)
        out['string_' + sd] = M.sweep(pts, M.circle(0.0032, 12), up=(0, -1, 0))
        t = pts[-1] - pts[-2]
        t /= np.linalg.norm(t)
        a0 = pts[-1]
        out['aglet_' + sd] = M.sweep(np.array([a0, a0 + t * 0.016]), M.circle(0.0036, 12), up=(0, -1, 0))
        g = pts[0]
        gv, gf = M.lathe([(0.0034, -0.002), (0.0062, -0.002), (0.0068, 0.0005), (0.0060, 0.002), (0.0034, 0.002)],
                         g + [0, 0.0015, 0.0], (0, -1, 0.35), k=24)
        out['grommet_' + sd] = (gv, gf)
    return out


def patch(sd='R'):
    """The blue marble on her right sleeve (her lofi art has a blue badge there): a glossy half marble."""
    sh, el = joint('arm', sd), joint('elbow', sd)
    c = sh + (el - sh) * 0.40
    out_dir = np.array([np.sin(np.radians(50)) * (1 if sd == 'L' else -1), -0.35, np.cos(np.radians(50))])
    out_dir /= np.linalg.norm(out_dir)
    f = hoodie_shape().eval
    rr = np.linspace(0, 0.12, 400)
    d = f(c + rr[:, None] * out_dir)
    i = np.argmax(d > 0)
    p = c + out_dir * (rr[i] - 0.004)
    prof = [(0.0, 0.0115), (0.0065, 0.0104), (0.0115, 0.0066), (0.0140, 0.0016), (0.0142, -0.002), (0.0, -0.002)]
    v, fc = M.lathe(prof[::-1], p, out_dir, k=32)
    return v, fc, p, out_dir

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


