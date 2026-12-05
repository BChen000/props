"""The Marble Bell Cannon: a brass cannon on a walnut drum fires marbles up into eight handbells that hang from a
wooden arch, one bell per note. Each marble flies up into the mouth of its bell, which rings as it catches it, and
the bell lights up in its colour. The Marble Pop jar sits on top of the arch.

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

look.set_hue(float(os.environ.get("HUE", "80")), float(os.environ.get("SAT", "1.0")),
             float(os.environ.get("BRIGHT", "0.45")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN,  # noqa: E402
                  srgb2lin, vignette, tonemap)
from meshkit import Mesh                                                                            # noqa: E402

# ===================================================================== SETTINGS
PITCHES = [67, 69, 70, 72, 74, 75, 77, 79]           # G4 A4 Bb4 C5 D5 Eb5 F5 G5 (G minor): one bell each
BELL_SRGB = [(232, 52, 60), (246, 128, 34), (246, 196, 40), (110, 200, 64), (30, 182, 140), (36, 160, 222),
             (78, 104, 234), (160, 78, 222)]
NB = len(PITCHES)
ARCH_C = np.array([0.0, 16.0])       # centre of the arch the bells hang along
ARCH_R = 13.6                        # radius of the bells' circle
ARCH_A0, ARCH_A1 = 162.0, 18.0       # angles (degrees) of the first and last bell
BELL_R0, BELL_R1 = 2.25, 1.6         # mouth radius of the lowest and the highest bell
BEAM_R = ARCH_R + 4.3                # the wooden arch the bells hang from (centre line)
MUZZLE = np.array([0.0, 11.2, 0.0])  # where marbles leave the cannon
STAGE_W = 17.0                       # half width of the stage
JAR_ON_ARCH = 1.4                    # the jar sits on a brass tray on top of the arch, this far above the beam
G = 60.0

OID_BELL0, OID_CANNON = 1, 20
OID_WOOD, OID_BRASS, OID_DARK, OID_ROPE, OID_JAR, OID_JARM0 = 40, 41, 42, 43, 51, 60

CAM_TARGET = np.array([float(os.environ.get("CAM_TX", "-1.0")), float(os.environ.get("CAM_TY", "23.5")), 0.0])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "8")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "10")))
CAM_DIST = float(os.environ.get("CAM_DIST", "128"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, float(os.environ.get("CAM_SY", "0.0")))
FOG_START, FOG_DIST = 400.0, 300.0
# ================================================================= END SETTINGS


def bell_angle(k):
    return math.radians(ARCH_A0 + (ARCH_A1 - ARCH_A0) * k / (NB - 1))


def bell_r(k):
    return BELL_R0 + (BELL_R1 - BELL_R0) * k / (NB - 1)


def bell_mouth(k):
    """Centre of bell k's mouth (its open bottom)."""
    a = bell_angle(k)
    return np.array([ARCH_C[0] + ARCH_R * math.cos(a), ARCH_C[1] + ARCH_R * math.sin(a), 0.0])


def strike_point(k):
    """Marble centre when it rings bell k (inside the bell, at the top of its flight)."""
    return bell_mouth(k) + np.array([0.0, 1.0 * bell_r(k) * 0.55, 0.0])


def jar_base():
    """Where the jar stands: on top of the arch, in the middle."""
    return np.array([ARCH_C[0], ARCH_C[1] + BEAM_R + 1.1 + JAR_ON_ARCH, -0.6])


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
    m_wood = M.mat(srgb2lin((120, 70, 40)), 0.9, 0.24, OID_WOOD)
    m_dwood = M.mat(srgb2lin((70, 40, 26)), 0.9, 0.26, OID_WOOD)
    m_brass = M.mat(srgb2lin((228, 178, 88)), 1.5, 0.15, OID_BRASS)
    m_dark = M.mat(srgb2lin((30, 28, 30)), 0.9, 0.25, OID_DARK)
    m_rope = M.mat(srgb2lin((196, 170, 120)), 0.3, 0.7, OID_ROPE)
    m_cannon = M.mat(srgb2lin((214, 162, 74)), 1.6, 0.13, OID_CANNON)
    m_bells = [M.mat(srgb2lin(c), 1.5, 0.12, OID_BELL0 + k) for k, c in enumerate(BELL_SRGB)]
    # the stage
    M.mark("stage")
    M.aabox((-STAGE_W, 0.0, -7.0), (STAGE_W, 1.4, 9.0), m_dwood)
    M.aabox((-STAGE_W - 0.4, 1.4, -7.4), (STAGE_W + 0.4, 1.8, 9.4), m_brass)
    # the arch: two posts and a curved beam of wooden blocks, with a rope and a brass hook for every bell
    M.mark("arch")
    cx, cy = ARCH_C
    n = 26
    a0, a1 = math.radians(ARCH_A0 + 14), math.radians(ARCH_A1 - 14)
    pts = [(cx + BEAM_R * math.cos(a0 + (a1 - a0) * i / n), cy + BEAM_R * math.sin(a0 + (a1 - a0) * i / n))
           for i in range(n + 1)]
    for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
        M.segment_box((xa, ya, -0.6), (xb, yb, -0.6), 1.3, 1.1, m_wood, up=(0, 0, 1))
    for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
        M.segment_box((xa, ya, 0.75), (xb, yb, 0.75), 0.25, 0.9, m_brass, up=(0, 0, 1))
    for x0, y0 in (pts[0], pts[-1]):
        M.aabox((x0 - 1.3, 1.8, -1.9), (x0 + 1.3, y0 + 0.6, 0.7), m_wood)
        M.aabox((x0 - 1.8, 1.8, -2.4), (x0 + 1.8, 3.0, 1.2), m_brass)
    for k in range(NB):
        mo = bell_mouth(k)
        r = bell_r(k)
        h = 1.45 * r
        top = mo + np.array([0.0, h, 0.0])
        a = bell_angle(k)
        beam = np.array([cx + (BEAM_R - 1.1) * math.cos(a), cy + (BEAM_R - 1.1) * math.sin(a), -0.6])
        hook = top + np.array([0.0, 0.5, 0.0])
        M.tube(beam, hook + np.array([0.0, 0.1, 0.0]), 0.16, m_rope, n=10)
        M.lathe((top[0], 0.0), [(0.0, top[1] + 0.75), (0.32, top[1] + 0.6), (0.32, top[1] + 0.1), (0.0, top[1] + 0.1)],
                m_brass, n=16)
        # the bell: a lathe profile, flared at the mouth, open below; a dark inside
        y0 = mo[1]
        prof = [(r * 1.0, y0), (r * 0.98, y0 + 0.12 * h), (r * 0.80, y0 + 0.30 * h), (r * 0.66, y0 + 0.55 * h),
                (r * 0.60, y0 + 0.80 * h), (r * 0.45, y0 + 0.97 * h), (0.0, y0 + h)]
        M.mark(f"bell_{k}")
        M.lathe((mo[0], 0.0), prof, m_bells[k], n=40)
        inner = [(x * 0.9, y - 0.12) for x, y in prof]
        M.lathe((mo[0], 0.0), inner[::-1], m_dark, n=40)
        M.lathe((mo[0], 0.0), [(r * 0.9, y0 - 0.12), (r * 1.06, y0 - 0.05), (r * 1.06, y0 + 0.12), (r * 0.98, y0 + 0.14)],
                m_bells[k], n=40)
    # the cannon: a carriage, a fat barrel standing up, a muzzle ring
    M.mark("cannon")
    my = MUZZLE[1]
    M.lathe((0.0, 0.0), [(3.2, 3.3), (3.2, 3.6), (2.3, 3.9), (2.0, 3.9), (2.2, 4.4), (1.95, 5.0),
                                    (1.7, my - 1.6), (1.95, my - 1.2), (1.95, my - 0.7), (1.55, my - 0.6),
                                    (1.55, my), (1.15, my), (1.15, my - 1.2)], m_cannon, n=48)
    M.disc((0.0, my - 1.2, 0.0), (0, 1, 0), 1.15, m_dark, n=40)
    for sx in (-1, 1):
        M.lathe_axis((sx * 3.5, 5.6, 0.0), (1, 0, 0), [(0.0, -0.45), (2.3, -0.45), (2.3, 0.45), (0.0, 0.45)],
                     m_dwood, n=28)
        M.tube((sx * 3.5 - 0.6, 5.6, 0.0), (sx * 3.5 + 0.6, 5.6, 0.0), 0.62, m_brass, n=16, caps=True)
    M.aabox((-3.1, 3.3, -1.5), (3.1, 5.0, 1.5), m_dwood)
    # a round walnut drum under the cannon, with a brass rim
    M.mark("drum")
    M.lathe((0.0, 0.0), [(5.6, 1.8), (5.6, 2.9), (5.9, 3.0), (5.9, 3.3), (0.0, 3.3)], m_dwood, n=56)
    M.lathe((0.0, 0.0), [(5.62, 2.2), (5.75, 2.25), (5.75, 2.5), (5.62, 2.55)], m_brass, n=56)
    # the jar on a brass tray on top of the arch
    M.mark("jar_stand")
    jx, jy, jz = jar_base()
    M.lathe((jx, jz), [(1.2, jy - JAR_ON_ARCH - 0.6), (1.2, jy - 0.5), (7.0, jy - 0.45), (7.0, jy), (0.0, jy)],
            m_brass, n=48)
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
    for name, p in {"archTop": (0, ARCH_C[1] + BEAM_R + 1.3, 0), "bell0": tuple(bell_mouth(0)),
                    "bell7": tuple(bell_mouth(NB - 1)), "muzzle": tuple(MUZZLE), "stageL": (-STAGE_W, 0, 9.4),
                    "stageR": (STAGE_W, 0, 9.4), "jarTop": tuple(jar_base() + (0, 15.3, 0))}.items():
        x, y, _ = project(p)
        print(f"{name}: ({x / W:.3f}, {y / H:.3f})")
    x0, _, _ = project((0, 20, 0)); x1, _, _ = project((1, 20, 0))
    print("marble radius px", round(abs(x1 - x0), 1))
