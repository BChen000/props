"""Text and HUD over each frame (PIL, Montserrat ExtraBold from ../marble-raytrace-kit/fonts), for both games.

Both: the two-line title, a row of colour chips, a status line near the bottom, the gold crown (../crown-icon),
the winner box and confetti (the look of ../marble-spin-dish/overlays.py).
Curling: whose turn it is (their chip grows a white ring), a small crown over the current leader that jumps to each
new leader with a NEW LEADER! label, KNOCKED AWAY! next to a marble that gets hit out of the lead, LAST SHOT!, and a
measuring ring that grows from the button to the closest marble.
Pool: an aim line before every shot, <COLOUR> IS OUT! with an X on its chip, SCRATCH!, FINAL 2!.
Golf: whose putt it is, SO CLOSE! over a marble that just misses the hole, HOLE IN ONE!.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import settings as C

HERE = os.path.dirname(os.path.abspath(__file__))
_FONTS = {}
_CROWN = []


def crown_sprite():
    if not _CROWN:
        import skia
        sys.path.insert(0, os.path.join(HERE, "..", "crown-icon"))
        from crown_icon import draw_crown
        s = 5.0
        w, h = int(112 * s), int(86 * s)
        surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType))
        cv = surf.getCanvas()
        cv.clear(skia.ColorTRANSPARENT)
        draw_crown(cv, w / 2, h / 2 + 4 * s, s=s, glow=1.0)
        a = surf.makeImageSnapshot().toarray().astype(np.float32)
        al = a[..., 3:4]
        a[..., :3] = np.where(al > 0, a[..., :3] * 255.0 / np.maximum(al, 1), 0)
        _CROWN.append(Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8), "RGBA"))
    return _CROWN[0]


def paste_rgba(dst, spr, x, y):
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(spr.width, dst.width - x), min(spr.height, dst.height - y)
    if sx1 > sx0 and sy1 > sy0:
        dst.alpha_composite(spr, (x + sx0, y + sy0), (sx0, sy0, sx1, sy1))


def font(px, wght=800):
    key = (px, wght)
    if key not in _FONTS:
        import compositor as CO
        f = ImageFont.truetype(CO.find_font(), px)
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
        _FONTS[key] = f
    return _FONTS[key]


def pop_scale(dt):
    keys = [(0.00, 0.55), (0.06, 0.9), (0.12, 1.12), (0.19, 1.06), (0.27, 1.0)]
    if dt <= 0:
        return 0.55
    for (a, sa), (b, sb) in zip(keys[:-1], keys[1:]):
        if dt < b:
            return sa + (sb - sa) * (dt - a) / (b - a)
    return 1.0


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


class Overlay:
    def __init__(self, tl, project):
        self.tl = tl
        self.project = project
        self.k = C.W / 1080.0
        ev = tl["events"]
        self.ev = ev
        self.names = tl["names"]
        self.col = dict(zip(tl["names"], tl["colors"]))
        self.t_win, self.winner = next((t, v) for t, kind, v in ev if kind == "winner")
        self.shots = [(t, v) for t, kind, v in ev if kind == "shot"]
        self.leads = [(t, v) for t, kind, v in ev if kind == "lead"]
        self.knocks = [(t, v) for t, kind, v in ev if kind == "knock"]
        self.t_last = next((t for t, kind, _ in ev if kind == "last_shot"), None)
        self.measure = next(((t, v) for t, kind, v in ev if kind == "measure"), None)
        self.outs = [(t, v) for t, kind, v in ev if kind == "out"]
        self.nears = [(t, v) for t, kind, v in ev if kind == "near"]
        self.hole = next(((t, v) for t, kind, v in ev if kind == "hole"), None)
        self.scratches = [t for t, kind, _ in ev if kind == "scratch"]
        self.chip_names = [m[0] for m in C.MARBLES]
        rng = np.random.default_rng(5)
        n = 150
        self.conf = dict(x=rng.uniform(0, C.W, n), y0=rng.uniform(-0.6, -0.02, n) * C.H, vy=rng.uniform(0.35, 0.6, n) * C.H,
                         vx=rng.uniform(-60, 60, n) * self.k, rot=rng.uniform(0, 6.3, n), vr=rng.uniform(-7, 7, n),
                         col=[C.MARBLES[i][1] for i in rng.integers(0, len(C.MARBLES), n)],
                         w=rng.uniform(10, 18, n) * self.k)

    # ------------------------------------------------------------------------------------------------ helpers
    def text(self, dr, s, cx, cy, px, fill, scale=1.0, stroke=None, alpha=255):
        px = max(4, int(round(px * self.k * scale)))
        f = font(px)
        sw = max(1, int(round(stroke if stroke is not None else 0.11 * px)))
        bb = dr.textbbox((0, 0), s, font=f, stroke_width=sw)
        dr.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), s, font=f, fill=(*fill, alpha),
                stroke_width=sw, stroke_fill=(16, 12, 24, alpha))

    def marble_px(self, f, i):
        c = np.asarray(self.tl["pos"][f, i], float)
        x0, y0 = self.project(c)
        x1, _ = self.project(c + np.array([C.R, 0.0, 0.0]))
        return x0, y0, abs(x1 - x0)

    def crown_on(self, im, f, i, dt, size=5.6, lift=2.4):
        x0, y0, pr = self.marble_px(f, i)
        s = pop_scale(dt)
        spr = crown_sprite()
        w = size * pr * s
        h = w * spr.height / spr.width
        spr = spr.resize((max(2, int(w)), max(2, int(h))), Image.LANCZOS)
        cy = y0 - pr * (lift + 0.15 * math.sin(dt * 5.0))
        paste_rgba(im, spr, x0 - spr.width / 2, cy - spr.height / 2)

    def ring(self, dr, r, width, fill, alpha):
        y = C.FELT_Y + 0.03
        a = np.linspace(0, 2 * math.pi, 160)
        pts = [self.project(np.array([C.TARGET[0] + r * math.cos(t), y, C.TARGET[1] + r * math.sin(t)])) for t in a]
        dr.line([(float(x), float(yy)) for x, yy in pts], fill=(*fill, alpha), width=max(2, int(width * self.k)),
                joint="curve")

    # ------------------------------------------------------------------------------------------------ status
    def status(self, t):
        if t >= self.t_win:
            return None
        if C.GAME == "golf":
            if self.hole and t >= self.hole[0]:
                return ("HOLE IN ONE!", 88, C.HIGHLIGHT, self.hole[0])
            shot = [(tt, v) for tt, v in self.shots if tt <= t + 0.25]
            if not shot:
                return ("PICK YOUR COLOR!", 70, C.HIGHLIGHT, 0.0)
            tt, (nm, _) = shot[-1]
            return (f"{nm}'S PUTT", 70, self.col[nm], tt - 0.25)
        if C.GAME == "curling":
            if self.measure and t >= self.measure[0]:
                return ("WHO'S CLOSEST?", 72, C.HIGHLIGHT, self.measure[0])
            shot = [(tt, v) for tt, v in self.shots if tt <= t + 0.25]
            if not shot:
                return ("PICK YOUR COLOR!", 70, C.HIGHLIGHT, 0.0)
            tt, (nm, _) = shot[-1]
            if self.t_last is not None and abs(tt - self.t_last) < 1e-6 and t - (tt - 0.25) < 1.0:
                return ("LAST SHOT!", 80, C.HIGHLIGHT, tt - 0.25)
            return (f"{nm}'S TURN", 70, self.col[nm], tt - 0.25 + (1.0 if self.t_last == tt else 0.0))
        recent = [(tt, v) for tt, v in self.outs if tt <= t]
        sc = [tt for tt in self.scratches if tt <= t]
        if sc and t - sc[-1] < 1.2 and (not recent or sc[-1] > recent[-1][0]):
            return ("SCRATCH!", 72, (255, 255, 255), sc[-1])
        if recent and t - recent[-1][0] < 1.6:
            tt, nm = recent[-1]
            burst = sum(1 for t2, _ in recent if tt - t2 < 1.2)
            if burst >= 2:
                return ("DOUBLE KNOCKOUT!", 70, C.HIGHLIGHT, tt)
            return (f"{nm} IS OUT!", 76, self.col[nm], tt)
        if not recent:
            return ("PICK YOUR COLOR!", 70, C.HIGHLIGHT, 0.0)
        left = len(C.MARBLES) - len(recent)
        if left == 2:
            return ("FINAL 2!", 86, C.HIGHLIGHT, recent[-1][0] + 1.6)
        return (f"{left} LEFT", 70, C.TEXT_FILL, recent[-1][0] + 1.6)

    # ------------------------------------------------------------------------------------------------ draw
    def draw(self, img, f, pos):
        t = f / C.FPS
        im = Image.fromarray(img).convert("RGBA")
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lay)
        W, H = C.W, C.H
        if C.GAME == "curling":
            self.curling_layer(dr, im, f, t)
        elif C.GAME == "golf":
            self.golf_layer(dr, f, t)
        else:
            self.pool_layer(dr, f, t)
        self.text(dr, C.TITLE1, W / 2, H * C.TITLE_Y, 78, C.TEXT_FILL)
        self.text(dr, C.TITLE2, W / 2, H * (C.TITLE_Y + 0.042), 78, C.HIGHLIGHT)
        self.chips(dr, t)
        st = self.status(t)
        if st:
            s, px, col, t0 = st
            self.text(dr, s, W / 2, H * C.STATUS_Y, px, col, pop_scale(t - t0))
        out = Image.alpha_composite(im, lay)
        if t >= self.t_win:
            i = self.names.index(self.winner)
            self.crown_on(out, f, i, t - self.t_win - 0.1)
            lay2 = Image.new("RGBA", out.size, (0, 0, 0, 0))
            d2 = ImageDraw.Draw(lay2)
            self.win_box(d2, t - self.t_win)
            self.confetti(d2, t - self.t_win)
            out = Image.alpha_composite(out, lay2)
        return np.asarray(out.convert("RGB"))

    def curling_layer(self, dr, im, f, t):
        if self.measure and t >= self.measure[0]:
            t0, rank = self.measure
            nm, i, d = rank[0]
            u = ease((t - t0) / 1.15)
            a = 255 if t < self.t_win + 1.4 else int(max(0, 255 * (1 - (t - self.t_win - 1.4) / 0.6)))
            if a > 0:                                   # the ring grows from the button to the winner's centre
                self.ring(dr, max(0.2, d * u), 11, (16, 12, 24), int(a * 0.6))
                self.ring(dr, max(0.2, d * u), 6, C.HIGHLIGHT, a)
            return
        for tk, (nm, i) in self.knocks:
            dt = t - tk
            if 0 <= dt < 1.2:
                x, y, pr = self.marble_px(f, i)
                a = 255 if dt < 0.9 else int(255 * (1.2 - dt) / 0.3)
                self.text(dr, "KNOCKED AWAY!", x, y - pr * 2.6, 40, (255, 255, 255), pop_scale(dt), alpha=a)
        lead = [(tt, v) for tt, v in self.leads if tt <= t]
        if lead and t < (self.measure[0] if self.measure else 1e9):
            tt, (nm, i) = lead[-1]
            if self.tl["vis"][f, i]:
                self.crown_on(im, f, i, t - tt, size=3.6, lift=2.0)
                dt = t - tt
                if len(lead) > 1 and dt < 1.3:          # a new leader: the crown jumps over and a label pops up
                    x, y, pr = self.marble_px(f, i)
                    a = 255 if dt < 1.0 else int(255 * (1.3 - dt) / 0.3)
                    self.text(dr, "NEW LEADER!", x, y - pr * 4.3, 44, self.col[nm], pop_scale(dt), alpha=a)

    def golf_layer(self, dr, f, t):
        for tn, (nm, i) in self.nears:
            dt = t - tn
            if 0 <= dt < 1.1 and t < self.t_win:
                x, y, pr = self.marble_px(f, i)
                a = 255 if dt < 0.8 else int(255 * (1.1 - dt) / 0.3)
                self.text(dr, "SO CLOSE!", x, y - pr * 2.8, 44, (255, 255, 255), pop_scale(dt), alpha=a)

    def pool_layer(self, dr, f, t):
        for ts, (ux, uz, v) in self.shots:
            dt = ts - t
            if 0 <= dt < 0.62:
                c = np.asarray(self.tl["pos"][f, 0], float)
                a = int(220 * min(1.0, (0.62 - dt) / 0.25))
                L = 4 + 18 * min(1.0, (0.62 - dt) / 0.35)
                for s in np.arange(1.6, L, 1.1):
                    p = c + np.array([ux * s, 0.0, uz * s])
                    x, y = self.project(p)
                    rr = 5 * self.k
                    dr.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, a))

    def chips(self, dr, t):
        n = len(self.chip_names)
        r = 30 * self.k
        step = 84 * self.k
        cy = C.H * C.CHIPS_Y
        x0 = C.W / 2 - step * (n - 1) / 2
        outs = {nm: tt for tt, nm in self.outs}
        cur = None
        if C.GAME in ("curling", "golf") and t < (self.measure[0] if self.measure else
                                                   (self.hole[0] if self.hole else 1e9)):
            sh = [(tt, v) for tt, v in self.shots if tt - 0.25 <= t]
            cur = sh[-1][1][0] if sh else None
        for i, nm in enumerate(self.chip_names):
            col = self.col[nm]
            cx = x0 + i * step
            out = nm in outs and t >= outs[nm]
            rr = r
            if nm == self.winner and t >= self.t_win:
                gw = 6 * self.k * (1 + 0.15 * math.sin((t - self.t_win) * 8))
                dr.ellipse([cx - r - gw, cy - r - gw, cx + r + gw, cy + r + gw], fill=(255, 205, 70, 255))
            elif nm == cur:
                tt = next(tt for tt, v in self.shots if v[0] == nm)
                rr = r * (1.0 + 0.18 * pop_scale(t - tt + 0.25))
                gw = 6 * self.k
                dr.ellipse([cx - rr - gw, cy - rr - gw, cx + rr + gw, cy + rr + gw], fill=(255, 255, 255, 255))
            o = 3 * self.k
            dr.ellipse([cx - rr - o, cy - rr - o, cx + rr + o, cy + rr + o], fill=(16, 12, 24, 255))
            fill = tuple(int(v * 0.42 + 28) for v in col) if out else col
            dr.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(*fill, 255))
            hl = 0.45 * rr
            dr.ellipse([cx - rr * 0.55 - hl / 2, cy - rr * 0.55 - hl / 2, cx - rr * 0.55 + hl / 2, cy - rr * 0.55 + hl / 2],
                       fill=(255, 255, 255, 50 if out else 110))
            if out:
                s = pop_scale(t - outs[nm])
                a = 0.5 * r * s
                w = max(2, int(6 * self.k))
                dr.line([cx - a, cy - a, cx + a, cy + a], fill=(255, 255, 255, 255), width=w)
                dr.line([cx - a, cy + a, cx + a, cy - a], fill=(255, 255, 255, 255), width=w)

    def win_box(self, dr, dt):
        nm = self.winner
        s = pop_scale(dt)
        bw, bh = 620 * self.k * s, 112 * self.k * s
        cx, cy = C.W / 2, C.H * C.STATUS_Y
        dr.rounded_rectangle([cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2], radius=22 * self.k * s,
                             fill=(28, 24, 34, 225))
        self.text(dr, f"{nm} WINS!", cx, cy, 84, self.col[nm], s, stroke=5 * self.k * s)

    def confetti(self, dr, dt):
        c = self.conf
        y = c["y0"] + c["vy"] * dt
        x = c["x"] + c["vx"] * dt + 22 * self.k * np.sin(dt * 3 + c["rot"])
        for i in range(len(y)):
            if y[i] < -20 or y[i] > C.H + 20:
                continue
            a = c["rot"][i] + c["vr"][i] * dt
            w, h = c["w"][i], c["w"][i] * 0.55 * (0.35 + 0.65 * abs(math.cos(a * 1.3)))
            ca, sa = math.cos(a), math.sin(a)
            pts = [(x[i] + ca * px - sa * py, y[i] + sa * px + ca * py) for px, py in
                   ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
            dr.polygon(pts, fill=(*c["col"][i], 255))
