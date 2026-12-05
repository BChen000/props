"""The Marble Pipe Organ: eight rainbow organ pipes on a walnut wind chest, longest on the left, and the Marble Pop
glass jar on a brass stand behind them. Every note of the song is a marble that the organ blows out of the top of
its pipe: it pops out as the pipe sounds and lights up, flies over in an arc and drops into the jar, which fills
up as the song plays.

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

look.set_hue(float(os.environ.get("HUE", "160")), float(os.environ.get("SAT", "0.9")),
             float(os.environ.get("BRIGHT", "0.55")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh                                                                            # noqa: E402

# ===================================================================== SETTINGS
PITCHES = [60, 62, 65, 67, 69, 72, 74, 77]          # C4 D4 F4 G4 A4 C5 D5 F5: one pipe each
PIPE_SRGB = [(236, 56, 52), (250, 140, 30), (248, 204, 40), (120, 206, 60), (32, 186, 120), (32, 176, 214),
             (64, 112, 236), (156, 82, 228)]
NP = len(PITCHES)
PIPE_DX = 4.0                  # spacing of the pipes
PIPE_R0, PIPE_R1 = 1.62, 1.34  # outer radius of the longest and the shortest pipe
PIPE_L0 = 25.0                 # length of the longest pipe (the others follow the pitch)
CHEST_Y0, CHEST_Y1 = 6.4, 10.0 # the wind chest the pipes stand on
TOE = 3.2                      # the cone at the foot of each pipe
MOUTH_Y = 1.6                  # the mouth starts this far above the toe
JAR = np.array([0.0, 31.0, -7.5])   # centre of the jar's floor
JAR_R, JAR_H = 5.4, 15.0       # outer radius and height of the jar (inner radius JAR_R - 0.35)
G = 60.0                       # toy gravity, units/s^2

OID_PIPE0, OID_MOUTH0 = 1, 11  # each pipe lights up in its colour while it sounds
OID_WOOD, OID_BRASS, OID_DARK, OID_JAR, OID_INSIDE = 40, 41, 42, 51, 43

CAM_TARGET = np.array([0.5, float(os.environ.get("CAM_TY", "25.0")), -2.0])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "-6")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "8")))
CAM_DIST = float(os.environ.get("CAM_DIST", "130"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "0.0")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS


def pipe_x(k):
    return (k - (NP - 1) / 2) * PIPE_DX


def pipe_len(k):
    f0 = 440 * 2 ** ((PITCHES[0] - 69) / 12)
    f = 440 * 2 ** ((PITCHES[k] - 69) / 12)
    return PIPE_L0 * (f0 / f) ** 0.72


def pipe_r(k):
    return PIPE_R0 + (PIPE_R1 - PIPE_R0) * k / (NP - 1)


def pipe_top(k):
    """Marble centre as it leaves the pipe's mouth at the top."""
    return np.array([pipe_x(k), CHEST_Y1 + pipe_len(k), 0.0])


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def build_mesh():
    M = Mesh()
    m_wood = M.mat(srgb2lin((104, 58, 34)), 0.9, 0.24, OID_WOOD)
    m_brass = M.mat(srgb2lin((228, 178, 88)), 1.5, 0.15, OID_BRASS)
    m_dark = M.mat(srgb2lin((28, 22, 22)), 0.8, 0.3, OID_DARK)
    m_inside = M.mat(srgb2lin((14, 12, 14)), 0.2, 0.7, OID_INSIDE)
    m_jar = M.mat((0.86, 0.92, 1.0), 0.0, 0.04, OID_JAR, 1.0)
    m_pipes = [M.mat(srgb2lin(c), 1.4, 0.14, OID_PIPE0 + k) for k, c in enumerate(PIPE_SRGB)]
    m_mouths = [M.mat(srgb2lin((22, 18, 20)), 0.6, 0.4, OID_MOUTH0 + k) for k in range(NP)]
    half = (NP - 1) / 2 * PIPE_DX + 2.7
    # the case: a plinth, the console with panels, the wind chest with a brass rail
    M.mark("case")
    M.aabox((-half - 1.6, 0.0, -5.0), (half + 1.6, 1.0, 5.2), m_dark)
    M.aabox((-half - 1.0, 1.0, -4.4), (half + 1.0, CHEST_Y0, 4.6), m_wood)
    for k in range(NP):
        x = pipe_x(k)
        M.aabox((x - 1.8, 1.9, 4.6), (x + 1.8, CHEST_Y0 - 0.9, 4.75), m_dark)
        M.aabox((x - 1.55, 2.15, 4.75), (x + 1.55, CHEST_Y0 - 1.15, 4.85), m_wood)
    M.aabox((-half - 1.3, CHEST_Y0 - 0.4, -4.7), (half + 1.3, CHEST_Y0, 4.9), m_brass)
    M.aabox((-half, CHEST_Y0, -3.4), (half, CHEST_Y1, 3.4), m_wood)
    M.aabox((-half - 0.3, CHEST_Y1 - 0.3, -3.7), (half + 0.3, CHEST_Y1, 3.7), m_brass)
    # the pipes: a cone toe, a round body in the pipe's colour, a dark mouth on the front, an open top
    for k in range(NP):
        M.mark(f"pipe_{k}")
        x = pipe_x(k)
        r = pipe_r(k)
        y0 = CHEST_Y1
        y1 = CHEST_Y1 + pipe_len(k)
        M.lathe((x, 0.0), [(0.35, y0), (r * 0.98, y0 + TOE), (r, y0 + TOE + 0.05), (r, y1 - 0.25),
                           (r + 0.18, y1 - 0.15), (r + 0.18, y1), (r - 0.18, y1), (r - 0.18, y1 - 2.0)],
                m_pipes[k], n=40)
        M.disc((x, y1 - 2.0, 0.0), (0, 1, 0), r - 0.18, m_inside, n=40)
        # the mouth: a dark slot with a flattened lip, on the front of the pipe
        ym = y0 + TOE + MOUTH_Y
        w = r * 0.62
        M.flatquad((x - w, ym, r + 0.02), (x + w, ym, r + 0.02), (x + w, ym + 1.5, r + 0.02),
                   (x - w, ym + 1.5, r + 0.02), m_mouths[k])
        M.flatquad((x - w, ym + 1.5, r + 0.03), (x + w, ym + 1.5, r + 0.03), (x + w * 0.82, ym + 2.6, r - 0.25),
                   (x - w * 0.82, ym + 2.6, r - 0.25), m_brass)
        # a brass band near the top
        M.lathe((x, 0.0), [(r + 0.02, y1 - 1.7), (r + 0.1, y1 - 1.6), (r + 0.1, y1 - 1.1), (r + 0.02, y1 - 1.0)],
                m_brass, n=40)
    # the jar on its stand: a brass column from behind the chest, a round brass tray, the open glass jar
    M.mark("jar_stand")
    jx, jy, jz = JAR
    M.lathe((jx, jz), [(2.2, CHEST_Y1), (2.2, CHEST_Y1 + 0.8), (1.1, CHEST_Y1 + 1.6), (1.1, jy - 1.6),
                       (JAR_R + 0.9, jy - 0.7), (JAR_R + 0.9, jy), (0.0, jy)], m_brass, n=48)
    M.aabox((jx - 2.4, CHEST_Y0, jz - 2.4), (jx + 2.4, CHEST_Y1, jz + 2.4), m_wood)
    M.mark("jar")
    ri = JAR_R - 0.35
    M.lathe((jx, jz), [(0.0, jy + 0.02), (JAR_R - 0.6, jy + 0.02), (JAR_R, jy + 0.6), (JAR_R, jy + JAR_H - 0.8),
                       (JAR_R - 0.25, jy + JAR_H - 0.3), (JAR_R - 0.25, jy + JAR_H), (ri - 0.2, jy + JAR_H),
                       (ri - 0.2, jy + JAR_H - 0.45), (ri, jy + JAR_H - 0.9), (ri, jy + 0.7), (ri - 0.4, jy + 0.35),
                       (0.0, jy + 0.35)], m_jar, n=56)
    M.lathe((jx, jz), [(JAR_R - 0.27, jy + JAR_H - 0.05), (JAR_R + 0.02, jy + JAR_H - 0.05),
                       (JAR_R + 0.02, jy + JAR_H + 0.25), (JAR_R - 0.27, jy + JAR_H + 0.25)], m_brass, n=56)
    M.mark("end")
    return M


def write_scene(path, meshpath, w, h, ns, na):
    with open(path, "w") as f:
        look.write_scene_header(f, camera(), CAM_FOVY, CAM_SHIFT, w, h, ns, na, FOG_START, FOG_DIST)
        f.write(f"mesh {meshpath}\n")


if __name__ == "__main__":
    m = build_mesh()
    print("tris", len(m.tris))
    half = (NP - 1) / 2 * PIPE_DX + 2.7
    for name, p in {"jarTop": JAR + (0, JAR_H, 0), "jarFloor": tuple(JAR), "pipe0top": pipe_top(0),
                    "pipe7top": pipe_top(NP - 1), "plinthL": (-half - 1.6, 0, 5.2), "plinthR": (half + 1.6, 0, 5.2)}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project((0, 25, 0)); x1, _, _ = project((1, 25, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
    print("pipe lengths", [round(pipe_len(k), 1) for k in range(NP)])
