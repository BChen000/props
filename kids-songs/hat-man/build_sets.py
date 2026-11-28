"""The sets: the conspiracy room (../conspiracy-kit) and a bedroom at night: a bed with a sleeper under the blanket, a
nightstand with a 3:33 clock, a window with curtains on the left wall, a wardrobe, a door left ajar onto a dark hallway.
Run build_all.py to build these and the man into build/assets.npz."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from meshkit import M, join, rotx, roty, rotz, box, plane, loft, ring, cyl, uvsphere, jitter, add
import kit_build as K
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')
WALL = (0.085, 0.092, 0.115)


def grid_surface(xs, ys, zf):
    """A height-field surface z = zf(x, y) over the grid xs x ys, facing up."""
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    Z = zf(X, Y)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    ny = len(ys)
    f = []
    for i in range(len(xs) - 1):
        for j in range(ny - 1):
            a = i * ny + j
            f.append((a, a + ny, a + ny + 1, a + 1))
    return M(v, f)


def bedroom():
    o = L.BEDROOM
    r = np.random.default_rng(7)
    for x in np.arange(-2.0, 2.0, 0.18):
        c = np.array([0.075, 0.050, 0.032]) * (0.8 + 0.4 * r.random())
        add('b_floor', box(0.175, 4.4, 0.03, (x + 0.09, 0, -0.015)).moved(o), c)
    add('b_ceiling', box(4.2, 4.6, 0.05, (0, 0, 2.62)).moved(o), (0.05, 0.05, 0.06))
    W_ = L.WINDOW
    wx0, wx1 = W_['x'] - W_['w'] / 2, W_['x'] + W_['w'] / 2
    add('b_wall', box(0.1, 4.4, 2.6, (-2.05, 0, 1.3)).moved(o), WALL)
    fw = [box(wx0 + 2.1, 0.1, 2.6, ((-2.1 + wx0) / 2, -2.25, 1.3)), box(2.1 - wx1, 0.1, 2.6, ((wx1 + 2.1) / 2, -2.25, 1.3)),
          box(W_['w'], 0.1, W_['z0'], (W_['x'], -2.25, W_['z0'] / 2)), box(W_['w'], 0.1, 2.6 - W_['z1'], (W_['x'], -2.25, (W_['z1'] + 2.6) / 2))]
    add('b_wall', join(*fw).moved(o), WALL)
    dy0, dy1 = -0.25, 0.65
    rw = [box(0.1, dy0 + 2.2, 2.6, (2.05, (-2.2 + dy0) / 2, 1.3)), box(0.1, 2.2 - dy1, 2.6, (2.05, (dy1 + 2.2) / 2, 1.3)),
          box(0.1, dy1 - dy0, 0.55, (2.05, (dy0 + dy1) / 2, 2.325))]
    add('b_wall', join(*rw).moved(o), WALL)
    add('b_wall', box(4.2, 0.1, 2.6, (0, 2.25, 1.3)).moved(o), WALL)
    trim = [box(0.03, 4.4, 0.1, (sx * 1.985, 0, 0.05)) for sx in (-1, 1)] + [box(4.0, 0.03, 0.1, (0, sy * 2.185, 0.05)) for sy in (-1, 1)]
    add('b_trim', join(*trim).moved(o), (0.16, 0.16, 0.17))
    # hallway beyond the door, and the door left ajar
    add('b_hall', join(box(2.0, 0.1, 2.6, (3.05, dy0 - 0.6, 1.3)), box(2.0, 0.1, 2.6, (3.05, dy1 + 0.6, 1.3)), box(0.1, 3.0, 2.6, (4.05, 0.2, 1.3)),
                       box(2.0, 3.0, 0.04, (3.05, 0.2, 0.0)), box(2.0, 3.0, 0.04, (3.05, 0.2, 2.6))).moved(o), (0.05, 0.045, 0.04))
    door = box(0.04, dy1 - dy0 - 0.04, 2.0, (0, (dy1 - dy0) / 2, 1.0)).rotated(rotz(math.radians(-58))).moved((2.02, dy0, 0))
    add('b_door', door.moved(o), (0.14, 0.12, 0.10))
    frame = [box(0.12, 0.06, 2.1, (2.0, dy0 - 0.03, 1.05)), box(0.12, 0.06, 2.1, (2.0, dy1 + 0.03, 1.05)), box(0.12, dy1 - dy0 + 0.12, 0.06, (2.0, (dy0 + dy1) / 2, 2.08))]
    add('b_trim', join(*frame).moved(o), (0.16, 0.16, 0.17))
    # window frame and mullions, the night outside, curtains
    zc = (W_['z0'] + W_['z1']) / 2
    wf = [box(W_['w'] + 0.1, 0.12, 0.06, (W_['x'], -2.2, W_['z0'] - 0.03)), box(W_['w'] + 0.1, 0.12, 0.06, (W_['x'], -2.2, W_['z1'] + 0.03)),
          box(0.06, 0.12, W_['z1'] - W_['z0'], (wx0 - 0.03, -2.2, zc)), box(0.06, 0.12, W_['z1'] - W_['z0'], (wx1 + 0.03, -2.2, zc)),
          box(0.04, 0.05, W_['z1'] - W_['z0'], (W_['x'], -2.2, zc)), box(W_['w'], 0.05, 0.04, (W_['x'], -2.2, zc)),
          box(W_['w'] + 0.2, 0.22, 0.04, (W_['x'], -2.12, W_['z0'] - 0.05))]
    add('b_winframe', join(*wf).moved(o), (0.55, 0.56, 0.58))
    add('b_outside', plane(9.0, 6.0, (0, 0, 0)).rotated(rotz(math.pi)).moved((W_['x'], -7.0, 1.9)).moved(o), (1, 1, 1))
    for side in (-1, 1):
        xs_ = np.linspace(0, 0.45, 10)
        zs = np.array([W_['z0'] - 0.45, W_['z1'] + 0.25])
        xc = W_['x'] + side * (W_['w'] / 2 + 0.06)
        v, f = [], []
        for i, xx in enumerate(xs_):
            for zz in zs:
                v.append((xc + side * (xx - 0.14), -2.10 + 0.05 * math.sin(i * 1.9), zz))
        for i in range(len(xs_) - 1):
            f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        add('b_curtain', M(np.array(v), f).moved(o), (0.20, 0.06, 0.07))
    add('b_curtain', box(W_['w'] + 1.1, 0.03, 0.03, (W_['x'], -2.10, W_['z1'] + 0.28)).moved(o), (0.1, 0.1, 0.1))
    # bed
    B = L.BED
    x0, x1 = B['x'] - B['w'] / 2, B['x'] + B['w'] / 2
    yb0, yb1 = B['y0'], B['y0'] + B['l']
    t = B['top']
    legs = [box(0.07, 0.07, 0.25, (x, y, 0.125)) for x in (x0 + 0.05, x1 - 0.05) for y in (yb0 + 0.08, yb1 - 0.05)]
    add('b_bedframe', join(box(B['w'] + 0.06, B['l'], 0.16, (B['x'], (yb0 + yb1) / 2, 0.30)), *legs,
                           box(B['w'] + 0.1, 0.07, 1.10, (B['x'], yb0 - 0.02, 0.55)), box(B['w'] + 0.1, 0.06, 0.62, (B['x'], yb1, 0.31))).moved(o),
        (0.13, 0.08, 0.05))
    add('b_mattress', box(B['w'] - 0.02, B['l'] - 0.06, 0.18, (B['x'], (yb0 + yb1) / 2, t - 0.09)).moved(o), (0.55, 0.55, 0.56))
    add('b_pillow', jitter(box(0.62, 0.36, 0.14, (B['x'], yb0 + 0.30, t + 0.07)), 0.012, 3).moved(o), (0.62, 0.63, 0.66))
    hx, hy, hz = L.HEAD_ON_PILLOW
    add('b_head', jitter(uvsphere(10, 8, 0.105).scaled((0.92, 1.12, 0.95)), 0.004, 4).moved((hx, hy, hz)).moved(o), (0.40, 0.40, 0.41))
    add('b_hair', jitter(uvsphere(10, 6, 0.112).scaled((0.95, 1.1, 0.75)), 0.004, 5).moved((hx, hy - 0.035, hz + 0.02)).moved(o), (0.05, 0.04, 0.035))
    bx = B['x'] + 0.02

    def bump(X, Y):
        z = np.full(X.shape, t + 0.035)
        inside = (X > x0 + 0.02) & (X < x1 - 0.02)
        u = np.clip((Y - (yb0 + 0.42)) / (yb1 - yb0 - 0.5), 0, 1)
        body = 0.15 * np.exp(-((X - bx) / 0.24) ** 2) * np.where(u < 0.5, 1.0, 1.0 - 0.45 * (u - 0.5) / 0.5)
        z = z + np.where(inside, body, 0.0)
        z = np.where(X < x0 + 0.02, t + 0.035 - (x0 + 0.02 - X) * 3.0, z)
        z = np.where(X > x1 - 0.02, t + 0.035 - (X - x1 + 0.02) * 3.0, z)
        return z + 0.008 * np.sin(X * 23 + Y * 7)
    xs = np.linspace(x0 - 0.08, x1 + 0.08, 22)
    ys = np.linspace(yb0 + 0.42, yb1 + 0.02, 22)
    add('b_blanket', grid_surface(xs, ys, bump).moved(o), (0.13, 0.17, 0.30))
    add('b_blanket', box(B['w'] + 0.12, 0.14, 0.03, (B['x'], yb0 + 0.48, t + 0.10)).moved(o), (0.60, 0.60, 0.62))
    # nightstand, clock, lamp (off)
    nx, ny = 0.62, -1.95
    add('b_stand', join(box(0.46, 0.42, 0.56, (nx, ny, 0.28)), box(0.4, 0.02, 0.16, (nx, ny + 0.215, 0.38))).moved(o), (0.12, 0.075, 0.045))
    add('b_stand', box(0.05, 0.02, 0.02, (nx, ny + 0.23, 0.38)).moved(o), (0.4, 0.35, 0.25))
    ck = rotz(math.radians(-30))
    add('b_clock', box(0.17, 0.08, 0.085, (0, 0, 0.0425)).rotated(ck).moved((nx - 0.05, ny + 0.08, 0.56)).moved(o), (0.03, 0.03, 0.035))
    add('b_clockface', plane(0.15, 0.065, (0, 0, 0)).rotated(rotz(math.pi)).rotated(ck).moved((nx - 0.05, ny + 0.08, 0.56)
        + ck @ np.array([0, 0.0405, 0.044])).moved(o), (1, 1, 1))
    add('b_lamp', join(cyl(0.07, 0.07, 0.03, 10, 0.56), cyl(0.012, 0.012, 0.28, 6, 0.59),
                       loft([ring(12, 0.13, 0.13, 0.80), ring(12, 0.08, 0.08, 1.0)], True, True)).moved((nx + 0.12, ny - 0.06, 0)).moved(o), (0.30, 0.27, 0.22))
    # wardrobe
    add('b_wardrobe', join(box(1.1, 0.6, 2.05, (-1.25, 1.92, 1.025)), box(1.16, 0.64, 0.06, (-1.25, 1.92, 2.08))).moved(o), (0.10, 0.065, 0.04))
    add('b_wardtrim', join(box(0.01, 0.02, 1.8, (-1.25, 1.615, 1.05)), box(0.03, 0.03, 0.12, (-1.3, 1.61, 1.1)), box(0.03, 0.03, 0.12, (-1.2, 1.61, 1.1))).moved(o), (0.25, 0.22, 0.17))
    # rug and a framed picture
    add('b_rug', box(2.2, 1.5, 0.012, (-0.2, -0.3, 0.006)).moved(o), (0.18, 0.06, 0.05))
    add('b_frame', box(0.6, 0.03, 0.45, (0.6, 2.19, 1.6)).moved(o), (0.05, 0.04, 0.03))
    add('b_picture', plane(0.52, 0.37, (0, 0, 0)).rotated(rotz(math.pi)).moved((0.6, 2.17, 1.6)).moved(o), (0.10, 0.12, 0.15))


def build():
    K.room(L, TEX)
    K.fx()
    bedroom()
