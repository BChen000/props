"""Soundtrack v2, built around GJ's own crackle clips (Dec 2026) plus new synthesized sounds in the same style.
GJ's clips are not in the repo (they're his). Put them in a folder and set BUTTER_SOUNDS (default build/sounds):
  short cracks:   *butter_s_*.wav / .mp3   (~1.5 s: a crunchy burst, then a sparse click tail)
  long textures:  *more_but_*.wav / .mp3   (~3 s: continuous crackle-and-squish)
- every crack event: one of GJ's short clips (pitched +-8%, trimmed, faded) or, every other time, a synthesized
  crack in the same style: clustered broadband clicks centred around 7 kHz, no tonal ring
- while pads press: GJ's long clips crossfaded as a bed, plus synthesized crackle whose rate follows the strain
- peel-offs and landings: short click clusters cut from the clips' tails
- a very quiet felt-piano bed under it all (audio.music)
Run:  python3 audio_samples.py   -> build/out/audio.wav"""
import os, sys, glob, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import signal
import soundfile as sf
import settings as C
import audio as A

SR = A.SR
rng = np.random.default_rng(23)
SND = os.environ.get('BUTTER_SOUNDS', os.path.join(C.BUILD, 'sounds'))


def declick_floor(x, k=2.5):
    """Spectral gate: drop each frequency's steady floor (its 30th-percentile level x k) so only crackles remain."""
    f, t, Z = signal.stft(x, SR, nperseg=1024, noverlap=768)
    M = np.abs(Z)
    floor = np.percentile(M, 30, axis=1, keepdims=True) * k
    G = np.clip((M - floor) / np.maximum(M, 1e-12), 0, 1) ** 1.5
    _, y = signal.istft(Z * G, SR, nperseg=1024, noverlap=768)
    return y[:len(x)]


def load(pattern, gate=False):
    out = []
    for f in sorted(glob.glob(os.path.join(SND, pattern))):
        x, sr = sf.read(f, always_2d=True)
        x = x.mean(1)
        if sr != SR:
            x = signal.resample_poly(x, SR, sr)
        x = A.hp(x, 900)
        if gate:
            x = declick_floor(x)
        e = np.abs(x)
        on = int(np.argmax(e > e.max() * 0.06))
        x = x[max(0, on - int(0.004 * SR)):]
        out.append(x / (np.abs(x).max() + 1e-9))
    return out


def fade(x, fi=0.003, fo=0.08):
    x = x.copy()
    a, b = int(fi * SR), int(fo * SR)
    x[:a] *= np.linspace(0, 1, a)
    x[-b:] *= np.linspace(1, 0, b)
    return x


def pitch(x, k):
    return signal.resample(x, int(len(x) / k))


def synth_crack(size):
    """Clustered broadband clicks: a dense 0.15-0.35 s burst, then a sparse tail, no tonal partials."""
    n = int(SR * (0.9 + 0.1 * size / 6))
    y = np.zeros(n)
    burst = 0.15 + 0.2 * rng.random()
    for kind, cnt, span in (('burst', int(60 + 25 * size), burst), ('tail', int(14 + 4 * size), 0.85)):
        ts = rng.random(cnt) * span if kind == 'burst' else burst + rng.exponential(0.2, cnt)
        for t in ts:
            i = int(t * SR)
            if i >= n - 400:
                continue
            g = int(SR * (0.0002 + 0.0012 * rng.random()))
            cl = rng.standard_normal(g) * np.hanning(g)
            f0 = 2500 + 9000 * rng.random()
            cl = A.bp(np.pad(cl, (0, 240)), f0 * 0.6, f0 * 1.5)
            amp = (0.3 + 0.7 * rng.random()) * (1.0 if kind == 'burst' else 0.45 * math.exp(-(t - burst) / 0.35))
            y[i:i + len(cl)] += cl * amp
    return fade(y / (np.abs(y).max() + 1e-9))


def tail_ticks(clips):
    """Short click clusters from the quiet tails of GJ's crack clips (landing / peel ticks)."""
    out = []
    for x in clips:
        e = np.abs(x)
        for i in np.where(e[int(0.5 * SR):] > 0.25)[0][::40] + int(0.5 * SR):
            seg = x[max(0, i - int(0.003 * SR)): i + int(0.05 * SR)]
            if len(seg) > 200:
                out.append(fade(seg / (np.abs(seg).max() + 1e-9), 0.001, 0.02))
    return out


def build(simpath=C.SIM, outpath=None):
    shorts, longs = load('*butter_s_*', gate=True), load('*more_but_*', gate=True)
    if not shorts or not longs:
        raise SystemExit(f'put GJ\'s clips in {SND} (or set BUTTER_SOUNDS)')
    ticks = tail_ticks(shorts) or [synth_crack(1)[:2400]]
    d = np.load(simpath, allow_pickle=True)
    ev = json.loads(str(d['events']))
    nf = d['x'].shape[0]
    total = nf / C.FPS
    n = int(total * SR)
    sfx = np.zeros((n, 2))
    k = 0
    for e in ev:
        if e[0] == 'crack':
            f, s, c, area = e[1], e[2], e[3], e[4]
            size = float(np.clip(area * 1e4, 1, 6))
            if k % 2 == 0:
                y = shorts[(k // 2) % len(shorts)]
                y = fade(pitch(y, 0.92 + 0.16 * rng.random())[:int(1.1 * SR)])
            else:
                y = synth_crack(size)
            k += 1
            A.place(sfx, y, f / C.FPS - 0.01, A.pan_of(c[0]), 0.55 + 0.08 * size / 6)
        elif e[0] in ('release', 'land'):
            f, p = e[1], e[3]
            y = ticks[int(rng.integers(len(ticks)))]
            A.place(sfx, pitch(y, 0.9 + 0.2 * rng.random()), f / C.FPS, A.pan_of(p[0]), 0.16 if e[0] == 'release' else 0.22)
    # pressing bed: GJ's long textures, gain from how hard the pads push and how much the filling flows
    con = np.asarray(d['contact'], float).sum(1)
    flow = np.maximum(np.asarray(d['flow'], float), 0)
    act = np.clip(con / (np.percentile(con[con > 0], 90) + 1e-9), 0, 1) if (con > 0).any() else con
    act = 0.7 * act + 0.3 * np.clip(flow / (np.percentile(flow, 95) + 1e-9), 0, 1) * (con > 0)
    try:
        import importlib
        CHm = importlib.import_module(C.CHOREO)
        for G in getattr(CHm, 'GRIPS', []):
            for f in range(nf):
                on, dsp = CHm.grip_disp(G, f / C.FPS)
                on2, dsp2 = CHm.grip_disp(G, (f + 1) / C.FPS)
                if on:
                    sp = np.linalg.norm(dsp2 - dsp) * C.FPS
                    act[f] = max(act[f], min(1.0, 0.35 + sp / 0.01))
    except Exception as ex:
        print('no grips', ex)
    act = signal.savgol_filter(act, 15, 2).clip(0, 1)
    act = np.where(act > 0.12, act, 0.0)
    bed = np.zeros(n)
    pos, j = 0, 0
    xf = int(0.25 * SR)
    while pos < n:
        y = longs[j % len(longs)]
        y = pitch(y, 0.94 + 0.12 * rng.random())
        y = y * np.concatenate([np.linspace(0, 1, xf), np.ones(len(y) - 2 * xf), np.linspace(1, 0, xf)])
        m = min(len(y), n - pos)
        bed[pos:pos + m] += y[:m]
        pos += len(y) - xf
        j += 1
    ga = np.interp(np.arange(n) / SR, np.arange(len(act)) / C.FPS, act)
    bed *= ga * 0.12
    # synthesized crackle in the same style, its rate following the coat's strain
    creak = np.asarray(d['creak'], float)
    for f in range(nf):
        lam = min(30.0, (creak[f] * 25 + act[f] * 6)) * 0.35
        for _ in range(rng.poisson(lam / C.FPS * 4)):
            g = int(SR * (0.0002 + 0.001 * rng.random()))
            cl = rng.standard_normal(g) * np.hanning(g)
            f0 = 2500 + 8000 * rng.random()
            cl = A.bp(np.pad(cl, (0, 200)), f0 * 0.6, f0 * 1.5)
            A.place(sfx, cl, (f + rng.random()) / C.FPS, rng.uniform(-0.5, 0.5), 0.10 + 0.15 * rng.random())
    sfx[:, 0] += bed * 0.95
    sfx[:, 1] += bed * 0.95
    mix = sfx
    mus = A.music(total)
    mix[:len(mus)] += mus * 0.07
    fo = int(0.6 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    import pyloudnorm as pyln
    meter = pyln.Meter(SR)
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.5
    for _ in range(3):
        mix = A.brickwall(mix * 10 ** ((-16.0 - meter.integrated_loudness(mix)) / 20), 0.88)
    outpath = outpath or os.path.join(C.OUT, 'audio.wav')
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    sf.write(outpath, mix.astype(np.float32), SR)
    print('wrote', outpath, 'LUFS', round(meter.integrated_loudness(mix), 1), 'cracks', k, f'({(k + 1) // 2} from GJ\'s clips)')


if __name__ == '__main__':
    build()
