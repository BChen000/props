#!/usr/bin/env python3
"""Behind the scenes of the Marble Jukebox, with no words: the machine draws itself as a glowing wireframe part by
part, turns into a clay model, takes on its colours, then the coin drops and it plays.

  python3 make_video.py && python3 bts.py   -> build/bts/Marble_Jukebox_Behind_the_Scenes.mp4 + thumbnail.png/.jpg
It needs the finished Short (build/<W>x<H>/Marble_Jukebox_Minuet.mp4, or BUILD_DIR as for make_video.py): its first
frame is the coloured machine, and its first RUN_S seconds end the clip. Marble Pop dropped behind-the-scenes Shorts
after this one (1.3K views, Dec 2026); it's kept for its pieces (wireframe build-up, clay pass, part marks).
"""
import os
import struct
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as S
import tracers
import bells as B
import skia
from PIL import Image

# ===================================================================== SETTINGS (shipped values)
OUT = os.environ.get("BTS_DIR", os.path.join(HERE, "build", "bts"))
VIDEO = os.path.join(os.environ.get("BUILD_DIR", os.path.join(HERE, "build", f"{S.W}x{S.H}")), "Marble_Jukebox_Minuet.mp4")
FPS = 30
STAGES = ["plinth", "pillars", "neon", "rays", "hub", "bars", "lift", "jar"]
T_BUILD0, T_STAGE, T_DRAW = 0.15, 0.86, 0.62
T_HOLD = T_BUILD0 + T_STAGE * (len(STAGES) - 1) + T_DRAW + 0.55
T_CLAY = T_HOLD + 1.5
T_COLOR = T_CLAY + 1.7
RUN_S = 9.0                     # seconds of the finished Short after the build-up
END_S, FADE_S = 19.4, 0.35      # the clip ends here, with the sound faded over the last FADE_S (it ended mid-note)
LOUDNESS = -13.0                # LUFS, by a plain gain on the whole mix (the loudnorm in the mux lands near -14.5)
WIRE = (214, 240, 255)
# ================================================================= END SETTINGS


def trace(mesh, name, ns, na):
    path = os.path.join(OUT, name + "_mesh.bin")
    mesh.write(path)
    scn = os.path.join(OUT, name + "_scene.txt")
    S.write_scene(scn, os.path.basename(path), S.W, S.H, ns, na)
    b = tracers.build("meshtrace", OUT)
    pre = os.path.join(OUT, name)
    tracers.render_static(b, scn, pre, pre + ".log", deps=[path])
    rd = lambda k, c=3: np.fromfile(f"{pre}_{k}.f32", np.float32).reshape(S.H, S.W, c) if c > 1 else \
        np.fromfile(f"{pre}_{k}.f32", np.float32).reshape(S.H, S.W)
    L = rd("D") + rd("A") + rd("O")
    if os.path.exists(pre + "_GA.f32"):
        L = L * (1 - rd("GA", 1)[..., None]) + rd("GC")
    sy, sx = np.mgrid[0:S.H, 0:S.W]
    vig = S.vignette((sx + 0.5) / S.W, (sy + 0.5) / S.H)[..., None]
    return (S.tonemap(L * vig) * 255 + 0.5).astype(np.uint8)


def clay_mesh(full):
    M = S.Mesh()
    for mt in full.mats:
        alb, gloss, rough, oid, glass = mt[:3], mt[3], mt[4], mt[5], mt[6]
        if glass > 0.5:
            M.mats.append(mt)
        else:
            M.mats.append((0.62, 0.60, 0.58, 0.35, 0.5, oid, 0.0))
    M.tris = full.tris
    return M


def empty_mesh():
    M = S.Mesh()
    m = M.mat((0.5, 0.5, 0.5), 0.1, 0.5, 40)
    M.tri((-900, -50, -900), (-899, -50, -900), (-900, -50, -899), (0, 1, 0), (0, 1, 0), (0, 1, 0), m)
    return M


def feature_edges(tris, deg=12.0):
    """Edges whose two faces bend more than deg, plus open edges: [(p0, p1, y_mid)] in world space."""
    T = np.asarray(tris, np.float64)
    P = T[:, :9].reshape(-1, 3, 3)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-9
    n[ok] /= ln[ok, None]
    key = lambda p: tuple(np.round(p, 3))
    faces = {}
    for i in range(len(P)):
        if not ok[i]:
            continue
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ka, kb = key(P[i, a]), key(P[i, b])
            k = (ka, kb) if ka <= kb else (kb, ka)
            faces.setdefault(k, []).append(i)
    cosd = np.cos(np.radians(deg))
    out = []
    for (ka, kb), fs in faces.items():
        if len(fs) == 1 or (len(fs) >= 2 and np.dot(n[fs[0]], n[fs[1]]) < cosd):
            out.append((np.array(ka), np.array(kb)))
    return out


def project_edges(edges):
    res = []
    for a, b in edges:
        xa, ya, za = S.project(a)
        xb, yb, zb = S.project(b)
        if za > 1 and zb > 1:
            res.append((xa, ya, xb, yb, (a[1] + b[1]) / 2))
    arr = np.array(res, np.float32)
    return arr[np.argsort(arr[:, 4])] if len(arr) else arr


def wire_layer(stage_edges, t, glow=1.0, fade=1.0):
    arr = np.zeros((S.H, S.W, 4), np.uint8)
    surf = skia.Surface(arr, colorType=skia.kRGBA_8888_ColorType)
    c = surf.getCanvas()
    core = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.3,
                      Color=skia.Color(*WIRE, int(230 * fade)))
    halo = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3.2,
                      Color=skia.Color(120, 200, 255, int(110 * fade * glow)),
                      ImageFilter=skia.ImageFilters.Blur(4.0, 4.0))
    for si, E in enumerate(stage_edges):
        t0 = T_BUILD0 + si * T_STAGE
        if t < t0 or not len(E):
            continue
        u = min(1.0, (t - t0) / T_DRAW)
        u = 1 - (1 - u) ** 2
        k = int(round(u * len(E)))
        path = skia.Path()
        for x0, y0, x1, y1, _ in E[:k]:
            path.moveTo(float(x0), float(y0))
            path.lineTo(float(x1), float(y1))
        c.drawPath(path, halo)
        c.drawPath(path, core)
    return arr


def over(base, layer):
    a = layer[..., 3:4].astype(np.float32) / 255
    return (base.astype(np.float32) * (1 - a) + layer[..., :3].astype(np.float32) * a).astype(np.uint8)


def main():
    os.makedirs(OUT, exist_ok=True)
    full = S.build_mesh()
    marks = dict(full.marks)
    order = [m[0] for m in full.marks]
    stage_edges = []
    for name in STAGES:
        i = order.index(name)
        a, b = full.marks[i][1], full.marks[i + 1][1]
        stage_edges.append(project_edges(feature_edges(full.tris[a:b])))
        print(name, len(stage_edges[-1]), "edges", flush=True)
    print("tracing the empty studio and the clay model...", flush=True)
    empty = trace(empty_mesh(), "empty", 9, 16)
    clay = trace(clay_mesh(full), "clay", 25, 36)
    final = os.path.join(OUT, "final0.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", VIDEO, "-frames:v", "1", final], check=True)
    colour = np.asarray(Image.open(final).convert("RGB"))
    Image.fromarray(clay).save(os.path.join(OUT, "clay.png"))

    n1 = int(round(T_COLOR * FPS))
    part1 = os.path.join(OUT, "part1.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                           "-pix_fmt", "yuv420p", part1], stdin=subprocess.PIPE)
    full_wire = None
    for f in range(n1):
        t = f / FPS
        if t < T_HOLD:
            img = over(empty, wire_layer(stage_edges, t))
        elif t < T_CLAY:
            if full_wire is None:
                full_wire = wire_layer(stage_edges, 1e9)
            u = (t - T_HOLD) / (T_CLAY - T_HOLD)
            u = u * u * (3 - 2 * u)
            base = (empty.astype(np.float32) * (1 - u) + clay.astype(np.float32) * u).astype(np.uint8)
            fw = full_wire.copy()
            fw[..., 3] = (fw[..., 3].astype(np.float32) * (1 - 0.8 * u)).astype(np.uint8)
            img = over(base, fw)
        else:
            u = (t - T_CLAY) / (T_COLOR - T_CLAY)
            u = u * u * (3 - 2 * u)
            fw = full_wire.copy()
            fw[..., 3] = (fw[..., 3].astype(np.float32) * 0.2 * (1 - u)).astype(np.uint8)
            img = over((clay.astype(np.float32) * (1 - u) + colour.astype(np.float32) * u).astype(np.uint8), fw)
        ff.stdin.write(np.ascontiguousarray(img).tobytes())
        if f == int(T_HOLD * FPS) - 1:
            Image.fromarray(img).save(os.path.join(OUT, "thumbnail.png"))
    ff.stdin.close()
    ff.wait()

    # sound: a rising bell for each part, a sparkle as the colours come in, then the jukebox itself
    B.reset_rng()
    sr = B.SR
    buf = np.zeros((2, int((T_COLOR + 1.5) * sr)))
    notes = [60, 64, 67, 72, 76, 79, 84, 88]
    for si, p in enumerate(notes):
        B.add(buf, B.bell(B.mtof(p), kind="inner"), T_BUILD0 + si * T_STAGE, 0.20, -0.5 + si / 7)
    for j, p in enumerate([72, 76, 79, 84]):
        B.add(buf, B.bell(B.mtof(p), kind="inner"), T_HOLD + 0.1 + 0.02 * j, 0.10, 0.0)
    for j, p in enumerate([84, 88, 91, 96, 100, 103]):
        B.add(buf, B.bell(B.mtof(p), kind="spark"), T_CLAY + 0.15 + 0.08 * j, 0.06, -0.5 + j * 0.2)
    wav1 = os.path.join(OUT, "part1.wav")
    B.write_wav(wav1, B.master(buf, T_COLOR))
    wav2 = os.path.join(OUT, "run.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", VIDEO, "-t", str(RUN_S), "-vn", "-ac", "2", "-ar", str(sr),
                    wav2], check=True)
    raw = os.path.join(OUT, "bts_raw.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", part1, "-i", wav1, "-t", str(RUN_S), "-i", VIDEO,
                    "-i", wav2, "-filter_complex",
                    "[0:v][2:v]concat=n=2:v=1:a=0[v];"
                    f"[1:a]atrim=0:{T_COLOR:.4f},asetpts=PTS-STARTPTS[a1];[3:a]asetpts=PTS-STARTPTS[a2];"
                    "[a1][a2]concat=n=2:v=0:a=1,loudnorm=I=-13:TP=-1.5:LRA=11[a]",
                    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", raw], check=True)
    # level it with a plain gain, then end at END_S with a short fade on the sound (the picture is stream-copied)
    import pipeline as P
    integ, _ = P.loudness(raw)
    norm = os.path.join(OUT, "bts_norm.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-c:v", "copy", "-af", f"volume={LOUDNESS - integ:.2f}dB",
                    "-c:a", "aac", "-b:a", "192k", norm], check=True)
    out = os.path.join(OUT, "Marble_Jukebox_Behind_the_Scenes.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", norm, "-t", f"{END_S:g}", "-c:v", "copy", "-af",
                    f"afade=t=out:st={END_S - FADE_S:g}:d={FADE_S:g}", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    Image.open(os.path.join(OUT, "thumbnail.png")).convert("RGB").save(os.path.join(OUT, "thumbnail.jpg"), quality=92)
    print(f"music {integ:.1f} LUFS -> {LOUDNESS:g} LUFS; -> {out}")


if __name__ == "__main__":
    main()
