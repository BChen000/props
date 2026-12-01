"""The Marble Pop girl's room for the intro and the outro: GJ's own lofi artwork (upscaled 4x with Real-ESRGAN,
YouTube timestamp removed), brought to life with a slow camera, twinkling stars in the round window, the desk lamp's
warm light with drifting dust, steam from the mug, film grain, and a whip-zoom into (or out of) her marble jar.

    GirlScene().frame(t_sec, cx, cy, z, blur, flash, fade) -> (1080, 1920, 3) uint8
"""
import math
import os

import cv2
import numpy as np

W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
GIRL_ART = os.environ.get("GIRL_ART", os.path.join(HERE, "assets", "girl", "marble_girl_4x.png"))
BASE_CROP = (16, 12, 2496, 1364)          # trims the screenshot's rounded player corners
BW, BH = 2480, 1352
VIEW_W1 = BH * 16 / 9                      # view width at zoom 1
JAR = (1416.0, 1120.0)
HOME = (1240.0, 740.0)


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _blob(r):
    k = int(max(2, math.ceil(r * 3)))
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    return np.exp(-(x * x + y * y) / (2 * r * r)).astype(np.float32)


class GirlScene:
    def __init__(self, seed=11):
        x0, y0, x1, y1 = BASE_CROP
        img = cv2.imread(GIRL_ART, cv2.IMREAD_COLOR)[y0:y1, x0:x1, ::-1]
        self.base = img.astype(np.float32)
        r = np.random.default_rng(seed)
        # lamp light: a warm cone from the shade's mouth toward the jar and the desk (quarter res, then upscaled)
        q = 4
        yy, xx = np.mgrid[0:BH // q, 0:BW // q].astype(np.float32) * q
        apex = np.array([1478.0, 690.0])
        axis = np.array([-0.42, 1.0])
        axis /= np.linalg.norm(axis)
        dx, dy = xx - apex[0], yy - apex[1]
        dist = np.sqrt(dx * dx + dy * dy) + 1e-3
        cosang = (dx * axis[0] + dy * axis[1]) / dist
        ang = np.degrees(np.arccos(np.clip(cosang, -1, 1)))
        cone = np.clip(1 - ang / 30.0, 0, 1) ** 1.6 * np.clip(1 - dist / 980.0, 0, 1) ** 0.8
        cone *= np.clip(dist / 60.0, 0, 1)
        glow = np.exp(-((xx - 1610) ** 2 + (yy - 560) ** 2) / (2 * 120.0 ** 2)) * 0.6
        lay = (cone * 1.0 + glow)[..., None] * np.array([255, 205, 140], np.float32)[None, None] * 0.11
        self.light = cv2.resize(lay.astype(np.float32), (BW, BH), interpolation=cv2.INTER_CUBIC)
        self.cone_q = cone
        # stars (upper-left of the round window, left of the bar and above it)
        self.stars = []
        while len(self.stars) < 20:
            x, y = r.uniform(712, 878), r.uniform(26, 214)
            if abs(x - 892) < 18 or abs(y - 236) < 14:
                continue
            self.stars.append((x, y, r.uniform(1.1, 2.4), r.uniform(0.3, 1.2), r.uniform(0, 6.3)))
        self.stars += [(r.uniform(1080, 1180), r.uniform(10, 120), r.uniform(1.0, 1.8), r.uniform(0.4, 1.1),
                        r.uniform(0, 6.3)) for _ in range(6)]
        self.stars = [s for s in self.stars if (s[0] - 1020) ** 2 + (s[1] - 44) ** 2 > 70 ** 2]
        # dust motes inside the cone
        self.dust = []
        while len(self.dust) < 30:
            x, y = r.uniform(1100, 1700), r.uniform(700, 1250)
            if self.cone_at(x, y) > 0.12:
                self.dust.append((x, y, r.uniform(0.9, 2.2), r.uniform(0, 100), r.uniform(0.15, 0.5)))
        # steam: particles leaving the mug
        self.steam = [(r.uniform(0, 3.2), r.uniform(0, 6.3), r.uniform(0.8, 1.2)) for _ in range(26)]
        self.grain_rng = np.random.default_rng(5)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
        self.vig = (1 - 0.14 * np.clip(v, 0, 1.6) ** 1.3)[..., None].astype(np.float32)
        self.blobs = {}

    def cone_at(self, x, y):
        q = 4
        i, j = int(np.clip(y / q, 0, self.cone_q.shape[0] - 1)), int(np.clip(x / q, 0, self.cone_q.shape[1] - 1))
        return float(self.cone_q[i, j])

    # ------------------------------------------------------------ drawing helpers
    def _add_blob(self, img, x, y, r, col, a):
        rq = round(r * 4) / 4
        if rq < 0.4 or a <= 0.002:
            return
        if rq not in self.blobs:
            self.blobs[rq] = _blob(rq)
        b = self.blobs[rq]
        k = b.shape[0] // 2
        xi, yi = int(round(x)), int(round(y))
        x0, y0, x1, y1 = xi - k, yi - k, xi + k + 1, yi + k + 1
        if x1 <= 0 or y1 <= 0 or x0 >= W or y0 >= H:
            return
        bx0, by0 = max(0, -x0), max(0, -y0)
        bx1, by1 = b.shape[1] - max(0, x1 - W), b.shape[0] - max(0, y1 - H)
        img[max(0, y0):min(H, y1), max(0, x0):min(W, x1)] += b[by0:by1, bx0:bx1, None] * (np.array(col) * a)[None, None]

    def frame(self, t, cx, cy, z, blur=0.0, flash=0.0, fade=0.0):
        vw, vh = VIEW_W1 / z, BH / z
        cx = float(np.clip(cx, vw / 2, BW - vw / 2))
        cy = float(np.clip(cy, vh / 2, BH - vh / 2))
        s = W / vw
        M = np.array([[s, 0, -(cx - vw / 2) * s], [0, s, -(cy - vh / 2) * s]], np.float32)
        interp = cv2.INTER_AREA if s < 0.95 else cv2.INTER_CUBIC
        img = cv2.warpAffine(self.base, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)
        flick = 1.0 + 0.06 * math.sin(t * 2.1) + 0.03 * math.sin(t * 7.3 + 1.0)
        img += cv2.warpAffine(self.light, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * flick
        P = lambda x, y: ((x - (cx - vw / 2)) * s, (y - (cy - vh / 2)) * s)
        # stars
        for (x, y, r, f, ph) in self.stars:
            tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * f * t + ph)) ** 2
            px, py = P(x, y)
            self._add_blob(img, px, py, r * s * 0.8, (255, 250, 235), 0.55 * tw)
            if r > 2.0:
                self._add_blob(img, px, py, r * s * 2.6, (190, 170, 255), 0.06 * tw)
        # moon breathing
        mx, my = P(1020, 44)
        self._add_blob(img, mx, my, 60 * s, (255, 240, 200), 0.035 + 0.015 * math.sin(t * 0.9))
        # dust motes drifting in the lamp light
        for (x, y, r, ph, sp) in self.dust:
            xx = x + 18 * math.sin(0.23 * t + ph) + 6 * math.sin(0.9 * t + ph * 2)
            yy = y - ((t * sp * 9 + ph * 7) % 60) + 30 * math.sin(0.17 * t + ph)
            c = self.cone_at(xx, yy)
            tw = 0.5 + 0.5 * math.sin(1.7 * t + ph * 3)
            px, py = P(xx, yy)
            self._add_blob(img, px, py, r * s * 0.9, (255, 228, 180), 0.5 * c * (0.3 + 0.7 * tw))
        # steam from the mug
        mug = (170.0, 1096.0)
        for (t0, ph, k) in self.steam:
            age = (t + t0) % 3.2
            life = age / 3.2
            x = mug[0] + 14 * math.sin(2 * math.pi * 0.35 * age + ph) * life * 2.2 + 6 * life
            y = mug[1] - age * 62 * k
            rr = (8 + 30 * life) * s
            a = 0.26 * (1 - life) * min(1, age / 0.5)
            px, py = P(x, y)
            self._add_blob(img, px, py, rr, (235, 230, 255), 0.07 * a)
        if blur > 0.001:
            acc = img.copy()
            N = 8
            for k in range(1, N + 1):
                sc = 1 + blur * k / N
                Mz = cv2.getRotationMatrix2D((W / 2, H / 2), 0, sc)
                acc += cv2.warpAffine(img, Mz, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            img = acc / (N + 1)
        img *= self.vig
        img += self.grain_rng.normal(0, 2.4, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1)
        if flash > 0:
            img = img * (1 - flash) + np.array([255, 240, 255], np.float32)[None, None] * flash
        if fade > 0:
            img *= (1 - fade)
        return np.clip(img, 0, 255).astype(np.uint8)


def path_in(t, dur, last_bar):
    """Slow push for the first bars, then an accelerating dive into the marble jar."""
    t1 = dur - last_bar
    if t < t1:
        e = smooth(t / t1)
        return dict(cx=HOME[0] - 40 * e, cy=HOME[1] - 6 * e, z=1.04 + 0.12 * e, blur=0.0, flash=0.0)
    u = (t - t1) / (dur - t1)
    w = u ** 3
    w2 = w ** 0.7
    z = 1.16 + (3.2 - 1.16) * w
    cx = HOME[0] - 40 + (JAR[0] - HOME[0] + 40) * w2
    cy = HOME[1] - 6 + (JAR[1] - HOME[1] + 6) * w2
    blur = max(0.0, (u - 0.55) / 0.45) ** 2 * 0.32
    flash = max(0.0, (u - 0.86) / 0.14) ** 2
    return dict(cx=cx, cy=cy, z=z, blur=blur, flash=flash)


def path_out(t, dur):
    """Out of the jar (whip), then a slow settle on the whole room; fades out at the very end."""
    if t < 1.6:
        u = t / 1.6
        w = 1 - (1 - u) ** 3
        z = 3.1 + (1.15 - 3.1) * w
        cx = JAR[0] + (HOME[0] - JAR[0]) * w
        cy = JAR[1] + (HOME[1] - JAR[1]) * w
        blur = max(0.0, 1 - u / 0.5) ** 2 * 0.3
        flash = max(0.0, 1 - u / 0.22) ** 2
        return dict(cx=cx, cy=cy, z=z, blur=blur, flash=flash, fade=0.0)
    e = smooth((t - 1.6) / (dur - 1.6))
    fade = max(0.0, (t - (dur - 0.9)) / 0.9) ** 1.5
    return dict(cx=HOME[0] - 10 * e, cy=HOME[1] + 8 * e, z=1.15 - 0.1 * e, blur=0.0, flash=0.0, fade=fade)
