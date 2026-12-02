"""One command for a "Which face wins the <planet> marble race?" Short.

  python3 make_video.py                     race (sim.py), render, sound, mux -> build/face_marble_race.mp4
  python3 make_video.py --still 1,6,30,52   only stills at those timeline seconds -> build/stills/
  RES=540x960 python3 make_video.py         half-size draft
  python3 make_video.py --workers 4         parallel render parts (default: CPU count)

Timeline: intro card (INTRO_S) -> 3-2-1 on the grid (COUNT_S) -> the race until AFTER_S past the winner ->
podium (PODIUM_S). Settings live in settings.py; faces come from faces/ (or built-in cartoon faces).
"""
import argparse
import os
import subprocess
import sys
import time
from multiprocessing import Pool

import numpy as np
import skia

import settings as C
import camera
import faces as faces_mod
import hud
import scene
from track import Track

G = {}


def setup():
    if G:
        return G
    G["track"] = Track()
    path = os.path.join(C.BUILD, "race.npz")
    if not os.path.exists(path):
        raise SystemExit("no build/race.npz: run  python3 sim.py")
    G["race"] = dict(np.load(path))
    G["faces"] = faces_mod.load()
    if len(G["faces"]) != G["race"]["s"].shape[1]:
        raise SystemExit("faces and race disagree on the number of racers: run  python3 sim.py  again")
    hud.register_faces(G["faces"])
    G["names"] = [n for n, _ in G["faces"]]
    G["cams"] = camera.plan(G["track"], G["race"])
    G.update(timeline(G["race"]))
    G["jet_env"] = jet_envelope(G["race"]["jet"])
    G["slots"] = rank_slots(G["race"])
    G["events"] = jet_events(G["race"]["jet"])
    return G


def timeline(race):
    fps = C.FPS
    n_intro = int(round(C.INTRO_S * fps))
    n_count = int(round(C.COUNT_S * fps))
    t_win = float(np.min(race["finish"]))
    n_race = min(len(race["s"]), int(round((t_win + C.AFTER_S) * fps)))
    n_pod = int(round(C.PODIUM_S * fps))
    return dict(n_intro=n_intro, n_count=n_count, n_race=n_race, n_pod=n_pod, t_win=t_win,
                n_total=n_intro + n_count + n_race + n_pod)


def jet_envelope(jet):
    """0..1 glow strength per frame and marble: quick rise, slower fade."""
    env = np.zeros_like(jet, dtype=float)
    up, down = 1 / (0.25 * C.FPS), 1 / (0.6 * C.FPS)
    for k in range(1, len(jet)):
        env[k] = np.where(jet[k] > 0, np.minimum(env[k - 1] + up, 1), np.maximum(env[k - 1] - down, 0))
    return env


def jet_events(jet):
    ev = []
    for k in range(1, len(jet)):
        for i in np.where((jet[k] > 0) & (jet[k - 1] <= 0))[0]:
            ev.append((k, int(i)))
    return ev


def rank_slots(race):
    """Smoothed slot position (0 = top) per frame and marble; finished marbles keep their finishing place."""
    s, fin = race["s"], race["finish"]
    n, m = s.shape
    slots = np.zeros((n, m))
    cur = None
    for k in range(n):
        t = k / C.FPS
        key = np.where(fin <= t, 1e6 - fin, s[k])           # finished first, in finishing order
        target = np.empty(m)
        target[np.argsort(-key, kind="stable")] = np.arange(m)
        cur = target.copy() if cur is None else cur + (target - cur) * 0.22
        slots[k] = cur
    return slots


def race_frame(k):
    """The 3D picture of race frame k (RGB)."""
    g = G
    r = g["race"]
    pos, tgt, up, s_cam, name = g["cams"][k]
    cam = scene.Camera(pos, tgt, up)
    teams = faces_mod.team_ids()          # MARBLE_POP: patterned team marbles instead of wrapped faces
    marbles = [(r["s"][k, i], r["y"][k, i], r["rot"][k, i], ("team", teams[i]) if teams else g["faces"][i][1])
               for i in range(r["s"].shape[1])]
    glows = [(r["s"][k, i], g["jet_env"][k, i] * 0.8) for i in range(r["s"].shape[1]) if g["jet_env"][k, i] > 0.01]
    return scene.render(cam, g["track"], marbles, glows, s_cam=s_cam)


def ticker_line(k):
    last = [e for e in G["events"] if e[0] <= k and k - e[0] < 3.2 * C.FPS]
    if not last:
        return None, 0.0
    k0, i = last[-1]
    age = (k - k0) / C.FPS
    a = min(1.0, age / 0.2) * min(1.0, (3.2 - age) / 0.3)
    return C.BOOST_LINE.format(name=G["names"][i]), a


def overlay_race(arr, k, count_t=None, hud_a=1.0):
    if C.NO_WORDS:                        # no clock, ticker or running order: the race tells itself
        return
    surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType)
    c = surf.getCanvas()
    r = G["race"]
    t = k / C.FPS
    t_win = G["t_win"]
    if count_t is not None:                                  # 3-2-1 on the grid
        n = 3 - int(count_t / (C.COUNT_S / 3))
        n = max(n, 1)
        frac = (count_t % (C.COUNT_S / 3)) / (C.COUNT_S / 3)
        if C.MID_TEXT:
            hud.timer_pill(c, "0.00", 0.0, hud_a)
            hud.mid_text(c, str(n), 1.0 - frac * 0.6, size=170)
        else:
            hud.timer_pill(c, str(n), 0.0, hud_a, label_col=C.ACCENT2)
    else:
        clock = min(t, t_win)
        prog = min(1.0, (r["s"][k].max() - r["s"][0].max()) / (G["track"].finish - r["s"][0].max()))
        if not C.MID_TEXT and t < 0.8:
            hud.timer_pill(c, "GO", prog, hud_a, label_col=C.ACCENT)
        else:
            hud.timer_pill(c, f"{clock:.2f}", prog, hud_a)
        line, a = ticker_line(k)
        if t >= t_win:
            line, a = f"{G['names'][int(np.argmin(r['finish']))]} wins!", min(1.0, (t - t_win) / 0.25)
        hud.ticker(c, line, a * hud_a)
        if C.MID_TEXT and t < 0.9:
            hud.mid_text(c, "GO!", 1.0 - max(0.0, t - 0.6) / 0.3)
        if C.MID_TEXT and t >= t_win - 1.0:
            hud.mid_text(c, "Photo finish...", min(1.0, (t - t_win + 1.0) / 0.3), size=64, y=C.H * 0.22,
                         glow=None)
    slots = G["slots"][min(k, len(G["slots"]) - 1)]
    hud.rank_column(c, [(i, slots[i]) for i in range(len(slots))], hud_a)


def frame(g_idx):
    """Timeline frame g_idx -> RGB uint8 (H, W, 3)."""
    setup()
    n_i, n_c, n_r = G["n_intro"], G["n_count"], G["n_race"]
    arr = np.zeros((C.H, C.W, 4), np.uint8)
    arr[:, :, 3] = 255          # opaque: skia's blurs and layers need valid premultiplied pixels underneath
    if g_idx < n_i:
        t = g_idx / C.FPS
        surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType)
        hud.intro_card(surf.getCanvas(), t, G["names"])
        fade_out = (n_i - g_idx) / (C.FADE_S * C.FPS)
        if fade_out < 1:                                      # cross-fade into the grid shot
            under = race_frame(0)
            k = float(np.clip(fade_out, 0, 1))
            arr[:, :, :3] = (arr[:, :, :3] * k + under * (1 - k)).astype(np.uint8)
        return arr[:, :, :3].copy()
    g = g_idx - n_i
    if g < n_c:
        arr[:, :, :3] = race_frame(0)
        overlay_race(arr, 0, count_t=g / C.FPS)
        return arr[:, :, :3].copy()
    g -= n_c
    if g < n_r:
        arr[:, :, :3] = race_frame(g)
        overlay_race(arr, g)
        return arr[:, :, :3].copy()
    g -= n_r
    t = g / C.FPS
    bg = race_frame(n_r - 1)
    surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType)
    hud.podium_card(surf.getCanvas(), t, G["names"], G["race"]["finish"], bg)
    k = float(np.clip(t / C.FADE_S, 0, 1))
    if k < 1:
        last = bg.copy()
        tmp = np.dstack([last, np.full(last.shape[:2], 255, np.uint8)])
        overlay_race(tmp, n_r - 1)
        arr[:, :, :3] = (tmp[:, :, :3] * (1 - k) + arr[:, :, :3] * k).astype(np.uint8)
    return arr[:, :, :3].copy()


def render_part(args):
    a, b, path = args
    if os.path.exists(path) and os.path.exists(path + ".done"):
        return path
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{C.W}x{C.H}",
           "-r", str(C.FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
           path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(frame(i).tobytes())
    p.stdin.close()
    p.wait()
    open(path + ".done", "w").close()
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", default="")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--no-sim", action="store_true", help="reuse build/race.npz")
    a = ap.parse_args()
    os.makedirs(C.BUILD, exist_ok=True)
    if not a.no_sim and not a.still:
        subprocess.run([sys.executable, os.path.join(C.HERE, "sim.py")], check=True)
    setup()
    if a.still:
        from PIL import Image
        out = os.path.join(C.BUILD, "stills")
        os.makedirs(out, exist_ok=True)
        for ts in a.still.split(","):
            gi = min(int(round(float(ts) * C.FPS)), G["n_total"] - 1)
            t0 = time.time()
            Image.fromarray(frame(gi)).save(os.path.join(out, f"still_{float(ts):06.2f}.png"))
            print(f"{ts}s -> frame {gi} ({time.time() - t0:.2f} s)")
        return
    n = G["n_total"]
    print(f"{n} frames ({n / C.FPS:.1f} s), winner {G['names'][int(np.argmin(G['race']['finish']))]} "
          f"at {G['t_win']:.2f} s; rendering with {a.workers} workers")
    parts_dir = os.path.join(C.BUILD, f"parts_{C.W}x{C.H}")
    os.makedirs(parts_dir, exist_ok=True)
    for f in os.listdir(parts_dir):          # parts from an older race are stale
        os.remove(os.path.join(parts_dir, f))
    chunk = 4 * C.FPS
    jobs = [(i, min(i + chunk, n), os.path.join(parts_dir, f"p{i:05d}.mp4")) for i in range(0, n, chunk)]
    t0 = time.time()
    with Pool(a.workers) as pool:
        for k, _ in enumerate(pool.imap_unordered(render_part, jobs)):
            print(f"  part {k + 1}/{len(jobs)}  {time.time() - t0:.0f} s", flush=True)
    lst = os.path.join(parts_dir, "list.txt")
    with open(lst, "w") as f:
        for _, _, p in jobs:
            f.write(f"file '{p}'\n")
    silent = os.path.join(C.BUILD, "video_silent.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent],
                   check=True)
    import audio
    wav = audio.build(G)
    final = os.path.join(C.BUILD, "face_marble_race.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
    if C.LOUDNESS:
        master(final, C.LOUDNESS)
    print(f"done in {time.time() - t0:.0f} s -> {final}")


def master(path, lufs, tp=-1.5, lra=11):
    """Two-pass ffmpeg loudnorm in linear mode (a plain gain), so the whole Short measures `lufs` integrated."""
    import json
    flt = f"loudnorm=I={lufs:g}:TP={tp:g}:LRA={lra:g}"
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", flt + ":print_format=json",
                          "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    m = json.loads(err[err.rindex("{"):err.rindex("}") + 1])
    flt += (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
            f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    tmp = path[:-4] + ".master.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-c:v", "copy", "-af", flt, "-ar", "48000",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, path)
    print(f"mastered: {m['input_i']} -> {lufs:g} LUFS")


if __name__ == "__main__":
    sys.exit(main())
