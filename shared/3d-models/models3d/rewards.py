"""Rewards pack: winners' things and party things. The crown and colours match Marble Pop's 2D crown-icon (gold,
red-blue-red jewels), so a 3D winner reveal looks like the channel's 2D one."""
import math

import numpy as np

from .core import (Mesh, box_at, lathe, cylinder, sphere, torus, tube, bezier, extrude, extrude_bevel, star2d, text_mesh,
                   capsule, puff, panel)
from .shapes import rbox_at, helix_path
from .model import Model, model
from .materials import mat, TEAM

PACK = "rewards"
BRONZE = mat("brass", color="#c07a45", rough=0.3, name="bronze")


@model("trophy", PACK, "A gold two-handled trophy cup on a black plinth with a blank gold plate (UV 0..1, material "
       "trophy_plate).", tags=["winner", "marble"])
def trophy(metal="gold"):
    m = Model()
    m.add(rbox_at(-0.075, -0.075, 0, 0.075, 0.075, 0.07, 0.006), "enamel_black")
    m.add(box_at(-0.05, -0.0765, 0.018, 0.05, -0.075, 0.05), metal)
    m.add(panel(0.092, 0.026, c=(0, -0.0767, 0.034)), mat("brass", name="trophy_plate"))
    prof = [(0, 0.07), (0.05, 0.07), (0.05, 0.08), (0.03, 0.09), (0.012, 0.11), (0.01, 0.17), (0.022, 0.18),
            (0.012, 0.19), (0.02, 0.2), (0.07, 0.24), (0.085, 0.3), (0.088, 0.33), (0.092, 0.335), (0.083, 0.335),
            (0.078, 0.3), (0.064, 0.25), (0, 0.22)]
    m.add(lathe(prof, 48), metal)
    for sx in (-1, 1):
        p = bezier((sx * 0.08, 0, 0.31), (sx * 0.15, 0, 0.32), (sx * 0.14, 0, 0.22), (sx * 0.05, 0, 0.21), 16)
        m.add(tube(p, 0.008, 10), metal)
    m.add(extrude_bevel(star2d(0.022, 0.01, 5), 0.004, 0.0015).rx(90).moved((0, -0.074, 0.27)), metal)
    return m


@model("crown", PACK, "A gold crown with five points, ball tips and red-blue-red jewels: the 3D version of Marble "
       "Pop's crown-icon. Anchor head_fit is the middle of the band's bottom.", tags=["winner", "marble"])
def crown():
    m = Model()
    R, T, hb, hp, seg = 0.085, 0.006, 0.05, 0.055, 160
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)

    def top(ang):
        k = (np.cos(5 * (ang + math.pi / 2)) + 1) / 2
        return hb + hp * k ** 3

    rings_o, rings_i = [], []
    zs = np.linspace(0, 1, 7)
    for t in zs:
        z = t * top(a)
        rings_o.append(np.c_[R * np.cos(a), R * np.sin(a), z])
        rings_i.append(np.c_[(R - T) * np.cos(a), (R - T) * np.sin(a), z])
    n = seg
    v = np.concatenate(rings_o + rings_i)
    f = []
    L = len(zs)
    for r in range(L - 1):
        for i in range(n):
            j = (i + 1) % n
            a0, b0 = r * n + i, r * n + j
            f.append((a0, b0, b0 + n, a0 + n))
            ia, ib = (L + r) * n + i, (L + r) * n + j
            f.append((ia + n, ib + n, ib, ia))
    for i in range(n):
        j = (i + 1) % n
        f.append(((L - 1) * n + i, (2 * L - 1) * n + i, (2 * L - 1) * n + j, (L - 1) * n + j))
        f.append((i, j, L * n + j, L * n + i))
    m.add(Mesh(v, f), "gold")
    m.add(torus(R + 0.002, 0.006, 64, 10).moved((0, 0, 0.004)), "gold")
    m.add(torus(R + 0.001, 0.0045, 64, 10).moved((0, 0, hb * 0.82)), "gold")
    for k in range(5):
        ang = -math.pi / 2 + 2 * math.pi * k / 5
        m.add(sphere(0.0095, 14, c=((R - 0.001) * math.cos(ang), (R - 0.001) * math.sin(ang), hb + hp + 0.006)), "gold")
    for k, gem in ((0, "gem_blue"), (-1, "gem_red"), (1, "gem_red"), (2, None), (-2, None)):
        if gem is None:
            continue
        ang = -math.pi / 2 + k * 2 * math.pi / 5
        c = np.array([(R + 0.003) * math.cos(ang), (R + 0.003) * math.sin(ang), hb * 0.45])
        g = sphere(0.0105 if k == 0 else 0.009, 16).scaled((1, 0.5, 1.15)).rz(math.degrees(ang) + 90)
        m.add(g.moved(c), gem)
    m.add(torus(R - T - 0.004, 0.006, 64, 10).moved((0, 0, 0.006)), mat("felt_red", name="crown_velvet"))
    m.anchor("head_fit", (0, 0, 0))
    return m


@model("medal", PACK, "A gold winner's medal hanging from its ribbon, facing -Y (number on it: n=1; variants 2 and "
       "3 are silver and bronze).", tags=["winner", "marble"],
       variants={"silver": dict(n=2), "bronze": dict(n=3)})
def medal(n=1):
    m = Model()
    metal = {1: mat("gold"), 2: mat("silver"), 3: BRONZE}.get(n, mat("gold"))
    disc = lathe([(0, 0), (0.035, 0), (0.035, 0.004), (0.031, 0.0045), (0.03, 0.003), (0, 0.003)], 48)
    m.add(disc.rx(90).moved((0, 0.002, 0.035)), metal)
    m.add(text_mesh(str(n), 0.026, 0.0015).rx(90).moved((0, -0.0015, 0.035)), metal)
    m.add(torus(0.006, 0.0015, 16, 6).ry(90).moved((0, 0, 0.073)), metal)
    ribbon = mat("fabric_red", color=TEAM["blue"], name="medal_ribbon")
    for sx in (-1, 1):
        p = np.array([(sx * 0.004, 0, 0.075), (sx * 0.05, 0.02, 0.26)])
        from .shapes import beam
        m.add(beam(p[0], p[1], 0.024, 0.0015, up=(0, -1, 0)), ribbon)
    return m


@model("podium", PACK, "A winners' podium: 1st in the middle, 2nd on its left, 3rd on its right, with gold, silver "
       "and bronze numbers. Anchors place_1..3 are where each winner stands.", tags=["winner", "marble"])
def podium(scale=1.0):
    m = Model()
    W, D = 0.4 * scale, 0.36 * scale
    for place, x, h, metal in ((1, 0.0, 0.42, mat("gold")), (2, -W, 0.28, mat("silver")), (3, W, 0.18, BRONZE)):
        h *= scale
        m.add(rbox_at(x - W / 2 + 0.003, -D / 2, 0, x + W / 2 - 0.003, D / 2, h, 0.012 * scale), "wood_painted_white")
        m.add(box_at(x - W / 2 + 0.004, -D / 2 - 0.002, h - 0.04 * scale, x + W / 2 - 0.004, D / 2 + 0.002,
                     h - 0.025 * scale), metal)
        tm = text_mesh(str(place), 0.12 * scale, 0.01 * scale).rx(90)
        m.add(tm.moved((x, -D / 2 + 0.002, h * 0.45)), metal)
        m.anchor(f"place_{place}", (x, 0, h))
    return m


@model("star", PACK, "A puffy gold star standing up, facing -Y, like a 3D emoji.", tags=["winner", "party", "marble"])
def star(colour="gold", r=0.15):
    m = Model()
    pts = star2d(r, r * 0.48, 5)
    soft = []
    for k in range(len(pts)):
        p0, p1, p2 = pts[k - 1], pts[k], pts[(k + 1) % len(pts)]
        if k % 2 == 0:
            soft += [p1 + (p0 - p1) * 0.08, p1 * 0.985, p1 + (p2 - p1) * 0.08]
        else:
            soft.append(p1)
    m.add(puff(np.array(soft), 0.42 * r, 56).rx(90), colour)
    m.smooth = 70.0
    return m.on_floor()


@model("heart", PACK, "A puffy glossy red heart standing up, facing -Y, like a 3D emoji.", tags=["party", "love",
                                                                                               "marble"])
def heart(colour="glossy_red", size=0.3):
    m = Model()
    t = np.linspace(0, 2 * math.pi, 120, endpoint=False)
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    pts = np.c_[x, y] * size / 34
    bottom = np.argmin(pts[:, 1])
    pts[bottom] = pts[bottom] * 0.97 + pts[(bottom + 1) % len(pts)] * 0.015 + pts[bottom - 1] * 0.015
    m.add(puff(pts, 0.38 * size, 56).rx(90), colour)
    m.smooth = 70.0
    return m.on_floor()


@model("coin", PACK, "A gold coin lying flat with a raised rim and a star (stack=n piles n of them).",
       tags=["winner", "marble", "game"], variants={"stack": dict(stack=6)})
def coin(stack=1):
    m = Model()
    one = lathe([(0, 0), (0.0125, 0), (0.0125, 0.0025), (0.0115, 0.0026), (0.0112, 0.0021), (0, 0.0021)], 40)
    st = extrude(star2d(0.0065, 0.0028, 5), 0.0005, 0.0021)
    rng = np.random.default_rng(1)
    for k in range(stack):
        off = (rng.normal(0, 0.0008), rng.normal(0, 0.0008), k * 0.0025)
        m.add(one.moved(off), "gold")
        if k == stack - 1:
            m.add(st.moved(off), "gold")
    return m


@model("gem", PACK, "A cut gemstone (simplified brilliant cut) resting on its point; colour via material "
       "gem_blue / gem_red / gem_green.", tags=["winner", "game"], variants={"red": dict(material="gem_red"),
                                                                            "green": dict(material="gem_green")})
def gem(material="gem_blue", r=0.05):
    m = Model()
    n = 8
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    a2 = a + math.pi / n
    table = np.c_[0.55 * r * np.cos(a), 0.55 * r * np.sin(a), np.full(n, 0.32 * r)]
    girdle = np.c_[r * np.cos(a2), r * np.sin(a2), np.zeros(n)]
    girdle2 = np.c_[r * np.cos(a2), r * np.sin(a2), np.full(n, -0.04 * r)]
    v = np.vstack([table, girdle, girdle2, [(0, 0, -0.85 * r)], [(0, 0, 0.32 * r)]])
    culet, ctop = 3 * n, 3 * n + 1
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [(ctop, i, j), (i, n + i, j), (n + (i - 1) % n, n + i, i), (n + i, n + j, 2 * n + j, 2 * n + i),
              (2 * n + i, 2 * n + j, culet)]
    centre = v.mean(0)
    ff = []
    for face in f:
        p = v[list(face)]
        nrm = np.cross(p[1] - p[0], p[2] - p[0])
        ff.append(face if np.dot(nrm, p.mean(0) - centre) > 0 else face[::-1])
    mesh = Mesh(v, ff)
    m.add(mesh, material)
    m.smooth = 0.0
    return m.on_floor()


@model("gift_box", PACK, "A wrapped present: red box, gold ribbon cross and a bow; the lid lifts off (part lid). "
       "Matches marble-run-picture's present episode.", tags=["party", "christmas", "marble"])
def gift_box(wrap="wrap_red", ribbon="ribbon_gold", s=0.3):
    m = Model()
    h = s * 0.8
    m.add(box_at(-s / 2, -s / 2, 0, s / 2, s / 2, h - 0.04 * s), wrap, "box")
    rw = s * 0.12
    for axis in (0, 1):
        band = box_at(-rw / 2, -s / 2 - 0.002, 0, rw / 2, s / 2 + 0.002, h - 0.04 * s)
        m.add(band if axis == 0 else band.rz(90), ribbon, "box")
    m.part("lid", pivot=(0, 0, h - 0.04 * s), motion=dict(kind="slide", axis=(0, 0, 1), range=[0, 0.3], unit="m"))
    m.add(rbox_at(-s / 2 - 0.006, -s / 2 - 0.006, h - 0.07 * s, s / 2 + 0.006, s / 2 + 0.006, h, 0.004), wrap, "lid")
    for axis in (0, 1):
        band = box_at(-rw / 2, -s / 2 - 0.008, h - 0.07 * s, rw / 2, s / 2 + 0.008, h + 0.002)
        m.add(band if axis == 0 else band.rz(90), ribbon, "lid")
    for sx in (-1, 1):
        loop = torus(s * 0.11, s * 0.025, 24, 8).scaled((1, 0.6, 1)).rx(90).ry(-sx * 35)
        m.add(loop.moved((sx * s * 0.09, 0, h + s * 0.08)), ribbon, "lid")
        tail = box_at(0, -rw / 2, 0, s * 0.18, rw / 2, 0.004).ry(-25).rz(180 if sx < 0 else 0)
        m.add(tail.moved((sx * 0.01, 0, h + 0.002)), ribbon, "lid")
    m.add(sphere(s * 0.04, 12, c=(0, 0, h + s * 0.02)), ribbon, "lid")
    return m


@model("cake", PACK, "A two-tier birthday cake: sponge, pink frosting with drips, cherries and lit candles (anchors "
       "flame_1..n).", tags=["party", "birthday", "food"])
def cake(candles=5):
    m = Model()
    m.add(lathe([(0, 0), (0.17, 0), (0.17, 0.012), (0, 0.012)], 48), "ceramic_white")
    tiers = [(0.012, 0.13, 0.1), (0.112, 0.085, 0.08)]
    for z0, r, h in tiers:
        m.add(lathe([(0, z0), (r, z0), (r, z0 + h * 0.8), (0, z0 + h * 0.8)], 48), "cake_sponge")
        m.add(lathe([(0, z0 + h * 0.75), (r + 0.004, z0 + h * 0.75), (r + 0.006, z0 + h - 0.004), (r - 0.004, z0 + h),
                     (0, z0 + h)], 48), "frosting_pink")
        nd = 14
        for k in range(nd):
            a = 2 * math.pi * k / nd + 0.1
            L = 0.02 + 0.025 * ((k * 7) % 5) / 5
            d = capsule(0.008, L + 0.016, 10).moved(((r + 0.002) * math.cos(a), (r + 0.002) * math.sin(a),
                                                     z0 + h * 0.8 - L / 2))
            m.add(d, "frosting_pink")
        m.add(torus(r - 0.004, 0.009, 48, 8).moved((0, 0, z0)), "frosting_white")
    top = 0.192
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.add(sphere(0.012, 12, c=(0.06 * math.cos(a), 0.06 * math.sin(a), top + 0.01)), "cherry_red")
    for k in range(candles):
        a = 2 * math.pi * k / candles + 0.3
        c = (0.03 * math.cos(a), 0.03 * math.sin(a), top)
        m.add(cylinder(0.0045, 0.06, 12).moved(c), mat("wax_white", color=["#f6a6c4", "#8fc8ff", "#fddd27",
                                                                           "#38dd45", "#f98619"][k % 5],
                                                      name=f"candle_{k % 5}"))
        flame = lathe([(0, 0), (0.004, 0.004), (0.0035, 0.01), (0, 0.018)], 10).moved((c[0], c[1], top + 0.064))
        m.add(flame, mat("bulb_warm", color="#ffb347", name="flame"))
        m.anchor(f"flame_{k + 1}", (c[0], c[1], top + 0.072))
    return m


@model("balloon", PACK, "A party balloon on a curly string; its origin is the end of the string (team colour via "
       "colour).", tags=["party", "birthday", "marble"], variants={"blue": dict(colour="blue"),
                                                                     "yellow": dict(colour="yellow")})
def balloon(colour="red"):
    m = Model()
    c = TEAM.get(colour, colour)
    mt = mat("balloon_red", color=c, name=f"balloon_{colour}")
    prof = [(0, 0.0), (0.006, 0.0), (0.01, 0.012), (0.06, 0.05), (0.13, 0.13), (0.15, 0.22), (0.13, 0.31),
            (0.08, 0.37), (0, 0.385)]
    z0 = 0.9
    m.add(lathe(prof, 40).moved((0, 0, z0)), mt)
    m.add(lathe([(0, -0.012), (0.009, -0.01), (0.007, 0.0), (0, 0.002)], 12).moved((0, 0, z0)), mt)
    p = helix_path(0.012, 0.06, 14, 12, c=(0, 0, 0.02))
    p[:, 2] = np.linspace(0.0, z0 - 0.012, len(p))
    m.add(tube(p, 0.0012, 5), "white_matte")
    m.smooth = 60.0
    return m


@model("party_hat", PACK, "A striped cone party hat with a pompom.", tags=["party", "birthday"])
def party_hat():
    m = Model()
    m.add(lathe([(0, 0), (0.075, 0), (0.0, 0.2)], 40), mat("wrap_blue", name="party_hat_blue"))
    for k in range(4):
        z0, z1 = 0.02 + k * 0.045, 0.04 + k * 0.045
        r0, r1 = 0.075 * (1 - z0 / 0.2) + 0.0008, 0.075 * (1 - z1 / 0.2) + 0.0008
        m.add(lathe([(r0, z0), (r1, z1)], 40), "plastic_yellow")
    m.add(sphere(0.022, 16, c=(0, 0, 0.21)), mat("fabric_red", color="#f959aa", name="pompom"))
    return m
