#!/usr/bin/env python3
"""One command for a "how many marbles fit in a glass?" Short: a row of glasses, and each one is filled by a pour of
smaller marbles than the last (8, then 60, 500, 2,500, 6,000 and 12,000), while the camera slides along the row to the
next empty glass. Real soft-sphere physics (sim.c) and a C ray tracer (render.c); no Blender, no GPU, no words.

  python3 make_video.py                 # everything -> build/out/Marble_Glass_Fill.mp4 + build/out/thumbnail.png
  python3 make_video.py sim             # only the pours (cached per glass)
  python3 make_video.py stills 3.0 20.5 # full-size stills at these video times -> build/stills/
  python3 make_video.py preview         # the whole video at a third of the size, no sound -> build/preview.mp4
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ===================================================================== SETTINGS (shipped values)
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build"))
W, H, FPS = 1080, 1920, 30
COUNTS = [8, 60, 500, 2500, 6000, 12000]             # marbles per glass, left to right
POUR_S = [1.6, 2.0, 2.6, 3.4, 4.0, 4.6]              # seconds each pour is spread over (it can run longer if crowded)
FILL_TOP = 2.55                                      # the marble radius is picked so a full glass reaches this high
PACKING = {8: 0.41, 60: 0.42, 500: 0.47, 2500: 0.55, 6000: 0.565}                        # how densely big marbles pack in a narrow glass (default 0.58)
RI, WALL, HG, BASE = 1.0, 0.06, 2.7, 0.16           # glass: inner radius, wall, height, solid base
SPACING = 2.75                                       # glass centres along x
SPAWN_Y = 6.0                                        # the pour starts above the top of the frame
GRAV = 50.0
SETTLE = 0.6                                         # s the sim runs on after the last marble is poured
LEAD, HOLD, PAN = 0.25, 0.4, 0.9                   # s before a pour, after it, and to slide to the next glass
END_HOLD = 0.8                                       # s on the empty glass at the end
CAM_DIST, CAM_UP, TARGET_Y, FOVY = 11.0, 3.4, 1.85, 34.0
STUDIO = (176, 150, 214)                             # lilac studio (the reference was blue)
COLOURS = [(232, 52, 60), (250, 140, 40), (250, 206, 50), (90, 200, 80), (40, 170, 120), (50, 190, 230),
           (60, 100, 235), (140, 80, 225), (235, 90, 190), (246, 246, 246)]
LIGHT = (-4.5, 14.0, -7.0, 1.6, 2.6, 2.5, 2.4, 0.55)  # key light offset from the camera's x (x, y, z), radius,
                                                     # colour (r, g, b), ambient strength
EXPOSURE = 1.05
SHUTTER = 0.5 / FPS
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
THUMB_T = None                                       # default: 70 % into the 12,000 pour
# ================================================================= END SETTINGS

RO = RI + WALL


def radius(n):
    phi = PACKING.get(n, 0.58)
    return (phi * math.pi * RI ** 2 * (FILL_TOP - BASE) / (n * 4.0 / 3.0 * math.pi)) ** (1 / 3)


def log(*a):
    print(*a, flush=True)


def build_c(name):
    exe = os.path.join(BUILD, name)
    src = os.path.join(HERE, name + ".c")
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", exe, src, "-lm"], check=True)
    return exe


def run_sims():
    exe = build_c("sim")
    sims = os.path.join(BUILD, "sims")
    os.makedirs(sims, exist_ok=True)
    jobs = []
    for g, n in enumerate(COUNTS):
        r = radius(n)
        stream = max(0.0, min(0.45, RI - r - 0.06)) * (1.0 if n > 40 else 0.35)
        key = f"g{g}_n{n}_r{r:.5f}_s{stream:.3f}_d{POUR_S[g]}_y{SPAWN_Y}_gr{GRAV}_st{SETTLE}"
        pos, ev = os.path.join(sims, key + ".bin"), os.path.join(sims, key + ".ev")
        if not os.path.exists(pos):
            jobs.append(([exe, str(n), f"{r:.6f}", str(RI), str(BASE), str(HG), str(SPAWN_Y), str(POUR_S[g]),
                          str(SETTLE), str(GRAV), str(FPS), str(g + 1), f"{stream:.4f}", pos + ".tmp", ev], pos))
    for args, pos in sorted(jobs, key=lambda j: -int(j[0][1])):
        log("sim:", os.path.basename(pos))
        subprocess.run(args, check=True, env=dict(os.environ, OMP_NUM_THREADS="2"))
        os.replace(pos + ".tmp", pos)
    out = []
    for g, n in enumerate(COUNTS):
        r = radius(n)
        stream = max(0.0, min(0.45, RI - r - 0.06)) * (1.0 if n > 40 else 0.35)
        key = f"g{g}_n{n}_r{r:.5f}_s{stream:.3f}_d{POUR_S[g]}_y{SPAWN_Y}_gr{GRAV}_st{SETTLE}"
        pos = os.path.join(sims, key + ".bin")
        nf = int(np.fromfile(pos, np.int32, 2)[1])
        out.append(dict(n=n, r=r, pos=pos, ev=os.path.join(sims, key + ".ev"), nf=nf))
    return out


def plan(sims):
    """Video timing: when each pour starts (video frame of sim frame 0) and the camera's x for every frame."""
    t = LEAD
    keys = [(0.0, 0.0)]
    starts = []
    for g, s in enumerate(sims):
        starts.append(t)
        t_full = t + s["nf"] / FPS
        keys.append((t_full + HOLD - 0.0001, g * SPACING) if g == 0 else (t_full + HOLD, g * SPACING))
        t = t_full + HOLD + PAN
        keys.append((t, (g + 1) * SPACING))
        t += LEAD
    t_end = t - LEAD + END_HOLD
    n_frames = int(round(t_end * FPS))
    xs = []
    for f in range(n_frames):
        tt = f / FPS
        x = 0.0
        for g in range(len(sims)):
            a = starts[g] + sims[g]["nf"] / FPS + HOLD
            if tt >= a:
                u = min(1.0, (tt - a) / PAN)
                u = u * u * (3 - 2 * u)
                x = (g + u) * SPACING
        xs.append(x)
    return starts, xs, n_frames


def write_scene(sims, starts, path):
    with open(path, "w") as f:
        f.write(f"size {W} {H} {FPS}\nfovy {FOVY}\nshutter {SHUTTER}\nexposure {EXPOSURE}\nwallz 9.0\n")
        f.write(f"glassdim {RI} {RO} {HG} {BASE}\n")
        f.write("studio {} {} {}\n".format(*STUDIO))
        f.write("light " + " ".join(str(v) for v in LIGHT) + "\n")
        for c in COLOURS:
            f.write("color {} {} {}\n".format(*c))
        for g, s in enumerate(sims):
            f.write(f"glass {g * SPACING} {int(round(starts[g] * FPS))} {s['pos']}\n")
        f.write(f"glass {len(sims) * SPACING} 999999 none\n")


def write_cams(xs, path):
    with open(path, "w") as f:
        for x in xs:
            f.write(f"{x:.5f} {CAM_UP:.4f} {-CAM_DIST:.4f} {x:.5f} {TARGET_Y:.4f} 0.0\n")


def prepare():
    os.makedirs(BUILD, exist_ok=True)
    sims = run_sims()
    starts, xs, n = plan(sims)
    scene, cams = os.path.join(BUILD, "scene.txt"), os.path.join(BUILD, "cams.txt")
    write_scene(sims, starts, scene)
    write_cams(xs, cams)
    with open(os.path.join(BUILD, "plan.json"), "w") as f:
        json.dump(dict(starts=starts, n_frames=n, sims=sims, fps=FPS), f, indent=1)
    return sims, starts, n, scene, cams


def render_part(exe, scene, cams, f0, f1, out, scale=1.0, crf=CRF):
    w, h = int(W * scale), int(H * scale)
    r = subprocess.Popen([exe, scene, cams, str(f0), str(f1), str(scale)], stdout=subprocess.PIPE,
                         env=dict(os.environ, OMP_NUM_THREADS="1"))
    enc = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
                          "-pix_fmt", "yuv420p", out], stdin=r.stdout)
    r.wait()
    return enc.returncode == 0 and r.returncode == 0


def render_all(scene, cams, n, scale=1.0, name="frames"):
    exe = build_c("render")
    seg = os.path.join(BUILD, "segments_" + name)
    os.makedirs(seg, exist_ok=True)
    chunk = 60
    todo = [(a, min(n, a + chunk)) for a in range(0, n, chunk)]
    parts = [os.path.join(seg, f"{a:05d}_{b:05d}.mp4") for a, b in todo]
    procs = []
    import threading
    lock = threading.Lock()
    queue = [(a, b, p) for (a, b), p in zip(todo, parts) if not os.path.exists(p)]

    def worker():
        while True:
            with lock:
                if not queue:
                    return
                a, b, p = queue.pop(0)
            ok = render_part(exe, scene, cams, a, b, p + ".tmp.mp4", scale)
            if ok:
                os.replace(p + ".tmp.mp4", p)
                log(f"frames {a}-{b} done")
    ths = [threading.Thread(target=worker) for _ in range(WORKERS)]
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    lst = os.path.join(seg, "list.txt")
    with open(lst, "w") as f:
        for p in parts:
            f.write(f"file '{p}'\n")
    return lst


def stills(times):
    sims, starts, n, scene, cams = prepare()
    exe = build_c("render")
    d = os.path.join(BUILD, "stills")
    os.makedirs(d, exist_ok=True)
    from PIL import Image
    for t in times:
        f = min(n - 1, int(round(float(t) * FPS)))
        raw = subprocess.run([exe, scene, cams, str(f), str(f + 1)], capture_output=True,
                             env=dict(os.environ, OMP_NUM_THREADS="2")).stdout
        img = Image.frombytes("RGB", (W, H), raw)
        p = os.path.join(d, f"still_{f:04d}.png")
        img.save(p)
        log(p)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "sim":
        prepare()
        return
    if cmd == "stills":
        stills(sys.argv[2:])
        return
    sims, starts, n, scene, cams = prepare()
    log(f"video: {n} frames ({n / FPS:.2f} s); pours start at " + ", ".join(f"{s:.2f}" for s in starts))
    if cmd == "preview":
        lst = render_all(scene, cams, n, 1 / 3, "preview")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        os.path.join(BUILD, "preview.mp4")], check=True)
        return
    lst = render_all(scene, cams, n)
    import audio
    wav = os.path.join(BUILD, "audio.wav")
    audio.build(sims, starts, n / FPS, wav)
    out = os.path.join(BUILD, "out")
    os.makedirs(out, exist_ok=True)
    mp4 = os.path.join(out, "Marble_Glass_Fill.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", mp4], check=True)
    log("video ->", mp4)
    t = THUMB_T if THUMB_T is not None else starts[-1] + 0.7 * POUR_S[-1]
    stills([t])
    f = min(n - 1, int(round(t * FPS)))
    os.replace(os.path.join(BUILD, "stills", f"still_{f:04d}.png"), os.path.join(out, "thumbnail.png"))
    log("thumbnail ->", os.path.join(out, "thumbnail.png"))


if __name__ == "__main__":
    main()
