"""Sets from Marble Pop's game Shorts as models, for games and new videos: the Marble Jukebox, the Musical Chairs table
and the Red Light, Green Light board with its traffic light (which is also a model on its own).

The triangles come from each Short's own scene.py in ../../../ball-sims/<folder>/, so a model is exactly the set the
video's path tracer drew. They're turned into this library's units and axes (metres, Z up, front -Y, origin at the
bottom centre), split into named parts at the scene's marks, and given library materials. Everything that lights up
in the video is a part of its own (the jukebox's bars, rays and neon tubes, the musical chairs cups and music post,
the two lamps), so a game can light it. The video's marble jar is left out: its spot is the anchor `jar` (put
`marble_jar` there). The spots a game needs for its marbles (start pads, seats, bar strike points) are anchors, and
the musical chairs ring is the model's path.
"""
import importlib.util
import math
import os

import numpy as np

from .core import Mesh, weld
from .materials import mat
from .model import Model, model

PACK = "marble"
HERE = os.path.dirname(os.path.abspath(__file__))
BALL_SIMS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "ball-sims"))
UNIT = 0.008                  # metres per scene unit: the scenes measure in marble radii, and marbles here are 8 mm
JAR_OIDS = {51} | set(range(60, 70))     # the video's marble jar (glass and marbles): not part of these models
_SCENES = {}


def scene(folder):
    """The Short's scene module (../../../ball-sims/<folder>/scene.py), imported once."""
    if folder not in _SCENES:
        path = os.path.join(BALL_SIMS, folder, "scene.py")
        spec = importlib.util.spec_from_file_location("marble_set_" + folder.replace("-", "_"), path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _SCENES[folder] = mod
    return _SCENES[folder]


def to_lib(p):
    """Scene point(s) (x, y up, z toward the camera; marble radius 1) -> metres, Z up, front -Y."""
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1) * UNIT


def srgb_hex(lin):
    c = [12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055 for v in (float(x) for x in lin)]
    return "#" + "".join(f"{int(round(min(max(v, 0.0), 1.0) * 255)):02x}" for v in c)


def _hits(o, d, A, E1, E2):
    """For rays (o, d): does each one hit any of the triangles (A, A + E1, A + E2) at t > 1e-6? (Moller-Trumbore)"""
    p = np.cross(d[:, None, :], E2[None])
    det = np.einsum("rnk,nk->rn", p, E1)
    ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    tv = o[:, None, :] - A[None]
    u = np.einsum("rnk,rnk->rn", tv, p) * inv
    q = np.cross(tv, E1[None])
    v = np.einsum("rk,rnk->rn", d, q) * inv
    t = np.einsum("rnk,nk->rn", q, E2) * inv
    return (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6)).any(1)


def orient(mesh, everything, rng):
    """Turns a welded triangle mesh's faces outward, for rasterizers that cull back faces: each connected piece is
    made consistent across its edges, then a closed piece is turned so its volume is positive. An open piece (a
    sheet, a cup, an open tube) keeps the facing of the scene's normals unless rays from its other side clearly
    escape more often (tested against `everything`, the whole model's triangles): the felt ring is drawn facing
    down in its scene. Back-to-back twin faces (a thin hood) are left as they are."""
    F = np.array(mesh.f, int)
    if not len(F):
        return mesh
    V = mesh.v
    twin = np.zeros(len(F), bool)
    keys = {}
    for i, f in enumerate(F):
        keys.setdefault(tuple(sorted(f)), []).append(i)
    for idx in keys.values():
        if len(idx) > 1:
            twin[idx] = True
    edges = {}
    for i, f in enumerate(F):
        if twin[i]:
            continue
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            edges.setdefault((min(a, b), max(a, b)), []).append(i)
    nbr = [[] for _ in F]
    for (a, b), fs in edges.items():
        if len(fs) == 2:
            i, j = fs
            nbr[i].append((j, a, b))
            nbr[j].append((i, a, b))

    def runs(f, a, b):                  # does face f run along the edge a -> b?
        return any((f[k], f[(k + 1) % 3]) == (a, b) for k in range(3))
    seen = twin.copy()
    A, E1, E2 = everything
    for s0 in range(len(F)):
        if seen[s0]:
            continue
        comp, stack = [s0], [s0]
        seen[s0] = True
        while stack:
            i = stack.pop()
            for j, a, b in nbr[i]:
                if seen[j]:
                    continue
                if runs(F[i], a, b) == runs(F[j], a, b):
                    F[j] = F[j][[0, 2, 1]]
                seen[j] = True
                comp.append(j)
                stack.append(j)
        P = V[F[comp]]
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        closed = all(len(edges.get((min(a, b), max(a, b)), [])) == 2
                     for f in F[comp] for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])))
        if closed:
            flip = np.einsum("ij,ij->i", P[:, 0], n).sum() < 0
        else:
            area = np.linalg.norm(n, axis=1)
            pick = rng.choice(len(comp), min(24, len(comp)), replace=False)
            pick = pick[area[pick] > 1e-14]
            c = P[pick].mean(1)
            nn = n[pick] / area[pick, None]
            out = back = 0
            for _ in range(3):
                d = nn + rng.normal(0, 0.35, nn.shape)
                d /= np.linalg.norm(d, axis=1, keepdims=True)
                d = np.where(np.einsum("ij,ij->i", d, nn)[:, None] > 0.05, d, nn)
                out += int((~_hits(c + nn * 1e-5, d, A, E1, E2)).sum())
                back += int((~_hits(c - nn * 1e-5, -d, A, E1, E2)).sum())
            flip = back > 2 * out + 2        # the scene's own facing stands unless the other side is clearly open
        if flip:
            F[comp] = F[comp][:, [0, 2, 1]]
    return Mesh(V, [tuple(f) for f in F])


def from_scene(sc, part_of, mat_of, anchors=(), keep=None):
    """A Model from a scene's mesh. part_of(section, oid, centroid) and mat_of(index, (r, g, b, gloss, rough, oid,
    glass), section) name the part and Material of each triangle (None drops it); keep limits it to some sections.
    The result still has the scene's origin: call bottom_centre() on it."""
    M = sc.build_mesh()
    T = np.asarray(M.tris, float)
    # The path tracer reads each triangle's normals and ignores its winding, so some scene pieces (tubes, hoods) are
    # wound inside out. Game engines cull by winding: turn every triangle to face the way its normals say.
    P = T[:, 0:9].reshape(-1, 3, 3)
    w = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    flip = np.einsum("ij,ij->i", w, T[:, 9:18].reshape(-1, 3, 3).mean(1)) < 0
    T[flip, 3:6], T[flip, 6:9] = T[flip, 6:9].copy(), T[flip, 3:6].copy()
    mats = M.mats
    marks = sorted(M.marks, key=lambda m: m[1])
    starts = np.array([i for _, i in marks])
    sec_of = np.searchsorted(starts, np.arange(len(T)), side="right") - 1
    cache = {}
    groups = {}
    for t, row in enumerate(T):
        mi = int(row[18])
        info = mats[mi]
        oid = int(round(info[5]))
        if oid in JAR_OIDS:
            continue
        sec = marks[sec_of[t]][0] if sec_of[t] >= 0 else ""
        if keep is not None and sec not in keep:
            continue
        cen = row[0:9].reshape(3, 3).mean(0)
        part = part_of(sec, oid, cen)
        if part is None:
            continue
        key = (mi, sec)
        if key not in cache:
            cache[key] = mat_of(mi, info, sec)
        material = cache[key]
        if material is None:
            continue
        groups.setdefault((part, material.name), [material, []])[1].append(t)
    m = Model()
    meshes = []
    for (part, _), (material, idx) in groups.items():
        v = to_lib(T[idx, 0:9].reshape(-1, 3))
        meshes.append((part, material, weld(Mesh(v, [tuple(f) for f in np.arange(len(v)).reshape(-1, 3)]))))
    tri = np.concatenate([mesh.v[np.array(mesh.f, int)] for _, _, mesh in meshes if len(mesh.f)])
    everything = (tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    rng = np.random.default_rng(1)
    for part, material, mesh in meshes:
        m.add(orient(mesh, everything, rng), material, part)
    for name, p in anchors:
        m.anchor(name, to_lib(p))
    return m


def bottom_centre(m, pivots=()):
    """Moves the model so its bottom centre is the origin, and puts each listed part's pivot at its own centre."""
    lo, hi = m.bounds()
    out = m.transformed(t=(-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]))
    for name in pivots:
        if name in out.parts:
            v = np.concatenate([mm.v for mm, _ in out.parts[name].prims])
            out.parts[name].pivot = (v.min(0) + v.max(0)) / 2
    return out


def note_name(p):
    return ["C", "Cs", "D", "Ds", "E", "F", "Fs", "G", "Gs", "A", "As", "B"][p % 12] + str(p // 12 - 1)


# ================================================================================================ jukebox
@model("marble_jukebox", PACK, "The Marble Jukebox of the Marble Pop Short (ball-sims/marble-jukebox): an arched "
       "wooden cabinet with a rainbow neon arch, a sunburst of nine rays from a brass record hub, nine glockenspiel "
       "bars, a front trough, a clear lift tube and a return rail to the jar on top. Parts bar_1..bar_9 (F#4, G4, A4, "
       "B4, C5, D5, E5, F#5, G5, left to right), ray_1..9 and neon_1..9 light up; anchors (marble centres): jar, "
       "drop_in, hub, ray_end_1..9, strike_1..9, lift_bottom, lift_top, rail_start, rail_end. glow=False turns the "
       "neon off.",
       tags=["marble", "music", "set", "game"], variants={"dark": dict(glow=False)})
def marble_jukebox(glow=True):
    sc = scene("marble-jukebox")
    notes = [note_name(p) for p in sc.PITCHES]
    top_of_hub = sc.HUB[1] + sc.HUB_R + 1.0

    def part_of(sec, oid, c):
        if 1 <= oid <= 9:
            return f"bar_{oid}"
        if 11 <= oid <= 19:
            return f"ray_{oid - 10}"
        if 21 <= oid <= 29:
            return f"neon_{oid - 20}"
        return {"plinth": "plinth", "pillars": "cabinet", "neon": "cabinet", "rays": "funnels",
                "hub": "drop_tube" if c[1] > top_of_hub else "hub",
                "bars": "bar_frame", "lift": "return_rail" if oid == 45 else "lift_tube",
                "jar": None if (oid == 40 and c[1] > sc.JAR_Y - 1e-6) else "jar_pedestal"}.get(sec)

    def mat_of(i, info, sec):
        r, g, b, gloss, rough, oid, glass = info
        col = srgb_hex((r, g, b))
        oid = int(round(oid))
        if glass > 0.5:
            return mat("plastic_clear", name="jukebox_tube_clear")
        if 1 <= oid <= 9:
            return mat("metal_painted_red", color=col, rough=0.22, metal=0.5, name=f"jukebox_bar_{notes[oid - 1]}")
        if 11 <= oid <= 19:
            return mat("plastic_red", color=col, rough=0.35, name=f"jukebox_ray_{notes[oid - 11]}")
        if 21 <= oid <= 29:
            return mat("plastic_red", color=col, rough=0.12, emit=1.5 if glow else 0.0,
                       name=f"jukebox_neon_{notes[oid - 21]}" + ("" if glow else "_off"))
        return {40: mat("wood_mahogany", color=col, name="jukebox_wood"),
                41: mat("wood_dark", color=col, name="jukebox_wood_dark"),
                42: mat("brass"),
                43: mat("felt_blue", color=col, name="jukebox_felt"),
                44: mat("gold", color=col, name="jukebox_hub"),
                45: mat("brass", color=col, name="jukebox_rail"),
                50: mat("enamel_black", color=col, name="jukebox_record")}.get(oid)

    anchors = [("jar", (0.0, sc.JAR_Y, 0.0)), ("drop_in", (0.0, sc.DROP_TOP + 0.8, sc.PATH_Z)),
               ("hub", (sc.HUB[0], sc.HUB[1], sc.PATH_Z)),
               ("lift_bottom", (sc.LIFT_X, sc.LIFT_Y0 + sc.R, 0.0)), ("lift_top", (sc.LIFT_X, sc.LIFT_Y1, 0.0)),
               ("rail_start", (sc.RET_A[0], sc.RET_A[1], 0.0)), ("rail_end", (sc.RET_B[0], sc.RET_B[1], 0.0))]
    for i in range(len(notes)):
        e = sc.ray_end(i)
        anchors += [(f"ray_end_{i + 1}", (e[0], e[1], sc.PATH_Z)), (f"strike_{i + 1}", tuple(sc.strike_point(i)))]
    m = from_scene(sc, part_of, mat_of, anchors)
    lit = [f"{k}_{i + 1}" for k in ("bar", "ray", "neon") for i in range(len(notes))]
    return bottom_centre(m, pivots=lit + ["hub"])


# ================================================================================================ musical chairs
@model("musical_chairs_table", PACK, "The table of the Marble Musical Chairs Short (ball-sims/marble-musical-chairs): "
       "a round wooden table with a felt ring track, a rim that opens toward the front, five glowing cups (the "
       "seats) round a brass music post with a dome, a ramp down to a felt bench for the marbles that are out. "
       "Parts cup_1..cup_5 and music_post_dome light up (lit=True lights them); anchors: seat_1..seat_5, "
       "bench_1..bench_5 (in the order they fill), gap, post_top, jar; the path is the ring the marbles roll round.",
       tags=["marble", "music", "set", "game"], variants={"lit": dict(lit=True)})
def musical_chairs_table(lit=False):
    sc = scene("marble-musical-chairs")

    def part_of(sec, oid, c):
        if sec == "music_post":
            return "music_post_dome" if oid == sc.OID_POST else "music_post"
        if sec == "jar_stand" and oid == sc.OID_DARK and c[1] > sc.JAR_STAND - 1e-6:
            return None                                   # the stand's top, hidden under the brass plate
        return {"table": "table", "felt": "felt_track", "rim": "rim", "ramp": "ramp", "bench": "bench",
                "jar_stand": "jar_stand"}.get(sec, sec if sec.startswith("cup_") else None)

    def mat_of(i, info, sec):
        r, g, b, gloss, rough, oid, glass = info
        col = srgb_hex((r, g, b))
        oid = int(round(oid))
        if 1 <= oid <= sc.N_CUPS:
            return mat("enamel_cream", color=col, rough=0.2, emit=1.2 if lit else 0.0,
                       name="chairs_cup" + ("_lit" if lit else ""))
        if oid == sc.OID_POST:
            return mat("enamel_cream", color=col, rough=0.15, emit=1.5 if lit else 0.0,
                       name="chairs_post_dome" + ("_lit" if lit else ""))
        if oid == sc.OID_DARK:
            return mat("wood_dark", color=col, name="chairs_cup_inside" if sec.startswith("cup_") else "chairs_wood_dark")
        return {sc.OID_WOOD: mat("wood_oak", color=col, name="chairs_wood"),
                sc.OID_FELT: mat("felt_green", color=col, name="chairs_felt"),
                sc.OID_BRASS: mat("brass")}.get(oid)

    y_seat = sc.TABLE_Y + sc.CUP_FLOOR + sc.R
    y_track = sc.TABLE_Y + 0.05 + sc.R
    y_bench = sc.BENCH_Y + 0.05 + sc.R
    zb = (sc.BENCH_Z0 + sc.BENCH_Z1) / 2
    anchors = [(f"seat_{k + 1}", (sc.cup_pos(k)[0], y_seat, sc.cup_pos(k)[2])) for k in range(sc.N_CUPS)]
    anchors += [(f"bench_{k + 1}", (x, y_bench, zb)) for k, x in enumerate([-10.0, 10.0, -6.4, 6.4, -2.8])]
    anchors += [("gap", (0.0, y_track, (sc.RIM_R0 + sc.RIM_R1) / 2)),
                ("post_top", (0.0, sc.TABLE_Y + sc.POST_H + sc.POST_R * 0.8, 0.0)),
                ("jar", (sc.JAR_POS[0], sc.JAR_STAND, sc.JAR_POS[2]))]
    m = from_scene(sc, part_of, mat_of, anchors)
    th = np.linspace(0, 2 * math.pi, 97)
    m.path = to_lib(np.stack([sc.TRACK_R * np.cos(th), np.full_like(th, y_track), sc.TRACK_R * np.sin(th)], 1))
    return bottom_centre(m, pivots=[f"cup_{k + 1}" for k in range(sc.N_CUPS)] + ["music_post_dome"])


# ================================================================================================ red light, green light
def _rlgl_mats(sc, light):
    def mat_of(i, info, sec):
        r, g, b, gloss, rough, oid, glass = info
        col = srgb_hex((r, g, b))
        oid = int(round(oid))
        if oid == sc.OID_RED:
            return mat("led_red", color="#ff2a22" if light == "red" else "#5a1010", emit=4.0 if light == "red" else 0.0,
                       rough=0.15, name="lamp_red_on" if light == "red" else "lamp_red_off")
        if oid == sc.OID_GREEN:
            return mat("led_red", color="#30ff70" if light == "green" else "#0c3a18",
                       emit=4.0 if light == "green" else 0.0, rough=0.15,
                       name="lamp_green_on" if light == "green" else "lamp_green_off")
        if sc.OID_PAD0 <= oid < sc.OID_PAD0 + len(sc.TEAM):
            team = sc.TEAM[oid - sc.OID_PAD0][0].lower()
            return mat("felt_red", color=col, name=f"rlgl_pad_{team}")
        if oid == sc.OID_WOOD:
            return mat("wood_maple", color=col, name="rlgl_rail" if sec == "rails" else "rlgl_board")
        return {sc.OID_FELT: mat("felt_blue", color=col, name="rlgl_felt"),
                sc.OID_LINE: mat("paint_yellow", color=col, name="rlgl_line_white"),
                sc.OID_FINW: mat("paint_yellow", color=col, name="rlgl_line_white"),
                sc.OID_FINB: mat("paint_yellow", color=col, name="rlgl_line_black"),
                sc.OID_DARK: mat("metal_painted_black", color=col, name="rlgl_light_body"),
                sc.OID_BRASS: mat("brass")}.get(oid)
    return mat_of


def _rlgl_part(sc):
    def part_of(sec, oid, c):
        if sec == "traffic_light":
            return {sc.OID_RED: "lamp_red", sc.OID_GREEN: "lamp_green"}.get(oid, "traffic_light")
        if sec == "jar_stand" and oid == sc.OID_DARK and c[1] > sc.JAR_STAND - 1e-6:
            return None                                   # the stand's top, hidden under the brass plate
        if sec in ("board", "felt", "rails", "start_line", "finish_line", "jar_stand") or sec.startswith("start_pad_"):
            return sec
        return None
    return part_of


@model("red_light_green_light", PACK, "The board of the Marble Red Light, Green Light Short "
       "(ball-sims/marble-red-light-green-light): six felt lanes between wooden rails, a start pad in each team "
       "colour, a white start line, a checkered finish, a bumper, and a big traffic light at the far end. Parts "
       "lamp_red and lamp_green light up (light = red, green or off); anchors per lane colour: start_<c>, "
       "finish_<c> (where a marble crosses the line) and lane_end_<c>, plus lamp_red, lamp_green and jar.",
       tags=["marble", "game", "set", "race"], variants={"green": dict(light="green"), "off": dict(light="off")})
def red_light_green_light(light="red"):
    sc = scene("marble-red-light-green-light")
    y = sc.FELT_Y + sc.R
    z_cross = sc.Z_START - (sc.Z_START - sc.Z_FIN1 + 0.4)
    anchors = []
    for k, (team, _) in enumerate(sc.TEAM):
        c, x = team.lower(), sc.lane_x(k)
        anchors += [(f"start_{c}", (x, y, sc.Z_START)), (f"finish_{c}", (x, y, z_cross)),
                    (f"lane_end_{c}", (x, y, sc.Z_BUMPER + 2.4))]
    anchors += [("lamp_red", (sc.LIGHT_X, sc.RED_C[1], sc.LIGHT_Z + 0.02)),
                ("lamp_green", (sc.LIGHT_X, sc.GREEN_C[1], sc.LIGHT_Z + 0.02)),
                ("jar", (sc.JAR_POS[0], sc.JAR_STAND, sc.JAR_POS[2]))]
    m = from_scene(sc, _rlgl_part(sc), _rlgl_mats(sc, light), anchors)
    return bottom_centre(m, pivots=["lamp_red", "lamp_green"])


@model("traffic_light", PACK, "The traffic light of the Red Light, Green Light Short on its own: a black pole and "
       "housing with a brass cap, two big lamps with bezels and hoods (parts lamp_red and lamp_green; light = red, "
       "green or off). Anchors lamp_red and lamp_green are the lamp centres.",
       tags=["game", "race"], variants={"green": dict(light="green"), "off": dict(light="off")})
def traffic_light(light="red"):
    sc = scene("marble-red-light-green-light")
    anchors = [("lamp_red", (sc.LIGHT_X, sc.RED_C[1], sc.LIGHT_Z + 0.02)),
               ("lamp_green", (sc.LIGHT_X, sc.GREEN_C[1], sc.LIGHT_Z + 0.02))]
    m = from_scene(sc, _rlgl_part(sc), _rlgl_mats(sc, light), anchors, keep={"traffic_light"})
    return bottom_centre(m, pivots=["lamp_red", "lamp_green"])
