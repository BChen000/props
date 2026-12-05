"""Handless choreography v2 (CHOREO=squeeze, the default): broad invisible thumb and palm pads that squeeze the
stick slowly and deeply, the way the reference clips squash a butter squishy, instead of fingertip pokes.
Each action's pads come in along their push direction, press, hold, and back out; idle pads are parked far away.
fingers(t) -> (K, 7) capsules [a xyz, b xyz, r], the same interface as choreo.py."""
import numpy as np
import settings as C

TOP = C.BH
HW = C.BW / 2


def ease(a):
    a = min(1.0, max(0.0, a))
    return a * a * (3 - 2 * a)


def top_thumb(x, r=0.0115, L=0.030):
    a = np.array([x, -L / 2, TOP + r]); b = np.array([x + 0.004, L / 2, TOP + r])
    return a, b, r, np.array([0, 0, 1.0])


def top_palm(x, r=0.019, L=0.050):
    a = np.array([x - L / 2, -0.002, TOP + r]); b = np.array([x + L / 2, 0.002, TOP + r])
    return a, b, r, np.array([0, 0, 1.0])


def side_pad(x, side, r=0.0110, z0=0.010, z1=0.036):
    y = side * (HW + r)
    a = np.array([x, y, z0]); b = np.array([x + 0.003, y - side * 0.004, z1])
    return a, b, r, np.array([0, side, 0.0])


ACTIONS = []


def act(pads, depths, t_in, t_contact, t_full, t_hold, t_out):
    for (a, b, r, n), d in zip(pads, depths):
        ACTIONS.append(dict(a=a, b=b, r=r, n=n, d=d, t=(t_in, t_contact, t_full, t_hold, t_out)))


act([top_thumb(-0.017), top_thumb(0.017)], [0.021, 0.021], 0.9, 1.4, 3.3, 3.7, 4.4)
act([side_pad(-0.024, -1), side_pad(0.024, -1), side_pad(-0.024, 1), side_pad(0.024, 1)], [0.0145] * 4, 8.5, 9.0, 10.9, 11.3, 12.1)
act([top_palm(-0.046), side_pad(-0.050, -1), side_pad(-0.050, 1)], [0.022, 0.010, 0.010], 12.2, 12.7, 14.3, 14.7, 15.5)
act([top_palm(-0.034), top_palm(0.034), side_pad(-0.030, -1), side_pad(0.030, -1), side_pad(-0.030, 1), side_pad(0.030, 1)],
    [0.026, 0.026, 0.012, 0.012, 0.012, 0.012], 15.8, 16.3, 18.6, 19.0, 19.8)

GAP = 0.015
PARK = 0.25


def offset(A, t):
    """How far the pad sits outside its touching position along its push normal (negative = pressed in)."""
    t_in, t_c, t_f, t_h, t_o = A['t']
    d = A['d']
    if t < t_in - 0.5 or t > t_o + 0.5:
        return PARK
    if t < t_in:
        return PARK + (GAP - PARK) * ease((t - (t_in - 0.5)) / 0.5)
    if t < t_c:
        return GAP * (1 - ease((t - t_in) / (t_c - t_in)))
    if t < t_f:
        return -d * ease((t - t_c) / (t_f - t_c))
    if t < t_h:
        return -d * (1 + 0.03 * ease((t - t_f) / (t_h - t_f)))
    if t < t_o:
        return -1.03 * d + (GAP + 1.03 * d) * ease((t - t_h) / (t_o - t_h))
    return GAP + (PARK - GAP) * ease((t - t_o) / 0.5)


def fingers(t):
    out = np.zeros((len(ACTIONS), 7))
    for k, A in enumerate(ACTIONS):
        o = offset(A, t) * A['n']
        out[k, :3] = A['a'] + o
        out[k, 3:6] = A['b'] + o
        # a pad backing away is switched off, so it can't sweep loose plates across the board
        out[k, 6] = A['r'] if offset(A, t) <= GAP * 1.01 else -1.0
    return out


def all_frames(n=C.N_FRAMES):
    return np.stack([fingers(f / C.FPS) for f in range(n + 1)])


# pulling: invisible hands grip both ends and pull the stick apart (and lift a little), hold, then let go
GRIPS = [dict(side=-1, t=(4.5, 6.9, 7.6, 8.3), disp=(-0.016, 0.0, 0.010), zone=0.020),
         dict(side=1, t=(4.5, 6.9, 7.6, 8.3), disp=(0.016, 0.0, 0.010), zone=0.020)]


def grip_disp(G, t):
    """(active, displacement) of a grip at time t: eases out to disp, holds, eases back while still held."""
    t0, t1, t2, t3 = G['t']
    if t < t0 or t > t3:
        return False, np.zeros(3)
    if t < t1:
        a = ease((t - t0) / (t1 - t0))
    elif t < t2:
        a = 1.0
    else:
        a = 1.0 - 0.55 * ease((t - t2) / (t3 - t2))
    return True, np.asarray(G['disp']) * a
