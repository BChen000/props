"""Measures the delivery of every narration line, so a voice that moans, creaks, rises at the end of a statement or
runs through its commas is caught before a render (GJ, Dec 4: "don't make these guys sound like they're moaning the
words they say and make sure to have proper tone, speech duration, intonation, pitch").

  python prosody_check.py ../ten-suns [--plot]

For each line (from out/timeline.json and out/narration.wav; pitch by Praat's cross-correlation tracker, which follows
this voice to the end of a sentence where pyin gives up, on frames within 20 dB of the line's loud ones) it prints:
  rate      words a minute over the line
  med       median pitch (Hz)
  end       the last word's pitch move, first voiced to last voiced frame (semitones; statements should fall)
  tail      the last voiced 60 ms against the line's median (semitones)
  peak      the highest pitch, where it is (word) and how long it stays within 1.5 st of it (a long high hold is the
            "moan" GJ heard in The Pearl Vase v1)
  pauses    silences inside the line (>= 90 ms, below -40 dB of the line's peak), as seconds
  creak     voiced frames under the delivery's floor_hz (85 Hz if it has none)
and flags: HIGHEND (a statement whose last 60 ms is not 2.5 st under its median, an exclamation's not 1 st under it,
or a comma clip's over it), RISE (the last 30 ms 2+ st over the lowest of the last 150 ms: an end that climbs), HOLD (a peak held >= 0.28 s), CREAK, NOPAUSE (a comma
with no silence >= 0.12 s near it), SLOW/FAST (under 150 / over 255 wpm), QFALL (a yes/no question that falls).
--plot writes out/prosody.png (one pitch track per line).
"""
import json
import os
import re
import sys

import numpy as np
import soundfile as sf

AUX = ('is', 'are', 'was', 'were', 'do', 'does', 'did', 'can', 'could', 'will', 'would', 'should', 'have', 'has',
       'had', 'am', 'may', 'might', 'shall')


def st(a, b):
    return 12 * np.log2(a / b)


def analyse(ep, plot=False):
    import librosa
    import parselmouth
    out = os.path.join(ep, 'out')
    tl = json.load(open(os.path.join(out, 'timeline.json')))
    x, sr = sf.read(os.path.join(out, 'narration.wav'))
    if x.ndim > 1:
        x = x.mean(axis=1)
    hop = 0.01
    rows, flags_all = [], []
    tracks = []
    for ln in tl['lines']:
        t0, t1 = ln['start'], ln['end']
        seg = x[int(t0 * sr):int((t1 + 0.04) * sr)]
        y = librosa.resample(seg, orig_sr=sr, target_sr=16000)
        snd = parselmouth.Sound(y, sampling_frequency=16000)
        pt = snd.to_pitch_cc(time_step=hop, pitch_floor=55, pitch_ceiling=320)   # cc follows a soft vowel tail
        f0 = pt.selected_array['frequency'].astype(float)
        f0[f0 <= 0] = np.nan
        lv = np.array([20 * np.log10(np.sqrt(np.mean(y[max(0, int((tt - 0.01) * 16000)):int((tt + 0.01) * 16000)] ** 2))
                                     + 1e-9) for tt in pt.xs()])
        f0[lv < np.percentile(lv, 95) - 20] = np.nan                # a whispered tail is not a pitch you hear
        for k in np.where(np.isfinite(f0))[0]:                  # drop the tracker's octave jumps
            nb = f0[max(0, k - 6):k + 7]
            nb = nb[np.isfinite(nb)]
            if len(nb) >= 5 and abs(st(f0[k], np.median(nb))) > 7:
                f0[k] = np.nan
        times = pt.xs() + t0
        text = ln['text']
        words = ln.get('words') or []
        nwords = len(re.findall(r"[A-Za-z']+", text))
        dur = t1 - t0
        rate = nwords / max(dur, 1e-3) * 60
        vf = np.where(np.isfinite(f0))[0]
        flags = []
        if len(vf) == 0:
            rows.append((ln['i'], text, rate, None))
            continue
        med = float(np.nanmedian(f0))
        f0[f0 > med * 2 ** (9 / 12)] = np.nan       # 9+ st over the line: the tracker on a breathy tail (its harmonics
        vf = np.where(np.isfinite(f0))[0]            # are ~77 Hz apart: "jackal." ends low, read as 280 Hz)
        if len(vf) == 0:
            rows.append((ln['i'], text, rate, None))
            continue
        # last word's move
        end_move = None
        if words:
            w0, w1 = words[-1][1], words[-1][2]
            idx = [i for i in vf if w0 - 0.02 <= times[i] <= w1 + 0.06]
            if len(idx) >= 3:
                a = np.nanmedian(f0[idx[:3]])
                b = np.nanmedian(f0[idx[-3:]])
                end_move = st(b, a)
        tail = st(np.nanmedian(f0[vf[-6:]]), med)              # the last 60 ms you hear, against the line
        lastup = st(np.nanmedian(f0[vf[-3:]]), np.nanmin(f0[vf[-15:-3]])) if len(vf) > 6 else 0.0   # does the end climb out of a dip?
        # peak and hold
        ip = int(np.nanargmax(f0))
        peak = float(f0[ip])
        near = np.isfinite(f0) & (np.abs(st(np.where(np.isfinite(f0), f0, 1.0), peak)) <= 1.5)
        # contiguous run around the peak
        a = b = ip
        while a > 0 and near[a - 1]:
            a -= 1
        while b < len(f0) - 1 and near[b + 1]:
            b += 1
        hold = (b - a + 1) * hop
        pw = ''
        for w in words:
            if w[1] - 0.02 <= times[ip] <= w[2] + 0.04:
                pw = w[0]
        # pauses inside the line
        rms = librosa.feature.rms(y=y, frame_length=320, hop_length=160, center=False)[0]
        db = 20 * np.log10(rms / max(rms.max(), 1e-9) + 1e-9)
        sil = db < -40
        pauses, k = [], 0
        while k < len(sil):
            if sil[k]:
                j = k
                while j < len(sil) and sil[j]:
                    j += 1
                d = (j - k) * hop
                if d >= 0.09 and k > 5 and j < len(sil) - 5:
                    pauses.append((round(t0 + k * hop, 2), round(d, 2)))
                k = j
            else:
                k += 1
        floor = float((tl.get('voice', {}).get('prosody') or {}).get('floor_hz', 85.0))
        creak = int(np.sum(f0[vf] < floor * 0.97))
        clean = re.sub(r'[*"]', '', text).strip()
        is_q = clean.endswith('?')
        last_sent = re.split(r'(?<=[.!?])\s+', clean)[-1]
        is_ex = last_sent.endswith('!')
        is_stmt = clean.endswith('.') or clean.endswith(',')
        if not is_q and lastup >= 2.0:
            flags.append('RISE')
        if (clean.endswith('.') and tail > -2.5) or (is_ex and tail > -1.0) or (clean.endswith(',') and tail > 0.0):
            flags.append('HIGHEND')
        if hold >= 0.28:
            flags.append('HOLD')
        if creak:
            flags.append('CREAK')
        if is_q and last_sent.split()[0].lower() in AUX and end_move is not None and end_move < 2.0:
            flags.append('QFALL')
        # commas inside the line: is there a pause near each comma's word end?
        for wi, w in enumerate(words[:-1]):
            if w[0].endswith(','):
                gap = words[wi + 1][1] - w[2]
                if gap < 0.12 and not any(abs(p[0] - w[2]) < 0.12 for p in pauses):
                    flags.append(f'NOPAUSE@{w[0]}')
        if rate < 150 and nwords > 3:
            flags.append('SLOW')
        if rate > 255 and nwords > 3:
            flags.append('FAST')
        rows.append((ln['i'], text, rate, dict(med=med, end=end_move, tail=tail, peak=peak, pw=pw, hold=hold,
                                               pauses=pauses, creak=creak, ex=is_ex, q=is_q), flags))
        flags_all += [(ln['i'], f) for f in flags]
        tracks.append((ln['i'], times - t0, f0, text))
    for r in rows:
        if r[3] is None:
            print(f'{r[0]:2d}  (no voice)  {r[1]}')
            continue
        i, text, rate, m, flags = r
        endtxt = f'{m["end"]:+5.1f}' if m['end'] is not None else '  n/a'
        print(f'{i:2d} {rate:4.0f}wpm med{m["med"]:4.0f} end{endtxt} tail{m["tail"]:+5.1f} '
              f'peak{m["peak"]:4.0f}@{m["pw"][:10]:10s} hold{m["hold"]:.2f} pauses{[p[1] for p in m["pauses"]]} '
              f'{" ".join(flags)}  | {text}')
    print('FLAGS:', flags_all if flags_all else 'none')
    if plot:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        n = len(tracks)
        fig, axs = plt.subplots((n + 2) // 3, 3, figsize=(18, 2.2 * ((n + 2) // 3)))
        for ax, (i, tt, f0, text) in zip(axs.flat, tracks):
            ax.plot(tt, f0, '.', ms=2)
            ax.set_ylim(60, 330)
            ax.set_title(f'{i}: {text[:60]}', fontsize=7)
        fig.tight_layout()
        fig.savefig(os.path.join(out, 'prosody.png'), dpi=70)
        print('wrote', os.path.join(out, 'prosody.png'))
    return flags_all


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    for ep in args:
        print('==', ep)
        analyse(ep, plot='--plot' in sys.argv)
