"""Final soundtrack: the score (build/music.wav from score.py) + race sound effects from the simulation (marble clacks,
wall thuds, the kerb strike, rolling rumble), the replay's slowed hits, small touches in the marble girl's room
(pencil, a marble clink as we dive into the jar) and whooshes on the cuts. Normalized to -14 LUFS.
Writes build/soundtrack.wav (44.1 kHz stereo)."""
import json
import math

import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy import signal

import synth as S
from synth import SR, nsamp
from timing import Race
from score import limiter


def clack(strength=1.0, pitch=1.0):
    n = nsamp(0.06)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f, a, dec in ((3200, 1.0, 0.010), (5100, 0.6, 0.007), (2300, 0.5, 0.014)):
        s += a * np.sin(2 * np.pi * f * pitch * t) * np.exp(-t / dec)
    s += S.butter(S.noise(n), 2000, "high") * np.exp(-t / 0.004) * 0.5
    return s / np.abs(s).max() * 0.5 * strength


def thud(strength=1.0):
    n = nsamp(0.09)
    t = np.arange(n) / SR
    s = S.butter(S.noise(n), 700, "low") * np.exp(-t / 0.02) + np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.03) * 0.6
    return s / np.abs(s).max() * 0.5 * strength


def bump():
    n = nsamp(0.25)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(90 + 120 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.08)
    return s * 0.8


def pencil(d=1.6):
    n = nsamp(d)
    t = np.arange(n) / SR
    nz = S.butter(S.noise(n), [2500, 7000], "band")
    strokes = 0.5 + 0.5 * np.sin(2 * np.pi * 3.1 * t) * np.sin(2 * np.pi * 0.7 * t + 1)
    return nz * np.clip(strokes, 0, 1) ** 2 * 0.12


def clink():
    out = np.zeros(nsamp(0.6))
    r = np.random.default_rng(4)
    for k in range(5):
        c = clack(0.5 * r.uniform(0.6, 1.0), r.uniform(1.1, 1.5))
        i = nsamp(k * 0.045 + r.uniform(0, 0.02))
        out[i:i + len(c)] += c
    return out


def add(buf, sig, t, gain=1.0, pan=0.0):
    if sig.ndim == 1:
        sig = S.pan2(sig, pan)
    i0 = nsamp(t)
    if i0 < 0:
        sig, i0 = sig[:, -i0:], 0
    m = min(sig.shape[1], buf.shape[1] - i0)
    if m > 0:
        buf[:, i0:i0 + m] += sig[:, :m] * gain


def build():
    plan = json.load(open("build/plan.json"))
    segs = {}
    for s in plan["segments"]:
        segs.setdefault(s["kind"], s)
    T = lambda k: (segs[k]["v0"] / 30.0, segs[k]["v1"] / 30.0)
    music, sr = sf.read("build/music.wav", dtype="float32")
    music = music.T.astype(np.float64)
    total = plan["total"] + 0.5
    n = nsamp(total)
    if music.shape[1] < n:
        music = np.pad(music, ((0, 0), (0, n - music.shape[1])))
    music = music[:, :n]
    fx = np.zeros((2, n))
    race = Race()
    t_go = plan["t_go"]
    r0, r1 = T("race")
    vt = lambda simt: r0 + (simt - t_go)
    # ---- her room: pencil scratches, a clink of marbles as we dive into the jar
    o0, o1 = T("girl_out")
    add(fx, clink(), o0 + 0.15, 0.25, pan=0.2)
    for k in range(3):
        add(fx, pencil(1.2), o0 + 2.0 + k * 2.4, 0.45, pan=-0.15)
    # ---- whooshes on the bigger cuts
    for k in ("teams", "grid", "girl_out"):
        add(fx, S.whoosh(0.5, 600, 3800), T(k)[0] - 0.25, 0.22)
    # ---- race
    ev = race.ev
    last = -1
    for e in ev:
        kind, t = int(e[1]), e[0]
        if t < t_go:
            continue
        v = vt(t)
        if v > r1:
            break
        if kind == 0 and e[4] > 2.5:
            if v - last < 0.03:
                continue
            last = v
            g = float(np.clip(e[4] / 25, 0.06, 0.55))
            add(fx, clack(g, 0.85 + 0.3 * ((int(e[2]) * 7 + int(e[3]) * 3) % 10) / 10), v, 1.0,
                pan=float(np.clip((e[5] % 60) / 30 - 1, -0.6, 0.6)))
        elif kind == 1 and e[4] > 6:
            add(fx, thud(float(np.clip(e[4] / 30, 0.05, 0.35))), v, 1.0)
        elif kind == 5:
            add(fx, clack(0.25, 1.2), v, 1.0)
            add(fx, thud(0.25), v + 0.18, 1.0)
        elif kind == 3:
            add(fx, clack(0.9, 0.9), v, 1.0)
            add(fx, thud(0.9), v + 0.02, 1.0)
            add(fx, bump(), v + 0.05, 0.6)
    # rolling rumble from the marbles' speeds
    hop = int(SR / 30)
    nr = int((r1 - r0) * 30)
    amp = np.zeros(nr)
    for k in range(nr):
        t = t_go + k / 30.0
        f = race.fi(t)
        on = race.st[f, :16] == 1
        sp = np.abs(race.u[f, :16][on])
        amp[k] = math.sqrt(np.sum((sp / 40.0) ** 2)) if len(sp) else 0.0
    rum = S.butter(S.butter(S.noise(nr * hop + hop), 90, "high"), 900, "low")[:nr * hop]
    env = np.repeat(amp, hop)[:len(rum)]
    env = signal.lfilter([0.002], [1, -0.998], env)
    rum = rum * env
    i0 = nsamp(r0)
    m = min(len(rum), n - i0)
    fx[0, i0:i0 + m] += rum[:m] * 0.10
    fx[1, i0:i0 + m] += rum[:m] * 0.10
    # ---- replay: the key hits, slowed
    for e in ev:
        if int(e[1]) == 3 or (int(e[1]) == 0 and 321 < e[0] < 326 and e[4] > 6):
            for sh in segs["replay"]["shots"]:
                a, rr = sh["sim0"], sh["rate"]
                b_ = a + (sh["v1"] - sh["v0"]) / 30.0 * rr
                if a <= e[0] < b_:
                    v = sh["v0"] / 30.0 + (e[0] - a) / rr
                    add(fx, clack(0.6, 0.55), v, 1.0)
                    add(fx, thud(0.6), v + 0.03, 1.0)
    mix = music + fx * 0.85
    fi = nsamp(0.012)
    mix[:, :fi] *= np.linspace(0, 1, fi)[None]
    meter = pyln.Meter(SR)
    lufs = meter.integrated_loudness(mix.T)
    mix *= 10 ** ((-14.0 - lufs) / 20)
    mix = limiter(mix, 0.89)
    print("loudness before", round(lufs, 2), "after", round(meter.integrated_loudness(mix.T), 2), "peak",
          round(float(np.abs(mix).max()), 3))
    sf.write("build/soundtrack.wav", mix.T.astype(np.float32), SR, subtype="PCM_16")
    print("soundtrack", round(n / SR, 1), "s")


if __name__ == "__main__":
    build()
