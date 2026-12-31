"""Shared by the three videos: canvas, the mesh renderer from ../marble-christmas-special, little helpers and the finishing step."""
import math
import os
import subprocess
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.setdefault("XMAS_BUILD", os.path.join(HERE, "build"))
XM = os.path.join(HERE, "..", "marble-christmas-special")
sys.path[:0] = [os.path.join(XM, "scenes")]
import xlib  # noqa: E402
import cr  # noqa: E402
from xlib import Mesh, norm, rotx, roty, rotz, frame_from  # noqa: E402,F401

FPS = 30
W, H = (int(v) for v in os.environ.get("RES", "1080x1920").split("x"))
AA = int(os.environ.get("AA", 4))

_cam = xlib.Job.camera


def _camera(self, pos, look, fov=45, up=None, exposure=None):
    _cam(self, pos, look, fov, cr.st.get("up", (0, 0, 1)) if up is None else up, exposure)


xlib.Job.camera = _camera                                   # lets a scene roll the camera with cr.st["up"]


def lin(c):
    return np.array(xlib.lin(c), float)


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def points(frames, F):
    """Glow dots: frames is a list per frame of rows x, y, z, radius, r, g, b, type (0 soft glow, 2 twinkle, 4 solid dot)."""
    off = np.zeros(F + 1, np.int32)
    rows = []
    for f in range(F):
        rows += frames[f]
        off[f + 1] = len(rows)
    cr.st["poff.i32"] = off
    cr.st["pdat.f32"] = np.array(rows, np.float32).reshape(-1, 8)


def strip(m, A, B, z0, z1, mat, **k):
    """Extrudes the band between two outlines A and B (same number of points) from z0 to z1; good for moons and letters."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    n = len(A)
    for z, s in ((z1, 1), (z0, -1)):
        P = np.concatenate([np.c_[A, np.full(n, z)], np.c_[B, np.full(n, z)]])
        T = [t for i in range(n - 1) for t in (((i, i + 1, n + i + 1), (i, n + i + 1, n + i)) if s > 0 else ((i, n + i + 1, i + 1), (i, n + i, n + i + 1)))]
        T = np.array(T)
        a, b, c = P[T[0]]
        if np.cross(b - a, c - a)[2] * s < 0:
            T = T[:, ::-1]
        m.add(P, np.tile([0, 0, float(s)], (len(P), 1)), T, mat, **k)
    for O, s in ((A, 1), (B, -1)):
        for i in range(n - 1):
            q = [np.append(O[i], z0), np.append(O[i + 1], z0), np.append(O[i + 1], z1), np.append(O[i], z1)]
            m.add(q, None, [(0, 1, 2), (0, 2, 3)] if s > 0 else [(0, 2, 1), (0, 3, 2)], mat, **k)


def loud_gain(wav, target=-13.0, ceiling=-1.0):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "ebur128=peak=sample", "-f", "null", "-"], capture_output=True, text=True).stderr
    t = r[r.rfind("Summary:"):]
    return min(target - float(t.split("I:")[1].split("LUFS")[0]), ceiling - float(t.split("Peak:")[1].split("dBFS")[0]))


def run(name, out, wav):
    """python3 scene.py pv 0,90,180 | audio | render"""
    mode = sys.argv[1] if len(sys.argv) > 1 else "render"
    if mode == "pv":
        cr.st["job"] = cr.job(name)
        cr.st["job"].stills([int(v) for v in sys.argv[2].split(",")], os.path.join(BUILD, f"tmp/{name}.png"), W, H, AA, 4)
        print(os.path.join(BUILD, f"tmp/{name}.png"))
        return
    path = os.path.join(BUILD, f"{name}.wav")
    wav(path)
    if mode == "audio":
        print(path)
        return
    silent = os.path.join(BUILD, f"{name}_silent.mp4")
    if "--sound" not in sys.argv:                           # `render --sound` keeps the finished picture and only redoes the music
        j = cr.job(name)
        d = os.path.join(j.path, f"ch_{W}_1")
        if os.path.isdir(d) and not os.environ.get("RESUME"):   # frames are only reused while a render is being resumed
            subprocess.run(["rm", "-r", d])
        j.video(silent, W, H, AA, crf=16)
    dst = os.path.join(BUILD, out + ("" if W == 1080 else f"_{W}x{H}") + ".mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", path, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", f"volume={loud_gain(path):.2f}dB", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", dst], check=True)
    print(dst)
