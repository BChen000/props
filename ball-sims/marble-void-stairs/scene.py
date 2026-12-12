"""Builds the shaft set (stairs, railings, doors, clouds) and writes build/scene.txt for sim.c and render.c."""
import math
import os
import numpy as np
import settings as S

WALLS = {"E": 0, "W": 1, "N": 2, "S": 3}
MAT = dict(wall=0, wood=1, plaster=2, metal=3, white=4, portal=5, cable=6)
UP = np.array([0.0, 0.0, 1.0])

boxes, caps, doors, holes = [], [], [], []


def v(*a):
    return np.array(a, dtype=float)


def box(c, a0, a1, a2, h, mat, grain=0, collide=1):
    boxes.append(dict(c=np.asarray(c, float), ax=[np.asarray(a, float) for a in (a0, a1, a2)], h=np.asarray(h, float),
                      mat=MAT[mat], grain=grain, collide=collide))


def aabox(x0, x1, y0, y1, z0, z1, mat, grain=0):
    box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (1, 0, 0), (0, 1, 0), (0, 0, 1),
        ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), mat, grain)


def cap(a, b, r, mat):
    caps.append(dict(a=np.asarray(a, float), b=np.asarray(b, float), r=r, mat=MAT[mat]))


def rail_run(p0, p1, base_z0, base_z1, posts_every=0.78):
    """A cable railing from p0 to p1 (xy points); base heights are the nosing line at each end."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    n = max(1, int(math.ceil(L / posts_every)))
    for k in range(n + 1):
        f = k / n
        p = p0 + (p1 - p0) * f
        zb = base_z0 + (base_z1 - base_z0) * f
        cap((p[0], p[1], zb + 0.06), (p[0], p[1], zb + S.RAIL_H), 0.018, "metal")
    cap((p0[0], p0[1], base_z0 + S.RAIL_H), (p1[0], p1[1], base_z1 + S.RAIL_H), 0.024, "metal")
    for hw in S.WIRE_H:
        cap((p0[0], p0[1], base_z0 + hw), (p1[0], p1[1], base_z1 + hw), 0.0065, "cable")


def flight(p0, d, l, n, sides=(1,)):
    """Steps going down from p0 (top edge, middle of the width, at the landing's top) along d.
    l points to the side given by +1 in `sides`; every listed side gets a stringer board and a railing."""
    p0, d, l = (np.asarray(a, float) for a in (p0, d, l))
    rise, run, D, Wd = S.RISE, S.RUN, S.STEP_DEPTH, S.STAIR_W
    th = math.atan2(rise, run)
    st = math.radians(S.STEP_TILT)
    sd = d * math.cos(st) - UP * math.sin(st)
    su = d * math.sin(st) + UP * math.cos(st)
    for i in range(n):
        zt = p0[2] - (i + 1) * rise
        c = p0 + d * ((i + 0.5) * run + 0.01) + UP * (zt - p0[2]) - su * (D / 2)
        box(c, l, sd, su, (Wd / 2, run / 2 + 0.01, D / 2), "wood", grain=0)
    a1 = d * math.cos(th) - UP * math.sin(th)
    a2 = d * math.sin(th) + UP * math.cos(th)
    Ls = n * run / math.cos(th)
    T = rise * math.cos(th) + 0.04
    top_mid = p0 + d * (n * run / 2) + UP * (-D - n * run / 2 * math.tan(th))
    box(top_mid - a2 * (T / 2), l, a1, a2, (Wd / 2, Ls / 2, T / 2), "plaster")
    nb = -D * math.cos(th) - T
    nt = 0.06 * math.cos(th)
    for sd in sides:
        lat = l * sd * (Wd / 2 + 0.02)
        cen = p0 + lat + a1 * (Ls / 2) + a2 * ((nb + nt) / 2)
        box(cen, l, a1, a2, (0.02, Ls / 2, (nt - nb) / 2), "wood", grain=1)
        q0 = p0 + lat + d * 0.1
        q1 = p0 + lat + d * (n * run - 0.06)
        rail_run(q0[:2], q1[:2], p0[2] - 0.1 * math.tan(th), p0[2] - (n * run - 0.06) * math.tan(th))
    end = p0 + d * (n * run) - UP * (n * rise)
    return end


def landing(x0, x1, y0, y1, z_exit, exit_dir, rails=()):
    """A wooden landing whose top leans down toward exit_dir ('+x', '-x', '+y', '-y') by LANDING_TILT and is at
    z_exit on that edge. rails: edges ('N', 'S', 'E', 'W') that get a kickboard and a railing."""
    t = math.tan(math.radians(S.LANDING_TILT))
    axis = 0 if exit_dir[1] == "x" else 1
    sgn = 1 if exit_dir[0] == "+" else -1
    span = (x1 - x0) if axis == 0 else (y1 - y0)
    D = S.STEP_DEPTH
    zc = z_exit + span / 2 * t
    c = v((x0 + x1) / 2, (y0 + y1) / 2, 0)
    dvec = v(sgn, 0, 0) if axis == 0 else v(0, sgn, 0)
    lat = v(0, 1, 0) if axis == 0 else v(1, 0, 0)
    ang = math.atan(t)
    a1 = dvec * math.cos(ang) - UP * math.sin(ang)
    a2 = dvec * math.sin(ang) + UP * math.cos(ang)
    hl = (y1 - y0) / 2 if axis == 0 else (x1 - x0) / 2
    c = c + UP * zc - a2 * (D / 2)
    box(c, lat, a1, a2, (hl, span / 2 / math.cos(ang), D / 2), "wood", grain=0)

    def ztop(x, y):
        s = (x - x0) if axis == 0 else (y - y0)
        if sgn > 0:
            s = span - s
        return z_exit + s * t

    edges = dict(N=((x0, y1), (x1, y1)), S=((x0, y0), (x1, y0)), E=((x1, y0), (x1, y1)), W=((x0, y0), (x0, y1)))
    for e in rails:
        (ax_, ay_), (bx_, by_) = edges[e]
        za, zb = ztop(ax_, ay_), ztop(bx_, by_)
        off = dict(N=v(0, 0.02, 0), S=v(0, -0.02, 0), E=v(0.02, 0, 0), W=v(-0.02, 0, 0))[e]
        pa, pb = v(ax_, ay_, 0) + off, v(bx_, by_, 0) + off
        mid = (pa + pb) / 2
        dd = pb - pa
        Lr = np.linalg.norm(dd[:2])
        dd = dd / Lr
        nrm = v(-dd[1], dd[0], 0)
        box((mid[0], mid[1], (za + zb) / 2 - D / 2 + 0.03), nrm, dd, UP, (0.02, Lr / 2, D / 2 + 0.03), "wood", grain=1)
        inset = dd * 0.06
        rail_run((pa + inset)[:2], (pb - inset)[:2], za, zb)
    return ztop


def wall_point(wall, u, z, depth):
    """A point on a wall at (u, z), `depth` metres into the wall (negative = out into the shaft)."""
    s = S.S + depth
    return {"E": v(s, u, z), "W": v(-s, u, z), "N": v(u, s, z), "S": v(u, -s, z)}[wall]


def wall_box(wall, u0, u1, z0, z1, d0, d1, mat):
    p0 = wall_point(wall, u0, z0, d0)
    p1 = wall_point(wall, u1, z1, d1)
    lo, hi = np.minimum(p0, p1), np.maximum(p0, p1)
    aabox(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], mat)


def door(spec, zb):
    w, h, dp = S.DOOR_W, S.DOOR_H, S.DOOR_DEPTH
    u0, u1 = spec["u"] - w / 2, spec["u"] + w / 2
    wl = spec["wall"]
    holes.append((WALLS[wl], u0, u1, zb, zb + h))
    wall_box(wl, u0 - 0.1, u1 + 0.1, zb - 0.16, zb, -0.025, dp + 0.12, "portal")          # floor and sill
    wall_box(wl, u0 - 0.1, u1 + 0.1, zb + h, zb + h + 0.16, 0.0, dp + 0.12, "portal")      # ceiling
    wall_box(wl, u0 - 0.16, u0, zb - 0.16, zb + h + 0.16, 0.0, dp + 0.12, "portal")        # sides
    wall_box(wl, u1, u1 + 0.16, zb - 0.16, zb + h + 0.16, 0.0, dp + 0.12, "portal")
    wall_box(wl, u0 - 0.16, u1 + 0.16, zb - 0.16, zb + h + 0.16, dp, dp + 0.16, "portal")  # back
    wall_box(wl, u0 - 0.09, u0, zb - 0.0, zb + h + 0.09, -0.035, 0.0, "white")             # casing
    wall_box(wl, u1, u1 + 0.09, zb - 0.0, zb + h + 0.09, -0.035, 0.0, "white")
    wall_box(wl, u0 - 0.09, u1 + 0.09, zb + h, zb + h + 0.09, -0.035, 0.0, "white")
    doors.append(dict(spec, wall_i=WALLS[wl], zb=zb, u0=u0, u1=u1))


def build():
    boxes.clear(); caps.clear(); doors.clear(); holes.clear()
    D = {d["name"]: d for d in S.DOORS}
    s = S.S
    # ---- section A: four flights spiralling down the walls, each spilling onto the next landing
    zt = landing(-s, -0.7, 1.5, s, 0.0, "+x", rails=("S",))
    door(D["A1"], zt(D["A1"]["u"], s))
    flight((-0.7, 2.0, 0.0), (1, 0, 0), (0, -1, 0), 7)
    landing(1.15, s, 1.05, s, -1.95, "-y")
    flight((2.0, 1.05, -1.95), (0, -1, 0), (-1, 0, 0), 7)
    zt = landing(1.15, s, -s, -1.15, -3.9, "-x")
    door(D["A2"], zt(s, D["A2"]["u"]))
    flight((1.15, -2.0, -3.9), (-1, 0, 0), (0, 1, 0), 7)
    landing(-s, -0.95, -s, -1.15, -5.85, "+y")
    flight((-2.0, -1.15, -5.85), (0, 1, 0), (1, 0, 0), 7)
    # ---- section B: two doors face each other, their flights meet in the middle and one flight goes on
    zb = S.SECTION_B_Z
    zt = landing(-0.5, 0.5, 1.85, s, zb, "-y", rails=("E", "W"))
    door(D["BN"], zt(0.0, s))
    flight((0.0, 1.85, zb), (0, -1, 0), (1, 0, 0), 4, sides=(1, -1))
    zt = landing(-0.5, 0.5, -s, -1.85, zb, "+y", rails=("E", "W"))
    door(D["BS"], zt(0.0, -s))
    flight((0.0, -1.85, zb), (0, 1, 0), (1, 0, 0), 4, sides=(1, -1))
    zc_exit = zb - 4 * S.RISE - S.RISE - 0.5 * math.tan(math.radians(S.LANDING_TILT)) * 1.0
    landing(-0.5, 0.5, -0.73, 0.73, zc_exit, "-x", rails=("E",))
    flight((-0.5, 0.0, zc_exit), (-1, 0, 0), (0, 1, 0), 5, sides=(1, -1))
    # ---- the last door, alone in the void
    door(D["F"], S.FINAL_DOOR_Z)


def srgb_lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def write(path):
    build()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    L = []
    L.append(f"S {S.S} {S.Z_TOP} {S.R}")
    for b in boxes:
        a = np.concatenate(b["ax"])
        L.append("box %d %d %d " % (b["mat"], b["grain"], b["collide"]) + " ".join("%.6f" % x for x in
                 list(b["c"]) + list(a) + list(b["h"])))
    for c in caps:
        L.append("cap %d " % c["mat"] + " ".join("%.6f" % x for x in list(c["a"]) + list(c["b"]) + [c["r"]]))
    for (w, u0, u1, z0, z1) in holes:
        L.append(f"hole {w} {u0:.6f} {u1:.6f} {z0:.6f} {z1:.6f}")
    pal_names = list(S.PALETTES)
    for i, d in enumerate(doors):
        L.append("door %d %.6f %.6f %.6f %.6f %.6f %.4f %.4f %.3f %.3f %.3f %d %.3f" % (
            d["wall_i"], d["u0"], d["u1"], d["zb"], S.DOOR_H, S.DOOR_DEPTH, d["t"], d["dur"], d["burst"], d["rate"],
            d["speed"], pal_names.index(d["pal"]), d["kill"]))
    for name in pal_names:
        cols = srgb_lin(S.PALETTES[name])
        L.append("pal %d " % len(cols) + " ".join("%.5f" % x for x in cols.ravel()))
    for (wl, u, z, sz) in S.CLOUDS:
        L.append(f"cloud {WALLS[wl]} {u} {z} {sz}")
    with open(path, "w") as f:
        f.write("\n".join(L) + "\n")
    return len(boxes), len(caps), len(doors)


if __name__ == "__main__":
    print(write(os.path.join(S.BUILD, "scene.txt")))
