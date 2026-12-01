"""The soundtrack, synthesized with numpy (no samples): a low space pad, marble rumble during the race,
countdown beeps and a GO chord, a whoosh for every jet stream, a heartbeat under the photo finish and a fanfare
for the podium. build(cues, duration, path) writes a 48 kHz stereo WAV."""
import math
import wave
import numpy as np

SR = 48000


def _env(n, a, r):
    e = np.ones(n); ka, kr = int(a * SR), int(r * SR)
    if ka:
        e[:ka] = np.linspace(0, 1, ka)
    if kr:
        e[-kr:] *= np.linspace(1, 0, kr) ** 2
    return e


def tone(f, d, a=0.005, r=0.2, harm=(1, 0.3, 0.1)):
    t = np.arange(int(d * SR)) / SR
    x = sum(h * np.sin(2 * math.pi * f * (k + 1) * t) for k, h in enumerate(harm))
    return x * _env(len(t), a, r)


def noise_band(d, lo, hi, seed=0):
    rng = np.random.default_rng(seed); n = int(d * SR)
    X = np.fft.rfft(rng.standard_normal(n)); fr = np.fft.rfftfreq(n, 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0
    x = np.fft.irfft(X, n); return x / (np.abs(x).max() + 1e-9)


def add(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    x = x[:len(buf) - i]
    buf[i:i + len(x), 0] += x * gain * (1 - max(pan, 0))
    buf[i:i + len(x), 1] += x * gain * (1 + min(pan, 0))


def build(cues, dur, path):
    """cues: dict(beeps=[t..], go=t, race=(t0, t1), jets=[t..], finish=t, heart=(t0, t1), podium=t)."""
    n = int(dur * SR); buf = np.zeros((n, 2))
    t = np.arange(n) / SR
    pad = sum(np.sin(2 * math.pi * f * t + k) for k, f in enumerate((55, 82.4, 110, 164.8))) / 4
    pad *= 0.06 * (0.7 + 0.3 * np.sin(2 * math.pi * 0.07 * t))
    buf += pad[:, None]
    for b in cues.get("beeps", []):
        add(buf, tone(660, 0.18, r=0.12), b, 0.35)
    if "go" in cues:
        for f in (523.25, 659.25, 783.99, 1046.5):
            add(buf, tone(f, 0.7, r=0.5), cues["go"], 0.16)
    if "race" in cues:
        t0, t1 = cues["race"]; d = t1 - t0
        rum = noise_band(d, 40, 260, 1) * 0.6 + noise_band(d, 900, 2600, 2) * 0.08
        add(buf, rum * _env(len(rum), 0.6, 0.8), t0, 0.22)
    for j, jt in enumerate(cues.get("jets", [])):
        w = noise_band(1.2, 300, 5000, 10 + j); tt = np.arange(len(w)) / SR
        sweep = np.sin(math.pi * np.clip(tt / 1.2, 0, 1)) ** 2
        add(buf, w * sweep, jt, 0.18, pan=0.4 * math.sin(j * 1.7))
    if "heart" in cues:
        h0, h1 = cues["heart"]; b = h0
        while b < h1:
            for o, g in ((0, 1.0), (0.16, 0.7)):
                add(buf, tone(55, 0.18, a=0.003, r=0.15, harm=(1, 0.5)), b + o, 0.5 * g)
            b += 0.55
    if "finish" in cues:
        add(buf, noise_band(0.6, 2000, 9000, 30) * _env(int(0.6 * SR), 0.002, 0.5), cues["finish"], 0.15)
    if "podium" in cues:
        for k, f in enumerate((523.25, 659.25, 783.99, 1046.5, 1318.5)):
            add(buf, tone(f, 1.4 - 0.12 * k, r=0.9, harm=(1, 0.5, 0.25, 0.1)), cues["podium"] + 0.11 * k, 0.13)
    fade = int(0.8 * SR); buf[-fade:] *= np.linspace(1, 0, fade)[:, None]
    buf *= 0.89 / (np.abs(buf).max() + 1e-9)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((buf * 32767).astype("<i2").tobytes())
