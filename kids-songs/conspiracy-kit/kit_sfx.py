"""Sound for the 3D conspiracy episodes: minor-key presets for ../storytime-music in the channel's organ pattern, and
synthesized effects (no samples): wind, a fabric rip, a deep bell, rumbles, a blast, a fireball roar, a fiddle-and-drum
dance tune, a heartbeat, a clock, a church bell, an electric hum and zap, a page flip, Geiger clicks, a seismograph pen,
crowds and a digital glitch.

  import kit_sfx
  kit_sfx.mix_episode(EP, 'c-minor', -4.0, EVENTS)        # writes build/mix.wav (and build/timeline.json)
  python3 kit_sfx.py wind 4                               # audition one effect -> out/sfx_wind.wav
"""
import json
import os
import sys
import numpy as np
import kitpaths  # noqa: F401
import music

SR = music.SR
NOTE = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8,
        'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}


def chord(name, last=False):
    """'Am' or 'E' -> (bass, inner, four melody notes) in the channel's root-3rd-5th-3rd pattern."""
    minor = name.endswith('m')
    pc = NOTE[name[:-1] if minor else name]
    root = 57 + (pc - 9) % 12
    bass = 31 + (pc - 7) % 12
    third = root + (3 if minor else 4)
    mel = [root, third, root, None] if last else [root, third, root + 7, third]
    return (bass, bass + 12, mel)


def preset(prog):
    """Eight chord names (3 s each) -> a storytime-music preset; chords 4 and 8 end their phrase."""
    return dict(chord=3.0, step=0.75, prog=[chord(c, last=(i % 4 == 3)) for i, c in enumerate(prog)])


PRESETS = {
    'c-minor': preset(['Cm', 'Ab', 'Fm', 'G', 'Cm', 'Ab', 'Fm', 'G']),
    'b-minor': preset(['Bm', 'G', 'Em', 'F#', 'Bm', 'G', 'A', 'F#']),
    'f-minor': preset(['Fm', 'Db', 'Bbm', 'C', 'Fm', 'Db', 'Eb', 'C']),
    'a-minor': preset(['Am', 'F', 'Dm', 'E', 'Am', 'F', 'G', 'E']),
    'fs-minor': preset(['F#m', 'D', 'Bm', 'C#', 'F#m', 'D', 'E', 'C#']),
    'bb-minor': preset(['Bbm', 'Gb', 'Ebm', 'F', 'Bbm', 'Gb', 'Ab', 'F']),
    'cs-minor': preset(['C#m', 'A', 'F#m', 'G#', 'C#m', 'A', 'B', 'G#']),
    'd-minor': preset(['Dm', 'Bb', 'Gm', 'A', 'Dm', 'Bb', 'C', 'A']),
    'e-minor': preset(['Em', 'C', 'Am', 'B', 'Em', 'C', 'D', 'B']),
    'g-minor': preset(['Gm', 'Eb', 'Cm', 'D', 'Gm', 'Eb', 'F', 'D']),
}
music.PRESETS.update(PRESETS)


# ------------------------------------------------------------------ helpers
def _t(n):
    return np.arange(n) / SR


def _env(n, a, r):
    t = _t(n)
    return np.minimum(1, t / max(a, 1e-4)) * np.clip((t[-1] - t) / max(r, 1e-4), 0, 1)


def _norm(x, peak=0.9):
    return x / max(np.abs(x).max(), 1e-6) * peak


def _sweep_bp(x, f0, f1, k=24):
    n = len(x); out = np.zeros(n)
    for i in range(k):
        s0, s1 = i * n // k, (i + 1) * n // k
        fc = f0 + (f1 - f0) * i / k
        out[s0:s1] = music.bp(x[s0:s1], fc * 0.6, fc * 1.5)
    return out


# ------------------------------------------------------------------ effects
def wind(dur=4.0, seed=31, gust=0.35):
    """Mountain wind: low roar plus a whistling band that rises and falls in gusts."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    g = 0.6 + gust * np.sin(2 * np.pi * 0.23 * t + 1) + 0.2 * np.sin(2 * np.pi * 0.61 * t)
    roar = music.lp(r.standard_normal(n), 400) * 1.2
    whis = np.zeros(n)
    k = 20
    for i in range(k):
        s0, s1 = i * n // k, (i + 1) * n // k
        fc = 700 + 500 * g[(s0 + s1) // 2]
        whis[s0:s1] = music.bp(r.standard_normal(s1 - s0), fc * 0.92, fc * 1.08)
    x = (roar + 0.9 * whis) * g * _env(n, 0.6, 0.8)
    return _norm(x, 0.75)


def rip(seed=32, dur=0.9):
    """Fabric tearing: dense crackle bursts, band-passed, with a rising edge."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = np.zeros(n)
    k = 0
    while k < n:
        ln = int(r.uniform(0.002, 0.01) * SR)
        x[k:k + ln] += r.standard_normal(min(ln, n - k)) * r.uniform(0.3, 1.0)
        k += ln + int(r.uniform(0.0, 0.006) * SR)
    x = music.bp(x, 900, 6000) + 0.3 * music.bp(r.standard_normal(n), 300, 1200)
    return _norm(x * np.minimum(1, t / 0.04) * np.clip((dur - t) / 0.12, 0, 1), 0.85)


def dong(dur=7.0, f0=55.0):
    """A huge bell: inharmonic partials (hum, prime, tierce, quint, nominal) with long decays and a slow beat."""
    n = int(dur * SR); t = _t(n)
    parts = ((0.5, 1.0, 5.5), (1.0, 0.8, 4.0), (1.19, 0.5, 3.0), (1.5, 0.35, 2.4), (2.0, 0.45, 2.0), (2.74, 0.2, 1.2), (3.76, 0.12, 0.8))
    x = sum(a * np.sin(2 * np.pi * f0 * 2 * m * t + m) * np.exp(-t / d) * (1 + 0.15 * np.sin(2 * np.pi * 0.9 * m * t))
            for m, a, d in parts)
    strike = music.lp(np.random.default_rng(33).standard_normal(n), 2500) * np.exp(-t / 0.015) * 0.6
    return _norm((x + strike) * np.minimum(1, t / 0.004), 0.95)


def rumble(dur=3.0, seed=34, f=45.0):
    """A low quake rumble with rattles."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = music.lp(r.standard_normal(n), 120) * 3 + 0.5 * np.sin(2 * np.pi * f * t) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * t))
    rat = music.bp(r.standard_normal(n), 1500, 5000) * (r.random(n) < 0.02) * 0.6
    return _norm((x + rat) * _env(n, 0.15, 1.0), 0.85)


def blast(dur=5.0, seed=35):
    """A huge explosion: a sharp crack, a low boom and a long rolling tail."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    crack = music.hp(r.standard_normal(n), 800) * np.exp(-t / 0.03)
    f = 30 + 70 * np.exp(-t / 0.3)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.2)
    tail = music.lp(r.standard_normal(n), 250) * 2.5 * np.exp(-t / 1.6) * (0.7 + 0.3 * np.sin(2 * np.pi * 1.7 * t))
    return _norm(crack * 0.6 + boom + tail, 0.95)


def roar(dur=2.6, seed=36):
    """A fireball tearing across the sky: noise sweeping up then down, swelling and fading."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = _sweep_bp(r.standard_normal(n), 300, 1600) + 0.8 * music.lp(r.standard_normal(n), 200)
    sw = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return _norm(x * sw, 0.85)


def tune(dur=8.0, bpm=150, seed=37, drum=True):
    """A jaunty folk dance in D dorian on a buzzy fiddle, with a frame drum on the beat."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); x = np.zeros(n)
    beat = 60.0 / bpm
    mel = [62, 64, 65, 67, 69, 67, 65, 64, 62, 69, 67, 65, 64, 62, 64, 57,
           62, 64, 65, 67, 69, 71, 72, 69, 67, 65, 64, 65, 67, 64, 62, 62]
    k, tt = 0, 0.0
    while tt < dur:
        m = mel[k % len(mel)]
        ln = beat * (0.5 if k % 4 != 3 else 1.0)
        s0, ns = int(tt * SR), int(ln * SR)
        if s0 >= n:
            break
        ns = min(ns, n - s0)
        tn = np.arange(ns) / SR
        f = 440 * 2 ** ((m - 69) / 12) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * tn))
        ph = 2 * np.pi * np.cumsum(f) / SR
        saw = sum(np.sin(ph * h) / h for h in range(1, 12))
        e = np.minimum(1, tn / 0.03) * np.clip((ln - tn) / 0.05, 0, 1) * (0.8 + 0.2 * np.sin(2 * np.pi * 3 * tn))
        x[s0:s0 + ns] += saw * e * 0.5
        tt += ln; k += 1
    x = music.bp(x, 250, 5000)
    if drum:
        for b in np.arange(0, dur, beat):
            s0 = int(b * SR); ln = min(int(0.25 * SR), n - s0)
            if ln <= 0:
                break
            tn = np.arange(ln) / SR
            hit = np.sin(2 * np.pi * (90 + 60 * np.exp(-tn / 0.02)) * tn) * np.exp(-tn / 0.08)
            hit += music.bp(r.standard_normal(ln), 400, 3000) * np.exp(-tn / 0.02) * 0.4
            x[s0:s0 + ln] += hit * (1.0 if int(round(b / beat)) % 2 == 0 else 0.6)
    return _norm(x * _env(n, 0.05, 0.4), 0.8)


def heartbeat(dur=4.0, bpm=62):
    n = int(dur * SR); x = np.zeros(n)
    for b in np.arange(0.1, dur, 60.0 / bpm):
        for off, a in ((0.0, 1.0), (0.22, 0.7)):
            s0 = int((b + off) * SR); ln = min(int(0.18 * SR), n - s0)
            if ln <= 0:
                continue
            tn = np.arange(ln) / SR
            x[s0:s0 + ln] += a * np.sin(2 * np.pi * (48 + 30 * np.exp(-tn / 0.03)) * tn) * np.exp(-tn / 0.05)
    return _norm(x, 0.9)


def tick(dur=3.0, rate=1.0):
    n = int(dur * SR); x = np.zeros(n)
    for i, b in enumerate(np.arange(0.05, dur, rate)):
        s0 = int(b * SR); ln = min(int(0.04 * SR), n - s0)
        tn = np.arange(ln) / SR
        x[s0:s0 + ln] += np.sin(2 * np.pi * (3200 if i % 2 else 2600) * tn) * np.exp(-tn / 0.004)
    return _norm(x, 0.7)


def bell(dur=4.5, f0=330.0):
    """A church bell, smaller and brighter than dong()."""
    n = int(dur * SR); t = _t(n)
    parts = ((0.5, 0.6, 3.0), (1.0, 1.0, 2.2), (1.2, 0.5, 1.6), (1.5, 0.4, 1.2), (2.0, 0.5, 1.0), (2.6, 0.2, 0.6))
    x = sum(a * np.sin(2 * np.pi * f0 * m * t) * np.exp(-t / d) for m, a, d in parts)
    return _norm(x * np.minimum(1, t / 0.003), 0.85)


def hum(dur=4.0, f=58.0, seed=38):
    """An electric hum that swells: mains buzz, a rising whine and crackle."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    sw = np.minimum(1, t / (dur * 0.7)) ** 1.5
    buzz = sum(np.sin(2 * np.pi * f * h * t) / h for h in range(1, 9)) * (0.6 + 0.4 * sw)
    whine = np.sin(2 * np.pi * np.cumsum(400 + 1800 * sw) / SR) * 0.25 * sw
    crack = music.bp(r.standard_normal(n), 2000, 8000) * (r.random(n) < 0.004 + 0.02 * sw) * 0.8
    return _norm((buzz * 0.4 + whine + crack) * _env(n, 0.2, 0.2), 0.85)


def zap(seed=39):
    r = np.random.default_rng(seed)
    n = int(0.7 * SR); t = _t(n)
    f = 1800 * np.exp(-t / 0.12) + 60
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t / 0.25) * 0.5 + music.bp(r.standard_normal(n), 1000, 9000) * np.exp(-t / 0.08)
    return _norm(x, 0.85)


def page(seed=40):
    r = np.random.default_rng(seed)
    n = int(0.45 * SR); t = _t(n)
    x = _sweep_bp(r.standard_normal(n), 3000, 900, 12) * np.sin(np.pi * t / t[-1]) ** 2
    return _norm(x, 0.6)


def geiger(dur=2.0, rate=14.0, seed=41):
    r = np.random.default_rng(seed)
    n = int(dur * SR); x = np.zeros(n)
    tt = 0.0
    while tt < dur:
        tt += r.exponential(1.0 / rate)
        s0 = int(tt * SR); ln = min(int(0.003 * SR), n - s0)
        if ln > 0:
            x[s0:s0 + ln] += r.standard_normal(ln)
    return _norm(music.hp(x, 1200), 0.8)


def pen(dur=3.0, seed=42):
    """A seismograph pen scratching, with a mechanical drum whir."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = music.bp(r.standard_normal(n), 2500, 7000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 6.0 * t))) * 0.4
    x += np.sin(2 * np.pi * 95 * t) * 0.15
    return _norm(x * _env(n, 0.1, 0.3), 0.6)


def crowd(dur=4.0, seed=43, voices=7):
    """A crowd murmuring (from ../area-51/make_audio.py)."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = np.zeros(n)
    for k in range(voices):
        f0 = r.uniform(110, 230)
        syl = (np.sin(2 * np.pi * r.uniform(2.5, 4.5) * t + r.uniform(0, 6.3)) > r.uniform(-0.2, 0.4)).astype(float)
        syl = music.lp(syl, 12)
        x += music.bp(r.standard_normal(n), f0 * 2, f0 * 8) * syl * r.uniform(0.5, 1.0)
    x += 0.15 * music.lp(r.standard_normal(n), 300)
    x *= _env(n, 0.5, 0.5) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * t))
    return _norm(x, 0.7)


def glitch(dur=1.15, seed=5):
    """Digital stutter (from ../dead-internet-theory/make_audio.py)."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    out = np.zeros(n)
    k = 0
    while k < n:
        ln = int(r.uniform(0.018, 0.075) * SR)
        if r.random() < 0.72:
            seg = r.standard_normal(min(ln, n - k))
            step = int(r.integers(6, 40))
            seg = np.repeat(seg[::step], step)[:len(seg)]
            if r.random() < 0.5:
                f = r.uniform(180, 1800)
                seg = 0.6 * seg + 0.8 * np.sign(np.sin(2 * np.pi * f * np.arange(len(seg)) / SR))
            seg *= r.uniform(0.3, 1.0)
            out[k:k + len(seg)] += seg
        k += ln + int(r.uniform(0.0, 0.03) * SR)
    f = 220 * np.exp(-t / 0.35) + 40
    tone = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-t / 0.6) * 0.35
    x = (out * 0.55 + tone) * np.minimum(1, t / 0.01) * np.clip((dur - t) / 0.15, 0, 1)
    return _norm(x, 0.9)


def drone(dur=6.0, f=41.0, seed=44):
    """A low uneasy drone with a slow beat and breathy noise."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = np.sin(2 * np.pi * f * t) + np.sin(2 * np.pi * (f * 1.5 + 0.7) * t) * 0.5 + np.sin(2 * np.pi * f * 2.01 * t) * 0.3
    x += music.bp(r.standard_normal(n), 300, 1200) * 0.25 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.25 * t))
    return _norm(x * _env(n, 1.0, 1.0), 0.7)


def creak(seed=45, dur=1.4):
    """Wood or steel creaking under strain: a slow, rough, gliding tone."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    f = 140 + 60 * np.sin(2 * np.pi * 0.6 * t) + 20 * r.standard_normal(n).cumsum() / np.sqrt(n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    gate = (np.sin(2 * np.pi * 38 * t) > 0.2).astype(float)
    x = sum(np.sin(ph * h) / h for h in range(1, 10)) * music.lp(gate, 200)
    return _norm(music.bp(x, 150, 3000) * _env(n, 0.1, 0.3), 0.7)


def splash_big(seed=46, dur=2.0):
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = music.bp(r.standard_normal(n), 200, 4000) * np.exp(-t / 0.5) + music.lp(r.standard_normal(n), 150) * np.exp(-t / 0.3) * 2
    return _norm(x, 0.85)


def horn(dur=2.4, f=110.0, seed=47):
    """A ship's steam whistle: three breathy reed tones that scoop up into pitch, with a long tail."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    scoop = 1.0 - 0.06 * np.exp(-t / 0.12)
    x = np.zeros(n)
    for k, m in enumerate((1.0, 1.26, 1.5)):
        ph = 2 * np.pi * np.cumsum(f * m * scoop * (1 + 0.002 * np.sin(2 * np.pi * (4.5 + k) * t))) / SR
        x += sum(np.sin(ph * h) / h ** 1.3 for h in range(1, 7)) / (1 + 0.3 * k)
    x += music.bp(r.standard_normal(n), 400, 2500) * 0.25
    return _norm(music.lp(x, 2400) * _env(n, 0.12, 0.6), 0.75)


def swish(seed=48, dur=0.7):
    """A fast whoosh: noise swept up and back down through a band-pass."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = _sweep_bp(r.standard_normal(n), 300, 3200)
    return _norm(x * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2, 0.6)


def groan(dur=3.0, seed=49, f=48.0):
    """A ship's hull groaning: a low, rough tone sliding down, with metal screech on top."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    fr = f * (1.0 - 0.25 * t / dur) * (1 + 0.04 * np.sin(2 * np.pi * 0.7 * t))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    rough = 0.6 + 0.4 * music.lp(r.standard_normal(n), 30) * 3
    x = sum(np.sin(ph * h) / h for h in range(1, 12)) * np.clip(rough, 0, 2)
    x += music.bp(r.standard_normal(n), 900, 2600) * 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.9 * t))
    return _norm(music.lp(x, 1800) * _env(n, 0.3, 0.8), 0.8)


def drip(seed=50, dur=0.4):
    """One drop falling into a glass: a short rising 'plink'."""
    n = int(dur * SR); t = _t(n)
    f = 700 + 1400 * (1 - np.exp(-t / 0.02))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return _norm(np.sin(ph) * np.exp(-t / 0.05), 0.7)


def crackle(dur=4.0, seed=51):
    """A fire: low rumbling noise with random pops and crackles."""
    r = np.random.default_rng(seed)
    n = int(dur * SR); t = _t(n)
    x = music.lp(r.standard_normal(n), 300) * 0.6
    pops = (r.random(n) < 40.0 / SR).astype(float) * r.uniform(0.3, 1.0, n)
    x += music.bp(np.convolve(pops, np.exp(-np.arange(int(0.004 * SR)) / (0.0008 * SR)), 'same'), 800, 6000) * 3
    return _norm(x * _env(n, 0.2, 0.4), 0.7)


EFFECTS = dict(wind=wind, rip=rip, dong=dong, rumble=rumble, blast=blast, roar=roar, tune=tune, heartbeat=heartbeat, tick=tick,
               bell=bell, hum=hum, zap=zap, page=page, geiger=geiger, pen=pen, crowd=crowd, glitch=glitch, drone=drone, creak=creak,
               splash_big=splash_big, horn=horn, swish=swish, groan=groan, drip=drip, crackle=crackle)
TAKES_DUR = {'wind', 'rumble', 'blast', 'roar', 'tune', 'heartbeat', 'tick', 'hum', 'geiger', 'pen', 'crowd', 'drone', 'dong', 'bell',
             'glitch', 'rip', 'creak', 'splash_big', 'horn', 'swish', 'groan', 'crackle'}
_orig_sfx = music.sfx
EXTRA = {}


def sfx(kind, dur=None):
    if kind in EXTRA:
        return EXTRA[kind](dur) if dur is not None else EXTRA[kind]()
    if kind in EFFECTS:
        fn = EFFECTS[kind]
        return fn(dur=dur) if (dur is not None and kind in TAKES_DUR) else fn()
    return _orig_sfx(kind, dur)


music.sfx = sfx


def mix_episode(ep, preset_name, music_db, events, extra=None):
    """Mixes ep's narration (with its pauses and tail), the organ in preset_name, and events -> build/mix.wav.
    extra: {kind: fn(dur=None)} effects only this episode uses."""
    EXTRA.clear(); EXTRA.update(extra or {})
    os.makedirs(ep.build, exist_ok=True)
    nar, _, _ = ep.narration_with_pause()
    tl = ep.timeline()
    json.dump(tl, open(os.path.join(ep.build, 'timeline.json'), 'w'), indent=1)
    return music.mix(nar, tl, os.path.join(ep.build, 'mix.wav'), preset_name, music_db, events)


if __name__ == '__main__':
    import soundfile as sf
    kind = sys.argv[1]
    d = float(sys.argv[2]) if len(sys.argv) > 2 else None
    os.makedirs('out', exist_ok=True)
    x = sfx(kind, d)
    sf.write(f'out/sfx_{kind}.wav', np.asarray(x, np.float32), SR)
    print(f'out/sfx_{kind}.wav', len(x) / SR, 's')
