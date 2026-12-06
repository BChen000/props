"""Chords with marbles: a walnut keyboard of 17 keys (C4 to E5, white keys in ivory, black keys in ebony) with a
brass rail behind them and the Marble Pop jar on the rail. Three marbles stand on three keys: red on the root,
yellow on the third, blue on the fifth. Every key lights up in a marble's colour while a marble stands on it, and
the keys between the marbles glow softly in the upper marble's colour, so you can count the steps: 4 then 3 for a
major chord, 3 then 4 for a minor one. It explains chords with no words.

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

look.set_hue(float(os.environ.get("HUE", "40")), float(os.environ.get("SAT", "0.7")),
             float(os.environ.get("BRIGHT", "0.62")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh                                                                            # noqa: E402

# ===================================================================== SETTINGS
LOW, HIGH = 60, 76                       # C4 .. E5
WHITE_PCS = (0, 2, 4, 5, 7, 9, 11)
WK = 2.6                                 # white key width (x)
WK_LEN = 12.0                            # white key length (z)
BK_W, BK_LEN = 1.55, 7.4                 # black key width and length
WK_TOP, BK_TOP = 2.4, 3.5                # key tops
Z_FRONT = 6.0                            # front edge of the keys
MARBLE_SRGB = [(236, 52, 58), (252, 206, 40), (52, 110, 244)]   # root, third, fifth
RAIL_Z0, RAIL_Z1, RAIL_TOP = -8.6, -6.0, 5.4
JAR_POS = np.array([9.0, RAIL_TOP, -10.4])
JAR_STAND = 0.0
G = 70.0

OID_KEY0 = 1                             # 1..17: one per key, C4 first
OID_WOOD, OID_BRASS, OID_DARK, OID_FELT, OID_JAR, OID_JARM0 = 40, 41, 42, 43, 51, 60

CAM_TARGET = np.array([float(os.environ.get("CAM_TX", "0.0")), 5.0, float(os.environ.get("CAM_TZ", "-1.0"))])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "0")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "50")))
CAM_DIST = float(os.environ.get("CAM_DIST", "104"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "-0.06")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS

KEYS = list(range(LOW, HIGH + 1))
WHITES = [m for m in KEYS if m % 12 in WHITE_PCS]
X0 = -len(WHITES) * WK / 2


def is_white(m):
    return m % 12 in WHITE_PCS


def key_x(m):
    if is_white(m):
        return X0 + (WHITES.index(m) + 0.5) * WK
    return X0 + (WHITES.index(m - 1) + 1.0) * WK          # a black key sits on the line between two white keys


def rest(m):
    """Centre of a marble standing on key m: on the front of a white key, on the middle of a black key."""
    if is_white(m):
        return np.array([key_x(m), WK_TOP + R, Z_FRONT - 3.0])
    return np.array([key_x(m), BK_TOP + R, Z_FRONT - WK_LEN + BK_LEN * 0.55])


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def add_jar(M):
    """The Marble Pop jar (full of team-colour marbles) from ../../shared/3d-models, standing on the rail."""
    sys.path.insert(0, os.path.join(PROPS, "shared", "3d-models"))
    import models3d as M3
    from models3d.adapters import part_matrices
    from models3d.model import corner_arrays
    jar = M3.build("marble_jar", count=60, seed=7)
    s = 0.62 / 0.008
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
                    cache[mt.name] = M.mat(mt.linear(), 1.4, 0.2, OID_BRASS)
            mi = cache[mt.name]
            for a, nrm in zip(Pw.reshape(-1, 3, 3), Nw.reshape(-1, 3, 3)):
                M.tri(a[0], a[1], a[2], nrm[0], nrm[1], nrm[2], mi)


def build_mesh():
    M = Mesh()
    m_wood = M.mat(srgb2lin((110, 62, 36)), 0.9, 0.24, OID_WOOD)
    m_brass = M.mat(srgb2lin((228, 178, 88)), 1.5, 0.15, OID_BRASS)
    m_felt = M.mat(srgb2lin((120, 20, 30)), 0.1, 0.9, OID_FELT)
    m_keys = {}
    for i, m in enumerate(KEYS):
        alb = (236, 230, 216) if is_white(m) else (26, 24, 28)
        m_keys[m] = M.mat(srgb2lin(alb), 1.0 if is_white(m) else 1.3, 0.25 if is_white(m) else 0.18, OID_KEY0 + i)
    half = len(WHITES) * WK / 2
    # the case: a walnut base, cheek blocks at both ends, the rail behind the keys with a brass strip and felt
    M.mark("case")
    M.aabox((-half - 2.6, 0.0, RAIL_Z0 - 0.4), (half + 2.6, WK_TOP - 1.0, Z_FRONT + 1.4), m_wood)
    for s in (-1, 1):
        M.aabox((s * half if s > 0 else -half - 2.4, WK_TOP - 1.0, Z_FRONT - WK_LEN - 0.2),
                (half + 2.4 if s > 0 else -half, WK_TOP + 1.0, Z_FRONT + 1.0), m_wood)
    M.aabox((-half - 2.6, WK_TOP - 1.0, RAIL_Z0), (half + 2.6, RAIL_TOP, RAIL_Z1), m_wood)
    M.aabox((-half - 2.7, RAIL_TOP - 0.5, RAIL_Z1 - 0.05), (half + 2.7, RAIL_TOP, RAIL_Z1 + 0.15), m_brass)
    M.aabox((-half, WK_TOP - 0.25, RAIL_Z1), (half, WK_TOP + 0.35, Z_FRONT - WK_LEN), m_felt)
    # the keys
    M.mark("keys")
    gap = 0.08
    for m in WHITES:
        x = key_x(m)
        M.aabox((x - WK / 2 + gap, WK_TOP - 0.9, Z_FRONT - WK_LEN), (x + WK / 2 - gap, WK_TOP, Z_FRONT), m_keys[m])
    for m in KEYS:
        if is_white(m):
            continue
        x = key_x(m)
        M.aabox((x - BK_W / 2, WK_TOP - 0.2, Z_FRONT - WK_LEN), (x + BK_W / 2, BK_TOP, Z_FRONT - WK_LEN + BK_LEN),
                m_keys[m])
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
    half = len(WHITES) * WK / 2
    for name, p in {"C4": rest(60), "E5": rest(76), "C#4": rest(61), "caseL": (-half - 2.6, 0, Z_FRONT + 1.4),
                    "caseR": (half + 2.6, 0, Z_FRONT + 1.4), "jarTop": JAR_POS + (0, 10, 0),
                    "dropFrom": rest(60) + (0, 24, 0)}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project(rest(64)); x1, _, _ = project(rest(64) + (1, 0, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
