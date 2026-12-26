"""Builds, simulates and films the levels.

    python3 make_video.py sim  LEVEL...            # set + physics
    python3 make_video.py still LEVEL t...         # full-size stills
    python3 make_video.py preview LEVEL...         # low-res video of a level
    python3 make_video.py frames LEVEL...          # full-size frames (resumes finished chunks)
"""
import hashlib
import os
import struct
import subprocess
import sys
import time

import numpy as np
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("BUILD", os.path.join(HERE, "build"))
W, H, FPS = 1920, 1080, 30
CH = 60
EXTRA = 4
SHUTTER = 0.4
MAXD = 32
PHYS = dict(dt=1 / 3000.0, k=1.5e5, e_wood=0.42, e_ball=0.55, e_wall=0.45, mu_wood=0.35, mu_ball=0.18, mu_metal=0.15, gamma_t=300.0, roll_damp=0.3)


def sh(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def compile_all():
    os.makedirs(BUILD, exist_ok=True)
    for name, extra in (("sim", []), ("render", ["-fopenmp", "-ffast-math"])):
        src, exe = os.path.join(HERE, name + ".c"), os.path.join(BUILD, name)
        if not os.path.exists(exe) or os.path.getmtime(exe) < max(os.path.getmtime(src), os.path.getmtime(os.path.join(HERE, "mover.h"))):
            sh(["gcc", "-O3", "-march=native", "-w", *extra, "-o", exe, src, "-lm"])


def sim_time(L, t):
    """Video time -> simulated time (slow motion and the preroll)."""
    t = np.asarray(t, float)
    if not L.warp:
        return t + L.preroll
    g = np.arange(0, L.dur + 12, 1 / 240)
    r = np.interp(g, [k[0] for k in L.warp], [k[1] for k in L.warp])
    s = np.concatenate([[0], np.cumsum((r[1:] + r[:-1]) / 2) / 240])
    return np.interp(t, g, s) + L.preroll


def D(L):
    d = os.path.join(BUILD, L.name)
    os.makedirs(d, exist_ok=True)
    return d


def step_sim(L, quiet=False):
    d = D(L)
    L.write_scene(os.path.join(d, "scene.txt"))
    n = int(round(L.dur * FPS)) + 8
    sim_time(L, np.arange(n) / FPS).astype(np.float64).tofile(os.path.join(d, "times.bin"))
    p = dict(PHYS, **L.K)
    cmd = [os.path.join(BUILD, "sim"), os.path.join(d, "scene.txt"), d, os.path.join(d, "times.bin")] + [str(p[k]) for k in (
        "dt", "k", "e_wood", "e_ball", "e_wall", "mu_wood", "mu_ball", "mu_metal", "gamma_t", "roll_damp")] + [str(L.seed)]
    key = hashlib.sha256((open(os.path.join(d, "scene.txt")).read() + " ".join(cmd[4:]) + open(os.path.join(HERE, "sim.c")).read()).encode()
                         + open(os.path.join(d, "times.bin"), "rb").read()).hexdigest()
    st = os.path.join(d, "sim.sha")
    if os.path.exists(st) and open(st).read() == key:
        return
    t0 = time.time()
    sh(cmd, stderr=subprocess.DEVNULL if quiet else None)
    raw = np.fromfile(os.path.join(d, "pos_raw.bin"), np.uint8)
    frames, o = [], 0
    while o < len(raw):
        k = struct.unpack_from("<i", raw, o)[0]; o += 4
        frames.append(raw[o:o + 12 * k].view(np.float32).reshape(k, 3)); o += 12 * k
    nmax = max(len(f) for f in frames)
    with open(os.path.join(d, "pos.bin"), "wb") as f:
        f.write(struct.pack("<ii", len(frames), nmax))
        for fr in frames:
            a = np.full((nmax, 3), np.nan, np.float32); a[:len(fr)] = fr; f.write(a.tobytes())
    os.remove(os.path.join(d, "pos_raw.bin"))
    backfill(L)
    open(st, "w").write(key)
    print("%s: sim %.0f s, %d marbles, %d frames" % (L.name, time.time() - t0, nmax, len(frames)), flush=True)


def backfill(L):
    """The gold marble and its company are emitted just after the first frame: draw them back along their fall to
    frame 0, so nothing pops in at the cut."""
    d = D(L); n, k = np.fromfile(os.path.join(d, "pos.bin"), np.int32, 2); m = np.loadtxt(os.path.join(d, "marbles.txt"), ndmin=2)
    if not L.hero_drop: return
    p = np.memmap(os.path.join(d, "pos.bin"), np.float32, "r+", 8, (n, k, 3))
    for i in range(min(k, len(m))):
        ok = np.nonzero(np.isfinite(p[:20, i, 0]))[0]
        if len(ok) < 3 or ok[0] == 0 or p[ok[0], i, 2] < L.hero_drop[2] - 4: continue
        a = ok[0]; v = p[a + 1, i] - p[a, i]
        for f in range(a): p[f, i] = p[a, i] - v * (a - f)
    p.flush()


def colors(L):
    from kit import srgb_lin
    d = D(L); names = list(L.pals)
    m = np.loadtxt(os.path.join(d, "marbles.txt"), ndmin=2)
    out = np.zeros((len(m), 6), np.float32)
    for i, (ts, pal, idx, r, em) in enumerate(m):
        n = names[int(pal)]
        out[i] = (*srgb_lin(L.pals[n][int(idx)]), L.emis[n], r, L.style[n])
    if getattr(L, "recolor", None):
        L.recolor(out, m)
    out.tofile(os.path.join(d, "colors.bin"))


def load_pos(L):
    d = D(L)
    n, k = np.fromfile(os.path.join(d, "pos.bin"), np.int32, 2)
    return np.memmap(os.path.join(d, "pos.bin"), np.float32, "r", 8, (n, k, 3))


def hero_track(L):
    """The gold marble's path (frames, 3), held at its last position once it is gone."""
    m = np.loadtxt(os.path.join(D(L), "marbles.txt"), ndmin=2)
    names = list(L.pals)
    i = np.nonzero(m[:, 1] == names.index("gold"))[0]
    if not len(i):
        return None
    p = np.array(load_pos(L)[:, i[0]], float)
    ok = np.nonzero(np.isfinite(p[:, 0]))[0]
    p[:ok[0]] = p[ok[0]]
    if ok[-1] + 1 < len(p):
        v_ = p[ok[-1]] - p[ok[-1] - 1]
        for k in range(ok[-1] + 1, len(p)): p[k] = p[k - 1] + v_
    return p


def pchip(ts, ys, t):
    ts, ys = np.asarray(ts, float), np.asarray(ys, float)
    n = len(ts)
    if n == 1: return ys[0]
    h = np.diff(ts); dl = np.diff(ys) / h; m = np.zeros(n)
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
    i = int(np.clip(np.searchsorted(ts, t) - 1, 0, n - 2))
    u = min(max((t - ts[i]) / h[i], 0.0), 1.0)
    return (2 * u**3 - 3 * u**2 + 1) * ys[i] + (u**3 - 2 * u**2 + u) * h[i] * m[i] + (-2 * u**3 + 3 * u**2) * ys[i + 1] + (u**3 - u**2) * h[i] * m[i + 1]


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)


ATT_UP, ATT_PITCH, ATT_YAW = 1.55, -89.0, 90.0     # riding above the gold marble, looking straight down


class Camera:
    def __init__(self, L):
        self.L = L
        h = hero_track(L)
        self.h = None if h is None else gaussian_filter1d(h, 2.2, axis=0, mode="nearest")
        self.raw = h
        self.slow = None if h is None else gaussian_filter1d(h, 15, axis=0, mode="nearest")
        self.t_exit = None
        mt = np.loadtxt(os.path.join(D(L), "marbles.txt"), ndmin=2); b = np.nonzero(mt[:, 3] > 0.3)[0]
        self.big = None
        if len(b):
            g = np.array(load_pos(L)[:, b[0]], float); ok = np.nonzero(np.isfinite(g[:, 0]))[0]; g[:ok[0]] = g[ok[0]]; g[ok[-1]:] = g[ok[-1]]
            self.big = gaussian_filter1d(g, 9, axis=0, mode="nearest")
        if h is not None and L.exit_z is not None:
            z = h[:, 2]; a = np.nonzero(z < L.exit_z)[0]
            self.t_exit = a[0] / FPS if len(a) else None

    def hero(self, t):
        f = min(max(t * FPS, 0), len(self.h) - 1.001); i = int(f)
        return self.h[i] * (1 - f + i) + self.h[i + 1] * (f - i)

    def soft(self, t):
        """The gold marble's path, smoothed over about a second (for cameras that go along with it)."""
        f = min(max(t * FPS, 0), len(self.h) - 1.001); i = int(f)
        return self.slow[i] * (1 - f + i) + self.slow[i + 1] * (f - i)

    def giant(self, t):
        f = min(max(t * FPS, 0), len(self.big) - 1.001); i = int(f)
        return self.big[i] * (1 - f + i) + self.big[i + 1] * (f - i)

    def length(self):
        return self.L.dur if self.t_exit is None else min(self.L.dur, self.t_exit + self.L.exit_len)

    def keys(self, t):
        K = self.L.cam; ts = [k[0] for k in K]
        roll = [k[4] if len(k) > 4 else 0 for k in K]
        pos = np.array([pchip(ts, [k[1][j] for k in K], t) for j in range(3)])
        return pos, pchip(ts, [k[2] for k in K], t), pchip(ts, [k[3] for k in K], t), pchip(ts, roll, t)

    def at(self, t):
        L = self.L
        pos, yaw, pitch, roll = self.keys(t)
        if getattr(L, "cam_fn", None):
            pos, yaw, pitch, roll = L.cam_fn(self, t, pos, yaw, pitch, roll)
        w = 0.0
        if L.enter and self.h is not None:
            w = 1 - ease((t - L.enter[0]) / L.enter[1])
        if self.t_exit is not None:
            w = max(w, ease((t - self.t_exit) / L.exit_ease))
        if w > 0:
            ap = ATT_PITCH
            if L.exit_orbit and self.t_exit is not None and t > self.t_exit - 1:
                ap = pchip([k[0] for k in L.exit_orbit], [k[1] for k in L.exit_orbit], t - self.t_exit)
            q, y = np.radians(ap), np.radians(ATT_YAW)
            a = self.hero(t) - ATT_UP * np.array([np.cos(q) * np.cos(y), np.cos(q) * np.sin(y), np.sin(q)])
            pos = pos * (1 - w) + a * w
            dy = (ATT_YAW - yaw + 180) % 360 - 180
            yaw, pitch, roll = yaw + dy * w, pitch * (1 - w) + ap * w, roll * (1 - w)
        m = 0.22
        pos[0] = np.clip(pos[0], -L.sx + m, L.sx - m); pos[1] = np.clip(pos[1], -L.sy + m, L.sy - m)
        pitch = max(-89.9, min(89.9, pitch))
        y, p, q = np.radians(yaw), np.radians(pitch), np.radians(roll)
        f = np.array([np.cos(p) * np.cos(y), np.cos(p) * np.sin(y), np.sin(p)])
        u = np.array([-np.sin(p) * np.cos(y), -np.sin(p) * np.sin(y), np.cos(p)])
        r = np.cross(f, u)
        return pos, f, u * np.cos(q) + r * np.sin(q)

    def fov(self, t):
        fk = self.L.fovkeys
        return pchip([k[0] for k in fk], [k[1] for k in fk], t) if fk else self.L.fov


def door_glow(L, t):
    g = []
    for d in L.doors:
        x = 0.1; a = t - d["t"] + L.preroll
        if a >= -0.08:
            x += 2.6 * np.exp(-max(a, 0) / 0.28) * min(1, (a + 0.08) / 0.08)
            x += 0.4 * min(1, max(a, 0) / 0.2) if a < d["dur"] else 0.4 * np.exp(-(a - d["dur"]) / 0.8)
        g.append(x)
    return g + [0.0] * (MAXD - len(g))


def step_cam(L):
    C = Camera(L); dur = C.length(); nf = int(round(dur * FPS))
    out = [float(nf), float(14 + MAXD)]
    # subframes follow how fast the picture moves
    prev = None
    ks = []
    for fr in range(nf):
        t = fr / FPS
        p0, f0, u0 = C.at(t - 0.5 / FPS); p1, f1, u1 = C.at(t + 0.5 / FPS)
        ang = np.degrees(np.arccos(np.clip(np.dot(f0, f1), -1, 1))) + 0.4 * np.degrees(np.arccos(np.clip(np.dot(u0, u1), -1, 1)))
        mv = np.linalg.norm(p1 - p0)
        ks.append(5 if ang > 3.2 or mv > 0.19 else 1)
    for a, b, k in L.blur:
        for fr in range(nf):
            if a <= fr / FPS < b: ks[fr] = k
    lk = L.light_keys
    for fr in range(nf):
        t = fr / FPS; K = ks[fr]; out.append(float(K))
        for s in range(K):
            ts = t if K == 1 else t + (s / (K - 1) - 0.5) * SHUTTER / FPS
            p, f, u = C.at(ts); st = float(sim_time(L, max(ts, 0)))
            li = 1.0 if not lk else float(np.interp(ts, [k[0] for k in lk], [k[1] for k in lk]))
            out += [ts, st, *p, *f, *u, C.fov(ts), 1.0, li, *door_glow(L, st - L.preroll)]
    np.array(out, np.float32).tofile(os.path.join(D(L), "cam.bin"))
    return nf


def step_bake(L):
    d = D(L); L.write_look(os.path.join(d, "look.txt"))
    sc = [l for l in open(os.path.join(d, "scene.txt")) if l.split()[0] in ("S", "box", "cap", "door")]
    lk = [l for l in open(os.path.join(d, "look.txt")) if l.split()[0] in ("light", "langle", "lp")]
    key = hashlib.sha256(("".join(sc) + "".join(lk) + open(os.path.join(HERE, "render.c")).read().split("// ---------------------------------------------------------------- marbles")[0]).encode()).hexdigest()
    st, bk = os.path.join(d, "bake.sha"), os.path.join(d, "bake.bin")
    if os.path.exists(bk) and os.path.exists(st) and open(st).read() == key:
        return
    t0 = time.time()
    sh([os.path.join(BUILD, "render"), "bake", os.path.join(d, "scene.txt"), os.path.join(d, "look.txt"), bk], stderr=subprocess.DEVNULL)
    open(st, "w").write(key)
    print("%s: bake %.0f s" % (L.name, time.time() - t0), flush=True)


def prep(L):
    step_sim(L); colors(L); step_bake(L)
    return step_cam(L)


def rargs(L, f0, f1, w=W, h=H, extra=EXTRA):
    d = D(L); j = lambda n: os.path.join(d, n)
    return [os.path.join(BUILD, "render"), "video", j("scene.txt"), j("look.txt"), j("bake.bin"), j("pos.bin"), j("colors.bin"), j("rot.bin"), j("cam.bin"),
            str(w), str(h), str(f0), str(f1), str(extra)]


def still(L, t, w=W, h=H, extra=EXTRA):
    fr = int(round(t * FPS))
    p = subprocess.run(rargs(L, fr, fr + 1, w, h, extra), stdout=subprocess.PIPE, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(h, w, 3)


def encode(cmd, out, w, h, crf, preset="veryfast"):
    tmp = out.replace(".mp4", ".tmp.mp4")
    rp = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", tmp], stdin=rp.stdout)
    rp.stdout.close(); ff.wait(); rp.wait()
    if rp.returncode or ff.returncode:
        raise SystemExit("render failed: " + out)
    os.rename(tmp, out)


def preview(L, w=480, h=270, extra=1):
    nf = prep(L); t0 = time.time(); out = os.path.join(D(L), "preview.mp4")
    encode(rargs(L, 0, nf, w, h, extra), out, w, h, 20)
    print("%s: preview %d frames (%.1f s) in %.0f s" % (L.name, nf, nf / FPS, time.time() - t0), flush=True)
    return out


def frames(L):
    """Full-size frames, one encoded file per CH frames; finished chunks are skipped, so it resumes."""
    nf = prep(L); d = os.path.join(D(L), "chunks"); os.makedirs(d, exist_ok=True)
    for c0 in range(0, nf, CH):
        out = os.path.join(d, "c%04d.mp4" % c0)
        if os.path.exists(out): continue
        t0 = time.time(); c1 = min(nf, c0 + CH)
        encode(rargs(L, c0, c1), out, W, H, 18)
        print("%s %d-%d of %d: %.0f s" % (L.name, c0, c1, nf, time.time() - t0), flush=True)


def sheet(L, step=1.0, cols=6):
    """Contact sheet of the preview."""
    out = os.path.join(D(L), "sheet.jpg")
    n = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", os.path.join(D(L), "preview.mp4")]))
    rows = max(1, int(np.ceil(n / step / cols)))
    sh(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(D(L), "preview.mp4"), "-vf", f"fps=1/{step}:round=down,scale=320:-1,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "4", out])
    return out


if __name__ == "__main__":
    import levels
    compile_all()
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "still":
        from PIL import Image
        L = levels.get(args[0]); nf = prep(L)
        for a in args[1:]:
            t0 = time.time(); Image.fromarray(still(L, float(a))).save(os.path.join(D(L), "t%05.2f.png" % float(a))); print("still %s: %.1f s of %d frames" % (a, time.time() - t0, nf))
    else:
        for n in args or levels.ORDER:
            L = levels.get(n)
            if cmd == "sim": step_sim(L)
            elif cmd == "preview": preview(L); sheet(L)
            elif cmd == "frames": frames(L)
