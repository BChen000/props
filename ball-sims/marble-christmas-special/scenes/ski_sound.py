# Sound for the marble ski run: a carol medley with a beat, wind, bumps, landings and fireworks.
import numpy as np, scipy.signal as sig, re, sys
sys.argv = ['x']; import music_tools as L; from paths import *; from music_tools import A, D, B, SR, CH, aud, lev
import ski
from ski import DURS, CUT, evs, pos, WIN, fin
src = open(HERE + '/s02.py').read().split('\n'); ns = {}
exec('\n'.join(l for l in src[1:9] if not l.startswith(('from', 'import'))).replace('NB = len(mel)', 'NB = 0'), ns := dict(np=np, math=__import__('math')))
GR = (ns['mel'], ns['chs'])
s3 = open(HERE + '/s03.py').read().split('\n'); ns3 = dict(np=np, math=__import__('math')); exec('\n'.join(l for l in s3[:8] if not l.startswith(('from', 'import', '#'))), ns3); V, CV = ns3['V'], ns3['CHV']
HT = [0] * 64; [HT.__setitem__(int(round(b * 2)), n) for b, n in V if b < 32]; HT = (HT, [c for c in CV for _ in (0, 1)])
def carol():
    BB, a, G_ = 70, 69, 67; mel, ch = [], []
    for k in range(12): mel += [BB + 12, 0, a + 12, BB + 12, G_ + 12, 0]; ch += [['Gm', 'Gm', 'Eb', 'D'][k % 4]] * 6
    return mel, ch
# melody, steps per bar, transpose, how full the band plays
Z = {1: (A._jingle(), 4, 0, 2), 2: (A._jingle(), 4, 0, 3), 3: (HT, 8, 0, 3), 4: (A._deck(), 4, 2, 3), 5: (D._jolly(), 4, 0, 2), 6: (A._merry(), 3, 3, 3), 7: (GR, 2, 0, 3), 8: (D._angels(), 4, 2, 3), 9: (D._christmas_tree(), 3, 0, 1), 10: (carol(), 6, 0, 3), 11: (D._jolly(), 4, 4, 3), 12: (A._joy(), 4, 2, 4)}
STEP = {1: .215, 2: .215, 3: .118, 4: .23, 5: .215, 6: .30, 7: .30, 8: .235, 9: .265, 10: .155, 11: .205, 12: .27}
T = sum(DURS); tr = aud.Track(T + 1, 3); fx = aud.Track(T + 1, 4); off = 0.0; TG = 4.0; n = int(.16 * SR); q = np.arange(n) / SR; kick = np.sin(2 * np.pi * (52 * q + 26 * (1 - np.exp(-q / .018)) * .05 * 20)) * np.exp(-q / .055); g = np.random.default_rng(2); snr = sig.lfilter(*sig.butter(2, [1500 / (SR / 2), 7000 / (SR / 2)], 'band'), g.standard_normal(n)) * np.exp(-q / .035); hat = sig.lfilter(*sig.butter(2, 8000 / (SR / 2), 'high'), g.standard_normal(n)) * np.exp(-q / .012)
tf = float(fin.min()) / 30; win_t = tf + 6.6
for k, d in enumerate(DURS, 1):
    (mel, ch), bar, tp, full = Z[k]; t0, dd = off, d
    if k == 1: t0, dd = TG, d - TG
    if k == 12: dd = tf - off
    ns_ = max(1, round(dd / STEP[k] / bar)) * bar; st = dd / ns_; vol = {1: .8, 9: .85}.get(k, 1.0)
    for i in range(ns_):
        j = i % len(mel); t = t0 + i * st; x = mel[j]; c = ch[j % len(ch)]
        if isinstance(x, (int, np.integer)) and x > 0: x = x + tp; x = x + 12 if x < 70 else x; tr.note(t, x, .40 * vol); tr.note(t, x + 12, .08, 'spark', .25); full >= 3 and tr.note(t, x - 12, .10, 'inner', -.3)
        b = j % bar; dn = b == 0; up = b == bar // 2 if bar % 2 == 0 else b in (1, 2)
        if dn: tr.note(t, 36 + (CH[c][0] + tp) % 12 + (12 if (CH[c][0] + tp) % 12 < 4 else 0), .30, 'bass'); tr.pad(t, bar * st, c, .010 + .003 * full, tr=tp)
        if dn or (bar == 4 and b == 2 and full >= 3): B.add(tr.b, kick, t, .30 + .05 * full, 0)
        if (bar == 4 and b in (1, 3) and st > .2 and False) or (up and full >= 3): B.add(tr.b, snr, t, .10, .1)
        if up or (bar == 4 and b == 2): [tr.note(t, 60 + v + tp, .055, 'inner', (-.4, .4, 0)[m]) for m, v in enumerate(CH[c])]
        (st > .14 or b % 2 == 0) and tr.sleigh(t, .034 if b % (2 if st > .14 else 4) == 0 else .020)
        if full >= 3 and st > .14: B.add(tr.b, hat, t + st / 2, .035, -.3)
    if k > 1: [B.add(tr.b, snr, off - .30 + .075 * i, .05 + .035 * i, 0) for i in range(4)]           # a little fill into every stretch
    off += d
for i in range(3): tr.note(1.0 + i, 79, .34); tr.note(1.0 + i, 91, .10, 'spark'); [tr.sleigh(1.0 + i + .25 * j, .03) for j in range(4)]           # three bells, then the gate drops
for m, x in enumerate((60, 67, 72, 76, 79, 84, 91)): tr.note(TG + .008 * m, x, .24, 'lead' if x > 80 else 'inner')
for m, x in enumerate((50, 62, 66, 69, 74, 78, 81, 86, 90, 93)): tr.note(tf + .015 * m, x, .28, 'bass' if x < 55 else 'lead' if x > 80 else 'inner')
mel, ch = A._jingle(); mel, ch = mel[-32:], ch[-32:]; t = tf + 1.1; st = .20; i = 0        # Jingle Bells again for the winner
while t < T - 2.0: x = mel[i % 32]; c = ch[i % 32]; x > 0 and (tr.note(t, x + 2, .38), tr.note(t, x + 14, .09, 'spark')); i % 4 == 0 and (tr.note(t, 38 + CH[c][0] % 12, .28, 'bass'), tr.pad(t, 4 * st, c, .02, tr=2), B.add(tr.b, kick, t, .4, 0)); i % 4 == 2 and [tr.note(t, 62 + v, .06, 'inner') for v in CH[c]]; tr.sleigh(t, .04); t += st; i += 1
for m, x in enumerate((38, 62, 66, 69, 74, 78, 81, 86, 90, 98)): tr.note(t + .03 * m, x, .26, 'bass' if x < 55 else 'lead' if x > 80 else 'inner')
for m, x in enumerate((74, 78, 81, 86, 90, 93, 98)): tr.note(win_t + .06 * m, x, .16, 'spark')
# bumps and landings; the quieter ones only when nothing louder is happening
ev = evs[np.argsort(evs[:, 0])]; last = -1
for t, i, v, m, *_ in ev:
    if t > T: break
    m = int(m)
    if m == 9: v > 2.2 and B.add(fx.fx, B.knock(120, .05, .9, .3) if 'kn' not in fx.c else fx.c['kn'], t, min(.30, .03 * v), 0)
    elif t - last > .03: fx.knock(t, v * 1.2, {7: 7, 3: 3, 6: 6, 5: 5, 1: 1}.get(m, 6), 1.5 if m != 7 else 2.2, g.uniform(-.5, .5)); last = t
N = int((T + 1) * SR); ts = np.arange(N) / SR; sp = np.linalg.norm(np.gradient(pos, 1 / 30, axis=0), axis=2).max(1); sp = np.interp(ts, np.arange(len(sp)) / 30, sp); nz = g.standard_normal((2, N)); lo = sig.sosfilt(sig.butter(2, [250 / (SR / 2), 1100 / (SR / 2)], 'band', output='sos'), nz, axis=1); hi = sig.sosfilt(sig.butter(2, [2500 / (SR / 2), 9000 / (SR / 2)], 'band', output='sos'), nz, axis=1); wind = lo * np.clip(sp / 14, 0, 1.4) ** 1.5 * .050 + hi * np.clip(sp / 14, 0, 1.4) ** 2 * .014
g2 = np.random.default_rng(9)
for k in range(14): t = tf + (6 + 27 * k + int(g2.integers(-5, 6))) / 30; [g2.uniform(0, 1) for _ in range(3)]; n = int(1.4 * SR); q = np.arange(n) / SR; bm = sig.lfilter(*sig.butter(2, 240 / (SR / 2)), g.standard_normal(n)) * np.exp(-q / .28) * 2.6; cr = hi[0][:n] * (g.random(n) < .02) * np.exp(-q / .5) * 5; B.add(fx.fx, bm + cr, t, .11, g.uniform(-.5, .5)); fx.whoosh(max(0, t - .7), .7, .035, 700, 2600)
M = min(tr.b.shape[1], N); mix = tr.b[:, :M] * .82 + fx.fx[:, :M] * .8 + wind[:, :M]; ir = L.irs(1.8, 1.4, 5); mix = mix * .88 + np.stack([sig.fftconvolve(v, i)[:M] for v, i in zip(tr.b[:, :M] * .8 + fx.fx[:, :M] * .5, ir)]) * .16; mix = mix[:, :int(T * SR)]; mix[:, -int(.9 * SR):] *= np.linspace(1, 0, int(.9 * SR)); print('rms music', np.sqrt((tr.b ** 2).mean()).round(3), 'fx', np.sqrt((fx.fx ** 2).mean()).round(4), 'wind', np.sqrt((wind ** 2).mean()).round(4))
mix = np.tanh(mix / np.percentile(np.abs(mix), 99.9) * .9); p = BUILD + '/out/audio/L2.wav'; B.write_wav(p + '.t.wav', (mix.T * 32000).astype(np.int16)); lev(p + '.t.wav', p, -13.5); print('total', T)
