"""Marble lighting table: the tracer's env mode at a grid of track positions (s x d) and up the Pop Tube.
Lookup is bilinear in (s, d); tube marbles use the tube column. Values: key visibility, 6x3 ambient cube, gap below,
shadow reach (21 floats)."""
import os
import subprocess

import numpy as np

import track as T

DS_ENV = 0.5
D_VALS = np.array([-2.6, -1.3, 0.0, 1.3, 2.6])
TUBE_Y = np.arange(0.0, T.LIFT_TOP - T.LIFT_BOT + 2.01, 1.0)
PATH = "build/envtab.npz"


def build(scene_txt, binary="./gptrace"):
    ss = np.arange(0.0, T.LENGTH + 1e-6, DS_ENV)
    S, Dd = np.meshgrid(ss, D_VALS, indexing="ij")
    pts = T.point(S.ravel(), Dd.ravel(), np.full(S.size, T.R)).reshape(-1, 3)
    tube = np.stack([np.full(len(TUBE_Y), T.LIFT_XZ[0]), T.LIFT_BOT + T.R + TUBE_Y,
                     np.full(len(TUBE_Y), T.LIFT_XZ[1])], 1)
    allp = np.concatenate([pts, tube]).astype(np.float32)
    allp.tofile("build/env_pts.f32")
    subprocess.run([os.path.abspath(binary), os.path.abspath(scene_txt), "env", os.path.abspath("build/env_pts.f32"),
                    os.path.abspath("build/env_out.f32")], check=True,
                   cwd=os.path.dirname(os.path.abspath(scene_txt)))
    out = np.fromfile("build/env_out.f32", np.float32).reshape(len(allp), 21)
    track_tab = out[:len(pts)].reshape(len(ss), len(D_VALS), 21)
    tube_tab = out[len(pts):]
    np.savez_compressed(PATH, track=track_tab, tube=tube_tab, ss=ss)
    return track_tab, tube_tab


class Env:
    def __init__(self, path=PATH):
        z = np.load(path)
        self.track = z["track"].astype(np.float64)
        self.tube = z["tube"].astype(np.float64)
        self.ns = self.track.shape[0]

    def at_track(self, s, d):
        fs = np.clip(s / DS_ENV, 0, self.ns - 1.0001)
        i = int(fs)
        ws = fs - i
        fd = np.clip(np.interp(d, D_VALS, np.arange(len(D_VALS))), 0, len(D_VALS) - 1.0001)
        j = int(fd)
        wd = fd - j
        t = self.track
        e = ((t[i, j] * (1 - wd) + t[i, j + 1] * wd) * (1 - ws) + (t[i + 1, j] * (1 - wd) + t[i + 1, j + 1] * wd) * ws)
        return e

    def at_tube(self, h):
        fh = np.clip(h, 0, len(self.tube) - 1.0001)
        i = int(fh)
        w = fh - i
        return self.tube[i] * (1 - w) + self.tube[i + 1] * w

    @staticmethod
    def unpack(e):
        return float(e[0]), e[1:19].reshape(6, 3), float(e[19]), float(e[20])


if __name__ == "__main__":
    import sys, time
    t = time.time()
    tt, tb = build(sys.argv[1] if len(sys.argv) > 1 else "build/g/summit_side.txt")
    print("env table", tt.shape, tb.shape, round(time.time() - t, 1), "s")
    print("vis range", tt[..., 0].min(), tt[..., 0].max())
