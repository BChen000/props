"""Detective pack: a noir investigator's office, evidence and a crime scene.

Made for any channel's mystery stories (Story Time with Kenji's fedora man, Sticks & Stories, a detective series).
Anything with writing on it (photos, notes, labels, the newspaper) has a 0..1 UV panel, so a picture or text image
can be put on it; the photos and notes each get their own material (photo_1, note_1, ...) for that.
"""
import math

import numpy as np

from .core import (Mesh, join, box_at, rbox, lathe, cylinder, sphere, torus, tube, sweep, bezier, loft, rrect,
                   extrude, extrude_bevel, circle2d, star2d, panel, tube_ring, text_mesh, rotx, roty, rotz, resample,
                   capsule)
from .shapes import (rbox_at, frame, pull_handle, cup_pull, knob, caster, cord, coil_cord, slab_arc)
from .model import Model, model
from .materials import mat

PACK = "detective"


def _shell(x0, x1, y0, y1, z0, z1, t):
    """An open-front carcass: sides, back, top and bottom panels (y0 is the open front)."""
    return join(box_at(x0, y0, z0, x0 + t, y1, z1), box_at(x1 - t, y0, z0, x1, y1, z1),
                box_at(x0, y1 - t, z0, x1, y1, z1), box_at(x0, y0, z1 - t, x1, y1, z1),
                box_at(x0, y0, z0, x1, y1, z0 + t))


def _tray(x0, x1, y0, y1, z0, z1, t=0.01):
    """An open-top drawer box."""
    return join(box_at(x0, y0, z0, x1, y1, z0 + t), box_at(x0, y0, z0, x0 + t, y1, z1),
                box_at(x1 - t, y0, z0, x1, y1, z1), box_at(x0, y1 - t, z0, x1, y1, z1),
                box_at(x0, y0, z0, x1, y0 + t, z1))


def _slide(dist):
    return dict(kind="slide", axis=(0, -1, 0), range=[0, dist], unit="m")


def _turn(axis, a0, a1):
    return dict(kind="rotate", axis=axis, range=[a0, a1], unit="deg")


# ================================================================================================ office
@model("office_desk", PACK, "A pedestal desk: mahogany, a green leather top, brass pulls and six drawers that slide "
       "out (parts drawer_l1..r3; motion: slide along -Y).", tags=["office", "furniture"])
def office_desk(wood="wood_mahogany", top="leather_green"):
    m = Model()
    W, D, H, tt = 1.4, 0.72, 0.76, 0.035
    m.add(rbox_at(-W / 2, -D / 2, H - tt, W / 2, D / 2, H, 0.008), wood, "body")
    m.add(box_at(-W / 2 + 0.08, -D / 2 + 0.09, H, W / 2 - 0.08, D / 2 - 0.07, H + 0.0015), top, "body")
    pw, fy, t = 0.44, -D / 2 + 0.03, 0.018
    for side, sx in (("l", -1), ("r", 1)):
        xa, xb = sorted((sx * (W / 2 - 0.025), sx * (W / 2 - 0.025 - pw)))
        m.add(_shell(xa, xb, fy, D / 2 - 0.02, 0.07, H - tt, t), wood, "body")
        m.add(box_at(xa + 0.02, fy + 0.03, 0.0, xb - 0.02, D / 2 - 0.05, 0.07), "wood_dark", "body")
        z = H - tt - t - 0.006
        for k, hh in enumerate((0.15, 0.19, 0.27)):
            z1, z0 = z, z - hh
            name = f"drawer_{side}{k + 1}"
            cx = (xa + xb) / 2
            m.part(name, pivot=(cx, fy, (z0 + z1) / 2), motion=_slide(0.34))
            m.add(rbox_at(xa + t + 0.002, fy - 0.022, z0 + 0.004, xb - t - 0.002, fy, z1 - 0.004, 0.004), wood, name)
            m.add(_tray(xa + t + 0.01, xb - t - 0.01, fy, D / 2 - 0.06, z0 + 0.01, z1 - 0.025), "wood_oak", name)
            m.add(pull_handle(0.11, 0.024, 0.0055, c=(cx, fy - 0.022, (z0 + z1) / 2 + (0.02 if k == 2 else 0))),
                  "brass", name)
            if k < 2:
                m.add(box_at(xa + t, fy, z0 - 0.003, xb - t, fy + 0.02, z0), wood, "body")
            z = z0 - 0.003
    # pencil drawer between the pedestals and the modesty panel
    x0, x1 = -W / 2 + 0.025 + pw, W / 2 - 0.025 - pw
    m.part("drawer_center", pivot=(0, fy, H - tt - 0.04), motion=_slide(0.3))
    m.add(rbox_at(x0 + 0.01, fy - 0.022, H - tt - 0.075, x1 - 0.01, fy, H - tt - 0.006, 0.004), wood, "drawer_center")
    m.add(_tray(x0 + 0.02, x1 - 0.02, fy, D / 2 - 0.08, H - tt - 0.07, H - tt - 0.015), "wood_oak", "drawer_center")
    m.add(pull_handle(0.14, 0.02, 0.005, c=(0, fy - 0.022, H - tt - 0.04)), "brass", "drawer_center")
    m.add(box_at(x0, fy + 0.02, H - tt - 0.08, x1, D / 2 - 0.04, H - tt - 0.075), wood, "body")
    m.add(box_at(x0, D / 2 - 0.06, 0.22, x1, D / 2 - 0.04, H - tt - 0.075), wood, "body")
    m.anchor("top_center", (0, 0.02, H + 0.0015))
    m.anchor("chair", (0, -0.62, 0))
    return m


@model("desk_chair", PACK, "A 1940s wooden swivel desk chair with bentwood arms on four caster legs; the seat, back "
       "and arms turn as one part (seat; motion: rotate about Z).", tags=["office", "furniture"])
def desk_chair(wood="wood_oak"):
    m = Model()
    hub = 0.30
    m.add(lathe([(0, hub - 0.05), (0.045, hub - 0.05), (0.04, hub + 0.03), (0.03, hub + 0.06), (0, hub + 0.06)], 20),
          "iron_dark", "base")
    for k in range(4):
        a = math.radians(45 + 90 * k)
        ca, sa = math.cos(a), math.sin(a)
        foot = (0.31 * ca, 0.31 * sa, 0.072)
        p = bezier((0.02 * ca, 0.02 * sa, hub), (0.14 * ca, 0.14 * sa, hub), (0.27 * ca, 0.27 * sa, 0.13), foot, 14)
        m.add(tube(p, 0.015, 10), "iron_dark", "base")
        m.add(caster(0.03, c=(foot[0], foot[1], 0)), "rubber_black", "base")
    m.add(cylinder(0.02, 0.12, 16, z0=hub + 0.05), "steel", "base")
    m.part("seat", pivot=(0, 0, 0.44), motion=_turn((0, 0, 1), -180, 180))
    seat = rbox(0.46, 0.44, 0.045, 0.02, 3, c=(0, 0, 0.485))
    top = seat.v[:, 2] > 0.49
    r2 = (seat.v[:, 0] / 0.23) ** 2 + ((seat.v[:, 1] + 0.02) / 0.22) ** 2
    seat.v[top, 2] -= 0.012 * np.clip(1 - r2[top], 0, 1)
    m.add(seat, wood, "seat")
    m.add(cylinder(0.07, 0.025, 20, z0=0.44), "iron_dark", "seat")
    # back: a curved panel on two bent supports
    back = slab_arc(0.30, 0.322, 0.70, 0.86, 52, 128, 28).moved((0, -0.09, 0))
    m.add(back, wood, "seat")
    for sx in (-1, 1):
        p = bezier((sx * 0.13, 0.17, 0.465), (sx * 0.14, 0.22, 0.56), (sx * 0.15, 0.2, 0.66), (sx * 0.16, 0.18, 0.75), 14)
        m.add(tube(p, 0.014, 10), "iron_dark", "seat")
        arm = np.vstack([bezier((sx * 0.215, 0.12, 0.505), (sx * 0.235, 0.14, 0.62), (sx * 0.245, 0.10, 0.665),
                                (sx * 0.245, 0.02, 0.665), 12),
                         bezier((sx * 0.245, 0.0, 0.665), (sx * 0.245, -0.12, 0.665), (sx * 0.24, -0.17, 0.64),
                                (sx * 0.22, -0.17, 0.505), 12)[1:]])
        m.add(tube(arm, 0.017, 12), wood, "seat")
    m.anchor("sit", (0, -0.02, 0.48))
    return m


@model("bankers_lamp", PACK, "A brass banker's lamp with a green cased-glass shade and a pull chain; the bulb glows "
       "(anchor 'bulb' for a light). lit=False for an unlit bulb.", tags=["office", "light"])
def bankers_lamp(lit=True):
    m = Model()
    m.add(lathe([(0, 0), (0.088, 0), (0.09, 0.006), (0.084, 0.017), (0.05, 0.026), (0.024, 0.034), (0.018, 0.05),
                 (0, 0.05)], 40), "brass", "base")
    m.add(cylinder(0.0085, 0.24, 16, z0=0.05), "brass", "base")
    m.add(lathe([(0, 0.27), (0.014, 0.27), (0.016, 0.285), (0.012, 0.3), (0, 0.3)], 16), "brass", "base")
    arm = bezier((0, 0.0, 0.29), (0, 0.0, 0.33), (0, -0.01, 0.335), (0, -0.03, 0.335), 10)
    m.add(tube(arm, 0.006, 10), "brass", "base")
    L, R, T = 0.34, 0.072, 0.0045
    tilt = math.radians(18)
    th = np.radians(np.linspace(-8, 188, 40))
    outer = np.c_[-R * np.cos(th), R * np.sin(th)]
    inner = np.c_[-(R - T) * np.cos(th[::-1]), (R - T) * np.sin(th[::-1])]
    prof = np.vstack([outer, inner])
    path = np.array([(-L / 2, 0, 0), (L / 2, 0, 0)])
    shade = sweep(prof, path, mode="up")
    lin_th = np.radians(np.linspace(-4, 184, 36))
    liner = np.vstack([np.c_[-(R - T - 0.0005) * np.cos(lin_th), (R - T - 0.0005) * np.sin(lin_th)],
                       np.c_[-(R - T - 0.002) * np.cos(lin_th[::-1]), (R - T - 0.002) * np.sin(lin_th[::-1])]])
    liner_m = sweep(liner, np.array([(-L / 2 + 0.004, 0, 0), (L / 2 - 0.004, 0, 0)]), mode="up")
    ends = []
    for x in (-L / 2, L / 2 - 0.004):
        half = np.vstack([np.c_[-R * np.cos(th), R * np.sin(th)]])
        e = extrude(half, 0.004, 0.0)
        e = Mesh(np.c_[e.v[:, 2] + x, -e.v[:, 0], e.v[:, 1]], e.f)
        if np.linalg.det(np.array([[0, 0, 1], [-1, 0, 0], [0, 1, 0]])) < 0:
            e = e.flipped()
        ends.append(e)
    pose = rotx(tilt)
    c = np.array([0, -0.035, 0.335])
    m.part("shade", pivot=c, motion=_turn((1, 0, 0), -15, 25))
    m.add(shade.rotated(pose).moved(c), mat("glass_green", glass=0.0, rough=0.12, name="cased_glass_green"), "shade")
    m.add(join(*ends).rotated(pose).moved(c), "brass", "shade")
    m.add(liner_m.rotated(pose).moved(c), "ceramic_white", "shade")
    bulb = capsule(0.016, 0.09, 16).ry(90).moved((0, 0.0, -0.02)).rotated(pose).moved(c)
    m.add(bulb, "bulb_warm" if lit else "glass_frosted", "shade")
    top = np.array([0.05, -0.064, 0.0]) @ pose.T + c
    m.add(join(*[sphere(0.0018, 6).moved(top + (0, 0, -0.005 * k)) for k in range(14)]), "brass", "shade")
    m.add(lathe([(0, 0), (0.004, 0.0), (0.005, 0.008), (0.002, 0.016), (0, 0.016)], 10).moved(top + (0, 0, -0.086)),
          "brass", "shade")
    m.anchor("bulb", c + np.array([0, 0, -0.02]) @ pose.T)
    return m


@model("typewriter", PACK, "A black 1930s typewriter with round chrome-rimmed keys and a sheet of paper (UV 0..1, "
       "material typed_page); the carriage slides (part carriage; motion: slide along X).", tags=["office"])
def typewriter():
    m = Model()
    rings = []
    for z, hx, hy, dy in ((0.012, 0.205, 0.165, 0.0), (0.04, 0.2, 0.15, 0.01), (0.075, 0.185, 0.115, 0.045),
                          (0.12, 0.17, 0.095, 0.06)):
        r = rrect(hx, hy, 0.03, 4)
        rings.append(np.c_[r[:, 0], r[:, 1] + dy, np.full(len(r), z)])
    m.add(loft(rings), "enamel_black", "body")
    m.add(rbox_at(-0.215, -0.175, 0.0, 0.215, 0.175, 0.014, 0.006), "rubber_black", "body")
    cap = lathe([(0, 0), (0.0088, 0), (0.0088, 0.0042), (0.0076, 0.0046), (0, 0.0046)], 14)
    face = cylinder(0.0074, 0.0006, 14, z0=0.0042)
    caps, faces, stems = [], [], []
    rows = [(11, -0.162, 0.05), (11, -0.138, 0.062), (11, -0.114, 0.074), (10, -0.09, 0.086)]
    for i, (n, y, z) in enumerate(rows):
        for k in range(n):
            x = (k - (n - 1) / 2) * 0.026 + (0.006 if i % 2 else 0.0)
            caps.append(cap.moved((x, y, z)))
            faces.append(face.moved((x, y, z)))
            stems.append(cylinder(0.0018, z - 0.03, 6, z0=0.03).moved((x, y + 0.004, 0)))
    m.add(join(*caps), "chrome", "body")
    m.add(join(*faces), "ceramic_white", "body")
    m.add(join(*stems), "steel", "body")
    m.add(rbox_at(-0.09, -0.188, 0.034, 0.09, -0.172, 0.044, 0.004), "chrome", "body")
    m.add(box_at(-0.12, -0.025, 0.1, 0.12, 0.005, 0.121), "chrome", "body")
    # carriage
    m.part("carriage", pivot=(0, 0.08, 0.16), motion=dict(kind="slide", axis=(1, 0, 0), range=[-0.12, 0.12], unit="m"))
    m.add(rbox_at(-0.25, 0.045, 0.118, 0.25, 0.115, 0.15, 0.01), "enamel_black", "carriage")
    m.add(cylinder(0.024, 0.4, 28, z0=-0.2).ry(90).moved((0, 0.08, 0.172)), "rubber_black", "carriage")
    for sx in (-1, 1):
        kn = lathe([(0, 0), (0.026, 0), (0.028, 0.012), (0.024, 0.024), (0, 0.026)], 24)
        m.add(kn.ry(90 * sx).moved((sx * 0.2, 0.08, 0.172)), "bakelite_black", "carriage")
    lever = bezier((-0.21, 0.06, 0.18), (-0.25, 0.0, 0.2), (-0.27, -0.04, 0.2), (-0.26, -0.08, 0.19), 14)
    m.add(tube(lever, 0.0045, 8), "chrome", "carriage")
    m.add(tube(np.array([(-0.17, 0.05, 0.198), (0.17, 0.05, 0.198)]), 0.0028, 8), "chrome", "carriage")
    page = panel(0.215, 0.2, c=(0, 0, 0.1)).rx(-12).moved((0, 0.098, 0.18))
    m.add(page, mat("paper", name="typed_page"), "carriage")
    m.anchor("page_top", (0, 0.12, 0.38))
    return m


@model("rotary_phone", PACK, "A black rotary desk phone with a coiled cord; the handset lifts off (part handset) "
       "and the dial turns (part dial; motion: rotate about the dial's axis).", tags=["office"])
def rotary_phone():
    m = Model()
    rings = []
    H = 0.105
    for k in range(9):
        s = k / 8
        z = H * (1 - (1 - s) ** 1.6) if k < 8 else H
        hx = 0.112 * (1 - 0.32 * s ** 2.2)
        hy = 0.118 * (1 - 0.42 * s ** 2.0)
        r = rrect(hx, hy, 0.045 * (1 - 0.3 * s), 4)
        rings.append(np.c_[r[:, 0], r[:, 1] + 0.035 * s ** 1.5, np.full(len(r), z)])
    m.add(loft(rings), "bakelite_black", "body")
    m.add(rbox_at(-0.116, -0.122, 0.0, 0.116, 0.122, 0.006, 0.004), "rubber_black", "body")
    for sx in (-1, 1):
        m.add(rbox_at(sx * 0.085 - 0.012, 0.0, H - 0.004, sx * 0.085 + 0.012, 0.05, H + 0.018, 0.006), "bakelite_black", "body")
        m.add(cylinder(0.005, 0.008, 10, z0=H + 0.014).moved((sx * 0.085, 0.025, 0)), "chrome", "body")
    # dial on the front slope
    tilt = 50
    dc = np.array([0, -0.088, 0.066])
    holes = [circle2d(0.0072, 16, (0.033 * math.cos(math.radians(a)), 0.033 * math.sin(math.radians(a))))
             for a in np.linspace(60, 60 + 300, 10, endpoint=False)]
    wheel = extrude(circle2d(0.045, 48), 0.006, 0.0, holes=holes)
    plate = cylinder(0.043, 0.002, 40, z0=-0.002)
    label = cylinder(0.016, 0.0015, 24, z0=0.006)
    stop = tube(np.array([(0.03, -0.03, 0.007), (0.042, -0.026, 0.007)]), 0.0018, 6)
    R = rotx(math.radians(tilt))
    m.part("dial", pivot=dc, motion=dict(kind="rotate", axis=tuple(R @ (0, 0, 1.0)), range=[0, 300], unit="deg"))
    m.add(wheel.rotated(R).moved(dc), "chrome", "dial")
    m.add(label.rotated(R).moved(dc), "ceramic_white", "dial")
    m.add(plate.rotated(R).moved(dc), "ceramic_white", "body")
    m.add(stop.rotated(R).moved(dc), "chrome", "body")
    # handset across the cradle
    hz = H + 0.03
    m.part("handset", pivot=(0, 0.025, hz))
    path = np.vstack([bezier((-0.115, 0, -0.008), (-0.09, 0, 0.012), (-0.06, 0, 0.022), (0, 0, 0.022), 10),
                      bezier((0, 0, 0.022), (0.06, 0, 0.022), (0.09, 0, 0.012), (0.115, 0, -0.008), 10)[1:]])
    hand = sweep(rrect(0.016, 0.011, 0.008, 3), path, mode="up").moved((0, 0.025, hz))
    m.add(hand, "bakelite_black", "handset")
    cupp = [(0, 0), (0.026, 0), (0.028, 0.006), (0.024, 0.02), (0.012, 0.03), (0, 0.032)]
    for sx in (-1, 1):
        cupm = lathe(cupp, 24).rx(180).moved((sx * 0.118, 0.025, hz + 0.008))
        m.add(cupm, "bakelite_black", "handset")
    m.add(coil_cord((-0.112, 0.02, 0.02), (-0.13, 0.03, hz - 0.02), 0.007, 0.0022), "bakelite_black", "body")
    m.anchor("earpiece", (-0.118, 0.025, hz - 0.02))
    return m


@model("filing_cabinet", PACK, "A four-drawer steel filing cabinet in olive paint with chrome cup pulls and paper "
       "labels (UV 0..1, materials label_1..4); every drawer slides out (parts drawer_1..4).", tags=["office"])
def filing_cabinet(paint="metal_painted_olive"):
    m = Model()
    W, D, H, t = 0.46, 0.62, 1.32, 0.012
    fy = -D / 2
    m.add(_shell(-W / 2, W / 2, fy, D / 2, 0.04, H, t), paint, "body")
    m.add(box_at(-W / 2 + 0.02, fy + 0.03, 0.0, W / 2 - 0.02, D / 2 - 0.03, 0.04), "metal_painted_black", "body")
    m.add(rbox_at(-W / 2 - 0.004, fy - 0.004, H - 0.012, W / 2 + 0.004, D / 2 + 0.004, H + 0.004, 0.004), paint, "body")
    hh = (H - 0.04 - t) / 4
    for k in range(4):
        z0 = H - t - (k + 1) * hh + 0.004
        z1 = z0 + hh - 0.008
        name = f"drawer_{k + 1}"
        m.part(name, pivot=(0, fy, (z0 + z1) / 2), motion=_slide(0.5))
        m.add(rbox_at(-W / 2 + 0.008, fy - 0.022, z0, W / 2 - 0.008, fy, z1, 0.006), paint, name)
        m.add(_tray(-W / 2 + t + 0.01, W / 2 - t - 0.01, fy, D / 2 - 0.03, z0 + 0.01, z1 - 0.03, 0.006), paint, name)
        zc = (z0 + z1) / 2
        m.add(cup_pull(0.12, 0.045, c=(0, fy - 0.022, zc + 0.015)), "chrome", name)
        m.add(frame(0.09, 0.04, 0.005, 0.003, c=(0, fy - 0.0235, zc + 0.08)), "chrome", name)
        m.add(panel(0.08, 0.03, c=(0, fy - 0.0228, zc + 0.08)), mat("paper", name=f"label_{k + 1}"), name)
        if k < 3:
            m.add(box_at(-W / 2 + t, fy, z0 - 0.006, W / 2 - t, fy + 0.015, z0 - 0.002), paint, "body")
    return m


@model("evidence_board", PACK, "A cork evidence board on a stand, covered in photos (photo_1..n), notes (note_1..n) "
       "and sticky notes, each held by a push pin, with red string between the pins. Anchors pin_1..n and "
       "item_1..n let a video draw the string itself; seed reshuffles the layout, stand=False hangs it on a wall "
       "(back at y = 0).", tags=["office", "evidence"])
def evidence_board(seed=4, photos=6, notes=4, stickies=3, strings=((1, 3), (3, 6), (6, 2), (2, 8), (8, 4), (4, 9),
                                                                   (3, 9), (5, 10), (10, 7)), stand=True):
    rng = np.random.default_rng(seed)
    m = Model()
    W, H, D = 1.2, 0.9, 0.032
    zc = 1.25 if stand else H / 2
    yb = 0.0 if stand else -D / 2
    m.add(frame(W, H, 0.04, D, c=(0, yb, zc), r=0.004), "wood_oak", "board")
    m.add(box_at(-W / 2 + 0.035, yb - D / 2 + 0.008, zc - H / 2 + 0.035, W / 2 - 0.035, yb + D / 2,
                 zc + H / 2 - 0.035), "cork", "board")
    front = yb - D / 2 + 0.008
    if stand:
        for sx in (-1, 1):
            x = sx * (W / 2 - 0.08)
            m.add(rbox_at(x - 0.02, 0.022, 0.0, x + 0.02, 0.05, zc + 0.2, 0.004), "wood_oak", "board")
            m.add(rbox_at(x - 0.03, -0.22, 0.0, x + 0.03, 0.26, 0.04, 0.008), "wood_oak", "board")
        m.add(box_at(-W / 2 + 0.06, 0.025, 0.3, W / 2 - 0.06, 0.045, 0.34), "wood_oak", "board")
    slots = [(c, r) for r in range(3) for c in range(5)]
    rng.shuffle(slots)
    kinds = ["photo"] * photos + ["note"] * notes + ["sticky"] * stickies
    pins = []
    nphoto = nnote = 0
    for i, kind in enumerate(kinds[:len(slots)]):
        cx, ry = slots[i]
        x = -W / 2 + 0.16 + cx * (W - 0.32) / 4 + rng.uniform(-0.035, 0.035)
        z = zc + H / 2 - 0.2 - ry * 0.25 + rng.uniform(-0.03, 0.03)
        ang = rng.uniform(-7, 7)
        lay = front - 0.0006 * (i + 1)
        if kind == "photo":
            nphoto += 1
            w, h = 0.12, 0.145
            body = join(box_at(-w / 2, -0.0004, -h / 2, w / 2, 0.0, h / 2))
            pic = panel(w - 0.016, w - 0.016, c=(0, -0.0006, h / 2 - 0.008 - (w - 0.016) / 2))
            m.add(body.ry(ang).moved((x, lay, z)), "white_matte", "items")
            m.add(pic.ry(ang).moved((x, lay, z)), mat("photo", name=f"photo_{nphoto}"), "items")
        elif kind == "note":
            nnote += 1
            w, h = 0.15, 0.2
            m.add(panel(w, h).ry(ang).moved((x, lay, z - 0.02)), mat("paper", name=f"note_{nnote}"), "items")
            h = 0.2
        else:
            w = h = 0.075
            m.add(panel(w, h).ry(ang).moved((x, lay, z)), "sticky_yellow", "items")
        top = np.array([0, 0, h / 2 - 0.018]) @ roty(math.radians(ang)).T + (x, lay, z if kind != "note" else z - 0.02)
        pins.append(top)
        m.anchor(f"item_{i + 1}", (x, lay, z))
    pin_cols = ["plastic_red", "plastic_red", "plastic_blue", "plastic_yellow", "plastic_green"]
    for i, p in enumerate(pins):
        head = lathe([(0, 0), (0.007, 0.0), (0.0075, 0.004), (0.004, 0.006), (0.0045, 0.011), (0, 0.012)], 12)
        m.add(head.rx(90).moved(p + (0, -0.002, 0)), pin_cols[i % len(pin_cols)], "pins")
        m.anchor(f"pin_{i + 1}", tuple(p + (0, -0.006, 0)))
    for a, b in strings:
        if a <= len(pins) and b <= len(pins):
            pa, pb = pins[a - 1] + (0, -0.006, 0), pins[b - 1] + (0, -0.006, 0)
            m.add(cord(pa, pb, sag=0.01 + 0.02 * np.linalg.norm(pa - pb), r=0.0016, n=16, seg=6), "string_red", "string")
    return m


@model("polaroid", PACK, "An instant photo lying face up: white frame, picture area with UV 0..1 (material "
       "photo).", tags=["evidence", "desk"])
def polaroid():
    m = Model()
    m.add(box_at(-0.044, -0.0535, 0.0, 0.044, 0.0535, 0.0012), "white_matte")
    m.add(panel(0.079, 0.079, c=(0, 0.0535 - 0.0045 - 0.0395, 0.00125), facing="+z"), "photo")
    return m


@model("case_file", PACK, "A manila case folder with papers, a paper clip and a red CONFIDENTIAL stamp; the front "
       "cover opens (part cover; motion: rotate about the spine).", tags=["evidence", "desk"])
def case_file(stamp="CONFIDENTIAL"):
    m = Model()
    w, d, t = 0.235, 0.31, 0.0012
    m.add(box_at(-w / 2, -d / 2, 0, w / 2, d / 2, t), "paper_manila", "body")
    for k in range(4):
        ox, oy = (0.004 * (k % 2), -0.003 * k)
        m.add(box_at(-w / 2 + 0.012 + ox, -d / 2 + 0.01 + oy, t + k * 0.0006, w / 2 - 0.006 + ox,
                     d / 2 - 0.02 + oy, t + (k + 1) * 0.0006), "paper", "body")
    m.add(panel(0.2, 0.26, c=(0.004, -0.005, t + 0.0026), facing="+z"), mat("paper", name="file_page"), "body")
    zc = t + 0.004
    m.part("cover", pivot=(-w / 2, 0, zc), motion=_turn((0, -1, 0), 0, 180))
    m.add(box_at(-w / 2, -d / 2, zc, w / 2, d / 2, zc + t), "paper_manila", "cover")
    m.add(box_at(w / 2 - 0.1, d / 2, zc, w / 2 - 0.02, d / 2 + 0.018, zc + t), "paper_manila", "cover")
    m.add(panel(0.07, 0.012, c=(w / 2 - 0.06, d / 2 + 0.009, zc + t + 0.0002), facing="+z"),
          mat("paper", name="file_tab_label"), "cover")
    txt = text_mesh(stamp, 0.022, 0.0004).rz(12).moved((0.01, 0.03, zc + t))
    m.add(txt, "ink_red", "cover")
    box_w = text_mesh(stamp, 0.022, 0.0004).v
    bw = box_w[:, 0].max() - box_w[:, 0].min() + 0.02
    border = frame(bw, 0.036, 0.0025, 0.0004, c=(0, 0, 0)).rx(90).rz(12).moved((0.01, 0.03, zc + t + 0.0002))
    m.add(border, "ink_red", "cover")
    clip = np.array([(0, 0, 0), (0, -0.05, 0), (0.008, -0.056, 0), (0.016, -0.05, 0), (0.016, -0.008, 0),
                     (0.024, -0.002, 0), (0.032, -0.008, 0), (0.032, -0.06, 0)], float)
    clip = resample(np.vstack([bezier(clip[i], clip[i] * 0.5 + clip[i + 1] * 0.5, clip[i] * 0.5 + clip[i + 1] * 0.5,
                                      clip[i + 1], 4) for i in range(len(clip) - 1)]), 0.002)
    m.add(tube(clip.dot(rotz(math.radians(90)).T) + (-0.02, d / 2 - 0.002, zc + t + 0.0012), 0.0008, 6), "steel", "cover")
    return m


@model("notepad_pencil", PACK, "A spiral notepad (top page UV 0..1, material notepad_page) and a yellow pencil.",
       tags=["desk"])
def notepad_pencil():
    m = Model()
    w, d = 0.1, 0.15
    m.add(box_at(-w / 2, -d / 2, 0, w / 2, d / 2, 0.002), "cardboard", "notepad")
    m.add(box_at(-w / 2 + 0.001, -d / 2, 0.002, w / 2 - 0.001, d / 2 - 0.008, 0.008), "paper", "notepad")
    m.add(panel(w - 0.006, d - 0.018, c=(0, -0.006, 0.0081), facing="+z"), mat("paper", name="notepad_page"), "notepad")
    rings = [torus(0.0045, 0.0007, 12, 6).ry(90).moved((-w / 2 + 0.008 + k * (w - 0.016) / 11, d / 2 - 0.004, 0.006))
             for k in range(12)]
    m.add(join(*rings), "steel", "notepad")
    L = 0.175
    hexa = circle2d(0.0042, 6, phase=math.pi / 6)
    body = extrude(hexa, L - 0.03, 0.0).ry(90).moved((-L / 2 + 0.03, 0, 0))
    tip = lathe([(0, 0), (0.0042, 0), (0.0012, 0.024), (0, 0.026)], 12).ry(-90).moved((-L / 2 + 0.03, 0, 0))
    lead = lathe([(0, 0.0), (0.0013, 0.0), (0.0003, 0.006), (0, 0.0062)], 8).ry(-90).moved((-L / 2 + 0.0085, 0, 0))
    ferrule = cylinder(0.0045, 0.008, 12).ry(90).moved((L / 2, 0, 0))
    eraser = lathe([(0, 0), (0.0041, 0), (0.0041, 0.006), (0.003, 0.0075), (0, 0.0077)], 12).ry(90).moved((L / 2 + 0.008, 0, 0))
    pencil = [(body, "paint_yellow"), (tip, "wood_pine"), (lead, "iron_dark"), (ferrule, "brass"), (eraser, "rubber_pink")]
    for mesh, mt in pencil:
        m.add(mesh.rz(70).moved((0.1, 0.01, 0.0042)), mt, "pencil")
    return m


@model("magnifying_glass", PACK, "A magnifying glass lying on the desk: glass lens, brass rim, turned walnut "
       "handle. Anchors lens_center and grip.", tags=["evidence", "desk"])
def magnifying_glass():
    m = Model()
    R = 0.045
    lens = lathe([(0, -0.0042), (R * 0.6, -0.003), (R, -0.0006), (R, 0.0006), (R * 0.6, 0.003), (0, 0.0042)], 48)
    rim = tube_ring(R + 0.006, R - 0.0012, 0.009, 48, z0=-0.0045)
    neck = tube(np.array([(0, -R - 0.004, 0), (0, -R - 0.02, 0)]), 0.0045, 12)
    prof = [(0, 0), (0.0065, 0), (0.0068, 0.01), (0.0095, 0.012), (0.0105, 0.03), (0.012, 0.07), (0.0115, 0.095),
            (0.0085, 0.104), (0.0085, 0.108), (0, 0.11)]
    handle = lathe(prof, 20).rx(90).moved((0, -R - 0.02, 0))
    ferrule = cylinder(0.0072, 0.012, 16).rx(90).moved((0, -R - 0.016, 0))
    z_lens = 0.012
    ya, za = R + 0.006, z_lens - 0.0045
    yb, zb = -R - 0.13, z_lens - 0.0085
    tilt = rotx(math.atan2(zb - za, ya - yb))
    for mesh, mt, part in ((lens, "glass_clear", "lens"), (rim, "brass", "body"), (neck, "brass", "body"),
                           (handle, "wood_walnut", "body"), (ferrule, "brass", "body")):
        m.add(mesh.moved((0, 0, z_lens)).rotated(tilt), mt, part)
    mm = m.on_floor()
    mm.anchor("lens_center", (0, 0, z_lens))
    mm.anchor("grip", (0, -R - 0.09, z_lens))
    return mm


def _fedora_meshes(felt="felt_charcoal", band="fabric_black"):
    sx, sy = 1.0, 1.17
    crown_prof = [(0.0875, 0.0), (0.089, 0.02), (0.0875, 0.055), (0.082, 0.09), (0.07, 0.112), (0.045, 0.124),
                  (0.0, 0.127)]
    crown = lathe(crown_prof, 48).scaled((sx, sy, 1))
    v = crown.v
    top = np.clip((v[:, 2] - 0.06) / 0.067, 0, 1)
    v[:, 2] -= 0.03 * np.exp(-(v[:, 0] / 0.026) ** 2) * top ** 1.2 * np.clip(1.15 - np.abs(v[:, 1]) / 0.1, 0, 1)
    front = np.clip(-v[:, 1] / 0.1, 0, 1)
    v[:, 0] *= 1 - 0.2 * front ** 2 * top
    brim_prof = [(0.086, 0.004), (0.162, 0.011), (0.166, 0.006), (0.163, 0.002), (0.086, -0.002)]
    brim = lathe(brim_prof, 64).scaled((sx, sy * 0.96, 1))
    b = brim.v
    rr = np.sqrt(b[:, 0] ** 2 + (b[:, 1] / 1.13) ** 2)
    out = np.clip((rr - 0.09) / 0.075, 0, 1)
    b[:, 2] -= 0.018 * out ** 2 * np.clip(-b[:, 1] / 0.17, 0, 1) ** 1.5
    b[:, 2] += 0.016 * out ** 2 * np.clip(np.abs(b[:, 0]) / 0.16, 0, 1) ** 2 * (b[:, 1] > -0.04)
    b[:, 2] += 0.012 * out ** 2 * np.clip(b[:, 1] / 0.18, 0, 1)
    ribbon = lathe([(0.0893, 0.003), (0.0905, 0.003), (0.0905, 0.03), (0.0893, 0.03)], 48).scaled((sx, sy, 1))
    bow = rbox(0.008, 0.03, 0.02, 0.003, 2, c=(-0.0905, 0.0, 0.017))
    return [(crown, felt), (brim, felt), (ribbon, band), (bow, band)]


@model("fedora", PACK, "A charcoal felt fedora with a centre dent, front pinch, snap brim and black band. Anchor "
       "head_fit is the middle of the opening, for putting it on a character.", tags=["clothing"])
def fedora(felt="felt_charcoal", band="fabric_black"):
    m = Model()
    for mesh, mt in _fedora_meshes(felt, band):
        m.add(mesh, mt)
    m.anchor("head_fit", (0, 0, 0))
    lo, _ = m.bounds()
    out = m.transformed(t=(0, 0, -lo[2]))
    return out


def _trench_coat(hook, coat="fabric_trench"):
    """A trench coat hanging from a hook point (x, y, z), its front facing -Y."""
    hx, hy, hz = hook
    out = []
    levels = [(0.0, 0.055, 0.045), (0.06, 0.175, 0.085), (0.1, 0.2, 0.095), (0.3, 0.205, 0.105), (0.5, 0.19, 0.1),
              (0.56, 0.195, 0.102), (0.75, 0.235, 0.11), (0.98, 0.27, 0.115)]
    rings = []
    for drop, hw, hd in levels:
        r = rrect(hw, hd, min(hw, hd) * 0.9, 5)
        rings.append(np.c_[r[:, 0] + hx, r[:, 1] + hy - 0.11, np.full(len(r), hz - 0.03 - drop)])
    body = loft(rings)
    out.append((body, coat))
    collar = loft([np.c_[rrect(0.075, 0.06, 0.05, 4) + (hx, hy - 0.115), np.full(4 * 5, hz - 0.08)],
                   np.c_[rrect(0.085, 0.07, 0.06, 4) + (hx, hy - 0.115), np.full(4 * 5, hz - 0.01)]])
    out.append((collar, coat))
    for sx in (-1, 1):
        sh = (hx + sx * 0.17, hy - 0.11, hz - 0.11)
        p = bezier(sh, (sh[0] + sx * 0.04, sh[1], sh[2] - 0.15), (sh[0] + sx * 0.035, sh[1] - 0.02, sh[2] - 0.35),
                   (sh[0] + sx * 0.03, sh[1] - 0.03, sh[2] - 0.55), 14)
        out.append((tube(p, 0.05, 14, scale=np.linspace(0.85, 1.1, len(p))), coat))
    belt_z = hz - 0.03 - 0.53
    belt = loft([np.c_[rrect(0.203, 0.108, 0.09, 5) + (hx, hy - 0.11), np.full(24, belt_z - 0.022)],
                 np.c_[rrect(0.203, 0.108, 0.09, 5) + (hx, hy - 0.11), np.full(24, belt_z + 0.022)]])
    out.append((belt, mat("fabric_trench", color="#8a6c45", name="fabric_trench_dark")))
    out.append((rbox(0.05, 0.012, 0.04, 0.004, 2, c=(hx, hy - 0.222, belt_z)), "brass"))
    btn = cylinder(0.011, 0.004, 14).rx(90)
    for bz in (0.16, 0.3, 0.42):
        for sx in (-1, 1):
            out.append((btn.moved((hx + sx * 0.07, hy - 0.21 - 0.004 * (bz > 0.3), hz - 0.03 - bz)), "leather_brown"))
    return out


@model("coat_rack", PACK, "A bentwood coat rack with a trench coat and a fedora hanging on it (coat=False, "
       "hat=False to leave them off).", tags=["office", "clothing", "furniture"])
def coat_rack(coat=True, hat=True):
    m = Model()
    m.add(lathe([(0, 0.0), (0.03, 0.0), (0.028, 0.15), (0.022, 1.7), (0.026, 1.72), (0.028, 1.76), (0.02, 1.8),
                 (0, 1.82)], 20), "wood_walnut", "rack")
    for k in range(3):
        a = math.radians(90 + 120 * k)
        ca, sa = math.cos(a), math.sin(a)
        p = bezier((0.02 * ca, 0.02 * sa, 0.3), (0.12 * ca, 0.12 * sa, 0.2), (0.28 * ca, 0.28 * sa, 0.05),
                   (0.34 * ca, 0.34 * sa, 0.012), 16)
        m.add(tube(p, 0.016, 10), "wood_walnut", "rack")
    hooks = []
    for k in range(6):
        a = math.radians(-90 + 60 * k)
        ca, sa = math.cos(a), math.sin(a)
        p = bezier((0.02 * ca, 0.02 * sa, 1.62), (0.12 * ca, 0.12 * sa, 1.6), (0.17 * ca, 0.17 * sa, 1.68),
                   (0.15 * ca, 0.15 * sa, 1.74), 12)
        m.add(tube(p, 0.011, 10), "wood_walnut", "rack")
        m.add(sphere(0.014, 10, c=p[-1]), "wood_walnut", "rack")
        hooks.append(np.array([0.155 * ca, 0.155 * sa, 1.645]))
    if coat:
        for mesh, mt in _trench_coat(hooks[0] + (0, 0.02, 0)):
            m.add(mesh, mt, "coat")
    if hat:
        h = Model()
        for mesh, mt in _fedora_meshes():
            h.add(mesh, mt)
        hp = hooks[2] + (0, 0, 0.04)
        hm = h.transformed(rotx(math.radians(-20)) @ rotz(math.radians(60)), hp)
        for mesh, mt in hm.parts["body"].prims:
            m.add(mesh, mt, "hat")
    return m


@model("police_badge", PACK, "A generic gold detective's shield (no real department) lying face up: star, ring and "
       "the word on its banner (text='DETECTIVE').", tags=["evidence", "desk"])
def police_badge(text="DETECTIVE"):
    m = Model()
    right = np.vstack([
        bezier((0.0, 0.034), (0.008, 0.04), (0.018, 0.04), (0.022, 0.035), 8)[:, :2],
        bezier((0.022, 0.035), (0.026, 0.03), (0.031, 0.031), (0.032, 0.026), 6)[1:, :2],
        bezier((0.032, 0.026), (0.029, 0.01), (0.031, -0.01), (0.027, -0.022), 8)[1:, :2],
        bezier((0.027, -0.022), (0.02, -0.032), (0.008, -0.036), (0.0, -0.042), 8)[1:, :2],
    ])
    left = right[::-1][1:-1] * (-1, 1)
    outline = np.vstack([right, left])
    m.add(extrude_bevel(outline, 0.0035, 0.0012), "gold")
    m.add(extrude_bevel(star2d(0.0165, 0.0075, 5), 0.0012, 0.0005, z0=0.0035), "silver")
    m.add(torus(0.019, 0.0009, 40, 6).moved((0, -0.003, 0.0038)), "silver")
    tm = text_mesh(text, 0.0045, 0.0006)
    m.add(tm.moved((0, 0.027, 0.0034)), "silver")
    return m


@model("handcuffs", PACK, "A pair of steel handcuffs lying flat, joined by a short chain.", tags=["evidence"])
def handcuffs():
    m = Model()
    for sx in (-1, 1):
        c = (sx * 0.055, 0, 0.0045)
        m.add(tube_ring(0.036, 0.029, 0.009, 40).moved(c), "steel")
        m.add(rbox(0.026, 0.014, 0.011, 0.003, 2, c=(sx * 0.055 - sx * 0.034, 0.0, 0.0055)), "steel")
    links = []
    for k in range(4):
        x = -0.014 + k * 0.0095
        l = torus(0.0055, 0.0011, 16, 6).scaled((1.3, 1, 1))
        l = l.rx(90) if k % 2 else l
        links.append(l.moved((x, 0, 0.0055)))
    m.add(join(*links), "steel")
    return m


@model("flashlight", PACK, "A metal flashlight lying on its side; lit=True makes the lens glow (anchor lens, beam "
       "toward +X).", tags=["evidence"])
def flashlight(lit=True):
    m = Model()
    prof = [(0, 0), (0.0155, 0), (0.0165, 0.004), (0.0165, 0.13), (0.019, 0.15), (0.0245, 0.175), (0.0245, 0.19),
            (0.0225, 0.192), (0, 0.192)]
    body = lathe(prof, 28)
    grip = join(*[lathe([(0.0167, 0.02 + 0.012 * k), (0.0167, 0.026 + 0.012 * k)], 28) for k in range(8)])
    lens = cylinder(0.021, 0.002, 28, z0=0.1905)
    switch = rbox(0.008, 0.014, 0.006, 0.002, 2, c=(0, 0.0165, 0.12)).rx(0)
    tilt = math.atan2(0.0245 - 0.0165, 0.19)
    R = roty(math.radians(90)) @ np.eye(3)
    for mesh, mt in ((body, "metal_painted_black"), (grip, "rubber_black"), (lens, "bulb_white" if lit else "glass_clear"),
                     (switch, "metal_painted_red")):
        mm = mesh.rotated(R).moved((-0.096, 0, 0.0245))
        mm = mm.rotated(roty(-tilt), about=(0.094, 0, 0))
        m.add(mm, mt)
    out = m.on_floor()
    out.anchor("lens", (0.1, 0, 0.026))
    return out


@model("evidence_marker", PACK, "A yellow evidence marker tent with its number on both faces (n=1..; variants 2 "
       "and 3 are exported too).", tags=["crime scene", "evidence"], variants={"2": dict(n=2), "3": dict(n=3)})
def evidence_marker(n=1):
    m = Model()
    w, s, ang = 0.1, 0.115, math.radians(62)
    hy, hz = s * math.cos(ang), s * math.sin(ang)
    plate = box_at(-w / 2, -0.00125, 0.0, w / 2, 0.00125, s).rx(-(90 - math.degrees(ang)))
    front = plate.moved((0, -hy, 0))
    m.add(join(front, front.rz(180)), "plastic_yellow")
    num = text_mesh(str(n), 0.048, 0.0006).rx(math.degrees(ang))
    nrm = np.array([0, -math.sin(ang), math.cos(ang)])
    mid = np.array([0, -hy * 0.5, hz * 0.5]) + nrm * 0.00125
    num_f = num.moved(mid)
    m.add(join(num_f, num_f.rz(180)), "ink_black")
    return m


@model("evidence_bag", PACK, "A clear plastic evidence bag lying flat, with a red seal strip, the word EVIDENCE and "
       "a write-on label (UV 0..1, material bag_label).", tags=["evidence", "crime scene"])
def evidence_bag():
    m = Model()
    w, d = 0.2, 0.27
    m.add(rbox_at(-w / 2, -d / 2, 0, w / 2, d / 2, 0.005, 0.0022), "plastic_clear")
    m.add(box_at(-w / 2 + 0.006, d / 2 - 0.03, 0.0051, w / 2 - 0.006, d / 2 - 0.022, 0.0058), "plastic_red")
    m.add(box_at(-w / 2 + 0.006, d / 2 - 0.068, 0.005, w / 2 - 0.006, d / 2 - 0.036, 0.0052), "ink_red")
    m.add(text_mesh("EVIDENCE", 0.016, 0.0004).moved((0, d / 2 - 0.052, 0.0052)), "white_matte")
    m.add(panel(0.15, 0.09, c=(0, -d / 2 + 0.065, 0.00505), facing="+z"), mat("paper", name="bag_label"))
    for k in range(4):
        y = -d / 2 + 0.04 + k * 0.016
        m.add(box_at(-0.065, y, 0.00508, 0.065, y + 0.0012, 0.00516), "ink_black")
    return m


@model("crime_tape", PACK, "Two black stanchions with yellow CRIME SCENE DO NOT CROSS tape sagging between them "
       "(length sets the span).", tags=["crime scene"])
def crime_tape(length=1.8, words="CRIME SCENE  DO NOT CROSS"):
    m = Model()
    for sx in (-1, 1):
        x = sx * length / 2
        m.add(lathe([(0, 0), (0.13, 0), (0.13, 0.025), (0.06, 0.04), (0.025, 0.05), (0, 0.05)], 32).moved((x, 0, 0)),
              "metal_painted_black", "posts")
        m.add(cylinder(0.022, 0.92, 20, z0=0.04).moved((x, 0, 0)), "chrome", "posts")
        m.add(lathe([(0, 0), (0.032, 0), (0.036, 0.04), (0.03, 0.06), (0, 0.065)], 20).moved((x, 0, 0.96)),
              "metal_painted_black", "posts")
    zt, sag, tw = 0.985, 0.035, 0.075
    xs = np.linspace(-length / 2 + 0.03, length / 2 - 0.03, 60)
    zs = zt - sag * (1 - (2 * xs / length) ** 2)
    path = np.c_[xs, np.full(len(xs), -0.04), zs]
    tape = sweep(np.array([(-0.0004, -tw / 2), (0.0004, -tw / 2), (0.0004, tw / 2), (-0.0004, tw / 2)]), path,
                 mode="up", up=(0, 0, 1))
    m.add(tape, "tape_yellow", "tape")
    txt = text_mesh(words, 0.03, 0.0003)
    tw_x = txt.v[:, 0].max() - txt.v[:, 0].min()
    n = max(1, int((length - 0.1) // (tw_x + 0.08)))
    for k in range(n):
        x = -((n - 1) * (tw_x + 0.08)) / 2 + k * (tw_x + 0.08)
        z = zt - sag * (1 - (2 * x / length) ** 2)
        slope = math.atan(sag * 8 * x / length ** 2)
        tm = txt.rx(90).ry(-math.degrees(slope)).moved((x, -0.0405, z))
        m.add(tm, "ink_black", "tape")
    return m


@model("chalk_outline", PACK, "A chalk body outline on the floor, for crime scenes (lies at z = 0, 1.7 m long).",
       tags=["crime scene"])
def chalk_outline():
    m = Model()
    half = [(0.0, 0.9), (0.065, 0.885), (0.1, 0.83), (0.098, 0.76), (0.062, 0.712), (0.055, 0.68), (0.19, 0.64),
            (0.27, 0.69), (0.35, 0.79), (0.41, 0.87), (0.46, 0.87), (0.47, 0.82), (0.41, 0.73), (0.33, 0.6),
            (0.24, 0.5), (0.2, 0.38), (0.19, 0.16), (0.2, 0.04), (0.25, -0.18), (0.3, -0.44), (0.34, -0.62),
            (0.41, -0.69), (0.4, -0.76), (0.31, -0.75), (0.24, -0.63), (0.17, -0.42), (0.1, -0.2), (0.035, -0.07)]
    left = [(-x, y) for x, y in half[::-1]]
    pts = np.array(half + left[:-1], float)
    for _ in range(2):
        a = pts
        b = np.roll(pts, -1, 0)
        pts = np.vstack([np.c_[0.75 * a + 0.25 * b], np.c_[0.25 * a + 0.75 * b]]).reshape(2, -1, 2).transpose(1, 0, 2).reshape(-1, 2)
    path = np.c_[pts, np.full(len(pts), 0.0012)]
    stroke = sweep(np.array([(-0.014, -0.0012), (0.014, -0.0012), (0.014, 0.0012), (-0.014, 0.0012)]), path,
                   mode="up", closed_path=True)
    m.add(stroke, "chalk")
    return m.on_floor()


@model("footprints", PACK, "A trail of shoe prints in mud, alternating left and right (steps sets how many).",
       tags=["crime scene"])
def footprints(steps=6, stride=0.68, colour="mud"):
    m = Model()
    sole = np.array([(0.0, 0.13), (0.035, 0.12), (0.045, 0.08), (0.042, 0.03), (0.033, -0.005), (0.03, -0.02),
                     (-0.026, -0.02), (-0.03, 0.01), (-0.036, 0.06), (-0.036, 0.1), (-0.02, 0.126)])
    heel = np.array([(-0.03, -0.045), (0.03, -0.045), (0.032, -0.09), (0.02, -0.115), (-0.02, -0.115), (-0.032, -0.09)])
    for k in range(steps):
        side = 1 if k % 2 else -1
        x = side * 0.09
        y = -stride * (steps - 1) / 2 + k * stride
        ang = math.radians(-side * 6)
        for poly in (sole, heel):
            p = poly * (side * -1 if side > 0 else 1, 1)
            m.add(extrude(p, 0.0008).rz(math.degrees(ang)).moved((x, y, 0.0)), colour)
    return m


@model("safe", PACK, "A heavy steel safe with a brass combination dial, a spoked handle and gold bars inside; the "
       "door swings open (part door; motion: rotate about its hinge).", tags=["office", "heist"])
def safe(paint="metal_painted_black"):
    m = Model()
    W, D, H, t = 0.52, 0.5, 0.62, 0.05
    z0 = 0.04
    fy = -D / 2
    m.add(_shell(-W / 2, W / 2, fy, D / 2, z0, H, t), paint, "body")
    m.add(box_at(-W / 2 + t, fy + 0.04, z0 + 0.25, W / 2 - t, D / 2 - t, z0 + 0.265), "steel", "body")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(cylinder(0.028, 0.04, 16).moved((sx * (W / 2 - 0.06), sy * (D / 2 - 0.06), 0)), "iron_dark", "body")
    bar = extrude(np.array([(-0.045, -0.018), (0.045, -0.018), (0.038, 0.018), (-0.038, 0.018)]), 0.03).rx(0)
    for k, (x, z) in enumerate(((-0.08, 0), (0.02, 0), (-0.03, 0.036))):
        m.add(bar.rx(90).rz(90).moved((x, 0.05, z0 + t + z + 0.0)).moved((0, 0, 0.018)), "gold", "body")
    hx = -W / 2 + 0.035
    m.part("door", pivot=(hx, fy - 0.03, 0), motion=_turn((0, 0, -1), 0, 110))
    m.add(rbox_at(-W / 2 + 0.012, fy - 0.045, z0 + 0.012, W / 2 - 0.012, fy, H - 0.012, 0.01), paint, "door")
    m.add(frame(W - 0.08, H - z0 - 0.08, 0.006, 0.002, c=(0, fy - 0.046, (H + z0) / 2)), "gold", "door")
    dial = lathe([(0, 0), (0.05, 0), (0.05, 0.012), (0.043, 0.02), (0.03, 0.026), (0.012, 0.03), (0, 0.03)], 40)
    m.add(dial.rx(90).moved((0.06, fy - 0.045, (H + z0) / 2 + 0.1)), "brass", "door")
    ticks = [box_at(-0.0015, -0.002, 0.052, 0.0015, 0.0, 0.06).ry(360 * k / 20) for k in range(20)]
    m.add(join(*ticks).moved((0.06, fy - 0.045, (H + z0) / 2 + 0.1)), "brass", "door")
    hc = np.array([0.06, fy - 0.045, (H + z0) / 2 - 0.08])
    m.add(cylinder(0.012, 0.035, 12).rx(90).moved(hc), "chrome", "door")
    for k in range(3):
        a = math.radians(90 + 120 * k)
        tip = hc + (0.075 * math.cos(a), -0.035, 0.075 * math.sin(a))
        m.add(tube(np.array([hc + (0, -0.03, 0), tip]), 0.0065, 8), "chrome", "door")
        m.add(sphere(0.012, 10, c=tip), "chrome", "door")
    for z in (z0 + 0.1, H - 0.1):
        m.add(cylinder(0.014, 0.09, 12, z0=z - 0.045).moved((-W / 2 + 0.006, fy - 0.03, 0)), "iron_dark", "body")
    return m


@model("briefcase", PACK, "A brown leather attache case lying flat, brass latches, red lining inside; the lid opens "
       "(part lid; motion: rotate about the back hinge).", tags=["office", "heist"])
def briefcase():
    m = Model()
    W, D, H = 0.45, 0.33, 0.1
    m.add(rbox_at(-W / 2, -D / 2, 0, W / 2, D / 2, H * 0.55, 0.012), "leather_brown", "body")
    m.add(box_at(-W / 2 + 0.012, -D / 2 + 0.012, H * 0.55 - 0.004, W / 2 - 0.012, D / 2 - 0.012, H * 0.55 + 0.0005),
          "fabric_red", "body")
    m.part("lid", pivot=(0, D / 2 - 0.005, H * 0.55), motion=_turn((1, 0, 0), 0, 100))
    m.add(rbox_at(-W / 2, -D / 2, H * 0.55, W / 2, D / 2, H, 0.012), "leather_brown", "lid")
    m.add(box_at(-W / 2 + 0.006, -D / 2 - 0.0008, H * 0.55 + 0.003, W / 2 - 0.006, D / 2 + 0.0008, H * 0.55 + 0.006),
          "leather_black", "lid")
    for sx in (-1, 1):
        m.add(rbox(0.04, 0.012, 0.03, 0.003, 2, c=(sx * 0.13, -D / 2 - 0.004, H * 0.55)), "brass", "body")
    p = np.vstack([bezier((-0.07, -D / 2 + 0.002, H * 0.5), (-0.07, -D / 2 - 0.04, H * 0.5),
                          (-0.04, -D / 2 - 0.06, H * 0.5), (0.0, -D / 2 - 0.06, H * 0.5), 10),
                   bezier((0.0, -D / 2 - 0.06, H * 0.5), (0.04, -D / 2 - 0.06, H * 0.5),
                          (0.07, -D / 2 - 0.04, H * 0.5), (0.07, -D / 2 + 0.002, H * 0.5), 10)[1:]])
    m.add(sweep(rrect(0.012, 0.008, 0.006, 3), p, mode="up"), "leather_black", "body")
    return m


@model("wall_clock", PACK, "A round office wall clock showing 10:10, its back on the wall at y = 0; the hands turn "
       "(parts hour_hand, minute_hand, second_hand; motion: rotate clockwise about +Y).", tags=["office", "wall"])
def wall_clock(hour=10, minute=10, second=37):
    m = Model()
    R, D = 0.15, 0.05
    rim = lathe([(R - 0.012, 0.0), (R, 0.0), (R + 0.004, 0.01), (R + 0.004, D - 0.01), (R, D), (R - 0.014, D),
                 (R - 0.014, D - 0.004)], 64).rx(90).moved((0, 0, R))
    m.add(rim, "wood_dark", "body")
    m.add(cylinder(R - 0.012, 0.003, 64).rx(90).moved((0, -0.006, R)), "white_matte", "body")
    ticks = []
    for k in range(60):
        big = k % 5 == 0
        tk = box_at(-0.002 if big else -0.0008, -0.0008, R - 0.032 if big else R - 0.024, 0.002 if big else 0.0008,
                    0.0, R - 0.02)
        ticks.append(tk.ry(6 * k).moved((0, -0.009, R)))
    m.add(join(*ticks), "ink_black", "body")
    for k in range(1, 13):
        a = math.radians(90 - 30 * k)
        tm = text_mesh(str(k), 0.018, 0.0008).rx(90)
        m.add(tm.moved((0.096 * math.cos(a), -0.009, R + 0.096 * math.sin(a))), "ink_black", "body")
    face_y = -0.011
    for name, length, width, ang, mt in (("hour_hand", 0.065, 0.007, 30 * (hour % 12) + minute / 2, "ink_black"),
                                         ("minute_hand", 0.105, 0.005, 6 * minute, "ink_black"),
                                         ("second_hand", 0.115, 0.0015, 6 * second, "metal_painted_red")):
        m.part(name, pivot=(0, face_y, R), motion=dict(kind="rotate", axis=(0, 1, 0), range=[0, 360], unit="deg"))
        hand = extrude(np.array([(-width / 2, -0.02), (width / 2, -0.02), (width * 0.3, length), (-width * 0.3, length)]),
                       0.0012).rx(90)
        face_y -= 0.0016
        m.add(hand.ry(ang).moved((0, face_y + 0.0016, R)), mt, name)
    m.add(cylinder(0.006, 0.0075, 16).rx(90).moved((0, -0.009, R)), "ink_black", "body")
    m.add(lathe([(0, 0.0), (R - 0.012, 0.0), (R - 0.012, 0.004), (R * 0.6, 0.012), (0, 0.016)], 64).rx(90)
          .moved((0, -D + 0.017, R)), "glass_clear", "glass")
    return m


@model("window_blinds", PACK, "A window with venetian blinds half open (tilt in degrees), the noir light pattern; its "
       "back is on the wall at y = 0, the sill at z = 0.", tags=["office", "wall"])
def window_blinds(w=0.9, h=1.2, tilt=35, slats=26):
    m = Model()
    m.add(frame(w + 0.1, h + 0.1, 0.06, 0.1, c=(0, -0.05, h / 2)), "wood_painted_white", "frame")
    m.add(box_at(-w / 2 - 0.08, -0.16, -0.025, w / 2 + 0.08, 0.0, 0.0), "wood_painted_white", "frame")
    m.add(box_at(-w / 2, -0.035, 0.0, w / 2, -0.03, h), "glass_clear", "frame")
    m.add(box_at(-0.012, -0.045, 0.0, 0.012, -0.03, h), "wood_painted_white", "frame")
    m.add(rbox_at(-w / 2 + 0.01, -0.13, h - 0.055, w / 2 - 0.01, -0.08, h - 0.012, 0.006), "metal_painted_grey", "blinds")
    sw = 0.025
    for k in range(slats):
        z = h - 0.07 - k * (h - 0.12) / (slats - 1)
        s = box_at(-w / 2 + 0.02, -sw / 2, -0.0008, w / 2 - 0.02, sw / 2, 0.0008).rx(tilt)
        m.add(s.moved((0, -0.105, z)), "metal_painted_grey", "blinds")
    for x in (-w / 3, w / 3):
        for dy in (-sw / 2 + 0.003, sw / 2 - 0.003):
            m.add(tube(np.array([(x, -0.105 + dy, h - 0.06), (x, -0.105 + dy, 0.03)]), 0.0009, 4), "fabric_beige", "blinds")
    m.add(rbox_at(-w / 2 + 0.02, -0.12, 0.02, w / 2 - 0.02, -0.09, 0.035, 0.004), "metal_painted_grey", "blinds")
    m.add(tube(np.array([(w / 2 - 0.05, -0.135, h - 0.04), (w / 2 - 0.05, -0.135, h * 0.45)]), 0.004, 8), "plastic_clear", "blinds")
    return m


@model("office_door", PACK, "A detective's office door with a frosted glass panel lettered PRIVATE INVESTIGATOR "
       "(lines=...), brass knob and kick plate; it swings open (part door; motion: rotate about the hinges). The "
       "frame's back is on the wall at y = 0.", tags=["office", "wall"])
def office_door(lines=("PRIVATE", "INVESTIGATOR"), wood="wood_walnut"):
    m = Model()
    W, H, T = 0.9, 2.1, 0.045
    casing = join(box_at(-W / 2 - 0.08, -0.03, 0.0, -W / 2, 0.0, H + 0.08),
                  box_at(W / 2, -0.03, 0.0, W / 2 + 0.08, 0.0, H + 0.08),
                  box_at(-W / 2 - 0.08, -0.03, H, W / 2 + 0.08, 0.0, H + 0.08))
    m.add(casing, wood, "frame")
    hx = -W / 2
    m.part("door", pivot=(hx, -0.02, 0), motion=_turn((0, 0, -1), 0, 100))
    gw, gh, gz = 0.58, 0.82, 1.18
    slab = [box_at(-W / 2 + 0.005, -0.02 - T, 0.008, W / 2 - 0.005, -0.02, gz),
            box_at(-W / 2 + 0.005, -0.02 - T, gz + gh, W / 2 - 0.005, -0.02, H - 0.004),
            box_at(-W / 2 + 0.005, -0.02 - T, gz, -gw / 2, -0.02, gz + gh),
            box_at(gw / 2, -0.02 - T, gz, W / 2 - 0.005, -0.02, gz + gh)]
    m.add(join(*slab), wood, "door")
    m.add(frame(gw + 0.03, gh + 0.03, 0.02, 0.012, c=(0, -0.02 - T - 0.004, gz + gh / 2)), wood, "door")
    for k in range(2):
        zz = 0.25 + k * 0.48
        m.add(frame(0.62, 0.38, 0.03, 0.008, c=(0, -0.02 - T - 0.003, zz + 0.19)), wood, "door")
    m.add(box_at(-gw / 2, -0.02 - T / 2 - 0.003, gz, gw / 2, -0.02 - T / 2 + 0.003, gz + gh), "glass_frosted", "door")
    for i, line in enumerate(lines):
        size = 0.055 if i == 0 else 0.042
        tm = text_mesh(line, size, 0.0006).rx(90)
        width = tm.v[:, 0].max() - tm.v[:, 0].min()
        if width > gw - 0.06:
            tm = tm.scaled(((gw - 0.06) / width, 1, (gw - 0.06) / width))
        m.add(tm.moved((0, -0.02 - T / 2 - 0.0032, gz + gh * 0.62 - i * 0.09)), "ink_gold", "door")
    kc = np.array([W / 2 - 0.08, -0.02 - T, 1.0])
    m.add(rbox(0.06, 0.006, 0.16, 0.004, 2, c=kc + (0, -0.003, 0)), "brass", "door")
    m.add(knob(0.028, 0.06, c=kc + (0, -0.006, 0)), "brass", "door")
    m.add(box_at(-W / 2 + 0.04, -0.02 - T - 0.002, 0.02, W / 2 - 0.04, -0.02 - T, 0.2), "brass", "door")
    for z in (0.25, 1.85):
        m.add(cylinder(0.009, 0.1, 12, z0=z).moved((hx + 0.004, -0.02 - T / 2, 0)), "brass", "frame")
    return m


@model("radio_vintage", PACK, "A 1930s cathedral radio: arched walnut cabinet, cloth speaker grille, glowing dial and "
       "bakelite knobs.", tags=["office", "home"])
def radio_vintage():
    m = Model()
    W, H, D = 0.3, 0.38, 0.2
    a = np.radians(np.linspace(0, 180, 33))
    arch = np.vstack([[(W / 2, 0.0)], np.c_[W / 2 * np.cos(a), H - W / 2 + W / 2 * np.sin(a)], [(-W / 2, 0.0)]])
    body = extrude_bevel(arch, D, 0.012).rx(90).moved((0, D / 2, 0.0))
    m.add(body, "wood_walnut")
    g = 0.11
    a2 = np.radians(np.linspace(0, 180, 25))
    garch = np.vstack([[(g, 0.0)], np.c_[g * np.cos(a2), 0.06 + g * np.sin(a2)], [(-g, 0.0)]])
    grille = extrude(garch, 0.004).rx(90).moved((0, -D / 2 + 0.002, 0.15))
    m.add(grille, "fabric_beige")
    for x in (-0.06, 0.0, 0.06):
        top = 0.15 + 0.06 + math.sqrt(max(g * g - x * x, 0)) - 0.01
        m.add(rbox_at(x - 0.007, -D / 2 - 0.004, 0.15, x + 0.007, -D / 2 + 0.004, top, 0.003), "wood_dark")
    dial = extrude(np.vstack([[(0.05, 0.0)], np.c_[0.05 * np.cos(a2), 0.05 * np.sin(a2)], [(-0.05, 0.0)]]),
                   0.003).rx(90).moved((0, -D / 2 + 0.001, 0.085))
    m.add(dial, "lamp_glow")
    for x in (-0.09, 0.09, 0.0):
        z = 0.05 if x else 0.04
        m.add(knob(0.016 if x else 0.012, 0.018, c=(x, -D / 2, z)), "bakelite_black")
    return m


@model("evidence_box", PACK, "A cardboard archive box with a lift-off lid (part lid; motion: slide up) and a front "
       "label (UV 0..1, material box_label) under the word EVIDENCE.", tags=["evidence", "office"])
def evidence_box(text="EVIDENCE"):
    m = Model()
    W, D, H = 0.4, 0.31, 0.25
    m.add(rbox_at(-W / 2, -D / 2, 0, W / 2, D / 2, H, 0.004), "cardboard", "body")
    for sx in (-1, 1):
        hole = extrude(np.c_[0.016 * np.cos(np.linspace(0, 2 * np.pi, 24, endpoint=False)),
                             0.045 * np.sin(np.linspace(0, 2 * np.pi, 24, endpoint=False))], 0.001)
        m.add(hole.ry(90 * sx).moved((sx * (W / 2 + 0.0004), 0, H * 0.72)), "black_matte", "body")
    m.add(panel(0.16, 0.08, c=(0.08, -D / 2 - 0.0006, H * 0.42)), mat("paper", name="box_label"), "body")
    tm = text_mesh(text, 0.04, 0.0006).rx(90)
    m.add(tm.moved((-0.06, -D / 2 - 0.0006, H * 0.68)), "ink_black", "body")
    m.part("lid", pivot=(0, 0, H), motion=dict(kind="slide", axis=(0, 0, 1), range=[0, 0.3], unit="m"))
    m.add(join(box_at(-W / 2 - 0.006, -D / 2 - 0.006, H + 0.002, W / 2 + 0.006, D / 2 + 0.006, H + 0.006),
               box_at(-W / 2 - 0.006, -D / 2 - 0.006, H - 0.05, W / 2 + 0.006, -D / 2 - 0.002, H + 0.002),
               box_at(-W / 2 - 0.006, D / 2 + 0.002, H - 0.05, W / 2 + 0.006, D / 2 + 0.006, H + 0.002),
               box_at(-W / 2 - 0.006, -D / 2 - 0.002, H - 0.05, -W / 2 - 0.002, D / 2 + 0.002, H + 0.002),
               box_at(W / 2 + 0.002, -D / 2 - 0.002, H - 0.05, W / 2 + 0.006, D / 2 + 0.002, H + 0.002)),
          "cardboard", "lid")
    return m


# ========================================================================================== composite
@model("detective_desk_set", PACK, "The detective's corner assembled from this pack and home's mug: desk, chair, "
       "banker's lamp, typewriter, phone, case file, magnifier, badge, notepad and a coat rack, as one model with "
       "every piece a part group (an example of building a set with Model.merge).", tags=["set", "office"])
def detective_desk_set():
    from .model import build
    m = Model()
    H = 0.7615
    placements = [("office_desk", (0, 0, 0), 0), ("desk_chair", (0.05, -0.6, 0), 200),
                  ("bankers_lamp", (-0.46, 0.15, H), 8), ("typewriter", (0.05, 0.08, H), -4),
                  ("rotary_phone", (0.5, 0.18, H), -25), ("case_file", (-0.3, -0.16, H), 14),
                  ("magnifying_glass", (-0.08, -0.2, H + 0.0026), -38), ("police_badge", (0.34, -0.2, H), 20),
                  ("notepad_pencil", (0.52, -0.16, H), -10), ("mug", (-0.56, -0.12, H), 0),
                  ("coat_rack", (1.05, 0.25, 0), 0)]
    for name, pos, deg in placements:
        piece = build(name).transformed(rotz(math.radians(deg)), pos)
        m.merge(piece, f"{name}/")
    return m
