"""Marble pack: Marble Pop's marble-run kit, carved wooden blocks and game pieces.

Everything is sized around a real 16 mm marble (R = 8 mm radius) with the proportions of the channel's own sets
(../../../ball-sims/marble-run-picture: 3.2-diameter cubes, a 1.2 R groove, a 3.6 x 3.2 R rail).

Track pieces share one rule: their path is the marble's centre line, it descends at GRADE (about 4 degrees), and a
piece starts at its 'in' socket and ends at its 'out' socket, both pointing along the path. So any pieces chain:

    run = assemble(["start_hopper", ("straight", dict(length=0.3)), ("curve", dict(turn=-90)),
                    ("spiral", dict(turns=1.5)), "wave", "finish_cup"], marbles=12)

assemble() turns each piece to the heading of the one before, lifts the whole run onto the floor, adds wooden posts
under it (a post stands on any track passing below instead of going through it) and joins the centre lines into
run.path, the line a marble follows (for animation or as a physics guide). Drop sockets point straight down: a
funnel's marble falls into the catcher placed below it.
"""
import math

import numpy as np

from .core import (Mesh, join, box_at, rbox, lathe, cylinder, sphere, torus, tube, sweep, extrude, tube_ring, text_mesh,
                   rotx, rotz, resample, path_length, weld)
from .shapes import rbox_at, slab_arc, beam
from .model import Model, model, build
from .materials import mat, TEAM, RAINBOW

PACK = "marble"

# ===================================================================== SETTINGS (shipped values)
R = 0.008                    # marble radius, metres (a 16 mm marble)
B = 6.4 * R                  # carved block size (as marble-run-picture's cubes)
RG = 1.2 * R                 # groove radius; its centre line lies on the top face
RH = 1.25 * R                # drop-hole and tunnel radius
TW, TH = 3.6 * R, 3.2 * R    # rail width and height
GRADE = 0.07                 # rails descend 7 cm per metre (about 4 degrees)
STEP = 0.004                 # path sample spacing, metres
START_Z = 0.12               # a single piece's start height (so its posts show)
POST_R = 0.2 * R
POST_EVERY = 0.09            # metres between posts along a rail
TRACK_WOOD = "wood_maple"
POST_WOOD = "wood_walnut"
BLOCK_WOOD = "wood_pine"
DARK = mat("metal_painted_black", color="#32363c", rough=0.45, metal=0.0, name="stairs_dark")
# ================================================================= END SETTINGS

TOP = 0.2 * R                # rail top surface above the marble's centre line
DOWN = np.array([0.0, 0.0, -1.0])


def rail_profile(lip_l=0.0, lip_r=0.0, w=TW, h=TH):
    """The rail's cross-section (x to the right of travel, y up, the marble centre at the origin), counter-clockwise:
    a rounded beam with a round groove; lip_l / lip_r raise a guard wall on that side (curves)."""
    rc = 0.25 * R
    yb, yt = TOP - h, TOP
    yr, yl = yt + lip_r, yt + lip_l

    def arc(cx, cy, a0, a1, n=4):
        return [(cx + rc * math.cos(a), cy + rc * math.sin(a)) for a in np.radians(np.linspace(a0, a1, n))]
    pts = arc(-w / 2 + rc, yb + rc, 180, 270) + arc(w / 2 - rc, yb + rc, 270, 360) + arc(w / 2 - rc, yr - rc, 0, 90)
    if lip_r > 0:
        pts += [(RG + 0.35 * R, yr), (RG + 0.35 * R, yt)]
    pts += [(RG * math.cos(a), yt + RG * math.sin(a)) for a in np.linspace(0, -math.pi, 21)]
    if lip_l > 0:
        pts += [(-RG - 0.35 * R, yt), (-RG - 0.35 * R, yl)]
    pts += arc(-w / 2 + rc, yl - rc, 90, 180)
    return np.array(pts)


def _rail(path, lip=(0.0, 0.0)):
    return sweep(rail_profile(*lip), path, mode="up")


def _finish_piece(m, path, kind="rail"):
    m.path = np.asarray(path, float)
    t0 = path[1] - path[0]
    t1 = path[-1] - path[-2]
    m.socket("in", path[0], t0)
    m.socket("out", path[-1], t1)
    m.params["kind"] = kind
    return m


def _start(supports):
    return np.array([0.0, 0.0, START_Z if supports else 0.0])


def _posts(m, supports, paths=None):
    if supports:
        add_supports(m, [m.path] if paths is None else paths)
    return m


# ---------------------------------------------------------------------------------------------- paths
def straight_path(length):
    n = max(2, int(math.ceil(length / STEP)) + 1)
    s = np.linspace(0, length, n)
    return np.c_[s, np.zeros(n), -GRADE * s]


def curve_path(turn, radius, grade=GRADE):
    """A turn (degrees, + left / - right) on a circle of `radius`, descending along its length."""
    a = math.radians(abs(turn))
    n = max(3, int(math.ceil(radius * a / STEP)) + 1)
    th = np.linspace(0, a, n)
    side = 1 if turn > 0 else -1
    x = radius * np.sin(th)
    y = side * radius * (1 - np.cos(th))
    return np.c_[x, y, -grade * radius * th]


# ------------------------------------------------------------------------------------------- track pieces
@model("straight", PACK, "A straight wooden rail with a groove, the basic track piece (length in metres). Sockets "
       "in/out; path is the marble's centre line.", tags=["track"])
def straight(length=0.2, supports=True):
    m = Model()
    p = straight_path(length) + _start(supports)
    m.add(_rail(p), TRACK_WOOD, "track")
    return _posts(_finish_piece(m, p), supports)


@model("curve", PACK, "A curved rail (turn in degrees, + left, - right) with a guard lip on the outside.",
       tags=["track"], variants={"right": dict(turn=-90)})
def curve(turn=90, radius=0.1, supports=True):
    m = Model()
    p = curve_path(turn, radius) + _start(supports)
    lip = (0.0, 0.9 * R) if turn > 0 else (0.9 * R, 0.0)
    m.add(_rail(p, lip), TRACK_WOOD, "track")
    return _posts(_finish_piece(m, p), supports)


@model("uturn", PACK, "A tight 180-degree hairpin with a guard lip (for zigzag runs).", tags=["track"])
def uturn(radius=0.045, left=True, supports=True):
    return curve(180 if left else -180, radius, supports)


@model("spiral", PACK, "A helix of rail around a centre pole (turns, radius); it descends at the kit's grade, so "
       "its posts stand on the turn below.", tags=["track"])
def spiral(turns=1.5, radius=0.09, left=True, supports=True):
    m = Model()
    p = curve_path(360 * turns * (1 if left else -1), radius) + _start(supports)
    m.add(_rail(p, (0.0, 0.9 * R) if left else (0.9 * R, 0.0)), TRACK_WOOD, "track")
    _finish_piece(m, p)
    c = p[0] + (0, radius if left else -radius, 0)
    m.anchor("pole", (c[0], c[1], p[:, 2].max() + 0.03))
    if supports:
        _pole(m, m.anchors["pole"])
        _arms(m, p, c, turns)
    return m


def _pole(m, top):
    x, y, z = top
    m.add(lathe([(0, 0), (0.035, 0), (0.035, 0.008), (0.012, 0.012), (0.012, z), (0.016, z + 0.01), (0, z + 0.016)],
                24).moved((x, y, 0)), POST_WOOD, "supports")


def _arms(m, p, c, turns, mat_=POST_WOOD):
    for k in range(0, len(p), max(1, int(len(p) / (3 * turns)))):
        q = p[k]
        z = q[2] + TOP - TH - 0.0015
        d = q[:2] - c[:2]
        d = d / np.linalg.norm(d)
        m.add(beam((c[0] + d[0] * 0.011, c[1] + d[1] * 0.011, z), (q[0] - d[0] * 0.3 * R, q[1] - d[1] * 0.3 * R, z),
                   0.5 * R, 0.5 * R), mat_, "supports")


@model("wave", PACK, "A straight rail with dips the marble rolls through (dips, depth).", tags=["track"])
def wave(length=0.36, dips=3, depth=0.012, supports=True):
    m = Model()
    p = straight_path(length)
    s = p[:, 0]
    p[:, 2] -= depth * np.sin(dips * math.pi * s / length) ** 2
    p = p + _start(supports)
    m.add(_rail(p), TRACK_WOOD, "track")
    return _posts(_finish_piece(m, p), supports)


@model("loop", PACK, "A vertical loop-the-loop on a stand (the marble needs speed: put a long or steep run "
       "before it).", tags=["track"])
def loop(radius=0.06, supports=True):
    m = Model()
    lead = 0.08
    n = 160
    th = np.linspace(0, 2 * math.pi, n)
    side = 1.6 * TW
    loop_p = np.c_[lead + radius * np.sin(th), side * th / (2 * math.pi), radius * (1 - np.cos(th))]
    p_in = straight_path(lead)
    p_in[:, 2] -= p_in[-1, 2]
    p_out = straight_path(lead) + (lead, side, 0)
    p = np.vstack([p_in, loop_p[1:], p_out[1:]]) + _start(supports)
    m.add(sweep(rail_profile(0.8 * R, 0.8 * R), p, mode="pt"), TRACK_WOOD, "track")
    _finish_piece(m, p)
    k_in, k_out = len(p_in), len(p_in) + n - 1
    m.guides["support"] = [p[:k_in], p[k_out:]]
    top = p[k_in + n // 2]
    m.anchor("leg_1", (top[0], -1.2 * TW, top[2] + TH))
    if supports:
        add_supports(m, m.guides["support"])
        _legs(m)
    m.add(beam((top[0], -1.2 * TW, top[2] + TH - TOP), (top[0], top[1] - 0.6 * TW, top[2] + TH - TOP), 0.6 * R, 0.6 * R),
          POST_WOOD, "track")
    return m


def _legs(m, floor=0.0):
    for k, v in m.anchors.items():
        if k.startswith("leg_") or k.endswith("/leg_1") or "/leg_" in k:
            x, y, z = v
            if z - floor > 0.004:
                m.add(cylinder(POST_R * 1.4, z - floor, 12, z0=floor).moved((x, y, 0)), POST_WOOD, "supports")
                m.add(cylinder(POST_R * 3, 0.004, 16, z0=floor).moved((x, y, 0)), POST_WOOD, "supports")


@model("start_hopper", PACK, "Where marbles are poured in: a round wooden cup that opens into a short rail "
       "(socket out).", tags=["track"])
def start_hopper(supports=True):
    m = Model()
    p = straight_path(0.09) + _start(supports) + (0.035, 0, 0)
    m.add(_rail(p), TRACK_WOOD, "track")
    c = p[0] - (0.035, 0, 0)
    floor_z = c[2] - R - 0.002
    m.add(cylinder(0.038, 0.006, 40, z0=floor_z - 0.006).moved((c[0], c[1], 0)), TRACK_WOOD, "track")
    m.add(slab_arc(0.034, 0.04, floor_z - 0.006, floor_z + 0.028, 25, 335, 40).moved((c[0], c[1], 0)), TRACK_WOOD, "track")
    m.path = p
    m.socket("out", p[-1], p[-1] - p[-2])
    m.params["kind"] = "start"
    m.anchor("pour", (c[0], c[1], floor_z + 0.03))
    return _posts(m, supports)


@model("catcher", PACK, "Catches a marble falling from a funnel or a drop tube and sends it along a short rail "
       "(socket in points down).", tags=["track"])
def catcher(supports=True):
    m = start_hopper(supports)
    c = np.array(m.anchors["pour"])
    m.sockets.insert(0, dict(name="in", pos=(c[0], c[1], c[2] + 0.02), dir=(0.0, 0.0, -1.0)))
    m.params["kind"] = "catcher"
    return m


@model("finish_cup", PACK, "The end of a run: a short rail that tips the marbles into a round wooden tray "
       "(socket in).", tags=["track"])
def finish_cup(supports=True, tray_r=0.07):
    m = Model()
    p = straight_path(0.05) + _start(supports)
    m.add(_rail(p), TRACK_WOOD, "track")
    c = p[-1] + (tray_r - 0.01, 0, 0)
    z_floor = p[-1, 2] - 0.05
    m.add(lathe([(0, z_floor - 0.008), (tray_r + 0.006, z_floor - 0.008), (tray_r + 0.006, z_floor + 0.024),
                 (tray_r, z_floor + 0.024), (tray_r, z_floor), (0, z_floor)], 48).moved((c[0], c[1], 0)), TRACK_WOOD, "tray")
    m.add(cylinder(tray_r, 0.002, 48, z0=z_floor).moved((c[0], c[1], 0)), "felt_green", "tray")
    m.path = p
    m.socket("in", p[0], p[1] - p[0])
    m.params["kind"] = "finish"
    m.anchor("tray", (c[0], c[1], z_floor + R))
    return _posts(m, supports)


@model("funnel", PACK, "A wide wooden funnel: marbles roll in along the rim and spiral down through the hole in "
       "the middle (socket in on the rim, socket out points down under the hole).", tags=["track"])
def funnel(radius=0.13, supports=True):
    m = Model()
    hole = 1.6 * R
    depth = 0.07
    prof = []
    for k in range(25):
        t = k / 24
        r = hole + (radius - hole) * t
        z = -depth * (1 - t) ** 2.2
        prof.append((r, z))
    top = prof[::-1]
    bottom = [(r, z - 0.006) for r, z in prof]
    shell = lathe(bottom + [(radius + 0.008, 0.002), (radius + 0.008, 0.008)] + top, 64)
    z0 = START_Z + depth + 0.02 if supports else 0.0
    m.add(shell.moved((0, 0, z0)), TRACK_WOOD, "track")
    feed = straight_path(0.12)
    feed = feed - feed[-1] + (0.0, -radius + 0.012, z0 + R * 0.4)
    m.add(_rail(feed), TRACK_WOOD, "track")
    m.path = np.vstack([feed, (0.0, 0.0, z0 - depth)])
    m.socket("in", feed[0], feed[1] - feed[0])
    m.socket("out", (0.0, 0.0, z0 - depth - 0.012), DOWN)
    m.params["kind"] = "funnel"
    m.guides["support"] = [feed]
    for k in range(3):
        a = math.radians(90 + 120 * k)
        rr = 0.8 * radius
        t = (rr - hole) / (radius - hole)
        m.anchor(f"leg_{k + 1}", (rr * math.cos(a), rr * math.sin(a), z0 - depth * (1 - t) ** 2.2 - 0.006))
    if supports:
        add_supports(m, [feed])
        _legs(m)
    return m


@model("drop_tube", PACK, "A clear vertical tube marbles fall through (socket in at the top, out at the bottom, "
       "both pointing down).", tags=["track"])
def drop_tube(height=0.12, supports=True):
    m = Model()
    z0 = 0.03 if supports else 0.0
    m.add(tube_ring(1.6 * R, 1.35 * R, height, 32, z0=z0), "plastic_clear", "track")
    m.add(tube_ring(1.9 * R, 1.6 * R, 0.006, 32, z0=z0 + height - 0.006), TRACK_WOOD, "track")
    m.path = np.array([(0, 0, z0 + height), (0, 0, z0)])
    m.socket("in", (0, 0, z0 + height + 0.01), DOWN)
    m.socket("out", (0, 0, z0 - 0.005), DOWN)
    m.params["kind"] = "drop"
    m.guides["support"] = []
    m.anchor("leg_1", (0, 1.6 * R + 0.004, z0 + height))
    if supports:
        _legs(m)
    return m


PIECES = ["straight", "curve", "uturn", "spiral", "wave", "loop", "start_hopper", "catcher", "finish_cup", "funnel",
          "drop_tube"]


# ---------------------------------------------------------------------------------------------- supports
def add_supports(m, paths, every=POST_EVERY, floor=0.0):
    """Wooden posts under rails: one every `every` metres along each path, from the floor (or from the top of any
    track passing below) up to the rail's underside."""
    allp = np.concatenate([np.asarray(p) for p in paths])
    posts = []
    for p in paths:
        p = np.asarray(p, float)
        L = path_length(p)
        if L < 1e-6:
            continue
        n = max(1, int(L // every))
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        for k in range(n + 1):
            s = min(L - 0.01, max(0.01, (k + 0.5) * L / (n + 1)))
            q = np.array([np.interp(s, d, p[:, i]) for i in range(3)])
            top = q[2] + TOP - TH
            near = np.linalg.norm(allp[:, :2] - q[:2], axis=1) < TW * 0.75
            below = allp[near & (allp[:, 2] < q[2] - TH)]
            base = (below[:, 2].max() + TOP) if len(below) else floor
            if top - base < 0.004:
                continue
            posts.append(cylinder(POST_R, top - base, 10, z0=base).moved((q[0], q[1], 0)))
            if base == floor:
                posts.append(cylinder(POST_R * 2.4, 0.004, 16, z0=floor).moved((q[0], q[1], 0)))
    if posts:
        m.add(join(*posts), POST_WOOD, "supports")
    return m


# ------------------------------------------------------------------------------------------------ assembly
def _heading(d):
    return math.atan2(d[1], d[0])


def assemble(spec, supports=True, marbles=0, colours=None, name="marble_run"):
    """Chains track pieces into one run. spec: piece names or (name, kwargs); a kwarg 'drop' (metres) sets the fall
    under a drop socket and 'yaw' (degrees) turns a piece that hangs under one. Returns a Model whose path is the
    whole centre line and whose sockets are each piece's, prefixed 'NN_piece/'."""
    out = Model(name)
    paths, prev, heading = [], None, 0.0
    placed_all = []
    for k, item in enumerate(spec):
        nm, kw = (item, {}) if isinstance(item, str) else (item[0], dict(item[1]))
        drop = kw.pop("drop", 0.07)
        yaw = math.radians(kw.pop("yaw", 0.0))
        piece = build(nm, supports=False, **kw)
        ins = [s for s in piece.sockets if s["name"] == "in"]
        if prev is None or not ins:
            Rz, t = np.eye(3), np.zeros(3)
            if prev is not None:
                t = np.asarray(prev["pos"]) - (0, 0, drop)
        else:
            s_in = ins[0]
            pdir, idir = np.asarray(prev["dir"]), np.asarray(s_in["dir"])
            if pdir[2] < -0.99:                                   # falling: the next piece hangs under the drop
                heading = heading + yaw
                Rz = rotz(heading - (_heading(idir) if abs(idir[2]) < 0.99 else 0.0))
                t = np.asarray(prev["pos"]) - (0, 0, drop) - Rz @ np.asarray(s_in["pos"])
            else:
                heading = _heading(pdir)
                Rz = rotz(heading - _heading(idir))
                t = np.asarray(prev["pos"]) - Rz @ np.asarray(s_in["pos"])
        placed = piece.transformed(Rz, t)
        outs = [s for s in placed.sockets if s["name"] == "out"]
        if outs and abs(outs[0]["dir"][2]) < 0.99:
            heading = _heading(outs[0]["dir"])
        out.merge(placed, f"{k:02d}_{nm}/")
        placed_all.append((nm, placed))
        if placed.path is not None:
            paths.append(np.asarray(placed.path))
        prev = outs[0] if outs else None
    lo = out.bounds()[0][2]
    shift = np.array([0.0, 0.0, 0.004 - lo]) if supports else np.array([0.0, 0.0, -lo])
    out = out.transformed(t=shift)
    paths = [p + shift for p in paths]
    if supports:
        rails = []
        for nm, pc in placed_all:
            pc = pc.transformed(t=shift)
            if "support" in pc.guides:
                rails += pc.guides["support"]
            elif pc.path is not None:
                rails.append(pc.path)
        add_supports(out, rails)
        _legs(out)
        for k, v in list(out.anchors.items()):
            if k.endswith("/pole"):
                _pole(out, v)
    out.path = np.vstack(paths) if paths else None
    if marbles and out.path is not None:
        cols = colours or list(TEAM)
        pth = resample(out.path, STEP)
        L = path_length(pth)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pth, axis=0), axis=1))]
        for i in range(marbles):
            s = L * (i + 0.5) / marbles
            q = np.array([np.interp(s, d, pth[:, j]) for j in range(3)])
            c = cols[i % len(cols)]
            out.add(sphere(R, 24, c=q), f"marble_{c}" if c in TEAM else mat("marble_red", color=c, name=f"marble_{i}"),
                    f"marble_{i + 1}", pivot=q)
    return out


# --------------------------------------------------------------------------------------- carved blocks
# The cubes are built exactly, with no boolean tricks: the top face is a height field sampled on a grid fitted to the
# groove (Cartesian, polar around a corner for the curve, polar around the middle for a hole), the sides drop from
# its edge to the floor, and holes get their own walls. So faces are flat, grooves are smooth and edges are crisp.


def _groove_depth(d):
    return np.sqrt(np.maximum(RG * RG - d * d, 0.0))


def _seg_dist2d(P, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[..., None] * ab), axis=-1)


def _hf_block(top_xy, top_z, quads, outer, inner=None, inner_bottom=None):
    """Solid from a sampled top face. top_xy (n, 2), top_z (n,), quads over those vertices (CCW from above),
    outer: boundary vertex loop (CCW from above), inner: hole loop (CW from above) whose wall drops to
    inner_bottom (0 = through the block)."""
    from .core import triangulate
    n = len(top_xy)
    V = [np.c_[top_xy, top_z]]
    F = [tuple(q) for q in quads]
    V.append(np.c_[top_xy[outer], np.zeros(len(outer))])
    for i in range(len(outer)):
        j = (i + 1) % len(outer)
        if np.linalg.norm(top_xy[outer[i]] - top_xy[outer[j]]) < 1e-12:
            continue
        F.append((n + i, n + j, outer[j], outer[i]))
    holes2d = []
    if inner is not None:
        zb = np.broadcast_to(np.asarray(0.0 if inner_bottom is None else inner_bottom, float), (len(inner),))
        base2 = n + len(outer)
        V.append(np.c_[top_xy[inner], zb])
        for i in range(len(inner)):
            j = (i + 1) % len(inner)
            F.append((base2 + i, base2 + j, inner[j], inner[i]))
        if np.allclose(zb, 0.0):
            holes2d = [top_xy[inner]]
    pts, tri = triangulate(top_xy[outer], holes2d)
    off = sum(len(v) for v in V)
    V.append(np.c_[pts, np.zeros(len(pts))])
    F += [(off + a, off + c, off + b) for a, b, c in tri]
    return weld(Mesh(np.concatenate(V), F), 1e-9)


def _samples(lo, hi, grooves=(), step=0.0016, n_groove=28):
    """Sorted sample positions on [lo, hi]: about `step` apart, plus each groove interval (c - RG .. c + RG)
    sampled evenly by angle across its round bottom, so the rims fall exactly on samples."""
    pts = list(np.linspace(lo, hi, max(2, int(round((hi - lo) / step)) + 1)))
    for c in grooves:
        a = np.linspace(-math.pi / 2, math.pi / 2, n_groove + 1)
        g = c + RG * np.sin(a)
        pts = [x for x in pts if abs(x - c) > RG + step * 0.35] + list(g)
    pts = np.unique(np.round(np.clip(pts, lo, hi), 12))
    return pts


def _cartesian_top(depth_fn, xs, ys):
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    nx, ny = len(xs) - 1, len(ys) - 1
    xy = np.c_[X.ravel(), Y.ravel()]
    z = B - depth_fn(xy)
    idx = lambda i, j: i * (ny + 1) + j
    quads = [(idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)) for i in range(nx) for j in range(ny)]
    outer = [idx(i, 0) for i in range(nx)] + [idx(nx, j) for j in range(ny)] + \
            [idx(i, ny) for i in range(nx, 0, -1)] + [idx(0, j) for j in range(ny, 0, -1)]
    return xy, z, quads, outer


def _polar_corner_top(depth_fn, nt=64):
    """Top face sampled on rays from the south-west corner (for the curved groove around that corner). Radii up to
    the groove's outer rim are the same on every ray (so the rims are exact); beyond it they stretch to the edge."""
    th = np.linspace(0, math.pi / 2, nt + 1)
    rmax = B / np.maximum(np.cos(th), np.sin(th))
    inner_r = _samples(0.0, B / 2 + RG, grooves=(B / 2,))
    outer_n = 14
    xy = [(-B / 2, -B / 2)]
    rows = []
    for j in range(nt + 1):
        rr = list(inner_r[1:]) + list(np.linspace(B / 2 + RG, rmax[j], outer_n + 1)[1:])
        rows.append(rr)
        for r in rr:
            xy.append((-B / 2 + r * math.cos(th[j]), -B / 2 + r * math.sin(th[j])))
    xy = np.array(xy)
    nr = len(rows[0])
    idx = lambda k, j: 0 if k == 0 else 1 + j * nr + (k - 1)
    quads = []
    for j in range(nt):
        for k in range(nr):
            q = (idx(k, j), idx(k + 1, j), idx(k + 1, j + 1), idx(k, j + 1))
            quads.append(q if k else q[:3])
    outer = [idx(k, 0) for k in range(nr)] + [idx(nr, j) for j in range(nt)] + [idx(k, nt) for k in range(nr, 0, -1)]
    return xy, B - depth_fn(xy), quads, outer


def _polar_centre_top(depth_fn, hole=RH, nr=40, dense_at=None):
    """Top face sampled on rays from the middle, from a hole's edge out to the cube's edge; the four corners are
    exact, and rays crowd around the direction `dense_at` (degrees) where a groove leaves the hole."""
    th = list(np.radians(np.arange(0, 360, 3.0)))
    if dense_at is not None:
        th += list(np.radians(np.arange(dense_at - 50, dense_at + 50.01, 0.6)))
    th += list(np.radians([45, 135, 225, 315]))
    th = np.unique(np.round(np.mod(th, 2 * math.pi), 10))
    nt = len(th)
    rmax = (B / 2) / np.maximum(np.abs(np.cos(th)), np.abs(np.sin(th)))
    xy = []
    for j in range(nt):
        for k in range(nr + 1):
            r = hole + (rmax[j] - hole) * (k / nr) ** 1.3
            xy.append((r * math.cos(th[j]), r * math.sin(th[j])))
    xy = np.array(xy)
    idx = lambda k, j: (j % nt) * (nr + 1) + k
    quads = [(idx(k, j), idx(k + 1, j), idx(k + 1, j + 1), idx(k, j + 1)) for j in range(nt) for k in range(nr)]
    outer = [idx(nr, j) for j in range(nt)]
    inner = [idx(0, j) for j in range(nt - 1, -1, -1)]
    return xy, B - depth_fn(xy), quads, outer, inner, th


def _block_mesh(kind):
    if kind == "plain":
        return rbox(B, B, B, 0.12 * R, 2, (0, 0, B / 2))
    if kind == "straight":
        xy, z, q, o = _cartesian_top(lambda P: _groove_depth(np.abs(P[:, 1])), np.linspace(-B / 2, B / 2, 5),
                                     _samples(-B / 2, B / 2, (0.0,)))
        return _hf_block(xy, z, q, o)
    if kind == "cross":
        ax = _samples(-B / 2, B / 2, (0.0,))
        xy, z, q, o = _cartesian_top(lambda P: np.maximum(_groove_depth(np.abs(P[:, 1])), _groove_depth(np.abs(P[:, 0]))),
                                     ax, ax)
        return _hf_block(xy, z, q, o)
    if kind == "curve":
        c = np.array([-B / 2, -B / 2])
        xy, z, q, o = _polar_corner_top(lambda P: _groove_depth(np.abs(np.linalg.norm(P - c, axis=1) - B / 2)))
        return _hf_block(xy, z, q, o)
    if kind == "drop":
        xy, z, q, o, i, th = _polar_centre_top(lambda P: _groove_depth(_seg_dist2d(P, (-B / 2 - 0.01, 0), (0, 0))),
                                               dense_at=180.0)
        return _hf_block(xy, z, q, o, i, 0.0)
    raise ValueError(kind)


def _tunnel_block(zt, n_x=24, n_psi=48):
    """A cube with a tunnel along X at height zt and a hole down into it from the middle of the top."""
    parts = []
    xy, z, q, o, inner, th = _polar_centre_top(lambda P: np.zeros(len(P)))
    parts.append(Mesh(np.c_[xy, z], [tuple(t) for t in q]))
    phi = np.arctan2(xy[inner][:, 1], xy[inner][:, 0])
    zb = zt + RH * np.abs(np.cos(phi))
    m = len(inner)
    hole_v = np.vstack([np.c_[xy[inner], np.full(m, B)], np.c_[xy[inner], zb]])
    parts.append(Mesh(hole_v, [(m + i, m + (i + 1) % m, (i + 1) % m, i) for i in range(m)]))
    ang = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    circ = np.c_[RH * np.cos(ang), zt + RH * np.sin(ang)]
    sq = np.array([(-B / 2, 0.0), (B / 2, 0.0), (B / 2, B), (-B / 2, B)])
    from .core import triangulate
    pts, tri = triangulate(sq, [circ])
    for sx in (-1, 1):
        fm = Mesh(np.c_[np.full(len(pts), sx * B / 2), pts[:, 0], pts[:, 1]], tri)
        f0 = fm.f[0]
        n_ = np.cross(fm.v[f0[1]] - fm.v[f0[0]], fm.v[f0[2]] - fm.v[f0[0]])
        parts.append(fm if n_[0] * sx > 0 else fm.flipped())
    for sy in (-1, 1):
        y = sy * B / 2
        q4 = Mesh(np.array([(-B / 2, y, 0), (B / 2, y, 0), (B / 2, y, B), (-B / 2, y, B)]), [(0, 1, 2, 3)])
        parts.append(q4 if sy < 0 else q4.flipped())
    parts.append(Mesh(np.array([(-B / 2, -B / 2, 0), (B / 2, -B / 2, 0), (B / 2, B / 2, 0), (-B / 2, B / 2, 0)]),
                      [(3, 2, 1, 0)]))
    xs = np.linspace(-B / 2, B / 2, n_x + 1)
    ps = np.linspace(0, 2 * math.pi, n_psi + 1)
    tv = [(x, RH * math.sin(p_), zt + RH * math.cos(p_)) for x in xs for p_ in ps]
    tf = []
    for i in range(n_x):
        for j in range(n_psi):
            xc, pc = (xs[i] + xs[i + 1]) / 2, (ps[j] + ps[j + 1]) / 2
            if math.cos(pc) > 0 and abs(xc) < RH * math.cos(pc):
                continue
            a = i * (n_psi + 1) + j
            tf.append((a + 1, a + n_psi + 2, a + n_psi + 1, a))
    parts.append(Mesh(np.array(tv), tf))
    return join(*parts)


def _block(mesh, sockets, wood=BLOCK_WOOD):
    m = Model()
    m.add(mesh, wood)
    m.smooth = 30.0
    for name, pos, d in sockets:
        m.socket(name, pos, d)
    m.params["kind"] = "block"
    return m


E = 0.02 * B
ZG = B - (RG - R)            # marble centre height in a top groove


@model("block_plain", PACK, "A plain wooden cube of the carved-block set (3.2 marble diameters).", tags=["blocks"])
def block_plain():
    return _block(_block_mesh("plain"), [])


@model("block_straight", PACK, "A wooden cube with a straight groove along X (sockets west/east).", tags=["blocks"])
def block_straight():
    return _block(_block_mesh("straight"), [("west", (-B / 2, 0, ZG), (1, 0, 0)), ("east", (B / 2, 0, ZG), (1, 0, 0))])


@model("block_curve", PACK, "A wooden cube whose groove turns 90 degrees, from the west face to the south face.",
       tags=["blocks"])
def block_curve():
    return _block(_block_mesh("curve"), [("west", (-B / 2, 0, ZG), (1, 0, 0)), ("south", (0, -B / 2, ZG), (0, -1, 0))])


@model("block_cross", PACK, "A wooden cube with two crossing grooves.", tags=["blocks"])
def block_cross():
    return _block(_block_mesh("cross"), [("west", (-B / 2, 0, ZG), (1, 0, 0)), ("east", (B / 2, 0, ZG), (1, 0, 0)),
                                         ("south", (0, -B / 2, ZG), (0, -1, 0)), ("north", (0, B / 2, ZG), (0, 1, 0))])


@model("block_drop", PACK, "A wooden cube: a groove from the west face ends in a hole straight down through the "
       "block (socket out points down).", tags=["blocks"])
def block_drop():
    return _block(_block_mesh("drop"), [("west", (-B / 2, 0, ZG), (1, 0, 0)), ("out", (0, 0, -0.002), (0, 0, -1))])


@model("block_tunnel", PACK, "A wooden cube with a tunnel through its lower half, west to east, and a hole down "
       "into it from the middle of the top, under block_drop's hole (a marble dropped in rolls out the east "
       "face).", tags=["blocks"])
def block_tunnel():
    zt = 0.36 * B
    return _block(_tunnel_block(zt), [("in", (0, 0, B + 0.004), (0, 0, -1)), ("east", (B / 2, 0, zt - RH + R), (1, 0, 0))])


def blocks(layout, name="block_tower", woods=("wood_pine", "wood_maple")):
    """Places carved blocks on the cube grid: layout = [(name, (i, j, k), quarter_turns)], k = layer (0 on the
    floor); neighbouring cubes alternate between the two woods. Returns one model."""
    out = Model(name)
    cache = {}
    for n, (nm, (i, j, k), rot) in enumerate(layout):
        wood = woods[(i + j + k) % len(woods)]
        if (nm, wood) not in cache:
            piece = build(nm)
            for p in piece.parts.values():
                p.prims = [(mesh, mat(wood)) for mesh, _ in p.prims]
            cache[(nm, wood)] = piece
        piece = cache[(nm, wood)].transformed(rotz(math.radians(90 * rot)), (i * B, j * B, k * B))
        out.merge(piece, f"{n:02d}_{nm}/")
    out.smooth = 30.0
    return out


# -------------------------------------------------------------------------------------------- marbles
@model("marble", PACK, "A glossy marble in a Marble Pop team colour (colour = red, blue, green, yellow, purple, "
       "orange, pink, cyan); every colour is exported.", tags=["marble"],
       variants={c: dict(colour=c) for c in ("blue", "green", "yellow", "purple", "orange", "pink", "cyan")})
def marble(colour="red", r=R):
    m = Model()
    m.add(sphere(r, 32, 16, c=(0, 0, r)), f"marble_{colour}" if colour in TEAM else mat("marble_red", color=colour,
                                                                                      name="marble_custom"))
    m.smooth = 80.0
    return m


@model("marble_cats_eye", PACK, "A clear glass marble with a twisted coloured vane inside (colour).", tags=["marble"])
def marble_cats_eye(colour="blue", r=R):
    m = Model()
    m.add(sphere(r, 32, 16, c=(0, 0, r)), "glass_clear", "glass")
    n = 24
    for k in range(3):
        v, f = [], []
        for j in range(n + 1):
            t = j / n
            z = -0.82 * r + 1.64 * r * t
            w = 0.36 * r * math.sin(math.pi * t) ** 0.6
            a = math.radians(120 * k) + 2.2 * t
            v += [(0, 0, z), (w * math.cos(a), w * math.sin(a), z)]
        for j in range(n):
            f.append((2 * j, 2 * j + 2, 2 * j + 3, 2 * j + 1))
        vane = Mesh(np.array(v) + (0, 0, r), f)
        m.add(vane, mat("glossy_red", color=TEAM.get(colour, colour), double=True, name=f"vane_{colour}"), "vane")
    m.smooth = 80.0
    return m


@model("steel_ball", PACK, "A polished steel ball bearing (r sets the size; the marble-balance Shorts use them).",
       tags=["marble"])
def steel_ball(r=R):
    m = Model()
    m.add(sphere(r, 32, 16, c=(0, 0, r)), "chrome")
    m.smooth = 80.0
    return m


@model("marble_buddy", PACK, "A marble with big googly eyes and a smile: a mascot-style character marble "
       "(colour; the pupils are their own parts, pupil_l and pupil_r, so they can look around).",
       tags=["marble", "character"], variants={"blue": dict(colour="blue"), "yellow": dict(colour="yellow")})
def marble_buddy(colour="red", r=R * 4):
    m = Model()
    c = np.array([0, 0, r])
    m.add(sphere(r, 40, 20, c=c), f"glossy_{colour}" if colour in TEAM else mat("glossy_red", color=colour, name="buddy"),
          "body")
    er = 0.36 * r
    for side, x in (("l", -0.36 * r), ("r", 0.36 * r)):
        eye_c = c + (x, -0.8 * r, 0.32 * r)
        m.add(sphere(er, 28, 14, c=eye_c), "eye_white", "body")
        pc = eye_c + (0.08 * er * (1 if side == "l" else -1), -0.78 * er, -0.05 * er)
        m.part(f"pupil_{side}", pivot=eye_c, motion=dict(kind="rotate", axis=(0, 0, 1), range=[-40, 40], unit="deg"))
        m.add(sphere(0.42 * er, 20, 10, c=pc), "eye_black", f"pupil_{side}")
        m.add(sphere(0.12 * er, 10, 6, c=pc + (-0.12 * er, -0.36 * er, 0.16 * er)), "eye_white", f"pupil_{side}")
    a = np.radians(np.linspace(205, 335, 20))
    smile = np.c_[0.42 * r * np.cos(a), np.full(20, 0.0), 0.36 * r * np.sin(a) + 0.02 * r]
    smile = smile @ rotx(math.radians(-8)).T
    sm = []
    for q in smile:
        dirv = np.array([q[0], -math.sqrt(max(r * r - q[0] ** 2 - q[2] ** 2, 0)), q[2]])
        sm.append(c + dirv * 1.002)
    m.add(tube(np.array(sm), 0.035 * r, 8), "eye_black", "body")
    m.smooth = 70.0
    return m


# ------------------------------------------------------------------------------------------ game pieces
@model("peg", PACK, "A brass peg with a domed top (peg boards, Plinko).", tags=["obstacle"])
def peg(h=0.03, r=0.25 * R * 2):
    m = Model()
    m.add(lathe([(0, 0), (r * 1.6, 0), (r * 1.6, 0.002), (r, 0.004), (r, h - r), (r * 0.7, h - r * 0.3), (0, h)], 20),
          "brass")
    return m


@model("bumper", PACK, "A pinball-style bumper: a chrome post with a black rubber ring that marbles bounce off.",
       tags=["obstacle"])
def bumper(r=2.2 * R):
    m = Model()
    m.add(cylinder(r * 0.45, 0.03, 20), "chrome")
    m.add(torus(r * 0.75, r * 0.28, 32, 12).moved((0, 0, 0.018)), "rubber_black")
    m.add(lathe([(0, 0.03), (r * 0.6, 0.03), (r * 0.55, 0.036), (0, 0.038)], 20), mat("led_red", name="bumper_cap"))
    return m


@model("spinner", PACK, "A paddle wheel on an axle between two posts; marbles knock it round (part wheel; motion: "
       "rotate about X).", tags=["obstacle"])
def spinner(r=0.035, blades=8):
    m = Model()
    zc = r + 0.012
    for sx in (-1, 1):
        m.add(rbox_at(sx * 0.024 - 0.004, -0.006, 0, sx * 0.024 + 0.004, 0.006, zc + 0.008, 0.002), POST_WOOD, "frame")
        m.add(rbox_at(sx * 0.024 - 0.008, -0.015, 0, sx * 0.024 + 0.008, 0.015, 0.006, 0.002), POST_WOOD, "frame")
    m.add(cylinder(0.0025, 0.056, 10, z0=-0.028).ry(90).moved((0, 0, zc)), "steel", "frame")
    m.part("wheel", pivot=(0, 0, zc), motion=dict(kind="rotate", axis=(1, 0, 0), range=[0, 360], unit="deg"))
    m.add(cylinder(0.008, 0.03, 16, z0=-0.015).ry(90).moved((0, 0, zc)), mat("plastic_red", color=TEAM["yellow"],
                                                                         name="spinner_hub"), "wheel")
    for k in range(blades):
        bl = box_at(-0.011, -0.0012, 0.006, 0.011, 0.0012, r).rx(360 * k / blades)
        m.add(bl.moved((0, 0, zc)), "plastic_red" if k % 2 else "plastic_yellow", "wheel")
    return m


@model("seesaw", PACK, "A seesaw plank on a triangular pivot; marbles landing on one end tip it (part plank; "
       "motion: rotate about Y).", tags=["obstacle"])
def seesaw(L=0.24):
    m = Model()
    tri = np.array([(-0.03, 0.0), (0.03, 0.0), (0.0, 0.05)])
    m.add(extrude(tri, 0.04, -0.02).rx(90), POST_WOOD, "base")
    m.part("plank", pivot=(0, 0, 0.05), motion=dict(kind="rotate", axis=(0, 1, 0), range=[-14, 14], unit="deg"))
    prof = rail_profile(0.6 * R, 0.6 * R)
    path = np.array([(-L / 2, 0, 0.05 + TH - TOP + 0.002), (L / 2, 0, 0.05 + TH - TOP + 0.002)])
    m.add(sweep(prof, path, mode="up"), TRACK_WOOD, "plank")
    m.add(cylinder(0.004, 0.05, 10, z0=-0.025).rx(90).moved((0, 0, 0.05)), "steel", "base")
    return m


@model("flap_gate", PACK, "A hinged flap across the track that marbles push open (part flap; motion: rotate about X "
       "at its hinge).", tags=["obstacle"])
def flap_gate():
    m = Model()
    w = TW + 0.01
    for sx in (-1, 1):
        m.add(rbox_at(sx * w / 2 - 0.003, -0.004, 0, sx * w / 2 + 0.003, 0.004, 0.045, 0.0015), POST_WOOD, "frame")
    m.add(rbox_at(-w / 2 - 0.003, -0.004, 0.04, w / 2 + 0.003, 0.004, 0.046, 0.0015), POST_WOOD, "frame")
    m.part("flap", pivot=(0, 0, 0.04), motion=dict(kind="rotate", axis=(1, 0, 0), range=[0, 80], unit="deg"))
    m.add(box_at(-w / 2 + 0.002, -0.001, 0.012, w / 2 - 0.002, 0.001, 0.04), "plastic_clear", "flap")
    return m


@model("bell", PACK, "A brass bell hanging from a small wooden gallows; a marble rolling past strikes it (part "
       "bell; motion: swing about X).", tags=["obstacle", "music"])
def bell():
    m = Model()
    m.add(rbox_at(-0.025, -0.02, 0, 0.025, 0.02, 0.006, 0.002), POST_WOOD, "frame")
    m.add(rbox_at(-0.004, 0.012, 0, 0.004, 0.02, 0.1, 0.0015), POST_WOOD, "frame")
    m.add(rbox_at(-0.004, -0.03, 0.094, 0.004, 0.02, 0.1, 0.0015), POST_WOOD, "frame")
    m.part("bell", pivot=(0, -0.022, 0.094), motion=dict(kind="rotate", axis=(1, 0, 0), range=[-25, 25], unit="deg"))
    prof = [(0, 0.09), (0.006, 0.09), (0.008, 0.082), (0.015, 0.075), (0.017, 0.06), (0.021, 0.05), (0.022, 0.046),
            (0.019, 0.046), (0.016, 0.055), (0.013, 0.07), (0, 0.074)]
    m.add(lathe(prof, 32).moved((0, -0.022, 0)), "brass", "bell")
    m.add(sphere(0.004, 10, c=(0, -0.022, 0.05)), "brass", "bell")
    return m


@model("bin", PACK, "A collection bin with a clear front and a number on top (n), for 'which bin wins' races.",
       tags=["game"], variants={"2": dict(n=2), "3": dict(n=3)})
def bin(n=1, w=0.06, d=0.05, h=0.08):
    m = Model()
    t = 0.003
    m.add(join(box_at(-w / 2, -d / 2, 0, w / 2, d / 2, t), box_at(-w / 2, d / 2 - t, 0, w / 2, d / 2, h),
               box_at(-w / 2, -d / 2, 0, -w / 2 + t, d / 2, h), box_at(w / 2 - t, -d / 2, 0, w / 2, d / 2, h)),
          TRACK_WOOD)
    m.add(box_at(-w / 2 + t, -d / 2, t, w / 2 - t, -d / 2 + 0.002, h), "plastic_clear")
    m.add(text_mesh(str(n), 0.022, 0.003).rx(90).moved((0, -d / 2 + 0.002, h + 0.016)),
          mat("plastic_red", color=TEAM["yellow"], name="bin_number"))
    m.add(box_at(-0.016, -d / 2 + 0.002, h, 0.016, -d / 2 + 0.006, h + 0.03), TRACK_WOOD)
    return m


@model("finish_arch", PACK, "A finish-line arch over the track with a checkered banner reading FINISH.",
       tags=["game", "race"])
def finish_arch(span=0.16, h=0.14):
    m = Model()
    for sx in (-1, 1):
        m.add(rbox_at(sx * span / 2 - 0.006, -0.006, 0, sx * span / 2 + 0.006, 0.006, h + 0.03, 0.002), "white_matte")
        m.add(rbox_at(sx * span / 2 - 0.012, -0.012, 0, sx * span / 2 + 0.012, 0.012, 0.006, 0.002), "white_matte")
    n, rows = 12, 2
    cw = (span + 0.012) / n
    ch = 0.03 / rows
    blk, wht = [], []
    for i in range(n):
        for j in range(rows):
            sq = box_at(-span / 2 - 0.006 + i * cw, -0.004, h + j * ch, -span / 2 - 0.006 + (i + 1) * cw, 0.004,
                        h + (j + 1) * ch)
            (blk if (i + j) % 2 else wht).append(sq)
    m.add(join(*blk), "plastic_black")
    m.add(join(*wht), "plastic_white")
    tm = text_mesh("FINISH", 0.016, 0.002).rx(90)
    m.add(rbox_at(-0.045, -0.0045, h + 0.034, 0.045, 0.0045, h + 0.058, 0.003), "plastic_red")
    m.add(tm.moved((0, -0.0046, h + 0.046)), "plastic_white")
    return m


@model("flag", PACK, "A pennant flag on a pole in a team colour (colour).", tags=["game", "race"],
       variants={c: dict(colour=c) for c in ("blue", "green", "yellow")})
def flag(colour="red", h=0.12):
    m = Model()
    m.add(cylinder(0.0018, h, 8), "chrome")
    m.add(sphere(0.003, 8, c=(0, 0, h)), "gold")
    nx = 10
    v, f = [], []
    for i in range(nx + 1):
        t = i / nx
        wv = 0.004 * math.sin(t * 2.5 * math.pi)
        half = 0.016 * (1 - t)
        v += [(t * 0.06, wv, h - 0.004 - 0.016 - half), (t * 0.06, wv, h - 0.004 - 0.016 + half)]
    for i in range(nx):
        f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    m.add(Mesh(np.array(v), f), mat("plastic_red", color=TEAM.get(colour, colour), double=True, name=f"flag_{colour}"))
    return m


@model("marble_jar", PACK, "A glass jar with a lid, filled with marbles of every team colour (count).",
       tags=["marble", "game"])
def marble_jar(count=60, seed=1):
    rng = np.random.default_rng(seed)
    m = Model()
    rj, hj = 0.05, 0.12
    m.add(lathe([(0, 0), (rj - 0.006, 0), (rj, 0.006), (rj, hj - 0.02), (rj - 0.01, hj - 0.008), (rj - 0.01, hj),
                 (rj - 0.013, hj), (rj - 0.013, hj - 0.01), (rj - 0.003, hj - 0.02), (rj - 0.003, 0.007),
                 (rj - 0.008, 0.003), (0, 0.003)], 48), "glass_clear", "jar")
    m.part("lid", pivot=(0, 0, hj), motion=dict(kind="slide", axis=(0, 0, 1), range=[0, 0.1], unit="m"))
    m.add(lathe([(0, hj - 0.004), (rj - 0.008, hj - 0.004), (rj - 0.008, hj + 0.012), (0, hj + 0.012)], 48), "gold", "lid")
    placed = []
    cols = list(TEAM)
    tries = 0
    while len(placed) < count and tries < 20000:
        tries += 1
        p = np.array([rng.uniform(-1, 1), rng.uniform(-1, 1), 0]) * (rj - 0.004 - R)
        if np.hypot(p[0], p[1]) > rj - 0.004 - R:
            continue
        z = 0.003 + R
        for q in placed:
            dxy = np.hypot(*(p[:2] - q[:2]))
            if dxy < 2 * R:
                z = max(z, q[2] + math.sqrt(4 * R * R - dxy * dxy))
        if z > hj - 0.03:
            continue
        p[2] = z
        placed.append(p)
    groups = {c: [] for c in cols}
    for i, p in enumerate(placed):
        groups[cols[i % len(cols)]].append(sphere(R, 16, 8, c=p))
    for c, ms in groups.items():
        if ms:
            m.add(join(*ms), f"marble_{c}", "marbles")
    return m


@model("spin_dish", PACK, "A turned wooden dish with a hole in the middle, as in the Last One Spinning Wins "
       "Shorts.", tags=["marble", "game"])
def spin_dish(r=0.12):
    m = Model()
    prof = [(1.5 * R, 0.012), (1.5 * R, 0.0)]
    outer = [(r * t, 0.004 + 0.03 * t ** 2) for t in np.linspace(0.12, 1, 18)]
    prof = [(1.5 * R, 0.0), (r + 0.012, 0.0), (r + 0.012, 0.042), (r + 0.004, 0.046)] + outer[::-1] + [(1.5 * R, 0.008)]
    m.add(lathe(prof, 72), "wood_walnut")
    m.add(cylinder(1.5 * R, 0.004, 24, z0=0.0), "black_matte")
    return m


@model("domino", PACK, "A wooden domino tile standing on end (set them in a row for a chain reaction).",
       tags=["game", "obstacle"])
def domino():
    m = Model()
    m.add(rbox_at(-0.012, -0.004, 0, 0.012, 0.004, 0.048, 0.0012), "plastic_black")
    m.add(box_at(-0.01, -0.0041, 0.0235, 0.01, -0.0039, 0.0245), "plastic_white")
    for x, z in ((-0.006, 0.012), (0.006, 0.036), (0.0, 0.006), (0.0, 0.042)):
        m.add(cylinder(0.0016, 0.0006, 10).rx(90).moved((x, -0.0039, z)), "plastic_white")
    return m


@model("toy_block", PACK, "A wooden toy block with a raised letter or number on each side (chars).",
       tags=["game", "kids"])
def toy_block(chars="A1B2", s=0.04):
    m = Model()
    m.add(rbox_at(-s / 2, -s / 2, 0, s / 2, s / 2, s, 0.003), "wood_maple")
    cols = [RAINBOW[0], RAINBOW[6], RAINBOW[4], RAINBOW[2]]
    for k, ch in enumerate(chars[:4]):
        tm = text_mesh(ch, s * 0.55, 0.002).rx(90).moved((0, -s / 2 - 0.0, s / 2))
        m.add(tm.rz(90 * k), mat("plastic_red", color=cols[k], name=f"block_letter_{k}"))
    return m


@model("rainbow_stairs", PACK, "The rainbow staircase set of the marble music Shorts (marble-stairs-song) as a 3D "
       "model: 8 glowing tiles on dark pillars, the feed chute and the tray (glow=False for unlit tiles).",
       tags=["marble", "music", "set"])
def rainbow_stairs(glow=True):
    m = Model()
    T, DX, DY, Y7 = 8, 3.0, 2.4, 3.0
    Y0 = Y7 + (T - 1) * DY
    for i in range(T):
        x, top = i * DX * R, (Y0 - i * DY) * R
        tile = mat(f"rainbow_{i}", emit=0.9 if glow else 0.0, name=f"stair_tile_{i}")
        m.add(rbox_at(x - 1.35 * R, -3.6 * R, top - 0.7 * R, x + 1.35 * R, 3.6 * R, top, 0.08 * R), tile, "tiles")
        m.add(box_at(x - 1.05 * R, -1.05 * R, 0, x + 1.05 * R, 1.05 * R, top - 0.68 * R), DARK, "set")
    x0, x1, z0, z1, w = 22.6, 32.2, -5.2, 5.2, 0.5
    for a, b in (((x0 - w, z0 - w, 0.0), (x1 + w, z1 + w, 0.6)), ((x0 - w, z0 - w, 0.0), (x0, z1 + w, 2.25)),
                 ((x1, z0 - w, 0.0), (x1 + w, z1 + w, 2.25)), ((x0, z0 - w, 0.0), (x1, z0, 2.25)),
                 ((x0, z1, 0.0), (x1, z1 + w, 2.25))):
        m.add(box_at(a[0] * R, -b[1] * R, a[2] * R, b[0] * R, -a[1] * R, b[2] * R), DARK, "set")
    theta = math.radians(6.0)
    ch_len = 22.0 * R
    p0 = np.array([-1.0 * R, 0.0, (Y0 + 1.4) * R])
    u = np.array([math.cos(theta), 0.0, -math.sin(theta)])
    chute = sweep(np.array([(-1.5 * R, -0.4 * R), (1.5 * R, -0.4 * R), (1.5 * R, 0.95 * R), (1.18 * R, 0.95 * R),
                            (1.18 * R, 0.0), (-1.18 * R, 0.0), (-1.18 * R, 0.95 * R), (-1.5 * R, 0.95 * R)]),
                  np.array([p0 - u * ch_len, p0]), mode="up")
    m.add(chute, DARK, "set")
    for k in (7.0, 16.0):
        q = p0 - u * k * R
        m.add(box_at(q[0] - 0.55 * R, -0.55 * R, 0, q[0] + 0.55 * R, 0.55 * R, q[2] - 0.4 * R), DARK, "set")
    for i in range(T):
        x, top = i * DX * R, (Y0 - i * DY) * R
        m.anchor(f"tile_{i + 1}", (x, 0, top))
    return m


@model("rainbow_spiral", PACK, "A rainbow helix track around a pole above a wooden dish, after the spiral marble "
       "music Shorts: eight coloured segments per turn (turns).", tags=["marble", "music", "set"])
def rainbow_spiral(turns=2.5, radius=0.1, pitch=0.075):
    m = Model()
    grade = pitch / (2 * math.pi * radius)
    p = curve_path(360 * turns, radius, grade) + (0, 0, 0.09 + pitch * turns)
    c = p[0] + (0, radius, 0)
    seglen = len(p) // int(8 * turns)
    for k in range(int(8 * turns)):
        seg = p[k * seglen: (k + 1) * seglen + 1] if k < int(8 * turns) - 1 else p[k * seglen:]
        if len(seg) < 2:
            continue
        m.add(sweep(rail_profile(0, 0.9 * R), seg, mode="up"), mat(f"rainbow_{k % 8}"), "track")
    top = p[0, 2] + 0.03
    m.add(lathe([(0, 0), (0.03, 0), (0.03, 0.006), (0.01, 0.01), (0.01, top), (0.016, top + 0.012), (0, top + 0.02)], 24)
          .moved((c[0], c[1], 0)), DARK, "set")
    for k in range(0, len(p), max(1, len(p) // int(4 * turns))):
        q = p[k]
        d = q[:2] - c[:2]
        d /= np.linalg.norm(d)
        z = q[2] + TOP - TH - 0.001
        m.add(beam((c[0] + d[0] * 0.009, c[1] + d[1] * 0.009, z), (q[0] - d[0] * 0.3 * R, q[1] - d[1] * 0.3 * R, z),
                   0.45 * R, 0.45 * R), DARK, "set")
    dish = spin_dish(r=radius + 0.06)
    for mesh, mt in dish.parts["body"].prims:
        m.add(mesh.moved((c[0], c[1], 0)), mt, "dish")
    m.path = p
    m.socket("in", p[0], p[1] - p[0])
    m.socket("out", p[-1], p[-1] - p[-2])
    return m


# -------------------------------------------------------------------------------------------- composites
DEMO_RUN = [
    "start_hopper", ("straight", dict(length=0.28)), ("curve", dict(turn=-90, radius=0.09)),
    ("wave", dict(length=0.3, dips=2)), ("curve", dict(turn=-90, radius=0.09)), ("straight", dict(length=0.12)),
    ("spiral", dict(turns=1.25, radius=0.08, left=False)), ("straight", dict(length=0.14)), "finish_cup",
]


@model("marble_run_demo", PACK, "A whole marble run built with assemble() from the track pieces: hopper, straight, "
       "two right turns, a wave, a spiral and the finish tray, on wooden posts, with 12 team-colour marbles along "
       "its path.", tags=["track", "set"])
def marble_run_demo():
    run = assemble(DEMO_RUN, marbles=12)
    run.smooth = 35.0
    return run


@model("block_tower_demo", PACK, "Carved blocks stacked with blocks(): a marble starts in the groove at the back, "
       "turns the corner, runs along the top, drops through a hole and rolls out of the tunnel at the front right.",
       tags=["blocks", "set"])
def block_tower_demo():
    lay = [("block_plain", (0, 1, 0), 0), ("block_straight", (0, 1, 1), 1), ("block_plain", (0, 0, 0), 0),
           ("block_curve", (0, 0, 1), 2), ("block_plain", (1, 0, 0), 0), ("block_straight", (1, 0, 1), 0),
           ("block_tunnel", (2, 0, 0), 0), ("block_drop", (2, 0, 1), 0)]
    return blocks(lay, "block_tower_demo")
