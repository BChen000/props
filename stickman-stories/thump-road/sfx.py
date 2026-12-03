"""The Thump-Thump Road's own sound effects, added to ../ballhead-toon/sound.py's synthesized set (no samples):

  saw      a concrete saw biting into a slab: a gritty high whine that sags as it cuts
  groan    concrete groaning in the heat: a low creak with crackle, rising and falling
  creak    a short, quiet stretch of the same
  engine   an old car's engine putt-putting
  paper    a sheet of paper rustling
  coin     a coin dropped into a slit: a bright tick and a short ring

install() makes sound.mix() play them (it looks effects up through sound.fx); every other kind falls through to the
kit. python sfx.py groan out.wav writes one to listen to.
"""
import os
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import sound  # noqa: E402

SR = sound.SR
stm = sound.stm
_kit = sound.fx


def _t(d):
    return np.arange(int(d * SR)) / SR


def _env(t, a, r, d):
    return np.minimum(1, t / a) * np.minimum(1, np.maximum(0, (d - t) / r))


def fx(kind):
    rng = np.random.default_rng(zlib.crc32(kind.encode()) % 1000)
    if kind == 'saw':
        d = 1.3
        t = _t(d)
        f = 2300 - 450 * np.minimum(1, t / 0.5) + 60 * np.sin(2 * np.pi * 7 * t)
        ph = 2 * np.pi * np.cumsum(f) / SR
        x = 0.5 * np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
        x += stm.bp(rng.standard_normal(len(t)), 1500, 7000) * (0.6 + 0.4 * (rng.random(len(t)) < 0.3))
        return stm.bp(x, 500, 9000) * _env(t, 0.08, 0.25, d) * 0.45
    if kind in ('groan', 'creak'):
        d = 2.2 if kind == 'groan' else 0.9
        t = _t(d)
        f = 52 + 14 * np.cumsum(rng.standard_normal(len(t))) / np.sqrt(SR * 40)
        f = np.clip(stm.lp(f, 3), 40, 80) * (1 + 0.04 * np.sin(2 * np.pi * 0.9 * t))
        ph = 2 * np.pi * np.cumsum(f) / SR
        saw = (ph / (2 * np.pi)) % 1.0 - 0.5
        stick = (np.sin(2 * np.pi * np.cumsum(9 + 6 * rng.random(len(t))) / SR) > 0.6).astype(float)   # stick-slip
        x = stm.bp(saw * (0.5 + 0.5 * stick), 70, 700) * 1.4
        x += stm.bp(rng.standard_normal(len(t)), 900, 4000) * (rng.random(len(t)) < 0.004) * 1.1         # crackle
        x += np.sin(2 * np.pi * 38 * t) * 0.25
        return x * _env(t, 0.3, 0.5, d) * (0.6 if kind == 'creak' else 0.9)
    if kind == 'engine':
        d = 2.0
        t = _t(d)
        rate = 11.0
        pulse = np.maximum(0, np.sin(2 * np.pi * rate * t)) ** 6
        x = stm.lp(rng.standard_normal(len(t)), 400) * pulse * 2.0 + np.sin(2 * np.pi * 2 * rate * t) * 0.15 * pulse
        return stm.lp(x, 900) * _env(t, 0.1, 0.4, d) * 0.9
    if kind == 'paper':
        d = 0.5
        t = _t(d)
        x = stm.bp(rng.standard_normal(len(t)), 2500, 9000) * (0.4 + 0.6 * (rng.random(len(t)) < 0.15))
        return x * _env(t, 0.02, 0.25, d) * np.exp(-t / 0.3) * 0.8
    if kind == 'coin':
        d = 0.9
        t = _t(d)
        x = stm.hp(rng.standard_normal(len(t)), 4000) * np.exp(-t / 0.004) * 0.8
        x += sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / dd) for f, a, dd in ((3150, 0.35, 0.18), (5420, 0.2, 0.1),
                                                                                (7900, 0.1, 0.05)))
        return x
    return _kit(kind)


def install():
    sound.fx = fx


if __name__ == '__main__':
    import soundfile as sf
    sf.write(sys.argv[2], (fx(sys.argv[1]) * 0.8).astype(np.float32), SR)
    print('wrote', sys.argv[2])
