"""narrator: the myth Shorts' own narrator voice (Fedora Fables, Dec 4 2026).

GJ, Dec 4: make a voice of our own, and make it never moan. Every sentence must land low, like the ElevenLabs
"Jon" read he sent as an example: an end that goes up sounds like a question or a moan.

What made the kit's delivery end high: Kokoro often whispers a sentence's last syllables. It voices the vowel of
"reach" but not "-ch us", and the vowel of "bet-" but not "-ter". The kit shaped pitch on every point the model gave a
pitch to, voiced or not. So the fall it drew after an exclamation's accent landed on silent points, and what you
heard was only the rise into the accent. Its floor also voiced the model's unvoiced points (t, s, ch) at 85 Hz,
which put a low buzz under final s sounds. Here every shape is drawn only on the points you can hear. The model is
decoded once, and Praat finds the voiced 12.5 ms points (the audible mask). Then, over the kit's voice.py:

  VOICE    our own blend. voice.style() takes 'timbre | prosody': the first 128 values of a style vector colour
           the sound, the last 128 drive its rhythm and pitch. `shift` moves the whole pitch curve down before the
           decoder, which renders it in the model's own voice (no resampling).
  land     statements and wh-questions: from the top of the last stressed syllable, over its audible points to the
           sentence's last audible point, the pitch glides down to land_st st under the sentence's median. It ends
           at least fall_min st under where it starts. The model's own wiggle is kept early and faded out, so the
           last sound you hear is the lowest one.
  ! marks  high at once on the accented syllable (peak / peak_over as in the kit), then the same landing, to land_ex
           st under the median. "can't even REACH us!" falls on "reach" instead of rising into it.
  commas   the word before a comma pause rises at most comma_rise st after its stressed syllable, and no more
           than that out of a dip: a small lift says "more to come", a big one sounds like a question. A clip that ends on a comma before a dramatic
           pause ("He reached back for his last arrow,") lands gently, comma_st st under its median.
  floor    no voiced pitch under floor_hz (after the shift), or under the sentence's median minus floor_st. Below
           that Kokoro creaks. A low point with the voice still strong goes up to the floor; one in a fading tail
           turns to breath; unvoiced points stay unvoiced.
  ? marks  yes/no questions still rise (the kit's _rise).

Usage in story.py (with myth-kit on sys.path):
  import narrator
  VOICE = narrator.VOICE          # (blend, speed)
  PROSODY = narrator.use()        # patches voice.delivery; the dict is part of the line cache key
It needs parselmouth (pip install praat-parselmouth). Check a narration with prosody_check.py.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import voice  # noqa: E402

VOICE = ('am_michael:0.5+am_fenrir:0.3+am_puck:0.2', 1.08)
P = dict(voice.PROSODY)
P.update(settle=True, land_st=6.0, fall_min=4.0, land_ex=3.5, fall_ex=7.0, comma_rise=0.8, comma_st=1.0,
         comma_fall=2.5, wiggle=1.0, floor_hz=72.0, floor_st=9.0, shift=0.0, lead=3)
REV = 'own7'
PT = 600 / voice.SR / 2                    # one pitch point: 12.5 ms


def _st(a, b):
    return 12 * np.log2(np.maximum(a, 1.0) / b)


def _audible(kf, feeds, n_points):
    """The points the decoder voices clearly: decode, then Praat's pitch (60-320 Hz, voicing threshold 0.55) at each
    12.5 ms point's centre. A whispered syllable ("-al" of "jackal!") is not one of them."""
    import parselmouth
    a = kf.run(None, feeds)[0].ravel().astype(np.float64)
    pt = parselmouth.Sound(a, sampling_frequency=voice.SR).to_pitch_ac(time_step=PT, pitch_floor=60.0,
                                                                        pitch_ceiling=320.0, voicing_threshold=0.55)
    fq, tx = pt.selected_array['frequency'], pt.xs()
    tk = (np.arange(n_points) + 0.5) * PT
    i = np.clip(np.searchsorted(tx, tk), 1, len(tx) - 1)
    i = np.where(np.abs(tx[i - 1] - tk) < np.abs(tx[i] - tk), i - 1, i)
    return fq[i] > 0


def _span(fr, s):
    return fr(s['j0'])[0], fr(s['j1'] - 1)[1]


def _nucleus(chars, s, emph_j=None):
    """(stress mark, word) of the emphasised word, else of the last word with a primary stress: the sentence's main
    accent. A final "her" or "us" (secondary stress) is not one; the kit's _stressed would start the landing on it,
    and "Nobody BEATS her" jumped up on "her"."""
    if emph_j is None:
        for w0, w1 in reversed(s['words']):
            for j in range(w0, w1):
                if chars[j] == 'ˈ':
                    return j, (w0, w1)
    return voice._stressed(chars, s, emph_j)


def _syllable(chars, fr, s, Pp, emph_j=None):
    """(first point, end point) of the main accent's stressed syllable to the end of its word. It starts `lead`
    points early, because the model sounds a vowel a little before its token."""
    v, (w0, w1) = _nucleus(chars, s, emph_j)
    return max(fr(w0)[0], fr(v)[0] - Pp['lead']), fr(w1 - 1)[1]


def _land(f, chars, fr, s, Pp, aud, end_st, fall_min, start=None, p_start=None):
    """Glide down over the audible points from `start` (the last stressed syllable) to the sentence's last audible
    point: from p_start (else the top of the first three) to end_st st under the sentence's median, at least
    fall_min st, never under the floor. A point over the glide is pulled onto it by the end (up to `wiggle` st over
    it early on); one under it keeps the model's own pitch, so the glide never lifts a low point ("caught him" got
    a bump on "-t h" when it did). After the accent's top nothing climbs more than 0.5 st. Points that are not
    heard keep no higher than the last one heard."""
    a, b = _span(fr, s)
    m = aud[a:b] & (f[a:b] > 60)
    if m.sum() < 4:
        return
    med = float(np.median(f[a:b][m]))
    floor = max(Pp['floor_hz'], med * 2 ** (-Pp['floor_st'] / 12))
    if start is None:
        start = _syllable(chars, fr, s, Pp)[0]
    V = np.array([k for k in range(start, b) if aud[k] and f[k] > 60], int)
    if len(V) < 2:
        return
    p0 = float(p_start if p_start is not None else f[V[:3]].max())
    end = min(p0, max(floor, min(p0 * 2 ** (-fall_min / 12), med * 2 ** (-end_st / 12))))
    u = np.arange(len(V)) / (len(V) - 1)
    tgt = np.exp(np.log(p0) + (np.log(end) - np.log(p0)) * (1 - (1 - u) ** 1.8))
    cur = f[V]
    up = np.minimum(_st(cur, tgt), Pp['wiggle'] * (1 - u) ** 1.5)
    new = np.where(cur > tgt, tgt * 2 ** (up / 12), cur)          # over the glide: pulled onto it by the end; under
    ipk = int(np.argmax(new[:6]))                                  # it: the model's own, a deeper fall is fine
    lo = new[ipk]
    for i in range(ipk + 1, len(new)):                             # and after the accent's top it never climbs
        new[i] = min(new[i], lo * 2 ** (0.5 / 12))
        lo = min(lo, new[i])
    f[V] = new
    last = p0
    for k in range(start, b):
        if f[k] > 30:
            if aud[k]:
                last = f[k]
            else:
                f[k] = min(f[k], last)


def _accent(f, chars, fr, s, Pp, aud, emph_j=None):
    """An exclamation: the sentence lifted a little (lift / lift_narr), then high at once on the audible start of
    the accented syllable (its own pitch + peak st, and at least peak_over st over the sentence's 85th percentile,
    capped at peak_cap over its median) and straight down from there (_land from the peak)."""
    a, b = _span(fr, s)
    q = s['quoted']
    lift = Pp['lift'] if q else Pp['lift_narr']
    peak, over = (Pp['peak'], Pp['peak_over']) if q else (Pp['peak_narr'], Pp['peak_over_narr'])
    seg = f[a:b]
    m = aud[a:b] & (seg > 60)
    if m.sum() < 4:
        return
    f[a:b] = np.where(seg > 30, seg * 2 ** (lift / 12), seg)
    voiced = f[a:b][m]
    k0, k1 = _syllable(chars, fr, s, Pp, emph_j)
    W = [k for k in range(k0, k1) if aud[k] and f[k] > 60]
    if len(W) < 2:
        _land(f, chars, fr, s, Pp, aud, Pp['land_ex'], Pp['fall_ex'])
        return
    pk = W[1] if len(W) >= 4 else W[0]
    pk_f = max(float(np.median(f[W[:3]])) * 2 ** (peak / 12), np.percentile(voiced, 85) * 2 ** (over / 12))
    pk_f = min(pk_f, float(np.median(voiced)) * 2 ** (Pp['peak_cap'] / 12))
    for k in range(max(a, pk - 3), pk):                          # a quick step up into it, no scoop from the floor
        if f[k] > 30:
            u = (k - (pk - 4)) / 4
            st0 = max(f[k], pk_f * 2 ** (-4 / 12))
            f[k] = np.exp(np.log(st0) + (np.log(pk_f) - np.log(st0)) * u)
    _land(f, chars, fr, s, Pp, aud, Pp['land_ex'], Pp['fall_ex'], start=pk, p_start=pk_f)


def _comma_caps(f, chars, fr, pz, Pp):
    """The word before each comma pause: after its stressed syllable (else its start), at most comma_rise st over
    where that syllable starts, and at most comma_rise st over its lowest point so far."""
    for j in pz:
        if chars[j] not in ',;:—':
            continue
        w0 = j
        while w0 > 0 and chars[w0 - 1] not in ' “”':
            w0 -= 1
        v = next((k for k in range(w0, j) if chars[k] in 'ˈˌ'), w0)
        r0, b = max(fr(w0)[0], fr(v)[0] - Pp['lead']), fr(j)[1]     # through the comma: _silence fades the vowel there
        idx = np.nonzero(f[r0:b] > 60)[0]
        if len(idx) < 3:
            continue
        cap = np.median(f[r0 + idx[:3]]) * 2 ** (Pp['comma_rise'] / 12)
        low = np.inf
        for k in range(r0, b):                     # nor more than comma_rise st out of a dip ("col-OR,")
            if f[k] > 60:
                f[k] = min(f[k], cap, low * 2 ** (Pp['comma_rise'] / 12))
                low = min(low, f[k])


def _floor(f, nn, fr, s, Pp):
    """No voiced pitch under the floor: a low point with the voice still strong goes up to it, one in a fading tail
    (energy under tail_n) turns to breath. Points under 30 Hz are the model's unvoiced sounds and stay unvoiced."""
    a, b = _span(fr, s)
    seg = f[a:b]
    vs = seg[seg > 60]
    if len(vs) < 6:
        return
    floor = max(Pp['floor_hz'], np.median(vs) * 2 ** (-Pp['floor_st'] / 12))
    low = (seg > 30) & (seg < floor)
    f[a:b] = np.where(low & (nn[a:b] >= Pp['tail_n']), floor, np.where(low, 0.0, seg))


def delivery(text, chars, toks, sty, speed, P, commas=None, emph=None):
    """voice.delivery with every ending landed low on the points you can hear (see the module docstring)."""
    Pp = dict(P)
    sh = Pp.get('shift', 0.0)
    Pp['floor_hz'] = Pp['floor_hz'] * 2 ** (-sh / 12)          # the floor is set after the shift: work before it
    kd, kf = voice._variant('kd'), voice._variant('kf')
    T = np.array([[0, *toks, 0]], np.int64)
    sp = np.array([speed], np.float32)
    S, pz, kinds = voice._plan(text, chars, Pp, commas)
    emph_j = None
    if emph is not None:
        starts = [j for j, c in enumerate(chars) if c not in ' “”' and (j == 0 or chars[j - 1] in ' “')]
        emph_j = starts[emph] if emph < len(starts) else None
    run = lambda d: dict(zip([o.name for o in kd.get_outputs()], kd.run(None, dict(tokens=T, style=sty, speed=sp,
                                                                                    dur_in=d))))
    d0 = run(np.ones((1, T.shape[1]), np.float32))['dur_out'].astype(np.float32)
    d = d0.copy().ravel()
    for j, sec in pz.items():
        d[j + 1] = max(d[j + 1], 1 + round(sec / voice.HOP))
        v = voice._onset_vowel(chars, j)
        if v is not None and d[v + 1] <= 2 and chars[v - 1] not in 'ˈˌ':
            d[v + 1] += 1
    for s, kind in zip(S, kinds):
        if kind == 'q':
            v, _ = voice._stressed(chars, s)
            d[v + 2 if chars[v] in 'ˈˌ' else v + 1] += Pp['q_len']
    d = d.reshape(d0.shape).astype(np.float32)
    r = run(d)
    fr = voice._frames(d)
    f, nn = r['f0_out'].copy().ravel(), r['n_out'].copy().ravel()
    voice._silence(f, nn, fr, pz, chars)
    feeds = lambda f: dict(tokens=T, style=sty, speed=sp, dur_in=d, f0_in=f.reshape(r['f0_out'].shape).astype(np.float32),
                           n_in=nn.reshape(r['n_out'].shape))
    aud = _audible(kf, feeds(f), len(f))
    _comma_caps(f, chars, fr, pz, Pp)
    for i, (s, kind) in enumerate(zip(S, kinds)):
        ej = emph_j if emph_j is not None and s['j0'] <= emph_j < s['j1'] else None
        if kind == 'q':
            voice._rise(f, nn, chars, fr, s, Pp)
            continue
        if kind == '!':
            _accent(f, chars, fr, s, Pp, aud, ej)
        elif kind == '.':
            _land(f, chars, fr, s, Pp, aud, Pp['land_st'], Pp['fall_min'])
        elif i == len(S) - 1:
            _land(f, chars, fr, s, Pp, aud, Pp['comma_st'], Pp['comma_fall'])
        _floor(f, nn, fr, s, Pp)
    if sh:
        f = np.where(f > 30, f * 2 ** (sh / 12), f)
    return kf.run(None, feeds(f))[0].ravel(), d


def use(**kw):
    """Switch voice.delivery to this one (P updated by kw) and keep its line cache apart from the kit's."""
    P.update(kw)
    voice.delivery = delivery
    voice.DELIVERY_REV = 'd5-' + REV
    return P
