#!/usr/bin/env python3
"""More Black Balls Every Round (Marble Pop): builds the game from sim.py, traces the static set once, renders every
frame with render.c, adds the flashes, crown and confetti, the soundtrack, and muxes. No words on screen.

  python3 make_video.py                 -> build/Marble_More_Black_Balls.mp4 + thumbnail.png
  python3 make_video.py --stills 30,330  stills of those frames (build/still_XXXX.png)
  python3 make_video.py --remux          new soundtrack, same frames
"""
import argparse
import colorsys
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as S  # noqa: E402

sys.path.insert(0, S.KIT)
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build"))
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
REC, NR = 4096, 160
F_S, F_T, F_PAL, F_K0, F_PADS, F_NS, F_NSH, F_NB, F_MASK, F_SPH, F_BLOB, F_SHARD = 0, 1, 2, 23, 24, 56, 57, 58, 64, 224, 704, 864
MAXS, MAXB, MAXSH = 40, 40, 200
G_FALL = 45.0          # a falling marble
CHUTE_DELAY = 0.72     # from the fall to the pop out of the chute
POP_T, HOP_T = 0.40, 0.24
NAMES = [n for n, _ in S.TEAM]
COLS_LIN = [S.srgb2lin(c) for _, c in S.TEAM]
BLACK = np.array([0.011, 0.011, 0.013])


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------ the game, frame by frame
class Story:
    def __init__(self):
        self.tl = json.load(open(os.path.join(BUILD, "timeline.json")))
        sim = np.load(os.path.join(BUILD, "sim.npz"))
        self.xs, self.dt = sim["xs"], float(sim["dt"])
        tl = self.tl
        self.t_win = tl["t_win"]
        self.s_win = tl["s_at_win"]
        self.winner = tl["winner"]
        self.n_frames = int(round((self.t_win + S.WIN_HOLD) * S.FPS))
        self.falls = {int(k): v for k, v in tl["falls"].items()}
        self.land = {i: f[0] + CHUTE_DELAY + POP_T for i, f in self.falls.items()}
        self.holes = tl["holes"]
        self.balls = tl["balls"]
        self.t_fall_ball = math.sqrt(2 * (S.DROP_H - S.BALL_R) / S.G_DROP)
        rng = np.random.default_rng(5)
        self.shard_seed = []
        for b in self.balls:
            pieces = []
            for qx in (-1, 1):
                for qz in (-1, 1):
                    pieces.append(dict(o=np.array([qx * 0.72, -0.2, qz * 0.72]), h=np.array([0.69, 0.19, 0.69]),
                                       v=np.array([qx * rng.uniform(1.0, 2.4), rng.uniform(-2.5, 0.5), qz * rng.uniform(1.0, 2.4)]),
                                       ax=rng.normal(size=3), w=rng.uniform(4, 10), tint=rng.uniform(0.9, 1.05)))
            for _ in range(5):
                pieces.append(dict(o=np.array([rng.uniform(-1, 1), -0.1, rng.uniform(-1, 1)]),
                                   h=np.array([1, 0.55, 1]) * rng.uniform(0.18, 0.3),
                                   v=np.array([rng.uniform(-3, 3), rng.uniform(2.0, 5.5), rng.uniform(-3, 3)]),
                                   ax=rng.normal(size=3), w=rng.uniform(8, 16), tint=rng.uniform(0.85, 1.0)))
            self.shard_seed.append(pieces)
        # studio colour per round, and the winner's colour at the end
        self.pals = [S.palette(*h) for h in S.ROUND_HUES]
        base_h = colorsys.rgb_to_hsv(*[c / 255 for c in (60, 80, 110)])[0]
        wc = S.TEAM[self.winner][1]
        wh = colorsys.rgb_to_hsv(*[c / 255 for c in wc])[0]
        self.win_pal = S.palette((wh - base_h) * 360, 1.45, 0.95, glow=0.8)

    def s(self, t):
        if t <= self.t_win:
            return S.V_SCROLL * t
        u = min(t - self.t_win, 1.0)
        return self.s_win + S.V_SCROLL * (u - 0.5 * u * u)

    def x_at(self, i, t):
        j = min(int(round(t / self.dt)), len(self.xs) - 1)
        return float(self.xs[j, i])

    def palette(self, t):
        r = min(int(t // S.ROUND_LEN), len(self.pals) - 1)
        p = self.pals[r]
        u = (t - r * S.ROUND_LEN) / 0.45
        if r > 0 and u < 1:
            u = u * u * (3 - 2 * u)
            p = self.pals[r - 1] * (1 - u) + p * u
        if t > self.t_win:
            u = min(1.0, (t - self.t_win) / 0.5)
            u = u * u * (3 - 2 * u)
            p = p * (1 - u) + self.win_pal * u
        return p

    def marble(self, i, t):
        """Centre and extra glow of marble i at t, or None when it can't be seen."""
        if i not in self.falls or t < self.falls[i][0]:
            x = self.x_at(i, t)
            emit = 0.0
            if i == self.winner and t > self.t_win:
                emit = 0.10 + 0.08 * math.sin((t - self.t_win) * 6.0)
            return np.array([x, S.R, S.Z_LINE]), emit
        tf, k, c = self.falls[i]
        u = t - tf
        if u < 0.55:
            x0 = self.x_at(i, tf)
            x = x0 + (S.col_x(c) - x0) * min(1.0, u / 0.25) * 0.35
            y = S.R - 1.2 * u - 0.5 * G_FALL * u * u
            z = S.Z_LINE + (self.s(t) - self.s(tf))
            return np.array([x, y, z]), 0.0
        u = t - tf - CHUTE_DELAY
        px = S.pad_x(i)
        y_rest = S.PAD_Y1 + S.R
        if u < 0:
            return None
        if u < POP_T:
            a = u / POP_T
            z0, z1 = 0.6, S.PAD_Z
            y0 = S.CHUTE[0]
            g = 30.0
            vy = (y_rest - y0 + 0.5 * g * POP_T ** 2) / POP_T
            return np.array([px, y0 + vy * u - 0.5 * g * u * u, z0 + (z1 - z0) * a]), 0.0
        u -= POP_T
        if u < HOP_T:
            h = 0.38 * 4 * (u / HOP_T) * (1 - u / HOP_T)
            return np.array([px, y_rest + h, S.PAD_Z]), 0.0
        return np.array([px, y_rest, S.PAD_Z]), 0.0

    def ball(self, b, t):
        th = b["t_hit"]
        if t < th:
            y = S.BALL_R + 0.5 * S.G_DROP * (th - t) ** 2
            if y > S.DROP_H:
                return None
            return np.array([b["x"], y, b["z"]])
        u = t - th
        if u > 0.7:
            return None
        return np.array([b["x"], S.BALL_R - 3.0 * u - 0.5 * 40 * u * u, b["z"] + self.s(t) - self.s(th)])

    def shards(self, t):
        out = []
        for b, pieces in zip(self.balls, self.shard_seed):
            u = t - b["t_hit"]
            if u < 0 or u > 0.8:
                continue
            base = np.array([b["x"], 0.0, b["z"] + self.s(t) - self.s(b["t_hit"])])
            for p in pieces:
                c = base + p["o"] + p["v"] * u + np.array([0, -0.5 * 40 * u * u, 0])
                if c[1] < -6:
                    continue
                ax = p["ax"] / np.linalg.norm(p["ax"])
                a = p["w"] * u
                K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
                Rm = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
                out.append((c, p["h"], Rm, p["tint"]))
        return out[:MAXSH]

    def pads(self, t):
        g = np.zeros(8)
        for i, tl in self.land.items():
            if t >= tl:
                g[i] = 0.85 + 0.9 * math.exp(-(t - tl) / 0.22)
        if t > self.t_win + 0.3:
            u = (t - self.t_win - 0.3) * 7.0
            for k in range(8):
                if k in self.land:
                    g[k] += 0.9 * max(0.0, math.cos((u - k) * 0.9)) ** 6
        return g

    def record(self, f):
        t = f / S.FPS
        r = np.zeros(REC, np.float32)
        s = self.s(t)
        r[F_S], r[F_T] = s, t
        r[F_PAL:F_PAL + 21] = self.palette(t)
        k_front = math.floor((S.ZFRONT + S.T - s) / S.T)
        k0 = k_front - NR + 1
        r[F_K0] = k0
        mask = np.zeros(NR, np.int32)
        for k, c, tb, _ in self.holes:
            if t >= tb and k0 <= k < k0 + NR:
                mask[k - k0] |= 1 << c
        r[F_MASK:F_MASK + NR] = mask
        g = self.pads(t)
        for k in range(8):
            r[F_PADS + 4 * k] = g[k]
            r[F_PADS + 4 * k + 1:F_PADS + 4 * k + 4] = COLS_LIN[k]
        sph = []
        for i in range(8):
            m = self.marble(i, t)
            if m is not None and m[0][1] > -6:
                sph.append((m[0], S.R, COLS_LIN[i], 0, m[1]))
        blobs = []
        for b in self.balls:
            c = self.ball(b, t)
            if c is None:
                continue
            sph.append((c, S.BALL_R, BLACK, 1, 0.0))
            if t < b["t_hit"]:
                fr = (c[1] - S.BALL_R) / (S.DROP_H - S.BALL_R)
                blobs.append((b["x"], b["z"], S.BALL_R * (0.8 + 0.9 * fr), 0.62 * (1 - fr) ** 1.4 + 0.06))
        sph = sph[:MAXS]
        r[F_NS] = len(sph)
        for j, (c, rad, alb, kind, emit) in enumerate(sph):
            r[F_SPH + 12 * j:F_SPH + 12 * j + 9] = [*c, rad, *alb, kind, emit]
        blobs = blobs[:MAXB]
        r[F_NB] = len(blobs)
        for j, b in enumerate(blobs):
            r[F_BLOB + 4 * j:F_BLOB + 4 * j + 4] = b
        sh = self.shards(t)
        r[F_NSH] = len(sh)
        for j, (c, h, Rm, tint) in enumerate(sh):
            r[F_SHARD + 16 * j:F_SHARD + 16 * j + 16] = [*c, *h, *Rm.ravel(), tint]
        return r

    def project(self, p):
        import look
        return look.project_with(S.camera(), S.CAM_FOVY, S.CAM_SHIFT, p, S.W, S.H)


# ------------------------------------------------------------------ overlays: flashes, crown, confetti, shake
_CROWN = []


def crown_sprite():
    if not _CROWN:
        import skia
        sys.path.append(os.path.join(S.PROPS, "ball-sims", "crown-icon"))
        from crown_icon import draw_crown
        s = 5.0
        w, h = int(112 * s), int(86 * s)
        surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        cv = surf.getCanvas()
        cv.clear(skia.ColorTRANSPARENT)
        draw_crown(cv, w / 2, h / 2 + 4 * s, s=s, glow=1.0)
        a = surf.makeImageSnapshot().toarray().astype(np.float32)
        al = a[..., 3:4]
        a[..., :3] = np.where(al > 0, a[..., :3] * 255.0 / np.maximum(al, 1), 0)
        _CROWN.append(Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA"))
    return _CROWN[0]


class Overlay:
    def __init__(self, st):
        self.st = st
        rng = np.random.default_rng(9)
        n = 160
        cols = [c for _, c in S.TEAM]
        self.conf = dict(x=rng.uniform(0, S.W, n), y0=rng.uniform(-0.7, -0.02, n) * S.H,
                         vy=rng.uniform(0.33, 0.58, n) * S.H, vx=rng.uniform(-60, 60, n), rot=rng.uniform(0, 6.3, n),
                         vr=rng.uniform(-7, 7, n), col=[tuple(cols[i]) for i in rng.integers(0, 8, n)],
                         w=rng.uniform(11, 19, n))
        yy, xx = np.mgrid[0:S.H, 0:S.W]
        dx = (xx + 0.5) / S.W - 0.5
        dy = (yy + 0.5) / S.H - 0.5
        r = np.sqrt((dx / 0.5) ** 2 + (dy / 0.5) ** 2)
        self.edge = (np.clip((r - 0.74) / 0.5, 0, 1) ** 1.6).astype(np.float32)[..., None]
        self.impacts = sorted(b["t_hit"] for b in st.balls)
        self.first = None

    def marble_px(self, i, t):
        m = self.st.marble(i, t)
        x0, y0, _ = self.st.project(m[0])
        x1, _, _ = self.st.project(m[0] + np.array([S.R, 0, 0]))
        return x0, y0, abs(x1 - x0)

    def shake(self, t):
        a = 0.0
        for th in self.impacts:
            u = t - th
            if 0 <= u < 0.3:
                a += 4.0 * math.exp(-u / 0.09)
        return min(a, 11.0)

    def apply(self, img, f):
        st = self.st
        t = f / S.FPS
        out = None
        for i, (tf, _, _) in st.falls.items():
            u = t - tf
            if 0 <= u < 0.7:
                a = 0.22 * math.exp(-u / 0.28)
                out = img.astype(np.float32) if out is None else out
                out = out * (1 - self.edge * a) + np.array(S.TEAM[i][1], np.float32) * (self.edge * a)
        if t >= st.t_win:
            g = min(1.0, (t - st.t_win) / 0.4)
            a = 0.20 * g
            out = img.astype(np.float32) if out is None else out
            out = out * (1 - self.edge * a) + np.array([255, 214, 90], np.float32) * (self.edge * a)
        if out is not None:
            img = np.clip(out + 0.5, 0, 255).astype(np.uint8)
        a = self.shake(t)
        if a > 0.3:
            import cv2
            dx = a * math.sin(t * 91.0)
            dy = a * math.cos(t * 73.0)
            M = np.float32([[1.012, 0, dx - 0.006 * S.W], [0, 1.012, dy - 0.006 * S.H]])
            img = cv2.warpAffine(img, M, (S.W, S.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if t >= st.t_win:
            im = Image.fromarray(img).convert("RGBA")
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(lay)
            dt = t - st.t_win
            x0, y0, pr = self.marble_px(st.winner, t)
            if dt < 0.9:
                u = dt / 0.9
                for grow, wid in ((1.0, 8.0), (0.6, 5.0)):
                    rad = pr * (1.2 + 2.6 * grow * (1 - (1 - u) ** 2))
                    al = int(240 * (1 - u) ** 1.2)
                    dr.ellipse([x0 - rad, y0 - rad, x0 + rad, y0 + rad], outline=(255, 222, 110, al),
                               width=max(2, int(wid * (1 - 0.5 * u))))
            d2 = dt - 0.25
            if d2 > 0:
                sc = 1.0 if d2 > 0.35 else max(0.01, 1 - (1 - d2 / 0.35) ** 3) * 1.1
                spr = crown_sprite()
                w = 5.0 * pr * sc
                h = w * spr.height / spr.width
                spr = spr.resize((max(2, int(w)), max(2, int(h))), Image.LANCZOS)
                cy = y0 - pr * (2.1 + 0.15 * math.sin(dt * 5.0))
                lay.alpha_composite(spr, (int(x0 - spr.width / 2), max(0, int(cy - spr.height / 2))))
            cf = self.conf
            yy = cf["y0"] + cf["vy"] * dt
            xx = cf["x"] + cf["vx"] * dt + 22 * np.sin(dt * 3 + cf["rot"])
            for i in range(len(yy)):
                if -20 < yy[i] < S.H + 20:
                    a2 = cf["rot"][i] + cf["vr"][i] * dt
                    wd, ht = cf["w"][i], cf["w"][i] * 0.55 * (0.35 + 0.65 * abs(math.cos(a2 * 1.3)))
                    ca, sa = math.cos(a2), math.sin(a2)
                    pts = [(xx[i] + ca * px - sa * py, yy[i] + sa * px + ca * py) for px, py in
                           ((-wd / 2, -ht / 2), (wd / 2, -ht / 2), (wd / 2, ht / 2), (-wd / 2, ht / 2))]
                    dr.polygon(pts, fill=(*cf["col"][i], 255))
            img = np.asarray(Image.alpha_composite(im, lay).convert("RGB"))
        fade_from = st.n_frames - int(S.LOOP_FADE * S.FPS)
        if f >= fade_from and self.first is not None:
            u = (f - fade_from + 1) / (st.n_frames - fade_from)
            u = u * u * (3 - 2 * u)
            img = np.clip(img.astype(np.float32) * (1 - u) + self.first.astype(np.float32) * u + 0.5, 0, 255).astype(np.uint8)
        return img


# ------------------------------------------------------------------ build steps
def binary():
    exe = os.path.join(BUILD, "render")
    src = os.path.join(HERE, "render.c")
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", exe, src, "-lm"])
    return exe


def static_pass(exe):
    scene = os.path.join(BUILD, "scene.txt")
    S.write_scene(scene, *S.SAMPLES)
    key = open(scene).read() + open(os.path.join(HERE, "render.c")).read()
    import hashlib
    h = hashlib.sha256(key.encode()).hexdigest()[:16]
    out = os.path.join(BUILD, "static.bin")
    stamp = os.path.join(BUILD, "static.sha")
    if os.path.exists(out) and os.path.exists(stamp) and open(stamp).read() == h:
        return scene, out
    log("static set: tracing shadows, occlusion and reflections (cached after the first run)...")
    t0 = time.time()
    subprocess.check_call([exe, "static", scene, out + ".tmp"])
    os.replace(out + ".tmp", out)
    open(stamp, "w").write(h)
    log(f"static set done in {time.time() - t0:.0f} s")
    return scene, out


def write_frames(st):
    path = os.path.join(BUILD, "frames.bin")
    with open(path, "wb") as f:
        for fr in range(st.n_frames):
            f.write(st.record(fr).tobytes())
    return path


def render_range(exe, scene, sbin, fbin, f0, f1, threads=1):
    env = dict(os.environ, OMP_NUM_THREADS=str(threads))
    p = subprocess.Popen([exe, "frames", scene, sbin, fbin, str(f0), str(f1)], stdout=subprocess.PIPE, env=env)
    n = S.W * S.H * 3
    for f in range(f0, f1):
        buf = p.stdout.read(n)
        if len(buf) < n:
            raise RuntimeError("renderer stopped early")
        yield f, np.frombuffer(buf, np.uint8).reshape(S.H, S.W, 3)
    p.wait()


def worker(f0, f1, out, threads):
    st = Story()
    ov = Overlay(st)
    exe = os.path.join(BUILD, "render")
    scene, sbin, fbin = os.path.join(BUILD, "scene.txt"), os.path.join(BUILD, "static.bin"), os.path.join(BUILD, "frames.bin")
    ov.first = np.asarray(Image.open(os.path.join(BUILD, "first.png")).convert("RGB"))
    tmp = out[:-4] + ".tmp.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}",
                            "-r", str(S.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(CRF),
                            "-pix_fmt", "yuv420p", "-g", "60", "-threads", "1", tmp], stdin=subprocess.PIPE)
    t0 = time.time()
    for f, img in render_range(exe, scene, sbin, fbin, f0, f1, threads):
        enc.stdin.write(ov.apply(img, f).tobytes())
        if (f - f0) % 30 == 0:
            log(f"part {os.path.basename(out)}: frame {f} ({(time.time() - t0) / max(1, f - f0 + 1):.2f} s/frame)")
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.replace(tmp, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default="")
    ap.add_argument("--remux", action="store_true")
    ap.add_argument("--no-thumb", action="store_true")
    ap.add_argument("--thumb-frame", type=int, default=None)
    ap.add_argument("--worker", nargs=4)
    a = ap.parse_args()
    os.makedirs(BUILD, exist_ok=True)
    if a.worker:
        worker(int(a.worker[0]), int(a.worker[1]), a.worker[2], int(a.worker[3]))
        return
    if not os.path.exists(os.path.join(BUILD, "timeline.json")):
        subprocess.check_call([sys.executable, os.path.join(HERE, "sim.py")])
    st = Story()
    log(f"game: {st.n_frames} frames ({st.n_frames / S.FPS:.2f} s), winner {NAMES[st.winner]}, "
        f"falls " + ", ".join(f"{NAMES[i]} {v[0]:.2f}s" for i, v in sorted(st.falls.items(), key=lambda kv: kv[1][0])))
    exe = binary()
    scene, sbin = static_pass(exe)
    fbin = write_frames(st)
    wav = os.path.join(BUILD, "music.wav")
    import sound
    if a.remux:
        sound.build(st, wav)
        mux(wav)
        return
    ov = Overlay(st)
    first = next(render_range(exe, scene, sbin, fbin, 0, 1, threads=2))[1]
    Image.fromarray(first).save(os.path.join(BUILD, "first.png"))
    ov.first = first
    if a.stills:
        for fs in [int(v) for v in a.stills.split(",") if v]:
            for f, img in render_range(exe, scene, sbin, fbin, fs, fs + 1, threads=2):
                Image.fromarray(ov.apply(img, f)).save(os.path.join(BUILD, f"still_{f:04d}.png"))
                log(f"still {f}")
        return
    sound.build(st, wav)
    t0 = time.time()
    n = st.n_frames
    # the later rounds have more on screen, so the second half is split a little earlier
    cut = int(n * 0.47)
    parts = [(0, cut), (cut, n)] if WORKERS == 2 else [(0, n)]
    procs = []
    outs = []
    for k, (f0, f1) in enumerate(parts):
        out = os.path.join(BUILD, f"part{k + 1}.mp4")
        outs.append(out)
        procs.append(subprocess.Popen([sys.executable, __file__, "--worker", str(f0), str(f1), out,
                                       str(1 if WORKERS == 2 else 2)]))
    for p in procs:
        if p.wait() != 0:
            raise SystemExit("a worker failed")
    log(f"frames rendered in {(time.time() - t0) / 60:.1f} min")
    mux(wav)
    if not a.no_thumb:
        thumb(st, exe, scene, sbin, fbin, a.thumb_frame)


def mux(wav):
    import pipeline as P
    parts = [os.path.join(BUILD, f"part{k}.mp4") for k in (1, 2) if os.path.exists(os.path.join(BUILD, f"part{k}.mp4"))]
    out = os.path.join(BUILD, S.FILE + ".mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")


def thumb(st, exe, scene, sbin, fbin, frame=None):
    if frame is None:
        # the last round's wall of black balls landing, everyone still in it
        r = len(S.VOLLEYS) - 1
        frame = int((r * S.ROUND_LEN + S.VOLLEYS[r][0][0] - 0.12) * S.FPS)
    ov = Overlay(st)
    ov.impacts = []
    for f, img in render_range(exe, scene, sbin, fbin, frame, frame + 1, threads=2):
        Image.fromarray(img).save(os.path.join(BUILD, "thumbnail.png"))
    log(f"thumbnail frame {frame}")


if __name__ == "__main__":
    main()
