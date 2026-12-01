"""Everything drawn over the 3D frame, in skia at any resolution (laid out for 1080x1920 and scaled):
the race timer with its progress bar, the column of face chips in race order, the jet-stream caption, the
countdown, the shot titles, the "Which face wins?" picker card and the podium card."""
import numpy as np
import skia

import settings as S

CREAM, CREAM2, ORANGE = "#F3DCC0", "#D9B48C", "#E8572A"


def _c(h, a=255):
    h = h.lstrip("#")
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(max(0, min(255, a))))


_TF = {}


def font(size, weight="Bold"):
    key = (weight,)
    if key not in _TF:
        st = {"Bold": skia.FontStyle.Bold(), "SemiBold": skia.FontStyle(600, 5, skia.FontStyle.kUpright_Slant),
              "Medium": skia.FontStyle(500, 5, skia.FontStyle.kUpright_Slant)}[weight]
        _TF[key] = skia.Typeface(S.FONT, st)
    return skia.Font(_TF[key], size)


class HUD:
    def __init__(self, racers, w=S.W, h=S.H):
        self.w, self.h, self.k = w, h, w / 1080
        self.names = [n for n, _ in racers]
        self.faces = [skia.Image.fromarray(np.ascontiguousarray(np.dstack([f, np.full(f.shape[:2], 255, np.uint8)])),
                                           colorType=skia.kRGBA_8888_ColorType) for _, f in racers]

    # --- drawing helpers -------------------------------------------------------------------------------------------
    def text(self, c, s, x, y, size, col=CREAM, weight="Bold", align="center", alpha=255, shadow=True):
        f = font(size * self.k, weight); w = f.measureText(s)
        x = x * self.k - (w / 2 if align == "center" else (w if align == "right" else 0)); y = y * self.k
        if shadow:
            p = skia.Paint(AntiAlias=True, Color=_c("#000000", alpha * 0.55),
                           MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6 * self.k))
            c.drawString(s, x, y + 3 * self.k, f, p)
        c.drawString(s, x, y, f, skia.Paint(AntiAlias=True, Color=_c(col, alpha)))

    def face(self, c, i, cx, cy, r, ring=CREAM2, alpha=255, ring_w=4):
        k = self.k; cx, cy, r = cx * k, cy * k, r * k
        c.save(); path = skia.Path(); path.addCircle(cx, cy, r); c.clipPath(path, doAntiAlias=True)
        c.drawImageRect(self.faces[i], skia.Rect(cx - r, cy - r, cx + r, cy + r),
                        skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=alpha / 255))
        c.restore()
        c.drawCircle(cx, cy, r, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=ring_w * k,
                                           Color=_c(ring, alpha)))

    def rrect(self, c, x0, y0, x1, y1, rad, fill, alpha=255, stroke=None):
        k = self.k; rr = skia.RRect.MakeRectXY(skia.Rect(x0 * k, y0 * k, x1 * k, y1 * k), rad * k, rad * k)
        c.drawRRect(rr, skia.Paint(AntiAlias=True, Color=_c(fill, alpha)))
        if stroke:
            c.drawRRect(rr, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2 * k,
                                       Color=_c(stroke, alpha)))

    # --- race overlay ----------------------------------------------------------------------------------------------
    def race(self, c, clock, progress, ranking, caption=None, cap_a=1.0, big=None, big_a=1.0, big_y=330,
             title=None, title_a=1.0, alpha=1.0):
        a = 255 * alpha
        # timer pill
        self.rrect(c, 395, 17, 685, 119, 22, "#0E0B12", a * 0.85, stroke="#2A2430")
        self.text(c, f"{clock:.2f}", 540, 74, 40, "#F4EEE8", "SemiBold", alpha=a, shadow=False)
        self.rrect(c, 420, 94, 660, 106, 6, "#2A2430", a)
        if progress > 0.005:
            k = self.k
            sh = skia.GradientShader.MakeLinear([(420 * k, 0), (660 * k, 0)], [_c("#F0A07A", a), _c(ORANGE, a)])
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(420 * k, 94 * k, (420 + 240 * min(progress, 1)) * k, 106 * k),
                                              6 * k, 6 * k), skia.Paint(AntiAlias=True, Shader=sh))
        # chips, leader on top
        n = len(ranking); top = 1395 + (5 - n) * 72 * 0.5
        self.rrect(c, 17, top, 107, top + 72 * n + 20, 18, "#0E0B12", a * 0.8, stroke="#2A2430")
        for pos, i in enumerate(ranking):
            self.face(c, i, 62, top + 46 + 72 * pos, 28, alpha=a, ring_w=3)
        if caption:
            self.text(c, caption, 540, 190, 30, "#FFFFFF", "SemiBold", alpha=a * cap_a)
        if title:
            self.text(c, title, 540, 310, 58, CREAM, alpha=a * title_a)
        if big:
            self.text(c, big, 540, big_y, 150, CREAM, alpha=a * big_a)

    # --- cards -----------------------------------------------------------------------------------------------------
    def _card_bg(self, c, alpha):
        k = self.k
        sh = skia.GradientShader.MakeRadial((540 * k, 700 * k), 1300 * k, [_c("#4A2E22", 235 * alpha), _c("#0C0807", 245 * alpha)])
        c.drawRect(skia.Rect(0, 0, self.w, self.h), skia.Paint(Shader=sh))

    def picker(self, c, alpha=1.0, pop=1.0):
        self._card_bg(c, alpha); a = 255 * alpha
        lines = S.TITLE.split("\n")
        for j, l in enumerate(lines):
            self.text(c, l, 540, 225 + 82 * j, 68, CREAM, alpha=a)
        n = len(self.names); per = 3 if n > 4 else 2
        for i in range(n):
            row, col = divmod(i, per)
            cnt = min(per, n - row * per); x = 540 + (col - (cnt - 1) / 2) * 330; y = 520 + row * 420
            r = 150 * min(1.0, max(0.0, pop * 1.6 - i * 0.12))
            if r <= 1:
                continue
            self.face(c, i, x, y, r, ring=CREAM2, alpha=a, ring_w=7)
            self.rrect(c, x - 145, y + 175, x + 145, y + 230, 12, "#1A1210", a * 0.9, stroke="#5A4232")
            self.text(c, self.names[i], x, y + 213, 30, "#EBDCCB", "SemiBold", alpha=a, shadow=False)

    def podium(self, c, finish, alpha=1.0):
        self._card_bg(c, alpha); a = 255 * alpha
        order = list(np.argsort(finish)); win = order[0]
        self.text(c, S.WIN_TEXT.format(name=self.names[win]), 540, 430, 62, CREAM, alpha=a)
        base = 1250
        for place, (x, hgt) in zip((1, 0, 2), ((350, 230), (540, 330), (730, 170))):
            if place >= len(order):
                continue
            i = order[place]; k = self.k
            sh = skia.GradientShader.MakeLinear([(0, (base - hgt) * k), (0, base * k)], [_c("#F6E3CA", a), _c("#C9A47E", a)])
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect((x - 85) * k, (base - hgt) * k, (x + 85) * k, base * k), 10 * k, 10 * k),
                        skia.Paint(AntiAlias=True, Shader=sh))
            self.text(c, str(place + 1), x, base - hgt / 2 + 22, 58, "#3B2A1E", alpha=a, shadow=False)
            r = 92 if place == 0 else 70
            fy = base - hgt - 150 - r
            self.face(c, i, x, fy, r, alpha=a, ring_w=6)
            self.text(c, self.names[i], x, fy + r + 46, 30, "#F4EEE8", "SemiBold", alpha=a)
            self.text(c, f"{finish[i]:.2f}s", x, fy + r + 84, 26, "#BFA88F", "Medium", alpha=a)
        y = base + 90
        for place in range(3, len(order)):
            i = order[place]
            self.text(c, f"{place + 1}. {self.names[i]}", 140, y, 32, "#E6D7C6", "Medium", align="left", alpha=a)
            self.text(c, f"+{finish[i] - finish[win]:.2f}s", 940, y, 32, "#E6D7C6", "Medium", align="right", alpha=a)
            c.drawLine(140 * self.k, (y + 26) * self.k, 940 * self.k, (y + 26) * self.k,
                       skia.Paint(Color=_c("#5A4232", a), StrokeWidth=2 * self.k))
            y += 72


def draw(rgb, fn):
    """Draw with fn(canvas) over an RGB uint8 frame and return the new frame."""
    h, w = rgb.shape[:2]
    buf = np.ascontiguousarray(np.dstack([rgb, np.full((h, w), 255, np.uint8)]))
    surf = skia.Surface(buf, colorType=skia.kRGBA_8888_ColorType)
    with surf as c:
        fn(c)
    return buf[..., :3]
