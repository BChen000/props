"""Paints the Marble Pop team marbles onto a path-traced G-buffer at canvas resolution (adapted from
ball-sims/marble-raytrace-kit/compositor.py).

Differences from the kit: the G-buffer is the canvas itself (no 2x downsample; the virtual camera crops and scales
the canvas afterwards), marbles carry patterns that turn with their rolling orientation (with spin blur), metal
marbles reflect the room, lighting comes from envtab, and there are no titles (overlays are drawn later).
"""
import math
import os
import sys

import numpy as np
import scipy.ndimage as ndi

import marbles as MB

F0 = 0.05
SH_MAXD = 10.0
AO_MAXD = 3.0
S = None


def configure(scene):
    global S, W, H, R, CAM, FWD, RIGHT, UP, TH, ASP, FOC, L, LANG, LCOL, A_COL, B_ROW, ESKY
    global _PB1, _PB2, FWD32, RIGHT32, UP32, CAM32, A32, B32
    S = scene
    W, H = S.W, S.H
    R = S.R
    CAM, FWD, RIGHT, UP = S.camera()
    TH = math.tan(S.CAM_FOVY / 2)
    ASP = W / H
    FOC = (H / 2) / TH
    L = S.light_dir()
    LANG = S.LIGHT_ANG
    LCOL = S.LIGHT_COL
    A_COL = ((np.arange(W) + 0.5) / W * 2 - 1) * TH * ASP
    B_ROW = (1 - (np.arange(H) + 0.5) / H * 2) * TH
    ESKY = _esky_up()
    _PB1 = np.cross(L, [0.0, 0.0, 1.0])
    _PB1 /= np.linalg.norm(_PB1)
    _PB2 = np.cross(L, _PB1)
    FWD32, RIGHT32, UP32, CAM32 = (v.astype(np.float32) for v in (FWD, RIGHT, UP, CAM))
    A32, B32 = A_COL.astype(np.float32), B_ROW.astype(np.float32)


def sky_rad(d):
    h = np.sqrt(np.clip(d[..., 1], 0, 1))[..., None]
    return S.SKY_H * (1 - h) + S.SKY_Z * h


def _esky_up():
    ct = (np.arange(200) + 0.5) / 200
    ph = 2 * np.pi * (np.arange(400) + 0.5) / 400
    C, P = np.meshgrid(ct, ph, indexing="ij")
    st = np.sqrt(1 - C * C)
    d = np.stack([st * np.cos(P), C, st * np.sin(P)], -1)
    return (sky_rad(d) * C[..., None]).mean((0, 1)) * 2 * np.pi


def overlap_frac(r1, r2, dd):
    out = np.zeros_like(dd)
    full = dd <= np.abs(r1 - r2)
    out[full] = np.minimum(r1, r2[full]) ** 2 / (r1 * r1)
    part = (~full) & (dd < r1 + r2)
    if part.any():
        d = dd[part]
        rr = r2[part]
        c1 = np.clip((d * d + r1 * r1 - rr * rr) / (2 * d * r1), -1, 1)
        c2 = np.clip((d * d + rr * rr - r1 * r1) / (2 * d * rr), -1, 1)
        k = (-d + r1 + rr) * (d + r1 - rr) * (d - r1 + rr) * (d + r1 + rr)
        out[part] = (r1 * r1 * np.arccos(c1) + rr * rr * np.arccos(c2) - 0.5 * np.sqrt(np.maximum(k, 0))) / (
                np.pi * r1 * r1)
    return out


def sphere_shadow(P, c, maxd=SH_MAXD):
    d = c[None] - P
    dist = np.sqrt((d * d).sum(-1))
    dist = np.maximum(dist, 1e-4)
    cg = (d @ L) / dist
    gam = np.arccos(np.clip(cg, -1, 1))
    asn = np.arcsin(np.clip(R / dist, 0, 1))
    fr = overlap_frac(LANG, asn, gam)
    fr *= np.clip((maxd - dist) / 3.0, 0, 1)
    return fr, d, dist


def sphere_ao(N, d, dist):
    occ = np.clip((N * d).sum(-1) / dist, 0, 1) * (R / np.maximum(dist, R)) ** 2
    return occ * np.clip((AO_MAXD - dist) / 0.9, 0, 1)


def proj(p):
    d = p - CAM
    zc = d @ FWD
    nx = (d @ RIGHT) / (zc * TH * ASP)
    ny = (d @ UP) / (zc * TH)
    return (nx + 1) * 0.5 * W, (1 - ny) * 0.5 * H, zc


def bbox_sphere(c, rad, margin=1.18):
    x, y, z = proj(c)
    if z <= 1:
        return None
    r = rad * FOC / z * margin + 3
    return [x - r, y - r, x + r, y + r]


def ubox(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]


def clipbox(b):
    if b is None:
        return None
    x0 = int(max(0, math.floor(b[0])))
    y0 = int(max(0, math.floor(b[1])))
    x1 = int(min(W, math.ceil(b[2])))
    y1 = int(min(H, math.ceil(b[3])))
    if x1 <= x0 or y1 <= y0:
        return None
    return [x0, y0, x1, y1]


def inter(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def merge_boxes(bs):
    bs = [list(b) for b in bs if b is not None]
    changed = True
    while changed:
        changed = False
        out = []
        while bs:
            a = bs.pop()
            i = 0
            while i < len(bs):
                if inter(a, bs[i]):
                    b = bs.pop(i)
                    a = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    changed = True
                    i = 0
                else:
                    i += 1
            out.append(a)
        bs = out
    return bs


def dirs_block(x0, y0, x1, y1):
    d = FWD32[None, None] + A32[x0:x1][None, :, None] * RIGHT32[None, None] + B32[y0:y1][:, None, None] * UP32[None, None]
    return d / np.sqrt((d * d).sum(-1, keepdims=True))


def tonemap(lin):
    x = np.maximum(lin, 0) * S.EXPOSURE
    y = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    y = np.clip(y, 0, 1)
    return np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055)


def load_layer(prefix, name, shape, dtype=np.float32):
    p16 = f"{prefix}_{name}.f16"
    if os.path.exists(p16):
        return np.fromfile(p16, np.float16).reshape(shape).astype(np.float32)
    return np.fromfile(f"{prefix}_{name}.{'u8' if dtype == np.uint8 else 'f32'}", dtype).reshape(shape)


class Compositor:
    """marbles passed to render(): list of dicts {m, c (centre), env (vis, cube, gap, reach), rots [3x3 local->world]}
       glows: list of {oid, col (linear), fn(t) -> level}"""

    def __init__(self, gprefix, glows=()):
        self.D = load_layer(gprefix, "D", (H, W, 3))
        self.A = load_layer(gprefix, "A", (H, W, 3))
        self.O = load_layer(gprefix, "O", (H, W, 3))
        self.Z = load_layer(gprefix, "Z", (H, W))
        self.N = load_layer(gprefix, "N", (H, W, 3))
        self.I = np.fromfile(gprefix + "_I.u8", np.uint8).reshape(H, W)
        self.GA = load_layer(gprefix, "GA", (H, W))
        self.GC = load_layer(gprefix, "GC", (H, W, 3))
        self.GZ = load_layer(gprefix, "GZ", (H, W))
        self.L1 = ((self.D + self.A + self.O) * (1 - self.GA[..., None]) + self.GC).astype(np.float32)
        self.static8 = (tonemap(self.L1) * 255 + 0.5).astype(np.uint8)
        self._glows(glows)

    def _glows(self, glows):
        self.glist = []
        for g in glows:
            m = (self.I == g["oid"]).astype(np.float32)
            ys, xs = np.nonzero(m > 0)
            if len(ys) == 0:
                continue
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            pad = int(g.get("pad", 60))
            hy0, hy1, hx0, hx1 = max(0, y0 - pad), min(H, y1 + pad), max(0, x0 - pad), min(W, x1 + pad)
            sub = m[hy0:hy1, hx0:hx1]
            sig = g.get("sig", (14, 4))
            hal = ndi.gaussian_filter(sub, sig[0]) * 0.75 + ndi.gaussian_filter(sub, sig[1]) * 0.4
            self.glist.append(dict(box=(y0, y1, x0, x1), mask=m[y0:y1, x0:x1][..., None],
                                   hbox=(hy0, hy1, hx0, hx1), halo=hal[..., None].astype(np.float32),
                                   col=np.asarray(g["col"], np.float32), fn=g["fn"]))

    def render(self, t, act):
        frame = self.L1.copy()
        dirty = []
        infl, disk, aob, shb = [], [], [], []
        for mk in act:
            c = mk["c"]
            reach = mk["env"][3]
            b_ao = clipbox(bbox_sphere(c, AO_MAXD))
            end = c - L * reach
            b_sh = clipbox(ubox(bbox_sphere(c, 1.3), bbox_sphere(end, reach * math.tan(LANG + 0.06) + R * 1.25)))
            aob.append(b_ao)
            shb.append(b_sh)
            infl.append(ubox(b_ao, b_sh))
            disk.append(clipbox(bbox_sphere(c, R)))
        rects = merge_boxes([ubox(a, b) for a, b in zip(infl, disk) if (a is not None or b is not None)])
        cover = np.zeros((H, W), np.float32) if self.glist else None
        for rc in rects:
            x0, y0, x1, y1 = rc
            Zr = self.Z[y0:y1, x0:x1]
            valid = Zr < 1e29
            dirs = dirs_block(x0, y0, x1, y1)
            P = CAM32[None, None] + dirs * np.where(valid, Zr, 0)[..., None]
            Nr = self.N[y0:y1, x0:x1]
            Sf = np.ones(Zr.shape, np.float32)
            Af = np.ones(Zr.shape, np.float32)
            for i, mk in enumerate(act):
                c32 = mk["c"].astype(np.float32)
                for kind, b in (("sh", shb[i]), ("ao", aob[i])):
                    if b is None or not inter(b, rc):
                        continue
                    bx0, by0, bx1, by1 = max(b[0], x0), max(b[1], y0), min(b[2], x1), min(b[3], y1)
                    if bx1 <= bx0 or by1 <= by0:
                        continue
                    sl = (slice(by0 - y0, by1 - y0), slice(bx0 - x0, bx1 - x0))
                    v = valid[sl]
                    if not v.any():
                        continue
                    Pp = P[sl][v]
                    if kind == "sh":
                        fr, d, dist = sphere_shadow(Pp, c32, mk["env"][3] + 3.0)
                        s_sub = Sf[sl]
                        s_sub[v] *= (1 - fr).astype(np.float32)
                    else:
                        d = c32[None] - Pp
                        dist = np.maximum(np.sqrt((d * d).sum(-1)), 1e-4)
                        occ = sphere_ao(Nr[sl][v], d, dist)
                        a_sub = Af[sl]
                        a_sub[v] *= (1 - 0.88 * occ).astype(np.float32)
            Lc = self.D[y0:y1, x0:x1] * Sf[..., None] + self.A[y0:y1, x0:x1] * Af[..., None] + self.O[y0:y1, x0:x1]
            zb = Zr.copy()
            acov = np.zeros(Zr.shape, np.float32)
            order = sorted(range(len(act)), key=lambda i: -proj(act[i]["c"])[2])
            for i in order:
                b = disk[i]
                if b is None or not inter(b, rc):
                    continue
                self.draw_marble(act, i, b, rc, dirs, Lc, zb, acov)
            gm = (self.GZ[y0:y1, x0:x1] < zb).astype(np.float32)
            ga = self.GA[y0:y1, x0:x1] * gm
            Lc = Lc * (1 - ga[..., None]) + self.GC[y0:y1, x0:x1] * gm[..., None]
            frame[y0:y1, x0:x1] = Lc
            if cover is not None:
                cover[y0:y1, x0:x1] = np.maximum(cover[y0:y1, x0:x1], acov)
            dirty.append((y0, y1, x0, x1))
        for g in self.glist:
            lvl = g["fn"](t)
            if lvl < 0.004:
                continue
            y0, y1, x0, x1 = g["box"]
            m = g["mask"]
            if cover is not None:
                m = m * (1 - cover[y0:y1, x0:x1][..., None])
            frame[y0:y1, x0:x1] += m * (g["col"] * 1.6 + 0.04) * lvl
            hy0, hy1, hx0, hx1 = g["hbox"]
            frame[hy0:hy1, hx0:hx1] += g["halo"] * g["col"] * lvl * 0.95
            dirty.append((hy0, hy1, hx0, hx1))
        out = self.static8.copy()
        for (x0, y0, x1, y1) in merge_boxes([[d[2], d[0], d[3], d[1]] for d in dirty]):
            out[y0:y1, x0:x1] = (tonemap(frame[y0:y1, x0:x1]) * 255 + 0.5).astype(np.uint8)
        return out

    def draw_marble(self, act, i, b, rc, dirs, Lc, zb, acov):
        mk = act[i]
        m, c = mk["m"], mk["c"]
        vis_c, cube, gap, _reach = mk["env"]
        x0, y0, x1, y1 = rc
        bx0, by0, bx1, by1 = max(b[0], x0), max(b[1], y0), min(b[2], x1), min(b[3], y1)
        if bx1 <= bx0 or by1 <= by0:
            return
        sl = (slice(by0 - y0, by1 - y0), slice(bx0 - x0, bx1 - x0))
        d = dirs[sl]
        oc = CAM - c
        bb = (d * oc).sum(-1)
        cc = oc @ oc
        q2 = np.maximum(cc - bb * bb, 0)
        q = np.sqrt(q2)
        tmid = -bb
        pxw = tmid * (2 * TH / H)
        alpha = np.clip(0.5 + (R - q) / pxw, 0, 1)
        if alpha.max() <= 0:
            return
        thit = tmid - np.sqrt(np.maximum(R * R - q2, 0))
        vis = (thit < zb[sl]).astype(np.float32)
        a = alpha * vis
        sel = a > 0
        if not sel.any():
            return
        ds = d[sel]
        th = thit[sel]
        P = CAM[None] + ds * th[:, None]
        n = P - c[None]
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        rots = mk["rots"]
        alb = np.zeros((len(n), 3))
        for Rm in rots:
            alb += MB.pattern_fast(m, n @ Rm)
        alb /= len(rots)
        Sv = np.full(len(P), vis_c)
        Av = np.ones(len(P))
        for j, mj in enumerate(act):
            if j == i:
                continue
            cj = mj["c"]
            dvec = cj - c
            dc = np.linalg.norm(dvec)
            near_ao = dc < AO_MAXD + 1.0
            can_sh = dc < SH_MAXD and (dvec @ L) > -0.2 * dc
            if not (near_ao or can_sh):
                continue
            dv = cj[None] - P
            dist = np.maximum(np.sqrt((dv * dv).sum(-1)), 1e-4)
            if can_sh:
                fr, _, _ = sphere_shadow(P, cj)
                Sv *= 1 - fr
            if near_ao:
                Av *= 1 - 0.85 * sphere_ao(n, dv, dist)
        ndl = np.clip(n @ L, 0, None)
        nn = n * n
        E = (nn[:, 0:1] * np.where(n[:, 0:1] > 0, cube[0], cube[1]) +
             nn[:, 1:2] * np.where(n[:, 1:2] > 0, cube[2], cube[3]) +
             nn[:, 2:3] * np.where(n[:, 2:3] > 0, cube[4], cube[5]))
        kdark = 1 - 0.55 * np.clip(-n[:, 1], 0, 1) ** 2 * math.exp(-max(gap, 0) / 0.7)
        v = -ds
        hv = L[None] + v
        hv /= np.linalg.norm(hv, axis=1, keepdims=True)
        ndh = np.clip((n * hv).sum(1), 0, 1)
        ndv = np.clip((n * v).sum(1), 0, 1)
        r = ds - 2 * (ds * n).sum(1, keepdims=True) * n
        env = np.where(r[:, 1:2] >= 0, sky_rad(r) * 1.35, cube[3][None] / np.pi * 1.0)
        if MB.is_metal(m):
            f0 = MB.metal_f0(m)
            Fr = f0[None] + (1 - f0[None]) * ((1 - ndv) ** 5)[:, None]
            rl = np.clip(r @ L, 0, 1)
            up_ = np.clip(r[:, 1], 0, 1)
            env_m = np.where(r[:, 1:2] >= 0,
                             (0.32 + 0.38 * up_[:, None]) * np.array([1.0, 0.96, 1.05]) + sky_rad(r) * 0.25
                             + LCOL[None] * (0.6 * rl ** 16 + 3.0 * rl ** 600)[:, None] * Sv[:, None],
                             cube[3][None] / np.pi * 1.6 + 0.02)
            # a soft bright horizon band, like a studio softbox
            band = np.exp(-((r[:, 1] - 0.10) / 0.06) ** 2)[:, None] * np.array([0.9, 0.86, 0.9])
            refl = Fr * (env_m + band) * (0.45 + 0.55 * Av[:, None])
            col = refl + alb / np.pi * E * 0.2
        else:
            Fr = F0 + (1 - F0) * (1 - ndv) ** 5
            diff = alb / np.pi * (LCOL[None] * (ndl * Sv)[:, None] + E * (Av * kdark)[:, None])
            spec = (0.85 * (420 + 8) / (8 * np.pi) * ndh ** 420 + 0.22 * (36 + 8) / (8 * np.pi) * ndh ** 36) * F0
            spec = spec * Sv * ndl
            refl = Fr[:, None] * env * (0.35 + 0.65 * Av[:, None])
            col = diff + spec[:, None] * LCOL[None] + refl
        sub = Lc[sl]
        aa = a[sel][:, None]
        sub[sel] = sub[sel] * (1 - aa) + col * aa
        zsub = zb[sl]
        upd = sel & (a > 0.5)
        zsub[upd] = thit[upd]
        asub = acov[sl]
        asub[sel] = np.maximum(asub[sel], a[sel])
