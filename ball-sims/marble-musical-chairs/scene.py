"""Marble Musical Chairs: a round wooden table with a felt ring where the marbles circle, a ring of glowing cups
(the chairs) inside it, a brass music post in the middle that pulses while the music plays, a gap in the rim at the
front that leads to the bench where knocked-out marbles wait, and the Marble Pop marble jar behind the table.
Triangle mesh for ../marble-raytrace-kit/meshtrace.c (Y up, Z toward the camera, marble radius = 1).
"""
import math
import os
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.environ.get("PROPS", os.path.normpath(os.path.join(HERE, "..", "..")))   # the repo root
KIT = os.path.join(PROPS, "ball-sims", "marble-raytrace-kit")
sys.path.insert(0, KIT)
import look

look.set_hue(float(os.environ.get("HUE", "-60")), float(os.environ.get("SAT", "1.1")),
             float(os.environ.get("BRIGHT", "0.7")))
from look import (W, H, FPS, R, LIGHT_ANG, LIGHT_COL, SKY_Z, SKY_H, EXPOSURE, FLOOR_LIN, DARK_LIN, srgb2lin,
                  vignette, tonemap)

TABLE_Y = 6.0
TABLE_R = 18.6
TRACK_R = 12.4
FELT_R0, FELT_R1 = 10.2, 14.4
RIM_R0, RIM_R1, RIM_H = 14.4, 15.6, 1.7
GAP = (math.radians(78), math.radians(102))           # the rim opens toward the camera (+z) here
N_CUPS = 5
CUP_R = 6.6
CUP_OUT, CUP_IN, CUP_H, CUP_FLOOR = 1.85, 1.32, 1.5, 0.25
POST_R, POST_H = 2.0, 3.2
BENCH_Z0, BENCH_Z1 = 21.0, 24.4
BENCH_Y = 5.0
BENCH_X = 12.0
JAR_POS = np.array([0.0, 0.0, -22.5])
JAR_STAND = 7.0

OID_CUP0, OID_POST, OID_WOOD, OID_FELT, OID_DARK, OID_BRASS, OID_JAR, OID_JARM0 = 1, 10, 40, 41, 42, 43, 51, 60

CAM_TARGET = np.array([0.0, 7.5, 3.0])
CAM_AZ = math.radians(float(os.environ.get("CAM_AZ", "0")))
CAM_EL = math.radians(float(os.environ.get("CAM_EL", "44")))
CAM_DIST = float(os.environ.get("CAM_DIST", "128"))
CAM_FOVY = math.radians(30.0)
CAM_SHIFT = (0.0, 0.06)
FOG_START, FOG_DIST = 400.0, 300.0


def cup_angle(k):
    return math.radians(90 + 360.0 * k / N_CUPS + 36.0)


def cup_pos(k):
    a = cup_angle(k)
    return np.array([CUP_R * math.cos(a), TABLE_Y, CUP_R * math.sin(a)])


def camera():
    return look.camera_from(CAM_TARGET, CAM_AZ, CAM_EL, CAM_DIST)


def light_dir():
    return look.light_dir_for(camera())


def project(p, w=W, h=H):
    return look.project_with(camera(), CAM_FOVY, CAM_SHIFT, p, w, h)


class Mesh:
    def __init__(self):
        self.mats, self.tris = [], []
        self.marks = []   # (part name, first triangle): ../../shared/3d-models splits the set into parts here

    def mark(self, name):
        self.marks.append((name, len(self.tris)))

    def mat(self, alb, gloss, rough, oid, glass=0.0):
        self.mats.append((*map(float, alb), float(gloss), float(rough), float(oid), float(glass)))
        return len(self.mats) - 1

    def tri(self, a, b, c, na, nb, nc, m):
        self.tris.append((*a, *b, *c, *na, *nb, *nc, float(m)))

    def quad(self, a, b, c, d, na, nb, nc, nd, m):
        self.tri(a, b, c, na, nb, nc, m)
        self.tri(a, c, d, na, nc, nd, m)

    def flatquad(self, a, b, c, d, m):
        n = np.cross(np.subtract(b, a), np.subtract(c, a))
        n = n / (np.linalg.norm(n) + 1e-12)
        self.quad(a, b, c, d, n, n, n, n, m)

    def aabox(self, mn, mx, m):
        mn, mx = np.asarray(mn, float), np.asarray(mx, float)
        c = (mn + mx) / 2
        h = (mx - mn) / 2
        k = {}
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    k[(sx, sy, sz)] = c + np.array([sx * h[0], sy * h[1], sz * h[2]])
        faces = [((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)), ((-1, -1, 1), (-1, 1, 1), (-1, 1, -1), (-1, -1, -1)),
                 ((-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)), ((-1, -1, 1), (-1, -1, -1), (1, -1, -1), (1, -1, 1)),
                 ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1))]
        for f in faces:
            pts = [k[q] for q in f]
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            if np.dot(n, np.mean(pts, 0) - c) < 0:
                pts = pts[::-1]
            self.flatquad(*pts, m)

    def lathe(self, cx, cz, prof, m, n=48, a0=0.0, a1=2 * math.pi):
        """prof: [(radius, y)] around the vertical axis through (cx, cz), from angle a0 to a1."""
        for k in range(n):
            t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
            for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
                dr, dy = r1 - r0, y1 - y0
                ln = math.hypot(dr, dy) + 1e-12
                nr, ny = dy / ln, -dr / ln
                q = lambda r, y, a: (cx + r * math.cos(a), y, cz + r * math.sin(a))
                nn = lambda a: (nr * math.cos(a), ny, nr * math.sin(a))
                self.quad(q(r0, y0, t0), q(r1, y1, t0), q(r1, y1, t1), q(r0, y0, t1), nn(t0), nn(t0), nn(t1), nn(t1), m)

    def write(self, path):
        with open(path, "wb") as f:
            f.write(struct.pack("ii", len(self.tris), len(self.mats)))
            f.write(np.array(self.mats, np.float32).tobytes())
            f.write(np.array(self.tris, np.float32).tobytes())


CUP_SRGB = (255, 214, 120)


def add_jar(M):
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
                    k = team.index(mt.name.split("_", 1)[1])
                    cache[mt.name] = M.mat(mt.linear(), 1.0, 0.18, OID_JARM0 + k)
                else:
                    cache[mt.name] = M.mat(mt.linear(), 1.4, 0.2, OID_BRASS)
            mi = cache[mt.name]
            for a, nrm in zip(Pw.reshape(-1, 3, 3), Nw.reshape(-1, 3, 3)):
                M.tri(a[0], a[1], a[2], nrm[0], nrm[1], nrm[2], mi)


def build_mesh():
    M = Mesh()
    m_wood = M.mat(srgb2lin((176, 112, 62)), 0.8, 0.3, OID_WOOD)
    m_dark = M.mat(srgb2lin((88, 50, 30)), 0.6, 0.4, OID_DARK)
    m_felt = M.mat(srgb2lin((40, 120, 86)), 0.15, 0.8, OID_FELT)
    m_brass = M.mat(srgb2lin((224, 172, 84)), 1.5, 0.16, OID_BRASS)
    m_post = M.mat(srgb2lin((255, 236, 200)), 1.0, 0.15, OID_POST)
    m_cup = [M.mat(srgb2lin((236, 196, 120)), 1.2, 0.18, OID_CUP0 + k) for k in range(N_CUPS)]
    m_cupin = M.mat(srgb2lin((60, 36, 24)), 0.5, 0.5, OID_DARK)
    y = TABLE_Y
    M.mark("table")
    M.lathe(0, 0, [(0.0, y), (TABLE_R, y), (TABLE_R + 0.4, y - 0.4), (TABLE_R + 0.4, y - 1.6), (TABLE_R, y - 2.0),
                   (0.0, y - 2.0)], m_wood, n=96)
    M.lathe(0, 0, [(4.0, 0.0), (4.0, y - 2.0)], m_dark, n=32)
    M.lathe(0, 0, [(7.0, 0.0), (7.0, 0.5), (0.0, 0.5)], m_dark, n=48)
    M.mark("felt")
    M.lathe(0, 0, [(FELT_R0, y + 0.05), (FELT_R1, y + 0.05)], m_felt, n=96)
    M.mark("rim")
    ga, gb = GAP
    M.lathe(0, 0, [(RIM_R0, y), (RIM_R0, y + RIM_H), (RIM_R1, y + RIM_H), (RIM_R1, y)], m_wood, n=80,
            a0=gb, a1=ga + 2 * math.pi)
    for a in (ga, gb):
        c, s = math.cos(a), math.sin(a)
        M.flatquad((RIM_R0 * c, y, RIM_R0 * s), (RIM_R1 * c, y, RIM_R1 * s), (RIM_R1 * c, y + RIM_H, RIM_R1 * s),
                   (RIM_R0 * c, y + RIM_H, RIM_R0 * s), m_wood)
    M.lathe(0, 0, [(RIM_R0 - 0.05, y + RIM_H + 0.01), (RIM_R1 + 0.05, y + RIM_H + 0.01)], m_brass, n=80,
            a0=gb, a1=ga + 2 * math.pi)
    for k in range(N_CUPS):
        M.mark(f"cup_{k + 1}")
        p = cup_pos(k)
        M.lathe(p[0], p[2], [(CUP_OUT, y), (CUP_OUT, y + CUP_H), (CUP_IN, y + CUP_H)], m_cup[k], n=40)
        M.lathe(p[0], p[2], [(CUP_IN, y + CUP_H), (CUP_IN, y + CUP_FLOOR), (0.0, y + CUP_FLOOR)], m_cupin, n=40)
    M.mark("music_post")
    M.lathe(0, 0, [(POST_R + 0.6, y), (POST_R + 0.6, y + 0.5), (POST_R, y + 0.5), (POST_R, y + POST_H)], m_brass, n=48)
    prof = [(POST_R * math.cos(t), y + POST_H + POST_R * 0.8 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 10)]
    M.lathe(0, 0, prof, m_post, n=48)
    # ramp from the rim gap to the bench, and the bench
    M.mark("ramp")
    z_r0, z_r1 = RIM_R1 - 0.2, BENCH_Z0
    hw = 2.0
    M.flatquad((-hw, y + 0.02, z_r0), (-hw, BENCH_Y + 0.3, z_r1), (hw, BENCH_Y + 0.3, z_r1), (hw, y + 0.02, z_r0), m_felt)
    for sx in (-1, 1):
        M.aabox((sx * hw - 0.25 * (sx > 0) - 0.25, BENCH_Y, z_r0), (sx * hw + 0.25 * (sx > 0), y + 0.7, z_r1), m_wood)
    M.mark("bench")
    M.aabox((-BENCH_X, 0.0, BENCH_Z0), (BENCH_X, BENCH_Y, BENCH_Z1), m_dark)
    M.aabox((-BENCH_X, BENCH_Y, BENCH_Z0 - 0.4), (BENCH_X, BENCH_Y + 0.9, BENCH_Z0), m_wood)
    M.aabox((-BENCH_X, BENCH_Y, BENCH_Z1), (BENCH_X, BENCH_Y + 0.9, BENCH_Z1 + 0.4), m_wood)
    M.aabox((-BENCH_X - 0.4, BENCH_Y, BENCH_Z0 - 0.4), (-BENCH_X, BENCH_Y + 0.9, BENCH_Z1 + 0.4), m_wood)
    M.aabox((BENCH_X, BENCH_Y, BENCH_Z0 - 0.4), (BENCH_X + 0.4, BENCH_Y + 0.9, BENCH_Z1 + 0.4), m_wood)
    M.aabox((-BENCH_X, BENCH_Y, BENCH_Z0), (BENCH_X, BENCH_Y + 0.05, BENCH_Z1), m_felt)
    # jar on a stand behind the table
    M.mark("jar_stand")
    jx, _, jz = JAR_POS
    M.aabox((jx - 7.5, 0.0, jz - 7.5), (jx + 7.5, JAR_STAND, jz + 7.5), m_dark)
    M.aabox((jx - 7.9, JAR_STAND - 0.5, jz - 7.9), (jx + 7.9, JAR_STAND, jz + 7.9), m_brass)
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
    for name, p in {"jarTop": (0, JAR_STAND + 16, JAR_POS[2]), "tableBack": (0, TABLE_Y, -TABLE_R),
                    "tableFront": (0, TABLE_Y, TABLE_R), "benchFront": (0, BENCH_Y, BENCH_Z1),
                    "tableL": (-TABLE_R, TABLE_Y, 0), "tableR": (TABLE_R, TABLE_Y, 0)}.items():
        x, yy, z = project(p)
        print(f"{name}: ({x / W:.3f}, {yy / H:.3f})")
