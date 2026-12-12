"""Soundtrack for Marble Void Stairs, all synthesized (no samples, nothing for Content ID to claim).

- Marble clatter: one hit per impact from the physics sim (wood, wall, rail, marble on marble), loudness from
  impact speed and distance to the camera, panned by where it is on screen.
- A rolling bed that follows how many marbles are clattering near the camera.
- Satie's Gymnopedie No. 1 (1888, public domain) on a music box, with a soft pad and bass.
- A pop and a sparkle when each door bursts, whooshes for the dives, and a fall into the dark at the end where
  the music slows down and goes muffled.
Writes build/audio.wav.
"""
import os

import numpy as np
import scipy.signal as sig
from scipy.io import wavfile

import settings as S
import make_video as M

SR = 48000
N = int((S.DURATION + 0.5) * SR)
rng = np.random.default_rng(7)

MUSIC_BPM = 72.0
MUSIC_GAIN = 0.5
CLATTER_GAIN = 2.4
ROLL_GAIN = 0.7
SFX_GAIN = 0.75
TARGET_LUFS = -13.0


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env_exp(n, tau, att=0.002):
    t = np.arange(n) / SR
    e = np.exp(-t / tau)
    a = int(att * SR)
    if a > 0:
        e[:a] *= np.linspace(0, 1, a)
    return e


def knock(freq, tau, noise_amt, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * freq * t) * np.exp(-t / tau)
    y += 0.5 * np.sin(2 * np.pi * freq * 2.31 * t) * np.exp(-t / (tau * 0.5))
    nz = rng.standard_normal(n) * np.exp(-t / 0.003)
    b, a = sig.butter(2, [min(freq * 1.4, 9000) / (SR / 2), min(freq * 4.5, 20000) / (SR / 2)], btype="band")
    y += noise_amt * sig.lfilter(b, a, nz)
    y[:int(0.0006 * SR)] *= np.linspace(0, 1, int(0.0006 * SR))
    return y / (np.abs(y).max() + 1e-9)


def ting(freq, dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / d) for r, a, d in ((1, 1, 0.16), (2.76, 0.5, 0.08), (5.4, 0.25, 0.04)))
    y += 0.3 * knock(freq * 1.6, 0.004, 0.6, dur)
    return y / np.abs(y).max()


BANK = {
    "wood": [knock(rng.uniform(620, 1050), 0.016, 0.45, 0.10) + 0.35 * knock(rng.uniform(190, 260), 0.03, 0.0, 0.10) for _ in range(20)],
    "ball": [knock(rng.uniform(2700, 4300), 0.0045, 0.55, 0.05) for _ in range(20)],
    "metal": [ting(rng.uniform(1700, 3100)) for _ in range(12)],
    "wall": [knock(rng.uniform(330, 480), 0.012, 0.3, 0.09) for _ in range(12)],
}
MAT = {1: "wood", 7: "ball", 3: "metal", 6: "metal", 0: "wall", 4: "wall", 5: "wall"}
LEVEL = {"wood": 0.30, "ball": 0.13, "metal": 0.10, "wall": 0.22}


def add(buf, y, t, gain, pan=0.0):
    i = int(round(t * SR))
    if i < 0 or i >= buf.shape[1]:
        return
    n = min(len(y), buf.shape[1] - i)
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
    buf[0, i:i + n] += y[:n] * gain * np.cos(a)
    buf[1, i:i + n] += y[:n] * gain * np.sin(a)


def camera_track():
    ts = np.arange(0, S.DURATION + 0.6, 0.01)
    P, Rt = [], []
    for t in ts:
        p, f, u = M.cam_at(t)
        P.append(p); Rt.append(np.cross(f, u))
    return ts, np.array(P), np.array(Rt)


def clatter():
    ev = np.fromfile(os.path.join(S.BUILD, "events.bin"), np.float32).reshape(-1, 6)
    ev = ev[ev[:, 0] < S.DURATION]
    ts, P, Rt = camera_track()
    k = np.clip((ev[:, 0] / 0.01).astype(int), 0, len(ts) - 1)
    d = ev[:, 3:6] - P[k]
    dist = np.linalg.norm(d, axis=1)
    pan = np.einsum("ij,ij->i", d, Rt[k]) / np.maximum(dist, 1.0) * 0.8
    att = 1.0 / (1.0 + (dist / 3.5) ** 2)
    buf = np.zeros((2, N))
    energy = np.zeros(int(S.DURATION * 100) + 10)
    for (t, sp, mat, x, y, z), a, pn in zip(ev, att, pan):
        kind = MAT.get(int(mat), "wall")
        g = LEVEL[kind] * min(1.0, sp / 4.0) ** 1.4 * a * rng.uniform(0.75, 1.15)
        if g < 0.0015:
            continue
        bank = BANK[kind]
        add(buf, bank[rng.integers(len(bank))], t, g, pn)
        energy[int(t * 100)] += g * g
    hp = sig.butter(2, 140 / (SR / 2), btype="high")
    buf = sig.lfilter(*hp, buf, axis=1)
    return buf, energy


def rolling(energy):
    e = np.sqrt(sig.convolve(energy, np.hanning(31) / np.hanning(31).sum(), mode="same"))
    env = np.interp(np.arange(N) / SR, np.arange(len(e)) / 100.0, e)
    nz = rng.standard_normal((2, N))
    b, a = sig.butter(2, [350 / (SR / 2), 2600 / (SR / 2)], btype="band")
    nz = sig.lfilter(b, a, nz, axis=1)
    am = 1 + 0.5 * sig.lfilter(*sig.butter(1, 30 / (SR / 2)), rng.standard_normal(N))
    return nz * env * am * 1.6


def music_box(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for det in (-0.0025, 0.0025):
        f = freq * (1 + det)
        y += np.sin(2 * np.pi * f * t) * np.exp(-t / 1.6)
        y += 0.28 * np.sin(2 * np.pi * f * 4.0 * t) * np.exp(-t / 0.35)
        y += 0.12 * np.sin(2 * np.pi * f * 6.8 * t) * np.exp(-t / 0.12)
    y += 0.25 * knock(freq * 3, 0.004, 0.4, dur)[:n]
    y[:int(0.002 * SR)] *= np.linspace(0, 1, int(0.002 * SR))
    return y / np.abs(y).max()


def pad(freqs, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for f in freqs:
        for det in (-0.004, 0.0, 0.004):
            ph = rng.uniform(0, 2 * np.pi)
            y += np.sin(2 * np.pi * f * (1 + det) * t + ph) + 0.18 * np.sin(4 * np.pi * f * (1 + det) * t + ph)
    att, rel = int(0.35 * SR), int(0.9 * SR)
    e = np.ones(n); e[:att] = np.linspace(0, 1, att) ** 2; e[-rel:] *= np.linspace(1, 0, rel) ** 1.5
    y = sig.lfilter(*sig.butter(2, 2200 / (SR / 2)), y * e)
    return y / (np.abs(y).max() + 1e-9)


def bass(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(4 * np.pi * freq * t)
    e = np.exp(-t / 1.8); e[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))
    e[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))
    return y * e / 1.25


def music():
    beat = 60.0 / MUSIC_BPM
    bar = 3 * beat
    buf = np.zeros((2, N))
    nbars = int(np.ceil(S.DURATION / bar)) + 1
    G = dict(bass=43, chord=(59, 62, 66))   # Gmaj7: G2 | B3 D4 F#4
    D = dict(bass=38, chord=(57, 61, 66))   # Dmaj7: D2 | A3 C#4 F#4
    for b in range(nbars):
        ch = G if b % 2 == 0 else D
        t0 = b * bar
        add(buf, bass(mtof(ch["bass"]), bar + 0.4), t0, 0.32, 0.0)
        add(buf, pad([mtof(m) for m in ch["chord"]], 2 * beat + 0.8), t0 + beat, 0.10, 0.0)
        for i, m in enumerate(ch["chord"]):
            add(buf, music_box(mtof(m), 2.2), t0 + beat + 0.012 * i, 0.07, (-0.3, 0.0, 0.3)[i])
    mel = [  # (bar from 0, beat 0-2, midi, beats)
        (2, 1, 78, 1), (2, 2, 81, 1), (3, 0, 79, 1), (3, 1, 78, 1), (3, 2, 73, 1), (4, 0, 71, 1), (4, 1, 73, 1), (4, 2, 74, 1),
        (5, 0, 69, 3), (6, 0, 66, 3),
        (8, 1, 78, 1), (8, 2, 81, 1), (9, 0, 79, 1), (9, 1, 78, 1), (9, 2, 73, 1),
    ]
    for (b, bt, m, n) in mel:
        t = b * bar + bt * beat
        add(buf, music_box(mtof(m), 2.6), t, 0.2, 0.08)
        add(buf, music_box(mtof(m + 12), 1.5), t + 0.004, 0.035, -0.15)
    # the fall at the end: the music slows to a crawl and goes muffled
    t = np.arange(N) / SR
    a, b2 = 22.6, S.DURATION
    u = np.clip((t - a) / (b2 - a), 0, 1)
    rate = 1 - 0.5 * u ** 1.6
    src = np.cumsum(rate) / SR
    out = np.stack([np.interp(src, t, buf[c]) for c in range(2)])
    cut = 7000 * (1 - u) ** 2.4 + 250
    y = np.zeros_like(out)
    blocks = 0.05
    zi = None
    for k in range(int(np.ceil(N / (blocks * SR)))):
        i0, i1 = int(k * blocks * SR), min(N, int((k + 1) * blocks * SR))
        bb, aa = sig.butter(2, min(cut[i0], 20000) / (SR / 2))
        if zi is None:
            zi = np.zeros((2, 2))
        y[:, i0:i1], zi = sig.lfilter(bb, aa, out[:, i0:i1], axis=1, zi=zi)
    return y


def whoosh(t0, t1, peak, f_lo=250, f_hi=2600, gain=1.0):
    n = int((t1 - t0) * SR)
    tt = np.linspace(0, 1, n)
    pk = (peak - t0) / (t1 - t0)
    env = np.where(tt < pk, (tt / pk) ** 2.2, ((1 - tt) / (1 - pk)) ** 1.6)
    nz = rng.standard_normal((2, n))
    fc = f_lo + (f_hi - f_lo) * np.sin(np.pi * np.clip(tt / (2 * pk), 0, 1)) ** 2
    y = np.zeros((2, n))
    zi = np.zeros((2, 4))
    blk = int(0.02 * SR)
    for i in range(0, n, blk):
        c = fc[i]
        bb, aa = sig.butter(2, [max(40, c * 0.5) / (SR / 2), min(c * 1.8, 20000) / (SR / 2)], btype="band")
        y[:, i:i + blk], zi = sig.lfilter(bb, aa, nz[:, i:i + blk], axis=1, zi=zi)
    return y * env * gain


def sfx():
    buf = np.zeros((2, N))
    for d in S.DOORS:
        t = d["t"]
        n = int(0.5 * SR)
        tt = np.arange(n) / SR
        f = 60 + 160 * np.exp(-tt / 0.05)
        pop = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.09)
        add(buf, pop, t - 0.02, 0.55, 0.0)
        for i, m in enumerate((86, 90, 93, 98)):
            add(buf, music_box(mtof(m), 1.4), t + 0.035 * i, 0.06, (-0.4, -0.1, 0.2, 0.45)[i])
        w = whoosh(t - 0.25, t + 0.5, t, 800, 5000, 0.12)
        i0 = int((t - 0.25) * SR)
        buf[:, i0:i0 + w.shape[1]] += w[:, :N - i0]
    for (a, b, pk, lo, hi, g) in ((9.0, 11.0, 9.9, 200, 2400, 0.4), (16.8, 18.9, 17.8, 250, 2800, 0.35),
                                  (19.2, 20.4, 19.6, 400, 3200, 0.18), (22.2, S.DURATION + 0.3, 23.4, 120, 900, 0.5)):
        w = whoosh(a, b, pk, lo, hi, g)
        i0 = int(a * SR)
        m = min(w.shape[1], N - i0)
        buf[:, i0:i0 + m] += w[:, :m]
    # arrival in section B: a soft low boom as its light comes on
    n = int(2.0 * SR); tt = np.arange(n) / SR
    boom = np.sin(2 * np.pi * (38 + 20 * np.exp(-tt / 0.4)) * tt) * np.exp(-tt / 0.7) * np.minimum(1, tt / 0.03)
    add(buf, boom, S.LIGHT_B_ON[1] - 0.1, 0.45, 0.0)
    return buf


def reverb_ir(seconds=3.2, rt60=2.8):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = []
    for ch in range(2):
        nz = rng.standard_normal(n)
        lo = sig.lfilter(*sig.butter(1, 2500 / (SR / 2)), nz)
        y = lo * 10 ** (-3 * t / rt60) + (nz - lo) * 10 ** (-3 * t / (rt60 * 0.4))
        y = np.concatenate([np.zeros(int(0.02 * SR)), y])[:n]
        out.append(y / np.sqrt((y ** 2).sum()))
    return np.array(out)


def main():
    cl, energy = clatter()
    roll = rolling(energy)
    mu = music()
    fx = sfx()
    ir = reverb_ir()
    dry = cl * CLATTER_GAIN + roll * ROLL_GAIN + mu * MUSIC_GAIN + fx * SFX_GAIN
    send = cl * 0.25 + mu * MUSIC_GAIN * 0.9 + fx * SFX_GAIN * 0.5
    wet = np.stack([sig.fftconvolve(send[c], ir[c])[:N] for c in range(2)])
    mix = dry + wet * 0.45
    mix = sig.lfilter(*sig.butter(2, 30 / (SR / 2), btype="high"), mix, axis=1)
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.9
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)
    n = int(S.DURATION * SR)
    mix = mix[:, :n]
    fo = int(0.5 * SR)
    mix[:, -fo:] *= np.linspace(1, 0, fo) ** 2
    out = os.path.join(S.BUILD, "audio.wav")
    wavfile.write(out, SR, (mix.T * 32767 * 0.95).astype(np.int16))
    # bring it to TARGET_LUFS (measured with ffmpeg's EBU R128 meter)
    import re
    import subprocess
    r = subprocess.run(["ffmpeg", "-nostats", "-i", out, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])
    g = 10 ** ((TARGET_LUFS - lufs) / 20)
    wavfile.write(out, SR, np.clip(mix.T * 0.95 * g, -1, 1).__mul__(32767).astype(np.int16))
    print("audio: %s (%.1f -> %.1f LUFS)" % (out, lufs, TARGET_LUFS))


if __name__ == "__main__":
    main()
