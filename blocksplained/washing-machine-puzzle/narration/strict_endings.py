"""Stricter endings for the ball-head narrator, applied without changing the repo: every sentence that is not a
yes/no question falls from its last stressed syllable to its last voiced frame with no rise anywhere in that
stretch, and ends at least END_ST below the sentence's median. SHIFT_ST lowers the whole voice through Kokoro's
own pitch input."""
import sys
import numpy as np
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'stickman-stories', 'ballhead-toon'))
import voice

END_ST = 4.0      # last voiced pitch at least this far under the sentence median
FALL_ST = 5.0     # and at least this far under the stressed syllable it falls from
SHIFT_ST = 0.0
_orig = voice._settle


def _settle_strict(f, nn, chars, fr, s, P, reshape=True):
    a, b = fr(s['j0'])[0], fr(s['j1'] - 1)[1]
    if SHIFT_ST:
        f[a:b] = np.where(f[a:b] > 30, f[a:b] * 2 ** (SHIFT_ST / 12), f[a:b])
    _orig(f, nn, chars, fr, s, P, reshape)
    seg = f[a:b]
    if (seg > 60).sum() < 6:
        return
    med = np.median(seg[seg > 60])
    floor = max(P['floor_hz'], med * 2 ** (-P['floor_st'] / 12))
    v, _ = voice._stressed(chars, s)
    r0 = fr(v)[0]
    vo = np.nonzero(f[r0:b] > 30)[0]
    if len(vo) < 3:
        return
    r1 = r0 + vo[-1] + 1
    hd = f[r0:r0 + 4]
    p0 = np.median(hd[hd > 30]) if (hd > 30).any() else med
    end = max(floor, min(p0 * 2 ** (-FALL_ST / 12), med * 2 ** (-END_ST / 12)))
    if end >= p0:
        p0 = end * 2 ** (2 / 12)
    u = (np.arange(r0, r1) - r0) / max(1, r1 - r0 - 1)
    tgt = np.exp(np.log(p0) + (np.log(end) - np.log(p0)) * (1 - (1 - u) ** 1.6))
    cur = f[r0:r1].copy()
    voiced = cur > 30
    # keep the model's own movement where it already falls, but never above the smooth fall, never rising
    mix = np.where(voiced, np.minimum(cur, tgt * 2 ** (0.7 / 12)), cur)
    run, out = np.inf, mix.copy()
    for i in range(len(out)):
        if out[i] > 30:
            run = min(run, out[i])
            out[i] = run
    out = np.where(voiced, np.maximum(out, tgt * 2 ** (-1.0 / 12)), out)    # stay near the smooth line (no steps)
    for i in range(1, len(out)):                                             # and monotone after that
        if out[i] > 30 and out[i - 1] > 30 and out[i] > out[i - 1]:
            out[i] = out[i - 1]
    f[r0:r1] = out


voice._settle = _settle_strict
P = dict(voice.PROSODY, lift_narr=0.0)


def spoken_text(text):
    """What the narrator says: exclamations read as statements (captions keep the '!'), stars removed."""
    return text.replace('!', '.').replace('*', '')


# ---- closed loop: measure the rendered ending and push down any frame that rises, then render again
import librosa
_CORR, _STRETCH = {}, []
_settle_shape = _settle_strict


def _settle_corr(f, nn, chars, fr, s, P, reshape=True):
    _settle_shape(f, nn, chars, fr, s, P, reshape)
    a, b = fr(s['j0'])[0], fr(s['j1'] - 1)[1]
    v, _ = voice._stressed(chars, s)
    r0 = fr(v)[0]
    vo = np.nonzero(f[r0:b] > 30)[0]
    if len(vo) < 3:
        return
    r1 = r0 + vo[-1] + 1
    _STRETCH.append((r0, r1, np.median(f[a:b][f[a:b] > 60])))
    for k, c in _CORR.items():
        if r0 <= k < r1 and f[k] > 30:
            f[k] *= 2 ** (-c / 12)


voice._settle = _settle_corr
_orig_delivery = voice.delivery
ITERS, TOL = 4, 0.3


def measure_rises(audio):
    fz, vz, _ = librosa.pyin(np.asarray(audio, np.float32), fmin=60, fmax=300, sr=24000, frame_length=1200,
                             hop_length=300)
    worst, adds = 0.0, {}
    for r0, r1, med in _STRETCH:
        seq = [(k, 12 * np.log2(fz[k])) for k in range(r0, min(r1, len(fz))) if vz[k] and not np.isnan(fz[k])]
        if len(seq) < 3:
            continue
        rm = np.inf
        for k, stv in seq:
            rm = min(rm, stv)
            ex = stv - rm
            if ex > TOL:
                worst = max(worst, ex)
                for kk in (k - 1, k, k + 1):
                    adds[kk] = max(adds.get(kk, 0.0), ex + 0.4)
    return worst, adds


def delivery_closed(text, chars, toks, sty, speed, P, commas=None, emph=None):
    _CORR.clear()
    best = None
    for it in range(ITERS):
        _STRETCH.clear()
        audio, d = _orig_delivery(text, chars, toks, sty, speed, P, commas, emph)
        worst, adds = measure_rises(audio)
        if best is None or worst < best[0]:
            best = (worst, audio, d)
        if worst <= TOL:
            break
        for k, c in adds.items():
            _CORR[k] = min(_CORR.get(k, 0.0) + c, 6.0)
    LOG.append((text, round(best[0], 2)))
    return best[1], best[2]


LOG = []
voice.delivery = delivery_closed
