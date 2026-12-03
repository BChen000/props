"""The ribbon: a long downhill road in space, with a curved cream wall along its left edge.

Track coordinates are (s, y): s is the distance along the centre line, y the sideways offset (positive = left,
toward the wall). `Track.frame(s)` gives the world-space centre point and the rolled left (N) and up (U) vectors,
so a point on the road is  C + N*y + U*h.  World units: marble radius = 1, Z up.
"""
import numpy as np

import settings as C

DS = 0.5          # sampling step of the centre line
RUNOFF = 260.0    # road past the finish line
ROLL = np.radians(6.0)   # the road leans left, toward the wall


def _smooth(x, sigma):
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(x, r, mode="edge"), k, mode="valid")


class Track:
    def __init__(self, seed=None, length=None):
        seed = C.TRACK_SEED if seed is None else seed
        self.finish = C.TRACK_LEN if length is None else length
        L = self.finish + RUNOFF
        n = int(L / DS) + 1
        self.s = np.arange(n) * DS
        rng = np.random.default_rng(seed)
        # heading rate: alternating bends of 50-150 units with short straights, eased with a Gaussian
        k = np.zeros(n)
        pos, sign = 70.0, rng.choice([-1, 1])
        while pos < L:
            ln = rng.uniform(50, 150)
            a, b = int(pos / DS), int(min(L, pos + ln) / DS)
            k[a:b] = sign * rng.uniform(1 / 140, 1 / 55)
            sign = -sign if rng.random() < 0.8 else sign
            pos += ln + rng.uniform(10, 50)
        k[int((self.finish - 120) / DS):] = 0.0            # straight run to the line, so the arch faces the camera
        self.k = _smooth(k, 18 / DS)
        # height: a launch drop, then a steady descent with rolling hills
        s = self.s
        z = -0.075 * s - 14.0 * (1 - np.exp(-s / 25.0))
        z += 5.5 * np.sin(2 * np.pi * s / 230 + rng.uniform(0, 6)) * np.clip(s / 120, 0, 1)
        z += 3.0 * np.sin(2 * np.pi * s / 97 + rng.uniform(0, 6)) * np.clip(s / 120, 0, 1)
        run = s > self.finish
        z[run] = z[~run][-1] - 0.02 * (s[run] - self.finish)     # gentle run-off after the line
        self.z = _smooth(z, 8 / DS)
        heading = np.cumsum(self.k) * DS
        self.heading = heading
        xy = np.cumsum(np.stack([np.cos(heading), np.sin(heading)], 1), 0) * DS
        self.P = np.column_stack([xy, self.z])
        T = np.gradient(self.P, DS, axis=0)
        self.T = T / np.linalg.norm(T, axis=1, keepdims=True)
        up = np.array([0.0, 0, 1])
        N = np.cross(up, self.T)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        U = np.cross(self.T, N)
        # roll around T: left side down
        cr, sr = np.cos(ROLL), np.sin(ROLL)
        self.N = N * cr - U * sr
        self.U = U * cr + N * sr
        self.slope = np.gradient(self.z, DS)            # dz/ds
        self.length = s[-1]

    def _idx(self, s):
        f = np.clip(np.asarray(s, float) / DS, 0, len(self.s) - 1.001)
        i = np.floor(f).astype(int)
        return i, f - i

    def lerp(self, arr, s):
        i, t = self._idx(s)
        t = np.asarray(t)[..., None] if arr.ndim == 2 else t
        return arr[i] * (1 - t) + arr[i + 1] * t

    def frame(self, s):
        """centre C, tangent T, left N, up U at s (scalar or array)."""
        T = self.lerp(self.T, s)
        N = self.lerp(self.N, s)
        U = self.lerp(self.U, s)
        return self.lerp(self.P, s), T, N, U

    def point(self, s, y, h):
        Cc, _, N, U = self.frame(s)
        return Cc + N * np.asarray(y)[..., None] + U * np.asarray(h)[..., None] if np.ndim(s) else Cc + N * y + U * h

    def curvature(self, s):
        return np.interp(s, self.s, self.k)

    def slope_at(self, s):
        return np.interp(s, self.s, self.slope)


def profile():
    """Cross-section from the right edge to the wall top: list of (y, h, material)."""
    hw = C.ROAD_W / 2
    pts = [(-hw, -0.45, "side"), (-hw, 0.0, "road")]
    for y in np.linspace(-hw, hw, 5)[1:]:
        pts.append((y, 0.0, "road"))
    for a in np.linspace(0, np.pi / 2, 7)[1:]:
        pts.append((hw + C.WALL_R * np.sin(a), C.WALL_R * (1 - np.cos(a)), "wall"))
    pts.append((hw + C.WALL_R + 0.5, C.WALL_R, "lip"))
    return pts


if __name__ == "__main__":
    t = Track()
    print(f"length {t.length:.0f}, finish {t.finish:.0f}, drop {t.z[0] - t.z[int(t.finish / DS)]:.0f}, "
          f"max |k| {np.abs(t.k).max():.4f}")
