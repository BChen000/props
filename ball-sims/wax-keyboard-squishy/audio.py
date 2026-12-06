"""Soundtrack from GJ's own crackle clips (shipped in ../butter-squishy/assets/sounds):
a short crack clip on each plate that cracks (pitched by key: dark keys a bit lower), a slice of a long crackle
texture under every press, clicks from the clip tails as plates settle, and the butter Short's quiet felt piano.
Run:  python3 audio.py   -> build/out/audio.wav"""
import os, sys, glob, importlib.util
import numpy as np
from scipy import signal
import soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as C
import keys as K
import choreo

BUT = os.path.join(C.HERE, '..', 'butter-squishy')
C.SIM = getattr(C, 'SIM', None)  # the butter module reads it as a default argument
spec = importlib.util.spec_from_file_location('butter_audio', os.path.join(BUT, 'audio.py'))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
SR = A.SR
SND = os.environ.get('KB_SOUNDS', os.path.join(BUT, 'assets', 'sounds'))
rng = np.random.default_rng(5)


def load(pattern):
    out = []
    for f in sorted(glob.glob(os.path.join(SND, pattern + '.mp3')) + glob.glob(os.path.join(SND, pattern + '.wav'))):
        x, sr = sf.read(f, always_2d=True)
        x = x.mean(1)
        if sr != SR:
            x = signal.resample_poly(x, SR, sr)
        x = A.hp(x, 60)
        e = np.abs(x)
        on = int(np.argmax(e > e.max() * 0.06))
        out.append(x[max(0, on - int(0.004 * SR)):] * 4.0)
    return out


def fade(x, fi=0.003, fo=0.06):
    x = x.copy()
    a, b = int(fi * SR), int(fo * SR)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b)
    return x


def build():
    shorts, longs = load('*butter_s_*'), load('*more_but_*')
    keys, W, Dp = K.build_keys()
    R = np.array([[np.cos(np.radians(C.KB_ROT)), -np.sin(np.radians(C.KB_ROT))],
                  [np.sin(np.radians(C.KB_ROT)), np.cos(np.radians(C.KB_ROT))]])
    n = int(C.DURATION * SR)
    mix = np.zeros((n, 2))
    m = 0
    for k, t0, off, st in choreo.presses():
        key = keys[k]
        key.press = dict(c=np.asarray(off, float), k=st)
        pan = float(np.clip((R @ np.array([key.cx, key.cy]))[0] / 0.12, -1, 1)) * 0.5
        L_ = longs[m % len(longs)]
        a0 = int(rng.random() * (len(L_) - int(0.8 * SR)))
        A.place(mix, fade(L_[a0:a0 + int(0.65 * SR)], 0.04, 0.2), t0 + 0.04, pan, 0.22)
        ct = sorted(key.crack_times())
        for j, (tc, i, area) in enumerate(ct):
            y = shorts[(m + j) % len(shorts)][:int((0.45 if j else 0.9) * SR)]
            p = (0.88 if key.kind == 'D' else 1.0) * rng.uniform(0.94, 1.06)
            y = fade(signal.resample(y, int(len(y) / p)))
            A.place(mix, y, t0 + tc - 0.005, pan, (0.55 if j == 0 else 0.22) * (1.25 if k == choreo.FINAL else 1.0))
        m += 1
    mus = A.music(C.DURATION)
    mix[:len(mus)] += mus * 0.07
    fo = int(0.6 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    import pyloudnorm as pyln
    from pedalboard import Pedalboard, HighShelfFilter, LowpassFilter
    mix = Pedalboard([HighShelfFilter(cutoff_frequency_hz=8000, gain_db=-5.0), LowpassFilter(cutoff_frequency_hz=14000)])(
        mix.T.astype(np.float32), SR).T.astype(np.float64)
    meter = pyln.Meter(SR)
    mix *= 10 ** ((C.AUDIO_LUFS - meter.integrated_loudness(mix)) / 20)
    pk = np.abs(mix).max()
    if pk > C.AUDIO_PEAK:
        mix *= C.AUDIO_PEAK / pk
    os.makedirs(C.OUT, exist_ok=True)
    out = os.path.join(C.OUT, 'audio.wav')
    sf.write(out, mix.astype(np.float32), SR)
    print('wrote', out, 'LUFS', round(meter.integrated_loudness(mix), 1))


if __name__ == '__main__':
    build()
