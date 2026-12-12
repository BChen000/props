"""Soundtrack: a mallet bell on every landing (the melody), an oom-pah of bass and soft chord bells, a glassy tick
under each landing, and reverb. Every sound is made once and placed in three copies of the loop; the middle copy
is kept, so the end flows into the start with the same tails and the loop seam can't be heard."""
import os
import sys
import numpy as np
import scipy.signal as sig

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))
import bells as B  # noqa: E402
import settings as S  # noqa: E402
import choreo as C  # noqa: E402

LEAD_GAIN, SPARK_GAIN, TICK_GAIN = 0.95, 0.16, 0.10
BASS_GAIN, INNER_GAIN = 0.42, 0.13
PAN_WIDTH = 0.35
VOICING = {   # bass root, bass fifth, chord tones
    "Am": (45, 52, [57, 60, 64]),
    "E": (40, 47, [56, 59, 64]),
    "Dm": (50, 45, [57, 62, 65]),
}


def events():
    """(time, samples, gain, pan) for one loop."""
    B.reset_rng()
    r = np.random.default_rng(3)
    ev = []
    xs = C.P[:, 0]
    for i, (m, beats) in enumerate(S.SONG):
        t = C.T_LAND[i]
        pan = float(np.clip(xs[i] / 6.0, -1, 1)) * PAN_WIDTH
        ev.append((t, B.bell(B.mtof(m), kind="lead"), LEAD_GAIN, pan))
        if beats >= 1:
            ev.append((t + 0.004, B.bell(B.mtof(m + 12), kind="spark"), SPARK_GAIN * min(1.0, beats / 2), -pan))
        ev.append((t, B.knock(r.uniform(2400, 2900), 0.006, 0.45, 0.07), TICK_GAIN, pan))
    beat = C.BEAT
    for bar, ch in enumerate(S.CHORDS):
        root, fifth, inner = VOICING[ch]
        t0 = bar * 4 * beat
        ev.append((t0, B.bell(B.mtof(root), kind="bass"), BASS_GAIN, -0.1))
        ev.append((t0 + 2 * beat, B.bell(B.mtof(fifth), kind="bass"), BASS_GAIN * 0.8, 0.1))
        for b in (1, 3):
            for j, n in enumerate(inner):
                ev.append((t0 + b * beat + 0.006 * j, B.bell(B.mtof(n), kind="inner"), INNER_GAIN, (j - 1) * 0.4))
    return ev


def soundtrack():
    T = C.PERIOD
    n = int(round(T * B.SR))
    buf = np.zeros((2, 3 * n + B.SR * 6))
    for t, y, g, p in events():
        for k in range(3):
            B.add(buf, y, t + k * T, g, p)
    ir = B.reverb_ir()
    wet = np.stack([sig.fftconvolve(buf[c], ir[c])[:buf.shape[1]] for c in range(2)])
    mix = buf * 0.82 + wet * 0.34
    mix = sig.lfilter(*sig.butter(2, 35 / (B.SR / 2), btype="high"), mix, axis=1)
    mix = mix[:, 2 * n:3 * n]          # third copy: everything before it is in steady state
    mix = mix / np.abs(mix).max() * 0.89
    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    return (mix.T * 32767 * 0.97).astype(np.int16)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "build", "music.wav")
    a = soundtrack()
    B.write_wav(out, a)
    print(out, a.shape[0] / B.SR, "s")
