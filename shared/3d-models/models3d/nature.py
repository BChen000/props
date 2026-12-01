"""Nature pack: trees, rocks and plants with a seed for endless variations, plus clouds."""
import math

import numpy as np

from .core import (Mesh, join, lathe, cylinder, sphere, torus, tube, bezier, extrude, icosphere, jitter, loft,
                   weld, rot_between)
from .model import Model, model
from .materials import mat

PACK = "nature"


def _blob(r, seed, rough=0.12, subdiv=2, squash=(1, 1, 1)):
    rng = np.random.default_rng(seed)
    m = icosphere(1.0, subdiv)
    n = m.v / np.linalg.norm(m.v, axis=1, keepdims=True)
    k = rng.normal(0, 1, (6, 3))
    disp = np.zeros(len(n))
    for i in range(6):
        disp += np.sin(n @ k[i] * (1.5 + i * 0.6) + rng.uniform(0, 6.28)) / (1 + i * 0.7)
    m.v = n * (1 + rough * disp / 2.5)[:, None] * r * np.asarray(squash)
    return m


@model("tree_round", PACK, "A cartoon broadleaf tree: a tapered trunk with two branches and a lumpy canopy of "
       "leaf clusters (seed varies it; about 3.3 m).", tags=["park", "garden", "outdoor"],
       variants={"b": dict(seed=7)})
def tree_round(seed=1, height=3.2):
    rng = np.random.default_rng(seed)
    m = Model()
    s = height / 3.2
    trunk = lathe([(0, 0), (0.17, 0), (0.12, 0.15), (0.1, 1.2), (0.085, 1.9), (0, 2.0)], 14)
    m.add(jitter(trunk, 0.006, seed).scaled(s), "bark")
    for k in range(2):
        a = rng.uniform(0, 2 * math.pi)
        p0 = (0, 0, 1.2 + 0.25 * k)
        p1 = (0.45 * math.cos(a), 0.45 * math.sin(a), 1.85 + 0.2 * k)
        m.add(tube(bezier(p0, (p0[0], p0[1], p0[2] + 0.3), (p1[0] * 0.6, p1[1] * 0.6, p1[2] - 0.1), p1, 8), 0.045, 8,
                   scale=np.linspace(1, 0.5, 8)).scaled(s), "bark")
    blobs = [((0, 0, 2.3), 0.85), ((0.5, 0.2, 2.05), 0.6), ((-0.45, -0.25, 2.1), 0.62), ((0.1, -0.5, 2.15), 0.55),
             ((-0.15, 0.45, 2.2), 0.6), ((0.05, 0.05, 2.75), 0.6)]
    greens = [mat("leaf_green"), mat("leaf_dark"), mat("leaf_green", color="#5fae46", name="leaf_light")]
    for i, (c, r) in enumerate(blobs):
        r = r * rng.uniform(0.85, 1.15)
        c = np.array(c) + rng.normal(0, 0.06, 3)
        m.add(_blob(r, seed * 10 + i, 0.16).moved(c).scaled(s), greens[i % 3])
    return m


@model("tree_pine", PACK, "A cartoon pine tree: stacked jagged cones of needles on a short trunk (seed varies it; "
       "about 3.4 m).", tags=["park", "forest", "outdoor", "winter"], variants={"b": dict(seed=5, height=2.6)})
def tree_pine(seed=1, height=3.5):
    rng = np.random.default_rng(seed)
    m = Model()
    s = height / 3.5
    m.add(lathe([(0, 0), (0.13, 0), (0.1, 0.5), (0.05, 3.3), (0, 3.4)], 12).scaled(s), "bark")
    tiers = [(0.45, 1.25, 1.1), (1.05, 1.0, 0.95), (1.6, 0.78, 0.85), (2.1, 0.56, 0.75), (2.55, 0.36, 0.7)]
    for i, (z, r, h) in enumerate(tiers):
        n = 14
        a = np.linspace(0, 2 * math.pi, n * 2, endpoint=False)
        ring_lo = np.c_[np.where(np.arange(2 * n) % 2 == 0, r, r * 0.8)[:, None] * np.c_[np.cos(a), np.sin(a)],
                        z + rng.uniform(-0.03, 0.03, 2 * n)]
        ring_mid = np.c_[r * 0.55 * np.c_[np.cos(a + 0.2), np.sin(a + 0.2)], np.full(2 * n, z + h * 0.45)]
        cone = loft([ring_lo, ring_mid, np.c_[np.zeros((2 * n, 2)) + 0.0, np.full(2 * n, z + h)]], True, False)
        cone = jitter(weld(cone, 1e-6), 0.025, seed * 7 + i, keep_z0=False)
        m.add(cone.scaled(s), "pine_needles" if i % 2 == 0 else mat("pine_needles", color="#356b44", name="pine_light"))
    return m


@model("bush", PACK, "A round leafy bush made of a few lumpy clusters (seed varies it).", tags=["park", "garden",
                                                                                              "outdoor"])
def bush(seed=1, size=0.9):
    rng = np.random.default_rng(seed)
    m = Model()
    for i in range(5):
        a = 2 * math.pi * i / 5 + rng.uniform(-0.3, 0.3)
        r = size * rng.uniform(0.28, 0.38)
        c = (size * 0.25 * math.cos(a), size * 0.25 * math.sin(a), r * 0.75)
        m.add(_blob(r, seed * 13 + i, 0.18).moved(c), "leaf_dark" if i % 2 else "leaf_green")
    m.add(_blob(size * 0.38, seed * 13 + 9, 0.18).moved((0, 0, size * 0.42)), "leaf_green")
    return m.on_floor()


@model("rock", PACK, "A boulder with a flat bottom (seed and size vary it).", tags=["outdoor", "park", "desert"],
       variants={"b": dict(seed=4, size=0.5), "c": dict(seed=9, size=1.2)})
def rock(seed=2, size=0.8):
    m = Model()
    b = _blob(size / 2, seed, 0.28, 2, squash=(1.15, 0.9, 0.7))
    b.v[:, 2] = np.maximum(b.v[:, 2], -size * 0.18)
    m.add(b, mat("stone_grey"))
    m.smooth = 25.0
    return m.on_floor()


@model("grass_tuft", PACK, "A tuft of curved grass blades.", tags=["park", "garden", "outdoor"])
def grass_tuft(seed=1, blades=18):
    rng = np.random.default_rng(seed)
    m = Model()
    for k in range(blades):
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(0, 0.04)
        h = rng.uniform(0.12, 0.26)
        lean = rng.uniform(0.15, 0.6)
        n = 6
        v = []
        for j in range(n + 1):
            t = j / n
            w = 0.007 * (1 - t) + 0.0005
            x = r0 + lean * h * t ** 2
            v += [(x, -w, h * t), (x, w, h * t)]
        f = [(2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1) for j in range(n)]
        blade = Mesh(np.array(v), f).rz(math.degrees(a))
        m.add(blade, mat("grass", double=True, name="grass_blade"))
    return m


@model("flower", PACK, "A single flower: stem, two leaves, petals and a centre (petal colour via colour).",
       tags=["garden", "park"])
def flower(colour="petal_red"):
    m = Model()
    stem = bezier((0, 0, 0), (0.01, 0, 0.12), (-0.01, 0, 0.22), (0.0, 0.01, 0.3), 12)
    m.add(tube(stem, 0.0035, 8), "leaf_dark")
    leaf = np.array([(0, 0), (0.015, 0.02), (0.012, 0.05), (0, 0.065), (-0.012, 0.05), (-0.015, 0.02)])
    for sx, z in ((1, 0.08), (-1, 0.14)):
        lm = extrude(leaf, 0.0015).rx(90 - 50).rz(90 * sx).moved((0, 0, z))
        m.add(lm, "leaf_green")
    petal = np.array([(0, 0), (0.014, 0.012), (0.016, 0.03), (0.008, 0.042), (0, 0.045), (-0.008, 0.042),
                      (-0.016, 0.03), (-0.014, 0.012)])
    head = (0.0, 0.01, 0.3)
    for k in range(8):
        p = extrude(petal, 0.0015).rx(-15).rz(45 * k).moved(head)
        m.add(p, colour)
    m.add(sphere(0.011, 12, c=(0, 0.01, 0.302)).scaled((1, 1, 0.6), about=(0, 0.01, 0.302)), "petal_yellow")
    return m


@model("mushroom", PACK, "A red-capped toadstool with white spots.", tags=["forest", "garden"])
def mushroom():
    m = Model()
    m.add(lathe([(0, 0), (0.035, 0), (0.03, 0.04), (0.026, 0.11), (0.024, 0.13), (0, 0.13)], 20), "white_matte")
    cap = lathe([(0, 0.1), (0.04, 0.1), (0.085, 0.115), (0.095, 0.13), (0.085, 0.16), (0.055, 0.19), (0.0, 0.2)], 32)
    m.add(cap, "mushroom_red")
    rng = np.random.default_rng(3)
    top_r = np.array([0.0, 0.055, 0.085, 0.095])
    top_z = np.array([0.2, 0.19, 0.16, 0.13])
    spots = []
    for k in range(9):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.012, 0.075)
        z = float(np.interp(r, top_r, top_z))
        dz = (np.interp(r + 0.002, top_r, top_z) - np.interp(r - 0.002, top_r, top_z)) / 0.004
        nrm = np.array([-dz * math.cos(a), -dz * math.sin(a), 1.0])
        nrm /= np.linalg.norm(nrm)
        d = cylinder(0.008 + 0.005 * rng.random(), 0.0025, 14, z0=-0.001).rotated(rot_between((0, 0, 1), nrm))
        spots.append(d.moved((r * math.cos(a), r * math.sin(a), z)))
    m.add(join(*spots), "white_matte")
    return m


@model("cloud", PACK, "A puffy cartoon cloud with a flat underside (about 2.5 m wide; origin under its middle).",
       tags=["sky", "outdoor"])
def cloud():
    m = Model()
    parts = []
    for c, r in (((0, 0, 0.45), 0.55), ((0.6, 0.05, 0.35), 0.42), ((-0.6, -0.05, 0.33), 0.4), ((0.25, -0.2, 0.62), 0.4),
                 ((-0.25, 0.15, 0.6), 0.42), ((1.0, 0, 0.25), 0.28), ((-1.0, 0, 0.24), 0.27)):
        b = sphere(r, 24, 12, c=c)
        b.v[:, 2] = np.maximum(b.v[:, 2], 0.0)
        parts.append(b)
    m.add(join(*parts), "cloud_white")
    m.smooth = 60.0
    return m


@model("log", PACK, "A cut log lying on the ground: bark around, pale rings on the ends.", tags=["forest", "outdoor"])
def log(L=1.2, r=0.16):
    m = Model()
    bark = jitter(cylinder(r, L, 18, z0=-L / 2), 0.006, 3).ry(90).moved((0, 0, r))
    m.add(bark, "bark")
    for sx in (-1, 1):
        m.add(cylinder(r * 0.93, 0.004, 18, z0=0).ry(90 * sx).moved((sx * L / 2, 0, r)), "wood_pine")
        for rr in (0.35, 0.6, 0.82):
            m.add(torus(r * rr, 0.0025, 24, 4).ry(90).moved((sx * (L / 2 + 0.004), 0, r)), "wood_oak")
    return m
