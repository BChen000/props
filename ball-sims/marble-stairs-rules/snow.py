"""Snow for a rule episode: flakes that fall all through the video behind and in front of the set and the marbles, puffs
of powder where a marble lands, and a set that changes from one path-traced state to the next (a snow cap that is
knocked off a step).
"""
import math
import os
import subprocess

import numpy as np

import compositor as C
import look
import moving_set
import scene as S

# ===================================================================== SETTINGS
FLAKES = 330
NEAR_FLAKES = 16        # big soft ones close to the camera
FALL = (4.5, 8.0)       # units/s
FLAKE_R = (0.07, 0.17)
GRAVITY = 34.0          # the powder of a puff
WHITE = np.array([252.0, 253.0, 255.0], np.float32)
# ================================================================= END SETTINGS


class Snow:
    """overlay(comp, f, img): draws frame f's flakes and puffs onto an sRGB picture in place.
    puffs: [(t, (x, y, z), half x, half z, how many, speed)]."""

    def __init__(self, puffs, seed=5):
        g = np.random.default_rng(seed)
        self.cam, self.fwd, self.right, self.up = S.camera()
        self.foc = (S.H / 2) / math.tan(S.CAM_FOVY / 2)
        n = FLAKES
        # flakes live in a slab of the view: depth d from the camera, a screen column, and a height that wraps
        self.d = g.uniform(62, 150, n)
        self.u = g.uniform(-1.08, 1.08, n)
        self.v0 = g.uniform(0, 1, n)
        self.fall = g.uniform(*FALL, n)
        self.r = g.uniform(*FLAKE_R, n)
        self.sway = np.stack([g.uniform(0.2, 0.7, n), g.uniform(0.5, 1.4, n), g.uniform(0, 6.28, n)], 1)
        self.nd = g.uniform(22, 40, NEAR_FLAKES)
        self.nu = g.uniform(-1.1, 1.1, NEAR_FLAKES)
        self.nv = g.uniform(0, 1, NEAR_FLAKES)
        self.nr = g.uniform(0.10, 0.20, NEAR_FLAKES)
        self.p = []
        for (t, c, hx, hz, cnt, sp) in puffs:
            a = g.uniform(0, 2 * math.pi, cnt)
            s = sp * g.uniform(0.25, 1.0, cnt)
            q = np.stack([c[0] + g.uniform(-hx, hx, cnt), np.full(cnt, c[1] + 0.1), c[2] + g.uniform(-hz, hz, cnt)], 1)
            v = np.stack([s * np.cos(a) * 0.75 + 1.5, sp * g.uniform(0.35, 1.25, cnt), s * np.sin(a) * 0.9], 1)
            self.p.append((t, q, v, g.uniform(0.09, 0.27, cnt) * (0.75 if sp < 8 else 1.0), g.uniform(0.45, 0.95, cnt)))

    def _dots(self, comp, img, x, y, dist, rpx, alpha, marbles):
        for i in np.nonzero((x > -40) & (x < S.W + 40) & (y > -40) & (y < S.H + 40) & (alpha > 0.02))[0]:
            xi, yi, r = x[i], y[i], rpx[i]
            px, py = int(min(max(xi, 0), S.W - 1)), int(min(max(yi, 0), S.H - 1))
            if comp.Z[2 * py, 2 * px] < dist[i]:
                continue
            if any((xi - mx) ** 2 + (yi - my) ** 2 < mr * mr and md < dist[i] for mx, my, mr, md in marbles):
                continue
            soft = max(1.0, 0.35 * r)
            e = int(r + soft) + 2
            x0, x1, y0, y1 = max(0, px - e), min(S.W, px + e + 1), max(0, py - e), min(S.H, py + e + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            dx = np.arange(x0, x1) + 0.5 - xi
            dy = np.arange(y0, y1) + 0.5 - yi
            a = np.clip((r + 0.5 * soft - np.sqrt(dx[None] ** 2 + dy[:, None] ** 2)) / soft, 0, 1) * alpha[i]
            sub = img[y0:y1, x0:x1]
            sub += a[..., None].astype(np.float32) * (WHITE - sub)

    def overlay(self, comp, f, img):
        t = f / S.FPS
        out = img.astype(np.float32)
        marbles = []
        for m in range(comp.nm):
            if comp.vis[f, m]:
                x2, y2, z = C.proj(comp.pos[f, m])
                if z > 1:
                    marbles.append((x2 / 2, y2 / 2, comp.rad[m] * self.foc / z,
                                    float(np.linalg.norm(comp.pos[f, m] - C.CAM))))
        half_w = self.foc and (S.W / 2)
        span = S.H * 1.12
        y = ((self.v0 * span + self.fall * t * self.foc / self.d) % span) - 0.06 * S.H
        x = S.W / 2 + self.u * half_w + (self.sway[:, 0] * np.sin(self.sway[:, 1] * t + self.sway[:, 2])) * self.foc / self.d
        self._dots(comp, out, x, y, self.d, self.r * self.foc / self.d, np.full(len(x), 0.88), marbles)
        for (t0, q, v, r, life) in self.p:
            dt = t - t0
            if not 0 <= dt < 1.0:
                continue
            p = q + v * dt
            p[:, 1] -= 0.5 * GRAVITY * dt * dt
            rel = p - self.cam
            z = rel @ self.fwd
            px = S.W / 2 + (rel @ self.right) * self.foc / z
            py = S.H / 2 - (rel @ self.up) * self.foc / z
            self._dots(comp, out, px, py, np.linalg.norm(rel, axis=1) - 0.3, r * (1 + 0.8 * dt) * self.foc / z,
                       0.95 * np.clip((life - dt) / (0.5 * life), 0, 1), marbles)
        y = ((self.nv * span + 6.5 * t * self.foc / self.nd) % span) - 0.06 * S.H
        x = S.W / 2 + self.nu * half_w + 0.5 * np.sin(0.8 * t + 9 * self.nv) * self.foc / self.nd
        self._near(out, x, y, self.nr * self.foc / self.nd)
        return np.clip(out + 0.5, 0, 255).astype(np.uint8)

    def _near(self, out, x, y, r):
        for i in range(len(x)):
            e = int(2.2 * r[i]) + 2
            x0, x1 = max(0, int(x[i]) - e), min(S.W, int(x[i]) + e + 1)
            y0, y1 = max(0, int(y[i]) - e), min(S.H, int(y[i]) + e + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            q = ((np.arange(x0, x1) - x[i]) ** 2)[None] + ((np.arange(y0, y1) - y[i]) ** 2)[:, None]
            a = 0.34 * np.exp(-0.5 * q / (0.62 * r[i]) ** 2)
            sub = out[y0:y1, x0:x1]
            sub += a[..., None].astype(np.float32) * (WHITE - sub)


class States(C.Compositor):
    """Compositor whose set changes at given times, in order. states: [(t0, G-buffer prefix, boxes, window)]; the window
    (x, y, w, h in 2x pixels) is where the change and its shadow show, and it's feathered into the state before."""

    def __init__(self, *a, states=None, **k):
        self.states, self.glow_spec, self.state = states, a[4], 0
        super().__init__(*a, **k)

    def render(self, f, **k):
        t = f / S.FPS
        n = sum(t >= s[0] - 1e-6 for s in self.states)
        if n < self.state:
            raise ValueError("frames have to be rendered in order")
        if n > self.state:
            for (_, g, boxes, (x, y, w, h)) in self.states[self.state:n]:
                sl = (slice(y, y + h), slice(x, x + w))
                fe = moving_set.feather((x, y, w, h))
                for b in ("D", "A", "O", "Z", "N", "I"):
                    sub = getattr(self, b)[sl]
                    new = np.fromfile(g + f"_{b}." + ("u8" if b == "I" else "f32"), sub.dtype).reshape(sub.shape)
                    sub[:] = fe * new + (1 - fe) * sub if b in "DAO" else new
                C.set_boxes(boxes)
            self.L1 = C.down2(self.D + self.A + self.O).astype(np.float32)
            self.static8 = (C.tonemap(self.L1 * self.vig) * 255 + 0.5).astype(np.uint8)
            self._glows(self.glow_spec)
            self.env_cache = {}
            self.state = n
        return super().render(f, **k)


def trace_states(states, folder, binary, samples, log=print):
    """Path-traces the window of every state (time, boxes, steps that change). Returns the list States wants."""
    os.makedirs(folder, exist_ok=True)
    out = []
    for i, (t0, boxes, steps) in enumerate(states, 1):
        p, win = os.path.join(folder, f"s{i}"), moving_set.window(steps)
        out.append((t0, p, boxes, win))
        with open(p + ".new", "w") as f:
            look.write_scene_header(f, S.camera(), S.CAM_FOVY, S.CAM_SHIFT, 2 * S.W, 2 * S.H, *samples, S.FOG_START,
                                    S.FOG_DIST)
            look.write_boxes(f, boxes)
            f.write("crop %d %d %d %d\n" % win)
        if os.path.exists(p + ".ok") and open(p + ".txt").read() == open(p + ".new").read():
            os.remove(p + ".new")
            continue
        if os.path.exists(p + ".ok"):
            os.remove(p + ".ok")
        os.replace(p + ".new", p + ".txt")
        log(f"state {i} of {len(states)}: path tracing...")
        subprocess.run([os.path.abspath(binary), p + ".txt", p], check=True)
        if os.path.exists(p + "_preview.ppm"):
            os.remove(p + "_preview.ppm")
        open(p + ".ok", "w").close()
    return out
