"""All the sound, synthesized from the simulation (no samples, no licences): Minecraft-flavoured ASMR.
- wax cracks: a crisp snap, a burst of crackle grains and a few short glassy partials (like a soft glass-block break)
- pre-crack creaks: sparse tiny crackles while the coat strains under a finger
- squish: a wet, sticky squelch (think honey / slime block) driven by how fast the filling flows, with sticky pops
- pop-offs: a soft flick as a loose piece springs free; landings: light wax-on-wood ticks scaled by impact speed
- a quiet felt-piano bed (an original slow progression) and a little room tone
Everything is panned by where it happens on the board.
Run:  python3 audio.py [--sim build/sim.npz] [--out build/out/audio.wav] [--music 1]"""
import os, sys, json, math, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import signal
import soundfile as sf
import settings as C

SR = 48000
rng = np.random.default_rng(11)


def env_exp(n, tau, attack=0.0015):
    t = np.arange(n) / SR
    return np.clip(t / max(attack, 1e-5), 0, 1) * np.exp(-t / tau)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, min(hi, SR / 2 - 200)], btype='band', fs=SR, output='sos')
    return signal.sosfilt(sos, x)


def lp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, btype='low', fs=SR, output='sos'), x)


def hp(x, fc, order=2):
    return signal.sosfilt(signal.butter(order, fc, btype='high', fs=SR, output='sos'), x)


def place(buf, x, t0, pan, gain=1.0):
    i0 = int(round(t0 * SR))
    if i0 >= buf.shape[0]:
        return
    n = min(len(x), buf.shape[0] - i0)
    if i0 < 0:
        return
    a = (pan + 1) * math.pi / 4
    buf[i0:i0 + n, 0] += x[:n] * math.cos(a) * gain
    buf[i0:i0 + n, 1] += x[:n] * math.sin(a) * gain


def pan_of(x):
    return float(np.clip(x / 0.09, -1, 1)) * 0.6


# ---------------- sound designs ----------------
def wax_crack(size, strength):
    """size ~ shard area in cm^2 (1-6), strength 0-1."""
    dur = 0.30 + 0.06 * size
    n = int(SR * dur)
    y = np.zeros(n)
    # snap transient
    m = int(0.004 * SR)
    snap = hp(rng.standard_normal(m), 1800) * np.exp(-np.arange(m) / (0.0009 * SR))
    y[:m] += snap * 1.1
    # crackle grains, dense at first then thinning out
    k = int(14 + 6 * size + 10 * strength)
    times = np.sort(np.concatenate([[0.0], rng.exponential(0.035 + 0.008 * size, k)]))
    for t in times:
        i = int(t * SR)
        if i >= n - 200:
            continue
        g = int(SR * (0.0006 + 0.0018 * rng.random()))
        grain = rng.standard_normal(g) * np.hanning(g)
        f0 = 1800 + 4200 * rng.random()
        grain = bp(np.pad(grain, (0, 300)), f0 * 0.7, f0 * 1.4)
        amp = (0.35 + 0.65 * rng.random()) * math.exp(-t / 0.09)
        y[i:i + len(grain)] += grain[:n - i] * amp * 1.6
    # short glassy/waxy partials
    t = np.arange(n) / SR
    base = 2600 / (0.75 + 0.12 * size)
    for j in range(5):
        f = base * (1 + j * (0.55 + 0.4 * rng.random())) * (0.9 + 0.2 * rng.random())
        tau = 0.012 + 0.03 * rng.random()
        y += np.sin(2 * np.pi * f * t + rng.random() * 6) * np.exp(-t / tau) * 0.18 / (1 + 0.4 * j)
    # a dull body knock (the wax shell giving way)
    fb = 260 + 160 * rng.random()
    y += np.sin(2 * np.pi * fb * t * (1 + 0.3 * np.exp(-t / 0.01))) * np.exp(-t / 0.025) * 0.35
    y *= np.clip(t / 0.0004, 0, 1)
    return y * (0.55 + 0.45 * strength)


def micro_crackle():
    g = int(SR * (0.0004 + 0.0012 * rng.random()))
    x = rng.standard_normal(g) * np.hanning(g)
    f0 = 2500 + 4500 * rng.random()
    return bp(np.pad(x, (0, 200)), f0 * 0.7, f0 * 1.4)


def flick():
    n = int(0.06 * SR)
    t = np.arange(n) / SR
    y = hp(rng.standard_normal(n), 2500) * np.exp(-t / 0.0025) * 0.6
    f = 1400 + 900 * rng.random()
    y += np.sin(2 * np.pi * f * t) * np.exp(-t / 0.012) * 0.25
    return y


def item_pop():
    """A soft, bubbly pop with a quick upward glide, pitched at random like a game pickup sound."""
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    k = 0.8 + 0.45 * rng.random()
    fq = (380 + 620 * (1 - np.exp(-t / 0.018))) * k
    y = np.sin(2 * np.pi * np.cumsum(fq) / SR) * np.exp(-t / 0.028)
    y += 0.25 * np.sin(4 * np.pi * np.cumsum(fq) / SR) * np.exp(-t / 0.015)
    return y * np.clip(t / 0.002, 0, 1) * 0.7


def land_tick(speed):
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    y = bp(rng.standard_normal(n), 1800, 7000) * np.exp(-t / 0.0035) * 0.8
    f1 = 520 + 260 * rng.random()
    y += np.sin(2 * np.pi * f1 * t) * np.exp(-t / 0.018) * 0.45
    f2 = 3200 + 2200 * rng.random()
    y += np.sin(2 * np.pi * f2 * t) * np.exp(-t / 0.010) * 0.15
    return y * float(np.clip(speed / 0.6, 0.15, 1.0))


def squish_track(flow, press, n_samples):
    """A continuous wet, sticky squelch: formant-filtered noise driven per frame, plus sticky pops."""
    fr = np.arange(len(flow)) / C.FPS
    ts = np.arange(n_samples) / SR
    drive = np.interp(ts, fr, flow)
    pr = np.interp(ts, fr, press)
    x = rng.standard_normal(n_samples)
    # slow random formant wander, pushed up when the press is fast
    wob = signal.sosfilt(signal.butter(1, 3.0, fs=SR, output='sos'), rng.standard_normal(n_samples))
    wob = wob / (np.abs(wob).max() + 1e-9)
    fc = 420 + 260 * wob + 500 * np.clip(pr, 0, 1)
    y = np.zeros(n_samples)
    blk = 1024
    zi = None
    for i0 in range(0, n_samples, blk):
        f = float(np.clip(fc[i0], 150, 2200))
        sos = signal.butter(2, [f * 0.55, f * 1.6], btype='band', fs=SR, output='sos')
        if zi is None:
            zi = np.zeros((sos.shape[0], 2))
        seg, zi = signal.sosfilt(sos, x[i0:i0 + blk], zi=zi)
        y[i0:i0 + blk] = seg
    y = y * drive
    y = lp(y, 3000)
    # sticky pops ("honey" smacks)
    rate = np.interp(fr, fr, flow)
    for f in range(len(flow)):
        lam = rate[f] * 10.0
        for _ in range(rng.poisson(lam)):
            t0 = (f + rng.random()) / C.FPS
            n = int(0.03 * SR)
            tt = np.arange(n) / SR
            fq = 900 * np.exp(-tt / 0.008) + 250
            ph = 2 * np.pi * np.cumsum(fq) / SR
            pop = np.sin(ph) * np.exp(-tt / 0.009) * (0.3 + 0.4 * rng.random())
            i = int(t0 * SR)
            if i + n < n_samples:
                y[i:i + n] += pop * 0.5
    return y


def brickwall(x, ceil=0.88, look=0.002, rel=0.06):
    """Look-ahead peak limiter: gain = min over the look-ahead window of ceil/|x|, released smoothly."""
    from scipy.ndimage import minimum_filter1d
    a = np.abs(x).max(1)
    g = np.minimum(1.0, ceil / np.maximum(a, 1e-9))
    L = max(1, int(look * SR))
    g = minimum_filter1d(g, size=2 * L + 1)
    coef = math.exp(-1.0 / (rel * SR))
    out = np.empty_like(g)
    cur = 1.0
    for i in range(len(g)):
        cur = g[i] if g[i] < cur else coef * cur + (1 - coef) * g[i]
        out[i] = cur
    y = x * out[:, None]
    return np.clip(y, -ceil, ceil)


# ---------------- music ----------------
def piano_note(midi, dur, vel=0.6):
    f0 = 440.0 * 2 ** ((midi - 69) / 12)
    n = int(SR * (dur + 2.5))
    t = np.arange(n) / SR
    y = np.zeros(n)
    Bc = 0.00025
    for k in range(1, 10):
        fk = f0 * k * math.sqrt(1 + Bc * k * k)
        if fk > SR / 2 - 1000:
            break
        a = vel / (k ** 1.35)
        tau = (2.8 / (1 + 0.004 * f0)) / (k ** 0.7)
        y += a * np.sin(2 * np.pi * fk * t + rng.random()) * np.exp(-t / tau)
    att = np.clip(t / 0.006, 0, 1)
    rel = np.clip(1 - (t - dur) / 0.6, 0, 1)
    y *= att * rel
    ham = lp(rng.standard_normal(int(0.02 * SR)), 1800) * np.exp(-np.arange(int(0.02 * SR)) / (0.003 * SR)) * 0.08 * vel
    y[:len(ham)] += ham
    return lp(y, 2600)


def music(total):
    """An original slow felt-piano progression: Fmaj7 - Em7 - Dm7 - G6 - Cmaj7 - Fmaj7(9)."""
    bpm = 62.0
    beat = 60.0 / bpm
    bars = [((53, 60, 64, 69), (76, None, 72, None)), ((52, 59, 62, 67), (74, None, 71, 67)),
            ((50, 57, 60, 65), (72, None, 69, None)), ((55, 59, 64, 67), (71, 74, None, 76)),
            ((48, 55, 64, 67), (76, None, 79, None))]
    n = int(total * SR)
    out = np.zeros((n, 2))
    t = 0.05
    for b, (chord, mel) in enumerate(bars):
        last = b == len(bars) - 1
        for i, m in enumerate(chord):
            st = t + i * beat * 0.5
            y = piano_note(m, beat * (5.5 if last else 3.2), 0.32)
            place(out, y, st, -0.25 + 0.15 * i, 1.0)
        for i, m in enumerate(mel):
            if m is None:
                continue
            y = piano_note(m, beat * 1.6, 0.42)
            place(out, y, t + i * beat, 0.2, 1.0)
        t += 4 * beat
        if t > total:
            break
    try:
        from pedalboard import Pedalboard, Reverb
        board = Pedalboard([Reverb(room_size=0.85, damping=0.6, wet_level=0.45, dry_level=0.6, width=1.0)])
        out = board(out.T.astype(np.float32), SR).T
    except Exception as ex:
        print('no reverb', ex)
    return out[:n]


def build(simpath=C.SIM, outpath=None, with_music=True):
    d = np.load(simpath, allow_pickle=True)
    ev = json.loads(str(d['events']))
    nf = d['x'].shape[0]
    total = nf / C.FPS
    n = int(total * SR)
    sfx = np.zeros((n, 2))
    # cracks
    for e in ev:
        if e[0] == 'crack':
            f, s, c, area, eps = e[1], e[2], e[3], e[4], e[5]
            size = float(np.clip(area * 1e4, 0.8, 6.0))
            y = wax_crack(size, float(np.clip(eps / 0.06, 0.2, 1.0)))
            place(sfx, y, f / C.FPS + rng.random() * 0.01, pan_of(c[0]), 0.55)
        elif e[0] == 'release':
            f, s, p = e[1], e[2], e[3]
            if p[2] > C.BH - 0.004:
                place(sfx, item_pop(), f / C.FPS + rng.random() * 0.02, pan_of(p[0]), 0.13)
            else:
                place(sfx, flick(), f / C.FPS + rng.random() * 0.02, pan_of(p[0]), 0.16)
        elif e[0] == 'land':
            f, s, p, sp = e[1], e[2], e[3], e[4]
            place(sfx, land_tick(sp), f / C.FPS - 0.01, pan_of(p[0]), 0.34)
    # creaks
    creak = d['creak']
    for f in range(nf):
        k = rng.poisson(min(6.0, creak[f] * 9.0))
        for _ in range(k):
            place(sfx, micro_crackle(), (f + rng.random()) / C.FPS, rng.uniform(-0.4, 0.4), 0.18 + 0.12 * rng.random())
    # squish from plastic flow and press speed
    flow = np.asarray(d['flow'], float)
    flow = np.maximum(flow, 0)
    flow = signal.savgol_filter(flow, 7, 2) if len(flow) > 9 else flow
    flow = np.maximum(flow, 0)
    fl = flow / (np.percentile(flow[flow > 0], 95) + 1e-9) if (flow > 0).any() else flow
    fl = np.clip(fl, 0, 1.4) ** 0.8
    con = np.asarray(d['contact'], float).sum(1)
    touch = np.clip(con / 0.5, 0, 1)
    fl = fl * touch
    dcon = np.gradient(con)
    press = np.clip(dcon / (np.percentile(np.abs(dcon), 98) + 1e-9), 0, 1)
    sq = squish_track(fl, press, n)
    # sticky suction as fingers lift off
    lift = np.clip(-dcon / (np.percentile(np.abs(dcon), 98) + 1e-9), 0, 1.5)
    for f in range(1, nf):
        if lift[f] > 0.25 and rng.random() < lift[f] * 0.8:
            m_ = int(0.07 * SR)
            tt = np.arange(m_) / SR
            fq = 700 * np.exp(-tt / 0.02) + 220
            y = bp(rng.standard_normal(m_), 250, 1400) * np.exp(-tt / 0.02) * 0.5
            y += np.sin(2 * np.pi * np.cumsum(fq) / SR) * np.exp(-tt / 0.015) * 0.35
            place(sfx, y, (f + rng.random()) / C.FPS, rng.uniform(-0.3, 0.3), 0.22 * min(1.0, lift[f]))
    sfx[:, 0] += sq * 0.30
    sfx[:, 1] += sq * 0.30
    # gentle room for the effects
    try:
        from pedalboard import Pedalboard, Reverb, HighShelfFilter
        board = Pedalboard([Reverb(room_size=0.18, damping=0.5, wet_level=0.10, dry_level=0.95, width=0.8)])
        sfx = board(sfx.T.astype(np.float32), SR).T.astype(np.float64)[:n]
    except Exception as ex:
        print('no room', ex)
    room = lp(rng.standard_normal((n, 2)), 600) * 0.004
    mix = sfx + room
    if with_music:
        mus = music(total)
        mix[:len(mus)] += mus * 0.16
    fade = int(0.6 * SR)
    mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5
    mix[:int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))[:, None]
    # master: tame the crack transients, then bring it up to a Shorts-friendly loudness
    try:
        from pedalboard import Pedalboard, Compressor, Limiter, Gain
        import pyloudnorm as pyln
        meter = pyln.Meter(SR)
        mix = mix / (np.abs(mix).max() + 1e-9) * 0.5
        chain = Pedalboard([Compressor(threshold_db=-22, ratio=3.0, attack_ms=1.5, release_ms=90), Gain(gain_db=8),
                            Limiter(threshold_db=-2.0, release_ms=60)])
        mix = chain(mix.T.astype(np.float32), SR).T.astype(np.float64)
        for _ in range(3):
            lufs = meter.integrated_loudness(mix)
            mix = brickwall(mix * 10 ** ((-16.0 - lufs) / 20), 0.88)
        print('loudness', round(meter.integrated_loudness(mix), 1), 'LUFS, peak', round(float(np.abs(mix).max()), 3))
    except Exception as ex:
        print('no mastering', ex)
        mix *= 0.89 / (np.abs(mix).max() + 1e-9)
    outpath = outpath or os.path.join(C.OUT, 'audio.wav')
    os.makedirs(os.path.dirname(outpath), exist_ok=True)
    sf.write(outpath, mix.astype(np.float32), SR)
    print('wrote', outpath, round(total, 2), 's; cracks', sum(e[0] == 'crack' for e in ev),
          'lands', sum(e[0] == 'land' for e in ev))
    return outpath


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sim', default=C.SIM)
    ap.add_argument('--out', default=None)
    ap.add_argument('--music', type=int, default=1)
    a = ap.parse_args()
    build(a.sim, a.out, bool(a.music))
