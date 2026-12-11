"""The Marble Music Box: a big brass-ringed drum turns on a walnut case, and the song is written on it in marbles.
Marbles roll out of a hopper under the Marble Pop jar, down eight lanes onto the top of the drum, ride round the
front in their lanes, and each one flicks its rainbow comb tooth (long teeth low, short teeth high) on its note,
then drops off the back into the case. The teeth light up in their colours as they ring.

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

look.set_hue(float(os.environ.get("HUE", "-35")), float(os.environ.get("SAT", "1.1")),
             float(os.environ.get("BRIGHT", "0.40")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh                                                                            # noqa: E402

# ===================================================================== SETTINGS
PITCHES = [72, 74, 76, 77, 79, 81, 83, 84]           # C5 D5 E5 F5 G5 A5 B5 C6: one lane and one tooth each
TINE_SRGB = [(232, 52, 60), (246, 128, 34), (246, 196, 40), (110, 200, 64), (30, 182, 140), (36, 160, 222),
             (78, 104, 234), (160, 78, 222)]
NB = len(PITCHES)
LANE_DX = 2.55                       # lane spacing along the drum
AX_Y, AX_Z = 12.5, 0.0               # the drum's axis (along x)
RD = 5.0                             # drum radius; marbles ride with their centres at RD + 1
RM = RD + 1.0
DRUM_HALF = NB * LANE_DX / 2 + 0.9   # half its length
TH_IN = math.radians(-24.0)          # where a marble rolls onto the drum (0 = top, 90 = facing the camera)
TH_PLUCK = math.radians(118.0)       # where it flicks its tooth: the note
TH_OUT = math.radians(152.0)         # where it lets go and drops into the case
TINE_DIR = np.array([0.0, -0.86, 0.51])  # from a tooth's tip down to its root
TINE_L0, TINE_L1 = 7.4, 4.4          # lowest and highest tooth length
TINE_TIP = RM + 0.55                 # tip radius from the axis: just inside the passing marble
CASE_FRONT = 3.2                     # the case's front wall (z) hides the marbles that drop in
CASE_TOP = AX_Y - RD - 0.6
CHUTE_TOP = np.array([0.0, 21.6, -15.0])   # where the lanes start, inside the hopper
G = 60.0
STAGE_W = 15.5

OID_TINE0, OID_DRUM = 1, 20
OID_WOOD, OID_BRASS, OID_DARK, OID_JAR, OID_JARM0, OID_CHUTE = 40, 41, 42, 51, 60, 44

CAM_TARGET = np.array([float(os.environ.get("CAM_TX", "0.5")), float(os.environ.get("CAM_TY", "17.0")), 0.0])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "24")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "17")))
CAM_DIST = float(os.environ.get("CAM_DIST", "118"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "0.0")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS


def lane_x(k):
    return (k - (NB - 1) / 2) * LANE_DX


def on_drum(k, th):
    """Marble centre in lane k at drum angle th."""
    return np.array([lane_x(k), AX_Y + RM * math.cos(th), AX_Z + RM * math.sin(th)])


def tine_len(k):
    return TINE_L0 + (TINE_L1 - TINE_L0) * k / (NB - 1)


def tine_tip(k):
    return np.array([lane_x(k), AX_Y + TINE_TIP * math.cos(TH_PLUCK), AX_Z + TINE_TIP * math.sin(TH_PLUCK)])


def tine_root(k):
    return tine_tip(k) + TINE_DIR * tine_len(k)


def chute_end(k):
    """The marble centre where a lane hands it to the drum."""
    return on_drum(k, TH_IN)


def chute_start(k):
    return np.array([lane_x(k), CHUTE_TOP[1], CHUTE_TOP[2]])


def jar_base():
    return np.array([0.0, CHUTE_TOP[1] + 2.6, CHUTE_TOP[2] - 2.0])


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


def add_jar(M):
    """The Marble Pop marble jar (../../shared/3d-models), as in the other music machines."""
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
    off = jar_base()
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
                    k = team.index(mt.name.split("_", 1)[1])
                    cache[mt.name] = M.mat(mt.linear(), 1.0, 0.18, OID_JARM0 + k)
                else:
                    cache[mt.name] = M.mat(mt.linear(), 1.4, 0.2, OID_BRASS)
            mi = cache[mt.name]
            for a, nrm in zip(Pw.reshape(-1, 3, 3), Nw.reshape(-1, 3, 3)):
                M.tri(a[0], a[1], a[2], nrm[0], nrm[1], nrm[2], mi)


def build_mesh():
    M = Mesh()
    m_wood = M.mat(srgb2lin((126, 74, 42)), 0.9, 0.24, OID_WOOD)
    m_dwood = M.mat(srgb2lin((72, 42, 28)), 0.9, 0.26, OID_WOOD)
    m_brass = M.mat(srgb2lin((228, 178, 88)), 1.5, 0.15, OID_BRASS)
    m_drum = M.mat(srgb2lin((236, 226, 206)), 1.1, 0.16, OID_DRUM)
    m_dark = M.mat(srgb2lin((32, 30, 34)), 0.9, 0.25, OID_DARK)
    m_chute = M.mat(srgb2lin((200, 150, 92)), 0.9, 0.22, OID_CHUTE)
    m_tines = [M.mat(srgb2lin(c), 1.6, 0.12, OID_TINE0 + k) for k, c in enumerate(TINE_SRGB)]
    # the stage and the case under the drum
    M.mark("stage")
    M.aabox((-STAGE_W, 0.0, -19.0), (STAGE_W, 1.4, 13.0), m_dwood)
    M.aabox((-STAGE_W - 0.4, 1.4, -19.4), (STAGE_W + 0.4, 1.8, 13.4), m_dwood)
    M.aabox((-STAGE_W - 0.45, 1.2, 13.35), (STAGE_W + 0.45, 1.8, 13.6), m_brass)
    M.mark("case")
    cx = DRUM_HALF + 0.6
    M.aabox((-cx, 1.8, -5.5), (cx, CASE_TOP, CASE_FRONT), m_wood)
    M.aabox((-cx - 0.2, CASE_TOP - 0.5, CASE_FRONT - 0.1), (cx + 0.2, CASE_TOP, CASE_FRONT + 0.25), m_brass)
    # the drum: a pale cylinder with brass ridges between the lanes and brass end plates, on an axle in two posts
    M.mark("drum")
    M.lathe_axis((-DRUM_HALF, AX_Y, AX_Z), (1, 0, 0), [(0.0, 0.0), (RD, 0.0), (RD, 2 * DRUM_HALF), (0.0, 2 * DRUM_HALF)],
                 m_drum, n=72)
    for i in range(NB + 1):
        x = (i - NB / 2) * LANE_DX
        M.lathe_axis((x - 0.16, AX_Y, AX_Z), (1, 0, 0), [(RD - 0.05, 0.0), (RD + 0.38, 0.05), (RD + 0.38, 0.27),
                                                         (RD - 0.05, 0.32)], m_brass, n=72)
    for sx in (-1, 1):
        M.lathe_axis((DRUM_HALF if sx > 0 else -DRUM_HALF - 0.5, AX_Y, AX_Z), (1, 0, 0),
                     [(0.0, 0.0), (RD + 0.9, 0.0), (RD + 0.9, 0.5), (0.0, 0.5)], m_brass, n=72)
        M.tube((sx * DRUM_HALF, AX_Y, AX_Z), (sx * (DRUM_HALF + 2.4), AX_Y, AX_Z), 0.7, m_brass, n=20, caps=True)
        px = sx * (DRUM_HALF + 1.9)
        M.aabox((px - 0.8, CASE_TOP, -1.4), (px + 0.8, AX_Y + 0.4, 1.4), m_wood)
        M.tube((px, AX_Y, AX_Z - 0.0), (px + sx * 0.9, AX_Y, AX_Z), 1.1, m_brass, n=20, caps=True)
    # the comb: one tooth per lane, its tip at the marbles' path, rooted in a brass block on a walnut riser
    M.mark("comb")
    for k in range(NB):
        tip, root = tine_tip(k), tine_root(k)
        M.segment_box(tip, root, 0.62, 0.18, m_tines[k], up=(0.0, TINE_DIR[2], -TINE_DIR[1]))
        M.aabox(root - (0.9, 0.7, 0.7), root + (0.9, 0.5, 0.9), m_brass)
        M.aabox((root[0] - 0.7, 1.8, root[2] - 0.6), (root[0] + 0.7, root[1] - 0.7, root[2] + 0.6), m_dwood)
    # the hopper and its eight lanes down to the top of the drum
    M.mark("chute")
    a, b = chute_start(0), chute_end(0)
    d = b - a
    ln = np.linalg.norm(d)
    u = d / ln
    nrm = np.cross(u, (1.0, 0.0, 0.0))
    nrm = nrm if nrm[1] > 0 else -nrm
    hw = NB * LANE_DX / 2 + 0.4
    floor0 = a - nrm * 1.0
    floor1 = b - nrm * 1.0 - u * 1.4
    M.segment_box(np.array([0.0, floor0[1], floor0[2]]) - nrm * 0.2, np.array([0.0, floor1[1], floor1[2]]) - nrm * 0.2,
                  hw, 0.2, m_chute, up=tuple(nrm))
    for i in range(NB + 1):
        x = (i - NB / 2) * LANE_DX
        p0 = np.array([x, floor0[1], floor0[2]]) + nrm * 0.5
        p1 = np.array([x, floor1[1], floor1[2]]) + nrm * 0.5
        M.segment_box(p0, p1, 0.14, 0.55, m_brass, up=tuple(nrm))
    for sx in (-1, 1):
        for p in (floor0 + u * 3.0, floor1 - u * 2.0):
            M.aabox((sx * (hw - 0.5) - 0.3, 1.8, p[2] - 0.3), (sx * (hw - 0.5) + 0.3, p[1] - 0.4, p[2] + 0.3), m_dark)
    M.mark("hopper")
    hy = CHUTE_TOP[1]
    M.aabox((-hw - 0.3, hy - 2.4, CHUTE_TOP[2] - 4.6), (hw + 0.3, hy + 2.2, CHUTE_TOP[2] + 2.2), m_wood)
    M.aabox((-hw - 0.5, hy + 2.2, CHUTE_TOP[2] - 4.8), (hw + 0.5, hy + 2.6, CHUTE_TOP[2] + 2.4), m_brass)
    for sx in (-1, 1):
        M.aabox((sx * hw - 0.6, 1.8, CHUTE_TOP[2] - 2.8), (sx * hw + 0.6, hy - 2.4, CHUTE_TOP[2] - 1.6), m_dark)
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
    for name, p in {"jarTop": tuple(jar_base() + (0, 15.3, 0)), "stageL": (-STAGE_W, 0, 13.4),
                    "stageR": (STAGE_W, 0, 13.4), "tip0": tuple(tine_tip(0)), "root0": tuple(tine_root(0))}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project((0, 14, 0)); x1, _, _ = project((1, 14, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
