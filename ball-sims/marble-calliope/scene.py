"""The Marble Calliope: a red-and-gold circus wagon with a row of eight brass steam whistles on top, each with a
marble resting in a little cup on its crown, and the Marble Pop jar on a stand behind them. Every note of the song
is a puff of steam that pops the whistle's marble up into the air; it falls back into its cup, and the whistle
lights up in the marble's colour while it sounds. Long notes throw the marble high, quick ones just bounce it.

Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, marble radius = 1 unit).
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.environ.get("PROPS", os.path.normpath(os.path.join(HERE, "..", "..")))   # the repo root
KIT = os.path.join(PROPS, "ball-sims", "marble-raytrace-kit")
sys.path.insert(0, KIT)
import look

look.set_hue(float(os.environ.get("HUE", "-30")), float(os.environ.get("SAT", "1.15")),
             float(os.environ.get("BRIGHT", "0.48")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh                                                                            # noqa: E402

# ===================================================================== SETTINGS
PITCHES = [67, 69, 71, 72, 74, 76, 77, 79]          # G4 A4 B4 C5 D5 E5 F5 G5: one whistle each, low on the left
MARBLE_SRGB = [(236, 56, 52), (250, 140, 30), (248, 204, 40), (120, 206, 60), (32, 186, 120), (32, 176, 214),
               (64, 112, 236), (156, 82, 228)]
NP = len(PITCHES)
WH_DX = 3.7                    # spacing of the whistles
BELL_H0, BELL_H1 = 9.0, 4.6    # bell height of the lowest and the highest whistle
BELL_R0, BELL_R1 = 1.35, 1.05  # bell radius
DECK_Y = 11.0                  # top of the wagon
MANIFOLD_Y = 12.3              # top of the brass steam pipe the whistles stand on
CUP_R = 0.78                   # inner radius of the cup on each whistle's crown
WAGON_HX, WAGON_HZ = 16.4, 5.0
JAR_POS = np.array([0.0, 0.0, -10.5])     # the Marble Pop jar on a stand behind the whistles
JAR_STAND = 13.0
G = 90.0                       # toy gravity for the pops, units/s^2

OID_BELL0, OID_BAND0 = 1, 11   # each whistle's bell glows gold and its band in the marble's colour
OID_RED, OID_GOLD, OID_DARK, OID_MOUTH, OID_JAR, OID_JARM0 = 40, 41, 42, 43, 51, 60

CAM_TARGET = np.array([0.0, float(os.environ.get("CAM_TY", "16.5")), 0.0])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "-8")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "9")))
CAM_DIST = float(os.environ.get("CAM_DIST", "126"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "0.0")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS


def wh_x(k):
    return (k - (NP - 1) / 2) * WH_DX


def bell_h(k):
    return BELL_H0 + (BELL_H1 - BELL_H0) * k / (NP - 1)


def bell_r(k):
    return BELL_R0 + (BELL_R1 - BELL_R0) * k / (NP - 1)


BOWL_Y0 = MANIFOLD_Y + 1.2     # the bowl under the mouth
MOUTH_Y0, MOUTH_Y1 = BOWL_Y0 + 0.9, BOWL_Y0 + 1.5


def crown_y(k):
    return MOUTH_Y1 + bell_h(k)


def rest(k):
    """Centre of whistle k's marble resting in its cup."""
    return np.array([wh_x(k), crown_y(k) + math.sqrt(1 - CUP_R ** 2) - 0.05, 0.0])


def mouth(k):
    return np.array([wh_x(k), 0.5 * (MOUTH_Y0 + MOUTH_Y1), 0.0])


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def add_jar(M):
    """The Marble Pop jar (full of team-colour marbles) from ../../shared/3d-models, on top of its stand."""
    sys.path.insert(0, os.path.join(PROPS, "shared", "3d-models"))
    import models3d as M3
    from models3d.adapters import part_matrices
    from models3d.model import corner_arrays
    jar = M3.build("marble_jar", count=60, seed=7)
    s = 1.0 / 0.008
    conv = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    mm = part_matrices(jar, None)
    team = list(M3.TEAM)
    cache = {}
    off = JAR_POS + np.array([0.0, JAR_STAND, 0.0])
    for pname in jar.part_order():
        part = jar.parts[pname]
        Mx = mm[pname]
        for mesh, mt in part.prims:
            P, Nn, _, tri = corner_arrays(mesh.moved(-part.pivot), 30.0)
            if not len(tri):
                continue
            Pw = (P.reshape(-1, 3) @ Mx[:3, :3].T + Mx[:3, 3]) @ conv.T * s + off
            Nw = Nn.reshape(-1, 3) @ np.linalg.inv(Mx[:3, :3]).T @ conv.T
            Nw /= np.linalg.norm(Nw, axis=1, keepdims=True)
            if mt.name not in cache:
                if mt.glass > 0.5:
                    cache[mt.name] = M.mat((0.86, 0.92, 1.0), 0.0, 0.04, OID_JAR, 1.0)
                elif mt.name.startswith("marble_"):
                    kk = team.index(mt.name.split("_", 1)[1])
                    cache[mt.name] = M.mat(mt.linear(), 1.0, 0.18, OID_JARM0 + kk)
                else:
                    cache[mt.name] = M.mat(mt.linear(), 1.4, 0.2, OID_GOLD)
            mi = cache[mt.name]
            for a, nrm in zip(Pw.reshape(-1, 3, 3), Nw.reshape(-1, 3, 3)):
                M.tri(a[0], a[1], a[2], nrm[0], nrm[1], nrm[2], mi)


def jar_mouth():
    """Where the intro's marbles hop out of the jar (top centre of its lid)."""
    return JAR_POS + np.array([0.0, JAR_STAND + 17.0, 0.0])


def build_mesh():
    M = Mesh()
    m_red = M.mat(srgb2lin((196, 30, 40)), 1.2, 0.2, OID_RED)
    m_red2 = M.mat(srgb2lin((140, 18, 30)), 1.0, 0.25, OID_RED)
    m_gold = M.mat(srgb2lin((232, 182, 80)), 1.5, 0.15, OID_GOLD)
    m_dark = M.mat(srgb2lin((26, 20, 24)), 0.8, 0.3, OID_DARK)
    m_mouth = M.mat(srgb2lin((14, 10, 12)), 0.3, 0.6, OID_MOUTH)
    m_bells = [M.mat(srgb2lin((226, 176, 82)), 1.6, 0.13, OID_BELL0 + k) for k in range(NP)]
    m_bands = [M.mat(srgb2lin(c), 1.3, 0.16, OID_BAND0 + k) for k, c in enumerate(MARBLE_SRGB)]
    hx, hz = WAGON_HX, WAGON_HZ
    # the wagon: a dark plinth, the red body with gold trim, panels with gold frames on the front
    M.mark("wagon")
    M.aabox((-hx - 1.4, 0.0, -hz - 1.2), (hx + 1.4, 1.0, hz + 1.2), m_dark)
    M.aabox((-hx, 1.0, -hz), (hx, DECK_Y, hz), m_red)
    M.aabox((-hx - 0.5, 1.0, -hz - 0.5), (hx + 0.5, 1.8, hz + 0.5), m_gold)
    M.aabox((-hx - 0.6, DECK_Y - 0.7, -hz - 0.6), (hx + 0.6, DECK_Y, hz + 0.6), m_gold)
    npan = 4
    pw = (2 * hx - 2.4) / npan
    for i in range(npan):
        x0 = -hx + 1.2 + i * pw + 0.5
        x1 = x0 + pw - 1.0
        M.aabox((x0, 2.6, hz), (x1, DECK_Y - 1.5, hz + 0.18), m_gold)
        M.aabox((x0 + 0.45, 3.05, hz + 0.18), (x1 - 0.45, DECK_Y - 1.95, hz + 0.3), m_red2)
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (2.6 + DECK_Y - 1.5)
        M.disc((cx, cy, hz + 0.32), (0, 0, 1), 1.5, m_gold, n=40)
        M.disc((cx, cy, hz + 0.34), (0, 0, 1), 1.0, m_red, n=40)
    # the brass steam pipe along the deck
    M.mark("manifold")
    M.aabox((-hx + 1.0, DECK_Y, -1.3), (hx - 1.0, MANIFOLD_Y, 1.3), m_gold)
    for s in (-1, 1):
        M.lathe((s * (hx - 1.0), 0.0), [(0.0, DECK_Y), (1.5, DECK_Y), (1.5, MANIFOLD_Y + 0.3),
                                         (0.0, MANIFOLD_Y + 0.3)], m_gold, n=32)
    # the whistles: a flange, a stem, a bowl, the dark mouth, the brass bell with a band, a cup on the crown
    for k in range(NP):
        M.mark(f"whistle_{k}")
        x = wh_x(k)
        r = bell_r(k)
        yc = crown_y(k)
        M.lathe((x, 0.0), [(0.0, MANIFOLD_Y + 0.35), (1.25, MANIFOLD_Y + 0.35), (1.25, MANIFOLD_Y),
                           (0.0, MANIFOLD_Y)], m_gold, n=32)
        M.lathe((x, 0.0), [(0.5, MANIFOLD_Y + 0.35), (0.5, BOWL_Y0), (r * 0.95, BOWL_Y0 + 0.2),
                           (r * 0.95, MOUTH_Y0), (0.0, MOUTH_Y0)], m_gold, n=32)
        M.lathe((x, 0.0), [(0.0, MOUTH_Y0), (r * 0.62, MOUTH_Y0), (r * 0.62, MOUTH_Y1), (0.0, MOUTH_Y1)],
                m_mouth, n=32)
        bt = MOUTH_Y1 + 0.02
        M.lathe((x, 0.0), [(0.0, bt), (r, bt), (r, yc - 0.9)], m_bells[k], n=40)
        M.lathe((x, 0.0), [(r, yc - 0.9), (r + 0.12, yc - 0.85), (r + 0.12, yc - 0.15), (r, yc - 0.1)],
                m_bands[k], n=40)
        M.lathe((x, 0.0), [(r, yc - 0.1), (r * 0.9, yc), (0.0, yc)], m_bells[k], n=40)
        M.lathe((x, 0.0), [(0.55, yc), (CUP_R + 0.22, yc + 0.35), (CUP_R + 0.22, yc + 0.5), (CUP_R, yc + 0.5),
                           (CUP_R * 0.6, yc + 0.05)], m_gold, n=40)
    # the jar on its stand
    M.mark("jar_stand")
    jx, _, jz = JAR_POS
    M.lathe((jx, jz), [(3.2, 0.0), (3.2, 1.2), (1.4, 2.4), (1.4, JAR_STAND - 1.4), (7.4, JAR_STAND - 0.6),
                       (7.4, JAR_STAND), (0.0, JAR_STAND)], m_gold, n=48)
    M.mark("jar")
    add_jar(M)
    M.mark("end")
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


if __name__ == "__main__":
    m = build_mesh()
    print("tris", len(m.tris))
    for name, p in {"jarMouth": jar_mouth(), "rest0": rest(0), "rest7": rest(NP - 1),
                    "plinthL": (-WAGON_HX - 1.4, 0, WAGON_HZ + 1.2), "plinthR": (WAGON_HX + 1.4, 0, WAGON_HZ + 1.2),
                    "pop7": rest(NP - 1) + (0, 7, 0)}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project((0, 20, 0)); x1, _, _ = project((1, 20, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
