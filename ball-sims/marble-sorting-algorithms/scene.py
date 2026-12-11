"""The sorting rack of the Marble Sorting Algorithms long-form: a long walnut beam with 16 brass cups in a row (the
array), a lower front shelf with 16 more cups (the extra memory merge sort and radix sort use, in four bins of
four), and the Marble Pop jar behind. 16:9, 1920x1080.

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
os.environ.setdefault("MARBLE_RES", "1920x1080")
import look

look.set_hue(float(os.environ.get("HUE", "35")), float(os.environ.get("SAT", "1.1")),
             float(os.environ.get("BRIGHT", "0.34")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh                                                                            # noqa: E402

# ===================================================================== SETTINGS
N = 16                               # marbles: values 0..15, coloured round the rainbow
DX = 2.7                             # cup spacing
Y_MAIN, Z_MAIN = 6.4, 0.0            # marble centres in the main row
Y_AUX, Z_AUX = 2.2, 5.0              # marble centres on the front shelf
CUP_R = 1.05                         # inner radius of a cup's brass ring
BIN = 4                              # the front shelf's cups come in bins of four (radix sort)
JAR_AT = np.array([0.0, 1.8, -13.0])
G = 60.0

OID_MAIN0, OID_AUX0 = 1, 17          # cups 0..15 of each row
OID_WOOD, OID_BRASS, OID_DARK, OID_JAR, OID_JARM0 = 40, 41, 42, 51, 60

CAM_TARGET = np.array([float(os.environ.get("CAM_TX", "0.0")), float(os.environ.get("CAM_TY", "5.2")),
                       float(os.environ.get("CAM_TZ", "1.0"))])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "0")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "13")))
CAM_DIST = float(os.environ.get("CAM_DIST", "56"))
CAM_FOVY = math.radians(26.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "0.0")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS


def slot_x(k):
    return (k - (N - 1) / 2) * DX


def main_pos(k):
    return np.array([slot_x(k), Y_MAIN, Z_MAIN])


def aux_pos(k):
    return np.array([slot_x(k), Y_AUX, Z_AUX])


def hue_srgb(v, n=N):
    """Marble colour for value v: round the rainbow from red to magenta, bright and saturated."""
    import colorsys
    h = 0.86 * v / (n - 1)
    r, g, b = colorsys.hsv_to_rgb(h, 0.82, 0.98)
    return (int(r * 255), int(g * 255), int(b * 255))


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def add_jar(M):
    """The Marble Pop marble jar (../../shared/3d-models), as in the music machines."""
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
    for pname in jar.part_order():
        part = jar.parts[pname]
        Mx = mm[pname]
        for mesh, mt in part.prims:
            P, Nn, _, tri = corner_arrays(mesh.moved(-part.pivot), 30.0)
            if not len(tri):
                continue
            Pw = (P.reshape(-1, 3) @ Mx[:3, :3].T + Mx[:3, 3]) @ conv.T * s + JAR_AT
            Nw = Nn.reshape(-1, 3) @ np.linalg.inv(Mx[:3, :3]).T @ conv.T
            Nw /= np.linalg.norm(Nw, axis=1, keepdims=True)
            if mt.name not in cache:
                if mt.glass > 0.5:
                    cache[mt.name] = M.mat((0.86, 0.92, 1.0), 0.0, 0.04, OID_JAR, 1.0)
                elif mt.name.startswith("marble_"):
                    k = team.index(mt.name.split("_", 1)[1])
                    cache[mt.name] = M.mat(mt.linear(), 1.0, 0.18, OID_JARM0 + k)
                else:
                    cache[mt.name] = M.mat(mt.linear(), 1.4, 0.2, OID_BRASS)
            mi = cache[mt.name]
            for a, nrm in zip(Pw.reshape(-1, 3, 3), Nw.reshape(-1, 3, 3)):
                M.tri(a[0], a[1], a[2], nrm[0], nrm[1], nrm[2], mi)


def cup(M, c, oid_mat, m_dark):
    """A brass ring a marble sits in, with a dark well: the marble's centre sits 1 unit above the well."""
    x, y, z = c
    M.lathe((x, z), [(CUP_R - 0.25, y - 0.62), (CUP_R + 0.28, y - 0.62), (CUP_R + 0.34, y - 0.45),
                     (CUP_R + 0.22, y - 0.32), (CUP_R - 0.05, y - 0.38), (CUP_R - 0.25, y - 0.62)], oid_mat, n=40)
    M.lathe((x, z), [(0.0, y - 0.98), (CUP_R - 0.2, y - 0.98), (CUP_R - 0.2, y - 0.62), (0.0, y - 0.62)][::-1],
            m_dark, n=40)


def build_mesh(jar=True):
    M = Mesh()
    m_wood = M.mat(srgb2lin((120, 70, 40)), 0.9, 0.24, OID_WOOD)
    m_dwood = M.mat(srgb2lin((66, 38, 26)), 0.9, 0.26, OID_WOOD)
    m_brass = M.mat(srgb2lin((228, 178, 88)), 1.5, 0.15, OID_BRASS)
    m_dark = M.mat(srgb2lin((26, 24, 28)), 0.9, 0.3, OID_DARK)
    m_cup = [M.mat(srgb2lin((232, 186, 96)), 1.6, 0.13, OID_MAIN0 + k) for k in range(N)]
    m_aux = [M.mat(srgb2lin((214, 220, 232)), 1.6, 0.13, OID_AUX0 + k) for k in range(N)]
    half = (N - 1) / 2 * DX + 2.4
    M.mark("table")
    M.aabox((-half - 4.0, -0.8, -16.0), (half + 4.0, 0.0, 10.5), m_dwood)
    M.aabox((-half - 4.1, -0.2, 10.45), (half + 4.1, 0.0, 10.7), m_brass)
    M.mark("beam")
    yb = Y_MAIN - 0.98
    M.aabox((-half, yb - 1.4, -1.5), (half, yb, 1.5), m_wood)
    M.aabox((-half - 0.15, yb - 1.55, 1.45), (half + 0.15, yb - 1.25, 1.7), m_brass)
    for sx in (-1, 1):
        M.aabox((sx * (half - 1.6) - 0.9, 0.0, -1.1), (sx * (half - 1.6) + 0.9, yb - 1.4, 1.1), m_dwood)
    for k in range(N):
        cup(M, main_pos(k), m_cup[k], m_dark)
    M.mark("shelf")
    ya = Y_AUX - 0.98
    M.aabox((-half, 0.0, Z_AUX - 1.6), (half, ya, Z_AUX + 1.6), m_dwood)
    M.aabox((-half - 0.15, ya - 0.35, Z_AUX + 1.55), (half + 0.15, ya - 0.05, Z_AUX + 1.8), m_brass)
    for k in range(N):
        cup(M, aux_pos(k), m_aux[k], m_dark)
    for b in range(1, N // BIN):
        x = (slot_x(b * BIN - 1) + slot_x(b * BIN)) / 2
        M.aabox((x - 0.12, ya, Z_AUX - 1.4), (x + 0.12, ya + 0.9, Z_AUX + 1.4), m_brass)
    if jar:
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
    for name, p in {"left": tuple(main_pos(0)), "right": tuple(main_pos(N - 1)), "aux0": tuple(aux_pos(0)),
                    "jarTop": tuple(JAR_AT + (0, 15.3, 0))}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project((0, Y_MAIN, 0)); x1, _, _ = project((1, Y_MAIN, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
