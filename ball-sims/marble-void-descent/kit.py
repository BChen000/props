"""The level builder: a Level collects the set (stairs, railings, doors, funnels, wheels...), the marble emitters, the
look and the camera of one room of the void, and writes the files sim.c and render.c read.

Units are metres and seconds, z is up. The shaft is the box |x| < sx, |y| < sy. The gold hero marble always enters from
the dark above and leaves into the dark below, so levels join on a match cut in the dark."""
import math

import numpy as np

R = 0.085                          # marble radius
HERO_R = 0.115                     # the gold marble
WALLS = {"E": 0, "W": 1, "N": 2, "S": 3}
MAT = dict(wall=0, wood=1, plaster=2, metal=3, white=4, portal=5, cable=6, gloss=7, glow=8, bouncy=9)
UP = np.array([0.0, 0.0, 1.0])
X_, Y_ = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
WOOD = (190, 110, 56)
WHITE = (240, 240, 236)
BLACK = (34, 34, 37)
CABLE = (120, 122, 126)
RAINBOW = [(235, 38, 52), (255, 140, 20), (255, 214, 30), (60, 205, 70), (20, 200, 225), (40, 105, 240), (150, 60, 235), (255, 80, 170)]
GOLD = (255, 190, 40)


def v(*a):
    return np.array(a, dtype=float)


def srgb_lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def ramp(cols, f):
    """Colour at f (0..1) along a list of sRGB colours."""
    f = min(max(f, 0), 1) * (len(cols) - 1)
    i = min(int(f), len(cols) - 2)
    return tuple((np.array(cols[i], float) * (1 - (f - i)) + np.array(cols[i + 1], float) * (f - i)))


class Level:
    def __init__(self, name, sx, sy, seed=11):
        self.name, self.sx, self.sy, self.seed = name, sx, sy, seed
        self.boxes, self.caps, self.doors, self.holes, self.emits = [], [], [], [], []
        self.movers, self.decals, self.guides, self.grav, self.drag, self.swirl = [], [], [], [], [], []
        self.pals = {}
        self.airhi, self.airlo = (1e9, 0), (-1e9, 0)
        self.bouncy = 0.9
        self.part = (0.75, 9.0, 0.1, 3.2, -1e9)   # while the gold marble falls, the crowd parts around it: radius, push, dz range, below this z
        self.herodrag = 0.0           # its own air drag (1/s); 0 = the same air as everyone
        self.lane = (0.0, 1e9, 0.0)   # y, half width, pull: keeps the gold marble in a lane
        self.ztop, self.zb0, self.zb1 = 400.0, -16.0, 8.0
        self.lp = [(12, 0.0), (6, 1.0), (-12, 1.0), (-20, 0.0)]
        self.look = dict(light=(0.16, 0.26, 1.0), wall=(150, 214, 210), wall2=None, wallz=(0, 1), wallpat=(0, 0), ambtint=(0.88, 1.0, 1.0),
                         voidc=(0, 0, 0), sky=(0, 0, 0), topb=0, key=1.05, amb=0.62, glowk=1.0, bloom=0.35, exposure=1.08, langle=7.0, mmin=0.55)
        self.fov = 56.0
        self.cam = []              # (t, (x, y, z), yaw, pitch, roll)
        self.fovkeys = None
        self.dur = 25.0
        self.preroll = 0.0         # simulated seconds before the level's first frame
        self.warp = []             # [(video time, sim seconds per video second)], linear between keys
        self.blur = []             # (from, to, subframes)
        self.light_keys = None     # [(t, level)]
        self.enter = (1.6, 1.4)    # follow the hero until t, then ease onto the camera keys over seconds
        self.exit_z = -9.0         # the hero passes this height: the camera eases onto it and the level ends
        self.exit_ease, self.exit_len = 1.5, 2.6
        self.exit_orbit = None     # [(seconds after the exit, pitch)]: swings around the falling marble before looking down
        self.hero_drop = None
        self.hero_emis = 0.55
        self.emis = {}             # palette -> emission
        self.style = {}            # palette -> marble material (0 glossy, 1 gold, 2 giant swirl)
        self.palette("gold", [GOLD], self.hero_emis, 1)
        self.accents = []          # for the soundtrack: (t, kind)
        self.start_dark = True
        self.K = {}

    # ------------------------------------------------------------ primitives
    def box(self, c, a0, a1, a2, h, mat="wood", col=WOOD, grain=0, collide=1, mv=-1):
        self.boxes.append((MAT[mat], grain, collide, mv, srgb_lin(col), np.asarray(c, float), [np.asarray(a, float) for a in (a0, a1, a2)], h))

    def aabox(self, x0, x1, y0, y1, z0, z1, mat="wood", col=WOOD, grain=0, mv=-1, collide=1):
        self.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), X_, Y_, UP, ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), mat, col, grain, collide, mv)

    def cap(self, a, b, r, mat="metal", col=BLACK, mv=-1):
        self.caps.append((MAT[mat], mv, srgb_lin(col), np.asarray(a, float), np.asarray(b, float), r))

    def mover(self, kind, piv, ax, p):
        self.movers.append((dict(spin=1, slide=2, hinge=3, swing=4)[kind], piv, np.asarray(ax, float) / np.linalg.norm(ax), p))
        return len(self.movers) - 1

    def decal(self, kind, wall, u, z, s, col=(250, 250, 250), e=0.0):
        self.decals.append((dict(cloud=0, star=1, heart=2, dot=3, moon=4, ring=5)[kind], WALLS[wall], u, z, s, srgb_lin(col), e))

    # ------------------------------------------------------------ stairs
    def rail_run(self, p0, p1, z0, z1, every=0.78, h=0.92, wires=(0.20, 0.34, 0.48, 0.62, 0.76), col=BLACK, wcol=CABLE, mat="metal"):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        L = np.linalg.norm(p1 - p0)
        n = max(1, int(math.ceil(L / every)))
        for k in range(n + 1):
            f = k / n
            p = p0 + (p1 - p0) * f
            zb = z0 + (z1 - z0) * f
            self.cap((p[0], p[1], zb + 0.06), (p[0], p[1], zb + h), 0.018, mat, col)
        self.cap((p0[0], p0[1], z0 + h), (p1[0], p1[1], z1 + h), 0.024, mat, col)
        for w in wires:
            self.cap((p0[0], p0[1], z0 + w), (p1[0], p1[1], z1 + w), 0.0065, "cable", wcol)

    def flight(self, p0, d, l, n, sides=(1,), w=1.0, rise=0.17, run=0.28, mat="wood", cols=(WOOD,), board=None, under=(226, 223, 216),
               rail=True, railcol=BLACK, tilt=4.0, railkw=None):
        """n steps going down from p0 (top edge, middle of the width) along d. l points to side +1. Each listed side gets
        a stringer board and a cable railing. cols: one colour, or one per step (cycled). Returns the bottom edge."""
        p0, d, l = (np.asarray(a, float) for a in (p0, d, l))
        D = rise + 0.06
        th, st = math.atan2(rise, run), math.radians(tilt)
        sd, su = d * math.cos(st) - UP * math.sin(st), d * math.sin(st) + UP * math.cos(st)
        for i in range(n):
            c = p0 + d * ((i + 0.5) * run + 0.01) - UP * ((i + 1) * rise) - su * (D / 2)
            self.box(c, l, sd, su, (w / 2, run / 2 + 0.01, D / 2), mat, cols[i % len(cols)], 0)
        a1, a2 = d * math.cos(th) - UP * math.sin(th), d * math.sin(th) + UP * math.cos(th)
        Ls, T = n * run / math.cos(th), rise * math.cos(th) + 0.04
        top_mid = p0 + d * (n * run / 2) + UP * (-D - n * run / 2 * math.tan(th))
        self.box(top_mid - a2 * (T / 2), l, a1, a2, (w / 2, Ls / 2, T / 2), "plaster", under)
        nb, nt = -D * math.cos(th) - T, 0.06 * math.cos(th)
        for sg in sides:
            lat = l * sg * (w / 2 + 0.02)
            cen = p0 + lat + a1 * (Ls / 2) + a2 * ((nb + nt) / 2)
            self.box(cen, l, a1, a2, (0.02, Ls / 2, (nt - nb) / 2), "wood" if board is None else "gloss", WOOD if board is None else board, 1)
            if rail:
                q0, q1 = p0 + lat + d * 0.1, p0 + lat + d * (n * run - 0.06)
                self.rail_run(q0[:2], q1[:2], p0[2] - 0.1 * math.tan(th), p0[2] - (n * run - 0.06) * math.tan(th), col=railcol, **(railkw or {}))
        return p0 + d * (n * run) - UP * (n * rise)

    def landing(self, x0, x1, y0, y1, z_exit, exit_dir, rails=(), mat="wood", col=WOOD, board=None, tilt=4.0, railcol=BLACK, D=0.23, railkw=None):
        """A platform that leans toward exit_dir ('+x'...) and is at z_exit on that edge. rails: edges with a railing."""
        t = math.tan(math.radians(tilt))
        axis, sgn = (0 if exit_dir[1] == "x" else 1), (1 if exit_dir[0] == "+" else -1)
        span = (x1 - x0) if axis == 0 else (y1 - y0)
        dvec, lat = (v(sgn, 0, 0), Y_) if axis == 0 else (v(0, sgn, 0), X_)
        ang = math.atan(t)
        a1, a2 = dvec * math.cos(ang) - UP * math.sin(ang), dvec * math.sin(ang) + UP * math.cos(ang)
        hl = (y1 - y0) / 2 if axis == 0 else (x1 - x0) / 2
        c = v((x0 + x1) / 2, (y0 + y1) / 2, z_exit + span / 2 * t) - a2 * (D / 2)
        self.box(c, lat, a1, a2, (hl, span / 2 / math.cos(ang), D / 2), mat, col, 0)

        def ztop(x, y):
            s = (x - x0) if axis == 0 else (y - y0)
            return z_exit + (span - s if sgn > 0 else s) * t
        edges = dict(N=((x0, y1), (x1, y1)), S=((x0, y0), (x1, y0)), E=((x1, y0), (x1, y1)), W=((x0, y0), (x0, y1)))
        for e in rails:
            (ax_, ay_), (bx_, by_) = edges[e]
            za, zb = ztop(ax_, ay_), ztop(bx_, by_)
            off = dict(N=v(0, 0.02, 0), S=v(0, -0.02, 0), E=v(0.02, 0, 0), W=v(-0.02, 0, 0))[e]
            pa, pb = v(ax_, ay_, 0) + off, v(bx_, by_, 0) + off
            mid, dd = (pa + pb) / 2, pb - pa
            Lr = np.linalg.norm(dd[:2]); dd = dd / Lr
            self.box((mid[0], mid[1], (za + zb) / 2 - D / 2 + 0.03), v(-dd[1], dd[0], 0), dd, UP, (0.02, Lr / 2, D / 2 + 0.03),
                     "wood" if board is None else "gloss", WOOD if board is None else board, 1)
            inset = dd * 0.06
            self.rail_run((pa + inset)[:2], (pb - inset)[:2], za, zb, col=railcol, **(railkw or {}))
        return ztop

    def plank(self, a, b, w, T=0.08, mat="gloss", col=WHITE, lips=(), lip_h=0.12, lipcol=None, mv=-1, roll=0.0):
        """A flat board from a to b (middle of its top surface), w wide. lips: sides (+1, -1) with a raised edge."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a; L = np.linalg.norm(d); d /= L
        l = np.cross(UP, d); l /= np.linalg.norm(l)
        n = np.cross(d, l)
        if roll:
            c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            l, n = l * c + n * s, n * c - l * s
        self.box((a + b) / 2 - n * T / 2, l, d, n, (w / 2, L / 2, T / 2), mat, col, 1, 1, mv)
        for s in lips:
            self.box((a + b) / 2 + l * s * (w / 2 + 0.02) + n * (lip_h - T) / 2, l, d, n, (0.02, L / 2, (lip_h + T) / 2), mat, lipcol or col, 1, 1, mv)
        return l, d, n

    def spiral(self, cx, cy, z0, n, a0, da, rise, r_out, cols, r_pole=0.10, T=0.12, tilt=3.0, mat="gloss", rail=True, railcol=BLACK, polecol=WHITE,
               board=None, bank=3.0, r_in=0.0, rail_to=None):
        """n steps winding down around a pole; step i is centred on angle a0 + i*da (degrees). Returns f(i) -> (point, angle)."""
        ad = abs(math.radians(da)); sg = 1 if da > 0 else -1
        run = 2 * r_out * math.tan(ad / 2) + 0.03
        pts = []
        for i in range(n):
            a = math.radians(a0 + i * da); rad = v(math.cos(a), math.sin(a), 0); tan = v(-math.sin(a), math.cos(a), 0) * sg
            st, bk = math.radians(tilt), math.radians(bank)
            t2, u2 = tan * math.cos(st) - UP * math.sin(st), tan * math.sin(st) + UP * math.cos(st)
            r2 = rad * math.cos(bk) + u2 * math.sin(bk); u3 = np.cross(t2, r2) * 1.0
            if u3[2] < 0: u3 = -u3
            z = z0 - i * rise
            rm = (r_out + r_in) / 2
            self.box(v(cx, cy, z) + rad * rm - u3 * T / 2, r2, t2, u3, ((r_out - r_in) / 2, run / 2, T / 2), mat, cols[i % len(cols)], 0)
            pts.append((v(cx, cy, z) + rad * r_out, a, tan, rad))
        if r_pole:
            self.cap((cx, cy, z0 + 0.9), (cx, cy, z0 - n * rise - 0.2), r_pole, "gloss", polecol)
        if rail:
            m = n if rail_to is None else rail_to
            for i in range(m):
                p, a, tan, rad = pts[i]
                e = 1 / math.cos(ad / 2)
                qa = v(cx, cy, 0) + (rad * math.cos(ad / 2) - tan * math.sin(ad / 2)) * r_out * e
                qb = v(cx, cy, 0) + (rad * math.cos(ad / 2) + tan * math.sin(ad / 2)) * r_out * e
                za, zb = p[2] + rise / 2, p[2] - rise / 2
                d = v(qb[0], qb[1], zb) - v(qa[0], qa[1], za); L = np.linalg.norm(d); d /= L
                o = np.cross(d, rad); o = o if o[2] > 0 else -o
                self.box((v(qa[0], qa[1], za) + v(qb[0], qb[1], zb)) / 2 + rad * 0.02 + o * (-0.03), rad, d, o, (0.02, L / 2 + 0.012, 0.17), "gloss", board or WHITE, 1)
                bz = 0.10
                if i % 2 == 0:
                    self.cap((qa[0], qa[1], za), (qa[0], qa[1], za + 0.92), 0.018, "metal", railcol)
                self.cap((qa[0], qa[1], za + 0.92), (qb[0], qb[1], zb + 0.92), 0.024, "metal", railcol)
                for w in (0.26, 0.40, 0.54, 0.68, 0.80):
                    self.cap((qa[0], qa[1], za + w), (qb[0], qb[1], zb + w), 0.0065, "cable", CABLE)
        return pts

    def funnel(self, cx, cy, z, hole, outx, outy, ang, col, T=0.1, mat="gloss", col2=None):
        """Four leaning slabs that meet around a square hole (half size `hole`) at height z."""
        t = math.radians(ang)
        for sx, sy, out, lat_half, lat in ((1, 0, outx, outy, Y_), (-1, 0, outx, outy, Y_), (0, 1, outy, outx, X_), (0, -1, outy, outx, X_)):
            d = v(sx, sy, 0); L = (out - hole) / math.cos(t)
            a1 = d * math.cos(t) + UP * math.sin(t); n = UP * math.cos(t) - d * math.sin(t)
            c = v(cx, cy, z) + d * hole + a1 * L / 2 - n * T / 2
            self.box(c, lat, a1, n, (lat_half, L / 2, T / 2), mat, col if sx else (col2 or col), 1)

    def wheel(self, c, r, n, w, omega, cols, hub=0.16, T=0.05, t0=0.0, ramp_s=1.0, axis="y", hubcol=WHITE, lip=0.0):
        """A paddle wheel that spins about the y (or x) axis."""
        ax = Y_ if axis == "y" else X_
        m = self.mover("spin", c, ax, (omega, t0, ramp_s))
        c = np.asarray(c, float)
        for k in range(n):
            a = 2 * math.pi * k / n
            d = (X_ * math.cos(a) + UP * math.sin(a)) if axis == "y" else (Y_ * math.cos(a) + UP * math.sin(a))
            nrm = np.cross(ax, d)
            self.box(c + d * (hub * 0.6 + r) / 2, ax, d, nrm, (w / 2, (r - hub * 0.6) / 2, T / 2), "gloss", cols[k % len(cols)], 0, 1, m)
            if lip:       # a raised tip, so the paddle carries marbles like a bucket
                s = -1 if omega > 0 else 1
                self.box(c + d * (r - T / 2) + nrm * s * lip / 2, ax, d, nrm, (w / 2, T / 2, lip / 2), "gloss", cols[k % len(cols)], 0, 1, m)
                for e in (-1, 1):
                    self.box(c + d * (hub + r) / 2 + nrm * s * 0.08 + ax * e * (w / 2 - 0.02), ax, d, nrm, (0.02, (r - hub) / 2, 0.08), "gloss", cols[k % len(cols)], 0, 1, m)
            self.cap(c + d * r - ax * (w / 2 - 0.03), c + d * r + ax * (w / 2 - 0.03), 0.04, "gloss", cols[k % len(cols)], m)
        self.cap(c - ax * (w / 2 + 0.08), c + ax * (w / 2 + 0.08), hub, "gloss", hubcol, m)
        return m

    # ------------------------------------------------------------ doors and emitters
    def wall_point(self, wall, u, z, depth):
        s = (self.sx if wall in "EW" else self.sy) + depth
        return {"E": v(s, u, z), "W": v(-s, u, z), "N": v(u, s, z), "S": v(u, -s, z)}[wall]

    def wall_box(self, wall, u0, u1, z0, z1, d0, d1, mat, col=WHITE, mv=-1):
        a, b = self.wall_point(wall, u0, z0, d0), self.wall_point(wall, u1, z1, d1)
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        self.aabox(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], mat, col, mv=mv)

    def palette(self, name, cols, emis=0.0, style=0):
        self.pals[name] = cols
        self.emis[name], self.style[name] = emis, style

    def door(self, wall, u, zb, pal=None, t=0.0, dur=4.0, burst=160, rate=80, speed=1.8, kill=-60.0, w=0.92, h=1.95, depth=0.8, tburst=0.7, nmax=99999,
             fill=0.62, casing=WHITE, sill=True):
        u0, u1 = u - w / 2, u + w / 2
        self.holes.append((WALLS[wall], u0, u1, zb, zb + h))
        W = self.wall_box
        W(wall, u0 - 0.1, u1 + 0.1, zb - 0.16, zb, -0.025 if sill else 0.004, depth + 0.12, "portal")
        W(wall, u0 - 0.1, u1 + 0.1, zb + h, zb + h + 0.16, 0.004, depth + 0.12, "portal")     # just behind the wall, so the two never fight
        W(wall, u0 - 0.16, u0, zb - 0.16, zb + h + 0.16, 0.004, depth + 0.12, "portal")
        W(wall, u1, u1 + 0.16, zb - 0.16, zb + h + 0.16, 0.004, depth + 0.12, "portal")
        W(wall, u0 - 0.16, u1 + 0.16, zb - 0.16, zb + h + 0.16, depth, depth + 0.16, "portal")
        if casing is not None:
            for a, b, c, d in ((u0 - 0.09, u0, zb, zb + h + 0.09), (u1, u1 + 0.09, zb, zb + h + 0.09), (u0 - 0.09, u1 + 0.09, zb + h, zb + h + 0.09)):
                W(wall, a, b, c, d, -0.035, 0.0, "white", casing)
        self.doors.append(dict(wall=WALLS[wall], u0=u0, u1=u1, zb=zb, h=h, depth=depth, t=t, dur=dur if pal else 0))
        if pal:
            a, b = self.wall_point(wall, u0 + R + 0.02, zb + R + 0.005, 0.3), self.wall_point(wall, u1 - R - 0.02, zb + R + 0.005 + fill, depth - R - 0.03)
            lo, hi = np.minimum(a, b), np.maximum(a, b)
            inw = {"E": v(-1, 0, 0), "W": v(1, 0, 0), "N": v(0, -1, 0), "S": v(0, 1, 0)}[wall]
            j = v(0.3, 0.3, 0.22); j[np.argmax(np.abs(inw))] = 0
            self.emit(lo, hi, inw * speed + v(0, 0, 0.37), j, t, dur, burst, rate, pal, kill=kill, tburst=tburst, nmax=nmax)
        return len(self.doors) - 1

    def emit(self, lo, hi, vel, jit, t, dur, burst, rate, pal, r=R, dens=1.0, kill=-60.0, tburst=0.7, nmax=99999, hero=0):
        self.emits.append((np.asarray(lo, float), np.asarray(hi, float), np.asarray(vel, float), np.asarray(jit, float), t, dur, burst, tburst, rate, pal, r, dens, nmax, hero, kill))

    def drop_hero(self, x, y, z, vz=-6.0, vx=0.0, vy=0.0, t=0.0, friends=None, nf=14, spread=1.2, kill=-60.0):
        """The gold marble falls in from the dark, with a few marbles from the level above around it."""
        self.hero_drop = (x, y, z)
        self.light_keys = [(0.0, 0.0), (0.85, 1.0)]      # the room's light comes up as the marble falls in, so the cut is made in the dark
        self.emit((x, y, z), (x, y, z), (vx, vy, vz), (0, 0, 0), t, 0.05, 40, 40, "gold", r=HERO_R, nmax=1, hero=1, kill=kill)
        if friends:
            self.emit((x - spread, y - spread, z - 2.6), (x + spread, y + spread, z + 3.4), (vx, vy, vz), (0.3, 0.3, 0.6), t, 0.4, 400, 60, friends, nmax=nf, kill=kill)

    def guide(self, *pts, rad=0.35, acc=1.2):
        for p in pts:
            self.guides.append((*p[:3], p[3] if len(p) > 3 else rad, p[4] if len(p) > 4 else acc, p[5] if len(p) > 5 else -1.0))

    # ------------------------------------------------------------ files
    def write_scene(self, path):
        self.pals.setdefault("gold", [GOLD]); self.emis.setdefault("gold", self.hero_emis); self.style.setdefault("gold", 1)
        names = list(self.pals)
        L = ["S %.4f %.4f %.4f %.4f %.4f %.4f" % (self.sx, self.sy, self.ztop, R, self.zb0, self.zb1)]
        fm = lambda *a: " ".join("%.6f" % float(x) for q in a for x in np.ravel(q))
        for (mat, gr, co, mv, col, c, ax, h) in self.boxes:
            L.append("box %d %d %d %d %s" % (mat, gr, co, mv, fm(col, c, ax, h)))
        for (mat, mv, col, a, b, r) in self.caps:
            L.append("cap %d %d %s" % (mat, mv, fm(col, a, b, r)))
        for (w, u0, u1, z0, z1) in self.holes:
            L.append("hole %d %s" % (w, fm(u0, u1, z0, z1)))
        for d in self.doors:
            L.append("door %d %s" % (d["wall"], fm(d["u0"], d["u1"], d["zb"], d["h"], d["depth"])))
        for (lo, hi, vel, jit, t, dur, burst, tb, rate, pal, r, dens, nmax, hero, kill) in self.emits:
            L.append("emit %s %s %d %s %d %d" % (fm(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], vel, jit), fm(t, dur, burst, tb, rate), names.index(pal), fm(r, dens, kill), nmax, hero))
        for (ty, piv, ax, p) in self.movers:
            L.append("mover %d %s" % (ty, fm(piv, ax, p)))
        for t, g in self.grav: L.append("grav %f %f" % (t, g))
        for t, g in self.drag: L.append("drag %f %f" % (t, g))
        for t, g in self.swirl: L.append("swirl %f %f" % (t, g))
        L.append("bouncy %f" % self.bouncy); L.append("lane %f %f %f" % self.lane); L.append("herodrag %f" % self.herodrag); L.append("part %f %f %f %f %f" % self.part); L.append("airhi %f %f" % self.airhi); L.append("airlo %f %f" % self.airlo)
        for g in self.guides: L.append("guide " + fm(g))
        for (ty, w, u, z, s, col, e) in self.decals: L.append("decal %d %d %s" % (ty, w, fm(u, z, s, col, e)))
        for n in names: L.append("pal %d %s" % (len(self.pals[n]), fm(srgb_lin(self.pals[n]))))
        with open(path, "w") as f:
            f.write("\n".join(L) + "\n")
        assert len(self.doors) <= 32 and len(self.boxes) < 1024 and len(self.caps) < 2048 and len(self.decals) < 160

    def write_look(self, path):
        k = self.look
        rows = [("light", k["light"]), ("wall", srgb_lin(k["wall"])), ("wall2", srgb_lin(k["wall2"] or k["wall"])), ("wallz", (*k["wallz"], 0)) if k["wall2"] else ("wallz", (0, 1, 0)),
                ("wallpat", (*k["wallpat"], 0)), ("ambtint", k["ambtint"]), ("voidc", srgb_lin(k["voidc"])), ("sky", k["sky"]), ("topb", (k["topb"], 0, 0)),
                ("key", (k["key"], 0, 0)), ("amb", (k["amb"], 0, 0)), ("glowk", (k["glowk"], 0, 0)), ("bloom", (k["bloom"], 0, 0)), ("exposure", (k["exposure"], 0, 0)),
                ("langle", (k["langle"], 0, 0)), ("mmin", (k["mmin"], -900, -899))]
        with open(path, "w") as f:
            for n, a in rows: f.write("%s %.6f %.6f %.6f\n" % (n, *a))
            for z, l in self.lp: f.write("lp %.4f %.4f 0\n" % (z, l))
