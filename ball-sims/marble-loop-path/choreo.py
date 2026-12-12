"""Timeline, path, marble flight, camera and tile states for every frame; writes build/scenes.bin for loophop.c.

The path repeats every N = len(SONG) tiles shifted by DELTA, and everything (camera smoothing, streak field) is
built to be periodic, so frame NF is exactly frame 0 again."""
import numpy as np
import settings as S

N = len(S.SONG)
BEAT = 60.0 / S.BPM
EIGHTH = BEAT / 2
beats = np.array([d for _, d in S.SONG], float)
PERIOD = beats.sum() * BEAT
NF = int(round(PERIOD * S.FPS))
assert abs(NF / S.FPS - PERIOD) < 1e-9, "loop length must be a whole number of frames"
T_LAND = np.concatenate([[0.0], np.cumsum(beats)[:-1]]) * BEAT + S.PICKUP_BEATS * BEAT
HOP_T = beats * BEAT
MIDI = np.array([m for m, _ in S.SONG])


def hex_lin(h):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# ---- path: tile top-centres P[i] (x, y, z); P[i + N] = P[i] + DELTA ---------------------------------------------
hop_len = S.HOP_D0 * (HOP_T / EIGHTH) ** S.HOP_DP
s_cum = np.concatenate([[0.0], np.cumsum(hop_len)])        # arc length at each tile, N + 1 values
LENGTH = s_cum[-1]


def sway(s):
    x = np.zeros_like(np.asarray(s, float))
    for k, a, ph in S.SWAY:
        x = x + a * np.sin(2 * np.pi * k * s / LENGTH + ph)
    return x


P = np.stack([sway(s_cum[:N]), s_cum[:N], (MIDI - 69) * S.PITCH_RISE], 1)
DELTA = np.array([0.0, LENGTH, 0.0])


def tile_pos(k):
    k = np.asarray(k)
    return P[k % N] + (k // N)[..., None] * DELTA


def tile_time(k):
    k = np.asarray(k)
    return T_LAND[k % N] + (k // N) * PERIOD


# tiles face along the path: yaw from neighbours
_pp = tile_pos(np.arange(-1, N + 1))
_tan = _pp[2:] - _pp[:-2]
YAW = np.arctan2(-_tan[:, 0], _tan[:, 1])                  # rotation about z that turns +y onto the tangent


def apex(T):
    return S.HOP_H0 * (T / EIGHTH) ** S.HOP_HP


def marble_pos(t):
    """Marble centre at time t (any real t), including the loop drift."""
    t = np.atleast_1d(np.asarray(t, float))
    p = np.floor(t / PERIOD)
    tt = t - p * PERIOD
    i = np.searchsorted(T_LAND, tt, side="right") - 1
    s = (tt - T_LAND[i]) / HOP_T[i]
    a, b = tile_pos(i), tile_pos(i + 1)
    xy = a + (b - a) * s[:, None]
    z = a[:, 2] + (b[:, 2] - a[:, 2]) * s + 4 * apex(HOP_T[i]) * s * (1 - s) + S.R
    out = np.stack([xy[:, 0], xy[:, 1], z], 1) + p[:, None] * DELTA
    return out


# ---- camera: wrapped gaussian smoothing of the marble's path ----------------------------------------------------
FINE = 240
_tf = np.arange(int(PERIOD * FINE)) / FINE


def _wrap_smooth(vals, sigma):
    """vals sampled on _tf over one period, periodic after removing the linear drift."""
    n = len(vals)
    k = np.fft.rfftfreq(n, 1.0 / FINE)
    g = np.exp(-0.5 * (2 * np.pi * k * sigma) ** 2)
    return np.fft.irfft(np.fft.rfft(vals) * g, n)


_m = marble_pos(_tf)
_drift = _tf[:, None] / PERIOD * DELTA
_rel = _m - _drift
_sm = np.stack([_wrap_smooth(_rel[:, 0], S.CAM_SMOOTH_XY),
                _wrap_smooth(_rel[:, 1], S.CAM_SMOOTH_XY),
                _wrap_smooth(_rel[:, 2], S.CAM_SMOOTH_Z)], 1)
_dx = np.gradient(_sm[:, 0], 1.0 / FINE)
_vel_y = LENGTH / PERIOD
_heading = np.arctan2(_dx, _vel_y)                          # sideways drift of the smoothed path
_heading = _wrap_smooth(_heading, 0.6)


def _interp_periodic(arr, t):
    t = np.asarray(t, float) % PERIOD
    x = t * FINE
    i0 = np.floor(x).astype(int) % len(arr)
    f = x - np.floor(x)
    i1 = (i0 + 1) % len(arr)
    if arr.ndim == 2:
        f = f[..., None]
    return arr[i0] * (1 - f) + arr[i1] * f


def camera(t):
    tgt = _interp_periodic(_sm, t) + (t / PERIOD) * DELTA
    yaw = _interp_periodic(_heading, t) * S.CAM_YAW_FOLLOW
    fwd_h = np.array([np.sin(yaw), np.cos(yaw), 0.0])
    pos = tgt - fwd_h * S.CAM_BACK + np.array([0, 0, S.CAM_UP])
    look = tgt + fwd_h * S.CAM_LOOK_AHEAD + np.array([0, 0, S.CAM_LOOK_UP])
    f = look - pos
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return pos, f, r, u


def cam_velocity(t, dt=1e-3):
    return (camera(t + dt)[0] - camera(t - dt)[0]) / (2 * dt)


# ---- tiles ------------------------------------------------------------------------------------------------------
COLORS = {m: hex_lin(h) for m, h in S.PITCH_COLORS.items()}


def tile_state(k, t):
    """(centre, yaw, colour, fill radius or -1, flash) for tile k at time t."""
    c = tile_pos(k).astype(float).copy()
    a = t - tile_time(k)
    hw, hd, th = S.SLAB
    c[2] -= th / 2
    if a < 0:
        return c, YAW[k % N], np.zeros(3), -1.0, 0.0
    if a < 0.04:
        dip = S.DIP * a / 0.04
    else:
        dip = S.DIP * np.exp(-(a - 0.04) / S.DIP_T) * np.cos((a - 0.04) * 18.0)
    c[2] -= dip
    fill = S.FILL_SPEED * a
    flash = S.FLASH * np.exp(-a / S.FLASH_T)
    return c, YAW[k % N], COLORS[int(MIDI[k % N])], fill, flash


# ---- streak field: points that flow toward the camera, periodic in y over the loop -------------------------------
_rng = np.random.default_rng(11)
_STX = _rng.uniform(-55, 55, S.STREAKS)
_STY = _rng.uniform(0, LENGTH, S.STREAKS)
_STZ = _rng.uniform(-38, 34, S.STREAKS)
_STB = _rng.uniform(0.35, 1.0, S.STREAKS) ** 2
DRIFT_V = S.STREAK_DRIFT_LOOPS * LENGTH / PERIOD


def streaks(t, cam_pos, cam_f):
    out = []
    vrel = cam_velocity(t) + np.array([0, DRIFT_V, 0])
    base_y = cam_pos[1] - 12
    for j in range(S.STREAKS):
        y = _STY[j] - DRIFT_V * t
        y = base_y + (y - base_y) % LENGTH                  # nearest copy ahead of the camera
        if y - cam_pos[1] > 150:
            continue
        x = _STX[j] + cam_pos[0] * 0.0
        z = _STZ[j] + cam_pos[2] * 0.6
        p0 = np.array([x, y, z])
        rel = p0 - cam_pos
        if abs(rel[0]) < 5 and abs(rel[2] + S.CAM_UP) < 5:  # keep the marble's lane clear
            continue
        d = rel @ cam_f
        if d < 3:
            continue
        p1 = p0 + vrel * S.STREAK_TRAIL
        fade = min(1.0, (150 - (y - cam_pos[1])) / 40) * min(1.0, (d - 3) / 6)
        out.append([*p0, *p1, _STB[j] * fade, 1.0])
    return np.array(out, np.float32).reshape(-1, 8)


# ---- frame records -------------------------------------------------------------------------------------------------
MAX_SLABS, MAX_STREAKS = 64, 600
HDR_FLOATS = 3 * 4 + 1 + 4 + 3 + 2
SLAB_FLOATS = 16
REC_FLOATS = HDR_FLOATS + MAX_SLABS * SLAB_FLOATS + MAX_STREAKS * 8


def frame_record(f):
    t = f / S.FPS
    pos, fw, rt, up = camera(t)
    m = marble_pos(t)[0]
    hdr = np.zeros(HDR_FLOATS, np.float32)
    hdr[0:3], hdr[3:6], hdr[6:9], hdr[9:12] = pos, fw, rt, up
    hdr[12] = np.tan(np.radians(S.CAM_FOVY) / 2)
    hdr[13:16], hdr[16] = m, S.R
    L = np.array(S.LIGHT_DIR, float)
    hdr[17:20] = L / np.linalg.norm(L)
    # tiles from a few behind the marble to far ahead
    p = np.floor(t / PERIOD)
    i = np.searchsorted(T_LAND, t - p * PERIOD, side="right") - 1 + int(p) * N
    slabs = []
    for k in range(i - 6, i + 44):
        c, yaw, col, fill, flash = tile_state(k, t)
        if (c - pos) @ fw < -4 or np.linalg.norm(c - pos) > 220:
            continue
        hw, hd, th = S.SLAB
        imp = np.zeros(2)
        slabs.append([*c, hw / 2, hd / 2, th / 2, np.cos(yaw), np.sin(yaw), *col, fill, flash, *imp, 0.0])
        if len(slabs) == MAX_SLABS:
            break
    st = streaks(t, pos, fw)[:MAX_STREAKS]
    hdr[20] = len(slabs)
    hdr[21] = len(st)
    rec = np.zeros(REC_FLOATS, np.float32)
    rec[:HDR_FLOATS] = hdr
    if slabs:
        rec[HDR_FLOATS:HDR_FLOATS + len(slabs) * SLAB_FLOATS] = np.array(slabs, np.float32).ravel()
    o = HDR_FLOATS + MAX_SLABS * SLAB_FLOATS
    rec[o:o + st.size] = st.ravel()
    return rec


def write_scenes(path, frames):
    with open(path, "wb") as fh:
        for f in frames:
            fh.write(frame_record(f).tobytes())


if __name__ == "__main__":
    print(f"{N} landings, loop {PERIOD:.3f} s = {NF} frames, path length {LENGTH:.1f}")
    print("hop lengths", np.round(hop_len, 2))
    print("heights", np.round(P[:, 2], 2))
    a = marble_pos(np.array([0.0, PERIOD]))
    print("loop check marble", a[1] - a[0], "camera", camera(PERIOD)[0] - camera(0.0)[0])
