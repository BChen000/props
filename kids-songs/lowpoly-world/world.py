"""lowpoly-world: ready-made outdoor worlds for the low-poly 3D Story Time with Kenji episodes.

One World is a biome (the ground, a ring of far ridges, trees and rocks), a time of day (the sky, the sun or moon,
the lights, fog and post look) and optional weather (snow, rain, dust, fog, lightning) and settlements (a village,
a city skyline). Build it once with the episode's other sets, then let each shot ask it for a finished frame:

    W = world.World('snow', 'night', origin=(0, 2000, 0), seed=3, weather='snow')
    W.build()                                     # in build_sets.py: adds w_ground, w_ridges, w_trees ... to meshkit
    ...
    def s_slope(t, x, gt):                        # in shots.py
        c = cam(W.at(5, -24, 1.7), W.at(0, 4, 2.0), 40, t)
        return W.frame(c, my_items, focus=W.at(0, 0), gt=gt)

The World's settings are plain data, so define it once (in layout.py) and both build_sets.py and shots.py get the
same ground. Everything is Z up in metres; the clearing at the origin is flat, so people and props stand at z = 0
there, and W.at(x, y) puts anything on the ground elsewhere.

Biomes: snow, forest, meadow, desert, lunar, ocean.  Times: day, golden, dusk, night, overcast, storm, space.
Weather: snow, rain, dust, fog, lightning (several with +, e.g. 'rain+lightning').  Features: village, skyline.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in (os.path.join(HERE, '..', 'conspiracy-kit'), os.path.join(HERE, '..', 'lowpoly-sets'),
           os.path.join(HERE, '..', '..', 'shared', 'lowpoly-gl')):
    _d = os.path.normpath(_d)
    if _d not in sys.path:
        sys.path.insert(0, _d)

import meshkit  # noqa: E402
from meshkit import M, join, rotz, box, cyl, uvsphere, jitter, loft, ring, tube, add  # noqa: E402
import kit_build as KB  # noqa: E402
import kit_sets as KS  # noqa: E402
import kit_vehicles as KV  # noqa: E402
import sets as LS  # noqa: E402

# ------------------------------------------------------------------ settings (shipped values)
SKY_R = 1600.0        # sky dome radius (m)
NEAR = 48.0           # half-size of the finely meshed patch round the origin (1.6 m steps)
FAR = 420.0           # half-size of the whole ground (coarse steps outside the near patch)
CLEAR = 16.0          # radius of the flat clearing at the origin, where the story happens
RIDGE_R = 1050.0      # radius of the ring of far ridges
LIGHT_D = 150.0       # distance of the key light's shadow camera from the focus
SHADOW_FOV = 34.0     # degrees the shadow map covers round the focus (about 90 m across at LIGHT_D)
SEA_SIZE, SEA_N = 800.0, 140    # the wave patch rebuilt round the camera every frame (ocean biome), 5.8 m cells
EARTH = (16.0, -10.0)  # where Earth hangs in the lunar sky: (elevation, azimuth) in degrees

# Times of day. Colours are linear. sun: (elevation, azimuth) in degrees, azimuth 0 = +Y (where the camera usually
# looks), 90 = +X, 180 = -Y (behind the camera). key: colour and strength of the sun or moon; sky: gradient stops
# from the horizon (0) to the zenith (1); glow: colour and tightness of the glow round the sun on the dome.
TIMES = {
    'day': dict(sun=(50, 210), key=((1.0, 0.95, 0.86), 1.6), fill=((0.55, 0.68, 1.0), 0.35),
                sky=((0.0, (0.62, 0.74, 0.88)), (0.25, (0.33, 0.50, 0.80)), (1.0, (0.12, 0.26, 0.62))),
                glow=((0.35, 0.30, 0.22), 24.0), amb=((0.30, 0.36, 0.46), (0.10, 0.09, 0.08)),
                fog=((0.60, 0.70, 0.84), 0.0011, 60.0), stars=0, disc=((4.0, 3.8, 3.4), 0.022), ridge_dim=1.0, haze=0.55,
                post=dict(exposure=1.0, bloom=0.25, vignette=0.35, grain=0.012)),
    'golden': dict(sun=(8, 330), key=((1.0, 0.62, 0.30), 1.7), fill=((0.45, 0.50, 0.85), 0.30),
                   sky=((0.0, (0.95, 0.55, 0.28)), (0.18, (0.55, 0.42, 0.50)), (1.0, (0.12, 0.18, 0.42))),
                   glow=((1.0, 0.48, 0.16), 10.0), amb=((0.24, 0.22, 0.30), (0.12, 0.07, 0.04)),
                   fog=((0.70, 0.45, 0.30), 0.0012, 50.0), stars=0, disc=((6.0, 3.6, 1.6), 0.03), ridge_dim=0.8, haze=0.5,
                   post=dict(exposure=0.92, bloom=0.45, vignette=0.45, grain=0.015)),
    'dusk': dict(sun=(-3, 300), key=((1.0, 0.45, 0.30), 0.45), fill=((0.35, 0.40, 0.85), 0.35),
                 sky=((0.0, (0.80, 0.36, 0.22)), (0.12, (0.42, 0.22, 0.36)), (0.4, (0.12, 0.10, 0.28)), (1.0, (0.02, 0.03, 0.09))),
                 glow=((0.9, 0.35, 0.12), 5.0), amb=((0.10, 0.10, 0.18), (0.05, 0.035, 0.04)),
                 fog=((0.30, 0.18, 0.24), 0.0012, 50.0), stars=500, disc=None, ridge_dim=0.5, haze=0.4,
                 post=dict(exposure=1.1, bloom=0.4, vignette=0.5, grain=0.02)),
    'night': dict(sun=(38, 200), key=((0.62, 0.74, 1.0), 0.75), fill=((0.30, 0.40, 0.75), 0.18),
                  sky=((0.0, (0.05, 0.07, 0.14)), (0.12, (0.025, 0.035, 0.08)), (1.0, (0.004, 0.006, 0.02))),
                  glow=((0.05, 0.07, 0.12), 30.0), amb=((0.030, 0.040, 0.075), (0.010, 0.012, 0.02)),
                  fog=((0.035, 0.045, 0.085), 0.0015, 40.0), stars=1500, disc=((2.2, 2.4, 2.7), 0.018), ridge_dim=0.45, haze=0.3,
                  post=dict(exposure=1.15, bloom=0.4, vignette=0.6, grain=0.026, shadow_tint=(0.9, 1.0, 1.12))),
    'overcast': dict(sun=(60, 190), key=((0.85, 0.88, 0.92), 0.55), fill=((0.70, 0.74, 0.80), 0.45),
                     sky=((0.0, (0.52, 0.55, 0.58)), (0.3, (0.40, 0.43, 0.47)), (1.0, (0.28, 0.30, 0.34))),
                     glow=((0.08, 0.08, 0.08), 8.0), amb=((0.34, 0.36, 0.40), (0.12, 0.12, 0.12)),
                     fog=((0.50, 0.53, 0.57), 0.0022, 70.0), stars=0, disc=None, ridge_dim=0.8, haze=0.6,
                     post=dict(exposure=1.0, bloom=0.1, vignette=0.4, grain=0.018)),
    'storm': dict(sun=(45, 190), key=((0.60, 0.66, 0.72), 0.35), fill=((0.40, 0.48, 0.55), 0.30),
                  sky=((0.0, (0.16, 0.19, 0.20)), (0.25, (0.10, 0.12, 0.13)), (1.0, (0.05, 0.06, 0.07))),
                  glow=((0.02, 0.03, 0.03), 8.0), amb=((0.10, 0.12, 0.13), (0.04, 0.045, 0.05)),
                  fog=((0.12, 0.14, 0.15), 0.0035, 60.0), stars=0, disc=None, ridge_dim=0.6, haze=0.6,
                  post=dict(exposure=1.1, bloom=0.3, vignette=0.6, grain=0.03)),
    'space': dict(sun=(25, 235), key=((1.0, 0.98, 0.95), 2.0), fill=((0.30, 0.34, 0.45), 0.06),
                  sky=((0.0, (0.004, 0.004, 0.006)), (1.0, (0.0, 0.0, 0.002))),
                  glow=((0.0, 0.0, 0.0), 8.0), amb=((0.025, 0.025, 0.03), (0.008, 0.008, 0.008)),
                  fog=((0.0, 0.0, 0.0), 0.0, 100.0), stars=2400, disc=((6.0, 6.0, 5.6), 0.014), ridge_dim=0.6, haze=0.0,
                  post=dict(exposure=1.05, bloom=0.5, vignette=0.5, grain=0.02)),
}

# Biomes: ground colours (linear), hill amplitude (m), what grows on them and the far ridges' height and colour.
BIOMES = {
    'snow': dict(ground=(0.62, 0.66, 0.74), alt=(0.70, 0.74, 0.82), rock=(0.22, 0.23, 0.26), amp=7.0, rise=1.0,
                 ridges=((70, 230), (0.66, 0.70, 0.80)), trees=dict(conifer=420, snow=0.35), rocks=50),
    'forest': dict(ground=(0.075, 0.15, 0.05), alt=(0.16, 0.11, 0.06), rock=(0.20, 0.20, 0.19), amp=6.0, rise=0.8,
                   ridges=((50, 160), (0.10, 0.17, 0.16)), trees=dict(conifer=300, round=260), rocks=60, bushes=120),
    'meadow': dict(ground=(0.14, 0.28, 0.06), alt=(0.24, 0.32, 0.08), rock=(0.30, 0.29, 0.27), amp=3.5, rise=0.5,
                   ridges=((40, 120), (0.16, 0.24, 0.22)), trees=dict(round=70), rocks=30, bushes=90, flowers=600),
    'desert': dict(ground=(0.58, 0.38, 0.19), alt=(0.66, 0.46, 0.25), rock=(0.34, 0.15, 0.08), amp=2.0, rise=0.6,
                   ridges=((60, 180), (0.45, 0.20, 0.10)), dunes=4.5, cacti=70, rocks=90, scrub=140),
    'lunar': dict(ground=(0.30, 0.30, 0.31), alt=(0.20, 0.20, 0.21), rock=(0.36, 0.36, 0.37), amp=1.5, rise=0.4,
                  ridges=((22, 70), (0.15, 0.15, 0.16)), craters=46, rocks=110),
    'ocean': dict(sea=(0.02, 0.07, 0.10)),
}
SEA_COLS = {'day': (0.03, 0.10, 0.15), 'golden': (0.05, 0.06, 0.08), 'dusk': (0.02, 0.03, 0.05), 'night': (0.01, 0.015, 0.03),
            'overcast': (0.04, 0.07, 0.08), 'storm': (0.02, 0.04, 0.045), 'space': (0.01, 0.01, 0.02)}
GREENS = [(0.05, 0.11, 0.07), (0.04, 0.09, 0.05), (0.06, 0.12, 0.06)]
LEAVES = [(0.10, 0.22, 0.05), (0.14, 0.26, 0.06), (0.08, 0.17, 0.05), (0.20, 0.25, 0.06)]


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _sun_dir(el, az):
    e, a = math.radians(el), math.radians(az)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])


# ------------------------------------------------------------------ small props for scattering
def round_tree(seed=0, h=7.0):
    """A broadleaf tree: a trunk and three or four jittered leaf blobs. Returns (mesh, cols)."""
    g = np.random.default_rng(seed)
    parts, cols = [], []
    tr = cyl(h * 0.045, h * 0.03, h * 0.5, 6, 0, caps=False)
    parts.append(tr); cols += [(0.12, 0.08, 0.05)] * KS.nfaces(tr)
    leaf = np.array(LEAVES[g.integers(len(LEAVES))])
    for k in range(g.integers(3, 5)):
        r = h * g.uniform(0.18, 0.28)
        c = (g.normal(0, h * 0.09), g.normal(0, h * 0.09), h * g.uniform(0.55, 0.85))
        b = jitter(uvsphere(7, 5, r).scaled((1.0, 1.0, 0.85)), r * 0.12, seed * 7 + k).moved(c)
        parts.append(b)
        cols += [tuple(leaf * g.uniform(0.8, 1.2))] * KS.nfaces(b)
    return join(*parts), np.array(cols)


def rock(seed=0, s=1.0, col=(0.22, 0.22, 0.22)):
    g = np.random.default_rng(seed)
    m = jitter(uvsphere(6, 4, s).scaled((g.uniform(0.8, 1.3), g.uniform(0.8, 1.3), g.uniform(0.45, 0.7))), s * 0.18, seed)
    return m, np.tile(np.array(col) * g.uniform(0.8, 1.15), (KS.nfaces(m), 1))


def bush(seed=0, s=1.0, col=(0.07, 0.15, 0.05)):
    g = np.random.default_rng(seed)
    m = join(*[jitter(uvsphere(6, 4, s * g.uniform(0.45, 0.7)), s * 0.08, seed + k).moved((g.normal(0, s * 0.35), g.normal(0, s * 0.35), s * 0.35))
               for k in range(3)])
    return m, np.tile(np.array(col) * g.uniform(0.8, 1.2), (KS.nfaces(m), 1))


def cactus(seed=0, h=3.0):
    """A saguaro: a ribbed trunk and up to two arms."""
    g = np.random.default_rng(seed)
    r = h * 0.07
    parts = [cyl(r, r * 0.9, h, 8, 0)]
    for k in range(g.integers(0, 3)):
        sx = 1 if k == 0 else -1
        z = h * g.uniform(0.35, 0.6)
        out = cyl(r * 0.7, r * 0.7, r * 3.0, 6, 0).rotated(np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float) * sx).moved((0, 0, z))
        up = cyl(r * 0.7, r * 0.6, h * g.uniform(0.25, 0.4), 6, 0).moved((sx * r * 3.0, 0, z))
        parts += [out, up]
    m = join(*parts)
    return m, np.tile(np.array((0.07, 0.16, 0.06)) * g.uniform(0.85, 1.15), (KS.nfaces(m), 1))


def flower(seed=0):
    g = np.random.default_rng(seed)
    pal = [(0.8, 0.1, 0.1), (0.9, 0.75, 0.1), (0.85, 0.85, 0.9), (0.6, 0.2, 0.7), (0.9, 0.4, 0.1)]
    m = M(np.array([(-0.05, 0, 0.18), (0.05, 0, 0.18), (0, 0.06, 0.18), (0, 0, 0.0)]), [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)])
    return m, np.tile(np.array(pal[g.integers(len(pal))]), (KS.nfaces(m), 1))


# Crowd palettes: (skin, top, bottom) choices. 'modern' is lowpoly-sets' person() palette.
PALETTES = {
    'modern': (LS.SKIN, LS.SHIRT, LS.PANTS),
    'medieval': (LS.SKIN, [(0.30, 0.18, 0.08), (0.22, 0.25, 0.10), (0.45, 0.30, 0.12), (0.40, 0.08, 0.06), (0.35, 0.32, 0.25)],
                 [(0.12, 0.09, 0.06), (0.20, 0.16, 0.10), (0.10, 0.10, 0.08)]),
    'navy': (LS.SKIN, [(0.85, 0.86, 0.88), (0.05, 0.08, 0.20)], [(0.05, 0.08, 0.20), (0.85, 0.86, 0.88)]),
    'lab': (LS.SKIN, [(0.88, 0.89, 0.90)], [(0.08, 0.09, 0.14), (0.25, 0.25, 0.28)]),
    'military': (LS.SKIN, [(0.20, 0.22, 0.12), (0.24, 0.25, 0.15)], [(0.20, 0.22, 0.12), (0.16, 0.17, 0.10)]),
    'winter': (LS.SKIN, [(0.60, 0.08, 0.06), (0.70, 0.35, 0.05), (0.08, 0.20, 0.50), (0.10, 0.30, 0.15)], [(0.05, 0.05, 0.06), (0.15, 0.15, 0.18)]),
}


def person(seed=0, arms_up=False, palette='modern'):
    """lowpoly-sets' person (about 1.7 m, facing -Y) in a crowd palette. Returns (mesh, per-face colours)."""
    r = np.random.default_rng(seed)
    h = r.uniform(0.92, 1.06)
    sk, sh, pa = PALETTES[palette]
    skin, shirt, pants = sk[r.integers(len(sk))], sh[r.integers(len(sh))], pa[r.integers(len(pa))]
    parts, cols = [], []

    def put(m, c):
        parts.append(m)
        cols.extend([c] * KS.nfaces(m))
    for sx in (-1, 1):
        put(loft([ring(6, 0.065, 0.07, 0.0, 2) + [sx * 0.09, 0, 0], ring(6, 0.075, 0.08, 0.85 * h, 2) + [sx * 0.09, 0, 0]], True, True), pants)
    put(jitter(loft([ring(8, 0.19, 0.12, 0.82 * h, 2.4), ring(8, 0.21, 0.13, 1.22 * h, 2.6), ring(8, 0.16, 0.10, 1.42 * h, 2.2)], True, True), 0.006, seed), shirt)
    put(jitter(uvsphere(8, 6, 0.11).scaled((0.95, 1.05, 1.15)).moved((0, 0, 1.56 * h)), 0.006, seed + 1), skin)
    for sx in (-1, 1):
        sh_ = np.array([sx * 0.22, 0, 1.38 * h])
        if arms_up:
            el = sh_ + [sx * 0.05, -0.08, 0.28]
            wr = np.array([sx * 0.10, -0.12, 1.98 * h])
        else:
            el = sh_ + [sx * 0.04, 0.0, -0.28]
            wr = el + [0.0, -0.05, -0.26]
        put(tube([sh_, el], 0.05, 6), shirt)
        put(tube([el, wr], 0.042, 6), skin if not arms_up else shirt)
    return join(*parts), np.array(cols)


# ------------------------------------------------------------------ the world
class World:
    """See the module docstring. biome, time and weather are names from BIOMES, TIMES and the weather list."""

    def __init__(self, biome='forest', time='day', origin=(0.0, 0.0, 0.0), seed=1, weather=None, features=(),
                 prefix='world', keep_clear=(), clear=CLEAR):
        if biome not in BIOMES:
            raise ValueError('biome must be one of ' + ', '.join(BIOMES))
        if time not in TIMES:
            raise ValueError('time must be one of ' + ', '.join(TIMES))
        self.biome, self.time, self.seed, self.prefix = biome, time, int(seed), prefix
        self.origin = np.asarray(origin, float)
        self.weather = set(w for w in (weather or '').split('+') if w)
        self.features = tuple(features)
        self.keep_clear = [tuple(k) for k in keep_clear]
        self.clear = float(clear)
        self.B = BIOMES[biome]
        self.L = TIMES[time]
        self.sun = _sun_dir(*self.L['sun'])
        g = np.random.default_rng(self.seed + 101)
        n = self.B.get('craters', 0)
        self.craters = [(g.uniform(-FAR, FAR), g.uniform(-FAR, FAR), g.uniform(4, 34) * (1 if k > 3 else 1.6)) for k in range(n)]
        self.craters = [(x, y, r) for x, y, r in self.craters if math.hypot(x, y) > self.clear + r + 6]

    # ---------------------------------------------------------------- the ground
    def ground_z(self, x, y):
        """Height of the ground at local (x, y); 0 everywhere in the clearing."""
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        if self.biome == 'ocean':
            return np.zeros(np.broadcast(x, y).shape)
        r = np.hypot(x, y)
        k = _smooth((r - self.clear) / (self.clear * 2.5))
        z = KS.noise2(x, y, self.seed, ((0.012, 1.0), (0.035, 0.45), (0.09, 0.18), (0.21, 0.06))) * self.B['amp']
        z = z - KS.noise2(np.zeros(1), np.zeros(1), self.seed, ((0.012, 1.0), (0.035, 0.45), (0.09, 0.18), (0.21, 0.06)))[0] * self.B['amp']
        if 'dunes' in self.B:
            a = 0.4 + 0.3 * self.seed % 3
            u = x * math.cos(a) + y * math.sin(a)
            z = z + self.B['dunes'] * np.abs(np.sin(0.022 * u + 0.8 * KS.noise2(x, y, self.seed + 5, ((0.01, 1.0),)))) ** 1.6
        for cx, cy, cr in self.craters:
            d = np.hypot(x - cx, y - cy) / cr
            depth = 0.22 * cr
            z = z + np.where(d < 1.0, -depth * (1 - d * d), 0.0) + 0.3 * depth * np.exp(-((d - 1.0) / 0.25) ** 2)
        return k * z + self._rise(r)

    def _rise(self, r):
        """The ground rises away from the clearing into a bowl that meets the far ridges, then stays level."""
        return self.B['rise'] * np.maximum(np.minimum(r, RIDGE_R) - 140.0, 0.0) ** 1.35 / 40.0

    def at(self, x, y, dz=0.0):
        """World position of local (x, y) on the ground, dz above it."""
        return self.origin + np.array([x, y, float(self.ground_z(x, y)) + dz])

    def _ground_cols(self, cx, cy, cz, nz):
        g = np.random.default_rng(self.seed + 7)
        base, alt, rock_ = (np.array(self.B[k]) for k in ('ground', 'alt', 'rock'))
        patch = _smooth((KS.noise2(cx, cy, self.seed + 3, ((0.02, 1.0), (0.07, 0.4))) - 0.25) * 2.0)
        col = base[None] * (1 - patch[:, None]) + alt[None] * patch[:, None]
        steep = _smooth((0.86 - nz) / 0.16)
        col = col * (1 - steep[:, None]) + rock_[None] * steep[:, None]
        return col * (0.9 + 0.2 * g.random(len(cx)))[:, None]

    def _ground(self):
        p = self.prefix
        fine = np.arange(-NEAR, NEAR + 0.01, 1.6)
        edge = RIDGE_R + 150.0
        coarse = np.concatenate([np.linspace(-edge, -FAR - 60, 8), np.linspace(-FAR, -NEAR - 6, 22), fine,
                                 np.linspace(NEAR + 6, FAR, 22), np.linspace(FAR + 60, edge, 8)])
        m, c = KS.heightfield(coarse, coarse, self.ground_z, self._ground_cols)
        add(p + '_ground', m.moved(self.origin), c)

    def _ridges(self):
        (h0, h1), tint = self.B['ridges']
        mt, mc = LS.mountains(RIDGE_R, 220, (h0, h1), self.seed + 9)
        mc = np.asarray(mc, float)
        mc = np.array(tint)[None] * (mc / mc.mean(0)) * self.L.get('ridge_dim', 1.0)
        tri, _ = mt.tris()
        P = mt.v[tri] + self.origin + [0, 0, float(self._rise(RIDGE_R)) - 12.0]
        if len(mc) != len(P):
            mc = np.resize(mc, (len(P), 3))
        # Far ridges are drawn unlit with their light and haze baked in (aerial perspective), because the scene's
        # fog stays low over the ground and the key light's shadows only cover the near ground.
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        Lk = self.L
        sun = self.sun if Lk['sun'][0] > 0 else _sun_dir(6, Lk['sun'][1])
        (kc, ke), (fc, fe), (at, _) = Lk['key'], Lk['fill'], Lk['amb']
        lit = np.array(kc)[None] * ke * 0.8 * np.clip(n @ sun, 0, 1)[:, None] + np.array(at)[None] * 1.6 + np.array(fc)[None] * fe * 0.5
        h = Lk.get('haze', 0.0)
        col = (mc * lit) * (1 - h) + np.array(Lk['fog'][0])[None] * h
        KB._put_raw(self.prefix + '_ridges', P, np.clip(col, 0, 4))

    def _free(self, x, y, r=1.0):
        if math.hypot(x, y) < self.clear + 2 + r:
            return False
        return all(math.hypot(x - kx, y - ky) > kr + r for kx, ky, kr in self.keep_clear)

    def _scatter(self, name, protos, n, rmin, rmax, smin, smax, sink=0.2, seed=0):
        g = np.random.default_rng(self.seed * 31 + seed)
        pts, tries = [], 0
        while len(pts) < n and tries < n * 20:
            tries += 1
            a = g.uniform(0, 2 * math.pi)
            r = rmin + (rmax - rmin) * g.random() ** 1.6
            x, y = r * math.cos(a), r * math.sin(a)
            if abs(x) > FAR - 4 or abs(y) > FAR - 4 or not self._free(x, y, 2.0):
                continue
            pts.append((x, y, float(self.ground_z(x, y)) - sink, g.uniform(0, 2 * math.pi), g.uniform(smin, smax)))
        if not pts:
            return
        m, c = KS.scatter(protos, pts)
        add(self.prefix + '_' + name, m.moved(self.origin), c)

    def _growth(self):
        B, s = self.B, self.seed
        t = B.get('trees', {})
        if t.get('conifer'):
            protos = [KS.conifer(s * 10 + k, 11.0, 5, green=GREENS[k % 3], snow=t.get('snow', 0.0)) for k in range(6)]
            self._scatter('trees', protos, t['conifer'], self.clear + 6, 330, 0.6, 1.3, seed=1)
        if t.get('round'):
            self._scatter('leafy', [round_tree(s * 10 + k, 8.0) for k in range(6)], t['round'], self.clear + 6, 300, 0.7, 1.3, seed=2)
        if B.get('rocks'):
            self._scatter('rocks', [rock(s * 10 + k, 1.0, B['rock']) for k in range(5)], B['rocks'], self.clear + 3, 260, 0.4, 2.2, sink=0.3, seed=3)
        if B.get('bushes'):
            self._scatter('bushes', [bush(s * 10 + k, 1.0, np.array(B['ground']) * 0.9) for k in range(4)], B['bushes'], self.clear + 3, 200, 0.6, 1.4, seed=4)
        if B.get('flowers'):
            self._scatter('flowers', [flower(s * 10 + k) for k in range(5)], B['flowers'], self.clear + 1, 90, 0.8, 1.4, sink=0.0, seed=5)
        if B.get('cacti'):
            self._scatter('cacti', [cactus(s * 10 + k, 3.2) for k in range(4)], B['cacti'], self.clear + 5, 260, 0.7, 1.4, seed=6)
        if B.get('scrub'):
            self._scatter('scrub', [bush(s * 10 + k, 0.6, (0.16, 0.13, 0.06)) for k in range(4)], B['scrub'], self.clear + 2, 240, 0.5, 1.2, seed=7)

    # ---------------------------------------------------------------- sky
    def _sky(self):
        p, Lk = self.prefix, self.L
        gcol, gpow = Lk['glow']
        KB.add_glow_sky(p + '_sky', Lk['sky'], self.origin, SKY_R, self.sun if Lk['sun'][0] > -10 else (0, 1, 0.2), gcol, gpow)
        if Lk['stars']:
            KB.add_stars(p + '_stars', self.origin, SKY_R * 0.97, Lk['stars'], seed=self.seed + 2, zmin=0.05 if self.time != 'space' else -0.2)
        if Lk['disc'] and Lk['sun'][0] > 0:
            col, size = Lk['disc']
            d = uvsphere(14, 8, SKY_R * size).moved(self.sun * SKY_R * 0.9)
            add(p + '_disc', d.moved(self.origin), np.array(col) / max(col))
        if self.time == 'space':
            e = _sun_dir(EARTH[0], EARTH[1]) * SKY_R * 0.9
            earth = uvsphere(28, 16, SKY_R * 0.06)
            tri, _ = earth.tris()
            cen = earth.v[tri].mean(1) / (SKY_R * 0.06)
            land = KS.noise2(cen[:, 0] * 40, cen[:, 1] * 40 + cen[:, 2] * 25, 4, ((0.05, 1.0), (0.12, 0.4))) > 0.25
            cloud = KS.noise2(cen[:, 0] * 60 + 3, cen[:, 2] * 60, 8, ((0.06, 1.0),)) > 0.55
            col = np.where(land[:, None], np.array([0.10, 0.22, 0.06]), np.array([0.04, 0.12, 0.40]))
            col = np.where(cloud[:, None], np.array([0.75, 0.78, 0.82]), col)
            lit = np.clip((cen @ self.sun) * 1.2 + 0.25, 0.05, 1.0)
            add(p + '_earth', earth.moved(e + self.origin), col * lit[:, None])

    # ---------------------------------------------------------------- settlements
    def _village(self, n=14, seed=0):
        """Timber-and-plaster houses with gable roofs round the clearing, and a church with a spire."""
        g = np.random.default_rng(self.seed * 13 + seed)
        walls, roofs, gables, dark, glass = [], [], [], [], []
        k = 0
        while k < n:
            a = g.uniform(0, 2 * math.pi)
            r = g.uniform(self.clear + 8, self.clear + 55)
            x, y = r * math.cos(a), r * math.sin(a)
            if not self._free(x, y, 6.0):
                continue
            w, d, h = g.uniform(5, 8), g.uniform(4.5, 6.5), g.uniform(3.0, 4.2)
            self.keep_clear.append((x, y, 6.0))
            yaw = math.atan2(-y, -x) + math.pi / 2
            z0 = float(self.ground_z(x, y)) - 0.2
            Rz = rotz(yaw)
            body = box(w, d, h, (0, 0, h / 2))
            sl, gb = KB.gable_roof(w, d, g.uniform(1.6, 2.4), h)
            door = box(1.0, 0.1, 2.0, (g.uniform(-w / 4, w / 4), -d / 2 - 0.03, 1.0))
            wins = join(*[box(0.8, 0.1, 0.8, (sx * w * 0.3, -d / 2 - 0.03, h * 0.62)) for sx in (-1, 1)])
            for lst, m in ((walls, body), (roofs, sl), (gables, gb), (dark, door), (glass, wins)):
                lst.append(m.rotated(Rz).moved((x, y, z0)))
            k += 1
        a = g.uniform(0, 2 * math.pi)
        cx, cy = (self.clear + 30) * math.cos(a), (self.clear + 30) * math.sin(a)
        if self._free(cx, cy, 8.0):
            self.keep_clear.append((cx, cy, 11.0))
            z0 = float(self.ground_z(cx, cy)) - 0.2
            walls.append(box(8, 14, 7, (cx, cy, z0 + 3.5)))
            walls.append(box(4.5, 4.5, 16, (cx, cy - 8.5, z0 + 8)))
            roofs.append(KB.gable_roof(8, 14, 4, z0 + 7)[0].moved((cx, cy, 0)))
            gables.append(KB.gable_roof(8, 14, 4, z0 + 7)[1].moved((cx, cy, 0)))
            roofs.append(cyl(3.3, 0.05, 9, 4, z0 + 16).rotated(rotz(math.pi / 4)).moved((cx, cy - 8.5, 0)))
        p, o = self.prefix, self.origin
        plaster = [(0.75, 0.70, 0.58), (0.70, 0.62, 0.48), (0.78, 0.76, 0.70), (0.62, 0.55, 0.45)]
        add(p + '_v_walls', join(*walls).moved(o), np.concatenate([np.tile(np.array(plaster[i % 4]), (KS.nfaces(m), 1)) for i, m in enumerate(walls)]))
        add(p + '_v_roofs', join(*roofs).moved(o), (0.30, 0.12, 0.07))
        add(p + '_v_gables', join(*gables).moved(o), (0.62, 0.55, 0.45))
        add(p + '_v_doors', join(*dark).moved(o), (0.10, 0.06, 0.04))
        add(p + '_v_windows', join(*glass).moved(o), (1.0, 0.72, 0.35))

    def _skyline(self, n=70, seed=0):
        """A city of towers across the far side (+Y), with window lights on the faces toward the camera."""
        g = np.random.default_rng(self.seed * 17 + seed)
        towers = []
        for k in range(n):
            a = math.radians(g.uniform(25, 155))
            r = g.uniform(170, 520)
            x, y = r * math.cos(a), r * math.sin(a)
            w, d = g.uniform(12, 30), g.uniform(12, 30)
            h = g.uniform(18, 70) * (1.6 if r < 260 else 1.0) * (1.8 if g.random() < 0.12 else 1.0)
            z0 = float(self.ground_z(x, y)) - 0.5
            towers.append(box(w, d, h, (x, y, z0 + h / 2)))
        p, o = self.prefix, self.origin
        tc = [np.tile(np.array((0.07, 0.075, 0.09)) * g.uniform(0.7, 1.4), (KS.nfaces(m), 1)) for m in towers]
        add(p + '_city', join(*towers).moved(o), np.concatenate(tc))

    def _sea_far(self):
        """A flat sea out to the horizon under the moving wave patch (below the deepest trough, so it never shows
        through), so the horizon stays unbroken wherever the camera looks."""
        n = 72
        a = np.linspace(0, 2 * math.pi, n + 1)[:-1]
        rim = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1) * SKY_R * 0.97
        v = np.vstack([[0, 0, 0], rim]) + [0, 0, -6.0]
        f = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
        add(self.prefix + '_seafar', M(v, f).moved(self.origin), SEA_COLS[self.time])

    def crowd(self, name, n, center=(0.0, 12.0), radius=6.0, palette='modern', arms_up=0.15, face=None, seed=0, spacing=0.75):
        """Adds a part `<prefix>_<name>`: n people standing on the ground in a loose group round local `center`,
        all facing local point `face` (default: the clearing's centre). arms_up: share with raised arms (signs,
        cheering). Returns their local (x, y, yaw) so a shot can put signs or torches in their hands."""
        g = np.random.default_rng(self.seed * 41 + seed)
        cx, cy = center
        fx, fy = (0.0, 0.0) if face is None else face
        pts, tries = [], 0
        while len(pts) < n and tries < n * 60:
            tries += 1
            a, rr = g.uniform(0, 2 * math.pi), radius * math.sqrt(g.random())
            x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
            if all(math.hypot(x - px, y - py) > spacing for px, py, _ in pts):
                pts.append((x, y, math.atan2(fx - x, -(fy - y)) + g.normal(0, 0.25)))
        ms, cs = [], []
        for k, (x, y, yaw) in enumerate(pts):
            m, c = person(self.seed * 100 + seed * 7 + k, g.random() < arms_up, palette)
            ms.append(m.rotated(rotz(yaw)).moved((x, y, float(self.ground_z(x, y)))))
            cs.append(c)
        add(self.prefix + '_' + name, join(*ms).moved(self.origin), np.concatenate(cs))
        return pts

    def _bolt(self):
        """A jagged fork of lightning far ahead and to the left (drawn only during a flash)."""
        g = np.random.default_rng(self.seed + 21)
        base = np.array([-70.0, 430.0, float(self.ground_z(-70, 430))])
        top = base + [40.0, 30.0, 300.0]

        def zigzag(a, b, n, wob):
            pts = [a + (b - a) * k / n for k in range(n + 1)]
            ln = np.linalg.norm(b - a) / n
            return np.array([p + (g.normal(0, wob * ln, 3) * [1, 0.5, 0.25] if 0 < k < n else 0) for k, p in enumerate(pts)])
        main = zigzag(top, base, 20, 0.45)
        parts = [KV.tube(main, 0.8, 4)]
        for k in (6, 11):
            end = main[k] + [g.choice([-1, 1]) * g.uniform(25, 45), g.uniform(-10, 10), -g.uniform(40, 70)]
            parts.append(KV.tube(zigzag(main[k], end, 8, 0.5), 0.45, 4))
        add(self.prefix + '_bolt', join(*parts).moved(self.origin), (1, 1, 1))

    # ---------------------------------------------------------------- build
    def build(self):
        """Adds this world's meshes to meshkit.PARTS (call it where the episode builds its sets)."""
        self._sky()
        if 'village' in self.features:
            self._village()
        if self.biome == 'ocean':
            self._sea_far()
        else:
            self._ground()
            self._ridges()
            self._growth()
        if 'skyline' in self.features:
            self._skyline()
        if 'lightning' in self.weather:
            self._bolt()
        return self.part_names()

    def part_names(self):
        p = self.prefix + '_'
        return [k for k in meshkit.PARTS if k.startswith(p)]

    # ---------------------------------------------------------------- per frame
    def flash(self, gt):
        """Lightning: 0..1 brightness at time gt (two quick flickers every few seconds), 0 without lightning."""
        if 'lightning' not in self.weather:
            return 0.0
        f = 0.0
        for s in self.flashes():
            d = gt - s
            if 0 <= d < 0.45:
                f = max(f, math.exp(-d * 9) + 0.7 * math.exp(-max(d - 0.18, 0) * 14) * (d > 0.18))
        return min(f, 1.0)

    def flashes(self):
        """Start times (s) of the lightning flashes."""
        g = np.random.default_rng(self.seed + 77)
        return np.cumsum(g.uniform(2.5, 6.0, 64)) - 1.5

    def items(self, gt=0.0, parts=None):
        """The world's static items (the sky and stars unlit, glowing windows and discs, everything else lit)."""
        fl = self.flash(gt)
        names = parts if parts is not None else (self.part_names() or self._expected())
        its = []
        for n in names:
            short = n[len(self.prefix) + 1:]
            if short in ('sky', 'stars', 'disc', 'earth', 'ridges'):
                te = 1.0 + 2.5 * fl if short == 'sky' else max(self.L['disc'][0]) if short == 'disc' else 1.0
                its.append((n, np.eye(4), dict(cast=False, mode=5, temit=te)))
            elif short == 'v_windows':
                on = 1.0 if self.time in ('dusk', 'night', 'storm') else 0.0
                its.append((n, np.eye(4), dict(cast=False, emit=tuple(np.array((1.0, 0.75, 0.4)) * 1.6 * on))))
            elif short == 'city':
                on = 1.0 if self.time in ('dusk', 'night', 'storm') else 0.0      # lowpoly-gl's window shader
                its.append((n, np.eye(4), dict(mode=1, wsc=(3.6, 3.2), temit=1.4 * on, seed=float(self.seed), spec=0.3)))
            elif short == 'bolt':
                if fl > 0.05:
                    its.append((n, np.eye(4), dict(cast=False, emit=(5.0 * fl, 5.0 * fl, 6.0 * fl))))
            elif short == 'seafar':
                its.append((n, np.eye(4), dict(spec=1.2, shin=60, cast=False)))
            elif short == 'ground':
                its.append((n, np.eye(4), dict(spec=0.3 if self.biome == 'snow' else 0.08, shin=12)))
            else:
                its.append((n, np.eye(4), dict(spec=0.1)))
        return its

    def _expected(self):
        """Part names when PARTS isn't filled in this process (shots loading a saved assets.npz)."""
        p = self.prefix + '_'
        n = ['sky'] + (['stars'] if self.L['stars'] else []) + (['disc'] if self.L['disc'] and self.L['sun'][0] > 0 else [])
        n += ['earth'] if self.time == 'space' else []
        if self.biome == 'ocean':
            n += ['seafar']
        else:
            n += ['ground', 'ridges']
            t = self.B.get('trees', {})
            n += (['trees'] if t.get('conifer') else []) + (['leafy'] if t.get('round') else [])
            n += [k for k in ('rocks', 'bushes', 'flowers', 'cacti', 'scrub') if self.B.get(k)]
        if 'village' in self.features:
            n += ['v_walls', 'v_roofs', 'v_gables', 'v_doors', 'v_windows']
        if 'skyline' in self.features:
            n += ['city']
        if 'lightning' in self.weather:
            n += ['bolt']
        return [p + k for k in n]

    def lights(self, focus, key=1.0, gt=0.0):
        """The sun or moon as a directional light (its shadows cover SHADOW_FOV round `focus`), a soft fill from the
        sky, and the lightning flash when there is one."""
        Lk = self.L
        focus = np.asarray(focus, float)
        d = self.sun if Lk['sun'][0] > 4 else _sun_dir(10, Lk['sun'][1])
        pos = focus + d * LIGHT_D
        kc, ke = Lk['key']
        fc, fe = Lk['fill']
        out = [dict(type='dir', pos=tuple(pos), dir=tuple(-d), col=kc, energy=ke * key, shadow=True, soft=2.0, sh_fov=SHADOW_FOV,
                    sh_near=LIGHT_D - 80, sh_far=LIGHT_D + 120, spec=0.6),
               dict(type='dir', dir=(0.3, -0.2, -0.9), col=fc, energy=fe * key, spec=0.0)]
        fl = self.flash(gt)
        if fl > 0.02:
            out.append(dict(type='dir', dir=(-0.4, -0.8, -0.45), col=(0.8, 0.86, 1.0), energy=2.2 * fl,
                            spec=0.05))     # a stronger highlight turns whole sea facets paper-white
        return out

    def env(self, gt=0.0):
        Lk = self.L
        (fc, fd, fh), (at, ab) = Lk['fog'], Lk['amb']
        if 'fog' in self.weather:
            fd = max(fd, 0.002) * 4.0
        if 'snow' in self.weather or 'rain' in self.weather:
            fd = max(fd, 0.002) * 1.8
        fl = self.flash(gt)
        at = tuple(np.array(at) * (1 + 3 * fl))
        return dict(amb_top=at, amb_bot=ab, fog_col=fc, fog_d=fd, fog_h=fh, bg=Lk['sky'][0][1])

    def post(self, **over):
        p = dict(self.L['post'])
        p.update(over)
        return p

    def dynamic(self, R, cam, gt):
        """Rebuilds this frame's moving meshes (the sea, snow, rain, dust) on renderer R; returns (items, adds)."""
        items, adds = [], []
        p = self.prefix
        eye = np.asarray(cam['eye'], float)
        tgt = np.asarray(cam['target'], float)
        fwd = (tgt - eye) / max(np.linalg.norm(tgt - eye), 1e-6)
        if self.biome == 'ocean':
            loc = eye - self.origin
            xs, ys = KV.ocean_grid(SEA_SIZE, SEA_N, (loc[0] + fwd[0] * SEA_SIZE * 0.35, loc[1] + fwd[1] * SEA_SIZE * 0.35))
            amp = 2.4 if self.time == 'storm' or 'rain' in self.weather else 1.0
            R.set_dynamic(p + '_sea', KV.ocean_mesh(xs, ys, gt, amp, SEA_COLS[self.time], self.origin))
            items.append((p + '_sea', np.eye(4), dict(spec=1.2, shin=60, cast=False)))
        centre = eye + fwd * 6.0
        if 'snow' in self.weather:
            P = self._drift(centre, (16, 16, 9), 340, (1.8, -0.8, -1.1), gt, 5)
            R.set_dynamic(p + '_snowfall', self._quads(P, eye, 0.03, 0.9))
            adds.append((p + '_snowfall', np.eye(4), dict(amode=2, col=(0.80, 0.86, 1.0), int=0.9)))
        if 'dust' in self.weather:
            P = self._drift(centre, (18, 18, 6), 220, (0.9, 0.3, 0.05), gt, 6)
            R.set_dynamic(p + '_dust', self._quads(P, eye, 0.022, 0.5))
            adds.append((p + '_dust', np.eye(4), dict(amode=2, col=(1.0, 0.75, 0.45), int=0.6)))
        if 'rain' in self.weather:
            P = self._drift(centre, (14, 14, 10), 420, (0.6, 0.2, -14.0), gt, 8)
            R.set_dynamic(p + '_rain', self._streaks(P, eye, np.array([0.03, 0.01, -0.7]), 0.012))
            adds.append((p + '_rain', np.eye(4), dict(amode=2, col=(0.65, 0.72, 0.85), int=0.55)))
        return items, adds

    def frame(self, cam, items=(), focus=None, gt=0.0, R=None, post=None, lights=(), adds=(), key=1.0):
        """A finished frame for the conspiracy-kit Episode engine: dict(items, cam, lights, env, adds, post)."""
        if R is None:
            import kit_shots
            R = kit_shots.GLOBAL['R']
        focus = self.at(0, 0, 1.0) if focus is None else np.asarray(focus, float)
        d_items, d_adds = self.dynamic(R, cam, gt)
        cam = dict(cam)
        cam.setdefault('far', SKY_R * 1.6)
        have = getattr(R, 'meshes', None)
        mine = [it for it in self.items(gt) if have is None or it[0] in have]
        return dict(items=mine + d_items + list(items), cam=cam, lights=self.lights(focus, key, gt) + list(lights),
                    env=self.env(gt), adds=d_adds + list(adds), post=self.post(**(post or {})))

    # ---------------------------------------------------------------- particles
    def _drift(self, centre, extent, n, vel, gt, seed):
        g = np.random.default_rng(self.seed + seed)
        base = g.random((n, 3))
        ex = np.asarray(extent, float)
        u = (base + np.asarray(vel, float)[None] * gt / ex[None]) % 1.0
        P = np.asarray(centre, float)[None] + (u - 0.5) * ex[None]
        P[:, 0] += 0.12 * np.sin(gt * 1.7 + base[:, 1] * 20)
        return P

    @staticmethod
    def _quads(P, eye, s, bright):
        f = P - eye
        dist = np.linalg.norm(f, axis=1, keepdims=True)
        f = f / np.maximum(dist, 1e-9)
        xs = np.cross(f, (0, 0, 1.0))
        xs /= np.maximum(np.linalg.norm(xs, axis=1, keepdims=True), 1e-6)
        zs = np.cross(xs, f)
        s = np.full((len(P), 1), s)
        c0, c1, c2, c3 = P - xs * s - zs * s, P + xs * s - zs * s, P + xs * s + zs * s, P - xs * s + zs * s
        tri = np.stack([c0, c1, c2, c0, c2, c3], 1).reshape(-1, 3)
        fade = np.clip((dist[:, 0] - 0.4) / 0.6, 0, 1) * bright
        col = np.repeat(fade[:, None] * np.ones((1, 3)), 6, 0)
        uv = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]], np.float32), (len(P), 1))
        return dict(pos=tri.astype(np.float32), nrm=np.zeros_like(tri, np.float32), uv=uv, col=col.astype(np.float32))

    @staticmethod
    def _streaks(P, eye, v, w):
        a, b = P, P + v[None]
        f = (a + b) / 2 - eye
        side = np.cross(f, v[None])
        side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
        side *= w
        tri = np.stack([a - side, a + side, b + side, a - side, b + side, b - side], 1).reshape(-1, 3)
        dist = np.linalg.norm(f, axis=1)
        fade = np.clip((dist - 2.5) / 2.0, 0, 1)          # a drop right by the lens would streak across the frame
        col = np.repeat(fade[:, None] * np.ones((1, 3)), 6, 0)
        uv = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]], np.float32), (len(P), 1))
        return dict(pos=tri.astype(np.float32), nrm=np.zeros_like(tri, np.float32), uv=uv, col=col.astype(np.float32))
