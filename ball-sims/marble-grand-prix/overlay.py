"""Broadcast graphics for the Marble Pop Grand Prix (1920x1080, drawn on top of each frame).

Leaderboard tower, mini map, lap banners, overtake / lead-change toasts, section tags, start lights, captions,
host picture-in-picture, REPLAY tag. Everything is driven by a per-frame state dict from plan.py.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import marbles as MB
import track as T

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.environ.get("MGP_FONT", os.path.join(HERE, "..", "marble-raytrace-kit", "fonts", "Montserrat[wght].ttf"))
W, H = 1920, 1080
PURPLE_D = (30, 18, 60)
PURPLE = (92, 52, 170)
YELLOW = (255, 200, 40)
PINK = (255, 104, 178)
TEAL = (44, 196, 196)
WHITE = (255, 255, 255)
LAV = (206, 190, 255)

_fonts = {}


def font(size, wght=800):
    k = (size, wght)
    if k not in _fonts:
        f = ImageFont.truetype(FONT, size)
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
        _fonts[k] = f
    return _fonts[k]


def text_size(t, f):
    bb = f.getbbox(t)
    return bb[2] - bb[0], bb[3] - bb[1], bb


def blit(dst, spr, x, y, alpha=1.0):
    """dst: HxWx3 uint8; spr: hxwx4 uint8 (straight alpha). x, y: top-left (can be fractional/out of bounds)."""
    if alpha <= 0.003:
        return
    h, w = spr.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(dst.shape[1], x + w), min(dst.shape[0], y + h)
    if x1 <= x0 or y1 <= y0:
        return
    s = spr[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = s[..., 3:4] / 255.0 * alpha
    reg = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (reg * (1 - a) + s[..., :3] * a + 0.5).astype(np.uint8)


def rgba(w, h):
    return Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))


def shadowed(im, blur=6, alpha=110, off=(0, 4)):
    """Adds a soft drop shadow under an RGBA image."""
    pad = blur * 3
    out = rgba(im.width + 2 * pad, im.height + 2 * pad)
    sh = Image.new("L", out.size, 0)
    sh.paste(im.split()[3], (pad + off[0], pad + off[1]))
    sh = sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255)
    shadow = Image.new("RGBA", out.size, (8, 4, 20, 0))
    shadow.putalpha(sh)
    out = Image.alpha_composite(out, shadow)
    out.alpha_composite(im, (pad, pad))
    return out, pad


def arr(im):
    return np.asarray(im.convert("RGBA"))


# ---------------------------------------------------------------- icons
_icons = {}


def icon(i, size):
    k = (i, size)
    if k not in _icons:
        _icons[k] = Image.fromarray(MB.render_icon(i, size, rot=0.7))
    return _icons[k]


# ---------------------------------------------------------------- tower
TOWER_X, TOWER_Y = 34, 30
ROW_H = 38
TOWER_W = 318
HEAD_H = 62


class Tower:
    def __init__(self):
        self.rows = {}
        for i in range(16):
            im = rgba(TOWER_W, ROW_H)
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((0, 2, TOWER_W, ROW_H - 2), 8, fill=PURPLE_D + (226,))
            im.alpha_composite(icon(i, 28), (48, 5))
            col = MB.team_colour(i)
            d.rounded_rectangle((44, 6, 46, ROW_H - 6), 1, fill=col + (255,))
            d.text((86, ROW_H / 2), MB.TEAMS[i]["code"], font=font(24, 800), fill=WHITE, anchor="lm")
            self.rows[i] = im
        self.lead_bg = rgba(TOWER_W, ROW_H)
        ImageDraw.Draw(self.lead_bg).rounded_rectangle((0, 2, TOWER_W, ROW_H - 2), 8, fill=(255, 200, 40, 70))
        self.num = {}
        for p in range(1, 17):
            im = rgba(40, ROW_H)
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((0, 2, 38, ROW_H - 2), 8, fill=(YELLOW if p == 1 else (60, 40, 110)) + (255,))
            d.text((19, ROW_H / 2), str(p), font=font(22, 800), fill=PURPLE_D if p == 1 else WHITE, anchor="mm")
            self.num[p] = arr(im)
        self._gap = {}
        self.rows_a = {i: arr(im) for i, im in self.rows.items()}
        self.lead_a = arr(self.lead_bg)
        logo = rgba(TOWER_W, HEAD_H)
        d = ImageDraw.Draw(logo)
        d.rounded_rectangle((0, 0, TOWER_W, HEAD_H - 4), 14, fill=YELLOW + (255,))
        logo.alpha_composite(icon(16, 44), (10, 7))
        d.text((62, 30), "LAP", font=font(24, 900), fill=(200, 40, 90), anchor="lm")
        self.head = logo
        self._lap = {}
        self.flag = Image.new("RGBA", (26, 18))
        fd = ImageDraw.Draw(self.flag)
        for y in range(3):
            for x in range(4):
                fd.rectangle((x * 6.5, y * 6, x * 6.5 + 6.5, y * 6 + 6), fill=(20, 20, 26, 255) if (x + y) % 2 else (250, 250, 250, 255))

    def head_img(self, lap, laps):
        k = (lap, laps)
        if k not in self._lap:
            im = self.head.copy()
            d = ImageDraw.Draw(im)
            f1 = font(38, 900)
            d.text((120, (HEAD_H - 4) / 2), f"{lap}", font=f1, fill=PURPLE_D, anchor="lm")
            wn = text_size(f"{lap}", f1)[0]
            d.text((132 + wn, (HEAD_H - 4) / 2 + 3), f"/ {laps}", font=font(26, 800), fill=(120, 80, 160),
                   anchor="lm")
            sh, pad = shadowed(im, 6, 120)
            self._lap[k] = (arr(sh), pad)
        return self._lap[k]

    def gap_img(self, s, col=LAV):
        k = (s, col)
        if k not in self._gap:
            im = rgba(130, ROW_H)
            ImageDraw.Draw(im).text((124, ROW_H / 2), s, font=font(20, 700), fill=col, anchor="rm")
            self._gap[k] = arr(im)
        return self._gap[k]

    def draw(self, frame, st, alpha=1.0):
        """st: lap, laps, rows: list of (marble, y_float_row, pos, gap_text, flags)"""
        head, pad = self.head_img(st["lap"], st["laps"])
        blit(frame, head, TOWER_X - pad, TOWER_Y - pad, alpha)
        y0 = TOWER_Y + HEAD_H + 4
        for (m, yrow, pos, gap, flags) in sorted(st["rows"], key=lambda r: -r[1]):
            y = y0 + yrow * ROW_H
            blit(frame, self.rows_a[m], TOWER_X, y, alpha)
            if pos == 1:
                blit(frame, self.lead_a, TOWER_X, y, alpha)
            blit(frame, self.num[pos], TOWER_X, y, alpha)
            if gap:
                blit(frame, self.gap_img(gap, YELLOW if pos == 1 else LAV), TOWER_X + TOWER_W - 136, y, alpha)
            if "fin" in flags:
                blit(frame, arr(self.flag), TOWER_X + 140, y + 10, alpha)
            if "fl" in flags:
                blit(frame, self.fl_img(), TOWER_X + 140, y + 8, alpha)

    def fl_img(self):
        if not hasattr(self, "_fl"):
            im = rgba(28, 24)
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((0, 0, 27, 23), 6, fill=(150, 60, 230, 255))
            d.ellipse((7, 5, 20, 18), outline=WHITE, width=2)
            d.line((13.5, 11.5, 13.5, 7), fill=WHITE, width=2)
            self._fl = arr(im)
        return self._fl


# ---------------------------------------------------------------- mini map
MAP_W, MAP_H = 300, 232
MAP_X, MAP_Y = W - MAP_W - 30, 26


class MiniMap:
    def __init__(self):
        x, z = T.X, T.Z
        self.x0, self.x1 = x.min() - 8, x.max() + 8
        self.z0, self.z1 = z.min() - 8, z.max() + 8
        sc = min((MAP_W - 30) / (self.x1 - self.x0), (MAP_H - 30) / (self.z1 - self.z0))
        self.sc = sc
        self.ox = (MAP_W - sc * (self.x1 - self.x0)) / 2
        self.oz = (MAP_H - sc * (self.z1 - self.z0)) / 2
        ss = 3
        im = Image.new("RGBA", (MAP_W * ss, MAP_H * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, MAP_W * ss - 1, MAP_H * ss - 1), 18 * ss, fill=PURPLE_D + (200,))
        pts = [self.xy(px, pz, ss) for px, pz in zip(x[::4], z[::4])]
        # draw lower parts first so bridges read
        d.line(pts, fill=(255, 255, 255, 255), width=int(9 * ss), joint="curve")
        d.line(pts, fill=(150, 110, 240, 255), width=int(5 * ss), joint="curve")
        fx, fz = T.interp(T.CEN, T.FINISH_S)[[0, 2]]
        cx, cy = self.xy(fx, fz, ss)
        d.rectangle((cx - 4 * ss, cy - 4 * ss, cx + 4 * ss, cy + 4 * ss), fill=(255, 255, 255, 255))
        tx, ty = self.xy(T.LIFT_XZ[0], T.LIFT_XZ[1], ss)
        d.ellipse((tx - 6 * ss, ty - 6 * ss, tx + 6 * ss, ty + 6 * ss), fill=PINK + (255,), outline=WHITE,
                  width=2 * ss)
        im = im.resize((MAP_W, MAP_H), Image.LANCZOS)
        sh, pad = shadowed(im, 6, 110)
        self.bg = arr(sh)
        self.pad = pad
        self.dots = {}
        for i in range(17):
            r = 7 if i < 16 else 8
            dimg = rgba(2 * r + 4, 2 * r + 4)
            dd = ImageDraw.Draw(dimg)
            dd.ellipse((1, 1, 2 * r + 2, 2 * r + 2), fill=(20, 12, 40, 255))
            dimg.alpha_composite(icon(i, 2 * r), (2, 2))
            self.dots[i] = arr(dimg)
        ring = rgba(26, 26)
        ImageDraw.Draw(ring).ellipse((1, 1, 24, 24), outline=YELLOW + (255,), width=3)
        self.ring = arr(ring)

    def xy(self, px, pz, ss=1):
        return ((self.ox + (px - self.x0) * self.sc) * ss, (self.oz + (pz - self.z0) * self.sc) * ss)

    def draw(self, frame, dots, leader=None, alpha=1.0):
        blit(frame, self.bg, MAP_X - self.pad, MAP_Y - self.pad, alpha)
        for (i, px, pz) in sorted(dots, key=lambda d: (d[0] == leader)):
            x, y = self.xy(px, pz)
            spr = self.dots[i]
            blit(frame, spr, MAP_X + x - spr.shape[1] / 2, MAP_Y + y - spr.shape[0] / 2, alpha)
            if i == leader:
                blit(frame, self.ring, MAP_X + x - 13, MAP_Y + y - 13, alpha)


# ---------------------------------------------------------------- banners, tags, captions
_cache = {}


def pill(text, size=30, fg=WHITE, bg=PURPLE, padx=26, h=None, wght=900, icon_i=None, radius=None, stroke=None):
    k = ("pill", text, size, fg, bg, padx, h, wght, icon_i, radius, stroke)
    if k in _cache:
        return _cache[k]
    f = font(size, wght)
    tw, th, bb = text_size(text, f)
    hh = h or int(size * 1.9)
    iw = hh - 10 if icon_i is not None else 0
    w = tw + 2 * padx + iw
    im = rgba(w, hh)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, hh - 1), radius or hh // 2, fill=bg + (255,),
                        outline=(stroke + (255,)) if stroke else None, width=3 if stroke else 0)
    if icon_i is not None:
        im.alpha_composite(icon(icon_i, hh - 14), (padx - 6, 7))
    d.text((padx + iw + tw / 2, hh / 2), text, font=f, fill=fg, anchor="mm")
    sh, pad = shadowed(im, 7, 130)
    _cache[k] = (arr(sh), pad, w, hh)
    return _cache[k]


def draw_pill(frame, text, cx, cy, alpha=1.0, scale_in=1.0, **kw):
    spr, pad, w, hh = pill(text, **kw)
    blit(frame, spr, cx - w / 2 - pad, cy - hh / 2 - pad, alpha)


def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def anim_alpha(t, t0, dur, fade=0.25):
    if t < t0 or t > t0 + dur:
        return 0.0
    return min(1.0, (t - t0) / fade, (t0 + dur - t) / fade)


def lap_banner(text, big=False):
    k = ("lap", text, big)
    if k in _cache:
        return _cache[k]
    if big:
        f = font(92, 900)
        tw, th, bb = text_size(text, f)
        w, hh = tw + 200, 150
        im = rgba(w, hh)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, hh - 1), 30, fill=PURPLE_D + (240,))
        sq = 25
        for y in range(2):
            for x in range(w // sq + 1):
                c = (20, 20, 26, 255) if (x + y) % 2 else (250, 250, 250, 255)
                d.rectangle((x * sq, y * sq, x * sq + sq, y * sq + sq), fill=c)
                d.rectangle((x * sq, hh - 50 + y * sq, x * sq + sq, hh - 50 + y * sq + sq), fill=c)
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, hh - 1), 30, fill=255)
        im.putalpha(Image.fromarray(np.minimum(np.asarray(im.split()[3]), np.asarray(mask))))
        d = ImageDraw.Draw(im)
        d.text((w / 2, hh / 2), text, font=f, fill=YELLOW, anchor="mm", stroke_width=4, stroke_fill=PURPLE_D)
    else:
        f = font(54, 900)
        tw, th, bb = text_size(text, f)
        w, hh = tw + 90, 92
        im = rgba(w, hh)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, hh - 1), 46, fill=YELLOW + (255,))
        d.text((w / 2, hh / 2), text, font=f, fill=PURPLE_D, anchor="mm")
    sh, pad = shadowed(im, 10, 140)
    _cache[k] = (arr(sh), pad, w, hh)
    return _cache[k]


def draw_banner(frame, text, t, t0, dur=1.6, big=False, y=150):
    if not (t0 <= t <= t0 + dur):
        return
    spr, pad, w, hh = lap_banner(text, big)
    k = ease_out((t - t0) / 0.3)
    out = ease_out((t0 + dur - t) / 0.3)
    a = min(k, out)
    yy = y - 40 * (1 - k)
    blit(frame, spr, W / 2 - w / 2 - pad, yy - hh / 2 - pad, a)


def toast(kind, a, b=None, extra=""):
    """Overtake / lead change toast: icons + codes."""
    k = ("toast", kind, a, b, extra)
    if k in _cache:
        return _cache[k]
    title = {"pass": "OVERTAKE", "lead": "NEW LEADER!", "fl": "FASTEST LAP", "hop": "BIG BUMP!", "win": "WINNER!",
             "stall": "STALLED!", "stuck": "STUCK!", "rescue": "TO THE RESCUE!"}[kind]
    tc = {"pass": TEAL, "lead": YELLOW, "fl": (170, 90, 255), "hop": PINK, "win": YELLOW, "stall": PINK,
          "stuck": PINK, "rescue": TEAL}[kind]
    hh = 64
    f1 = font(22, 900)
    f2 = font(30, 900)
    parts = [MB.TEAMS[a]["code"]]
    w1 = text_size(title, f1)[0] + 30
    if b is not None:
        body = f"{MB.TEAMS[a]['code']}  ▶  {MB.TEAMS[b]['code']}"
    else:
        body = f"{MB.TEAMS[a]['name'].upper()}" + (f"  {extra}" if extra else "")
    w2 = text_size(body, f2)[0]
    w = w1 + 56 + w2 + (56 if b is not None else 0) + 40
    im = rgba(w, hh)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, hh - 1), 16, fill=PURPLE_D + (238,))
    d.rounded_rectangle((0, 0, w1, hh - 1), 16, fill=tc + (255,))
    d.rectangle((w1 - 16, 0, w1, hh - 1), fill=tc + (255,))
    d.text((w1 / 2, hh / 2), title, font=f1, fill=PURPLE_D, anchor="mm")
    x = w1 + 14
    im.alpha_composite(icon(a, 44), (x, 10))
    x += 54
    d.text((x, hh / 2), body, font=f2, fill=WHITE, anchor="lm")
    if b is not None:
        im.alpha_composite(icon(b, 44), (w - 58, 10))
    sh, pad = shadowed(im, 8, 130)
    _cache[k] = (arr(sh), pad, w, hh)
    return _cache[k]


def draw_toast(frame, spec, t, t0, dur=2.8, y=34, x0=378):
    if not (t0 <= t <= t0 + dur):
        return
    spr, pad, w, hh = toast(*spec)
    k = ease_out((t - t0) / 0.28)
    out = ease_out((t0 + dur - t) / 0.28)
    x = x0 + (1 - k) * -60
    blit(frame, spr, x - pad, y - pad, min(k, out))


def section_tag(name):
    k = ("sec", name)
    if k in _cache:
        return _cache[k]
    f = font(28, 900)
    tw = text_size(name, f)[0]
    hh = 54
    w = tw + 70
    im = rgba(w, hh)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, hh - 1), 14, fill=PURPLE_D + (225,))
    d.rounded_rectangle((0, 0, 14, hh - 1), 7, fill=PINK + (255,))
    d.text((40, hh / 2), name, font=f, fill=WHITE, anchor="lm")
    sh, pad = shadowed(im, 7, 110)
    _cache[k] = (arr(sh), pad, w, hh)
    return _cache[k]


def draw_section(frame, name, t, t0, dur=2.6, y=H - 122):
    if not (t0 <= t <= t0 + dur):
        return
    spr, pad, w, hh = section_tag(name)
    k = ease_out((t - t0) / 0.3)
    out = ease_out((t0 + dur - t) / 0.3)
    blit(frame, spr, 34 - pad - (1 - k) * 40, y - pad, min(k, out))


def caption_img(text, wrap=1080):
    k = ("cap", text, wrap)
    if k in _cache:
        return _cache[k]
    f = font(38, 750)
    words = text.split()
    lines, cur = [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if text_size(trial, f)[0] > wrap and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = trial
    lines.append(cur)
    lh = 50
    wmax = max(text_size(l, f)[0] for l in lines)
    im = rgba(wmax + 60, lh * len(lines) + 24)
    d = ImageDraw.Draw(im)
    for k_, l in enumerate(lines):
        d.text((im.width / 2, 12 + lh * k_ + lh / 2), l, font=f, fill=WHITE, anchor="mm", stroke_width=5,
               stroke_fill=(24, 12, 44))
    _cache[k] = arr(im)
    return _cache[k]


def draw_caption(frame, text, alpha=1.0, y=H - 62, pip=False):
    spr = caption_img(text, 960 if pip else 1080)
    cx = 935 if pip else W / 2
    blit(frame, spr, cx - spr.shape[1] / 2, y - spr.shape[0], alpha)


def start_lights(frame, n_on, out=False, alpha=1.0):
    k = ("lights", n_on)
    if k not in _cache:
        w, hh = 5 * 96 + 40, 130
        im = rgba(w, hh)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, hh - 1), 26, fill=(14, 10, 24, 235))
        for i in range(5):
            cx = 20 + 48 + i * 96
            on = i < n_on
            if on:
                for r, a in ((46, 60), (40, 120)):
                    d.ellipse((cx - r, 65 - r, cx + r, 65 + r), fill=(255, 40, 50, a))
            d.ellipse((cx - 34, 31, cx + 34, 99), fill=(255, 44, 56, 255) if on else (52, 20, 28, 255))
        sh, pad = shadowed(im, 8, 140)
        _cache[k] = (arr(sh), pad, w, hh)
    spr, pad, w, hh = _cache[k]
    blit(frame, spr, W / 2 - w / 2 - pad, 60 - pad, alpha)


def replay_tag(frame, t, alpha=1.0):
    k = ("replay",)
    if k not in _cache:
        _cache[k] = pill("REPLAY", size=30, fg=PURPLE_D, bg=YELLOW, padx=30)
    spr, pad, w, hh = _cache[k]
    blit(frame, spr, W - w - 40 - pad, H - 120 - pad, alpha)
    # blinking dot
    if int(t * 2) % 2 == 0:
        dot = pill("●", size=24, fg=(230, 30, 60), bg=YELLOW, padx=6)
        blit(frame, dot[0], W - w - 40 - pad - 40, H - 118 - pad, alpha)


def pip_frame(img, w=420, h=236):
    """Host picture-in-picture: rounded corners, border, LIVE chip."""
    k = ("pipmask", w, h)
    if k not in _cache:
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 22, fill=255)
        border = rgba(w + 12, h + 12)
        ImageDraw.Draw(border).rounded_rectangle((0, 0, w + 11, h + 11), 28, fill=YELLOW + (255,))
        sh, pad = shadowed(border, 10, 140)
        chip = rgba(92, 34)
        cd = ImageDraw.Draw(chip)
        cd.rounded_rectangle((0, 0, 91, 33), 10, fill=(230, 30, 60, 255))
        cd.text((46, 17), "LIVE", font=font(20, 900), fill=WHITE, anchor="mm")
        _cache[k] = (np.asarray(m)[..., None] / 255.0, arr(sh), pad, arr(chip))
    return _cache[k]


def draw_pip(frame, img, alpha=1.0, x=None, y=None, w=420, h=236):
    if alpha <= 0.003 or img is None:
        return
    mask, border, pad, chip = pip_frame(img, w, h)
    x = W - w - 36 if x is None else x
    y = H - h - 36 if y is None else y
    blit(frame, border, x - 6 - pad, y - 6 - pad, alpha)
    im = np.asarray(Image.fromarray(img).resize((w, h), Image.LANCZOS))
    spr = np.concatenate([im, (mask * 255).astype(np.uint8)], -1)
    blit(frame, spr, x, y, alpha)
    blit(frame, chip, x + 14, y + 14, alpha)
