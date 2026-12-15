"""Tiles whose colours change during the video: each round has its own gradient, and the first marble of a round
paints it down the stairs, tile by tile, as it lands on each one.

How: the set is path-traced twice, with every tile white (albedo WHITE) and with every tile black. The black pass
holds the tiles' specular highlights; white minus black is their diffuse light at albedo WHITE. Each frame,
PaletteCompositor rebuilds the tile pixels as specular + diffuse * colour / WHITE, so highlights stay white and any
gradient is exact, then hands over to the kit's compositor for marbles, glows and shadows.
"""
import numpy as np

import compositor as C

# ===================================================================== SETTINGS (shipped values)
WHITE = 0.75            # tile albedo of the white pass
XFADE = 0.22            # s, a tile's change from one gradient to the next
LEAD = 0.05             # s, the change starts this long before the marble lands
# ================================================================= END SETTINGS


def _lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


class Repaint:
    """colors(t) -> (T, 3) linear tile colours. Round r's gradient reaches tile k when round r's first marble lands
    on it (switch_times[r][k])."""

    def __init__(self, D, names, switch_times):
        from designs import gradient
        self.P = [np.array([_lin(c) for c in gradient(D.PALETTES[n]["keys"], D.T)]) for n in names]
        self.sw = [np.asarray(s, float) for s in switch_times]

    def __call__(self, t):
        out = self.P[0].copy()
        for r in range(1, len(self.P)):
            u = np.clip((t - (self.sw[r] - LEAD)) / XFADE, 0.0, 1.0)
            w = (u * u * (3 - 2 * u))[:, None]
            out = out * (1 - w) + self.P[r] * w
        return out


def switch_times(D, tl, n_rounds, start=False):
    """Per round, when its first marble lands on each tile (round 0: from the start). start=True (a design with a
    START_PALETTE): one more entry in front, for the colours before any marble, and round 0 paints too."""
    import choreo
    out = [np.full(D.T, -1.0)]
    for r in range(0 if start else 1, n_rounds):
        first = min(b for (rr, b) in tl["entries"] if rr == r)
        out.append(np.array([choreo.beat_time(D, first + k) for k in range(D.T)]))
    return out


class PaletteCompositor(C.Compositor):
    def __init__(self, gwhite, gblack, tile_oids, colors_fn, *args, paint=(), **kw):
        """paint: more object ids that take a tile's colour without glowing, as (oid, tile) pairs."""
        super().__init__(gwhite, *args, **kw)
        H2, W2 = self.I.shape
        lut = np.full(256, -1, np.int32)
        for k, oid in enumerate(tile_oids):
            lut[oid] = k
        for oid, k in paint:
            lut[oid] = k
        kk2 = lut[self.I].ravel()
        sel = np.flatnonzero(kk2 >= 0)
        self.sel, self.kk = sel, kk2[sel]
        DB = np.fromfile(gblack + "_D.f32", np.float32).reshape(-1, 3)
        D, A, O = self.D.reshape(-1, 3), self.A.reshape(-1, 3), self.O.reshape(-1, 3)
        self.Dspec = DB[sel].copy()
        self.Ddiff = ((D[sel] - DB[sel]) / WHITE).astype(np.float32)
        self.Adiff = (A[sel] / WHITE).astype(np.float32)
        self.Osel = O[sel].copy()
        y2, x2 = np.divmod(sel, W2)
        self.par = ((y2 // 2) * (W2 // 2) + x2 // 2).astype(np.int64)
        self.par_u = np.unique(self.par)
        self.npx = (H2 // 2) * (W2 // 2)
        if self.GA is not None:
            self.ga = self.GA.reshape(-1)[sel][:, None]
            self.gc = self.GC.reshape(-1, 3)[sel]
        L1 = self.L1.reshape(-1, 3)
        L1 -= self._down(self._mix(D[sel] + A[sel] + O[sel]))
        self._contrib = np.zeros_like(L1)
        self.colors_fn = colors_fn
        self.n_tiles = len(tile_oids)
        self._last = None
        self.vig1 = self.vig.reshape(-1, 1)

    def _mix(self, v):
        return v * (1 - self.ga) + self.gc if self.GA is not None else v

    def _down(self, v):
        out = np.zeros((self.npx, 3), np.float32)
        for c in range(3):
            out[:, c] = np.bincount(self.par, weights=v[:, c], minlength=self.npx) * 0.25
        return out

    def set_colors(self, cols):
        cols = np.asarray(cols, np.float32)
        if self._last is not None and np.abs(cols - self._last).max() < 1e-5:
            return
        L1 = self.L1.reshape(-1, 3)
        D, A = self.D.reshape(-1, 3), self.A.reshape(-1, 3)
        m = cols[self.kk]
        d = self.Dspec + self.Ddiff * m
        a = self.Adiff * m
        D[self.sel] = d
        A[self.sel] = a
        new = self._down(self._mix(d + a + self.Osel))
        L1 += new - self._contrib
        self._contrib = new
        u = self.par_u
        s8 = self.static8.reshape(-1, 3)
        s8[u] = (C.tonemap(L1[u] * self.vig1[u]) * 255 + 0.5).astype(np.uint8)
        for k in range(self.n_tiles):
            self.glow_col[k] = cols[k].astype(np.float64)
        self._last = cols

    def render(self, f, title=True, watermark=True):
        self.set_colors(self.colors_fn(f / C.S.FPS))
        return super().render(f, title=title, watermark=watermark)
