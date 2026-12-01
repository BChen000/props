"""One command for the Jupiter face-marble race Short.

  python3 make_video.py                       # -> build/Jupiter_Marble_Race.mp4 (+ build/thumbnail.png)
  RES=540x960 python3 make_video.py           # half-size draft
  python3 make_video.py --stills 1,3,20,40    # stills at these video times (s) into build/stills/
  python3 make_video.py --max-frames 90       # only the first frames (quick check of the pipeline)
"""
import math
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "shared", "lowpoly-gl")]
import settings as S  # noqa: E402
import geo, textures, faces, sim, hud, audio  # noqa: E402
import post  # noqa: E402
from glr import Renderer  # noqa: E402


# --- the set ------------------------------------------------------------------------------------------------------
class Scene:
    def __init__(self, racers):
        self.track = geo.Track(S)
        self.r = Renderer(S.W, S.H, msaa=4, shadow=1024)
        parts = self.track.parts(S)
        parts["arch"] = self.track.arch(S, 0.0)
        parts["ball"] = geo.sphere(1.0, 64, 32)
        parts["planet"] = geo.sphere(1.0, 128, 64)
        self.r.add_meshes(parts)
        self.r.add_texture("jupiter", textures.jupiter())
        for k, m in enumerate(S.MOONS):
            self.r.add_texture(f"moon{k}", textures.flat(m[4], seed=k))
        for i, (_, f) in enumerate(racers):
            self.r.add_texture(f"face{i}", textures.face_wrap(f))
        self.n = len(racers)
        rng = np.random.default_rng(11)
        d = rng.standard_normal((S.STARS, 3)); self.stars = d / np.linalg.norm(d, axis=1, keepdims=True)
        self.star_b = rng.uniform(90, 255, S.STARS) * (rng.random(S.STARS) ** 2 * 0.6 + 0.4)
        self.lights = [dict(type="dir", dir=(0.55, 0.75, -0.45), col=(1.0, 0.95, 0.88), energy=2.4, spec=1.0),
                       dict(type="dir", dir=(-0.6, -0.2, 0.3), col=(0.45, 0.5, 0.65), energy=0.35, spec=0.3)]
        self.env = dict(amb_top=(0.16, 0.14, 0.15), amb_bot=(0.05, 0.04, 0.05), bg=(0, 0, 0))

    def items(self, s, lane, t):
        M = np.diag([S.PLANET_R] * 3 + [1.0]); a = t * 0.02
        M[:3, :3] = geo.rot((0, 0, 1), a) @ M[:3, :3]
        it = [("planet", M, dict(tex="jupiter", spec=0.05, shin=8)),
              ("track", np.eye(4), dict(spec=0.25, shin=30)),
              ("dashes", np.eye(4), dict(emit=(0.05, 0.01, 0.0), spec=0.1)),
              ("arch", np.eye(4), dict(spec=0.3, shin=20))]
        for k, (x, y, z, r, _) in enumerate(S.MOONS):
            Mm = np.diag([r, r, r, 1.0]); Mm[:3, 3] = (x, y, z)
            it.append(("ball", Mm, dict(tex=f"moon{k}", spec=0.02)))
        for i in range(self.n):
            it.append(("ball", geo.marble_matrix(self.track, s[i], lane[i], S.MARBLE_R, i * 1.3),
                       dict(tex=f"face{i}", spec=0.9, shin=90)))
        return it

    def render(self, cam, s, lane, t, frame):
        # key light follows the camera (from over its left shoulder), so the planet's near side is always lit
        f = np.subtract(cam["target"], cam["eye"]); f /= np.linalg.norm(f)
        up = np.asarray(cam.get("up", (0, 0, 1)), float); left = np.cross(up, f); left /= np.linalg.norm(left)
        key = f - 0.45 * up - 0.35 * left
        lights = [dict(self.lights[0], dir=tuple(key / np.linalg.norm(key)))] + self.lights[1:]
        img = self.r.render(self.items(s, lane, t), cam, lights, self.env)
        rgb = post.finish(img, dict(exposure=1.05, bloom=0.12, bloom_t=1.2, vignette=0.22, grain=0.006, sat=1.05,
                                    shadow_tint=(1.0, 0.98, 1.02), high_tint=(1.03, 1.0, 0.96)), frame)
        return self._stars(rgb, img[..., 3], cam)

    def _stars(self, rgb, depth, cam):
        from glr import look_at, perspective
        V = look_at(cam["eye"], cam["target"], cam.get("up", (0, 0, 1)))
        P = perspective(cam["fov"], S.W / S.H, 0.02, 200.0)
        d = np.c_[self.stars, np.zeros(len(self.stars))] @ (P @ V).T       # direction only: w = 0
        ok = d[:, 3] > 1e-6
        x = (d[ok, 0] / d[ok, 3] * 0.5 + 0.5) * S.W; y = (0.5 - d[ok, 1] / d[ok, 3] * 0.5) * S.H
        b = self.star_b[ok]
        m = (x >= 0) & (x < S.W - 1) & (y >= 0) & (y < S.H - 1)
        xi, yi, b = x[m].astype(int), y[m].astype(int), b[m]
        sky = depth[yi, xi] > 500                                            # background only
        xi, yi, b = xi[sky], yi[sky], b[sky]
        sz = max(1, round(S.W / 540))
        for dx in range(sz):
            for dy in range(sz):
                xx, yy = np.clip(xi + dx, 0, S.W - 1), np.clip(yi + dy, 0, S.H - 1)
                rgb[yy, xx] = np.maximum(rgb[yy, xx], b[:, None].astype(np.uint8))
        return rgb


# --- cameras ------------------------------------------------------------------------------------------------------
def chase_cam(tr, cs, near=False):
    back, side, up = (1.45, 0.22, 0.5) if near else (2.3, 0.28, 0.85)
    eye = tr.at(cs - back, side, up); target = tr.at(cs + 1.1, -0.1, 0.0)
    return dict(eye=eye, target=target, fov=52 if near else 50, up=tuple(tr.frame(cs)[2]))


def wide_cam(u):
    a = math.radians(-70 + 25 * u); d = 37.0
    return dict(eye=(d * math.cos(a), d * math.sin(a), 13.0 - 2 * u), target=(0, 0, -0.5), fov=40)


def front_cam(tr, cs):
    """Ahead of the pack on the road, looking back at the marbles as they come."""
    return dict(eye=tr.at(cs + 1.9, 0.15, 0.55), target=tr.at(cs - 0.4, 0.0, 0.05), fov=50,
                up=tuple(tr.frame(cs)[2]))


def finish_cam(tr, goal_s):
    return dict(eye=tr.at(goal_s + 1.15, 0.3, 0.42), target=tr.at(goal_s - 1.0, -0.05, 0.12), fov=50,
                up=tuple(tr.frame(goal_s)[2]))


# --- timeline -----------------------------------------------------------------------------------------------------
def timeline(R):
    fin = R["finish"]; tf = float(np.nanmin(fin)); dt = 1 / S.FPS
    frames = []
    t = 0.0
    while t < S.T_PICK:
        frames.append(("pick", 0.0, t)); t += dt
    t0 = t
    while t < t0 + S.T_COUNT:
        frames.append(("count", 0.0, t)); t += dt
    rt = 0.0
    while rt < tf + 1.4:
        frames.append(("race", rt, t)); t += dt
        rt += dt * (S.FINISH_SLOWMO if tf - 1.2 <= rt <= tf + 0.4 else 1.0)
    t1 = t
    while t < t1 + S.T_RESULTS:
        frames.append(("results", rt, t)); t += dt
    return frames, tf


def state(R, rt):
    k = min(int(round(rt / sim.DT)), len(R["t"]) - 1)
    return R["s"][k], R["lane"][k]


def main():
    args = sys.argv[1:]
    stills = [float(x) for x in args[args.index("--stills") + 1].split(",")] if "--stills" in args else None
    max_frames = int(args[args.index("--max-frames") + 1]) if "--max-frames" in args else None
    os.makedirs(S.BUILD, exist_ok=True)
    racers = faces.racers(); n = len(racers)
    t_start = time.time()
    sc = Scene(racers); tr = sc.track
    R = sim.run(tr.L, n)
    frames, tf = timeline(R)
    goal = R["goal"]; winner = int(np.nanargmin(R["finish"]))
    gap = np.sort(R["finish"])[1] - tf
    H = hud.HUD(racers)
    print(f"{n} racers, lap {tr.L:.1f}, winner {racers[winner][0]} at {tf:.2f} s (gap {gap:.3f} s), "
          f"{len(frames)} frames ({len(frames) / S.FPS:.1f} s)", flush=True)

    # camera s, smoothed over the race so the chase doesn't twitch when the lead changes
    cs, cam_s = 0.0, {}
    for idx, (ph, rt, vt) in enumerate(frames):
        s, _ = state(R, rt); lead = s.max(); mid = np.sort(s)[-min(3, n):].mean()
        want = 0.7 * lead + 0.3 * mid
        cs = want if idx == 0 else cs + (want - cs) * 0.18
        cam_s[idx] = cs

    jet_v = []                    # (video time, racer) for captions and whooshes
    for et, i in R["events"]:
        hit = next((vt for ph, rt, vt in frames if ph == "race" and rt >= et), None)
        if hit is not None:
            jet_v.append((hit, i))

    res_start = next(vt for ph, rt, vt in frames if ph == "results")

    def frame_at(idx, overlay=True):
        ph, rt, vt = frames[idx]
        s, lane = state(R, rt)
        if ph == "pick":
            cam = wide_cam(0.0)
        elif ph == "count":
            cam = chase_cam(tr, float(np.mean(s)) + 0.3, near=True)
        elif ph == "race" and tf - 1.2 <= rt <= tf + 1.4:
            cam = finish_cam(tr, goal)
        elif ph == "race" and S.WIDE_AT <= rt < S.WIDE_AT + S.WIDE_LEN:
            cam = wide_cam((rt - S.WIDE_AT) / S.WIDE_LEN)
        elif ph == "race" and S.FRONT_AT <= rt < S.FRONT_AT + S.FRONT_LEN:
            cam = front_cam(tr, cam_s[idx])
        elif ph == "results":
            cam = finish_cam(tr, goal)
        else:
            cam = chase_cam(tr, cam_s[idx])
        cam = {k: (tuple(map(float, v)) if isinstance(v, (np.ndarray, tuple)) else v) for k, v in cam.items()}
        rgb = sc.render(cam, s, lane, rt, idx)
        if not overlay:
            return rgb

        clock = min(rt, tf)
        done = ~np.isnan(R["finish"]) & (R["finish"] <= rt)
        key = np.where(done, 1e6 - np.nan_to_num(R["finish"]), s)
        ranking = list(np.argsort(-key))
        caption, cap_a = None, 1.0
        for jt, i in jet_v:
            if 0 <= vt - jt < 2.2:
                caption, cap_a = S.JET_TEXT.format(name=racers[i][0]), min(1, (vt - jt) / 0.15, (2.2 - (vt - jt)) / 0.3)
        big, big_a, title, title_a = None, 1.0, None, 1.0
        if ph == "count":
            u = (vt - S.T_PICK) / S.T_COUNT; k = min(int(u * 4), 3)
            big = ["3", "2", "1", "GO!"][k]; big_a = min(1.0, (1 - (u * 4 - k)) * 3)
        if ph == "race" and S.WIDE_AT <= rt < S.WIDE_AT + S.WIDE_LEN and S.WIDE_TEXT:
            title = S.WIDE_TEXT; title_a = min(1, (rt - S.WIDE_AT) / 0.3, (S.WIDE_AT + S.WIDE_LEN - rt) / 0.3)
        if ph == "race" and tf - 1.2 <= rt and gap < 0.6:
            title = "Photo finish..."
        if not S.CAPTIONS:
            caption = None; title = title if title == "Photo finish..." else None

        def draw(c):
            if ph != "pick":
                H.race(c, clock, min(s.max() / goal, 1), ranking, caption, cap_a, big, big_a, S.BIG_Y, title, title_a)
            if ph == "pick":
                H.picker(c, 1.0, min(1, vt / 0.5))
            if ph == "results":
                H.podium(c, R["finish"], min(1, (vt - res_start) / 0.4))
        return hud.draw(rgb, draw)

    if stills:
        d = os.path.join(S.BUILD, "stills"); os.makedirs(d, exist_ok=True)
        from PIL import Image
        for st in stills:
            idx = min(int(st * S.FPS), len(frames) - 1)
            Image.fromarray(frame_at(idx)).save(os.path.join(d, f"still_{st:05.1f}.png"))
            print("still", st, frames[idx][0], flush=True)
        return

    nf = len(frames) if max_frames is None else min(max_frames, len(frames))
    dur = nf / S.FPS
    wav = os.path.join(S.BUILD, "audio.wav")
    count0 = S.T_PICK
    race0 = next(vt for ph, rt, vt in frames if ph == "race")
    fin_v = next(vt for ph, rt, vt in frames if ph == "race" and rt >= tf)
    res_v = next((vt for ph, rt, vt in frames if ph == "results"), dur)
    audio.build(dict(beeps=[count0 + S.T_COUNT * k / 4 for k in range(3)], go=count0 + S.T_COUNT * 0.75,
                     race=(race0 - 0.6, res_v), jets=[jt for jt, _ in jet_v], finish=fin_v,
                     heart=(fin_v - 1.2 / S.FINISH_SLOWMO, fin_v), podium=res_v), dur + 0.05, wav)
    out = os.path.join(S.BUILD, S.OUT_NAME)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}",
                           "-r", str(S.FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    thumb_idx = next(i for i, (ph, rt, vt) in enumerate(frames) if ph == "race" and rt >= S.THUMB_AT)
    for idx in range(nf):
        ff.stdin.write(frame_at(idx).tobytes())
        if idx == thumb_idx:                       # no text on the thumbnail (Marble Pop rule)
            from PIL import Image
            Image.fromarray(frame_at(idx, overlay=False)).save(os.path.join(S.BUILD, "thumbnail.png"))
        if idx % 150 == 0:
            el = time.time() - t_start
            print(f"frame {idx}/{nf}  {el:.0f} s", flush=True)
    ff.stdin.close(); ff.wait()
    print(f"-> {out}  ({time.time() - t_start:.0f} s)")


if __name__ == "__main__":
    main()
