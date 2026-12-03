"""Synth engine for the Marble Pop score: band-limited oscillators, a time-varying state-variable filter, FM electric
piano, supersaw pads / strings / brass, pluck and lead voices, glockenspiel, a synthesized drum kit, risers and hits,
convolution reverb, ping-pong delay, chorus, sidechain and simple bus processing. Everything is mono float32 at SR
unless it says stereo (2, n)."""
import math

import numpy as np
from numba import njit
from scipy import signal

SR = 44100
_rng = np.random.default_rng(20261201)


def rng():
    return _rng


def mtof(m):
    return 440.0 * 2.0 ** ((np.asarray(m, np.float64) - 69.0) / 12.0)


def tt(n):
    return (np.arange(n) / SR).astype(np.float64)


def nsamp(sec):
    return max(1, int(round(sec * SR)))


# ------------------------------------------------------------------ oscillators (freq arrays in Hz, per sample)
def phase_of(freq, ph0=0.0):
    return (ph0 + np.cumsum(freq / SR)) % 1.0


def saw(freq, ph0=0.0):
    dt = np.minimum(freq / SR, 0.49)
    ph = phase_of(freq, ph0)
    y = 2.0 * ph - 1.0
    m = ph < dt
    x = ph[m] / dt[m]
    y[m] -= x + x - x * x - 1.0
    m = ph > 1.0 - dt
    x = (ph[m] - 1.0) / dt[m]
    y[m] -= x * x + x + x + 1.0
    return y


def pulse(freq, pw=0.5, ph0=0.0):
    return 0.5 * (saw(freq, ph0) - saw(freq, ph0 + pw))


def sine(freq, ph0=0.0):
    return np.sin(2 * np.pi * (ph0 + np.cumsum(freq / SR)))


def tri(freq, ph0=0.0):
    ph = phase_of(freq, ph0)
    return 4.0 * np.abs(ph - 0.5) - 1.0


def noise(n):
    return _rng.standard_normal(n).astype(np.float64)


# ------------------------------------------------------------------ filters
@njit(cache=True)
def _svf(x, fc, res, mode):
    n = x.shape[0]
    y = np.empty(n)
    ic1 = 0.0
    ic2 = 0.0
    k = 2.0 - 2.0 * res
    for i in range(n):
        f = fc[i]
        if f > 0.45 * 44100.0:
            f = 0.45 * 44100.0
        if f < 10.0:
            f = 10.0
        g = math.tan(math.pi * f / 44100.0)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        v3 = x[i] - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2.0 * v1 - ic1
        ic2 = 2.0 * v2 - ic2
        if mode == 0:
            y[i] = v2
        elif mode == 1:
            y[i] = v1
        else:
            y[i] = x[i] - k * v1 - v2
    return y


def svf(x, fc, res=0.0, mode="lp"):
    """Zero-delay state-variable filter; fc scalar or per-sample array; res 0..0.95."""
    x = np.asarray(x, np.float64)
    fc = np.broadcast_to(np.asarray(fc, np.float64), x.shape).copy()
    return _svf(x, fc, float(res), {"lp": 0, "bp": 1, "hp": 2}[mode])


def butter(x, f, kind="low", order=2):
    sos = signal.butter(order, np.asarray(f) / (SR / 2), btype=kind, output="sos")
    return signal.sosfilt(sos, x, axis=-1)


def shelf(x, f0, gain_db, kind="low"):
    """RBJ shelf (slope 1)."""
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / SR
    al = np.sin(w0) / 2 * np.sqrt(2)
    c = np.cos(w0)
    if kind == "low":
        b = [A * ((A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al), 2 * A * ((A - 1) - (A + 1) * c),
             A * ((A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al)]
        a = [(A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al, -2 * ((A - 1) + (A + 1) * c),
             (A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al]
    else:
        b = [A * ((A + 1) + (A - 1) * c + 2 * np.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c),
             A * ((A + 1) + (A - 1) * c - 2 * np.sqrt(A) * al)]
        a = [(A + 1) - (A - 1) * c + 2 * np.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c),
             (A + 1) - (A - 1) * c - 2 * np.sqrt(A) * al]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=-1)


def peak_eq(x, f0, gain_db, q=1.0):
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / SR
    al = np.sin(w0) / (2 * q)
    c = np.cos(w0)
    b = [1 + al * A, -2 * c, 1 - al * A]
    a = [1 + al / A, -2 * c, 1 - al / A]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=-1)


# ------------------------------------------------------------------ envelopes
def adsr(n, a=0.005, d=0.1, s=0.7, r=0.1, gate=None):
    """n samples total; gate = note length in seconds (release starts there)."""
    t = tt(n)
    gate = n / SR - r if gate is None else gate
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    lvl = s + (1 - s) * np.exp(-max(gate - a, 0) / max(d, 1e-6)) if gate > a else min(gate / max(a, 1e-6), 1)
    rel = t >= gate
    e[rel] = lvl * np.exp(-(t[rel] - gate) / max(r / 4.6, 1e-6))
    return e


def fade(n, fin=0.002, fout=0.01):
    e = np.ones(n)
    a, b = min(n, nsamp(fin)), min(n, nsamp(fout))
    e[:a] = np.linspace(0, 1, a)
    if b > 0:
        e[-b:] *= np.linspace(1, 0, b)
    return e


# ------------------------------------------------------------------ voices
def ep_note(midi, dur, vel=0.8, lofi=False):
    """FM electric piano (two pairs: body 1:1, tine 1:14). Returns mono; the tail rings past dur."""
    f = float(mtof(midi))
    tail = 1.2 if not lofi else 0.9
    n = nsamp(dur + tail)
    t = tt(n)
    fr = np.full(n, f)
    if lofi:
        fr = f * (1 + 0.0035 * np.sin(2 * np.pi * 0.55 * t + midi) + 0.0012 * np.sin(2 * np.pi * 5.9 * t))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    ia = (0.35 + 1.5 * vel) * np.exp(-t / 0.45) + 0.18
    ib = (0.4 + 2.6 * vel) * np.exp(-t / 0.028)
    body = np.sin(ph + ia * np.sin(ph))
    tine = np.sin(ph + ib * np.sin(14.0 * ph)) * np.exp(-t / 0.18)
    tau = 1.9 * (220.0 / f) ** 0.35
    env = np.exp(-t / tau) * np.minimum(1, t / 0.0015)
    rel = t > dur
    env[rel] *= np.exp(-(t[rel] - dur) / 0.07)
    y = (0.85 * body + 0.32 * vel * tine) * env * (0.35 + 0.65 * vel)
    return np.tanh(1.3 * y) / np.tanh(1.3)


def supersaw(midis, dur, voices=7, detune=0.14, cut=2400.0, att=0.25, rel=0.6, res=0.15, vib=0.0, cut_env=None,
             bright=1.0):
    """Stereo detuned-saw chord (pads, strings, brass). cut_env: per-sample multiplier of the cutoff."""
    n = nsamp(dur + rel)
    t = tt(n)
    L = np.zeros(n)
    R = np.zeros(n)
    offs = np.linspace(-1, 1, voices)
    for m in np.atleast_1d(midis):
        f0 = float(mtof(m))
        for k, o in enumerate(offs):
            det = 2 ** (o * detune / 12)
            fr = np.full(n, f0 * det)
            if vib:
                fr *= 1 + vib * np.sin(2 * np.pi * (5.2 + 0.3 * k) * t + k) * np.clip((t - 0.25) / 0.4, 0, 1)
            s = saw(fr, _rng.random())
            pan = 0.5 + 0.45 * o
            L += s * math.cos(pan * math.pi / 2)
            R += s * math.sin(pan * math.pi / 2)
    fc = np.full(n, cut * bright) if cut_env is None else cut * bright * cut_env[:n]
    L = svf(L, fc, res)
    R = svf(R, fc, res)
    env = adsr(n, att, 0.6, 0.85, rel, gate=dur)
    sc = 1.0 / (voices * len(np.atleast_1d(midis))) ** 0.5
    return np.stack([L * env * sc, R * env * sc])


def pluck(midi, dur=0.25, vel=0.8, cut=4800.0, decay=0.22):
    f = float(mtof(midi))
    n = nsamp(dur + 0.25)
    t = tt(n)
    s = 0.6 * saw(np.full(n, f * 1.003), _rng.random()) + 0.6 * saw(np.full(n, f * 0.997), _rng.random())
    s += 0.25 * pulse(np.full(n, f * 2), 0.3)
    fc = 280 + cut * vel * np.exp(-t / 0.09)
    s = svf(s, fc, 0.35)
    env = np.exp(-t / decay) * np.minimum(1, t / 0.002)
    rel = t > dur
    env[rel] *= np.exp(-(t[rel] - dur) / 0.04)
    return s * env * vel


def bass_note(midi, dur, vel=0.9, style="funk"):
    f = float(mtof(midi))
    n = nsamp(dur + 0.06)
    t = tt(n)
    if style == "lofi":
        s = np.sin(2 * np.pi * f * t) + 0.18 * tri(np.full(n, f))
        s = butter(s, 700, "low")
        env = adsr(n, 0.012, 0.4, 0.75, 0.06, gate=dur)
        return np.tanh(1.4 * s * env) * vel * 0.9
    if style == "sub":
        s = np.sin(2 * np.pi * f * t)
        env = adsr(n, 0.01, 0.6, 0.9, 0.06, gate=dur)
        return s * env * vel
    s = 0.55 * saw(np.full(n, f)) + 0.35 * pulse(np.full(n, f), 0.45) + 0.75 * np.sin(2 * np.pi * f * t)
    fc = 150 + (900 + 1300 * vel) * np.exp(-t / (0.07 if style == "funk" else 0.16))
    s = svf(s, fc, 0.32)
    env = adsr(n, 0.003, 0.25, 0.75, 0.04, gate=dur)
    y = s * env
    return np.tanh(1.7 * y) / np.tanh(1.7) * vel


def glock(midi, dur=0.6, vel=0.8):
    """Glockenspiel / music box (additive, inharmonic partials)."""
    f = float(mtof(midi))
    n = nsamp(max(dur, 1.6) + 0.4)
    t = tt(n)
    y = np.zeros(n)
    for ratio, amp, dec in ((1.0, 1.0, 1.4), (2.756, 0.35, 0.35), (5.404, 0.18, 0.12), (8.933, 0.08, 0.05)):
        if f * ratio < SR * 0.45:
            y += amp * np.sin(2 * np.pi * f * ratio * t + _rng.random()) * np.exp(-t / dec)
    y += 0.25 * noise(n) * np.exp(-t / 0.002)
    return y * np.minimum(1, t / 0.0008) * vel * 0.6


def lead_phrase(notes, t0, bar_len, glide=0.035, cut=5200.0, vib=0.012, octave_sub=True, detune=0.09):
    """Mono synth lead for a list of (bar, step16, dur16, midi). Returns (start_time, mono array)."""
    st = bar_len / 16
    evs = [(t0 + b * bar_len + s * st, d * st, m) for (b, s, d, m) in notes]
    a0 = evs[0][0]
    end = max(e[0] + e[1] for e in evs) + 0.35
    n = nsamp(end - a0)
    t = tt(n)
    f = np.zeros(n)
    gate = np.zeros(n)
    retr = np.zeros(n)
    cur = float(mtof(evs[0][2]))
    for k, (ts, dd, m) in enumerate(evs):
        i0 = nsamp(ts - a0)
        i1 = nsamp(ts + dd - a0) if k + 1 == len(evs) else nsamp(evs[k + 1][0] - a0)
        i1 = min(i1, n)
        tgt = float(mtof(m))
        seg = np.arange(i1 - i0) / SR
        f[i0:i1] = tgt + (cur - tgt) * np.exp(-seg / glide)
        cur = tgt
        g_end = min(n, nsamp(ts + dd * 0.92 - a0))
        gate[i0:g_end] = 1
        retr[i0:i1] = seg
    f[nsamp(evs[-1][0] + evs[-1][1] - a0):] = cur
    vibr = 1 + vib * np.sin(2 * np.pi * 5.6 * t) * np.clip((retr - 0.22) / 0.25, 0, 1)
    fr = f * vibr
    s = saw(fr * 2 ** (detune / 12), 0.1) + saw(fr * 2 ** (-detune / 12), 0.6) + 0.7 * saw(fr, 0.3)
    if octave_sub:
        s += 0.45 * pulse(fr / 2, 0.5)
    fc = cut * (0.42 + 0.58 * np.exp(-retr / 0.16))
    s = svf(s, fc, 0.2)
    sm = np.exp(-1 / (SR * 0.004))
    rel = np.exp(-1 / (SR * 0.05))
    out = _env_follow(gate, 1 - sm, 1 - rel)
    return a0, s * out * 0.3


@njit(cache=True)
def _env_follow(g, ka, kr):
    y = np.empty(g.shape[0])
    v = 0.0
    for i in range(g.shape[0]):
        k = ka if g[i] > v else kr
        v += k * (g[i] - v)
        y[i] = v
    return y


# ------------------------------------------------------------------ drums (one-shots)
def kick(kind="house"):
    n = nsamp(0.5)
    t = tt(n)
    if kind == "lofi":
        f = 48 + 95 * np.exp(-t / 0.03)
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.2)
        click = butter(noise(n), 2500, "high") * np.exp(-t / 0.002) * 0.15
        y = butter(body + click, 3500, "low")
        return np.tanh(1.5 * y) / np.tanh(1.5)
    f = 44 + 150 * np.exp(-t / 0.026) + 30 * np.exp(-t / 0.12)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR)
    env = np.where(t < 0.015, 1.0, np.exp(-(t - 0.015) / 0.27))
    click = butter(noise(n), 3000, "high") * np.exp(-t / 0.0018) * 0.4 + np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.003) * 0.25
    y = np.tanh(1.9 * (body * env + click)) / np.tanh(1.9)
    return butter(y, 9000, "low")


def snare(kind="pop"):
    n = nsamp(0.4)
    t = tt(n)
    tone = 0.55 * np.sin(2 * np.pi * np.cumsum(185 * (1 + 0.25 * np.exp(-t / 0.012))) / SR) * np.exp(-t / 0.05)
    tone += 0.3 * np.sin(2 * np.pi * 330 * t) * np.exp(-t / 0.04)
    nz = butter(noise(n), [900, 9500], "band") * np.exp(-t / (0.13 if kind == "pop" else 0.09))
    y = tone + 0.95 * nz
    y *= np.minimum(1, t / 0.0008)
    if kind == "lofi":
        y = butter(y, 5200, "low")
    return np.tanh(1.6 * y) / np.tanh(1.6)


def clap():
    n = nsamp(0.45)
    t = tt(n)
    out = np.zeros((2, n))
    for ch in range(2):
        nz = butter(noise(n), [800, 4200], "band")
        env = np.zeros(n)
        for k, off in enumerate((0.0, 0.009, 0.018)):
            m = t >= off
            env[m] += np.exp(-(t[m] - off) / 0.005) * (0.8 if k < 2 else 1.0)
        m = t >= 0.024
        env[m] += np.exp(-(t[m] - 0.024) / 0.11) * 0.9
        out[ch] = nz * env
    return out / np.abs(out).max()


_HAT_F = np.array([205.3, 304.4, 369.6, 522.7, 540.0, 800.0]) * 1.92


def hat(open_=False, kind="pop"):
    n = nsamp(0.5 if open_ else 0.12)
    t = tt(n)
    met = sum(pulse(np.full(n, f), 0.5, _rng.random()) for f in _HAT_F)
    met = butter(met, [6800, 15000], "band")
    nz = butter(noise(n), 7500, "high")
    dec = 0.24 if open_ else 0.032
    y = (0.6 * met + 0.5 * nz) * np.exp(-t / dec) * np.minimum(1, t / 0.0005)
    if kind == "lofi":
        y = butter(y, 9000, "low")
    return y / np.abs(y).max()


def shaker():
    n = nsamp(0.12)
    t = tt(n)
    y = butter(noise(n), [5000, 11000], "band") * np.minimum(1, t / 0.008) * np.exp(-t / 0.035)
    return y / np.abs(y).max()


def ride():
    n = nsamp(1.4)
    t = tt(n)
    met = sum(np.sin(2 * np.pi * f * t + _rng.random()) * a for f, a in
              ((3150, 0.5), (4870, 0.35), (5330, 0.3), (6900, 0.2), (8200, 0.15)))
    nz = butter(noise(n), 6000, "high") * 0.4
    y = (met + nz) * np.exp(-t / 0.5) * np.minimum(1, t / 0.0006)
    return y / np.abs(y).max()


def crash(dur=3.0):
    n = nsamp(dur)
    t = tt(n)
    out = np.zeros((2, n))
    for ch in range(2):
        nz = butter(noise(n), 500, "high")
        met = sum(pulse(np.full(n, f * (1.0 + 0.01 * ch)), 0.5, _rng.random()) for f in _HAT_F * 0.62)
        met = butter(met, 3000, "high")
        y = (0.75 * nz + 0.35 * met) * np.exp(-t / 1.1) * np.minimum(1, t / 0.001)
        fc = 6500 + 9000 * np.exp(-t / 0.5)
        out[ch] = svf(y, fc, 0.0)
    return out / np.abs(out).max()


def tom(f=120.0):
    n = nsamp(0.45)
    t = tt(n)
    fr = f * (1 + 0.6 * np.exp(-t / 0.04))
    y = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.2)
    y += butter(noise(n), 2000, "low") * np.exp(-t / 0.01) * 0.2
    return np.tanh(1.4 * y) / np.tanh(1.4)


def rim():
    n = nsamp(0.08)
    t = tt(n)
    y = (np.sin(2 * np.pi * 1700 * t) + 0.6 * np.sin(2 * np.pi * 820 * t)) * np.exp(-t / 0.012)
    y += butter(noise(n), 3000, "high") * np.exp(-t / 0.004) * 0.5
    return y / np.abs(y).max()


# ------------------------------------------------------------------ fx
def riser(dur, f0=250.0, f1=9000.0, pitch=True):
    n = nsamp(dur)
    t = tt(n)
    x = t / dur
    fc = f0 * (f1 / f0) ** (x ** 1.4)
    nz = svf(noise(n), fc, 0.55, "bp")
    y = nz * (x ** 1.6)
    if pitch:
        fr = 110 * 2 ** (2.0 * x ** 1.3)
        sw = saw(fr) * 0.25 + saw(fr * 1.5) * 0.12
        y += svf(sw, 600 + 6000 * x ** 2, 0.2) * x ** 2.2
    return np.stack([y, np.roll(y, 37)]) * 0.9


def reverse_crash(dur=1.6):
    c = crash(dur + 0.2)[:, :nsamp(dur)]
    return c[:, ::-1] * np.linspace(0.2, 1, c.shape[1])[None] ** 2


def impact(dur=2.5):
    n = nsamp(dur)
    t = tt(n)
    f = 30 + 60 * np.exp(-t / 0.12)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.9)
    nz = butter(noise(n), 1800, "low") * np.exp(-t / 0.18) * 0.6
    y = np.tanh(2.0 * (sub + nz)) / np.tanh(2.0)
    return np.stack([y, y])


def whoosh(dur=0.7, f0=500.0, f1=4500.0):
    n = nsamp(dur)
    t = tt(n)
    x = t / dur
    fc = f0 * (f1 / f0) ** x
    out = np.zeros((2, n))
    for ch in range(2):
        out[ch] = svf(noise(n), fc * (1 + 0.1 * ch), 0.4, "bp")
    env = np.sin(np.pi * np.clip(x, 0, 1)) ** 2
    return out * env[None]


def heartbeat():
    n = nsamp(0.5)
    t = tt(n)
    y = np.zeros(n)
    for off, a in ((0.0, 1.0), (0.2, 0.65)):
        m = t >= off
        tt_ = t[m] - off
        y[m] += a * np.sin(2 * np.pi * (48 + 30 * np.exp(-tt_ / 0.02)) * tt_) * np.exp(-tt_ / 0.08)
    return np.tanh(1.5 * y)


def vinyl(dur):
    n = nsamp(dur)
    hiss = butter(noise(n), [1200, 9000], "band") * 0.05
    cr = np.zeros(n)
    k = _rng.poisson(9 * dur)
    pos = _rng.integers(0, n - 200, k)
    for p in pos:
        L = _rng.integers(20, 120)
        cr[p:p + L] += _rng.standard_normal(L) * np.exp(-np.arange(L) / (L / 4)) * _rng.uniform(0.2, 0.9)
    cr = butter(cr, 1500, "high")
    y = hiss + cr * 0.5
    return np.stack([y, np.roll(y, 211)])


# ------------------------------------------------------------------ space
def make_ir(rt=2.2, pre=0.018, damp=0.5, seed=3, er=True):
    r = np.random.default_rng(seed)
    n = nsamp(rt * 1.25)
    t = tt(n)
    out = np.zeros((2, n))
    for ch in range(2):
        nz = r.standard_normal(n)
        lo = butter(nz, 600, "low") * np.exp(-t / (rt / 6.9 * 1.15))
        mid = butter(nz, [600, 4000], "band") * np.exp(-t / (rt / 6.9))
        hi = butter(nz, 4000, "high") * np.exp(-t / (rt / 6.9 * damp))
        y = lo + mid + 0.8 * hi
        y *= np.minimum(1, t / 0.012)
        p = nsamp(pre)
        y = np.concatenate([np.zeros(p), y[:-p]])
        if er:
            for k in range(7):
                d = nsamp(r.uniform(0.006, 0.045) + pre * 0.3)
                if d < n:
                    y[d] += r.uniform(0.25, 0.6) * (1 if r.random() > 0.5 else -1) * 3
        out[ch] = y
    return out / np.sqrt((out ** 2).sum(axis=1, keepdims=True)) * 0.9


def convolve(x, ir):
    """x (2, n) stereo, ir (2, m) -> (2, n) wet."""
    out = np.zeros_like(x)
    for ch in range(2):
        out[ch] = signal.oaconvolve(x[ch], ir[ch], mode="full")[:x.shape[1]]
    return out


def pingpong(x, delay, fb=0.35, n_taps=6, lp=3500.0):
    """x stereo or mono -> stereo echoes only (no dry)."""
    if x.ndim == 1:
        x = np.stack([x, x])
    mono = butter(x.mean(0), [250, lp], "band")
    out = np.zeros((2, x.shape[1]))
    d = nsamp(delay)
    for k in range(1, n_taps + 1):
        sh = d * k
        if sh >= x.shape[1]:
            break
        ch = (k - 1) % 2
        out[ch, sh:] += mono[:-sh] * fb ** (k - 1) * 0.7
    return out


def chorus(x, depth=0.0025, base=0.012, rate=0.8):
    """Stereo chorus on a mono or stereo signal."""
    if x.ndim == 1:
        x = np.stack([x, x])
    n = x.shape[1]
    t = tt(n)
    out = np.zeros_like(x)
    idx = np.arange(n, dtype=np.float64)
    for ch in range(2):
        d = (base + depth * np.sin(2 * np.pi * rate * t + ch * np.pi / 2)) * SR
        out[ch] = 0.62 * x[ch] + 0.48 * np.interp(idx - d, idx, x[ch], left=0.0)
    return out


def duck_curve(n, hits, depth=0.5, attack=0.004, release=0.16):
    """Gain curve (n,) that dips after each hit time (seconds)."""
    g = np.ones(n)
    L = nsamp(release * 5)
    tl = tt(L)
    shape = 1 - depth * np.minimum(1, tl / attack) * np.exp(-np.maximum(tl - attack, 0) / release)
    for h in hits:
        i0 = nsamp(h)
        if i0 >= n or i0 < 0:
            continue
        i1 = min(n, i0 + L)
        g[i0:i1] = np.minimum(g[i0:i1], shape[:i1 - i0])
    return g


def tape_stop(x, t0, dur=0.8):
    """Slows x (stereo) to a halt between t0 and t0+dur; silence after."""
    i0 = nsamp(t0)
    m = nsamp(dur)
    if i0 >= x.shape[1]:
        return x
    rate = np.linspace(1, 0, m) ** 1.5
    pos = i0 + np.cumsum(rate)
    for ch in range(2):
        seg = np.interp(pos, np.arange(x.shape[1]), x[ch])
        seg *= np.linspace(1, 0.3, m)
        x[ch, i0:i0 + m] = seg[:max(0, min(m, x.shape[1] - i0))]
        x[ch, i0 + m:] = 0
    return x


def pan2(y, pan=0.0):
    a = (pan + 1) * np.pi / 4
    return np.stack([y * np.cos(a), y * np.sin(a)]) * 1.4142
