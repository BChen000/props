"""Hand rig: a right-hand skeleton (the left hand is its mirror image) with forward kinematics, poses for
pressing, pinching and poking, and the capsules the butter collides with.
Hand-local frame: origin at the wrist joint, +X toward the fingers, +Y toward the thumb, +Z the back of the hand.
World: p = wrist + R (S p_local), S = diag(1, -1, 1) for the left hand."""
import math
import numpy as np

FINGERS = ('index', 'middle', 'ring', 'pinky')
MCP = {'index': (0.086, 0.025, 0.000), 'middle': (0.090, 0.005, 0.002), 'ring': (0.085, -0.014, 0.000),
       'pinky': (0.076, -0.031, -0.004)}
YAW = {'index': 7.0, 'middle': 0.0, 'ring': -6.0, 'pinky': -13.0}
LEN = {'index': (0.041, 0.025, 0.021), 'middle': (0.045, 0.029, 0.022), 'ring': (0.042, 0.027, 0.021),
       'pinky': (0.034, 0.020, 0.019)}
RAD = {'index': (0.0097, 0.0090, 0.0083, 0.0076), 'middle': (0.0100, 0.0093, 0.0086, 0.0079),
       'ring': (0.0094, 0.0087, 0.0080, 0.0073), 'pinky': (0.0084, 0.0078, 0.0071, 0.0065)}
TH_CMC = (0.020, 0.021, -0.013)
TH_DIR = (0.60, 0.72, -0.36)
TH_LEN = (0.044, 0.033, 0.027)
TH_RAD = (0.0128, 0.0116, 0.0104, 0.0096, 0.0087)
TH_ROLL = -65.0
PALM_R = 0.0125


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def thumb_frame():
    X = unit(TH_DIR)
    Z0 = np.array([0, 0, 1.0])
    Z = unit(Z0 - Z0.dot(X) * X)
    Y = np.cross(Z, X)
    F = np.stack([X, Y, Z], 1)
    return F @ rx(math.radians(TH_ROLL))


TH_F0 = thumb_frame()


def fk(pose):
    """pose: dict finger -> (abd, mcp, pip, dip) degrees; 'thumb' -> (cmc_a, cmc_b, mcp, ip).
    Returns bones: list of (name, start, end, r0, r1, frame 3x3) in hand-local coords, palm bone first."""
    bones = [('palm0', np.array([0.012, 0.014, 0.0]), np.array(MCP['index']) - np.array([0.012, 0, 0]), PALM_R, PALM_R, np.eye(3)),
             ('palm1', np.array([0.012, 0.0, 0.002]), np.array(MCP['middle']) - np.array([0.012, 0, 0]), PALM_R, PALM_R, np.eye(3)),
             ('palm2', np.array([0.012, -0.016, -0.002]), np.array(MCP['pinky']) - np.array([0.010, 0, 0]), PALM_R * 0.92, PALM_R * 0.92, np.eye(3))]
    for f in FINGERS:
        abd, a1, a2, a3 = pose[f]
        Fr = rz(math.radians(YAW[f] + abd))
        p = np.array(MCP[f], float)
        r = RAD[f]
        for k, (ang, L) in enumerate(zip((a1, a2, a3), LEN[f])):
            Fr = Fr @ ry(math.radians(ang))
            q = p + Fr[:, 0] * L
            bones.append((f"{f}{k}", p, q, r[k], r[k + 1], Fr.copy()))
            p = q
    a, b, m, ip = pose['thumb']
    Fr = TH_F0 @ rz(math.radians(a)) @ ry(math.radians(b))
    p = np.array(TH_CMC, float)
    for k, (ang, L) in enumerate(zip((0.0, m, ip), TH_LEN)):
        Fr = Fr @ ry(math.radians(ang))
        q = p + Fr[:, 0] * L
        bones.append((f"thumb{k}", p, q, TH_RAD[k + 1], TH_RAD[k + 2], Fr.copy()))
        p = q
    return bones


def hand_rot(side, yaw, pitch, roll):
    """World rotation of the hand frame. yaw: degrees the fingers point inward from straight ahead (+y);
    pitch: degrees the hand tilts down toward the fingers; roll: degrees about the finger axis (thumb side up)."""
    ps, ph = math.radians(yaw), math.radians(pitch)
    X = np.array([-side * math.sin(ps) * math.cos(ph), math.cos(ps) * math.cos(ph), -math.sin(ph)])
    up = np.array([0, 0, 1.0])
    Z = unit(up - up.dot(X) * X)
    Y = np.cross(Z, X)
    R = np.stack([X, Y, Z], 1)
    return R @ rx(math.radians(roll) * side)


def to_world(bones, side, R, W):
    S = np.diag([1.0, -1.0 if side < 0 else 1.0, 1.0])
    out = []
    for name, a, b, r0, r1, Fr in bones:
        out.append((name, W + R @ (S @ a), W + R @ (S @ b), r0, r1, R @ S @ Fr @ S))
    return out


# ---------------- poses ----------------
CURL = (0.0, 62.0, 88.0, 48.0)


def pose_press(bend=1.0):
    return {'index': (2.0, 22 * bend, 32 * bend, 14 * bend), 'middle': (-1.0, 24 * bend, 34 * bend, 15 * bend),
            'ring': (-2.0, 50, 74, 40), 'pinky': (-4.0, 56, 78, 42), 'thumb': (-24.7, -2.9, 39.4, 39.6)}


def pose_pinch(close=0.0):
    c = close
    return {'index': (2.0, 22 + 18 * c, 58 + 10 * c, 30 + 6 * c), 'middle': (-1.0, 24 + 18 * c, 60 + 10 * c, 31 + 6 * c),
            'ring': (-2.0, 48, 80, 44), 'pinky': (-4.0, 56, 84, 46), 'thumb': (34.0 + 10 * c, 30.0 + 10 * c, 16.0 + 6 * c, 16.0 + 8 * c)}


def pose_poke(bend=0.0):
    return {'index': (3.0, 8 + 6 * bend, 10 + 8 * bend, 6 + 4 * bend), 'middle': (-1.0, 10 + 6 * bend, 12 + 8 * bend, 7 + 4 * bend),
            'ring': (-2.0, 46, 66, 36), 'pinky': (-4.0, 50, 70, 38), 'thumb': (-21.3, -11.7, 50.0, 51.1)}


def pose_relax():
    return {'index': (3.0, 18, 22, 12), 'middle': (0.0, 20, 26, 14), 'ring': (-2.0, 24, 30, 16),
            'pinky': (-5.0, 26, 32, 18), 'thumb': (-26.9, -13.9, 41.6, 45.4)}


def blend_pose(P0, P1, a):
    return {k: tuple(np.array(P0[k]) * (1 - a) + np.array(P1[k]) * a) for k in P0}


def seg_low(a, b, r):
    """Lowest point of a capsule."""
    p = a if a[2] < b[2] else b
    return p - np.array([0, 0, r])


def tip_bone(bones, name):
    for bn in bones:
        if bn[0] == name:
            return bn
    raise KeyError(name)


def place(side, pose, yaw, pitch, roll, anchor_kind, target):
    """Rotate the hand, then translate it so its anchor lands on target. Returns world bones."""
    R = hand_rot(side, yaw, pitch, roll)
    bones = to_world(fk(pose), side, R, np.zeros(3))
    if anchor_kind == 'press':
        i = tip_bone(bones, 'index2'); m = tip_bone(bones, 'middle2')
        anc = (seg_low(i[1], i[2], i[4]) + seg_low(m[1], m[2], m[4])) / 2
    elif anchor_kind == 'poke':
        i = tip_bone(bones, 'index2'); m = tip_bone(bones, 'middle2')
        anc = (i[2] + unit(i[2] - i[1]) * i[4] + m[2] + unit(m[2] - m[1]) * m[4]) / 2
    elif anchor_kind == 'pinch':
        i = tip_bone(bones, 'index2'); m = tip_bone(bones, 'middle2'); t = tip_bone(bones, 'thumb2')
        anc = ((i[2] + m[2]) / 2 + t[2]) / 2
    else:
        anc = np.zeros(3)
    W = np.asarray(target, float) - anc
    return [(n, a + W, b + W, r0, r1, Fr) for (n, a, b, r0, r1, Fr) in bones], W, R


def capsules(bones, skip_palm=False):
    out = []
    for n, a, b, r0, r1, Fr in bones:
        if skip_palm and n.startswith('palm'):
            continue
        out.append(np.concatenate([a, b, [max(r0, r1)]]))
    return np.array(out)
