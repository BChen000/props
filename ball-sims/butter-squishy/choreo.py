"""Choreography as two hands (hands.py). Keyframes give each hand a pose, a rotation and an anchor target:
'press' puts the index and middle fingertips' lowest points on the target, 'poke' their front points,
'pinch' the midpoint between thumb and fingertips. Between keyframes the wrist position, rotation and finger
angles blend with smoothstep. fingers(t) returns every hand capsule (both hands) as rows [a xyz, b xyz, r]:
the butter collides with all of them in both renders, with hands drawn (HANDS=1) or invisible (HANDS=0)."""
import math
import numpy as np
import settings as C
import hands as H

TOP = C.BH
HW = C.BW / 2
L, R = -1, 1


def kf(side, pose, yaw, pitch, roll, kind, target):
    bones, W, Rm = H.place(side, pose, yaw, pitch, roll, kind, target)
    return dict(pose=pose, yaw=yaw, pitch=pitch, roll=roll, W=W)


def press(side, x, depth, lift=0.0, y0=-0.004, yaw=20.0, pitch=22.0, roll=6.0, bend=1.0):
    return kf(side, H.pose_press(bend), yaw, pitch, roll, 'press', (x, y0, TOP - depth + lift))


def hover(side, x, lift=0.03, **kw):
    return press(side, x, 0.0, lift=lift, **kw)


def poke(side, x, depth, back=0.0, z=TOP * 0.62, yaw=16.0, pitch=30.0, roll=0.0):
    return kf(side, H.pose_poke(), yaw, pitch, roll, 'poke', (x, -HW + depth - back, z))


def pinch_gap(side, close, x, z, yaw, pitch, roll):
    bones, W, Rm = H.place(side, H.pose_pinch(close), yaw, pitch, roll, 'pinch', (x, 0.0, z))
    fy = min(min(b[1][1], b[2][1]) - b[4] for b in bones if b[0] in ('index2', 'middle2'))
    ty = max(max(b[1][1], b[2][1]) + b[4] for b in bones if b[0] == 'thumb2')
    return fy - ty


def pinch(side, x, squeeze, lift=0.0, z=TOP * 0.56, yaw=12.0, pitch=14.0, roll=0.0):
    goal = C.BW - 2 * squeeze
    lo, hi = -2.0, 3.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if pinch_gap(side, mid, x, z, yaw, pitch, roll) > goal:
            lo = mid
        else:
            hi = mid
    return kf(side, H.pose_pinch((lo + hi) / 2), yaw, pitch, roll, 'pinch', (x, 0.0, z + lift))


def away(side):
    return kf(side, H.pose_relax(), 30.0, 18.0, 4.0, 'none', (side * 0.20, -0.36, 0.20))


def keyframes():
    K = {L: [], R: []}

    def k(side, t, P):
        K[side].append((t, P))

    def press_at(s, x, t0, depth=0.0088, hold=0.12, down=0.40, up=0.22, lift_in=0.018, lift_out=0.016):
        k(s, t0 - 0.25, hover(s, x, lift_in))
        k(s, t0, press(s, x, 0.0))
        k(s, t0 + down, press(s, x, depth))
        k(s, t0 + down + hold, press(s, x, depth * 1.03))
        k(s, t0 + down + hold + up, hover(s, x, lift_out))

    def poke_at(s, x, t0, depth=0.0088, z=TOP * 0.62):
        k(s, t0 - 0.40, poke(s, x, 0.0, back=0.03, z=z))
        k(s, t0 - 0.12, poke(s, x, 0.0, back=0.008, z=z))
        k(s, t0, poke(s, x, 0.0, z=z))
        k(s, t0 + 0.40, poke(s, x, depth, z=z))
        k(s, t0 + 0.52, poke(s, x, depth * 1.04, z=z))
        k(s, t0 + 0.74, poke(s, x, 0.0, back=0.022, z=z))

    def retreat(s, t, x):
        k(s, t, kf(s, H.pose_relax(), 20.0, 14.0, 4.0, 'none', (x - s * 0.07, -0.25, 0.125)))

    for s in (L, R):
        k(s, 0.0, away(s))
    # 1: both hands press the top near the middle, slowly
    for s in (L, R):
        k(s, 0.45, hover(s, s * 0.026))
        k(s, 0.95, press(s, s * 0.026, 0.0))
        k(s, 2.05, press(s, s * 0.026, 0.0062))
        k(s, 2.35, press(s, s * 0.026, 0.0066))
        k(s, 2.85, hover(s, s * 0.030, 0.022))
    # 2: the ends, one hand after the other
    press_at(L, -0.058, 3.60, depth=0.0100, down=0.80, hold=0.25, up=0.45)
    press_at(R, 0.058, 4.20, depth=0.0100, down=0.80, hold=0.25, up=0.45)
    # 3: pokes into the front face
    retreat(L, 5.25, -0.05); retreat(R, 5.85, 0.05)
    poke_at(L, -0.040, 6.35)
    poke_at(R, 0.030, 6.95)
    poke_at(L, -0.008, 7.55)
    poke_at(R, 0.062, 8.15)
    retreat(L, 8.55, -0.03); retreat(R, 9.15, 0.05)
    # 4a: rhythmic presses along the top
    press_at(L, -0.066, 9.55)
    press_at(R, 0.042, 10.05)
    press_at(L, -0.016, 10.55)
    press_at(R, 0.068, 11.05)
    retreat(L, 11.35, -0.04); retreat(R, 11.85, 0.06)
    # 4b: more pokes
    poke_at(L, -0.060, 12.05, z=TOP * 0.55)
    poke_at(R, 0.012, 12.55, z=TOP * 0.55)
    poke_at(L, -0.028, 13.05, z=TOP * 0.68)
    poke_at(R, 0.046, 13.55, z=TOP * 0.68)
    retreat(L, 13.65, -0.05); retreat(R, 14.10, 0.05)
    # 5: the big squish
    for s in (L, R):
        k(s, 14.30 if s == L else 14.55, hover(s, s * 0.034, 0.035))
        k(s, 14.95, press(s, s * 0.034, 0.0))
        k(s, 17.05, press(s, s * 0.034, 0.0205))
        k(s, 17.55, press(s, s * 0.034, 0.0215))
        k(s, 18.15, hover(s, s * 0.040, 0.03))
        k(s, 19.30, away(s))
        k(s, C.DURATION + 1, away(s))
    for s in K:
        K[s].sort(key=lambda a: a[0])
    return K


KF = keyframes()


def ease(a):
    return a * a * (3 - 2 * a)


def hand_state(side, t):
    ks = KF[side]
    if t <= ks[0][0]:
        P = ks[0][1]
        return P['pose'], P['yaw'], P['pitch'], P['roll'], P['W']
    for (t0, P0), (t1, P1) in zip(ks[:-1], ks[1:]):
        if t0 <= t <= t1:
            a = ease((t - t0) / max(t1 - t0, 1e-6))
            pose = H.blend_pose(P0['pose'], P1['pose'], a)
            return (pose, P0['yaw'] * (1 - a) + P1['yaw'] * a, P0['pitch'] * (1 - a) + P1['pitch'] * a,
                    P0['roll'] * (1 - a) + P1['roll'] * a, P0['W'] * (1 - a) + P1['W'] * a)
    P = ks[-1][1]
    return P['pose'], P['yaw'], P['pitch'], P['roll'], P['W']


def hand_bones(side, t):
    pose, yaw, pitch, roll, W = hand_state(side, t)
    Rm = H.hand_rot(side, yaw, pitch, roll)
    return H.to_world(H.fk(pose), side, Rm, W), pose, Rm, W


def fingers(t):
    caps = []
    for s in (L, R):
        bones = hand_bones(s, t)[0]
        caps.append(H.capsules(bones))
    return np.concatenate(caps)


def all_frames(n=C.N_FRAMES):
    return np.stack([fingers(f / C.FPS) for f in range(n + 1)])
