"""Lights out: the room goes dark and the seeker searches with a flashlight. Every finished frame is relit pixel by pixel:
the point each pixel shows (the set from the G-buffer, the marbles as spheres) gets a little night light, plus the beam if
it's inside the cone and nothing stands between it and the lamp. Blocks and marbles throw real, soft-edged shadows.

    F = Flashlight(comp, story);  img = F.apply(img, f)
"""
import math

import cv2
import numba as nb
import numpy as np

import compositor as CO
import layout as LY
import settings as C


def solid_boxes():
    """The playground as plain boxes; the tunnel and the arch are split into two sides and a roof."""
    out = []
    r = C.RT
    for p in LY.pieces():
        lo, hi = p["lo"], p["hi"]
        if p["name"] in ("tunnel", "arch"):
            ax = 2 if p["name"] == "tunnel" else 0              # the opening is centred on this axis
            c = (lo[ax] + hi[ax]) / 2
            for a, b in ((lo[ax], c - r), (c + r, hi[ax])):
                l2, h2 = lo.copy(), hi.copy()
                l2[ax], h2[ax] = a, b
                out.append([*l2, *h2])
            l2 = lo.copy()
            l2[1] = LY.TUNNEL_Y + r
            out.append([*l2, *hi])
        else:
            out.append([*lo, *hi])
    return np.array(out, np.float64)


@nb.njit(parallel=True, fastmath=True, cache=True)
def relight(img, Z, N, cam, fwd, right, up, ax, by, balls, R, boxes, lamp, dirx, dirz, cos0, cos1, reach, night, beam, warm, dark, seeker, jit, own):
    h, w = Z.shape
    out = np.empty_like(img)
    nb_, nx_ = balls.shape[0], boxes.shape[0]
    for y in nb.prange(h):
        for x in range(w):
            dx = fwd[0] + ax[x] * right[0] + by[y] * up[0]
            dy = fwd[1] + ax[x] * right[1] + by[y] * up[1]
            dz = fwd[2] + ax[x] * right[2] + by[y] * up[2]
            q = 1.0 / math.sqrt(dx * dx + dy * dy + dz * dz)
            dx *= q; dy *= q; dz *= q
            t = float(Z[y, x])
            hit = -1
            nx = float(N[y, x, 0]); ny = float(N[y, x, 1]); nz = float(N[y, x, 2])
            for b in range(nb_):
                ox = cam[0] - balls[b, 0]; oy = cam[1] - balls[b, 1]; oz = cam[2] - balls[b, 2]
                bb = ox * dx + oy * dy + oz * dz
                d2 = ox * ox + oy * oy + oz * oz - bb * bb
                if d2 < R * R:
                    tt = -bb - math.sqrt(R * R - d2)
                    if tt < t:
                        t = tt; hit = b
                        nx = (ox + tt * dx) / R; ny = (oy + tt * dy) / R; nz = (oz + tt * dz) / R
            L = 0.0
            if t < 1e6:
                px = cam[0] + t * dx + nx * 0.03; py = cam[1] + t * dy + ny * 0.03; pz = cam[2] + t * dz + nz * 0.03
                if hit != seeker:
                    vx = lamp[0] - px; vy = lamp[1] - py; vz = lamp[2] - pz
                    dh = math.sqrt(vx * vx + vz * vz) + 1e-6
                    c = -(vx * dirx + vz * dirz) / dh
                    if c > cos1:
                        d = math.sqrt(dh * dh + vy * vy)
                        k = min(1.0, (c - cos1) / (cos0 - cos1)); k = k * k * (3 - 2 * k)
                        ndl = max(0.0, (nx * vx + ny * vy + nz * vz) / d)
                        see = 0.0
                        for s in range(jit.shape[0]):
                            lx = vx + jit[s, 0]; ly = vy + jit[s, 1]; lz = vz + jit[s, 2]
                            ok = 1.0
                            for i in range(nx_):
                                t0 = 0.0; t1 = 1.0
                                for a in range(3):
                                    o = px if a == 0 else (py if a == 1 else pz)
                                    e = lx if a == 0 else (ly if a == 1 else lz)
                                    if abs(e) < 1e-9:
                                        e = 1e-9
                                    u0 = (boxes[i, a] - o) / e; u1 = (boxes[i, a + 3] - o) / e
                                    if u0 > u1:
                                        u0, u1 = u1, u0
                                    t0 = max(t0, u0); t1 = min(t1, u1)
                                if t0 < t1 - 1e-4 and t1 * d > 0.35:        # not the surface the point sits on
                                    ok = 0.0
                                    break
                            if ok > 0:
                                l2 = lx * lx + ly * ly + lz * lz
                                for b in range(nb_):
                                    if b == hit or b == seeker:
                                        continue
                                    ox = balls[b, 0] - px; oy = balls[b, 1] - py; oz = balls[b, 2] - pz
                                    u = (ox * lx + oy * ly + oz * lz) / l2
                                    if 0.0 < u < 1.0:
                                        ex = ox - u * lx; ey = oy - u * ly; ez = oz - u * lz
                                        if ex * ex + ey * ey + ez * ez < R * R:
                                            ok = 0.0
                                            break
                            see += ok
                        L = beam * k * (see / jit.shape[0]) * min(1.0, 8.0 * ndl) * (0.30 + 0.70 * ndl) / (1.0 + (d / reach) ** 2)
            if hit >= 0:
                L = max(L, own[hit])
            for ch in range(3):
                v = img[y, x, ch]
                lit = v * (night[ch] + L * warm[ch])
                out[y, x, ch] = v * (1 - dark) + lit * dark
    return out


class Flashlight:
    def __init__(self, comp, story):
        self.st = story
        self.Z = np.ascontiguousarray(comp.Z[::2, ::2])
        self.N = np.ascontiguousarray(comp.N[::2, ::2])
        self.ax = CO.A_COL[::2].astype(np.float64).copy()
        self.by = CO.B_ROW[::2].astype(np.float64).copy()
        self.cam = [np.asarray(v, np.float64) for v in (CO.CAM, CO.FWD, CO.RIGHT, CO.UP)]
        self.boxes = solid_boxes()
        ev = story["events"]
        self.t_off = next(t for t, k, _ in ev if k == "ready") + C.LIGHTS_OFF_AFTER
        self.t_on = next(t for t, k, _ in ev if k == "timesup") + C.LIGHTS_ON_AFTER
        names = [h[0] for h in C.HIDERS]
        self.found = [(t, 1 + names.index(nm)) for t, k, nm in ev if k == "found"]
        self.lut = ((np.arange(256) / 255.0) ** 2.2).astype(np.float32)
        a = np.linspace(0, 2 * math.pi, C.FLASH["samples"], endpoint=False)
        self.jit = np.stack([0.32 * np.cos(a), 0.32 * np.sin(a), 0.32 * np.sin(a + 1)], 1)

    def level(self, t):
        """How dark it is (1 = lights out) and how bright the beam is; the lamps flicker as they go out and come on."""
        if t < self.t_off or t >= self.t_on + 0.30:
            return 0.0, 0.0
        if t < self.t_off + 0.26:
            u = t - self.t_off
            return (0.75 if u < 0.07 else 0.25 if u < 0.13 else 1.0), 0.0
        if t >= self.t_on:
            u = t - self.t_on
            return (0.4 if u < 0.07 else 0.9 if u < 0.15 else 0.3), 1.0
        on = t - self.t_off - 0.62                              # click: the flashlight
        return 1.0, 0.0 if on < 0 else (0.35 if on < 0.05 else 1.0)

    def apply(self, img, f):
        t = f / C.FPS
        dark, beam = self.level(t)
        if dark <= 0:
            return img
        F = C.FLASH
        pos = self.st["pos"][f].astype(np.float64)
        e = self.st["eyes"][f]
        head = e[0] + F["look"] * e[2]                          # the beam follows the eyes a little
        d = np.array([math.sin(head), 0.0, math.cos(head)])
        lamp = pos[0] + d * C.R * 0.9 + np.array([0, F["lift"], 0])
        own = np.zeros(len(pos))                                # the seeker is always seen; a found marble lights up and
        own[0] = 0.55                                           # keeps a faint shine, so you can follow who's out
        for tf, m in self.found:
            if t >= tf:
                own[m] = F["found"] + (1 - F["found"]) * math.exp(-(t - tf) / 0.7)
        lin = cv2.LUT(img, self.lut)
        out = relight(lin, self.Z, self.N, *self.cam, self.ax, self.by, pos, C.R, self.boxes, lamp, d[0], d[2],
                      math.cos(math.radians(F["inner"])), math.cos(math.radians(F["outer"])), F["reach"],
                      np.array(F["night"]), F["beam"] * beam, np.array(F["warm"]), dark, 0, self.jit, own)
        if beam > 0:                                            # the lens itself, as a soft glow at the seeker's front
            x, y = [float(v) for v in CO.S.project(lamp)[:2]]
            sg = 0.55 * abs(CO.S.project(lamp + np.array([C.R, 0, 0]))[0] - x)
            r = int(6 * sg)
            x0, x1, y0, y1 = max(0, int(x) - r), min(C.W, int(x) + r), max(0, int(y) - r), min(C.H, int(y) + r)
            if x1 > x0 and y1 > y0:
                gx = np.arange(x0, x1) + 0.5 - x
                gy = np.arange(y0, y1) + 0.5 - y
                r2 = gx[None] ** 2 + gy[:, None] ** 2
                g = 0.55 * np.exp(-0.5 * r2 / (0.45 * sg) ** 2) + 0.16 * np.exp(-0.5 * r2 / (1.8 * sg) ** 2)
                out[y0:y1, x0:x1] += (g[..., None] * np.array(F["warm"]) * beam).astype(np.float32)
        return (np.power(np.clip(out, 0, 1), 1 / 2.2) * 255 + 0.5).astype(np.uint8)
