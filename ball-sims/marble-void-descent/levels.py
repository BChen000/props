"""The rooms of the void, top to bottom. Each function builds one Level (set, marbles, look, camera)."""
import math

import numpy as np

from kit import BLACK, GOLD, HERO_R, R, RAINBOW, UP, WHITE, WOOD, X_, Y_, Level, ramp, v


def look(p, q):
    d = np.asarray(q, float) - np.asarray(p, float)
    return math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))


aim = look


def cam(L, *keys):
    """keys: (t, pos, target) or (t, pos, (yaw, pitch)) and an optional roll. Yaw is unwrapped from key to key."""
    out = []
    for k in keys:
        yp = look(k[1], k[2]) if len(k[2]) == 3 else k[2]
        yaw, pitch = yp
        if out:
            yaw = out[-1][2] + (yaw - out[-1][2] + 180) % 360 - 180
        out.append((k[0], tuple(k[1]), yaw, pitch, k[3] if len(k) > 3 else 0.0))
    L.cam = out


PASTEL = [(255, 150, 170), (255, 190, 130), (255, 225, 130), (150, 225, 160), (140, 215, 235), (150, 170, 250), (205, 160, 245), (255, 160, 215)]


NEON = [(255, 40, 200), (60, 255, 80), (0, 230, 255), (255, 240, 40), (255, 120, 20), (170, 60, 255), (255, 50, 70), (40, 110, 255)]
CANDY = [(255, 90, 120), (255, 150, 60), (255, 220, 70), (90, 215, 150), (80, 190, 250), (185, 110, 250), (255, 255, 250), (255, 120, 200)]


# ---------------------------------------------------------------- 1. the teal stairs (the Short's room, wider)
def stairs(loop=False, drop=False):
    """drop: the livestream's first room, where the gold marble falls in from above instead of coming out of its own door."""
    L = Level("loop" if loop else "stairs_drop" if drop else "stairs", 3.4, 2.6, seed=DROP_SEED if drop else 11)
    L.ztop = 6.5; L.look.update(sky=(9, 8.9, 8.7), topb=1.2)
    L.zb0, L.zb1 = -20.0, 6.5
    L.lp = [(8, 1.0), (-13.5, 1.0), (-21.0, 0.0)]
    L.palette("rainbow", RAINBOW)
    zt = L.landing(-3.4, -2.1, 1.6, 2.6, 0.0, "+x", rails=("S",))
    L.door("N", -2.72, zt(-2.72, 2.6), "rainbow", t=2.9 if drop else 0.35, dur=5.6, burst=190, rate=105, speed=2.2, kill=-40)
    L.flight((-2.1, 2.1, 0), X_, -Y_, 14)
    L.landing(1.75, 3.4, 1.2, 2.6, -3.1, "-y")
    L.flight((2.75, 1.2, -3.1), -Y_, -X_, 9, w=1.2)
    zt = L.landing(1.9, 3.4, -2.6, -1.2, -5.35, "-x")
    L.door("E", -1.9, zt(3.4, -1.9), "rainbow", t=6.4 if drop else 3.3, dur=5.0, burst=170, rate=85, speed=1.8, kill=-40)
    L.flight((1.9, -2.0, -5.35), -X_, Y_, 14, w=1.1)
    L.landing(-3.4, -1.75, -2.6, -1.2, -8.45, "+y")
    L.flight((-2.75, -1.2, -8.45), Y_, X_, 8, w=1.2)
    if loop: return stairs_loop(L)
    if drop: return stairs_drop_in(L)
    # the gold marble's own door and diving board
    zb = -11.9
    L.door("W", -0.2, zb, None, t=13.6, w=0.8, h=1.5, depth=0.8, casing=GOLD); L.doors[-1]["dur"] = 6
    L.plank((-3.45, -0.2, zb), (-1.25, -0.2, zb - 0.2), 0.62, T=0.07, col=GOLD, lips=(1, -1), lip_h=0.07, lipcol=WHITE)
    L.emit((-3.75, -0.2, zb + HERO_R + 0.01), (-3.75, -0.2, zb + HERO_R + 0.01), (1.0, 0, 0), (0, 0, 0), 14.1, 0.05, 40, 40, "gold", r=HERO_R, nmax=1, hero=1)
    L.airlo = (-16.0, 1.5)
    stair_clouds(L)
    L.enter = None
    L.dur = 30
    L.exit_z, L.exit_ease, L.exit_len = -12.6, 1.3, 3.0
    cam(L, (0.0, (-1.3, -1.2, 1.25), (-2.5, 2.4, 0.85)),
        (1.6, (-0.6, -1.5, 1.0), (-1.7, 2.3, 0.0)),
        (3.6, (0.7, -1.6, -0.3), (1.0, 2.0, -1.5)),
        (5.6, (0.2, -1.5, -1.7), (2.6, 1.0, -3.0)),
        (7.6, (-0.7, 0.4, -3.2), (2.2, -1.7, -5.2)),
        (9.4, (-0.4, 0.9, -4.6), (-0.4, -1.0, -8.2)),
        (11.2, (0.1, 0.3, -6.2), (-1.0, 0.0, -12.0)),
        (13.2, (0.5, 0.0, -9.6), (-2.6, -0.2, -11.4)),
        (14.8, (0.1, -1.5, -11.1), (-2.9, -0.15, -11.4)),
        (16.2, (-0.5, -1.7, -11.3), (-1.8, -0.2, -11.8)),
        (19.0, (-0.6, -1.5, -11.1), (-1.2, -0.2, -12.1)),
        (30.0, (-0.6, -1.5, -11.1), (-1.2, -0.2, -12.1)))
    return L


def stair_clouds(L):
    for w, u, z, s in (("N", 0.4, 3.3, 0.8), ("N", 2.3, 2.0, 0.62), ("E", 1.2, 1.4, 0.72), ("E", -1.0, 3.2, 0.85), ("W", 0.4, 2.6, 0.8), ("W", -1.4, 4.4, 0.6),
                       ("S", -1.2, 2.2, 0.85), ("S", 1.5, 3.8, 0.65), ("E", 0.0, -1.9, 0.7), ("N", -0.9, -3.3, 0.8), ("W", 0.5, -3.6, 0.85), ("S", -0.4, -3.2, 0.75),
                       ("W", -0.9, -6.3, 0.66), ("N", 1.4, -6.5, 0.78), ("N", -1.6, -8.6, 0.7), ("E", 0.6, -8.4, 0.72), ("S", 1.2, -9.6, 0.7), ("N", 0.4, -12.2, 0.75),
                       ("E", -0.8, -12.4, 0.66), ("S", -1.4, -13.2, 0.7), ("W", 1.5, -13.2, 0.6)):
        L.decal("cloud", w, u, z, s)


# ---------------------------------------------------------------- 12. and round again: the first room, falling past
def stairs_loop(L):
    L.ztop = 400.0; L.look.update(sky=(0, 0, 0), topb=0)
    L.lp = [(14, 0.0), (8, 1.0), (-13.5, 1.0), (-21.0, 0.0)]; L.zb0, L.zb1 = -20.0, 13.0
    P = L.preroll = 6.5
    stair_clouds(L)
    L.drop_hero(0.45, 0.1, 17.5, vz=-3.4, t=P)
    L.herodrag = 9.81 / 3.4; L.lane = (0.1, 0.1, 2.0)
    L.emit((-2.4, -2.0, -21.5), (2.4, 2.0, -19.0), (0, 0, -6), (0.1, 0.1, 0.4), P + 12.2, 11.0, 13, 13, "rainbow", tburst=11, kill=-140)      # company for the last fall
    L.airlo = (-16.0, 1.5)
    L.dur = 22.0; L.exit_z = None; L.enter = None
    cam(L, (0, (0, 0, 10.5), (90, -89)), (30, (0, 0, 10.5), (90, -89)))

    def fly(C, t, pos, yaw, pitch, roll):
        from make_video import pchip
        h = C.hero(t)
        k = [(0, 1.55, -89, 90), (3.2, 1.55, -84, 92), (5.4, 1.7, -32, 60), (8.0, 1.6, -4, -50), (10.2, 1.5, -45, -150), (12.4, 1.55, -72, -200), (16.5, 1.7, -52, -250), (22.5, 1.9, -40, -300)]
        ts = [q[0] for q in k]; dist, pt, yw = (pchip(ts, [q[j] for q in k], t) for j in (1, 2, 3))
        y, q = math.radians(yw), math.radians(pt)
        return h - dist * np.array([math.cos(q) * math.cos(y), math.cos(q) * math.sin(y), math.sin(q)]), yw, pt, 0.0
    L.cam_fn = fly
    return L


def loop():
    return stairs(loop=True)


# ---------------------------------------------------------------- the first room of the livestream loop: the bottom falls into it
DROP_SEED, HDRAG = 8, 3.0


def stairs_drop_in(L):
    L.ztop = 400.0; L.look.update(sky=(0, 0, 0), topb=0)
    L.lp = [(11, 0.0), (5.5, 1.0), (-11.5, 1.0), (-17.0, 0.0)]; L.zb0, L.zb1 = -20.0, 10.0
    stair_clouds(L)
    L.drop_hero(-2.72, 2.08, 9.0, vz=-4, friends="rainbow", spread=0.35); L.herodrag = HDRAG      # thick air for the gold marble, so it rolls with the crowd instead of bouncing down past it
    L.airhi, L.airlo = (2.6, 1.7), (-13.0, 1.5)
    L.guide((-1.0, 2.1, -0.6), (1.2, 2.1, -1.9), (2.75, 1.6, -3.0), (2.75, 0.0, -3.8), (2.6, -1.7, -5.2), (0.9, -2.0, -5.9), (-1.2, -2.0, -7.2), (-2.75, -1.6, -8.4), (-2.75, 0.3, -9.4), rad=0.5, acc=1.9)
    L.dur = 34; L.exit_z = -11.0
    cam(L, (0.0, (-0.7, -0.6, 2.0), (-2.6, 2.0, 0.5)), (3.4, (-0.3, -0.9, 1.4), (-2.1, 2.1, 0.1)), (40, (-0.3, -0.9, 1.4), (-2.1, 2.1, 0.1)))

    def fly(C, t, pos, yaw, pitch, roll):       # across the shaft from the gold marble, and round with it
        from make_video import ease
        h = C.soft(t); p = np.array([-0.40 * h[0], -0.45 * h[1], h[2] + 1.05]); q = np.array([h[0], h[1], h[2] - 0.15])
        y2, p2 = aim(p, q); w = ease((t - 3.4) / 2.4)
        return pos * (1 - w) + p * w, yaw + ((y2 - yaw + 180) % 360 - 180) * w, pitch * (1 - w) + p2 * w, 0
    L.cam_fn = fly
    return L


def stairs_drop():
    return stairs(drop=True)


# ---------------------------------------------------------------- 2. the rainbow spiral
def spiral():
    L = Level("spiral", 3.3, 2.7, seed=6)
    L.look.update(wall=(206, 186, 250), wall2=(250, 190, 222), wallz=(4.0, -12.0), ambtint=(1.0, 0.95, 1.0))
    L.lp = [(13, 0.0), (6.5, 1.0), (-11.5, 1.0), (-19, 0.0)]; L.zb0, L.zb1 = -20, 12
    L.palette("rainbow", RAINBOW); L.palette("pastel", PASTEL)
    n = 46
    L.spiral(0, 0, 0.0, n, 200, 24, 0.20, 1.75, [RAINBOW[k % 8] for k in range(n)], tilt=5.0, railcol=(250, 250, 250))
    zt = L.landing(-3.3, -1.3, -0.62, 0.9, 0.22, "+x", rails=("N", "S"), mat="gloss", col=WHITE, board=WHITE, railcol=(250, 250, 250))
    L.door("W", 0.15, zt(-3.3, 0.15), "pastel", t=3.4, dur=12.0, burst=150, rate=80, speed=1.7, kill=-45, w=1.1)
    L.drop_hero(-2.3, 0.1, 13.5, vz=-5, friends="rainbow")
    L.airhi, L.airlo = (3.0, 1.7), (-13.5, 1.5)
    for k in range(26):
        w = "NESW"[k % 4]; U = 2.2 if w in "EW" else 2.8
        z = 5.2 - k * 0.72; u = U * math.sin(k * 2.399)
        L.decal("heart" if k % 3 else "star", w, u, z, 0.5 + 0.16 * math.sin(k * 1.7), col=((255, 236, 246), (255, 220, 120), (255, 160, 205))[k % 3])
    L.dur = 34
    L.exit_z = -10.4
    cam(L, (0.0, (-1.0, -1.6, 2.6), (-2.2, 0.1, 0.4)), (3.0, (-0.4, -2.2, 2.0), (-2.1, 0.1, 0.5)), (34.0, (-0.4, -2.2, 2.0), (-2.1, 0.1, 0.5)))

    def fly(C, t, pos, yaw, pitch, roll):     # circle the stairs along with the gold marble, a quarter turn behind it
        h = C.soft(t); a = math.atan2(h[1], h[0]) if math.hypot(h[0], h[1]) > 0.3 else -2.5
        if not hasattr(C, "_ang"):
            s = C.slow; C._ang = np.unwrap(np.arctan2(s[:, 1], s[:, 0]))
        a = float(np.interp(t * 30, np.arange(len(C._ang)), C._ang))
        b = a + math.radians(62)
        p = np.array([2.75 * math.cos(b), 2.35 * math.sin(b), h[2] + 1.35 + 0.35 * math.sin(t * 0.5)])
        q = np.array([0.55 * h[0], 0.55 * h[1], h[2] - 0.15])
        y2, p2 = aim(p, q)
        from make_video import ease
        w = ease((t - 5.0) / 3.8)
        dy = (y2 - yaw + 180) % 360 - 180
        if not hasattr(C, "_ly"): C._ly = {}
        return pos * (1 - w) + p * w, yaw + dy * w, pitch * (1 - w) + p2 * w, 0
    L.cam_fn = fly
    return L


# ---------------------------------------------------------------- 3. the crossing: four doors, four colours, one funnel
def crossing():
    L = Level("crossing", 4.2, 2.9, seed=3)
    L.look.update(wall=(255, 205, 178), wall2=(255, 168, 178), wallz=(2, -13), ambtint=(1.0, 0.96, 0.92), amb=0.78)
    L.lp = [(13, 0.0), (7, 1.0), (-11, 1.0), (-18, 0.0)]; L.zb0, L.zb1 = -19, 12
    cream = (255, 246, 232)
    T = dict(E=[(235, 40, 60), (255, 90, 110), (255, 130, 150), (205, 20, 60)], W=[(40, 120, 245), (80, 170, 255), (20, 80, 215), (130, 205, 255)],
             N=[(150, 70, 240), (190, 125, 255), (120, 50, 215), (215, 170, 255)], S=[(50, 195, 90), (110, 225, 120), (20, 160, 90), (170, 240, 150)])
    for k in "EWNS": L.palette(k, T[k])
    L.palette("pastel", PASTEL)
    hole, zf = 0.5, -2.7
    L.funnel(0, 0, zf, hole, 1.95, 1.75, 31, cream, col2=(255, 236, 214))
    g = L.mover("slide", (0, 0, 0), X_, (1.25, 11.2, 0.45))
    L.aabox(-hole - 0.06, hole + 0.06, -hole - 0.06, hole + 0.06, zf - 0.17, zf - 0.11, "gloss", (255, 120, 150), mv=g)
    kw = dict(mat="gloss", board=WHITE, railcol=(250, 250, 250))
    for sx, w in ((1, "E"), (-1, "W")):
        x0, x1 = sorted((sx * 4.2, sx * 3.2)); c = T[w][0]
        zt = L.landing(x0, x1, -0.62, 0.62, 0.0, "-x" if sx > 0 else "+x", rails=("N", "S"), col=c, **kw)
        L.door(w, 0.0, zt(sx * 4.2, 0), w, t=3.0, dur=7.6, burst=90, rate=30, speed=1.6, kill=-40)
        L.flight((sx * 3.2, 0, 0), -sx * X_, Y_, 5, w=1.2, rise=0.2, cols=(T[w][0], T[w][1]), sides=(1, -1), mat="gloss", board=WHITE, railcol=(250, 250, 250))
    for sy, w in ((1, "N"), (-1, "S")):
        y0, y1 = sorted((sy * 2.9, sy * 1.85)); c = T[w][0]
        zt = L.landing(-0.62, 0.62, y0, y1, -0.75, "-y" if sy > 0 else "+y", rails=("E", "W"), col=c, tilt=9.0, **kw)
        L.door(w, 0.0, zt(0, sy * 2.9), w, t=3.4, dur=7.2, burst=90, rate=30, speed=1.6, kill=-40)
    # below: a roof that throws the marbles to all sides and a funnel as wide as the shaft
    L.funnel(0, 0, -4.9, 0.0, 1.5, 1.2, -33, (255, 120, 150), col2=(255, 190, 90))
    L.funnel(0, 0, -9.6, 0.55, 4.2, 2.9, 27, cream, col2=(255, 236, 214), T=0.12)
    g2 = L.mover("slide", (0, 0, 0), X_, (1.35, 20.6, 0.45))
    L.aabox(-0.62, 0.62, -0.62, 0.62, -9.79, -9.73, "gloss", (255, 120, 150), mv=g2)
    L.drop_hero(0.12, 0.05, 13.0, vz=-5, friends="pastel", spread=0.8)
    L.airhi, L.airlo = (2.0, 1.7), (-11.5, 1.5)
    for k in range(34):
        w = "NESW"[k % 4]; U = 2.3 if w in "EW" else 3.5; z = 5.6 - k * 0.46; u = U * math.sin(k * 2.2 + 0.6)
        if abs(u) < 0.95 and -1.2 < z < 2.6: u += 1.5 * (1 if u >= 0 else -1)
        L.decal("heart", w, u, z, 0.42 + 0.16 * math.sin(k * 1.9), col=((255, 250, 244), (255, 120, 140), (255, 225, 200))[k % 3])
    L.dur = 32; L.exit_z = -10.4
    L.guide((0, 0, -9.6), rad=0.05, acc=1.2)
    cam(L, (0.0, (0.0, 0.0, 3.4), (90, -89)), (3.0, (0.0, 0.0, 3.1), (90, -89)), (10.6, (0.0, 0.0, 1.7), (126, -89)), (12.2, (0.0, 0.0, 0.6), (134, -89)),
        (13.6, (0.0, 0.0, -1.6), (142, -88)), (14.6, (-0.15, 0.0, -3.4), (150, -80)), (15.8, (-1.9, 1.1, -4.3), (-30, -66)), (17.2, (-2.7, 1.6, -5.2), (-32, -58)),
        (20.4, (-2.5, 1.7, -5.9), (-34, -62)), (22.2, (-1.2, 0.8, -6.6), (-34, -74)), (30.0, (-1.2, 0.8, -6.6), (-34, -74)))
    return L


# ---------------------------------------------------------------- 4. the drum pads: every row bounces in step
HOP = 0.8                # seconds from pad to pad (two beats)
def bounce(pads_only=None):
    L = Level("bounce", 3.6, 3.5, seed=2)
    L.look.update(wall=(150, 205, 255), wall2=(215, 235, 255), wallz=(3, -14), ambtint=(0.95, 0.98, 1.0), amb=0.68)
    L.lp = [(13, 0.0), (7, 1.0), (-19, 1.0), (-26, 0.0)]; L.zb0, L.zb1 = -27, 12
    L.palette("rainbow", RAINBOW); L.bouncy = 0.56
    for i, c in enumerate(RAINBOW): L.palette("c%d" % i, [c])
    L.airhi, L.airlo = (0.35, 1.7), (-20.0, 1.5)
    L.sync = dict(x0=-2.75, y0=1.75, z0=13.6, vz=-5.75, t0=0.0)
    s = L.sync
    L.drop_hero(s["x0"], s["y0"], s["z0"], vz=s["vz"])
    pads = pads_only if pads_only is not None else bounce_pads()
    for k, (x, z, th) in enumerate(pads):
        c = RAINBOW[k % 8]; n = np.array([math.sin(th), 0, math.cos(th)]); tx = np.array([math.cos(th), 0, -math.sin(th)])
        top = np.array([x, s["y0"], z]) - n * HERO_R
        L.box(top - n * 0.05, tx, Y_, n, (0.36, 1.12, 0.05), "bouncy", c)
        L.box(top - n * 0.135, tx, Y_, n, (0.30, 1.06, 0.035), "gloss", WHITE)
        L.cap(top - n * 0.17, v(x * 0.9, s["y0"], z - 0.75) if 0 else top - n * 0.17 + v(0, 3.5 - s["y0"], -0.35), 0.035, "gloss", WHITE)
    if pads_only is None:
        t0 = 0.8
        for j, o in enumerate((-0.94, -0.62, -0.30, 0.30, 0.62, 0.94)):
            y = s["y0"] + o
            L.emit((s["x0"], y, s["z0"]), (s["x0"], y, s["z0"]), (0, 0, s["vz"]), (0, 0, 0), t0, 60, 1 / 0.4, 1 / 0.4, "rainbow", tburst=60, kill=-60)
        def rows(out, m):
            from kit import srgb_lin
            i = np.nonzero(m[:, 4] > 0)[0]
            for q, a in enumerate(i): out[a, :3] = srgb_lin(RAINBOW[(q // 6) % 8])
        L.recolor = rows
    for k in range(26):
        w = "NESW"[k % 4]; U = 2.8 if w in "EW" else 3.0; z = 5.6 - k * 1.05; u = U * math.sin(k * 2.399 + 1)
        L.decal("cloud", w, u, z, 0.7 + 0.2 * math.sin(k * 1.7))
    L.dur = 30; L.exit_z = -19.2
    L.enter = (1.7, 1.4)

    cam(L, (0.0, (-0.9, -2.4, 2.0), (-2.2, 1.7, 0.0)), (30.0, (-0.9, -2.4, 2.0), (-2.2, 1.7, 0.0)))

    def fly(C, t, pos, yaw, pitch, roll):
        from make_video import ease
        h = C.soft(t)
        p = np.array([0.40 * h[0] - 0.5 * math.sin(t * 0.45), -3.0, h[2] + 1.5]); q = np.array([0.45 * h[0], 1.8, h[2] - 0.2])
        y2, p2 = aim(p, q); w = ease((t - 2.6) / 2.2)
        return pos * (1 - w) + p * w, yaw + ((y2 - yaw + 180) % 360 - 180) * w, pitch * (1 - w) + p2 * w, 0
    L.cam_fn = fly
    return L


def bounce_pads(n=20):
    """Puts each pad exactly where the gold marble is HOP seconds after the last one, so every row lands on the beat.
    Each pad is found by running the real physics with the pads so far; the result is kept in bounce_pads.json."""
    import json, os
    import make_video as M
    path = os.path.join(M.HERE, "bounce_pads.json")
    if os.path.exists(path):
        return [tuple(p) for p in json.load(open(path))]
    pads, M_FPS = [], 480
    dr = 1
    t_hit = None
    M.compile_all()
    for k in range(n):
        L = bounce(pads_only=pads); L.name = "bounce_fit"; d = M.D(L); L.write_scene(d + "/scene.txt")
        T = np.arange(0, 2.6 + HOP * (k + 1), 1 / M_FPS); T.tofile(d + "/times.bin")
        p = M.PHYS
        M.sh([M.BUILD + "/sim", d + "/scene.txt", d, d + "/times.bin"] + [str(p[q]) for q in ("dt", "k", "e_wood", "e_ball", "e_wall", "mu_wood", "mu_ball", "mu_metal", "gamma_t", "roll_damp")] + ["1"], stderr=-3)
        raw = np.fromfile(d + "/pos_raw.bin", np.uint8); fr = raw.reshape(len(T), -1)[:, 4:16].copy().view(np.float32) if len(raw) == 16 * len(T) else None
        if fr is None:      # the first record can be empty
            import struct
            o, out = 0, []
            while o < len(raw):
                c = struct.unpack_from("<i", raw, o)[0]; o += 4; out.append(raw[o:o + 12].copy().view(np.float32) if c else np.full(3, np.nan, np.float32)); o += 12 * c
            fr = np.array(out)
        if k == 0:
            i = np.nonzero(fr[:, 2] < 0.0)[0][0]; t_hit = T[i]
        else:
            t_hit += HOP; i = int(round(t_hit * M_FPS))
        x, z = float(fr[i, 0]), float(fr[i, 2]); vel = (fr[i] - fr[i - 3]) * M_FPS / 3
        if abs(x + 1.25 * dr) > 2.75: dr = -dr
        want = 1.72 * dr
        best = min(((abs((vel[0] - 1.56 * (vel[0] * math.sin(a) + vel[2] * math.cos(a)) * math.sin(a)) - want), a) for a in np.linspace(-0.7, 0.7, 1401)))[1]
        pads.append((x, z, float(best)))
    json.dump([[round(q, 5) for q in p] for p in pads] + [], open(path, "w"))
    json.dump(dict(t_first=float(t_hit - HOP * (n - 1)), hop=HOP), open(path.replace("pads", "time"), "w"))
    return pads


# ---------------------------------------------------------------- 5. night: the marbles are the only lamps
def glow():
    L = Level("glow", 4.1, 2.4, seed=9)
    L.look.update(wall=(58, 60, 128), wall2=(92, 44, 128), wallz=(3, -13), ambtint=(0.6, 0.7, 1.0), key=0.20, amb=0.10, glowk=1.7, exposure=1.25, bloom=0.6, mmin=0.35)
    L.lp = [(13, 0.0), (7, 1.0), (-13.5, 1.0), (-20, 0.0)]; L.zb0, L.zb1 = -21, 12
    L.palette("neon", NEON, emis=1.15); L.palette("rainbow", RAINBOW)
    dark = [(84, 76, 150), (70, 70, 140)]; z = 0.0; kw = dict(w=1.08, mat="gloss", cols=dark, under=(60, 56, 110), railcol=(160, 160, 220))
    board = [(255, 70, 190), (70, 220, 255), (255, 210, 70), (120, 255, 140), (190, 110, 255)]
    n, run, rise = 16, 0.30, 0.115
    B, F = 1.84, 0.70                       # the back lane and the front lane
    lkw = dict(mat="gloss", col=dark[0], board=(90, 84, 160), railcol=(160, 160, 220), tilt=6.0)
    L.landing(-4.1, -2.4, 1.3, 2.4, 0.0, "+x", rails=("S",), **lkw)
    L.door("W", B, 0.18, "neon", t=0.7, dur=21.0, burst=130, rate=56, speed=1.6, kill=-45)
    for k in range(5):
        s = 1 if k % 2 == 0 else -1; y = B if k % 2 == 0 else F
        e = L.flight((-2.4 * s, y, z), s * X_, -s * Y_, n, sides=(1, -1) if k % 2 else (s,), rise=rise, run=run, board=board[k % 5], **kw)
        if k < 4:
            xa, xb = sorted((s * 2.15, s * 4.1)); z1 = e[2] - 0.30; z2 = z1 - 0.30
            if y == B:      # the back half leans to the front, the front half leans to the next flight
                L.landing(xa, xb, 1.27, 2.4, z1, "-y", **lkw)
                L.landing(*sorted((s * 2.4, s * 4.1)), 0.13, 1.27, z2, "-x" if s > 0 else "+x", rails=("S",), **lkw)
            else:
                L.landing(xa, xb, 0.13, 1.27, z1, "+y", rails=("S",), **lkw)
                L.landing(*sorted((s * 2.4, s * 4.1)), 1.27, 2.4, z2, "-x" if s > 0 else "+x", **lkw)
            z = z2
    L.drop_hero(-3.2, 1.85, 13.0, vz=-5, friends="rainbow", spread=0.4)
    L.airhi, L.airlo = (2.6, 1.7), (-13.5, 1.5)
    L.guide((1.2, 0.7, -2.9), (-1.2, 1.84, -5.35), (1.2, 0.7, -7.8), (-1.2, 1.84, -10.2), rad=0.5, acc=1.9)
    rng = np.random.default_rng(4)
    for k in range(70):
        w = "NESW"[k % 4]; U = 2.2 if w in "EW" else 3.9
        L.decal("star", w, rng.uniform(-U, U), rng.uniform(-15, 7.5), rng.uniform(0.10, 0.26), col=((255, 240, 180), (200, 220, 255))[k % 2], e=0.9)
    L.decal("moon", "N", 1.6, 2.6, 1.5, col=(255, 244, 205), e=1.0); L.decal("moon", "S", -1.0, -6.0, 1.2, col=(255, 244, 205), e=1.0)
    L.dur = 40; L.exit_z = -12.2
    cam(L, (0.0, (-2.0, -1.5, 2.2), (-3.2, 1.3, 0.4)), (3.6, (-1.5, -1.9, 1.5), (-2.4, 1.3, 0.1)), (40, (-1.5, -1.9, 1.5), (-2.4, 1.3, 0.1)))

    def fly(C, t, pos, yaw, pitch, roll):
        from make_video import ease
        h = C.soft(t)
        p = np.array([0.45 * h[0] + 0.5 * math.sin(t * 0.33), -2.05, h[2] + 1.15]); q = np.array([0.70 * h[0], 1.2, h[2] - 0.35])
        y2, p2 = aim(p, q); w = ease((t - 4.0) / 3.0)
        return pos * (1 - w) + p * w, yaw + ((y2 - yaw + 180) % 360 - 180) * w, pitch * (1 - w) + p2 * w, 0
    L.cam_fn = fly
    return L


# ---------------------------------------------------------------- 6. the slide, ridden with the gold marble
def slide():
    L = Level("slide", 4.0, 3.0, seed=18)
    L.look.update(wall=(196, 244, 196), wall2=(150, 226, 200), wallz=(3, -12), ambtint=(0.97, 1.0, 0.96), amb=0.80)
    L.lp = [(13, 0.0), (7, 1.0), (-11.5, 1.0), (-18, 0.0)]; L.zb0, L.zb1 = -19, 12
    L.palette("candy", CANDY); L.palette("neon", NEON)
    # the centre line: a straight start, then loops round the shaft that tighten and open again
    P, th, z = [], math.radians(90), 0.0
    for q in np.arange(-3.98, 0, 0.05): P.append((q, 2.15, z)); z -= 0.05 * math.tan(math.radians(11))
    turns = 3.25; N = 2600
    for i in range(N):
        u = i / N; f = 1 - 0.42 * math.sin(math.pi * min(max((u - 0.28) / 0.42, 0), 1)) ** 2
        a = th - 2 * math.pi * turns * u; p = (3.1 * f * math.cos(a), 2.15 * f * math.sin(a))
        ds = math.hypot(p[0] - P[-1][0], p[1] - P[-1][1]); slope = 10.5 + 7.0 * math.sin(u * 34.0) * (0.3 + 0.7 * u) + 4 * (1 - f)
        z -= ds * math.tan(math.radians(slope)); P.append((*p, z))
    d0 = np.array(P[-1]) - np.array(P[-30]); d0 /= np.linalg.norm(d0)
    for k in range(30): P.append(tuple(np.array(P[-1]) + d0 * 0.04))
    P = np.array(P); s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = int(s_[-1] / 0.30); g = np.linspace(0, s_[-1], n + 1); C = np.stack([np.interp(g, s_, P[:, j]) for j in range(3)], 1); L.path = C
    red, wht, pink = (240, 60, 90), (255, 252, 248), (255, 168, 190)
    for k in range(n):
        a, b = C[k], C[k + 1]; t = (b - a) / np.linalg.norm(b - a); l = np.cross(UP, t); l /= np.linalg.norm(l)
        t0 = C[max(k - 2, 0)] - C[max(k - 3, 0)]; t1 = C[min(k + 4, n)] - C[min(k + 3, n)]
        turn = math.atan2(t0[0] * t1[1] - t0[1] * t1[0], t0[0] * t1[0] + t0[1] * t1[1]) / 1.8 if 3 <= k < n - 4 else 0
        bank = max(-0.55, min(0.55, -0.9 * turn * 3.4 ** 2 / 9.81))          # leans into the curve
        c, si = math.cos(bank), math.sin(bank); nn = np.cross(t, l); l, nn = l * c + nn * si, nn * c - l * si
        L_ = np.linalg.norm(b - a) / 2 + 0.018; m = (a + b) / 2
        L.box(m - nn * 0.03, l, t, nn, (0.17, L_, 0.03), "gloss", red if (k // 4) % 2 else wht)
        for sg in (1, -1):
            q = math.radians(47); ls = l * sg * math.cos(q) + nn * math.sin(q); ns = nn * math.cos(q) - l * sg * math.sin(q)
            L.box(m + l * sg * 0.165 + ls * 0.17 - ns * 0.03, ls, t, ns, (0.18, L_ + 0.012, 0.03), "gloss", pink if (k // 4) % 2 else wht)
        if k % 14 == 7:            # posts to the wall
            e = m - nn * 0.06; w = np.array([math.copysign(4.0, e[0]), e[1], e[2] - 0.35]) if abs(e[0]) / 4.0 > abs(e[1]) / 3.0 else np.array([e[0], math.copysign(3.0, e[1]), e[2] - 0.35])
            L.cap(e, w, 0.035, "gloss", WHITE)
    L.door("W", 2.15, 0.03, "candy", t=0.5, dur=20, burst=60, rate=17, tburst=0.9, speed=2.4, kill=-45, w=0.62, h=1.5, fill=0.3)
    L.drop_hero(-2.6, 2.15, 13.4, vz=-5, friends="neon", nf=6, spread=0.25)
    L.airhi, L.airlo = (1.8, 1.7), (-13.0, 1.5)
    L.drag = [(0, 0.30)]
    rng = np.random.default_rng(8)
    for k in range(34):           # daisies
        w = "NESW"[k % 4]; U = 2.6 if w in "EW" else 3.6; z = 6.4 - (k // 4) * 2.3 + rng.uniform(-0.6, 0.6); u = rng.uniform(-U, U); s0 = rng.uniform(0.5, 0.8)
        for j in range(5):
            if len(L.decals) < 150: a = j * 1.2566 + k; L.decal("dot", w, u + 0.30 * s0 * math.cos(a), z + 0.30 * s0 * math.sin(a), 0.50 * s0, col=(255, 255, 252))
        if len(L.decals) < 156: L.decal("dot", w, u, z, 0.34 * s0, col=(255, 205, 80))
    L.dur = 34; L.exit_z = C[-1][2] - 0.9
    cam(L, (0.0, (-1.6, 0.4, 1.6), (-2.8, 2.1, 0.2)), (34, (-1.6, 0.4, 1.6), (-2.8, 2.1, 0.2)))

    def fly(Cm, t, pos, yaw, pitch, roll):       # rides just behind and above the gold marble
        from make_video import ease
        if Cm.t_exit is not None: t = min(t, Cm.t_exit - 0.45)
        back = Cm.soft(t - 0.42); h = Cm.hero(t); fw = Cm.soft(t + 0.35)
        d = h - back; hd = np.array([d[0], d[1], 0.0]); l = np.linalg.norm(hd)
        if l < 0.5: back = h - (hd / (l + 1e-6)) * 0.5 - np.array([0.5 - l, 0, 0]) * (1 if l < 0.05 else 0)
        p = back * 0.75 + (h - (h - back) * 1.0) * 0.25 + np.array([0, 0, 0.52]); p[:2] += (h[:2] - p[:2]) * -0.15
        y2, p2 = aim(p, 0.35 * h + 0.65 * fw + np.array([0, 0, 0.05])); w = ease((t - 3.2) / 1.8)
        return pos * (1 - w) + p * w, yaw + ((y2 - yaw + 180) % 360 - 180) * w, pitch * (1 - w) + p2 * w, 0.0
    L.cam_fn = fly; L.fovkeys = [(0, 56), (3, 56), (6, 72), (60, 72)]
    return L


# ---------------------------------------------------------------- 7. the paddle wheels
def wheels():
    L = Level("wheels", 3.9, 2.9, seed=6)
    L.look.update(wall=(255, 242, 178), wall2=(255, 216, 150), wallz=(3, -14), ambtint=(1.0, 0.98, 0.92), amb=0.84)
    L.lp = [(13, 0.0), (7, 1.0), (-13, 1.0), (-20, 0.0)]; L.zb0, L.zb1 = -21, 12
    L.palette("candy", CANDY); L.palette("neon", NEON)
    cols = [(255, 95, 130), (255, 255, 250), (80, 190, 250), (255, 255, 250), (120, 215, 140), (255, 255, 250)]
    y, w = 1.85, 1.9
    L.W = [(-1.35, -1.9, 1.45, 1.15), (1.55, -4.0, 1.5, -1.1), (-1.45, -6.6, 1.5, 1.15), (1.5, -9.0, 1.5, -1.1), (-1.35, -11.6, 1.55, 1.15)]
    for k, (x, z, r, om) in enumerate(L.W):
        c2 = [[(255, 95, 130), (255, 255, 250)], [(80, 180, 250), (255, 255, 250)], [(150, 100, 240), (255, 255, 250)], [(70, 205, 140), (255, 255, 250)], [(255, 120, 60), (255, 255, 250)]][k]
        L.wheel((x, y, z), r, 6, w, om, [c2[i % 2] for i in range(6)], hubcol=c2[0], t0=-2.0, T=0.07, lip=0.30)
    zt = L.landing(-3.9, -2.1, 0.9, 2.9, 0.25, "+x", rails=("S",), mat="gloss", col=(255, 255, 250), board=(255, 95, 130), railcol=(250, 250, 250), tilt=2.2)
    L.door("W", 2.0, zt(-3.9, 2.0), "candy", t=2.5, dur=17.0, burst=170, rate=78, speed=1.5, kill=-45)
    L.door("E", 1.9, -1.9, "candy", t=3.6, dur=15.0, burst=150, rate=62, speed=1.6, kill=-45)
    L.drop_hero(-3.1, 1.9, 13.0, vz=-5, friends="neon", spread=0.5)
    L.airhi, L.airlo = (2.4, 1.7), (-15.5, 1.5)
    L.lane = (1.85, 0.35, 5.0)
    L.guide((-1.0, 1.85, -0.2), (1.3, 1.85, -2.2), (-1.2, 1.85, -4.8), (1.3, 1.85, -7.2), (-1.2, 1.85, -9.8), rad=0.6, acc=0.8)
    for k in range(60):
        w_ = "NESW"[k % 4]; U = 2.0 if w_ in "EW" else 3.6; z = 6.0 - (k // 4) * 1.35; u = U * math.sin(k * 2.399 + 2)
        L.decal("dot", w_, u, z, 0.42 + 0.22 * math.sin(k * 1.3), col=((255, 150, 170), (255, 255, 250), (255, 175, 90))[k % 3])
    L.dur = 40; L.exit_z = -13.8
    L.lp = [(13, 0.0), (7, 1.0), (-15, 1.0), (-22, 0.0)]; L.zb0 = -23
    cam(L, (0.0, (-1.6, -2.2, 2.0), (-2.6, 1.8, 0.2)), (3.4, (-1.5, -2.6, 1.2), (-1.9, 1.8, -0.6)), (40, (-1.5, -2.6, 1.2), (-1.9, 1.8, -0.6)))

    def fly(C, t, pos, yaw, pitch, roll):
        from make_video import ease
        h = C.soft(t)
        p = np.array([0.35 * h[0] + 0.4 * math.sin(t * 0.4), -2.6, h[2] + 0.55]); q = np.array([0.45 * h[0], 1.8, h[2] - 0.35])
        y2, p2 = aim(p, q); w = ease((t - 3.6) / 3.0)
        return pos * (1 - w) + p * w, yaw + ((y2 - yaw + 180) % 360 - 180) * w, pitch * (1 - w) + p2 * w, 0
    L.cam_fn = fly
    return L



# ---------------------------------------------------------------- 7. zero gravity
def floating():
    L = Level("floating", 3.8, 3.0, seed=9)
    L.look.update(wall=(96, 70, 190), wall2=(235, 110, 190), wallz=(6, -10), ambtint=(1.0, 0.9, 1.1), key=1.0, amb=0.62)
    L.lp = [(14, 0.0), (9, 1.0), (-9, 1.0), (-16, 0.0)]; L.zb0, L.zb1 = -17, 13
    L.palette("pastel", PASTEL + [(255, 255, 255)]); L.palette("candy", CANDY)
    # a round-looking deck made of two hinged halves; it opens when the marbles have come back down
    m1 = L.mover("hinge", (-2.0, 0, -3.0), Y_, (1.35, 23.3, 1.0)); m2 = L.mover("hinge", (2.0, 0, -3.0), Y_, (-1.35, 23.3, 1.0))
    for s, m in ((-1, m1), (1, m2)):
        for i in range(5):
            x0, x1 = sorted((s * 0.4 * i, s * 0.4 * (i + 1)))
            L.aabox(x0, x1, -1.7, 1.7, -3.12, -3.0, "gloss", [(255, 255, 250), (255, 170, 215)][i % 2], mv=m)
        x0, x1 = sorted((s * 2.0, s * 2.06)); L.aabox(x0, x1, -1.76, 1.76, -3.14, -2.82, "gloss", WHITE, mv=m)
        for q in (-1, 1):
            x0, x1 = sorted((0, s * 2.0)); y0, y1 = sorted((q * 1.7, q * 1.76)); L.aabox(x0, x1, y0, y1, -3.14, -2.82, "gloss", WHITE, mv=m)
    kw = dict(dur=4.6, burst=150, rate=42, kill=-45, w=0.9, h=1.5, fill=0.5)
    L.door("W", 0.0, -1.3, "pastel", t=2.9, speed=3.6, **kw); L.door("E", 0.0, -1.0, "pastel", t=3.5, speed=3.6, **kw)
    L.door("N", 0.0, -0.8, "pastel", t=4.1, speed=2.6, **kw); L.door("S", 0.0, -0.6, "pastel", t=4.7, speed=2.6, **kw)
    L.drop_hero(0.1, 0.1, 12.0, vz=-5, friends="candy", spread=0.8)
    L.airhi, L.airlo = (3.0, 1.7), (-9.0, 1.5)
    L.grav = [(0, 9.81), (8.6, 9.81), (9.3, -0.5), (10.4, -0.5), (10.9, 0.0), (20.2, 0.0), (21.0, 9.81), (60, 9.81)]
    L.swirl = [(0, 0), (10.6, 0), (12.0, 0.30), (18.0, 0.30), (20.0, 0.0)]
    L.drag = [(0, 0.0), (8.6, 0.0), (11.0, 0.05), (12.0, 0.22), (20.0, 0.22), (20.6, 0.0)]
    L.airhi = (6.0, 1.7)
    rng = np.random.default_rng(12)
    for k in range(64):
        w = "NESW"[k % 4]; U = 2.8 if w in "EW" else 3.6
        L.decal("star", w, rng.uniform(-U, U), rng.uniform(-11, 9.5), rng.uniform(0.12, 0.30), col=((255, 240, 190), (255, 200, 240), (200, 225, 255))[k % 3], e=0.5)
    for w, u, z, s_, c in (("N", -2.2, 2.6, 1.5, (255, 190, 120)), ("E", 1.2, 3.6, 1.1, (150, 225, 255)), ("W", -1.2, 1.4, 1.2, (255, 225, 140)), ("S", 2.0, 2.4, 1.4, (170, 240, 200)), ("N", 2.6, -5.2, 1.2, (255, 150, 180))):
        L.decal("dot", w, u, z, s_, col=c, e=0.12)
    L.dur = 34; L.exit_z = -6.4
    cam(L, (0.0, (-2.4, -2.5, 0.6), (0.0, 0.0, -2.8)), (3.2, (-2.4, -2.5, 0.5), (0.0, 0.0, -2.6)), (6.4, (-0.6, -2.7, 0.2), (0.2, 0.0, -2.6)), (8.8, (0.8, -2.6, -1.2), (0.0, 0.0, -2.6)),
        (12.0, (1.5, -2.2, -1.0), (-0.2, 0.2, -1.5), 12), (16.0, (0.2, -1.5, -0.2), (-0.1, 1.2, 0.3), -22), (19.6, (-1.6, -1.7, 0.6), (0.2, 0.5, -0.4), 8), (21.4, (-2.2, -2.4, 0.0), (0.1, 0.0, -2.6), 0),
        (23.2, (-1.9, -2.4, -0.6), (0.1, 0.0, -3.0), 0), (34, (-1.5, -2.0, -1.0), (0.0, 0.0, -4.5), 0))

    def fly(C, t, pos, yaw, pitch, roll):
        from make_video import ease, pchip
        w = ease((t - 10.2) / 2.4) * (1 - ease((t - 19.4) / 1.8))
        if w <= 0: return pos, yaw, pitch, 0.0
        h = C.soft(t); yw = 92 + 13.0 * (t - 10.2); pt = 14 * math.sin((t - 10.2) * 0.62) - 2; dist = 1.9 - 0.35 * math.sin((t - 10.2) * 0.4)
        y, q = math.radians(yw), math.radians(pt)
        p = h - dist * np.array([math.cos(q) * math.cos(y), math.cos(q) * math.sin(y), math.sin(q)])
        dy = yw - yaw if w > 0 else 0
        dy = (dy + 180) % 360 - 180 if t < 14 else dy
        return pos * (1 - w) + p * w, yaw + dy * w, pitch * (1 - w) + pt * w, 16 * math.sin((t - 10.2) * 0.5) * w
    L.cam_fn = fly
    return L


# ---------------------------------------------------------------- 8. the giant
def giant():
    L = Level("giant", 4.2, 3.0, seed=4)
    L.look.update(wall=(255, 150, 130), wall2=(250, 110, 140), wallz=(3, -12), wallpat=(3, 0), ambtint=(1.0, 0.94, 0.92), amb=0.70)
    L.lp = [(16, 0.0), (9, 1.0), (-10, 1.0), (-17, 0.0)]; L.zb0, L.zb1 = -18, 14
    L.palette("cream", [(255, 255, 250), (120, 225, 235), (80, 150, 250), (150, 235, 170), (255, 250, 200), (190, 150, 250)]); L.palette("candy", CANDY)
    L.palette("giant", [(120, 60, 230)], 0.0, 2)
    W = (255, 244, 225); kw = dict(mat="gloss", col=W, board=(120, 60, 230), railcol=(250, 250, 250))
    fk = dict(w=2.0, rise=0.20, run=0.34, mat="gloss", cols=[(255, 244, 225), (255, 214, 190)], board=(120, 60, 230), railcol=(250, 250, 250), tilt=5.0)
    L.landing(-4.2, -2.35, 0.9, 3.0, 0.0, "+x", rails=("S",), tilt=3.0, **kw)
    L.door("N", -3.3, 0.14, "cream", t=3.2, dur=9.0, burst=190, rate=72, speed=1.6, kill=-60, w=1.3)
    e = L.flight((-2.35, 1.95, 0.0), X_, -Y_, 13, sides=(1,), **fk)
    z1 = e[2] - 0.25
    L.landing(1.9, 4.2, 0.0, 3.0, z1, "-y", tilt=7.0, **kw)
    L.landing(2.1, 4.2, -3.0, 0.0, z1 - 0.34, "-x", tilt=7.0, **kw)
    e2 = L.flight((2.1, -1.95, z1 - 0.34), -X_, Y_, 13, sides=(1,), **fk)
    z2 = e2[2] - 0.25
    L.landing(-4.2, -1.9, -3.0, 0.0, z2, "+y", tilt=7.0, **kw)
    L.landing(-4.2, -2.1, 0.0, 3.0, z2 - 0.34, "+x", tilt=7.0, **kw)
    L.flight((-2.1, 1.95, z2 - 0.34), X_, -Y_, 9, sides=(1,), **fk)
    L.emit((-3.2, 1.95, 12.0), (-3.2, 1.95, 12.0), (0, 0, -4.0), (0, 0, 0), 9.0, 0.05, 40, 40, "giant", r=0.72, dens=0.35, nmax=1, kill=-200)
    L.drop_hero(-3.2, 1.8, 13.0, vz=-5, friends="candy", spread=0.6)
    L.airhi, L.airlo = (2.4, 1.7), (-11.0, 1.5)
    L.guide((3.2, -0.9, -2.9, 0.4, 1.5, 13.6), (0.0, -1.95, -4.2, 0.5, 0.8), (-3.2, 1.3, -6.1, 0.4, 2.2, 24.7), (0.0, 1.95, -7.0, 0.6, 2.5))
    L.dur = 42; L.exit_z = -9.4; L.exit_len = 3.6; L.exit_ease = 0.9
    L.exit_orbit = [(-1, 48), (0.0, 48), (1.1, 52), (2.7, -89), (9, -89)]
    L.warp = [(0, 1), (10.75, 1), (10.95, 0.35), (12.6, 0.35), (13.0, 1), (60, 1)]
    cam(L, (0.0, (-1.4, -1.8, 2.0), (-3.0, 1.8, 0.3)), (3.4, (-0.6, -2.2, 1.6), (-2.6, 1.8, 0.0)), (6.5, (0.4, -2.2, 0.8), (-1.2, 1.9, -0.4)), (9.4, (-0.6, -2.3, 1.2), (-2.9, 1.9, 0.5)), (10.6, (-0.7, -2.3, 1.2), (-3.1, 1.95, 1.5)),
        (42, (-0.7, -2.3, 1.2), (-3.1, 1.95, 1.0)))

    def fly(C, t, pos, yaw, pitch, roll):
        from make_video import ease
        g = C.giant(t); w = ease((t - 12.4) / 2.2)
        if w <= 0: return pos, yaw, pitch, 0.0
        p = np.array([0.16 * g[0], -0.42 * g[1], g[2] + 1.15]); q = np.array([0.9 * g[0], 0.9 * g[1], g[2] - 0.25])
        if t > 22.0:       # the chase down the last flight: the gold marble in front, the giant behind it
            k = ease((t - 23.5) / 2.0); h = C.soft(t)
            p = p * (1 - k) + np.array([0.35 * h[0] + 0.9, -0.55, h[2] + 0.75]) * k; q = q * (1 - k) + (0.5 * g + 0.5 * h) * k
        y2, p2 = aim(p, q)
        return pos * (1 - w) + p * w, yaw + ((y2 - yaw + 180) % 360 - 180) * w, pitch * (1 - w) + p2 * w, 0.0
    L.cam_fn = fly
    L.fovkeys = [(0, 56), (12.0, 56), (14.5, 64), (24.0, 64), (26.5, 56), (60, 56)]
    return L


# ---------------------------------------------------------------- 9. the flood
def flood():
    L = Level("flood", 4.8, 3.0, seed=7)
    L.look.update(wall=(150, 235, 235), wall2=(90, 200, 225), wallz=(3, -13), wallpat=(1, 0.35), ambtint=(0.92, 1.0, 1.02), amb=0.72)
    L.lp = [(13, 0.0), (7, 1.0), (-11, 1.0), (-18, 0.0)]; L.zb0, L.zb1 = -19, 12
    L.palette("rainbow", RAINBOW); L.palette("candy", CANDY)
    P = L.preroll = 5.0
    tile = (235, 250, 250); tile2 = (255, 205, 80)
    L.door("W", 0.0, 0.0, "rainbow", t=0.0, dur=4.2, burst=1500, rate=900, tburst=2.6, speed=-0.3, kill=-60, w=4.6, h=2.3, depth=3.2, fill=1.9, nmax=3300)
    L.doors[-1]["t"] = P + 7.2; L.doors[-1]["dur"] = 14
    L.plank((-8.05, 0, 0.62), (-4.78, 0, 0.0), 4.6, T=0.1, mat="portal", col=WHITE)      # the store's floor leans toward the gate
    g = L.mover("slide", (0, 0, 0), UP, (2.45, P + 7.4, 0.4))
    L.wall_box("W", -2.34, 2.34, 0.0, 2.3, -0.10, -0.02, "gloss", (255, 120, 150), mv=g)
    for k in range(5): L.wall_box("W", -2.1 + k, -1.9 + k, 0.25, 2.05, -0.13, -0.10, "gloss", (255, 235, 240), mv=g)
    fk = dict(sides=(), w=6.0, mat="gloss", board=tile2, rail=False, tilt=9.0)
    cols = [tile, tile, tile2]
    e = L.flight((-4.68, 0, -0.03), X_, Y_, 11, rise=0.25, run=0.36, cols=cols, **fk)
    L.landing(-0.75, 2.3, -3.0, 3.0, e[2] - 0.02, "+x", mat="gloss", col=tile, tilt=0.4)      # the terrace where the gold marble waits
    z = e[2] - 1.6
    L.landing(1.2, 4.8, -3.0, 3.0, z, "-x", mat="gloss", col=tile, tilt=10.0)
    L.flight((1.2, 0, z), -X_, Y_, 12, rise=0.27, run=0.36, cols=cols, **fk)
    L.drop_hero(1.0, 0.0, 10.6, vz=-5, friends="candy", nf=8, spread=0.8, t=P)
    L.airhi, L.airlo = (0.4, 1.7), (-11.5, 1.5)
    L.K = dict(dt=1 / 2000.0, k=7e4)
    for k in range(9): L.decal("ring", "NS"[k % 2], -4.0 + 1.0 * k, 2.6 + 0.8 * math.sin(k * 2.0), 0.9, col=((255, 120, 150), (255, 205, 80), (255, 255, 255))[k % 3])
    L.guide((1.0, 0, -2.7, 0.0, 1.5), (3.9, 1.6, -4.0, 0.3, 5.0, P + 14.6), (0.0, 1.4, -5.0, 0.4, 3.0))
    L.dur = 36; L.exit_z = -9.9
    cam(L, (0.0, (2.2, -2.0, -0.8), (0.9, 0.0, -2.7)), (3.4, (2.3, -1.9, -1.3), (0.6, 0.1, -2.6)), (6.2, (2.1, -0.7, -1.95), (-2.0, 0.0, -1.5)), (7.6, (2.1, -0.4, -1.9), (-4.4, 0.0, -0.2)), (8.6, (2.5, -0.3, -1.2), (-3.0, 0.0, -1.4)),
        (10.0, (4.2, 0.0, -0.2), (-0.6, 0.0, -2.8)), (12.2, (4.4, 1.0, -0.9), (0.6, -0.4, -3.6)), (14.0, (4.4, -1.7, -2.7), (2.4, 0.8, -4.2)), (15.6, (2.9, -2.6, -3.7), (2.2, 1.6, -4.4)), (17.6, (-0.4, -2.5, -3.9), (-0.6, 1.0, -5.4)), (36, (-2.2, -2.4, -4.6), (-1.4, 0.8, -7.0)))
    return L


# ---------------------------------------------------------------- 10. thirty doors
TERM = 2.7               # how fast everything falls in this room
def tunnel():
    L = Level("tunnel", 3.4, 2.6, seed=13)
    L.look.update(wall=(255, 214, 232), wall2=(190, 226, 255), wallz=(0, -56), ambtint=(1.0, 0.99, 1.01), amb=0.86, key=0.95)
    nd = 30
    L.beat = 0.6; L.t_first = 3.6
    zh = lambda t: 9.0 - TERM * t
    L.lp = [(13, 0.0), (6, 1.0), (zh(L.t_first + nd * L.beat) - 2, 1.0), (zh(L.t_first + nd * L.beat) - 10, 0.0)]
    L.zb1 = 12; L.zb0 = L.lp[-1][0] - 1
    L.palette("candy", CANDY)
    import colorsys
    order = "WENSWSEN"
    for k in range(nd):
        c = colorsys.hls_to_rgb((k / 15.0) % 1.0, 0.56, 0.92); c = tuple(int(255 * q) for q in c); c2 = tuple(int(0.55 * q + 0.45 * 255) for q in c)
        L.palette("d%d" % k, [c, c, c2])
        t = L.t_first + k * L.beat; w = order[k % 8]; u = (0.9 if w in "EW" else 1.9) * math.sin(k * 2.399)
        L.door(w, u, zh(t) - 1.15, "d%d" % k, t=t, dur=0.8, burst=110, rate=40, tburst=0.45, speed=10.5 if w in "EW" else 7.5, kill=-400, w=0.8, h=1.25, depth=0.7, fill=0.55, casing=c)
    L.drop_hero(0.0, 0.0, 9.0, vz=-TERM, friends="candy", spread=0.9)
    L.airhi = (-300.0, 9.81 / TERM); L.airlo = (-1e9, 0)
    L.lane = (0.0, 0.25, 1.0)
    L.part = (1.55, 26.0, -2.2, 3.0, 1e9)
    L.fovkeys = [(0, 56), (4, 56), (8, 68), (18, 68), (22, 56), (60, 56)]
    L.dur = L.t_first + nd * L.beat + 3.2; L.exit_z = None
    cam(L, (0, (0, 0, 10.5), (90, -89)), (30, (0, 0, 10.5), (90, -89)))

    def fly(C, t, pos, yaw, pitch, roll):     # falls with the gold marble; looks down, swings to the side, looks up at the swarm, then down again
        h = C.hero(t); T = L.t_first; e = L.dur
        k = [(0, 1.55, -89, 90), (T + 1.2, 1.55, -84, 90), (T + 5.0, 1.35, -34, 40), (T + 8.5, 1.3, 4, -60), (T + 11.5, 1.35, 36, -170), (T + 14.5, 1.3, 10, -262), (T + 17.2, 1.35, -50, -270), (e - 1.2, 1.55, -89, -270), (e + 1, 1.55, -89, -270)]
        from make_video import pchip
        ts = [q[0] for q in k]; dist, pt, yw = (pchip(ts, [q[j] for q in k], t) for j in (1, 2, 3))
        y, q = math.radians(yw), math.radians(pt)
        return h - dist * np.array([math.cos(q) * math.cos(y), math.cos(q) * math.sin(y), math.sin(q)]), yw, pt, 0.0
    L.cam_fn = fly; L.enter = None
    return L


# ---------------------------------------------------------------- 11. the bottom
def bottom():
    L = Level("bottom", 4.6, 3.1, seed=21)
    L.look.update(wall=(255, 238, 190), wall2=(255, 214, 170), wallz=(8, 0), ambtint=(1.0, 0.96, 0.88), amb=0.92, key=1.12)
    L.part = (1.25, 26.0, 0.1, 3.4, -0.8)
    P = L.preroll = 7.0
    L.lp = [(15, 0.0), (7.5, 1.0), (-4, 1.0), (-11, 0.0)]; L.zb0, L.zb1 = -12, 14
    mix = [c for c in RAINBOW + PASTEL + CANDY + NEON[:6] if not (c[0] > 235 and 125 < c[1] < 245 and c[2] < 140)]     # nothing close to gold
    L.palette("mix", mix); L.palette("rain", mix)
    t_open = P + 14.6
    m1 = L.mover("hinge", (-4.6, 0, 0), Y_, (1.45, t_open, 1.7)); m2 = L.mover("hinge", (4.6, 0, 0), Y_, (-1.45, t_open, 1.7))
    for s, m in ((-1, m1), (1, m2)):
        for i in range(4):
            x0, x1 = sorted((s * 1.15 * i, s * 1.15 * (i + 1))); L.aabox(x0, x1, -3.1, 3.1, -0.16, 0.0, "wood", [(214, 150, 84), (190, 122, 62)][i % 2], mv=m)
    # the sea of marbles, poured before anyone looks, then a last gentle rain
    for i in range(4):
        x = -4.4 + 2.2 * i
        L.emit((x + 0.1, -2.9, 1.2), (x + 2.1, 2.9, 5.5), (0, 0, -2), (0.4, 0.4, 0.5), 0.0, 3.6, 640, 640, "mix", tburst=3.0, nmax=2350, kill=-60)
    L.emit((-4.2, -2.8, 13.0), (4.2, 2.8, 14.5), (0, 0, -5), (0.3, 0.3, 0.6), P, 11.0, 30, 30, "rain", tburst=11, kill=-60)
    L.drop_hero(0.0, 0.0, 15.6, vz=-5.6, t=P)
    L.airhi, L.airlo = (1.6, 1.7), (-7.0, 1.5)
    rng = np.random.default_rng(3)
    for k in range(40):
        w = "NESW"[k % 4]; U = 2.8 if w in "EW" else 4.3
        L.decal("star", w, rng.uniform(-U, U), rng.uniform(1.6, 9.0), rng.uniform(0.25, 0.6), col=((255, 250, 230), (255, 205, 90))[k % 2])
    L.K = dict(dt=1 / 2000.0, k=7e4)
    L.dur = 30; L.exit_z = -4.5; L.exit_ease = 1.7; L.enter = (1.5, 2.2)
    cam(L, (0.0, (0.0, -2.0, 4.6), (0.0, 0.6, 0.9)), (3.6, (-1.2, -2.6, 3.4), (0.0, 0.2, 1.0)), (6.6, (-2.4, -2.1, 1.9), (0.1, 0.1, 0.95)), (9.6, (-1.3, -1.35, 1.55), (-0.1, 0.1, 0.85)), (12.5, (-0.7, -0.95, 1.4), (-0.15, 0.15, 0.8)),
        (14.4, (-0.65, -0.9, 1.42), (-0.15, 0.15, 0.8)), (16.6, (-0.6, -1.5, 3.3), (0.0, 0.1, 0.0)), (40, (-0.4, -1.2, 3.8), (0.0, 0.1, -1.0)))
    return L


ORDER = ["stairs", "spiral", "crossing", "bounce", "glow", "slide", "wheels", "floating", "giant", "flood", "tunnel", "bottom", "loop"]


def get(name):
    return globals()[name]()
