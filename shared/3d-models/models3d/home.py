"""Home pack: furniture and everyday things for rooms in any channel's stories."""
import math

import numpy as np

from .core import (Mesh, join, box_at, rbox, lathe, cylinder, sphere, torus, tube, bezier, extrude, panel, roty, rotz,
                   capsule)
from .shapes import rbox_at, frame, knob, tapered_leg, square_leg, slab_arc, beam
from .model import Model, model
from .materials import mat

PACK = "home"


@model("mug", PACK, "A ceramic coffee mug with coffee in it (colour sets the glaze, coffee=False for empty).",
       tags=["kitchen", "desk"])
def mug(colour="ceramic_white", coffee=True):
    m = Model()
    r, h, t = 0.041, 0.096, 0.0045
    prof = [(0, 0), (r - 0.006, 0), (r - 0.002, 0.002), (r, 0.008), (r + 0.001, h - 0.004), (r, h), (r - t, h),
            (r - t - 0.0005, 0.012), (r - t - 0.006, 0.008), (0, 0.008)]
    m.add(lathe(prof, 40), colour)
    p = np.vstack([bezier((r - 0.002, 0, h - 0.018), (r + 0.035, 0, h - 0.012), (r + 0.04, 0, h - 0.06),
                          (r - 0.002, 0, 0.022), 18)])
    m.add(tube(p, 0.0055, 12).rz(-90), colour)
    if coffee:
        m.add(cylinder(r - t - 0.0002, 0.002, 40, z0=h - 0.016), "coffee")
    return m


@model("dining_table", PACK, "A wooden dining table for four with tapered legs.", tags=["furniture"])
def dining_table(wood="wood_oak", w=1.4, d=0.85):
    m = Model()
    m.add(rbox_at(-w / 2, -d / 2, 0.715, w / 2, d / 2, 0.75, 0.008), wood)
    m.add(box_at(-w / 2 + 0.07, -d / 2 + 0.07, 0.62, w / 2 - 0.07, -d / 2 + 0.09, 0.715), wood)
    m.add(box_at(-w / 2 + 0.07, d / 2 - 0.09, 0.62, w / 2 - 0.07, d / 2 - 0.07, 0.715), wood)
    m.add(box_at(-w / 2 + 0.07, -d / 2 + 0.07, 0.62, -w / 2 + 0.09, d / 2 - 0.07, 0.715), wood)
    m.add(box_at(w / 2 - 0.09, -d / 2 + 0.07, 0.62, w / 2 - 0.07, d / 2 - 0.07, 0.715), wood)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(square_leg(0.715, 0.06, 0.035, c=(sx * (w / 2 - 0.1), sy * (d / 2 - 0.1), 0)), wood)
    return m


@model("wooden_chair", PACK, "A plain wooden kitchen chair with a spindle back.", tags=["furniture"])
def wooden_chair(wood="wood_oak"):
    m = Model()
    s = 0.44
    m.add(rbox_at(-s / 2, -s / 2, 0.42, s / 2, s / 2, 0.45, 0.01), wood)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(tapered_leg(0.42, 0.018, 0.014, c=(sx * (s / 2 - 0.035), sy * (s / 2 - 0.035), 0)), wood)
    for sx in (-1, 1):
        m.add(cylinder(0.015, 0.47, 14, z0=0.45).moved((sx * (s / 2 - 0.035), s / 2 - 0.035, 0)), wood)
    m.add(slab_arc(0.6, 0.625, 0.82, 0.92, 70, 110, 16).moved((0, s / 2 - 0.035 - 0.612, 0)), wood)
    for x in (-0.09, -0.03, 0.03, 0.09):
        m.add(cylinder(0.008, 0.38, 10, z0=0.45).moved((x, s / 2 - 0.035 - 0.612 + math.sqrt(0.612 ** 2 - x * x), 0)), wood)
    for sy in (-1, 1):
        m.add(tube(np.array([(-s / 2 + 0.035, sy * (s / 2 - 0.035), 0.16), (s / 2 - 0.035, sy * (s / 2 - 0.035), 0.16)]),
                   0.009, 8), wood)
    return m


def _upholstered(seats=1, fabric="fabric_red", legs="wood_dark"):
    m = Model()
    sw = 0.62
    W = seats * sw + 0.3
    D, H = 0.86, 0.8
    m.add(rbox_at(-W / 2, -D / 2, 0.12, W / 2, D / 2, 0.42, 0.05), fabric)
    for k in range(seats):
        x = -W / 2 + 0.15 + sw * (k + 0.5)
        m.add(rbox_at(x - sw / 2 + 0.01, -D / 2 + 0.02, 0.4, x + sw / 2 - 0.01, D / 2 - 0.2, 0.52, 0.05), fabric)
        m.add(rbox_at(x - sw / 2 + 0.01, D / 2 - 0.26, 0.42, x + sw / 2 - 0.01, D / 2 - 0.08, H - 0.02, 0.06).ry(0), fabric)
    m.add(rbox_at(-W / 2, D / 2 - 0.12, 0.3, W / 2, D / 2, H, 0.06), fabric)
    for sx in (-1, 1):
        m.add(rbox_at(sx * W / 2 - (0.15 if sx > 0 else 0), -D / 2, 0.3, sx * W / 2 + (0.15 if sx < 0 else 0), D / 2,
                      0.64, 0.06), fabric)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(tapered_leg(0.12, 0.022, 0.016, c=(sx * (W / 2 - 0.07), sy * (D / 2 - 0.07), 0)), legs)
    return m


@model("armchair", PACK, "An upholstered armchair with a loose seat cushion and short wooden legs (fabric sets the "
       "cover).", tags=["furniture"])
def armchair(fabric="fabric_red"):
    return _upholstered(1, fabric)


@model("sofa", PACK, "A three-seat sofa matching the armchair.", tags=["furniture"])
def sofa(fabric="fabric_grey", seats=3):
    return _upholstered(seats, fabric)


BOOK_COLOURS = ["#7a2420", "#26304a", "#2f5a3e", "#6e4a30", "#b8862f", "#5a2a4e", "#1f3f5a", "#8a3a1e", "#3a3a3c",
                "#c2a57a"]


def _book(w, h, d):
    cover = rbox(w, d, h, 0.0015, 1, c=(0, 0, h / 2))
    pages = box_at(-w / 2 + 0.002, -d / 2 + 0.0015, 0.003, w / 2 - 0.0015, d / 2 - 0.0015, h - 0.003)
    return cover, pages


@model("bookshelf", PACK, "A wooden bookshelf with five shelves filled with books (seed reshuffles their sizes and "
       "colours; some lean).", tags=["furniture", "office"])
def bookshelf(seed=3, wood="wood_walnut", w=0.9, h=1.9, d=0.32):
    rng = np.random.default_rng(seed)
    m = Model()
    t = 0.022
    m.add(join(box_at(-w / 2, -d / 2, 0, -w / 2 + t, d / 2, h), box_at(w / 2 - t, -d / 2, 0, w / 2, d / 2, h),
               box_at(-w / 2, d / 2 - 0.008, 0, w / 2, d / 2, h), box_at(-w / 2 - 0.01, -d / 2 - 0.01, h - t,
                                                                          w / 2 + 0.01, d / 2, h)), wood)
    m.add(box_at(-w / 2 + t, -d / 2, 0.0, w / 2 - t, d / 2, 0.08), wood)
    levels = np.linspace(0.08, h - t, 6)
    mats = [mat("leather_brown", color=c, rough=0.6, name=f"book_{i}") for i, c in enumerate(BOOK_COLOURS)]
    for k, z in enumerate(levels[:-1]):
        if k:
            m.add(box_at(-w / 2 + t, -d / 2, z - t, w / 2 - t, d / 2 - 0.008, z), wood)
        x = -w / 2 + t + 0.004
        space = levels[k + 1] - t - z - 0.02
        while True:
            bw = rng.uniform(0.022, 0.05)
            bh = min(space, rng.uniform(0.19, 0.28))
            bd = rng.uniform(0.15, 0.23)
            if x + bw > w / 2 - t - 0.06:
                break
            col = mats[rng.integers(len(mats))]
            cover, pages = _book(bw, bh, bd)
            y = -d / 2 + 0.02 + bd / 2
            if rng.random() < 0.08 and x + bw + 0.06 < w / 2 - t:
                lean = rng.uniform(10, 18)
                m.add(cover.rotated(roty(math.radians(-lean))).moved((x + bw / 2 + 0.03, y, z)), col)
                m.add(pages.rotated(roty(math.radians(-lean))).moved((x + bw / 2 + 0.03, y, z)), "paper")
                x += bw + 0.08
                continue
            m.add(cover.moved((x + bw / 2, y, z)), col)
            m.add(pages.moved((x + bw / 2, y, z)), "paper")
            x += bw + rng.uniform(0.0, 0.004)
    return m


@model("book", PACK, "A closed hardcover book lying flat; the front cover has UV 0..1 (material book_cover) for a "
       "title image.", tags=["office", "desk"])
def book(w=0.16, h=0.235, d=0.035, colour="#7a2420"):
    m = Model()
    cov = mat("leather_brown", color=colour, rough=0.6, name="book_binding")
    m.add(rbox_at(-w / 2, -h / 2, 0, w / 2, h / 2, 0.003, 0.001), cov)
    m.add(rbox_at(-w / 2, -h / 2, d - 0.003, w / 2, h / 2, d, 0.001), cov)
    m.add(cylinder(d / 2, h, 20).rx(-90).moved((-w / 2 + 0.002, -h / 2, d / 2)), cov)
    m.add(box_at(-w / 2, -h / 2 + 0.003, 0.003, w / 2 - 0.004, h / 2 - 0.003, d - 0.003), "paper")
    m.add(panel(w - 0.02, h - 0.03, c=(0.004, 0, d + 0.0002), facing="+z"), mat("leather_brown", color=colour,
                                                                              rough=0.6, name="book_cover"))
    return m


@model("tv_retro", PACK, "A 1960s CRT television in a wooden cabinet with rabbit-ear antennas; the screen has UV "
       "0..1 (material tv_screen, glowing) for any picture.", tags=["home", "office"])
def tv_retro(on=True):
    m = Model()
    W, H, D = 0.62, 0.48, 0.42
    m.add(rbox_at(-W / 2, -D / 2, 0.35, W / 2, D / 2, 0.35 + H, 0.03), "wood_walnut")
    sw, sh = 0.42, 0.33
    sc = np.array([-0.06, -D / 2 - 0.004, 0.35 + H / 2])
    bez = frame(sw + 0.05, sh + 0.05, 0.03, 0.012, c=sc + (0, 0.004, 0), r=0.008)
    m.add(bez, "plastic_black")
    nx, nz = 12, 9
    xs, zs = np.linspace(-sw / 2, sw / 2, nx + 1), np.linspace(-sh / 2, sh / 2, nz + 1)
    v, f, uv = [], [], []
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            bulge = 0.012 * (1 - (2 * x / sw) ** 2) * (1 - (2 * z / sh) ** 2)
            v.append((x, -bulge, z))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + 1, a + nx + 2, a + nx + 1))
            uv.append([(i / nx, j / nz), ((i + 1) / nx, j / nz), ((i + 1) / nx, (j + 1) / nz), (i / nx, (j + 1) / nz)])
    scr = Mesh(np.array(v) + sc, f, uv)
    m.add(scr, mat("screen_glow", emit=1.2 if on else 0.0, color="#9ab8d0" if on else "#2a3136", name="tv_screen"))
    m.add(box_at(0.2, -D / 2 - 0.006, 0.4, 0.29, -D / 2 + 0.01, 0.35 + H - 0.05), "fabric_beige")
    for z in (0.35 + H - 0.1, 0.35 + H - 0.2):
        m.add(knob(0.018, 0.02, c=(0.245, -D / 2 - 0.006, z)), "bakelite_black")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(tapered_leg(0.35, 0.016, 0.01, c=(sx * (W / 2 - 0.06), sy * (D / 2 - 0.06), 0)).rx(-6 * sy)
                  .ry(6 * sx), "wood_walnut")
    top = 0.35 + H
    m.add(lathe([(0, 0), (0.04, 0), (0.035, 0.03), (0, 0.035)], 20).moved((0.05, 0.05, top)), "plastic_black")
    for sx in (-1, 1):
        m.add(tube(np.array([(0.05, 0.05, top + 0.03), (0.05 + sx * 0.2, 0.08, top + 0.36)]), 0.0025, 6), "chrome")
        m.add(sphere(0.005, 8, c=(0.05 + sx * 0.2, 0.08, top + 0.36)), "chrome")
    return m


@model("plant_pot", PACK, "A terracotta pot with soil and a leafy green houseplant.", tags=["home", "office", "plant"])
def plant_pot(seed=2):
    rng = np.random.default_rng(seed)
    m = Model()
    m.add(lathe([(0, 0), (0.085, 0), (0.11, 0.17), (0.125, 0.175), (0.125, 0.2), (0.112, 0.2), (0.1, 0.18), (0, 0.18)],
                40), mat("brick", color="#c06a42", rough=0.85, name="terracotta"))
    m.add(cylinder(0.104, 0.002, 40, z0=0.178), "soil")
    leaf = np.array([(0.0, 0.0), (0.03, 0.04), (0.035, 0.1), (0.02, 0.15), (0.0, 0.17), (-0.02, 0.15), (-0.035, 0.1),
                     (-0.03, 0.04)])
    for k in range(13):
        ang = rng.uniform(0, 360)
        lean = rng.uniform(25, 60)
        L = rng.uniform(0.8, 1.25)
        stem_h = rng.uniform(0.05, 0.2)
        base = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), 0.18)
        st = bezier((0, 0, 0), (0, 0, stem_h * 0.6), (0, 0.01, stem_h), (0, 0.02, stem_h + 0.01), 6)
        lm = extrude(leaf * L, 0.0015)
        v = lm.v.copy()
        v[:, 2] += 0.02 * (v[:, 0] / 0.035) ** 2
        lm = Mesh(v, lm.f).rx(90 - lean).moved((0, 0.02, stem_h))
        R = rotz(math.radians(ang))
        m.add(tube(st, 0.0025, 6).rotated(R).moved(base), "leaf_dark")
        m.add(lm.rotated(R).moved(base), "leaf_green")
    return m


@model("bucket", PACK, "A galvanised steel bucket with a wire handle.", tags=["home", "garden"])
def bucket():
    m = Model()
    m.add(lathe([(0, 0.004), (0.1, 0.004), (0.105, 0.0), (0.112, 0.0), (0.14, 0.25), (0.146, 0.258), (0.14, 0.262),
                 (0.134, 0.25), (0.106, 0.012), (0, 0.012)], 48), "steel_brushed")
    for z in (0.06, 0.16):
        rr = 0.112 + (0.14 - 0.112) * z / 0.25
        m.add(torus(rr + 0.001, 0.0025, 48, 6).moved((0, 0, z)), "steel_brushed")
    a = np.radians(np.linspace(0, 180, 30))
    hp = np.c_[0.15 * np.cos(a), np.zeros(30), 0.24 + 0.14 * np.sin(a)]
    m.add(tube(hp, 0.0025, 6).rz(20), "steel")
    m.add(tube(np.array([(-0.04, 0, 0.38), (0.04, 0, 0.38)]), 0.009, 10).rz(20), "wood_dark")
    return m


@model("step_ladder", PACK, "A wooden A-frame step ladder with four steps.", tags=["home", "garden"])
def step_ladder(wood="wood_pine"):
    m = Model()
    H, W = 1.3, 0.46
    for sx in (-1, 1):
        x = sx * (W / 2 - 0.02)
        m.add(beam((x, -0.2, 0), (x, -0.01, H), 0.04, 0.07, up=(0, 1, 0)), wood)
        m.add(beam((x * 0.95, 0.36, 0), (x * 0.95, 0.03, H - 0.03), 0.035, 0.035, up=(0, 1, 0)), wood)
    for k in range(4):
        z = 0.27 + k * 0.27
        y = -0.2 + 0.19 * z / H
        m.add(box_at(-W / 2 + 0.04, y - 0.05, z - 0.018, W / 2 - 0.04, y + 0.06, z), wood)
    m.add(box_at(-W / 2 + 0.01, -0.06, H - 0.02, W / 2 - 0.01, 0.12, H + 0.005), wood)
    for sx in (-1, 1):
        m.add(tube(np.array([(sx * 0.2, -0.13, 0.55), (sx * 0.2, 0.26, 0.55)]), 0.003, 6), "steel")
    return m


@model("hanging_bulb", PACK, "A bare light bulb hanging on its cord from the ceiling. Its origin is the ceiling "
       "mount, and it hangs down to z = -drop (anchor bulb for a light).", tags=["light", "home", "office"])
def hanging_bulb(drop=0.6, lit=True):
    m = Model()
    m.add(lathe([(0, -0.02), (0.04, -0.015), (0.04, 0), (0, 0)], 24), "plastic_black")
    m.add(tube(np.array([(0, 0, -0.015), (0, 0, -drop + 0.06)]), 0.0025, 8), "plastic_black")
    m.add(lathe([(0, -drop + 0.005), (0.014, -drop + 0.005), (0.017, -drop + 0.02), (0.016, -drop + 0.06),
                 (0, -drop + 0.065)], 20), "metal_painted_black")
    bulb = [(0, 0.0), (0.012, 0.0), (0.013, 0.02), (0.03, 0.05), (0.032, 0.07), (0.022, 0.095), (0, 0.1)]
    b = lathe(bulb, 28).rx(180).moved((0, 0, -drop + 0.005))
    m.add(b, "bulb_warm" if lit else "glass_clear")
    m.anchor("bulb", (0, 0, -drop - 0.06))
    return m


@model("rug", PACK, "A rectangular rug with a border, flat on the floor.", tags=["home", "office"])
def rug(w=2.0, d=1.4, colour="#7a2420", border="#c9a66b"):
    m = Model()
    m.add(rbox_at(-w / 2, -d / 2, 0, w / 2, d / 2, 0.008, 0.003), mat("fabric_red", color=border, name="rug_border"))
    m.add(box_at(-w / 2 + 0.08, -d / 2 + 0.08, 0.0005, w / 2 - 0.08, d / 2 - 0.08, 0.0085),
          mat("fabric_red", color=colour, name="rug_field"))
    m.add(frame(w - 0.3, d - 0.3, 0.025, 0.0006, c=(0, 0, 0)).rx(90).moved((0, 0, 0.0088)),
          mat("fabric_red", color=border, name="rug_border"))
    return m


@model("floor_lamp", PACK, "A floor lamp with a fabric drum shade (anchor bulb for a light).", tags=["light", "home",
                                                                                                       "office"])
def floor_lamp(lit=True):
    m = Model()
    m.add(lathe([(0, 0), (0.16, 0), (0.16, 0.015), (0.04, 0.035), (0, 0.04)], 40), "brass")
    m.add(cylinder(0.011, 1.4, 16, z0=0.03), "brass")
    m.add(lathe([(0.2, 1.3), (0.205, 1.3), (0.16, 1.62), (0.155, 1.62)], 48), mat("fabric_beige", double=True,
                                                                                   name="lampshade"))
    m.add(capsule(0.03, 0.12, 16, c=(0, 0, 1.46)), "bulb_warm" if lit else "glass_frosted")
    m.anchor("bulb", (0, 0, 1.46))
    return m


@model("picture_frame", PACK, "A brass picture frame for the wall; the picture has UV 0..1 (material picture). Its "
       "back is on the wall at y = 0.", tags=["home", "office", "wall"])
def picture_frame(w=0.5, h=0.4):
    m = Model()
    m.add(frame(w, h, 0.045, 0.03, c=(0, -0.015, h / 2), r=0.006), "brass")
    m.add(panel(w - 0.07, h - 0.07, c=(0, -0.012, h / 2)), mat("photo", name="picture"))
    return m


@model("cardboard_box", PACK, "A cardboard shipping box with its four top flaps open (part flaps) and packing tape "
       "on the sides.", tags=["home", "mystery"])
def cardboard_box(w=0.4, d=0.3, h=0.28):
    m = Model()
    t = 0.004
    m.add(join(box_at(-w / 2, -d / 2, 0, w / 2, -d / 2 + t, h), box_at(-w / 2, d / 2 - t, 0, w / 2, d / 2, h),
               box_at(-w / 2, -d / 2, 0, -w / 2 + t, d / 2, h), box_at(w / 2 - t, -d / 2, 0, w / 2, d / 2, h),
               box_at(-w / 2, -d / 2, 0, w / 2, d / 2, t)), "cardboard")
    m.add(box_at(-w / 2, 0, -t / 2, w / 2, d / 2, t / 2).rx(118).moved((0, -d / 2, h)), "cardboard", "flaps")
    m.add(box_at(-w / 2, -d / 2, -t / 2, w / 2, 0, t / 2).rx(-118).moved((0, d / 2, h)), "cardboard", "flaps")
    m.add(box_at(-w / 2 * 0.95, -d / 2, -t / 2, 0, d / 2, t / 2).ry(112).moved((w / 2, 0, h)), "cardboard", "flaps")
    m.add(box_at(0, -d / 2, -t / 2, w / 2 * 0.95, d / 2, t / 2).ry(-112).moved((-w / 2, 0, h)), "cardboard", "flaps")
    m.add(box_at(-0.03, -d / 2 - 0.0006, 0.04, 0.03, -d / 2, h), mat("tape_yellow", color="#c9a46a", name="packing_tape"))
    return m
