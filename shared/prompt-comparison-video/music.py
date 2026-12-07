"""An original lofi loop played on Minecraft's note block samples (keys on pling, harp arpeggios, bass, bell melody,
bass drum / snare / hat), with a low-pass and a small noise-tail reverb. Fmaj7 - Em7 - Dm7 - Cmaj7 at 84 BPM, swung.

  render(seconds, sections, snd_dir) -> float32 array (n, 2) at 48 kHz
  sections: {"keys"|"harp"|"bass"|"drums"|"bell"|"end": [(first_bar, end_bar), ...]}
  python3 music.py <snd_dir> [seconds]   writes out/music_demo.wav with every layer on
"""
import os
import subprocess
import sys

import numpy as np

SR = 48000
BPM = 84
SWING = 0.09
LOWPASS_HZ = 5200
REVERB_S, REVERB_WET, SEED = 1.4, 0.22, 3
SAMPLES = ["note_harp", "note_bass", "note_bell", "note_hat", "note_snare", "note_bd", "note_pling", "note_flute"]
REF = {"note_harp": 66, "note_bass": 42, "note_bell": 90, "note_pling": 66, "note_flute": 78}
CHORDS = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]
ROOTS = [41, 40, 38, 36]
ARP = [[65, 69, 72, 76], [64, 67, 71, 74], [62, 65, 69, 72], [60, 64, 67, 71]]
MELODY = [[(0, 81), (3, 79), (4, 76)], [(0, 79), (4, 74), (6, 76)], [(0, 77), (2, 76), (4, 72)], [(0, 71), (4, 72)],
          [(0, 81), (2, 83), (3, 81), (4, 79)], [(0, 76), (4, 74)], [(0, 77), (3, 76), (4, 74), (6, 72)], [(0, 72)]]


def load(snd, name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(snd, name + ".ogg"), "-f", "f32le", "-ac", "1",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def render(total, sections, snd):
    from scipy.signal import fftconvolve, lfilter
    S = {n: load(snd, n) for n in SAMPLES}

    def pitched(name, midi):
        s = S[name]
        idx = np.arange(0, len(s) - 1, 2 ** ((midi - REF[name]) / 12))
        return np.interp(idx, np.arange(len(s)), s)

    buf = np.zeros((int((total + 4) * SR), 2), np.float32)

    def place(sig, t, gain, pan=0.0):
        i = int(t * SR)
        if i >= buf.shape[0]:
            return
        n = min(len(sig), buf.shape[0] - i)
        buf[i:i + n, 0] += sig[:n] * gain * np.sqrt(0.5 * (1 - pan))
        buf[i:i + n, 1] += sig[:n] * gain * np.sqrt(0.5 * (1 + pan))

    beat = 60 / BPM
    bar, swing = beat * 4, SWING * beat
    rng = np.random.default_rng(SEED)

    def on(layer, b):
        return any(a <= b < z for a, z in sections.get(layer, []))

    for b in range(int(np.ceil(total / bar)) + 2):
        t0, ci = b * bar, b % 4
        if on("keys", b):
            for k, n in enumerate(CHORDS[ci]):
                place(pitched("note_pling", n), t0 + k * 0.012, 0.16, -0.2 + 0.13 * k)
                place(pitched("note_pling", n), t0 + beat * 2.5 + k * 0.01, 0.08, 0.2 - 0.13 * k)
        if on("harp", b):
            for e, ni in enumerate([0, 2, 1, 3, 2, 1, 3, 2]):
                place(pitched("note_harp", ARP[ci][ni]), t0 + e * beat / 2 + (swing if e % 2 else 0),
                      0.09 * (1.0 if e % 2 == 0 else 0.7), 0.35 if e % 2 else -0.35)
        if on("bass", b):
            place(pitched("note_bass", ROOTS[ci]), t0, 0.5)
            place(pitched("note_bass", ROOTS[ci]), t0 + beat * 2.5 + swing, 0.32)
            place(pitched("note_bass", ROOTS[ci] + 7), t0 + beat * 3.5 + swing, 0.22)
        if on("drums", b):
            for bb in (0, 2):
                place(S["note_bd"], t0 + bb * beat, 0.55)
            if b % 2:
                place(S["note_bd"], t0 + 2.5 * beat + swing, 0.35)
            for bb in (1, 3):
                place(S["note_snare"], t0 + bb * beat, 0.22)
            for e in range(8):
                place(S["note_hat"], t0 + e * beat / 2 + (swing if e % 2 else 0), 0.09 if e % 2 else 0.14, 0.3)
        if on("bell", b):
            for st, n in MELODY[b % 8]:
                place(pitched("note_bell", n), t0 + st * beat / 2 + (swing if st % 2 else 0), 0.17, 0.25)
                place(pitched("note_bell", n), t0 + st * beat / 2 + 3 * beat / 4, 0.05, -0.4)
        if on("end", b):
            for k, n in enumerate(CHORDS[0] + [69]):
                place(pitched("note_pling", n), t0 + k * 0.05, 0.16, -0.3 + 0.15 * k)
            place(pitched("note_bass", ROOTS[0]), t0, 0.45)
            place(pitched("note_bell", 81), t0 + 0.3, 0.14, 0.25)

    a = np.exp(-2 * np.pi * LOWPASS_HZ / SR)
    y = np.stack([lfilter([1 - a], [1, -a], buf[:, ch]) for ch in range(2)], axis=1).astype(np.float32)
    tt = np.arange(int(REVERB_S * SR)) / SR
    wet = np.zeros_like(y)
    for ch in range(2):
        ir = lfilter([0.3], [1, -0.7], rng.standard_normal(len(tt)) * np.exp(-tt * 4.2))
        ir /= np.sqrt((ir ** 2).sum())
        wet[:, ch] = fftconvolve(y[:, ch], ir)[: y.shape[0]]
    return (y + REVERB_WET * wet)[: int(total * SR)].astype(np.float32)


if __name__ == "__main__":
    snd = sys.argv[1]
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
    nb = int(secs / (240 / BPM)) + 1
    m = render(secs, {k: [(0, nb)] for k in ("keys", "harp", "bass", "drums", "bell")}, snd)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
    os.makedirs(out, exist_ok=True)
    import wave
    with wave.open(os.path.join(out, "music_demo.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(np.tanh(m * 2.2) / 2.2 * 1.5, -1, 1) * 32767).astype("<i2").tobytes())
    print(os.path.join(out, "music_demo.wav"))
