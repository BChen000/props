"""Shared body for path designs: a design module sets its SETTINGS (T, tile_pos(k), tile_shape(k, inset),
PILLAR, HEADING, jar and camera values) and calls install(globals()); this fills in the design interface
(camera, land, feeder, catcher jar, build_mesh, spill, pan ...) the same way thin.py does it by hand.

Design settings read here:
  T, tile_pos(k) -> (x, y_top, z) for k = 0..T-1 (k = -1 and T are only used for directions)
  tile_shape(k, inset) -> outline polygon (x, z) of tile k, for MK.prism
  TILE_TH, BEVEL, PILLAR ("rod", "column" or "none"), ROD_R, TILE_RAD (spill radius)
  JAR_GAP, JAR_R, JAR_BASE, JAR_TOP, JAR_LIN (optional, linear colour of the jar's base),
  JAR_DRAWN (optional, False: extra_mesh draws the catcher itself), HOP_APEX, DY_REF, BPM, PALETTES, ROUND_PALETTES, PALETTE, BASE_GLOW,
  CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST, CAM_FOVY, FOG_START, FOG_DIST, extra_mesh(M, mats) (optional)
"""
import math
import os

import numpy as np

import look
from look import W, H, R, DARK_LIN, srgb2lin
import meshkit as MK
from designs import gradient


def install(g):
    for k in ("CAM_AZ", "CAM_EL"):
        if os.environ.get(k):
            g[k] = math.radians(float(os.environ[k]))
    if os.environ.get("CAM_DIST"):
        g["CAM_DIST"] = float(os.environ["CAM_DIST"])
    if os.environ.get("CAM_TARGET"):
        g["CAM_TARGET"] = np.array([float(v) for v in os.environ["CAM_TARGET"].split(",")])
    T = g["T"]
    g.setdefault("W", W)
    g.setdefault("H", H)
    g.setdefault("FPS", look.FPS)
    g.setdefault("CAM_SHIFT", (0.0, 0.0))
    g.setdefault("OID_TILE0", 1)
    OID_ROD, OID_JAR, OID_FEED, OID_GLASS = 40, 41, 42, 50
    g["TAU"] = TAU = 60.0 / g["BPM"]
    pal = g["PALETTES"][g["PALETTE"]]
    g["TILE_SRGB"] = gradient(pal["keys"], T)
    g["TILE_LIN"] = TILE_LIN = [srgb2lin(c) for c in g["TILE_SRGB"]]
    g["MARBLE_SRGB"] = pal["marbles"]

    def camera():
        return look.camera_from(g["CAM_TARGET"], g["CAM_AZ"], g["CAM_EL"], g["CAM_DIST"])

    def light_dir():
        return look.light_dir_for(camera())

    def project(p, w=W, h=H):
        return look.project_with(camera(), g["CAM_FOVY"], g["CAM_SHIFT"], p, w, h)

    def tile_top(k):
        if k < 0:
            a, b = np.array(g["tile_pos"](0), float), np.array(g["tile_pos"](1), float)
            d = (a - b) * np.array([1.0, 0.0, 1.0])
            return a + d * (-k) + np.array([0.0, g["DY_REF"] * (-k), 0.0])
        return np.array(g["tile_pos"](k), float)

    def land(k):
        return tile_top(k) + np.array([0.0, R, 0.0])

    a, b = tile_top(T - 2), tile_top(T - 1)
    out = (b - a) * np.array([1.0, 0.0, 1.0])
    out /= np.linalg.norm(out)
    JAR_C = (float(b[0] + out[0] * g["JAR_GAP"]), float(b[2] + out[2] * g["JAR_GAP"]))
    g["JAR_C"] = JAR_C

    def exit_land():
        return np.array([JAR_C[0] - out[0] * 0.4, g["JAR_BASE"] + R, JAR_C[1] - out[2] * 0.4])

    g["CATCHER"] = dict(kind="ring", centre=JAR_C, r_in=0.0, r_out=g["JAR_R"], floor=g["JAR_BASE"], top=g["JAR_TOP"])
    g.setdefault("EXIT_JITTER", 1.2)
    HA, DY = g["HOP_APEX"], g["DY_REF"]
    g["G"] = G = ((math.sqrt(2 * HA) + math.sqrt(2 * HA + 2 * DY)) / TAU) ** 2

    FEED_SLOPE = math.radians(6.0)
    FEED_LEN = g.get("FEED_LEN", 22.0)
    P0, Pm = land(0), land(-1)
    u = (P0 - Pm) * np.array([1.0, 0.0, 1.0])
    FEED_U = u / np.linalg.norm(u)
    FEED_VX = float(np.linalg.norm(u)) / TAU
    vup = (land(1)[1] - P0[1] + 0.5 * G * TAU * TAU) / TAU
    V_LAND = G * TAU - vup
    FEED_TF = (V_LAND - FEED_VX * math.tan(FEED_SLOPE)) / G
    FEED_EXIT = P0 - FEED_U * FEED_VX * FEED_TF + np.array(
        [0.0, FEED_VX * math.tan(FEED_SLOPE) * FEED_TF + 0.5 * G * FEED_TF ** 2, 0.0])
    FEED_DIR = FEED_U * math.cos(FEED_SLOPE) - np.array([0.0, math.sin(FEED_SLOPE), 0.0])

    def feeder(t_to_land):
        if t_to_land > FEED_TF:
            s = (t_to_land - FEED_TF) * FEED_VX / math.cos(FEED_SLOPE)
            return FEED_EXIT - s * FEED_DIR, FEED_DIR * FEED_VX / math.cos(FEED_SLOPE)
        dt = FEED_TF - t_to_land
        v0 = FEED_U * FEED_VX - np.array([0.0, FEED_VX * math.tan(FEED_SLOPE), 0.0])
        return FEED_EXIT + v0 * dt - np.array([0.0, 0.5 * G * dt * dt, 0.0]), v0 - np.array([0.0, G * dt, 0.0])

    def hidden(c):
        return float((c - FEED_EXIT) @ FEED_DIR) < -FEED_LEN + 3.0

    def build_mesh(tile_alb=None):
        M = MK.Mesh()
        tile_m = [M.mat(TILE_LIN[k] if tile_alb is None else tile_alb, 1.0, 0.20, g["OID_TILE0"] + k)
                  for k in range(T)]
        m_rod = M.mat(look.DARK_LIN, 0.9, 0.30, OID_ROD)
        m_jar = M.mat(g.get("JAR_LIN", look.DARK_LIN), 0.5, 0.40, OID_JAR)
        m_feed = M.mat(look.DARK_LIN, 0.5, 0.45, OID_FEED)
        m_glass = M.mat((0.85, 0.92, 1.0), 0.0, 0.05, OID_GLASS, 1.0)
        m_rim = M.mat(srgb2lin((214, 224, 236)), 0.8, 0.2, OID_JAR)
        th, bv = g["TILE_TH"], g["BEVEL"]
        for k in range(T):
            x, y, z = tile_top(k)
            M.prism(g["tile_shape"](k, 0.0), g["tile_shape"](k, bv), y, th, bv, tile_m[k], centre=(x, z))
            if g["PILLAR"] == "rod":
                M.cylinder((x, z), g["ROD_R"], 0.0, y - th + 0.01, m_rod, cap_top=False)
                M.cylinder((x, z), g["ROD_R"] * 4.0, 0.0, 0.16, m_rod)
            elif g["PILLAR"] == "column":
                sh = g["tile_shape"](k, g.get("COL_INSET", 0.3))
                M.prism(sh, sh, y - th + 0.01, y - th + 0.01, 0.0, m_rod, centre=(x, z))
        cx, cz = JAR_C
        JR, JB, JT, GT = g["JAR_R"], g["JAR_BASE"], g["JAR_TOP"], 0.12
        if g.get("JAR_DRAWN", True):
            M.cylinder(JAR_C, JR + GT + 0.25, 0.0, JB, m_jar)
        n = 96 if g.get("JAR_DRAWN", True) else 0          # JAR_DRAWN = False: extra_mesh draws its own catcher
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            for r, sgn in ((JR, -1.0), (JR + GT, 1.0)):
                p = lambda a, y, r=r: (cx + r * math.cos(a), y, cz + r * math.sin(a))
                n0 = (sgn * math.cos(a0), 0.0, sgn * math.sin(a0))
                n1 = (sgn * math.cos(a1), 0.0, sgn * math.sin(a1))
                M.quad(p(a0, JB), p(a1, JB), p(a1, JT), p(a0, JT), n0, n1, n1, n0, m_glass)
            q = lambda r, a: (cx + r * math.cos(a), JT, cz + r * math.sin(a))
            M.flatquad(q(JR, a0), q(JR + GT, a0), q(JR + GT, a1), q(JR, a1), m_rim)
        side = np.cross(FEED_DIR, [0.0, 1.0, 0.0])
        side /= np.linalg.norm(side)
        nrm_up = np.cross(side, FEED_DIR)
        base = FEED_EXIT - nrm_up * R
        top_end = base - FEED_DIR * FEED_LEN
        hw, wt, wh, ft = 1.18, 0.24, 0.85, 0.30
        M.box(0.5 * (base + top_end) - nrm_up * ft / 2, (FEED_DIR, nrm_up, side), (FEED_LEN / 2, ft / 2, hw + wt), m_feed)
        for s in (-1, 1):
            c = 0.5 * (base + top_end) + nrm_up * (wh - ft) / 2 + side * s * (hw + wt / 2)
            M.box(c, (FEED_DIR, nrm_up, side), (FEED_LEN / 2, (wh + ft) / 2, wt / 2), m_feed)
        for px in (5.0, 15.0):
            c = base - FEED_DIR * px
            M.cylinder((float(c[0]), float(c[2])), 0.2, 0.0, float(c[1]) - ft, m_rod, cap_top=False)
        if "extra_mesh" in g:
            g["extra_mesh"](M, dict(rod=m_rod, jar=m_jar, feed=m_feed, glass=m_glass, rim=m_rim))
        return M

    def write_scene(path, meshpath, w, h, ns, na):
        with open(path, "w") as f:
            look.write_scene_header(f, camera(), g["CAM_FOVY"], g["CAM_SHIFT"], w, h, ns, na,
                                    g["FOG_START"], g["FOG_DIST"])
            f.write(f"mesh {meshpath}\n")

    def spill(k, c):
        x, y, z = tile_top(k)
        if abs(c[1] - R - y) > 3.0:
            return None
        d = np.array([c[0] - x, c[2] - z])
        n = np.linalg.norm(d)
        if n > g["TILE_RAD"]:
            d *= g["TILE_RAD"] / n
        return np.array([x + d[0], y, z + d[1]])

    def pan(k):
        x, _, _ = project(tile_top(k))
        return float(np.clip((x / W - 0.5) * 1.3, -0.6, 0.6))

    def extra_glows(tl):
        return []

    g.update(camera=camera, light_dir=light_dir, project=project, tile_top=tile_top, land=land,
             exit_land=exit_land, feeder=feeder, hidden=hidden, build_mesh=build_mesh, write_scene=write_scene,
             spill=spill, pan=pan, extra_glows=extra_glows, FEED_EXIT=FEED_EXIT, FEED_DIR=FEED_DIR)
