"""The sets of MKUltra: the conspiracy room (../conspiracy-kit), and
  a 1950s lab: checkered floor, tiled walls, a bench of bottles and flasks (one labelled LSD-25), a reel-to-reel recorder,
    a clock and a fluorescent light;
  a bar at night: counter, back shelves of bottles, stools, pendant lamps, three drinkers, a cocktail glass, a dropper and a drop;
  a New York hotel at night: a brick tower with lit and dark windows, one window open high up (its curtain is a dynamic mesh),
    neighbouring buildings, street lamps and a parked car;
  an alley: brick walls, a burn barrel, boxes of files labelled MKULTRA;
  an archive: two long rows of shelves full of boxes, ceiling lamps, one box pulled out on the floor.
Run build_all.py to build these and the man into build/assets.npz."""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
import math
import os
import numpy as np
from meshkit import M, join, rotx, roty, rotz, box, plane, cyl, uvsphere, tube, jitter, add
import kit_build as K
import sets as LS
import layout as L

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, 'build', 'tex')


def tinted(name, m, col, var=0.08, seed=0):
    tri, _ = m.tris()
    g = np.random.default_rng(seed)
    add(name, m, np.clip(np.asarray(col, float) * (1 + var * g.standard_normal((len(tri), 1))), 0, 1))


def bottle(r=0.07, h=0.26):
    return join(cyl(r, r, h * 0.72, 10, 0.0), cyl(r, r * 0.35, h * 0.12, 10, h * 0.72), cyl(r * 0.33, r * 0.3, h * 0.16, 8, h * 0.84))


def persons(specs, seed0=0):
    """specs: [(x, y, yaw_deg)] -> (mesh, per-triangle colours) of standing people."""
    ms, cs = [], []
    for k, (x, y, yaw) in enumerate(specs):
        m, c = LS.person(seed0 + k)
        ms.append(m.rotated(rotz(math.radians(yaw))).moved((x, y, 0.0)))
        cs.append(np.asarray(c, float))
    return join(*ms), np.vstack(cs)


# ------------------------------------------------------------------ the 1950s lab
def lab():
    o = L.LAB
    tiles, cols = [], []
    for i in range(8):
        for j in range(7):
            tiles.append(box(1.25, 1.25, 0.1, (-5.0 + 1.25 * i + 0.625, -4.5 + 1.25 * j + 0.625, -0.05)))
            cols += [(0.62, 0.60, 0.55) if (i + j) % 2 == 0 else (0.20, 0.22, 0.21)] * 12
    add('lab_floor', join(*tiles).moved(o), np.array(cols))
    add('lab_walls', join(box(10, 0.2, 3.2, (0, 3.6, 1.6)), box(0.2, 9, 3.2, (-5.0, -0.5, 1.6)), box(10, 9, 0.2, (0, -0.5, 3.3))).moved(o),
        (0.52, 0.62, 0.55))
    add('lab_bench', join(box(4.2, 0.8, 0.86, (0, 3.0, 0.43)), box(4.3, 0.95, 0.07, (0, 3.0, 0.895))).moved(o), (0.30, 0.27, 0.22))
    g = np.random.default_rng(4)
    amber, green, clear = [], [], []
    for k in range(14):
        x = -1.9 + k * 0.28 + g.uniform(-0.05, 0.05)
        if abs(x - 0.25) < 0.2:
            continue
        b = bottle(g.uniform(0.045, 0.07), g.uniform(0.18, 0.32)).moved((x, 3.15 + g.uniform(-0.15, 0.15), 0.93))
        [amber, green, clear][k % 3].append(b)
    flasks = [join(cyl(0.11, 0.025, 0.18, 10, 0.0), cyl(0.025, 0.025, 0.1, 8, 0.18)).moved((x, 2.85, 0.93))
              for x in (-1.2, -0.6, 0.9, 1.5)]
    add('lab_amber', join(*amber).moved(o), (0.32, 0.16, 0.05))
    add('lab_green', join(*green).moved(o), (0.10, 0.24, 0.12))
    add('lab_clear', join(*clear, *flasks).moved(o), (0.62, 0.72, 0.74))
    big = bottle(0.09, 0.34).moved((0.25, 2.92, 0.93))
    add('lab_lsd', big.moved(o), (0.55, 0.62, 0.66))
    add('lab_label', plane(0.13, 0.13, (0.25, 2.828, 1.08)).moved(o), (1, 1, 1))
    rec = join(box(0.5, 0.34, 0.14, (-1.0, 3.05, 1.0)), cyl(0.10, 0.10, 0.02, 14, 1.07).moved((-1.12, 3.05, 0)),
               cyl(0.10, 0.10, 0.02, 14, 1.07).moved((-0.88, 3.05, 0)))
    add('lab_rec', rec.moved(o), (0.20, 0.20, 0.22))
    add('lab_lamp', box(1.4, 0.25, 0.06, (0.0, 2.2, 3.17)).moved(o), (1.0, 1.0, 0.95))
    add('lab_clock', plane(0.40, 0.40, (1.6, 3.49, 2.3)).moved(o), (1, 1, 1))
    add('lab_chair', join(box(0.45, 0.45, 0.05, (-2.5, 1.6, 0.48)), box(0.45, 0.05, 0.5, (-2.5, 1.85, 0.75)),
                          *[box(0.04, 0.04, 0.48, (-2.5 + sx * 0.2, 1.6 + sy * 0.2, 0.24)) for sx in (-1, 1) for sy in (-1, 1)]).moved(o), (0.25, 0.25, 0.27))


# ------------------------------------------------------------------ the bar
GLASS = L.GLASS


def bar():
    o = L.BAR
    add('bar_floor', box(12, 10, 0.1, (0, 0, -0.05)).moved(o), (0.16, 0.10, 0.06))
    add('bar_walls', join(box(12, 0.2, 3.4, (0, 3.6, 1.7)), box(0.2, 10, 3.4, (-5.5, 0, 1.7)), box(12, 10, 0.2, (0, 0, 3.5))).moved(o), (0.24, 0.07, 0.06))
    add('bar_counter', box(6.0, 0.7, 1.05, (0, 1.25, 0.525)).moved(o), (0.30, 0.16, 0.08))
    add('bar_top', box(6.2, 0.85, 0.06, (0, 1.22, 1.08)).moved(o), (0.10, 0.06, 0.04))
    add('bar_shelf', join(box(5.6, 0.3, 0.04, (0, 3.35, 1.5)), box(5.6, 0.3, 0.04, (0, 3.35, 2.1))).moved(o), (0.20, 0.12, 0.06))
    add('bar_glow', box(5.6, 0.04, 1.4, (0, 3.49, 1.8)).moved(o), (1.0, 0.7, 0.35))
    g = np.random.default_rng(7)
    bs = [[], [], []]
    for z in (1.52, 2.12):
        for k in range(18):
            x = -2.6 + k * 0.30 + g.uniform(-0.04, 0.04)
            bs[k % 3].append(bottle(g.uniform(0.04, 0.06), g.uniform(0.22, 0.34)).moved((x, 3.33, z)))
    for k, col in enumerate(((0.30, 0.14, 0.04), (0.08, 0.20, 0.10), (0.55, 0.55, 0.50))):
        add(f'bar_bottles{k}', join(*bs[k]).moved(o), col)
    add('bar_stools', join(*[join(cyl(0.2, 0.2, 0.06, 10, 0.72), cyl(0.04, 0.04, 0.72, 6, 0.0)).moved((x, 0.55, 0)) for x in (-2.2, -1.2, 1.4, 2.4)]).moved(o),
        (0.45, 0.10, 0.08))
    add('bar_lamps', join(*[cyl(0.18, 0.05, 0.22, 10, 2.55).moved((x, 1.25, 0)) for x in (-2.0, 0.0, 2.0)]).moved(o), (1.0, 0.8, 0.5))
    pm, pc = persons([(-2.2, 0.45, 180), (-1.2, 0.40, 170), (1.4, 0.45, 190)], 20)
    add('bar_people', pm.moved(o), pc)
    m, c = LS.person(31)
    add('bar_man', m.rotated(rotz(math.radians(195))).moved((-0.05, 0.40, 0)).moved(o), c)
    # the cocktail glass, the liquid, the dropper and the drop (the last three are drawn per frame from local origins)
    gl = join(cyl(0.035, 0.035, 0.006, 12, 0.0), cyl(0.004, 0.004, 0.09, 6, 0.006), cyl(0.006, 0.065, 0.075, 16, 0.096, caps=False))
    add('glass', gl.moved(GLASS).moved(o), (0.80, 0.86, 0.88))
    add('dropper', join(cyl(0.0015, 0.004, 0.012, 8, 0.0), cyl(0.004, 0.004, 0.07, 8, 0.012),
                        uvsphere(10, 7, 0.009).scaled((1.0, 1.0, 1.5)).moved((0, 0, 0.095))), (0.75, 0.80, 0.82))
    add('bulb', uvsphere(10, 7, 0.0095).scaled((1.0, 1.0, 1.5)).moved((0, 0, 0.097)), (0.45, 0.08, 0.06))
    add('drop', uvsphere(8, 6, 0.0035), (0.85, 0.92, 0.95))


# ------------------------------------------------------------------ the hotel
OPEN_WIN = L.OPEN_WIN


def hotel():
    o = L.HOTEL
    add('h_street', join(box(300, 24, 0.2, (0, -22, -0.1)), box(300, 6, 0.3, (0, -7, 0.15)), box(300, 6, 0.3, (0, -37, 0.15))).moved(o),
        (0.09, 0.09, 0.10))
    tinted('h_tower', box(36, 22, 64, (0, 12, 32)).moved(o), (0.30, 0.20, 0.16), 0.05, 1)
    g = np.random.default_rng(13)
    dark, lit = [], []
    for f in range(1, 18):
        z = 4.0 + 2.6 * f
        for c in range(10):
            x = -15.3 + 3.4 * c
            w = box(1.4, 0.3, 1.6, (x, 0.95, z))
            if abs(x - OPEN_WIN[0]) < 0.1 and abs(z - OPEN_WIN[2]) < 1.0:
                continue
            (lit if g.random() < 0.22 else dark).append(w)
    add('h_dark', join(*dark).moved(o), (0.05, 0.06, 0.08))
    add('h_lit', join(*lit).moved(o), (1.0, 0.8, 0.5))
    x, y, z = OPEN_WIN
    add('h_open', join(box(1.4, 0.4, 1.6, (x, 1.05, z)), box(1.6, 0.4, 0.12, (x, 0.85, z - 0.86))).moved(o), (0.02, 0.02, 0.02))
    nb = []
    for xc, w, hh, yc in ((-48, 22, 46, 14), (44, 18, 52, 14), (-80, 30, 70, 30), (82, 26, 38, 12)):
        nb.append(box(w, 20, hh, (xc, yc, hh / 2)))
    add('h_near', join(*nb).moved(o), (0.20, 0.19, 0.20))
    nl = []
    for xc, w, hh, yc in ((-48, 22, 46, 14), (44, 18, 52, 14)):
        for f in range(1, int(hh / 3.2)):
            for c in range(int(w / 3.4)):
                if g.random() < 0.18:
                    nl.append(box(1.2, 0.3, 1.4, (xc - w / 2 + 1.8 + 3.4 * c, yc - 10.05, 3.0 + 3.2 * f)))
    add('h_nlit', join(*nl).moved(o), (1.0, 0.82, 0.55))
    posts = [cyl(0.12, 0.1, 6.0, 6, 0.0).moved((x, -9.5, 0)) for x in (-30, -10, 10, 30)]
    add('h_posts', join(*posts).moved(o), (0.1, 0.1, 0.1))
    add('h_heads', join(*[box(0.6, 0.6, 0.3, (x, -9.5, 6.1)) for x in (-30, -10, 10, 30)]).moved(o), (1.0, 0.85, 0.55))
    car = LS.car()
    cm = car['body'].rotated(rotz(math.pi / 2)).moved((-6.0, -12.5, 0))
    add('h_car', cm.moved(o), (0.10, 0.12, 0.20))
    add('h_carglass', car['glass'].rotated(rotz(math.pi / 2)).moved((-6.0, -12.5, 0)).moved(o), (0.05, 0.06, 0.08))
    add('h_wheels', car['wheels'].rotated(rotz(math.pi / 2)).moved((-6.0, -12.5, 0)).moved(o), (0.03, 0.03, 0.03))
    K.add_glow_sky('h_sky', ((0.0, (0.16, 0.12, 0.14)), (0.15, (0.06, 0.06, 0.09)), (1.0, (0.01, 0.012, 0.03))), o, 1500,
                   (0.0, 1.0, 0.0), (0.35, 0.22, 0.18), 3.0)


# ------------------------------------------------------------------ the alley (1973)
def alley():
    o = L.ALLEY
    add('a_ground', box(14, 30, 0.2, (0, 0, -0.1)).moved(o), (0.07, 0.07, 0.08))
    tinted('a_walls', join(box(0.4, 30, 8, (-3.2, 0, 4)), box(0.4, 30, 8, (3.2, 0, 4)), box(7, 0.4, 8, (0, 8, 4))).moved(o), (0.30, 0.13, 0.08), 0.12, 2)
    add('a_door', box(1.1, 0.1, 2.1, (-1.0, 7.78, 1.05)).moved(o), (0.12, 0.14, 0.16))
    add('a_lamp', box(0.35, 0.3, 0.2, (-1.0, 7.65, 2.5)).moved(o), (1.0, 0.85, 0.6))
    add('a_barrel', join(cyl(0.32, 0.32, 0.92, 14, 0.0, caps=False), cyl(0.32, 0.32, 0.02, 14, 0.0),
                         *[tube(np.array([(0.325 * math.cos(a), 0.325 * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 15)]), 0.012, 4)
                           for z in (0.3, 0.62)]).moved((0.6, 2.0, 0)).moved(o), (0.24, 0.13, 0.07))
    add('a_flames', join(*[cyl(0.10 + 0.04 * (k % 2), 0.0, 0.5 + 0.12 * k, 6, 0.0).moved((0.6 + 0.12 * math.cos(k * 1.3), 2.0 + 0.12 * math.sin(k * 1.3), 0.86))
                           for k in range(5)]).moved(o), (1.0, 0.55, 0.15))
    bx = [box(0.5, 0.38, 0.32, (-0.6, 1.6, 0.16)), box(0.5, 0.38, 0.32, (-0.65, 1.62, 0.48)), box(0.5, 0.38, 0.32, (-0.2, 2.3, 0.16))]
    add('a_boxes', join(*bx).moved(o), (0.55, 0.42, 0.25))
    add('a_folders', join(*[box(0.02, 0.30, 0.24, (-0.75 + 0.04 * k, 1.6, 0.74)) for k in range(5)]).moved(o), (0.86, 0.80, 0.62))
    add('a_label', plane(0.40, 0.20, (-0.6, 1.40, 0.18)).moved(o), (1, 1, 1))
    add('paper', plane(0.12, 0.16), (0.92, 0.88, 0.75))


# ------------------------------------------------------------------ the archive (1977)
def archive():
    o = L.ARCHIVE
    add('r_floor', box(8, 32, 0.1, (0, 0, -0.05)).moved(o), (0.30, 0.30, 0.29))
    add('r_ceiling', box(8, 32, 0.1, (0, 0, 3.6)).moved(o), (0.18, 0.18, 0.18))
    up, planks, boxes, bcols = [], [], [], []
    g = np.random.default_rng(21)
    for sx in (-1, 1):
        x = sx * 1.45
        for y in np.arange(-14, 14.1, 1.4):
            up.append(box(0.06, 0.06, 3.1, (x + sx * 0.25, y, 1.55)))
            up.append(box(0.06, 0.06, 3.1, (x - sx * 0.25, y, 1.55)))
        for z in (0.25, 0.85, 1.45, 2.05, 2.65):
            planks.append(box(0.6, 28.2, 0.04, (x, 0, z)))
            y = -14.0
            while y < 14.0:
                w = g.uniform(0.32, 0.45)
                if g.random() > 0.08:
                    boxes.append(box(0.42, w - 0.03, g.uniform(0.28, 0.36), (x, y + w / 2, z + 0.18)))
                    c = np.array((0.55, 0.42, 0.25)) * g.uniform(0.75, 1.1)
                    bcols += [tuple(c)] * 12
                y += w
    add('r_shelves', join(*up, *planks).moved(o), (0.32, 0.34, 0.36))
    add('r_boxes', join(*boxes).moved(o), np.array(bcols))
    add('r_lamps', join(*[box(0.25, 1.2, 0.06, (0, y, 3.52)) for y in np.arange(-12, 13, 4.0)]).moved(o), (1.0, 0.97, 0.9))
    add('r_box', join(box(0.45, 0.38, 0.30, (0.15, -3.0, 0.15))).moved(o), (0.58, 0.45, 0.27))
    add('r_papers', join(*[box(0.30, 0.22, 0.004, (0.15 + 0.02 * k, -3.0 + 0.01 * k, 0.31 + 0.004 * k)).rotated(rotz(0.05 * k), about=(0.15, -3.0, 0))
                           for k in range(6)]).moved(o), (0.90, 0.87, 0.78))
    add('r_label', plane(0.36, 0.18, (0.15, -3.195, 0.16)).moved(o), (1, 1, 1))


MUG_LOCAL = L.MUG_LOCAL


def coffee():
    """A white coffee mug (with a handle) on the right of the keyboard, and the coffee in it."""
    R, o = L.desk_frame()
    t = L.DESK['top']
    c = R @ np.array([MUG_LOCAL[0], MUG_LOCAL[1], 0.0]) + o
    handle = tube(np.array([(0.045, 0, 0.025), (0.075, 0, 0.03), (0.08, 0, 0.06), (0.075, 0, 0.085), (0.045, 0, 0.09)]), 0.008, 5)
    m = join(cyl(0.045, 0.048, 0.10, 14, 0.0, caps=False), cyl(0.045, 0.045, 0.006, 14, 0.0), cyl(0.040, 0.043, 0.098, 14, 0.002, caps=False), handle)
    add('cmug', m.rotated(rotz(-0.9)).moved(c + [0, 0, t]), (0.86, 0.85, 0.82))
    add('coffee', cyl(0.041, 0.041, 0.004, 14, 0.085).moved(c + [0, 0, t]), (0.16, 0.08, 0.04))


def build():
    K.room(L, TEX)
    coffee()
    K.fx()
    lab()
    bar()
    hotel()
    alley()
    archive()
