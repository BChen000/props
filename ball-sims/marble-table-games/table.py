"""The set: a felt table with wooden rails on a wooden base, standing on a wooden floor (the tracer's ground plane).
Curling: a long pale lane, open toward the camera, with a separate button disc in the middle of the house so it can
glow in the leader's colour (the rings themselves are painted on by bake.py). Pool: a shorter green table with six
holes cut into the felt near the rails, each with a dark cup underneath. Golf: a green course with one hole, a flag
just behind it and wooden blocks (BUMPERS).

    python3 table.py      -> build/mesh.bin, and prints the triangle count
"""
import math
import os

import numpy as np

import settings as C
from mesh import Mesh, srgb2lin

OID_FLOOR, OID_FELT, OID_RAIL, OID_BASE, OID_POCKET, OID_BUTTON, OID_POLE, OID_FLAG = 0, 10, 11, 12, 13, 14, 15, 16


def lathe(M, prof, m, cx=0.0, cz=0.0, k=96):
    """Revolve a profile [(r, y), ...] around the vertical axis through (cx, cz) (from ../marble-spin-dish)."""
    prof = np.asarray(prof, float)
    a = np.linspace(0, 2 * math.pi, k + 1)
    ca, sa = np.cos(a), np.sin(a)
    t = np.gradient(prof, axis=0)
    nr, ny = t[:, 1], -t[:, 0]
    ln = np.hypot(nr, ny) + 1e-12
    nr, ny = nr / ln, ny / ln
    n = len(prof)
    V = np.zeros((k + 1, n, 3))
    N = np.zeros((k + 1, n, 3))
    V[..., 0] = cx + ca[:, None] * prof[None, :, 0]
    V[..., 1] = prof[None, :, 1]
    V[..., 2] = cz + sa[:, None] * prof[None, :, 0]
    N[..., 0] = ca[:, None] * nr[None]
    N[..., 1] = ny[None]
    N[..., 2] = sa[:, None] * nr[None]
    idx = np.arange((k + 1) * n).reshape(k + 1, n)
    q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    M.add(V.reshape(-1, 3), f, N.reshape(-1, 3), m)


def felt(M, m):
    """The felt top at FELT_Y over the inside of the rails, with a round hole for every pocket."""
    y = C.FELT_Y
    x0, x1, z0, z1 = C.X0, C.X1, C.Z0, C.Z1
    if not C.POCKETS:
        M.flatquad((x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0), m)
        return
    from scipy.spatial import Delaunay
    hr = C.POCKET_DRAW_R
    pk = np.array(C.POCKETS, float)
    gx = np.linspace(x0, x1, int((x1 - x0) / 0.8) + 1)
    gz = np.linspace(z0, z1, int((z1 - z0) / 0.8) + 1)
    X, Z = np.meshgrid(gx, gz, indexing="ij")
    pts = np.stack([X.ravel(), Z.ravel()], 1)
    far = np.ones(len(pts), bool)
    for px, pz in pk:
        far &= np.hypot(pts[:, 0] - px, pts[:, 1] - pz) > hr + 0.35
    pts = [pts[far]]
    a = np.linspace(0, 2 * math.pi, 64, endpoint=False)
    for px, pz in pk:
        c = np.stack([px + hr * np.cos(a), pz + hr * np.sin(a)], 1)
        pts.append(c[(c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 1] >= z0) & (c[:, 1] <= z1)])
    pts = np.concatenate(pts)
    tri = Delaunay(pts).simplices
    cen = pts[tri].mean(1)
    keep = np.ones(len(tri), bool)
    for px, pz in pk:
        keep &= np.hypot(cen[:, 0] - px, cen[:, 1] - pz) > hr
    tri = tri[keep]
    v = np.stack([pts[:, 0], np.full(len(pts), y), pts[:, 1]], 1)
    # wind every triangle so its normal points up
    e1 = v[tri[:, 1]] - v[tri[:, 0]]
    e2 = v[tri[:, 2]] - v[tri[:, 0]]
    flip = np.cross(e1, e2)[:, 1] < 0
    tri[flip] = tri[flip][:, [0, 2, 1]]
    M.add(v, tri, np.repeat([[0.0, 1.0, 0.0]], len(v), 0), m)


def build_mesh(log=print):
    M = Mesh()
    m_felt = M.mat(srgb2lin(C.FELT_SRGB), 0.0, 0.5, OID_FELT)
    m_rail = M.mat(srgb2lin(C.RAIL_SRGB), 0.0, 0.5, OID_RAIL)
    m_base = M.mat(srgb2lin(C.FRAME_SRGB), 0.0, 0.5, OID_BASE)
    y, t, h = C.FELT_Y, C.RAIL_T, C.RAIL_H
    felt(M, m_felt)
    zf = C.Z1 if C.OPEN_FRONT else C.Z1 + t
    M.box((C.X0 - t - C.FRAME_T, 0.0, C.Z0 - t - C.FRAME_T), (C.X1 + t + C.FRAME_T, y - 0.02, zf + C.FRAME_T), m_base)
    M.box((C.X0 - t, y - 0.05, C.Z0 - t), (C.X0, y + h, zf), m_rail)          # left rail
    M.box((C.X1, y - 0.05, C.Z0 - t), (C.X1 + t, y + h, zf), m_rail)          # right rail
    M.box((C.X0, y - 0.05, C.Z0 - t), (C.X1, y + h, C.Z0), m_rail)            # back rail
    if not C.OPEN_FRONT:
        M.box((C.X0, y - 0.05, C.Z1), (C.X1, y + h, C.Z1 + t), m_rail)        # front rail
    if C.FRAME_T > 0:                                                          # pool: a darker frame around the rails
        f = C.FRAME_T
        M.box((C.X0 - t - f, y - 0.05, C.Z0 - t - f), (C.X0 - t, y + h * 0.8, zf + f), m_base)
        M.box((C.X1 + t, y - 0.05, C.Z0 - t - f), (C.X1 + t + f, y + h * 0.8, zf + f), m_base)
        M.box((C.X0 - t, y - 0.05, C.Z0 - t - f), (C.X1 + t, y + h * 0.8, C.Z0 - t), m_base)
        M.box((C.X0 - t, y - 0.05, zf), (C.X1 + t, y + h * 0.8, zf + f), m_base)
    if C.POCKETS:
        m_pk = M.mat(srgb2lin(C.POCKET_SRGB), 0.0, 0.5, OID_POCKET)
        r = C.POCKET_DRAW_R
        for px, pz in C.POCKETS:
            prof = [(r, y + 0.001), (r, y - 2.6), (r * 0.6, y - 2.9), (0.0, y - 2.9)]
            lathe(M, prof, m_pk, px, pz, k=64)
    for bx0, bz0, bx1, bz1 in C.BUMPERS:                                       # golf: wooden blocks
        M.box((bx0, y - 0.05, bz0), (bx1, y + h, bz1), m_rail)
    if C.GAME == "golf":                                                       # the flag just behind the hole
        hx, hz = C.POCKETS[0]
        fz = hz - C.POCKET_DRAW_R - 0.35
        m_pole = M.mat(srgb2lin((236, 236, 236)), 0.0, 0.5, OID_POLE)
        M.box((hx - 0.13, y, fz - 0.13), (hx + 0.13, y + 7.4, fz + 0.13), m_pole)
        m_flag = M.mat(srgb2lin(C.FLAG_SRGB), 0.0, 0.5, OID_FLAG)
        a, b, c = (hx + 0.1, y + 7.3, fz), (hx + 0.1, y + 5.3, fz), (hx + 3.6, y + 6.3, fz)
        v = np.array([a, b, c], float)
        for sign in (1.0, -1.0):                                               # both sides of the cloth
            nrm = np.array([0.0, 0.0, sign])
            f = np.array([[0, 1, 2]]) if sign > 0 else np.array([[0, 2, 1]])
            M.add(v, f, np.repeat(nrm[None], 3, 0), m_flag)
    if C.GAME == "curling":
        m_btn = M.mat(srgb2lin(C.FELT_SRGB), 0.0, 0.5, OID_BUTTON)   # painted by bake.py like the felt
        rb = C.RINGS[-1][0]
        lathe(M, [(rb, y + 0.006), (0.0, y + 0.006)], m_btn, C.TARGET[0], C.TARGET[1], k=128)
    log(f"mesh: {M.ntris()} triangles, {len(M.mats)} materials")
    return M


if __name__ == "__main__":
    os.makedirs(C.BUILD, exist_ok=True)
    build_mesh().write(os.path.join(C.BUILD, "mesh.bin"))
