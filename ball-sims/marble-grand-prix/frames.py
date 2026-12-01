"""Builds the marble list for a sim time and renders composited frames for a camera (+ virtual camera crop)."""
import math
import numpy as np
import cv2
import scene
import gpcomp as C
import marbles as MB
import envtab
import track as T

class World:
    def __init__(self, path="build/race.npz"):
        z = np.load(path)
        self.pos, self.vis, self.quat = z["pos"], z["vis"], z["quat"]
        self.s, self.d, self.st, self.lift = z["s"], z["d"], z["st"], z["lift"]
        self.u = z["u"]
        self.nf = len(self.pos)
        self.env = envtab.Env()

    def marbles(self, t, shutter=1 / 30, rate=1.0, frozen_grid=False):
        f = t * 150.0
        i0 = int(np.clip(math.floor(f), 0, self.nf - 2))
        w = float(np.clip(f - i0, 0, 1))
        act = []
        for m in range(self.pos.shape[1]):
            if not (self.vis[i0, m] and self.vis[i0 + 1, m]):
                if not self.vis[min(self.nf - 1, int(round(f))), m]:
                    continue
            c = self.pos[i0, m] * (1 - w) + self.pos[i0 + 1, m] * w
            if np.linalg.norm(self.pos[i0 + 1, m] - self.pos[i0, m]) > 5:   # teleport (tube exit): no blend
                c = self.pos[int(round(f)), m]
            st = int(self.st[i0, m])
            if st == 3:
                e = self.env.at_tube(float(self.lift[i0, m]))
            else:
                e = self.env.at_track(float(self.s[i0, m]), float(self.d[i0, m]))
            env = envtab.Env.unpack(e)
            # spin blur: sub-rotations across the shutter (in sim time)
            span = shutter * rate * 150.0
            rspeed = abs(float(self.u[i0, m])) * shutter * rate     # radians per frame (R = 1)
            nsub = 1 if rspeed < 0.35 else 3
            rots = []
            for k in range(nsub):
                fk = int(np.clip(round(f + (k - (nsub - 1) / 2) * span / max(nsub - 1, 1)), 0, self.nf - 1)) if nsub > 1 else int(round(f))
                rots.append(MB.qmat(self.quat[min(fk, self.nf - 1), m]))
            act.append(dict(m=m, c=c.astype(np.float64), env=env, rots=rots))
        return act

def crop_out(canvas, cx, cy, z, out_w=1920, out_h=1080):
    GW, GH = canvas.shape[1], canvas.shape[0]
    w, h = GW / z, GH / z
    x0, y0 = cx - w / 2, cy - h / 2
    M = np.array([[out_w / w, 0, -x0 * out_w / w], [0, out_h / h, -y0 * out_h / h]], np.float32)
    interp = cv2.INTER_AREA if z < 1.45 else cv2.INTER_LINEAR
    if z < 1.45:
        # area resample of the exact crop
        xa, ya = int(math.floor(x0)), int(math.floor(y0))
        xb, yb = int(math.ceil(x0 + w)), int(math.ceil(y0 + h))
        sub = canvas[max(0, ya):min(GH, yb), max(0, xa):min(GW, xb)]
        return cv2.resize(sub, (out_w, out_h), interpolation=cv2.INTER_AREA)
    return cv2.warpAffine(canvas, M, (out_w, out_h), flags=cv2.INTER_CUBIC if z > 1.52 else cv2.INTER_LINEAR,
                          borderMode=cv2.BORDER_REPLICATE)

def make_comp(cam, tag="", glows=()):
    C.configure(scene.module_for(cam))
    return C.Compositor(f"build/g/{cam}{tag}", glows)
