"""The soundtrack, all synthesized: each room's tune (songs.py), a hit for every marble impact in the simulation, doors,
falls through the dark and the big moments. Writes build/audio.wav (48 kHz stereo, -14 LUFS)."""
import os
import re
import subprocess
import sys

import numpy as np
import scipy.signal as sig
from scipy.io import wavfile

import levels
import make_video as M
import songs as G
from timeline import TEASER, TEASER_LEN, offsets

SR = 48000
rng = np.random.default_rng(7)
LUFS = -14.0


def mtof(p): return 440.0 * 2 ** ((p - 69) / 12)
def T(d): return np.arange(int(d * SR)) / SR
def fade_in(y, s=0.002):
    n = min(len(y), int(s * SR)); y[:n] *= np.linspace(0, 1, n); return y
def fade_out(y, s=0.02):
    n = min(len(y), int(s * SR)); y[-n:] *= np.linspace(1, 0, n); return y
def unit(y): return y / (np.abs(y).max() + 1e-9)
def filt(y, lo=None, hi=None, o=2):
    if lo and hi: b = sig.butter(o, [lo / (SR / 2), min(hi, 23000) / (SR / 2)], "band", output="sos")
    elif lo: b = sig.butter(o, lo / (SR / 2), "high", output="sos")
    else: b = sig.butter(o, min(hi, 23000) / (SR / 2), "low", output="sos")
    return sig.sosfilt(b, y)


def knock(f, tau, nz, d):
    t = T(d); y = np.sin(2 * np.pi * f * t) * np.exp(-t / tau) + 0.5 * np.sin(2 * np.pi * f * 2.31 * t) * np.exp(-t / (tau * 0.5))
    y += nz * filt(rng.standard_normal(len(t)) * np.exp(-t / 0.003), min(f * 1.4, 9000), min(f * 4.5, 20000))
    return unit(fade_in(y, 0.0006))


def modal(f, parts, d, att=0.001):
    t = T(d); y = np.zeros(len(t))
    for r, a, tau in parts:
        if f * r < 20000: y += a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6.28) * 0.1) * np.exp(-t / tau)
    return unit(fade_out(fade_in(y, att)))


def saws(f, d, dets, cut, att, rel, vib=0.0):
    t = T(d + rel); y = np.zeros(len(t)); ph = 2 * np.pi * np.cumsum(f * (1 + vib * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.4))) / SR
    for k in dets:
        p0 = rng.uniform(0, 6.28)
        for h in range(1, int(min(18, 9000 / f)) + 1): y += np.sin(h * ph * (1 + k) + p0 * h) / h ** 1.15
    y = filt(y, hi=cut); e = np.ones(len(t)); a = int(att * SR); e[:a] = np.linspace(0, 1, a) ** 1.3; r = int(rel * SR); e[-r:] *= np.linspace(1, 0, r) ** 1.8
    return unit(y * e)


def inst(name, p, d):
    f = mtof(p) if p else 0
    if name == "box":
        y = sum(modal(f * k, ((1, 1, 1.5), (4.0, 0.28, 0.35), (6.8, 0.12, 0.12)), 2.4) for k in (0.9975, 1.0025)); y = y + 0.2 * np.pad(knock(f * 3, 0.004, 0.4, 0.05), (0, len(y) - int(0.05 * SR))); return unit(y)
    if name == "celesta": return modal(f, ((1, 1, 0.9), (2.0, 0.25, 0.5), (4.0, 0.35, 0.25), (9.1, 0.08, 0.05)), 1.8)
    if name == "glock": return modal(f, ((1, 1, 0.7), (2.756, 0.4, 0.3), (5.4, 0.2, 0.12), (8.9, 0.08, 0.05)), 1.4)
    if name == "marimba": return modal(f, ((1, 1, 0.22), (3.93, 0.30, 0.07), (9.2, 0.10, 0.02)), 0.8)
    if name == "pad7": return modal(f, ((1, 1, 0.34), (3.93, 0.42, 0.10), (9.2, 0.16, 0.03), (2.0, 0.2, 0.2)), 1.0)
    if name == "harp":
        t = T(2.6); y = np.zeros(len(t))
        for h in range(1, 14):
            if f * h < 16000: y += np.sin(2 * np.pi * f * h * t * (1 + 0.00018 * h * h)) / h ** 1.35 * abs(np.sin(np.pi * h * 0.31)) * np.exp(-t * (1.3 + 0.55 * h) * (f / 440) ** 0.35)
        return unit(fade_out(fade_in(y, 0.0015), 0.1))
    if name in ("pizz", "pizzbass"):
        t = T(0.9 if name == "pizzbass" else 0.6); y = np.zeros(len(t)); k0 = 5.0 if name == "pizzbass" else 10.0
        for h in range(1, 12):
            if f * h < 14000: y += np.sin(2 * np.pi * f * h * t) / h ** 1.25 * abs(np.sin(np.pi * h * 0.2)) * np.exp(-t * (k0 + 3.2 * h))
        n = int(0.04 * SR); y[:n] += 0.10 * filt(rng.standard_normal(n), 300, 3000) * np.linspace(1, 0, n)
        return unit(fade_out(fade_in(y, 0.0015)))
    if name == "bass":
        t = T(d); y = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.1 * np.sin(6 * np.pi * f * t); return unit(fade_out(fade_in(y * np.exp(-t / 1.8), 0.012), min(0.3, d / 2)))
    if name == "pad": return saws(f, d, (-0.005, -0.0015, 0.002, 0.0055), 1700, min(0.35, d / 3), 0.9)
    if name == "strings": return saws(f, d, (-0.004, 0.0, 0.0045), 4200, min(0.07, d / 3), 0.28, vib=0.004)
    if name == "brass": return saws(f, d, (-0.002, 0.0025), 3600, 0.035, 0.16, vib=0.002)
    if name == "bassoon":
        t = T(d + 0.05); y = sum(a * np.sin(2 * np.pi * f * h * t) for h, a in ((1, 0.5), (2, 1), (3, 0.8), (4, 0.35), (5, 0.3), (6, 0.15))); return unit(fade_out(fade_in(y, 0.015), 0.05))
    if name == "piccolo":
        t = T(d + 0.05); return unit(fade_out(fade_in(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 6 * t)) + 0.2 * np.sin(4 * np.pi * f * t), 0.015), 0.05))
    if name == "calliope":
        t = T(d + 0.04); y = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.18 * np.sin(6 * np.pi * f * t); y *= 1 + 0.06 * np.sin(2 * np.pi * 6.5 * t)
        return unit(fade_out(fade_in(y + 0.06 * filt(rng.standard_normal(len(t)), 1500, 6000), 0.012), 0.04))
    if name == "kick": t = T(0.35); return unit(np.sin(2 * np.pi * np.cumsum(48 + 120 * np.exp(-t / 0.028)) / SR) * np.exp(-t / 0.10) + 0.1 * knock(1800, 0.003, 0.5, 0.35))
    if name == "timp": t = T(1.4); return unit(np.sin(2 * np.pi * np.cumsum(82 + 18 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.4) + 0.4 * np.sin(2 * np.pi * 123 * t) * np.exp(-t / 0.2))
    if name == "snare": t = T(0.2); return unit(filt(rng.standard_normal(len(t)), 900, 9000) * np.exp(-t / 0.045) + 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.04))
    if name == "hat": t = T(0.07); return unit(filt(rng.standard_normal(len(t)), lo=7500) * np.exp(-t / 0.014))
    if name == "shaker": t = T(0.1); return unit(filt(rng.standard_normal(len(t)), 4000, 11000) * np.sin(np.pi * np.minimum(1, t / 0.07)) ** 2)
    if name == "crash": t = T(2.2); return unit(filt(rng.standard_normal(len(t)), lo=3500) * np.exp(-t / 0.55) * np.minimum(1, t / 0.004))
    raise KeyError(name)


LEVEL = dict(box=0.22, celesta=0.20, glock=0.14, marimba=0.26, pad7=0.30, harp=0.24, pizz=0.22, pizzbass=0.34, bass=0.34, pad=0.17, strings=0.14, brass=0.16, bassoon=0.12, piccolo=0.07, calliope=0.10,
             kick=0.42, timp=0.5, snare=0.12, hat=0.07, shaker=0.08, crash=0.12)
CACHE = {}


def tone(name, p, d):
    k = (name, p, round(d, 1) if name in ("bass", "pad", "strings", "brass", "bassoon", "piccolo", "calliope") else 0)
    if k not in CACHE: CACHE[k] = inst(name, p, max(k[2], 0.1)).astype(np.float32)
    return CACHE[k]


def put(buf, y, t, g, pan=0.0):
    i = int(round(t * SR))
    if i < 0: y = y[-i:]; i = 0
    n = min(len(y), buf.shape[1] - i)
    if n <= 0: return
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    buf[0, i:i + n] += y[:n] * (g * np.cos(a)); buf[1, i:i + n] += y[:n] * (g * np.sin(a))


def play(buf, notes, t0, gain=1.0):
    for t, p, d, v, name, pan in notes: put(buf, tone(name, p, d), t0 + t, v * LEVEL[name] * gain, pan)


BANK = {"wood": [knock(rng.uniform(620, 1050), 0.016, 0.45, 0.10) + 0.35 * knock(rng.uniform(190, 260), 0.03, 0.0, 0.10) for _ in range(24)],
        "ball": [knock(rng.uniform(2700, 4300), 0.0045, 0.55, 0.05) for _ in range(24)],
        "metal": [unit(sum(a * np.sin(2 * np.pi * f * r * T(0.35)) * np.exp(-T(0.35) / q) for r, a, q in ((1, 1, 0.16), (2.76, 0.5, 0.08), (5.4, 0.25, 0.04)))) for f in rng.uniform(1700, 3100, 12)],
        "wall": [knock(rng.uniform(330, 480), 0.012, 0.3, 0.09) for _ in range(12)],
        "gloss": [knock(rng.uniform(900, 1500), 0.010, 0.5, 0.07) + 0.2 * knock(rng.uniform(300, 420), 0.02, 0.0, 0.07) for _ in range(24)],
        "big": [knock(rng.uniform(95, 130), 0.09, 0.12, 0.5) for _ in range(6)]}
MAT = {1: "wood", 7: "gloss", 3: "metal", 6: "metal", 0: "wall", 4: "wall", 5: "wall", 9: "gloss", 8: "gloss", 2: "wood"}
HIT = dict(wood=0.30, ball=0.12, metal=0.07, wall=0.20, gloss=0.24, big=0.9)


def clatter(L, dur, harmony=None):
    """One hit per impact, loud by speed and distance to the camera, panned by screen side; returns hits and loudness."""
    ev = np.fromfile(os.path.join(M.D(L), "events.bin"), np.float32).reshape(-1, 7)
    g = np.arange(0, dur + 1, 1 / 240); st = M.sim_time(L, g); ev = ev[(ev[:, 0] >= st[0]) & (ev[:, 0] < st[-1])]
    tv = np.interp(ev[:, 0], st, g)
    C = M.Camera(L); ts = np.arange(0, dur + 1.1, 1 / 30); P, Rt = [], []
    for t in ts:
        p, f, u = C.at(min(t, dur)); P.append(p); Rt.append(np.cross(f, u))
    k = np.clip((tv * 30).astype(int), 0, len(ts) - 1); d = ev[:, 3:6] - np.array(P)[k]; dist = np.linalg.norm(d, axis=1)
    pan = np.einsum("ij,ij->i", d, np.array(Rt)[k]) / np.maximum(dist, 1.0) * 0.8; att = 1.0 / (1.0 + (dist / 3.0) ** 2)
    mat = ev[:, 2].astype(int); ball = (mat == 7) & (ev[:, 6] <= 0.2); big = ev[:, 6] > 0.2
    # marble on marble uses material 7 as well as glossy steps do; a contact point that isn't on a step is told by its share
    amp = np.minimum(1.0, ev[:, 1] / 4.0) ** 1.4 * att * rng.uniform(0.75, 1.15, len(ev))
    buf = np.zeros((2, int((dur + 1) * SR)))
    keep = amp > 0.004
    if keep.sum() > 400 * dur:        # only the loudest few hundred hits a second are heard
        b = np.floor(tv * 10).astype(int); order = np.lexsort((-amp, b)); bb = b[order]; first = np.searchsorted(bb, bb, "left"); rank = np.arange(len(bb)) - first; kk = np.zeros(len(ev), bool); kk[order[rank < 45]] = True; keep &= kk
    for i in np.nonzero(keep)[0]:
        kind = "big" if big[i] else MAT.get(mat[i], "wall")
        if kind == "gloss" and rng.random() < 0.5 and mat[i] == 7: kind = "ball"
        if harmony and mat[i] == 9:
            tri = harmony(tv[i]); p = tri[1:][rng.integers(len(tri) - 1)] + 12 * rng.integers(1, 3); put(buf, tone("pad7", p, 0), tv[i], 0.55 * LEVEL["pad7"] * min(1, amp[i] * 2.2), pan[i]); continue
        bank = BANK[kind]; put(buf, bank[rng.integers(len(bank))], tv[i], HIT[kind] * amp[i], pan[i])
    buf = filt(buf, lo=90)
    e = np.zeros(int((dur + 1) * 100) + 2); np.add.at(e, np.clip((tv[keep] * 100).astype(int), 0, len(e) - 1), amp[keep] ** 2)
    e = np.sqrt(sig.convolve(e, np.hanning(31) / np.hanning(31).sum(), mode="same")); env = np.interp(np.arange(buf.shape[1]) / SR, np.arange(len(e)) / 100, e)
    nz = filt(rng.standard_normal(buf.shape), 350, 2600) * (1 + 0.5 * filt(rng.standard_normal(buf.shape[1]), hi=30, o=1))
    return buf + nz * env * 0.16


def rms(y, w=0.4):
    n = int(w * SR); k = y.shape[1] // n; return np.sqrt((y[:, :k * n] ** 2).reshape(2, k, n).mean((0, 2)))


def whoosh(d, pk, lo, hi):
    n = int(d * SR); u = np.linspace(0, 1, n); e = np.where(u < pk, (u / pk) ** 2.2, ((1 - u) / (1 - pk)) ** 1.6); nz = rng.standard_normal((2, n)); fc = lo + (hi - lo) * np.sin(np.pi * np.clip(u / (2 * pk), 0, 1)) ** 2
    y = np.zeros((2, n)); blk = int(0.02 * SR); zi = np.zeros((2, 2, 2))
    for i in range(0, n, blk):
        c = fc[i]; s = sig.butter(2, [max(40, c * 0.5) / (SR / 2), min(c * 1.8, 20000) / (SR / 2)], "band", output="sos"); y[:, i:i + blk], zi = sig.sosfilt(s, nz[:, i:i + blk], axis=1, zi=zi)
    return y / np.abs(y).max() * e


def put2(buf, y, t, g):
    i = int(t * SR)
    if i < 0: y = y[:, -i:]; i = 0
    n = min(y.shape[1], buf.shape[1] - i)
    if n > 0: buf[:, i:i + n] += y[:, :n] * g


def boom(f=40, d=2.2, tau=0.7): t = T(d); return unit(np.sin(2 * np.pi * np.cumsum(f + 60 * np.exp(-t / 0.06)) / SR) * np.exp(-t / tau) + 0.25 * filt(rng.standard_normal(len(t)), hi=260) * np.exp(-t / 0.25))


def reverb_ir(rt=2.6, d=3.0):
    t = T(d); out = []
    for _ in range(2):
        nz = rng.standard_normal(len(t)); lo = filt(nz, hi=2600, o=1); y = lo * 10 ** (-3 * t / rt) + (nz - lo) * 10 ** (-3 * t / (rt * 0.4)); y = np.concatenate([np.zeros(int(0.018 * SR)), y])[:len(t)]; out.append(y / np.sqrt((y ** 2).sum()))
    return np.array(out)


def room_music(n, L, dur, tx):
    """(notes, harmony for the drum pads, seconds where the tune stops)."""
    vt = lambda s: float(np.interp(s, M.sim_time(L, np.arange(0, 60, 1 / 60)), np.arange(0, 60, 1 / 60)))       # simulated -> video time
    if n == "stairs": return G.gymnopedie(bars=6), None, tx + 0.2
    if n == "stairs_drop": return G.gymnopedie(bpm=78, bars=8, t0=2.2), None, tx + 0.2
    if n == "spiral": return G.bach(2.1, tx + 0.3), None, tx + 0.5
    if n == "crossing": return G.canon(3.2), None, tx + 0.2
    if n == "bounce":
        import json
        b = json.load(open(os.path.join(M.HERE, "bounce_time.json"))); notes, h = G.surprise(b["t_first"], 0.7915 / 2)      # the pads land a hair under HOP apart; return notes, h, tx + 0.2
    if n == "glow": return G.sugarplum(2.2, tx + 0.1), None, tx + 0.3
    if n == "slide": return G.cancan(2.3, tx + 0.1), None, tx + 0.3
    if n == "wheels": return G.daisy(2.4, tx + 0.1), None, tx + 0.3
    if n == "floating": return G.danube(2.3, 20.6), None, 20.7
    if n == "giant": return G.mountain_king(3.0, vt(11.1), tx + 0.1), None, tx + 0.3
    if n == "flood":
        tick = [(2.4 + 0.46 * k, (36, 36, 39, 36)[k % 4], 0.5, 0.5 + 0.05 * k, "pizzbass", 0) for k in range(11)] + [(2.4 + 0.46 * k + 0.23, 60 + (k % 2), 0.3, 0.2 + 0.04 * k, "strings", 0) for k in range(11)]
        return tick + G.ode(7.48, tx + 0.1), None, tx + 0.3
    if n == "tunnel": return G.doors(L.t_first, 30, L.beat), None, dur
    if n == "bottom":
        sw = [(0.4, p, 5.5, 0.75, "strings", 0) for p in (38, 50, 57, 62, 66, 69, 74)] + [(0.4, 26, 5, 1, "bass", 0)] + [(1.6 + 0.09 * k, p, 2, 0.6, "harp", 0.5 * np.sin(k)) for k, p in enumerate((62, 66, 69, 74, 78, 81, 86, 90, 93, 98))]
        sw += [(2.6, 98, 2.4, 0.9, "box", 0)]
        return sw + [(t + 5.2, p, d, v * 0.85, i, q) for t, p, d, v, i, q in G.gymnopedie(bpm=76, bars=4, box="celesta") if i in ("pad", "bass")] + [(5.2 + t, p, 2.4, 0.95, "celesta", 0) for t, p in ((0.79, 78), (1.58, 81), (2.37, 79), (3.16, 78), (3.95, 73), (4.74, 71), (5.53, 73), (6.32, 74), (7.11, 69))], None, 14.4
    if n == "loop": return G.gymnopedie(bpm=66, bars=8), None, dur
    return [], None, dur


def score(order, off, N, only=()):
    """Every room's tune, hits and moments, each room starting at off[room] seconds: (music, hits, effects)."""
    mu, cl, fx = (np.zeros((2, N)) for _ in range(3))
    for n in order:
        if only and n not in only: continue
        L = levels.get(n); C = M.Camera(L); dur = C.length(); tx = C.t_exit if C.t_exit is not None else dur - 2.6; o = off[n]
        notes, harm, stop = room_music(n, L, dur, tx)
        b = np.zeros((2, int((dur + 3.5) * SR))); play(b, notes, 0.0)
        # the tune sinks into the dark as the gold marble falls
        if n not in ("loop",):
            i = int(stop * SR); lowp = filt(b, hi=500); u = np.clip((np.arange(b.shape[1]) / SR - stop) / 0.9, 0, 1); b = (b * (1 - u) + lowp * u) * np.clip(1 - (np.arange(b.shape[1]) / SR - stop) / 2.2, 0, 1) ** 1.5
        r = rms(b[:, :int(dur * SR)]); ref = np.sqrt((np.sort(r)[-max(3, len(r) // 2):] ** 2).mean()); b *= 0.105 / (ref + 1e-9) * dict(stairs=0.9, stairs_drop=0.9, bottom=0.85, loop=0.85, glow=0.95, floating=1.05, flood=1.15, tunnel=1.15, giant=1.1).get(n, 1.0)
        put2(mu, b, o, 1.0)
        c = clatter(L, dur, harm); r = rms(c); top = np.percentile(r, 92); tgt = dict(bounce=0.075, floating=0.06, tunnel=0.045, flood=0.085, giant=0.085, bottom=0.07).get(n, 0.06); c *= tgt / (top + 1e-9)
        e = np.clip((dur + 0.4 - np.arange(c.shape[1]) / SR) / 0.5, 0, 1); put2(cl, c * e, o, 1.0)
        # doors
        for d in L.doors:
            if d["dur"] <= 0: continue
            t = float(np.interp(d["t"], M.sim_time(L, np.arange(0, 60, 1 / 60)), np.arange(0, 60, 1 / 60)))
            if d["t"] < L.preroll or t > dur: continue
            q = 0.5 if n == "tunnel" else 1.0; tt = T(0.5); put(fx, unit(np.sin(2 * np.pi * np.cumsum(60 + 160 * np.exp(-tt / 0.05)) / SR) * np.exp(-tt / 0.09)), o + t - 0.02, 0.26 * q)
            put2(fx, whoosh(0.7, 0.36, 800, 5000), o + t - 0.25, 0.05 * q)
            if n != "tunnel":
                for i, p in enumerate((86, 90, 93, 98)): put(fx, tone("box", p, 0), o + t + 0.035 * i, 0.03, (-0.4, -0.1, 0.2, 0.45)[i])
        if n != "stairs": put2(fx, whoosh(2.4, 0.72, 260, 2600), o - 0.3, 0.10)        # coming down into the light
        if C.t_exit is not None: put2(fx, whoosh(3.4, 0.30, 180, 1900), o + tx - 0.2, 0.13); put(fx, boom(34, 2.4, 0.9), o + tx + 0.05, 0.16)
        # every fall has wind and the same little bell run, one step higher each time
        if C.t_exit is not None or n == "tunnel":
            k = order.index(n); sc = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90, 93, 95, 98, 100, 102]
            for j, q in enumerate((5, 3, 4, 2, 1, 0)): put(fx, tone("box", sc[min(q + k // 2, 17)] + 12, 0), o + tx + 0.75 + 0.27 * j, 0.085 * (0.92 ** j), 0.35 * (-1) ** j)
            w = filt(rng.standard_normal((2, int(5.6 * SR))), 160, 900); u = np.linspace(0, 5.6, w.shape[1]); w *= np.interp(u, (0, 1.2, 3.4, 4.6, 5.6), (0, 1, 1, 0.5, 0)) * (1 + 0.35 * np.sin(2 * np.pi * 0.55 * u) + 0.2 * np.sin(2 * np.pi * 1.3 * u + 1)); put2(fx, w / np.abs(w).max(), o + tx - 0.1, 0.20)
        # the big moments
        if n == "stairs":
            for i, p in enumerate((74, 78, 81, 86, 90)): put(fx, tone("glock", p, 0), o + 13.65 + 0.07 * i, 0.05, 0)
        if n == "crossing":
            for t in (11.2, 20.6): put2(fx, whoosh(1.2, 0.2, 300, 2200), o + t - 0.1, 0.16); put(fx, boom(44, 1.6, 0.45), o + t + 0.1, 0.24)
        if n == "floating":
            y = whoosh(2.2, 0.9, 300, 5200); put2(fx, y, o + 6.9, 0.14); tt = T(3.0); put(fx, unit(np.sin(2 * np.pi * np.cumsum(70 + 160 * np.clip(tt / 2.4, 0, 1)) / SR) * np.sin(np.pi * np.clip(tt / 3, 0, 1)) ** 2), o + 8.3, 0.12)
            tt = T(1.2); put(fx, unit(np.sin(2 * np.pi * np.cumsum(230 - 190 * np.clip(tt / 1.0, 0, 1)) / SR) * np.clip(tt / 0.1, 0, 1) * np.clip((1.2 - tt) / 0.2, 0, 1)), o + 20.0, 0.16)
            put(fx, boom(36, 2.6, 0.8), o + 21.15, 0.42); put(fx, boom(50, 1.6, 0.4), o + 23.4, 0.26)
        if n == "giant":
            ts = M.sim_time(L, np.arange(0, 60, 1 / 60)); ev = np.fromfile(os.path.join(M.D(L), "events.bin"), np.float32).reshape(-1, 7); ev = ev[(ev[:, 6] > 0.2) & (ev[:, 2] != 7) & (ev[:, 1] > 1.2) | (ev[:, 6] > 0.2) & (ev[:, 1] > 1.6)]
            last = -9
            for e_ in ev[np.argsort(ev[:, 0])]:
                t = float(np.interp(e_[0], ts, np.arange(0, 60, 1 / 60)))
                if t - last > 0.11 and t < dur: put(fx, boom(38, 1.5, 0.35), o + t, 0.10 + 0.07 * min(4.0, e_[1])); last = t
            t = float(np.interp(11.05, ts, np.arange(0, 60, 1 / 60))); put(fx, boom(30, 3.5, 1.1), o + t, 0.5); put2(fx, whoosh(1.5, 0.93, 200, 3000), o + t - 1.4, 0.15); put(fx, tone("crash", 0, 0), o + t, 0.14)
        if n == "flood": put2(fx, whoosh(1.6, 0.25, 200, 1600), o + 7.2, 0.22); put(fx, boom(34, 3.0, 1.0), o + 7.45, 0.45)
        if n == "bottom":
            tt = T(2.8); rum = filt(rng.standard_normal(len(tt)), 30, 130) * np.clip(tt / 1.2, 0, 1) * np.clip((2.8 - tt) / 0.8, 0, 1); put(fx, unit(rum), o + 13.2, 0.30); put(fx, boom(30, 3.0, 1.0), o + 14.7, 0.50)
            cr = unit(sum(np.sin(2 * np.pi * np.cumsum(f * (1 + 0.5 * tt / 2.8) + 8 * np.sin(2 * np.pi * 9 * tt)) / SR) for f in (170, 231, 344)) * np.sin(np.pi * np.clip(tt / 1.9, 0, 1)) ** 2); put(fx, cr, o + 14.6, 0.05)
        print("%-9s %.1fs music ref %.3f clatter %.3f" % (n, dur, ref, top), flush=True)
    return mu, cl, fx


def mixed(mu, cl, fx, ir):
    N = mu.shape[1]; wet = np.stack([sig.fftconvolve(mu[c] * 0.55 + cl[c] * 0.30 + fx[c] * 0.35, ir[c])[:N] for c in range(2)])
    return filt(mu + cl + fx * 0.9 + wet * 0.42, lo=28)


def main():
    off, total = offsets(); N = int((total + 0.5) * SR); ir = reverb_ir(); only = sys.argv[1:]
    mu, cl, fx = score(levels.ORDER, off, N, only)
    if not only:
        run = [(t, p, 0.9, 1.0, "strings", 0) for t, p in ((0, 50), (0, 57), (0.9, 50), (0.9, 58), (1.8, 50), (1.8, 60), (2.7, 50), (2.7, 62), (3.6, 50), (3.6, 65))]
        b = np.zeros((2, int(7 * SR))); play(b, run, 0)
        for k in range(len(TEASER)):
            play(b, [(0.9 * k, 38, 0.9, 1.0, "bass", 0), (0.9 * k, 0, 1, 1, "timp", 0), (0.9 * k, 0, 1, 1.0, "kick", 0), (0.9 * k, 0, 1, 0.8, "crash", 0)] + [(0.9 * k + 0.15 * j, (74, 81, 86, 81, 77, 81)[j], 1, 0.7, "box", 0.3 * (-1) ** j) for j in range(6)], 0)
        put2(mu, b, 0, 1.1); put2(fx, whoosh(1.4, 0.75, 200, 3000), 3.7, 0.16)
    mix = mixed(mu, cl, fx, ir)
    t = np.arange(N) / SR; mix *= np.clip((total - t) / 3.0, 0, 1) ** 1.3 * np.clip(t / 0.01, 0, 1)
    mix = np.tanh(mix / 0.42) * 0.42
    out = os.path.join(M.BUILD, "audio.wav"); raw = out.replace(".wav", "_raw.wav"); wavfile.write(raw, SR, (mix.T).astype(np.float32))
    r = subprocess.run(["ffmpeg", "-nostats", "-i", raw, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "volume=%.2fdB,alimiter=limit=0.84:attack=3:release=80:level=false" % (LUFS - I), "-ar", "48000", "-c:a", "pcm_s16le", out], check=True)
    r = subprocess.run(["ffmpeg", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    print("audio %.1f s, %.1f -> %s LUFS, peak %s" % (total, I, re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1], re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1]))


if __name__ == "__main__":
    main()
