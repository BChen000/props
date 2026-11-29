"""Street pack: a city street at night or by day, for noir scenes, stories and marble courses alike."""
import math

import numpy as np

from .core import (Mesh, join, box_at, lathe, cylinder, torus, tube, bezier, loft, rrect, extrude, extrude_bevel, panel, tube_ring,
                   text_mesh, rotz, capsule)
from .shapes import rbox_at, pull_handle, beam
from .model import Model, model
from .materials import mat

PACK = "street"


@model("street_lamp", PACK, "A cast-iron street lamp, about 3.5 m tall, with a four-sided glass lantern (anchor "
       "light; lit=False for daytime).", tags=["night", "noir", "light"])
def street_lamp(lit=True, iron="metal_painted_black"):
    m = Model()
    m.add(lathe([(0, 0), (0.17, 0), (0.17, 0.05), (0.14, 0.08), (0.12, 0.25), (0.09, 0.3), (0.075, 0.42), (0.06, 0.45),
                 (0, 0.45)], 8, phase=math.pi / 8), iron)
    flutes = lathe([(0, 0.44), (0.055, 0.44), (0.05, 0.5), (0.045, 2.8), (0.05, 2.85), (0.065, 2.9), (0.06, 2.95),
                    (0, 2.95)], 16)
    m.add(flutes, iron)
    for r_, z in ((0.07, 1.0), (0.068, 2.0)):
        m.add(torus(r_ - 0.02, 0.012, 24, 8).moved((0, 0, z)), iron)
    m.add(lathe([(0, 2.94), (0.13, 2.94), (0.13, 2.97), (0, 2.98)], 4, phase=math.pi / 4), iron)
    # lantern: a tapered glass box under a hipped roof
    zb, zt = 2.98, 3.28
    for k in range(4):
        a = math.radians(45 + 90 * k)
        pb = (0.1 * math.cos(a) * 1.414, 0.1 * math.sin(a) * 1.414, zb)
        pt = (0.14 * math.cos(a) * 1.414, 0.14 * math.sin(a) * 1.414, zt)
        m.add(tube(np.array([pb, pt]), 0.009, 6), iron)
    glass = loft([np.c_[rrect(0.098, 0.098, 0.002, 1), np.full(8, zb)], np.c_[rrect(0.138, 0.138, 0.002, 1), np.full(8, zt)]])
    m.add(glass, "glass_frosted" if not lit else mat("glass_frosted", glass=0.6, emit=1.2, color="#ffe8b8",
                                                    name="lantern_glass_lit"))
    roof = lathe([(0, zt + 0.17), (0.0, zt + 0.17), (0.2, zt + 0.02), (0.2, zt), (0, zt)][::-1], 4, phase=math.pi / 4)
    m.add(roof, iron)
    m.add(lathe([(0, zt + 0.16), (0.025, zt + 0.16), (0.03, zt + 0.2), (0.012, zt + 0.25), (0, zt + 0.27)], 12), iron)
    m.add(capsule(0.035, 0.11, 16, c=(0, 0, zb + 0.13)), "bulb_warm" if lit else "glass_clear")
    m.anchor("light", (0, 0, zb + 0.13))
    return m


@model("fire_hydrant", PACK, "A red fire hydrant with two side nozzles and a chain.", tags=["street"])
def fire_hydrant(paint="metal_painted_red"):
    m = Model()
    m.add(lathe([(0, 0), (0.15, 0), (0.15, 0.03), (0.11, 0.05), (0.1, 0.08), (0.095, 0.5), (0.11, 0.52), (0.11, 0.55),
                 (0.09, 0.57), (0.085, 0.64), (0.06, 0.69), (0.025, 0.71), (0, 0.71)], 32), paint)
    m.add(lathe([(0, 0.7), (0.03, 0.7), (0.03, 0.75), (0, 0.76)], 5), paint)
    for k in range(6):
        a = math.radians(30 + 60 * k)
        m.add(cylinder(0.012, 0.03, 8).moved((0.13 * math.cos(a), 0.13 * math.sin(a), 0.02)), "steel")
    for sx in (-1, 1):
        noz = lathe([(0, 0), (0.05, 0), (0.05, 0.06), (0.058, 0.07), (0.058, 0.09), (0.05, 0.1), (0.05, 0.12),
                     (0, 0.12)], 24)
        m.add(noz.ry(90 * sx).moved((0, 0, 0.42)), paint)
        m.add(lathe([(0, 0), (0.035, 0), (0.035, 0.02), (0, 0.02)], 5).ry(90 * sx).moved((sx * 0.12, 0, 0.42)), paint)
    front = lathe([(0, 0), (0.06, 0), (0.06, 0.08), (0.07, 0.09), (0.07, 0.11), (0, 0.11)], 24).rx(90)
    m.add(front.moved((0, -0.0, 0.33)), paint)
    m.add(lathe([(0, 0), (0.045, 0), (0.045, 0.025), (0, 0.025)], 5).rx(90).moved((0, -0.11, 0.33)), paint)
    links = [torus(0.008, 0.0018, 10, 5).scaled((1.4, 1, 1)).rx(90 * (k % 2)).moved((0.08 + 0.004 * k, -0.06 - 0.01 * k,
                                                                                   0.33 - 0.012 * k)) for k in range(6)]
    m.add(join(*links), "steel")
    return m


@model("mailbox", PACK, "A blue street mailbox with a rounded top and a pull-down slot handle (no postal marks).",
       tags=["street"])
def mailbox(paint="metal_painted_grey"):
    m = Model()
    blue = mat("metal_painted_grey", color="#1f4a8a", name="mailbox_blue")
    W, D = 0.46, 0.5
    a = np.radians(np.linspace(0, 180, 25))
    prof = np.vstack([[(W / 2, 0)], np.c_[W / 2 * np.cos(a), 0.72 + W / 2 * 0.55 * np.sin(a)], [(-W / 2, 0)]])
    body = extrude_bevel(prof, D, 0.01).rx(90).moved((0, D / 2, 0.32))
    m.add(body, blue)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(box_at(sx * 0.2 - 0.02, sy * 0.2 - 0.02, 0, sx * 0.2 + 0.02, sy * 0.2 + 0.02, 0.34), blue)
    m.add(rbox_at(-0.15, -D / 2 - 0.03, 0.85, 0.15, -D / 2 + 0.01, 0.92, 0.008), blue)
    m.add(pull_handle(0.12, 0.022, 0.006, c=(0, -D / 2 - 0.03, 0.89)), "chrome")
    m.add(panel(0.26, 0.18, c=(0, -D / 2 - 0.001, 0.62)), mat("paper", name="mailbox_decal"))
    return m


@model("park_bench", PACK, "A park bench: cast-iron sides and wooden slats, seats three.", tags=["street", "park"])
def park_bench(wood="wood_oak", iron="metal_painted_black"):
    m = Model()
    L = 1.6
    side = np.array([(-0.26, 0.0), (-0.2, 0.0), (-0.18, 0.38), (0.18, 0.38), (0.22, 0.0), (0.28, 0.0), (0.24, 0.42),
                     (0.27, 0.43), (0.33, 0.85), (0.28, 0.86), (0.22, 0.46), (-0.22, 0.46), (-0.26, 0.62),
                     (-0.3, 0.62), (-0.27, 0.42)])
    for sx in (-1, 1):
        s = extrude(side, 0.04, -0.02)
        s = Mesh(np.c_[s.v[:, 2] + sx * (L / 2 - 0.1), s.v[:, 0], s.v[:, 1]], s.f)
        s = s if s.volume() > 0 else s.flipped()
        m.add(s, iron)
    for k in range(4):
        y = -0.22 + k * 0.125
        m.add(rbox_at(-L / 2, y, 0.43, L / 2, y + 0.1, 0.465, 0.008), wood)
    for k in range(3):
        z = 0.52 + k * 0.11
        y = 0.24 + (z - 0.46) * 0.15
        m.add(rbox_at(-L / 2, y, z, L / 2, y + 0.028, z + 0.085, 0.008).rx(-12, about=(0, y, z)), wood)
    return m


@model("trash_can", PACK, "A ribbed steel trash can with a lid.", tags=["street", "alley"])
def trash_can():
    m = Model()
    prof = [(0, 0.01), (0.2, 0.01), (0.205, 0.0), (0.215, 0.0)]
    for k in range(5):
        z0 = 0.04 + k * 0.13
        prof += [(0.215 + 0.004 * k, z0), (0.228 + 0.004 * k, z0 + 0.02), (0.215 + 0.004 * k, z0 + 0.04)]
    prof += [(0.24, 0.72), (0.245, 0.73), (0, 0.73)]
    m.add(lathe(prof, 40), "steel_brushed", "can")
    m.part("lid", pivot=(0, 0, 0.73), motion=dict(kind="slide", axis=(0, 0, 1), range=[0, 0.4], unit="m"))
    m.add(lathe([(0, 0.725), (0.255, 0.725), (0.255, 0.745), (0.2, 0.78), (0.08, 0.8), (0, 0.805)], 40), "steel_brushed", "lid")
    m.add(tube(np.array([(-0.06, 0, 0.8), (-0.05, 0, 0.84), (0.05, 0, 0.84), (0.06, 0, 0.8)]), 0.008, 8), "steel", "lid")
    for sx in (-1, 1):
        m.add(tube(bezier((sx * 0.24, -0.05, 0.62), (sx * 0.29, -0.05, 0.62), (sx * 0.29, 0.05, 0.62),
                          (sx * 0.24, 0.05, 0.62), 10), 0.008, 8), "steel", "can")
    return m


@model("phone_booth", PACK, "A dark green glass phone booth with a TELEPHONE sign and a wall phone inside; the door "
       "swings open (part door).", tags=["street", "noir"])
def phone_booth(paint="metal_painted_green"):
    m = Model()
    W, H = 0.9, 2.3
    m.add(rbox_at(-W / 2 - 0.03, -W / 2 - 0.03, 0, W / 2 + 0.03, W / 2 + 0.03, 0.08, 0.01), "concrete", "body")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(box_at(sx * W / 2 - 0.04, sy * W / 2 - 0.04, 0.08, sx * W / 2 + 0.04, sy * W / 2 + 0.04, H), paint, "body")
    m.add(rbox_at(-W / 2 - 0.06, -W / 2 - 0.06, H, W / 2 + 0.06, W / 2 + 0.06, H + 0.12, 0.015), paint, "body")
    m.add(lathe([(0, H + 0.12), (0.62, H + 0.12), (0.0, H + 0.26)], 4, phase=math.pi / 4), paint, "body")
    for k, (axis, s) in enumerate((("y", 1), ("x", -1), ("x", 1))):
        if axis == "y":
            pane = box_at(-W / 2 + 0.04, W / 2 - 0.01, 0.15, W / 2 - 0.04, W / 2 + 0.0, H - 0.2)
        else:
            pane = box_at(s * W / 2 - 0.005, -W / 2 + 0.04, 0.15, s * W / 2 + 0.005, W / 2 - 0.04, H - 0.2)
        m.add(pane, "glass_clear", "body")
        for z in (0.8, 1.35):
            bar = box_at(-W / 2 + 0.04, W / 2 - 0.02, z, W / 2 - 0.04, W / 2 + 0.01, z + 0.03) if axis == "y" else \
                box_at(s * W / 2 - 0.015, -W / 2 + 0.04, z, s * W / 2 + 0.015, W / 2 - 0.04, z + 0.03)
            m.add(bar, paint, "body")
    for sy in (-1, 1):
        sign = box_at(-W / 2 + 0.08, -0.012, H + 0.015, W / 2 - 0.08, 0.012, H + 0.105).moved((0, sy * (W / 2 + 0.06), 0))
        m.add(sign, mat("ceramic_white", emit=0.6, name="booth_sign"), "body")
        tm = text_mesh("TELEPHONE", 0.055, 0.003).rx(90)
        if sy > 0:
            tm = tm.rz(180)
        m.add(tm.moved((0, sy * (W / 2 + 0.072), H + 0.06)), "ink_black", "body")
    m.part("door", pivot=(-W / 2 + 0.04, -W / 2, 0), motion=dict(kind="rotate", axis=(0, 0, -1), range=[0, 95], unit="deg"))
    m.add(join(box_at(-W / 2 + 0.04, -W / 2 - 0.02, 0.1, -W / 2 + 0.08, -W / 2 + 0.02, H - 0.05),
               box_at(W / 2 - 0.08, -W / 2 - 0.02, 0.1, W / 2 - 0.04, -W / 2 + 0.02, H - 0.05),
               box_at(-W / 2 + 0.04, -W / 2 - 0.02, 0.1, W / 2 - 0.04, -W / 2 + 0.02, 0.16),
               box_at(-W / 2 + 0.04, -W / 2 - 0.02, H - 0.11, W / 2 - 0.04, -W / 2 + 0.02, H - 0.05)), paint, "door")
    m.add(box_at(-W / 2 + 0.08, -W / 2 - 0.004, 0.16, W / 2 - 0.08, -W / 2 + 0.004, H - 0.11), "glass_clear", "door")
    m.add(pull_handle(0.18, 0.04, 0.009, c=(0, 0, 0)).ry(90).moved((W / 2 - 0.12, -W / 2 - 0.02, 1.1)), "chrome", "door")
    m.add(rbox_at(-0.1, W / 2 - 0.12, 1.25, 0.1, W / 2 - 0.04, 1.6, 0.01), "metal_painted_black", "body")
    m.add(capsule(0.025, 0.2, 12).moved((0.06, W / 2 - 0.14, 1.45)), "bakelite_black", "body")
    return m


@model("manhole", PACK, "A cast-iron manhole cover set in the road (flat, at z = 0).", tags=["street", "road"])
def manhole():
    m = Model()
    m.add(tube_ring(0.36, 0.31, 0.01, 64), "iron_dark")
    m.add(cylinder(0.31, 0.006, 64), "iron_dark")
    bars = []
    for k in range(-7, 8):
        x = k * 0.04
        L = math.sqrt(max(0.3 ** 2 - x * x, 0))
        bars.append(box_at(x - 0.006, -L, 0.006, x + 0.006, L, 0.012))
        bars.append(box_at(-L, x - 0.006, 0.006, L, x + 0.006, 0.012))
    m.add(join(*bars), "iron_dark")
    m.add(torus(0.2, 0.008, 48, 6).moved((0, 0, 0.008)), "iron_dark")
    return m


@model("brick_wall", PACK, "A brick wall segment (w x h metres) in running bond, bricks of three slightly different "
       "reds over mortar; its face is at y = 0 facing -Y.", tags=["street", "alley", "wall"])
def brick_wall(w=2.0, h=1.5, seed=1):
    rng = np.random.default_rng(seed)
    m = Model()
    m.add(box_at(-w / 2, 0.0, 0.0, w / 2, 0.1, h), "mortar")
    bl, bh, gap = 0.215, 0.065, 0.01
    reds = [mat("brick", color=c, name=f"brick_{i}") for i, c in enumerate(("#9a4a36", "#8a3f2e", "#a8563e"))]
    groups = {r.name: [] for r in reds}
    row = 0
    z = 0.0
    while z + bh <= h + 1e-6:
        off = (bl + gap) / 2 if row % 2 else 0.0
        x = -w / 2 - off
        while x < w / 2:
            x0, x1 = max(x, -w / 2), min(x + bl, w / 2)
            if x1 - x0 > 0.02:
                r = reds[rng.integers(3)]
                groups[r.name].append(rbox_at(x0, -0.012 - rng.uniform(0, 0.003), z + gap / 2, x1, 0.02,
                                              z + bh + gap / 2, 0.004, 2))
            x += bl + gap
        z += bh + gap
        row += 1
    for r in reds:
        m.add(join(*groups[r.name]), r)
    return m


@model("traffic_cone", PACK, "An orange traffic cone with white reflective bands.", tags=["street", "road"])
def traffic_cone():
    m = Model()
    orange = mat("plastic_red", color="#ff6a1a", name="cone_orange")
    m.add(rbox_at(-0.19, -0.19, 0, 0.19, 0.19, 0.03, 0.03), orange)
    m.add(lathe([(0, 0.03), (0.15, 0.03), (0.03, 0.7), (0.02, 0.71), (0, 0.71)], 32), orange)
    for z0, z1 in ((0.38, 0.47), (0.53, 0.59)):
        r0, r1 = 0.15 - 0.12 * (z0 - 0.03) / 0.67 + 0.0015, 0.15 - 0.12 * (z1 - 0.03) / 0.67 + 0.0015
        m.add(lathe([(r0, z0), (r1, z1)], 32), mat("white_matte", rough=0.25, name="reflective_white"))
    return m


@model("sawhorse_barrier", PACK, "A road barrier: an orange-and-white striped board on two A-frame legs.",
       tags=["street", "road", "crime scene"])
def sawhorse_barrier(L=1.2):
    m = Model()
    for sx in (-1, 1):
        x = sx * (L / 2 - 0.12)
        for sy in (-1, 1):
            m.add(beam((x, sy * 0.28, 0), (x, sy * 0.02, 0.95), 0.05, 0.03, up=(1, 0, 0)), "wood_painted_white")
    m.add(box_at(-L / 2, -0.06, 0.78, L / 2, -0.04, 0.95), "wood_painted_white")
    n = 6
    orange = mat("plastic_red", color="#ff6a1a", rough=0.4, name="barrier_orange")
    for k in range(n):
        x0 = -L / 2 + k * L / n
        poly = np.array([(x0, 0.78), (x0 + L / n / 2, 0.78), (x0 + L / n / 2 + 0.085, 0.95), (x0 + 0.085, 0.95)])
        poly[:, 0] = np.clip(poly[:, 0], -L / 2, L / 2)
        s = extrude(poly, 0.002).rx(90).moved((0, -0.06, 0))
        m.add(s, orange)
    return m


@model("street_sign", PACK, "A street-name sign: two crossed blades on a post, each with UV 0..1 (materials "
       "sign_a, sign_b) for the names.", tags=["street"])
def street_sign():
    m = Model()
    m.add(cylinder(0.03, 2.6, 16), "metal_painted_green")
    green = mat("metal_painted_green", color="#1c6b3e", name="sign_green")
    m.add(box_at(-0.45, -0.01, 2.42, 0.45, 0.01, 2.56), green)
    m.add(panel(0.86, 0.11, c=(0, -0.0105, 2.49)), mat("paper", name="sign_a"))
    m.add(box_at(-0.01, -0.45, 2.27, 0.01, 0.45, 2.41), green)
    m.add(panel(0.86, 0.11).rz(90).moved((0.0105, 0, 2.34)), mat("paper", name="sign_b"))
    return m


@model("newspaper", PACK, "A folded newspaper lying flat; the front page has UV 0..1 (material front_page).",
       tags=["street", "desk", "noir"])
def newspaper():
    m = Model()
    w, d = 0.3, 0.42
    m.add(rbox_at(-w / 2, -d / 2, 0, w / 2, d / 2, 0.008, 0.003), mat("paper", color="#e9e4d6", name="newsprint"))
    m.add(panel(w - 0.01, d - 0.01, c=(0, 0, 0.0082), facing="+z"), mat("paper", color="#e9e4d6", name="front_page"))
    return m


@model("wall_poster", PACK, "A paper poster on a wall with one corner peeling; UV 0..1 (material poster). Its back "
       "is on the wall at y = 0.", tags=["street", "wall", "noir"])
def wall_poster(w=0.6, h=0.85):
    m = Model()
    nx, nz = 8, 10
    v, f, uv = [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            u, t = i / nx, j / nz
            peel = max(0.0, (u - 0.75) / 0.25) * max(0.0, (t - 0.8) / 0.2)
            v.append((-w / 2 + u * w, -0.001 - 0.06 * peel ** 1.5, t * h))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + 1, a + nx + 2, a + nx + 1))
            uv.append([(i / nx, j / nz), ((i + 1) / nx, j / nz), ((i + 1) / nx, (j + 1) / nz), (i / nx, (j + 1) / nz)])
    m.add(Mesh(np.array(v), f, uv), mat("paper", name="poster"))
    return m


@model("wooden_crate", PACK, "A slatted wooden shipping crate.", tags=["street", "docks", "warehouse"])
def wooden_crate(s=0.6):
    m = Model()
    t = 0.022
    m.add(box_at(-s / 2 + 0.01, -s / 2 + 0.01, 0.01, s / 2 - 0.01, s / 2 - 0.01, s - 0.01), "wood_dark")
    slats = []
    for face in range(4):
        R = rotz(math.radians(90 * face))
        for k in range(5):
            z = 0.02 + k * (s - 0.04) / 5
            slats.append(box_at(-s / 2, -s / 2 - 0.0, z, s / 2, -s / 2 + t, z + (s - 0.04) / 5 - 0.012).rotated(R))
        for sx in (-1, 1):
            slats.append(box_at(sx * s / 2 - (0.06 if sx > 0 else 0), -s / 2 - 0.012, 0, sx * s / 2 + (0.06 if sx < 0 else 0),
                                -s / 2 + 0.002, s).rotated(R))
    m.add(join(*slats), "wood_pine")
    m.add(box_at(-s / 2, -s / 2, s - t, s / 2, s / 2, s), "wood_pine")
    return m


@model("barrel", PACK, "A wooden barrel with iron hoops.", tags=["street", "docks", "warehouse"])
def barrel():
    m = Model()
    prof = [(0, 0.0)]
    for k in range(13):
        z = 0.85 * k / 12
        r = 0.25 + 0.05 * math.sin(math.pi * z / 0.85)
        prof.append((r, z))
    prof.append((0, 0.85))
    m.add(lathe(prof, 36), "wood_oak")
    for z in (0.08, 0.25, 0.6, 0.77):
        r = 0.25 + 0.05 * math.sin(math.pi * z / 0.85) + 0.002
        m.add(lathe([(r, z - 0.02), (r + 0.004, z - 0.018), (r + 0.004, z + 0.018), (r, z + 0.02)], 36), "iron_dark")
    m.add(cylinder(0.245, 0.002, 36, z0=0.85 - 0.012), "wood_dark")
    return m
