# Sound for the Christmas Backrooms: a carol from another room that gets clearer room by room, fluorescent hum, and every marble hit.
from music_tools import *
# room: carol, seconds per step, steps per bar, low-pass Hz, reverb amount, music gain, hum gain, marble gain
R = {1: (A._silent(), .40, 6, 620, .9, .50, 1.0, 1.0), 2: (D._jolly(), .40, 4, 900, .7, .55, .8, .85), 3: (D._greensleeves(), .30, 6, 1300, 1.6, .75, .25, .9), 4: (A._merry(), .415, 3, 1700, .5, .68, .55, .8), 5: (D._christmas_tree(), .275, 3, 1700, .8, .70, .75, .8),
     6: (A._deck(), .37, 4, 2600, .7, .78, .4, .85), 7: (D._ding_dong(), .205, 8, 4200, 1.3, .85, 0, .75), 8: (A._jingle(), .40, 4, 5200, .6, .88, .45, .8), 9: (A._joy(), .44, 4, 17000, .45, 1.0, .5, .7)}
ev = {k: np.load(BUILD + f'/tmp/ev_L1{k}.npz') for k in R}; dur = {k: float(ev[k]['dur']) for k in R}; T = sum(dur.values()); buf = np.zeros((2, int((T + 3) * SR))); off = 0.0
for k, ((mel, ch), st, bar, fc, wet, gm, gh, gk) in R.items():
    d = dur[k]; a = aud.Track(d + 1, 20 + k); t0 = .95; n = min(len(mel), int((d - (1.6 if k < 9 else 2.4) - t0) / st)); rep = int((d - 1.8 - t0) / st)
    for i in range(rep):
        j = i % len(mel); q = t0 + i * st; x = mel[j]; c = ch[j] if j < len(ch) else ch[-1]
        if x > 0: a.note(q, x, .42); a.note(q, x + 12, .10 if k < 7 else .16, 'spark', .2)
        if j % bar == 0: a.note(q, 36 + CH[c][0] % 12 + (12 if CH[c][0] % 12 < 4 else 0), .34, 'bass'); a.pad(q, bar * st, c, .020 + .010 * (k > 5))
        elif j % (2 if bar % 3 else 1) == 0: [a.note(q + .012 * m, 60 + v, .075, 'inner', (-.4, .4, 0)[m]) for m, v in enumerate(CH[c])]
        if k in (6, 8, 9) and j % 2 == 0: a.sleigh(q, .05)
        if k == 9 and x > 0: a.note(q, x - 12, .14, 'inner', -.3)
    if k == 9:
        q = t0 + rep * st
        for m, v in enumerate((48, 60, 64, 67, 72, 76, 79, 84, 88, 91, 96)): a.note(q + .02 * m, v, .25, 'bass' if v < 60 else 'lead' if v > 80 else 'inner')
    y = a.b[:, :int(d * SR)]; N = y.shape[1]; q = np.arange(N) / SR
    if fc < 9000:       # an old speaker somewhere behind the walls
        w = q + (.0022 * np.sin(2 * np.pi * .55 * q) + .0006 * np.sin(2 * np.pi * 4.7 * q)) * (1.4 - k * .13); y = np.stack([np.interp(w, q, v) for v in y]); y = sig.sosfilt(sig.butter(2, fc / (SR / 2), output='sos'), y, axis=1); y = sig.sosfilt(sig.butter(1, 130 / (SR / 2), 'high', output='sos'), y, axis=1); y *= (1 + 1.1 * (900 / fc) ** .8)
    ir = irs(3.2 if wet > 1 else 2.2, 3.0 if wet > 1 else 1.7, k); rv = np.stack([sig.fftconvolve(v, i)[:N] for v, i in zip(y, ir)]); env = np.clip((q - .5) / .8, 0, 1) * (np.clip((d - .55 - q) / .8, 0, 1) if k < 9 else np.clip((d + .3 - q) / 1.2, 0, 1)); mus = (y * .85 + rv * wet * .5) * env * gm
    mus *= {1: .100, 2: .118, 3: .135, 4: .145, 5: .155, 6: .170, 7: .185, 8: .200, 9: .240}[k] / np.sqrt((mus ** 2).mean())
    f = aud.Track(d + 1, 40 + k); e = ev[k]['ev']; e = e[np.argsort(e[:, 0])]; g = np.random.default_rng(k); cnt = np.histogram(e[:, 0], np.arange(0, d + .06, .05))[0]; keep = np.minimum(1, 9 / np.maximum(1, cnt))
    for t, i, v, m, x, yy, z in e:
        b = int(t / .05)
        if b < len(keep) and g.random() < keep[b]: far = 1 / (1 + max(0, yy) * .10); f.knock(t, v * 1.1, 7 if m == 7 else 1 if m in (4, 9) and k == 5 else m, (.75 + .5 * (keep[b] < .5)) * far * 1.5, float(np.clip(x / 5, -.9, .9)))
    fx = f.fx[:, :N]; rate = np.interp(q, np.arange(len(cnt)) * .05, sig.savgol_filter(np.minimum(cnt, 400).astype(float), 9, 2)); rum = sig.sosfilt(sig.butter(2, [160 / (SR / 2), 900 / (SR / 2)], 'band', output='sos'), g.standard_normal((2, N)), axis=1) * np.sqrt(np.maximum(0, rate)) * .0052; clk = sig.sosfilt(sig.butter(2, [2200 / (SR / 2), 6500 / (SR / 2)], 'band', output='sos'), g.standard_normal((2, N)) * (g.random((2, N)) < .012), axis=1) * np.sqrt(np.maximum(0, rate)) * .020
    fx = (fx + rum + clk) * gk; fx = fx * .8 + np.stack([sig.fftconvolve(v, i)[:N] for v, i in zip(fx, ir)]) * wet * .35
    fx *= {1: .042, 2: .046, 3: .048, 4: .048, 5: .042, 6: .055, 7: .050, 8: .050, 9: .060}[k] / np.sqrt((fx ** 2).mean())
    gn = np.interp(q, np.arange(len(ev[k]['gn'])) / 30, ev[k]['gn'][:, 1]); hum = sum(am * np.sin(2 * np.pi * 120 * h * q + h) for h, am in ((1, 1), (2, .5), (3, .22), (5, .10), (7, .06))) * (1 + .15 * np.sin(2 * np.pi * .4 * q)); hum = np.stack([hum, np.roll(hum, 90)]) * .0070 * gh * gn; air = sig.lfilter(*sig.butter(1, 420 / (SR / 2)), g.standard_normal((2, N)), axis=1) * .010
    out = mus + fx + hum + air; tk = aud.Track(d + 1, 70 + k)
    dg = np.diff(ev[k]['gn'][:, 1])         # tubes clicking on and off
    for i in np.nonzero(np.abs(dg) > .25)[0]: tk.knock((i + 1) / 30, 3.5, 3, .9 if dg[i] > 0 else .7, g.uniform(-.5, .5))
    for q_ in (d - .22, .25): tk.knock(q_, 4, 9, 1.4)
    out += tk.fx[:, :N]; out[:, -int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR)); i0 = int(off * SR); buf[:, i0:i0 + N] += out; off += d; print(k, 'music rms', round(float(np.sqrt((mus ** 2).mean())), 4), 'fx', round(float(np.sqrt((fx ** 2).mean())), 4), 'hum', round(float(np.sqrt((hum ** 2).mean())), 4), 'steps', rep, len(mel), flush=True)
buf = buf[:, :int(T * SR)]; buf = np.tanh(buf / (np.percentile(np.abs(buf), 99.97)) * .95); p = BUILD + '/out/audio/L1.wav'; B.write_wav(p + '.t.wav', (buf.T * 32000).astype(np.int16)); lev(p + '.t.wav', p, -14.5); print('total', T)
