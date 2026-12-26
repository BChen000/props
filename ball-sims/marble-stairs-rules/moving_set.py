"""A path-traced set whose steps can sink into the floor and come back up.

The whole set is traced once, and once more in full for the state each move ends in (a missing step also lets more sky
light onto the floor far around it). Every video frame during a move gets its own pose at quick samples, but only in the
window the moving steps and their shadows touch (boxtrace's `crop`); it's feathered into the states before and after,
whose sky light is cross-faded outside the window, so no edge shows.

moves: [dict(steps=[k, ...], kind="drop" | "rise", t0=video seconds, gap=stagger between steps)], in time order and
never overlapping.
"""
import hashlib
import math
import os
import subprocess

import numpy as np

import compositor as C
import look
import scene as S

# ===================================================================== SETTINGS
DROP_G = 115.0          # a dropped step accelerates at this, units/s^2
RISE_S = 0.42           # a rising step takes this long, with a small overshoot
OVERSHOOT = 0.7
MOVE_SAMPLES = (9, 16)  # key / ambient samples of a pose that lasts one frame
MARGIN = 150            # px (2x) around everything a moving step and its shadow cover
FEATHER = 120           # px (2x) over which a window fades into the picture around it
BUFS = (("D", 3), ("A", 3), ("O", 3), ("Z", 1), ("N", 3), ("I", 0))
# ================================================================= END SETTINGS

GONE = 1e3


def depth(move, k, t):
    """How far step k has sunk at time t (GONE once it's under the floor)."""
    i = move["steps"].index(k)
    dt = t - move["t0"] - i * move.get("gap", 0.0)
    top = S.tile_top(k)[1]
    if move["kind"] == "drop":
        if dt <= 0:
            return 0.0
        s = 0.5 * DROP_G * dt * dt
        return GONE if s >= top + 0.05 else s
    if dt <= 0:
        return GONE
    if dt >= RISE_S + 0.16:
        return 0.0
    if dt < RISE_S:
        u = dt / RISE_S
        return top - (top + OVERSHOOT) * (1 - (1 - u) ** 3)
    return -OVERSHOOT * (1 - (dt - RISE_S) / 0.16) ** 2


def move_end(move):
    if move["kind"] == "drop":
        return max(move["t0"] + i * move.get("gap", 0) + math.sqrt(2 * (S.tile_top(k)[1] + 0.05) / DROP_G)
                   for i, k in enumerate(move["steps"]))
    return move["t0"] + (len(move["steps"]) - 1) * move.get("gap", 0) + RISE_S + 0.16


def land_time(move, i):
    """When step i of a move is done: under the floor, or up at its place."""
    k = move["steps"][i]
    t = move["t0"] + i * move.get("gap", 0.0)
    return t + (math.sqrt(2 * (S.tile_top(k)[1] + 0.05) / DROP_G) if move["kind"] == "drop" else RISE_S)


def pose_at(moves, t):
    """(index of the last move that has started, per-step depths) at time t."""
    off = [0.0] * S.T
    cur = -1
    for i, mv in enumerate(moves):
        if t < mv["t0"] - 1e-9:
            break
        cur = i
        for k in mv["steps"]:
            off[k] = depth(mv, k, t)
    return cur, tuple(round(o, 4) for o in off)


def boxes_for(off, base):
    """base: the scene's boxes() list, with step k at entries 2k (tread) and 2k + 1 (pillar)."""
    out = []
    for i, b in enumerate(base):
        k = i // 2
        if k < S.T and off[k] != 0.0:
            if off[k] >= GONE:
                continue
            b = dict(b, mn=list(b["mn"]), mx=list(b["mx"]))
            b["mx"][1] -= off[k]
            if i % 2 == 0:
                b["mn"][1] -= off[k]
            if b["mx"][1] <= 0.0:
                continue
        out.append(b)
    return out


def window(steps):
    """2x-pixel window covering the steps, their pillars and everywhere their shadows fall."""
    L = S.light_dir()
    pts = []
    for k in steps:
        x, y = S.tile_top(k)
        for dx in (-S.TILE_HX, S.TILE_HX):
            for dz in (-S.TILE_HZ, S.TILE_HZ):
                for h in (0.0, y + OVERSHOOT):
                    p = np.array([x + dx, h, dz])
                    pts += [p, p - L * (h / L[1])]
    xy = np.array([S.project(p, 2 * S.W, 2 * S.H)[:2] for p in pts])
    x0, y0 = np.floor(xy.min(0) - MARGIN).astype(int) // 2 * 2
    x1, y1 = np.ceil(xy.max(0) + MARGIN).astype(int) // 2 * 2
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(2 * S.W, x1), min(2 * S.H, y1)
    return int(x0), int(y0), int(x1 - x0), int(y1 - y0)


class Poses:
    def __init__(self, moves, n_frames, folder, full_samples, base, still):
        """still: the G-buffer prefix of the untouched set."""
        self.moves, self.folder, self.base, self.full = moves, folder, base, full_samples
        self.still = still
        self.frame, self.todo = [], {}
        for f in range(n_frames):
            cur, off = pose_at(moves, f / S.FPS)
            self.frame.append(None if cur < 0 or not any(off) else self._key(cur, off))
        self.ends = []                                  # the state after each move (None = the untouched set)
        for i, mv in enumerate(moves):
            _, off = pose_at(moves, move_end(mv) + 1e-3)
            self.ends.append(self._key(i, off) if any(off) else None)

    def _key(self, i, off):
        still = all(o == 0.0 or o >= GONE for o in off)
        name = "m%02d_%s" % (i, hashlib.sha1(repr((off, self.full if still else MOVE_SAMPLES, still, MARGIN)).encode()
                                             ).hexdigest()[:10])
        if name not in self.todo:
            mv = self.moves[i]
            part = [min(1.0, max(0.0, off[k] / S.tile_top(k)[1])) for k in mv["steps"]]
            p = sum(part) / len(part)
            self.todo[name] = dict(i=i, off=off, still=still, samples=self.full if still else MOVE_SAMPLES,
                                   win=(0, 0, 2 * S.W, 2 * S.H) if still else window(mv["steps"]),
                                   p=p if mv["kind"] == "drop" else 1.0 - p)
        return name

    def trace(self, binary, log=print, only=None):
        os.makedirs(self.folder, exist_ok=True)
        names = [n for n in self.todo if only is None or n in only]
        todo = [n for n in names if not os.path.exists(os.path.join(self.folder, n + ".ok"))]
        log(f"moving set: {len(names)} poses, {len(todo)} to trace")
        for n in todo:
            p = self.todo[n]
            txt = os.path.join(self.folder, n + ".txt")
            with open(txt, "w") as f:
                look.write_scene_header(f, S.camera(), S.CAM_FOVY, S.CAM_SHIFT, 2 * S.W, 2 * S.H, *p["samples"],
                                        S.FOG_START, S.FOG_DIST)
                look.write_boxes(f, boxes_for(p["off"], self.base))
                f.write("crop %d %d %d %d\n" % p["win"])
            subprocess.run([os.path.abspath(binary), txt, os.path.join(self.folder, n)], check=True)
            os.remove(os.path.join(self.folder, n + "_preview.ppm"))
            open(os.path.join(self.folder, n + ".ok"), "w").close()

    def needs(self, frame):
        """The poses a single frame is made of."""
        n = self.frame[frame]
        if n is None:
            return set()
        i = self.todo[n]["i"]
        out = {n}
        if not self.todo[n]["still"]:
            out |= {self.ends[i], self.ends[i - 1] if i else None}
        return out - {None}

    def buf(self, n, b):
        """One buffer of a pose (None = the untouched set), read from disk as needed."""
        w, h = self.todo[n]["win"][2:] if n else (2 * S.W, 2 * S.H)
        ch = dict(BUFS)[b]
        return np.memmap((os.path.join(self.folder, n) if n else self.still) + f"_{b}." + ("u8" if b == "I" else "f32"),
                         np.uint8 if b == "I" else np.float32, "r", shape=(h, w, 3) if ch == 3 else (h, w))


def feather(win):
    x, y, w, h = win
    def ramp(n, lo, hi):
        u = np.ones(n, np.float32)
        r = np.arange(n) + 0.5
        if lo:
            u = np.minimum(u, r / FEATHER)
        if hi:
            u = np.minimum(u, (n - r) / FEATHER)
        return u * u * (3 - 2 * u)
    return (ramp(h, y > 0, y + h < 2 * S.H)[:, None] * ramp(w, x > 0, x + w < 2 * S.W)[None, :])[..., None].astype(
        np.float32)


class MovingSet(C.Compositor):
    """Compositor whose set follows Poses: render(f) first puts frame f's pose into the G-buffer."""

    def __init__(self, *a, poses=None, **k):
        self.poses = poses
        self.glow_spec = a[4]
        super().__init__(*a, **k)
        self.pose = None                                # what the buffers show
        self.loaded = None                              # the state outside the current window (None = untouched set)

    def _state(self, n):
        for b, _ in BUFS:
            getattr(self, b)[:] = self.poses.buf(n, b)
        self.loaded = n

    def _apply(self, n):
        ps = self.poses
        info = ps.todo[n] if n else dict(still=True, off=tuple([0.0] * S.T))
        if info["still"]:
            self._state(n)
        else:
            before, after = ps.ends[info["i"] - 1] if info["i"] else None, ps.ends[info["i"]]
            if self.loaded != before:
                self._state(before)
            np.multiply(ps.buf(before, "A"), np.float32(1 - info["p"]), out=self.A)
            self.A += ps.buf(after, "A") * np.float32(info["p"])
            x, y, w, h = info["win"]
            sl = (slice(y, y + h), slice(x, x + w))
            f = feather(info["win"])
            for b in ("D", "A", "O"):
                around = self.A[sl] if b == "A" else ps.buf(before, b)[sl]
                getattr(self, b)[sl] = f * ps.buf(n, b) + (1 - f) * around
            for b in ("Z", "N", "I"):
                getattr(self, b)[sl] = ps.buf(n, b)
        self.L1 = C.down2(self.D + self.A + self.O).astype(np.float32)
        self.static8 = (C.tonemap(self.L1 * self.vig) * 255 + 0.5).astype(np.uint8)
        self._glows(self.glow_spec)
        C.set_boxes(boxes_for(info["off"], ps.base))
        self.env_cache = {}

    def render(self, f, **k):
        n = self.poses.frame[f]
        if n != self.pose:
            self._apply(n)
            self.pose = n
        return super().render(f, **k)
