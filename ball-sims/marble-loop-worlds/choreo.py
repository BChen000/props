"""Timeline, paths, marble flight, camera, tile states and particles for every frame of an episode, as records for
loopworld.c. The path repeats after one loop shifted by DELTA, and the camera smoothing, orbit and particle field
all have whole cycles per loop, so frame NF is exactly frame 0 again."""
import functools
import numpy as np
import settings as S
import skies

E = S.E
UNIT = E["unit"]
PERIOD = sum(u for _, u in E["voices"][0]["song"]) * UNIT
NF = int(round(PERIOD * S.FPS))
assert abs(NF / S.FPS - PERIOD) < 1e-9, "loop length must be a whole number of frames"
D0, DP, H0, HP = E["hop"]


def hex_lin(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


class Voice:
    def __init__(self, v):
        self.song = v["song"]
        self.N = len(self.song)
        self.midi = np.array([m for m, _ in self.song])
        units = np.array([u for _, u in self.song], float)
        assert abs(units.sum() * UNIT - PERIOD) < 1e-9, "all voices must last one loop"
        self.t = np.concatenate([[0.0], np.cumsum(units)[:-1]]) * UNIT
        self.T = units * UNIT
        self.units = units
        s = np.concatenate([[0.0], np.cumsum(D0 * units ** DP)])
        self.L = s[-1]
        path = v["path"]
        self.P = path(s[:self.N], self.L)
        self.P[:, 2] += (self.midi - E["ref"]) * E["rise"]
        e = path(np.array([0.0, self.L]), self.L)
        self.D = e[1] - e[0]
        self.D[np.abs(self.D) < 1e-9] = 0
        q = path(np.concatenate([s[:self.N] - 0.5, s[:self.N] + 0.5]), self.L)
        tan = q[self.N:] - q[:self.N]
        self.yaw = np.arctan2(-tan[:, 0], tan[:, 1])       # turns +y onto the path's direction
        if v.get("pal"):
            lo, hi = (hex_lin(h) for h in v["pal"])
            k = np.clip((self.midi - self.midi.min()) / max(1, np.ptp(self.midi)), 0, 1)[:, None]
            self.col = lo * (1 - k) + hi * k
        elif isinstance(E["palette"], list):                 # colours in turn instead of by pitch
            self.col = np.array([hex_lin(E["palette"][(i * E.get("pal_step", 1)) % len(E["palette"])]) for i in range(self.N)])
        else:
            self.col = np.array([hex_lin(E["palette"][int(m)]) for m in self.midi])
        self.kind = v["marble"][0] if v["marble"][0] in ("steal", "paint") else ("gulp" if len(v["marble"]) > 1 else "plain")
        self.steal = self.kind == "steal"
        self.base = None if self.kind in ("steal", "paint") else hex_lin(v["marble"][0])
        self.gulp = hex_lin(v["marble"][1]) if self.kind == "gulp" else None
        self.mirror = v["mirror"]

    def tile(self, k):
        k = np.asarray(k)
        return self.P[k % self.N] + (k // self.N)[..., None] * self.D

    def time(self, k):
        return self.t[k % self.N] + (k // self.N) * PERIOD

    def index(self, t):
        p = int(np.floor(t / PERIOD + 1e-12))
        return int(np.searchsorted(self.t, t - p * PERIOD + 1e-9, side="right")) - 1 + p * self.N

    def pos(self, t):
        t = np.atleast_1d(np.asarray(t, float))
        p = np.floor(t / PERIOD)
        tt = t - p * PERIOD
        i = np.searchsorted(self.t, tt, side="right") - 1
        s = (tt - self.t[i]) / self.T[i]
        a, b = self.tile(i), self.tile(i + 1)
        q = a + (b - a) * s[:, None]
        q[:, 2] += 4 * H0 * self.units[i] ** HP * s * (1 - s) + S.R
        return q + p[:, None] * self.D

    def marble(self, t):
        c = self.pos(t)[0]
        if self.steal:
            i = self.index(t)
            return [*c, S.R, *self.col[(i - 1) % self.N], *self.col[i % self.N], min(1.0, (t - self.time(i)) / 0.17 + 0.04), self.mirror]
        if self.kind == "paint":                             # it carries the colour of the tile it is about to paint
            i = self.index(t)
            return [*c, S.R, *self.col[i % self.N], *self.col[(i + 1) % self.N], min(1.0, (t - self.time(i)) / 0.17 + 0.04), self.mirror]
        if self.kind == "gulp":                              # the tile's metal floods up it on every landing, then drains away
            i = self.index(t)
            a, level = t - self.time(i), lambda x: 0.12 + 0.94 * np.exp(-max(0.0, x - 0.13) / 0.17)
            was = level(self.T[(i - 1) % self.N])
            return [*c, S.R, *self.base, *self.gulp, was + (1.06 - was) * min(1.0, a / 0.09) if a < 0.13 else level(a), self.mirror]
        return [*c, S.R, *self.base, *self.base, 1.0, self.mirror]


VO = [Voice(v) for v in E["voices"]]
DELTA = VO[0].D
LENGTH = VO[0].L
assert all(np.allclose(v.D, DELTA) for v in VO)

# ---- camera: wrapped gaussian smoothing of the marbles' mean path -----------------------------------------------
FINE = 240
C = E["cam"]
_tf = np.arange(int(round(PERIOD * FINE))) / FINE


def _smooth(v, sigma):
    k = np.fft.fftfreq(len(v), 1.0 / FINE)
    out = np.fft.ifft(np.fft.fft(v) * np.exp(-0.5 * (2 * np.pi * k * sigma) ** 2))
    return out if np.iscomplexobj(v) else out.real


_rel = np.mean([v.pos(_tf) for v in VO], 0) - _tf[:, None] / PERIOD * DELTA
_sm = np.stack([_smooth(_rel[:, 0], C["sxy"]), _smooth(_rel[:, 1], C["sxy"]), _smooth(_rel[:, 2], C["sz"])], 1)
_v = (np.roll(_sm, -1, 0) - np.roll(_sm, 1, 0)) * FINE / 2 + DELTA / PERIOD
_h = _smooth(np.exp(1j * np.arctan2(_v[:, 0], _v[:, 1])), 0.6)
_turns = int(round(np.angle(np.roll(_h, -1) / _h).sum() / (2 * np.pi)))     # whole turns of the heading per loop


def _at(arr, t):
    x = (t % PERIOD) * FINE
    i = int(np.floor(x)) % len(arr)
    f = x - np.floor(x)
    return arr[i] * (1 - f) + arr[(i + 1) % len(arr)] * f


def heading(t):
    a = float(np.angle(_at(_h, t)))
    amp, ph = C["orbit"]
    return (a if _turns else a * C["follow"]) + amp * np.sin(2 * np.pi * t / PERIOD + ph)


def camera(t):
    tgt = _at(_sm, t) + (t / PERIOD) * DELTA
    a = heading(t)
    fh = np.array([np.sin(a), np.cos(a), 0.0])
    b = a + np.radians(C.get("aim", 0.0))                     # look a little into the bend
    ah = np.array([np.sin(b), np.cos(b), 0.0])
    pos = tgt - fh * C["back"] + np.array([0, 0, C["up"]])
    f = tgt + ah * C["ahead"] + np.array([0, 0, C["look_up"]]) - pos
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    return pos, f, r, np.cross(r, f)


def light(t):
    """The key light stays behind the camera's left shoulder."""
    a = heading(t) if _turns else 0.0
    x, y, z = E["light"]
    L = np.array([x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a), z])
    return L / np.linalg.norm(L)


# ---- tiles ------------------------------------------------------------------------------------------------------
ANIM = E.get("anim", "still")
_rs = np.random.default_rng(4)
_SIDE = [_rs.permutation(np.resize([-1, 1, 0], v.N)) for v in VO]
_SPIN = [_rs.uniform(0.6, 1.0, v.N) * _rs.choice([-1, 1], v.N) for v in VO]


def rot(axis, a):
    c, s = np.cos(a), np.sin(a)
    x, y, z = axis
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def tile_record(vi, k, t):
    """One tile at time t as the tracer's 28 floats, or None while it isn't there."""
    v = VO[vi]
    n = k % v.N
    c = v.tile(k).astype(float).copy()
    a = t - v.time(k)
    hx, hy, hz = E["tile"]
    c[2] -= hz
    M = rot((0, 0, 1), v.yaw[n])                            # columns are the tile's axes in the world
    col, glow = v.col[n], E["glow"]
    fl, flt = E["flash"]
    mode, fill, flash, lum, p1 = 0.0, -1.0, 0.0, 0.0, 0.0
    if a >= 0 and ANIM != "pop":
        dip = S.DIP * a / 0.04 if a < 0.04 else S.DIP * np.exp(-(a - 0.04) / S.DIP_T) * np.cos((a - 0.04) * 18.0)
        c[2] -= dip
    if ANIM == "steal":
        mode, fill, lum = 1.0, 99.0, glow
        if a >= 0:
            k_ = min(1.0, a / E["steal_t"])
            fill = 2.7 * (1 - k_ ** 1.6) if k_ < 1 else -1.0
            flash = fl * np.exp(-a / flt) * (k_ < 1)
            lum = (glow + flash) * (1 - k_)
    elif a >= 0:
        fill = E["fill_speed"] * a
        flash = fl * np.exp(-a / flt)
        lum = (glow + flash) * min(1.0, fill / 2.6)
    if ANIM == "pop":                                       # a bubble: wobbles, swells as the marble touches it and is gone
        if a > 0.10:
            return None
        w = 0.035 * np.sin(2 * np.pi * (3 * t / PERIOD + n * 0.37))
        hx, hy, hz = hx * (1 + w), hx * (1 + w), hx * (1 + w)
        c[2] += E["tile"][2] - hz                           # its top stays where the marble lands
        flash, lum = 0.0, 0.10
        if a > -0.03:
            q = (a + 0.03) / 0.13
            hx = hy = hz = hx * (1 + 0.16 * q)
            p1, flash = q ** 1.5, 0.9 * q
    if ANIM == "bloom" and a >= 0:                          # a bud opens into a flower with a little overshoot
        q = a / 0.42
        p1 = 1.0 if q > 2.2 else 1 - np.exp(-4.2 * q) * np.cos(5.2 * q)
        hx = hy = hx * (1 + 0.12 * p1)
        M = M @ rot((0, 0, 1), 0.55 * (min(p1, 1.0) - 1) * _SPIN[vi][n])
    if ANIM == "jelly" and a >= 0:                          # the marble squashes it and it wobbles, bulging as it flattens
        w = 0.40 * np.exp(-a / 0.34) * np.sin(2 * np.pi * 3.1 * a) * min(1.0, a / 0.02)
        hz *= 1 - w
        hx, hy = hx * (1 + 0.30 * w), hy * (1 + 0.42 * w)
        M = M @ rot((1, 0, 0), 0.16 * np.exp(-a / 0.40) * np.sin(2 * np.pi * 2.3 * a) * _SPIN[vi][n])
    if E["world"].get("VEIN") or E["world"].get("AFTER"):
        p1 = float(n)
    if ANIM == "flyin":
        lead, settle, hold = E["lead"], E["settle"], E["hold"]
        if a < -lead:
            return None
        side = np.array([M[0, 0], M[1, 0], 0.0]) * _SIDE[vi][n]
        if a < -settle:                                     # flies up from below or in from a side, spinning, and snaps in
            q = (a + lead) / (lead - settle)
            e = 1 - (1 - q) ** 3 * np.cos(q * np.pi * 0.9)
            c += (1 - e) * (side * 13.0 + np.array([0, 5.0, -11.0 if _SIDE[vi][n] == 0 else -2.0]))
            M = M @ rot((1, 0, 0) if _SIDE[vi][n] == 0 else (0, 1, 0), (1 - q) ** 2 * 2 * np.pi * _SPIN[vi][n])
        if a > hold:                                        # drops away after the marble has left
            d = a - hold
            c[2] -= 11.0 * d * d
            M = M @ rot((0.9285, 0.3714, 0), d * d * 4.2 * _SPIN[vi][n])
    return [*c, hx, hy, hz, *M[:, 0], *M[:, 1], *M[:, 2], *col, mode, fill, flash, 0.0, 0.0, lum, E["shape"], 0.0, p1, E.get("metal", 0.0)]


# ---- particles: a box of points that wraps round the camera, whole boxes per loop ----------------------------------
_pp = E["particles"]
_box = np.array([b if b else abs(DELTA[i]) for i, b in enumerate(_pp["box"])], float)
_pv = np.array(_pp["vel"], float) * _box / PERIOD * (2.0 if _pp["kind"] == 1 else 1.0)
_rp = np.random.default_rng(11)
_pb = _rp.uniform(0, 1, (_pp["n"], 3)) * _box
_ps = _pp["size"][0] + (_pp["size"][1] - _pp["size"][0]) * _rp.uniform(0, 1, _pp["n"]) ** 2.2
_pl = _rp.uniform(0.35, 1.0, _pp["n"]) ** 2
_wob = _rp.uniform(0, 2 * np.pi, (_pp["n"], 2))
_pcol = hex_lin(_pp["color"])
for _i in range(3):
    if DELTA[_i]:
        assert abs((DELTA[_i] / _box[_i]) % 1) < 1e-6 or abs((DELTA[_i] / _box[_i]) % 1 - 1) < 1e-6, "particle box must divide the path"


BU = E.get("burst")


def bursts(t, pos, f):
    """What flies out of a tile when the marble lands: droplets, petals, glints or little hearts. Every one depends only on
    the time since its landing, so it loops."""
    if not BU:
        return np.zeros((0, 12), np.float32)
    out, v = [], VO[0]
    i = v.index(t)
    for k in range(i - 14, i + 1):
        a, n = t - v.time(k), k % v.N
        if not 0 <= a < BU["life"]:
            continue
        r = np.random.default_rng(1000 + n)
        q = a / BU["life"]
        for _ in range(BU["n"]):
            th, sp, up, tw, sz = r.uniform(0, 2 * np.pi), r.uniform(0.45, 1.0), r.uniform(0.35, 1.0), r.uniform(-1, 1), r.uniform(0.6, 1.0)
            o = v.tile(k) + np.array([np.cos(th), np.sin(th), 0]) * BU["ring"] * r.uniform(0.75, 1.0)
            late = r.uniform(0, 0.45) if BU["kind"] == 4 or BU.get("suck") else 0.0
            b = np.clip((q - late) / (1 - late), 0, 1)
            if BU.get("suck"):                               # drops leap off the tile and are drawn into the marble
                m, b = v.pos(t)[0], np.clip((q - 0.35 * late) / (1 - 0.35 * late), 0, 1)
                o[2] += 1.5 * up * np.sin(np.pi * min(1.0, b * 1.1))
                o = o + (m - o) * b ** 1.7
                size, alpha = BU["size"] * sz * min(1.0, a / 0.03) * (1 - 0.55 * b), 1.0 if b < 0.97 else 0.0
            elif BU["kind"] == 4:                            # glints sit on the gold and twinkle
                o[2] += 0.12
                size, alpha = BU["size"] * sz * np.sin(np.pi * b), np.sin(np.pi * b) * 2.2
            else:
                drag = (1 - np.exp(-3.0 * a)) / 3.0
                o = o + np.array([np.cos(th), np.sin(th), 0]) * BU["speed"] * sp * drag
                o[2] += BU["up"] * up * drag * 1.6 - 0.5 * BU["g"] * a * a + (0.25 if BU["kind"] == 3 else 0.35)
                size, alpha = BU["size"] * sz * min(1.0, a / 0.06) * (1 - 0.35 * q), 1 - q ** 3
            col = v.col[n] if BU["color"] == "tile" else hex_lin(BU["color"])
            col = col * (1 - BU["pale"]) + BU["pale"]
            d = (o - pos) @ f
            if d < 5:
                continue
            turn = tw * (0.5 if BU["kind"] == 5 else 3.0) + tw * 3.0 * a * (BU["kind"] == 2)
            out.append([*o, turn, 0.55 + 0.45 * np.cos(tw * 9 + 6 * a) if BU["kind"] == 2 else 1.0, 0, alpha, size, *col, BU["kind"]])
    return np.array(out, np.float32).reshape(-1, 12)


def particles(t, pos, f):
    vcam = (camera(t + 1e-3)[0] - camera(t - 1e-3)[0]) / 2e-3
    p = _pb + _pv * t
    w = 2 * np.pi * t / PERIOD
    if _pp["kind"] == 1 or _pv[2]:
        p = p + np.stack([0.6 * np.sin(3 * w + _wob[:, 0]), 0.6 * np.sin(2 * w + _wob[:, 1]), 0 * _wob[:, 0]], 1)
    lo = np.array([_box[0] / 2, 12.0 if DELTA[1] else _box[1] / 2, _box[2] / 2])
    rel = (p - pos + lo) % _box - lo
    edge = np.minimum(rel + lo, _box - lo - rel) / _box
    fade = np.clip(edge.min(1) / 0.08, 0, 1)
    d = rel @ f
    side = np.linalg.norm(rel - d[:, None] * f, axis=1)
    keep = (d > 3) & (fade > 0) & ((side > 3.4) | (d > 40))
    fade = fade * np.clip((d - 3) / 6, 0, 1)
    out = np.zeros((int(keep.sum()), 12), np.float32)
    q = (pos + rel)[keep]
    out[:, 0:3] = q
    out[:, 3:6] = q + (vcam - _pv) * _pp["trail"]
    out[:, 6] = (_pl * fade)[keep] * _pp["bright"]
    out[:, 7] = _ps[keep]
    out[:, 8:11] = _pcol
    out[:, 11] = _pp["kind"]
    if _pp["kind"] == 2:                                    # drifting petals turn over as they fall
        out[:, 3] = (_wob[:, 0] + 2 * w * np.sign(_wob[:, 1] - np.pi))[keep]
        out[:, 4] = (0.55 + 0.45 * np.cos(3 * w + _wob[:, 1]))[keep]
        out[:, 6] = fade[keep] * _pp["bright"]
    return out


# ---- frame records -------------------------------------------------------------------------------------------------
HDR, MAX_MARBLES, MF, MAX_SLABS, SF, MAX_PART, PF = 20, 2, 12, 96, 28, 900, 12
REC = HDR + MAX_MARBLES * MF + MAX_SLABS * SF + MAX_PART * PF


def clearing(s, other, pos, f, r, u):
    """0..1: how much a tile between the camera and the other lane's marble turns clear, so it never hides it."""
    def scr(p):
        q = np.asarray(p) - pos
        z = np.maximum(q @ f, 0.3)
        return np.stack([q @ r / z, q @ u / z], -1), z
    m, zm = scr(np.array(other[:3]))
    cor = np.array([[a, b, c] for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]) * s[3:6]
    p, z = scr(np.array(s[:3]) + cor @ np.array(s[6:15]).reshape(3, 3))
    near = np.clip((zm - z.min()) / 3.0, 0, 1)              # eases in as the tile comes nearer than the marble
    gap = np.linalg.norm(np.maximum(0, np.maximum(p.min(0) - m, m - p.max(0)))) - S.R / zm
    x = np.clip(1 - gap / (0.9 * S.R / zm), 0, 1)
    return float(x * x * (3 - 2 * x) * near * near * (3 - 2 * near))


@functools.lru_cache(None)
def _raw_clearing(vi, k, fr):
    t = fr / S.FPS
    if not -0.4 < t - VO[vi].time(k) < 2.5:
        return 0.0
    return clearing(tile_record(vi, k, t), VO[1 - vi].marble(t), *camera(t))


def smooth_clearing(vi, k, fr, hold=4, sigma=3.0):
    """The clearing held a few frames either side and blurred in time, so a tile fades instead of flicking."""
    n = int(3 * sigma)
    raw = [_raw_clearing(vi, k, fr + j) for j in range(-n - hold, n + hold + 1)]
    if max(raw) == 0:
        return 0.0
    top = [max(raw[j:j + 2 * hold + 1]) for j in range(2 * n + 1)]
    w = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    return float(np.dot(top, w) / w.sum())


def frame_record(fr):
    t = fr / S.FPS
    pos, f, r, u = camera(t)
    rec = np.zeros(REC, np.float32)
    ms = [v.marble(t) for v in VO]
    slabs = []
    for vi, v in enumerate(VO):
        i = v.index(t)
        n0 = len(slabs)
        for k in range(i - E["behind"], i + E["ahead"]):
            s = tile_record(vi, k, t)
            if s is None:
                continue
            rel = np.array(s[:3]) - pos
            if rel @ f < -4 or np.linalg.norm(rel) > 230 or len(slabs) - n0 >= MAX_SLABS // len(VO):
                continue
            far = (v.time(k) - t) / (E["ahead"] * PERIOD / v.N)      # new tiles grow in at the far end instead of popping in
            g = np.clip(min((1 - far) / 0.08, (230 - np.linalg.norm(rel)) / 30), 0, 1) if ANIM != "flyin" else 1.0
            if g <= 0:
                continue
            s[3:6] = [x * g for x in s[3:6]]
            if len(VO) > 1:
                s[25] = smooth_clearing(vi, k, fr)
            slabs.append(s)
    p = np.concatenate([particles(t, pos, f), bursts(t, pos, f)])[:MAX_PART]
    rec[0:3], rec[3:6], rec[6:9], rec[9:12] = pos, f, r, u
    rec[12] = np.tan(np.radians(C["fovy"]) / 2)
    rec[13:16] = light(t)
    rec[16:20] = len(ms), len(slabs), len(p), (t / PERIOD) % 1.0
    o = HDR
    rec[o:o + len(ms) * MF] = np.array(ms, np.float32).ravel()
    o = HDR + MAX_MARBLES * MF
    rec[o:o + len(slabs) * SF] = np.array(slabs, np.float32).ravel()
    o += MAX_SLABS * SF
    rec[o:o + p.size] = p.ravel()
    return rec


def write_scenes(path, frames):
    with open(path, "wb") as fh:
        for f in frames:
            fh.write(frame_record(f).tobytes())


def write_world(path):
    w = dict(E["world"])
    w.setdefault("BASE_GLOW", E["glow"])
    w["NOISE_L"] = abs(DELTA[1]) or 100.0
    w["WAVE"] = w.get("WAVE", 1.0)
    w["GRID"] = w["NOISE_L"] / round(w["NOISE_L"] / 5.0)
    if E["sky"] in skies.HAZE:
        w["FLOOR_FOG"] = skies.HAZE[E["sky"]]
    with open(path, "w") as fh:
        for k, v in w.items():
            v = hex_lin(v) if isinstance(v, str) else np.atleast_1d(v)
            fh.write(k + " " + " ".join(f"{float(x):.6g}" for x in v) + "\n")


if __name__ == "__main__":
    print(S.EPISODE, E["song_name"], f"loop {PERIOD:.3f} s = {NF} frames, path {LENGTH:.1f}, shift {DELTA}, heading turns {_turns}")
    for v in VO:
        g = v.pos(np.array([0.0, PERIOD]))
        print("  landings", v.N, "marble after one loop", g[1] - g[0] - v.D, "heights", round(v.P[:, 2].min(), 1), round(v.P[:, 2].max(), 1))
    print("  camera after one loop", camera(PERIOD)[0] - camera(0.0)[0] - DELTA)
    if len(VO) > 1:
        tt = np.arange(0, PERIOD, 1 / 240)
        d = np.linalg.norm(VO[0].pos(tt) - VO[1].pos(tt), axis=1)
        print("  closest the marbles get:", d.min().round(2), "at", tt[d.argmin()].round(2))
