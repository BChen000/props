"""voice: the ball-head narrator. Kokoro v1.0 at full precision (not the int8 model), fed misaki phonemes (the G2P
Kokoro was trained with, instead of raw espeak), a blend of two voices, whole sentences spoken in one go and cut back
into caption lines between their words (Kokoro's own phoneme durations, exposed from the ONNX graph, time every
word), then a voice-over polish at 48 kHz.

GJ picked the blend am_eric 50% + am_fenrir 50% at speed 1.11 on Dec 1 2026 ("B: livelier blend") over plain am_eric:
the blend sits near the reference's pitch (~160 Hz against ~173 Hz) and moves through ~11 semitones like the reference
(~12) instead of am_eric's ~9, at ~205 words a minute.

  import voice
  tl = voice.narrate(story, out_dir, voice='am_eric:0.5+am_fenrir:0.5', speed=1.11, gaps=GAPS)
      -> out_dir/narration.wav (48 kHz mono float), timeline.json, lines/ (one cached wav per sentence)
  python voice.py --say "He rips off the blanket." [--voice am_fenrir] [--speed 1.17]   -> out/say.wav

A story is the Story Time dict: name, hook, lines of (scene, caption), (scene, caption, what to say) or (scene,
caption, what to say, dict(speed=...)) for a line spoken at its own speed (castle-bees' 'Now!' at 0.9). Lines that
don't end a sentence (no . ? ! or ... at the end) are spoken together with the lines after them, then cut between the
last word of one and the first of the next; each line also gets its words' times (timeline 'words'), which
words.py uses for the captions. Voices: a name, a blend 'a:0.6+b:0.4', or
'timbre|prosody' (the first voice's decoder half with the second's prosody half). Models: python get_voice.py.
"""
import argparse
import hashlib
import json
import os
import re

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------- settings
VOICE, SPEED = 'am_eric:0.5+am_fenrir:0.5', 1.11
MODEL, VOICES_BIN = 'kokoro-v1.0.onnx', 'voices-v1.0.bin'
SR, OUT_SR = 24000, 48000
GAPS = dict(LEAD_IN=0.12, GAP_LAST=1.3, GAP_ELLIPSIS=0.3, GAP_SHORT_SENTENCE=0.24, GAP_SENTENCE=0.18, GAP_CLAUSE=0.06)
TRIM_REL, TRIM_MARGIN = 0.02, 0.015       # trim below 2 % of a sentence's peak, keep 15 ms either side
PAUSE_DB, PAUSE_MIN = -35.0, 0.05         # fallback split: a pause is 50 ms+ below -35 dB re the sentence's peak
POLISH = dict(lufs=-16.0, sib_mean=-17.5, sib_peak=-6.0)   # loudness; 4.5-10 kHz band re loudness (mean, peaks)


def model_dir():
    for d in (os.environ.get('KOKORO_DIR', ''), os.path.join(HERE, 'models'), '/home/claude/models/kokoro',
              os.path.join(HERE, '..', '..', 'animal-docs', 'wildlore-narrator', 'models')):
        if d and os.path.exists(os.path.join(d, MODEL)) and os.path.exists(os.path.join(d, VOICES_BIN)):
            return d
    raise SystemExit(f'{MODEL} not found: run python get_voice.py (or set KOKORO_DIR)')


_K, _G = None, None


def kokoro():
    """kokoro_onnx on the full-precision model, with the duration predictor's output (/encoder/Clip, frames per
    phoneme) exposed as an extra graph output named 'duration', so every phoneme can be placed in time."""
    global _K
    if _K is None:
        import onnx
        import onnxruntime as ort
        from kokoro_onnx import Kokoro
        d = model_dir()
        m = onnx.load(os.path.join(d, MODEL))
        if 'duration' not in {o.name for o in m.graph.output}:
            m.graph.node.append(onnx.helper.make_node('Identity', ['/encoder/Clip_output_0'], ['duration']))
            m.graph.output.append(onnx.helper.make_tensor_value_info('duration', onnx.TensorProto.FLOAT, None))
        opt = ort.SessionOptions()
        opt.intra_op_num_threads = os.cpu_count() or 2
        sess = ort.InferenceSession(m.SerializeToString(), opt, providers=['CPUExecutionProvider'])
        sess._model_path = os.path.join(d, MODEL)          # kokoro_onnx only checks that this file exists
        _K = Kokoro.from_session(sess, os.path.join(d, VOICES_BIN))
    return _K


def g2p():
    """misaki's American English G2P (spaCy en_core_web_sm), with espeak-ng from espeakng_loader for unknown words."""
    global _G
    if _G is None:
        import espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        if hasattr(EspeakWrapper, 'set_data_path'):
            EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        os.environ.setdefault('ESPEAK_DATA_PATH', espeakng_loader.get_data_path())
        from misaki import en, espeak
        _G = en.G2P(trf=False, british=False, fallback=espeak.EspeakFallback(british=False))
    return _G


def phonemes(text):
    return g2p()(text.replace('“', '"').replace('”', '"'))[0]


def style(v):
    """A voice name, a blend 'a:0.6+b:0.4' (weights renormalised), or 'timbre|prosody'."""
    k = kokoro()
    if '|' in v:
        a, b = (style(p) for p in v.split('|'))
        return np.concatenate([a[..., :128], b[..., 128:]], axis=-1).astype(np.float32)
    if '+' not in v and ':' not in v:
        return k.voices[v]
    parts = [p.split(':') for p in v.split('+')]
    w = np.array([float(p[1]) if len(p) > 1 else 1.0 for p in parts])
    w = w / w.sum()
    return sum(wi * k.voices[p[0]] for wi, p in zip(w, parts)).astype(np.float32)


def trim(a):
    env = np.abs(a)
    thr = max(env.max() * TRIM_REL, 1e-4)
    idx = np.nonzero(env > thr)[0]
    if len(idx) == 0:
        return a
    m = int(TRIM_MARGIN * SR)
    return a[max(idx[0] - m, 0):min(idx[-1] + m, len(a))]


def say(text, v=VOICE, speed=SPEED):
    return say_timed(text, v, speed)[0]


def say_timed(text, v=VOICE, speed=SPEED):
    """(trimmed audio at 24 kHz, words) for one sentence: words are (phonemes, start s, end s) in the trimmed audio,
    one per space-separated phoneme word, with trailing punctuation (whose duration is the pause) left out."""
    k = kokoro()
    ps = ' '.join(phonemes(text).split())
    vocab = k.tokenizer.vocab
    chars = [c for c in ps if c in vocab]
    toks = [vocab[c] for c in chars]
    sty = style(v)
    audio, dur = k._infer(toks, k._style_for(sty, len(toks)), speed)
    audio = np.asarray(audio, np.float32)
    edges = np.r_[0.0, np.cumsum(np.asarray(dur, np.float64).ravel())]
    edges = edges * len(audio) / edges[-1] / SR               # token i (0 = start pad) spans edges[i]..edges[i+1]
    env = np.abs(audio)
    idx = np.nonzero(env > max(env.max() * TRIM_REL, 1e-4))[0]
    m = int(TRIM_MARGIN * SR)
    a0, a1 = (max(idx[0] - m, 0), min(idx[-1] + m, len(audio))) if len(idx) else (0, len(audio))
    words, cur = [], None
    for j, c in enumerate(chars):
        t0, t1 = edges[j + 1] - a0 / SR, edges[j + 2] - a0 / SR
        if c == ' ':
            cur = None
            continue
        if cur is None:
            cur = [c, t0, t1, t1]
            words.append(cur)
        else:
            cur[0] += c
            cur[2] = t1
        if c not in ',.!?;:—…"“”':
            cur[3] = t1                                         # end of the last sounding phoneme
    words = [(w, float(max(0.0, s0)), float(min(e_, (a1 - a0) / SR))) for w, s0, _, e_ in words]   # plain floats:
    # numpy's round() differs from Python's at .5, so cached (JSON) and fresh word times must be the same type
    return audio[a0:a1], words


# --------------------------------------------------------------------------- lines and sentences
def spoken(line):
    """What is said for a line: the third field if given, curly quotes straightened. It may hold misaki markup:
    [close](/klˈOs/) forces a pronunciation (see HETERONYMS)."""
    txt = line[2] if len(line) > 2 else line[1]
    return txt.replace('“', '"').replace('”', '"').strip()


def plain(text):
    """Spoken text without misaki markup ([close](/klˈOs/) -> close), for transcripts and checks."""
    return re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)


def opts(line):
    """A line's own settings: dict(speed=..., gap=...) as its fourth field. gap (seconds of silence after the
    line) also ends its sentence group, so a dramatic pause can split one sentence in two."""
    return line[3] if len(line) > 3 and isinstance(line[3], dict) else {}


def ends_sentence(cap):
    s = cap.rstrip('”"\' ').rstrip()
    return s.endswith(('.', '?', '!', '...', '…'))


def sentences(lines):
    """Lists of line indices spoken in one go: a line that doesn't end a sentence runs on into the next."""
    groups, cur = [], []
    for i, ln in enumerate(lines):
        cur.append(i)
        if ends_sentence(ln[1]) or 'gap' in opts(ln) or i == len(lines) - 1:
            groups.append(cur)
            cur = []
    return groups


def gap_after(cap, last, g):
    if last:
        return g['GAP_LAST']
    s = cap.rstrip('”"').rstrip()
    if s.endswith('...'):
        return g['GAP_ELLIPSIS']
    if s.endswith(('.', '?', '!')):
        return g['GAP_SHORT_SENTENCE'] if len(s.split()) <= 2 else g['GAP_SENTENCE']
    return g['GAP_CLAUSE']


def _nph(text):
    return len(re.sub(r"[ˈˌ\s“”\"',.!?;:—…-]", '', phonemes(text)))


def pauses(a, sr=SR):
    """(start, end) seconds of every pause inside a trimmed sentence."""
    n = int(0.01 * sr)
    e = 10 * np.log10((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-12)
    quiet = e < e.max() + PAUSE_DB
    runs, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * 0.01 >= PAUSE_MIN and i > 0 and j < len(quiet):
                runs.append((i * 0.01, j * 0.01))
            i = j
        else:
            i += 1
    return runs


def split_by_pauses(a, texts):
    """Where each line of a sentence ends and the next begins: the pause nearest each line's phoneme share."""
    if len(texts) == 1:
        return []
    dur = len(a) / SR
    w = [_nph(t) for t in texts]
    runs, used, cuts, acc = pauses(a), set(), [], 0
    for k in range(len(texts) - 1):
        acc += w[k]
        want = dur * acc / sum(w)
        lo = cuts[-1][1] if cuts else 0.0
        cands = [(abs((r0 + r1) / 2 - want), i) for i, (r0, r1) in enumerate(runs) if i not in used and r0 > lo]
        if cands and min(cands)[0] < 0.6:
            i = min(cands)[1]
            used.add(i)
            cuts.append(runs[i])
        else:                                    # no pause: cut at the quietest 30 ms near the expected time
            n = int(0.03 * SR)
            c0, c1 = int(max(want - 0.25, lo) * SR), int(min(want + 0.25, dur) * SR)
            e = [np.sum(a[s:s + n] ** 2) for s in range(c0, max(c0 + 1, c1 - n), int(0.005 * SR))]
            s = (c0 + int(np.argmin(e)) * int(0.005 * SR)) / SR
            cuts.append((s, s + 0.03))
    return cuts


def split_points(a, texts, words):
    """Line breaks inside a sentence from the model's own phoneme timings: each line is phonemized alone to count its
    words, and the break falls between the last word of one line and the first of the next. Falls back to the pauses
    when the counts don't add up."""
    if len(texts) == 1:
        return []
    n = [len(phonemes(t).split()) for t in texts]
    if sum(n) != len(words):
        return split_by_pauses(a, texts)
    cuts, acc = [], 0
    for k in range(len(texts) - 1):
        acc += n[k]
        cuts.append((words[acc - 1][2], words[acc][1]))
    return cuts


# English words spelled alike but said two ways. misaki picks by spaCy's part-of-speech tag, which can be wrong
# ("with the enemy that close" came out as the verb, klˈOz). Every one in a script is listed in out/pronunciation.txt
# with the tag and phonemes it got; force the right one with markup: [close](/klˈOs/).
HETERONYMS = {
    'close', 'closer', 'closes', 'lead', 'leads', 'live', 'lives', 'read', 'tear', 'tears', 'wind', 'winds', 'wound',
    'bow', 'bows', 'row', 'rows', 'sow', 'bass', 'dove', 'does', 'minute', 'object', 'objects', 'present', 'presents',
    'record', 'records', 'content', 'desert', 'deserts', 'refuse', 'use', 'uses', 'used', 'house', 'houses', 'excuse',
    'project', 'produce', 'permit', 'conduct', 'contract', 'subject', 'upset', 'invalid', 'separate', 'estimate',
    'graduate', 'alternate', 'moderate', 'associate', 'attribute', 'combat', 'compound', 'conflict', 'console',
    'convict', 'digest', 'entrance', 'insult', 'perfect', 'polish', 'protest', 'rebel', 'recall', 'reject', 'resume',
    'sewer', 'axes', 'bases', 'buffet', 'number', 'tower', 'wicked', 'aged', 'blessed', 'learned', 'crooked', 'rugged',
    'abuse', 'address', 'advocate', 'appropriate', 'august', 'coax', 'collect', 'compact', 'complex', 'conscript',
    'converse', 'decrease', 'defect', 'deliberate', 'discount', 'elaborate', 'escort', 'exploit', 'export', 'import',
    'increase', 'insert', 'intimate', 'mobile', 'mouth', 'pasty', 'present', 'primer', 'proceeds', 'putting', 'refund',
    'relay', 'segment', 'slough', 'suspect', 'survey', 'torment', 'transport', 'unionized', 'wound', 'console',
}


def pronunciation_report(story):
    """(line index, word, part-of-speech tag, phonemes) for every heteronym in the story, as spoken."""
    out = []
    lines = story['lines']
    for grp in sentences(lines):
        text = ' '.join(spoken(lines[i]) for i in grp)
        _, toks = g2p()(text)
        words = [t for t in toks if re.search(r'[A-Za-z0-9]', t.text)]
        k = 0
        for i in grp:
            n = len([w for w in plain(spoken(lines[i])).split() if re.search(r'[A-Za-z0-9]', w)])
            for t in words[k:k + n]:
                if t.text.lower().strip('.,!?;:"\'…') in HETERONYMS:
                    out.append((i, t.text, t.tag, t.phonemes))
            k += n
    return out


# --------------------------------------------------------------------------- the narration
def narrate(story, out_dir, voice=VOICE, speed=SPEED, gaps=None, polish=True, log=print):
    """Speaks the story a sentence at a time (reusing out_dir/lines/ when text, voice, speed and model match), cuts
    the sentences back into lines and writes out_dir/narration.wav (48 kHz mono float, polished) and timeline.json:
    each line's start/end is its sound (lines of one sentence meet between their words) and its 'words' are
    [caption word, start, end] from the model's phoneme durations."""
    g = dict(GAPS, **(gaps or {}))
    os.makedirs(os.path.join(out_dir, 'lines'), exist_ok=True)
    lines = story['lines']
    parts, timeline, t = [np.zeros(int(g['LEAD_IN'] * SR), np.float32)], [], g['LEAD_IN']
    for gi, grp in enumerate(sentences(lines)):
        texts = [spoken(lines[i]) for i in grp]
        text = ' '.join(texts)
        spd = opts(lines[grp[-1]]).get('speed', speed)    # a line's own speed, e.g. a slower shouted 'Now!'
        tag = hashlib.sha1(f'{text}|{voice}|{spd}|{MODEL}|misaki|timed'.encode()).hexdigest()[:8]
        cache = os.path.join(out_dir, 'lines', f's{gi:02d}_{tag}.wav')
        if os.path.exists(cache) and os.path.exists(cache[:-4] + '.json'):
            a, _ = sf.read(cache, dtype='float32')
            words = [tuple(w) for w in json.load(open(cache[:-4] + '.json'))]
        else:
            a, words = say_timed(text, voice, spd)
            sf.write(cache, a, SR, subtype='FLOAT')
            json.dump(words, open(cache[:-4] + '.json', 'w'))
        cuts = split_points(a, texts, words)
        edges = [0.0] + [v for c in cuts for v in c] + [len(a) / SR]
        for k, i in enumerate(grp):
            s0, s1 = edges[2 * k], edges[2 * k + 1]
            timeline.append({'i': i, 'scene': lines[i][0], 'text': lines[i][1], 'start': round(t + s0, 3),
                             'end': round(t + s1, 3)})
            ws = [w for w in words if s0 - 1e-3 <= w[1] < s1]
            if len(ws) == len(lines[i][1].split()):          # word times, when phoneme words match caption words
                timeline[-1]['words'] = [[cw, round(t + w[1], 3), round(t + w[2], 3)]
                                         for cw, w in zip(lines[i][1].split(), ws)]
            log(f'{i:2d} {s1 - s0:5.2f}s  {lines[i][1]}')
        d = len(a) / SR
        gap = gap_after(lines[grp[-1]][1], grp[-1] == len(lines) - 1, g)
        gap = opts(lines[grp[-1]]).get('gap', gap)        # a line's own pause after it
        parts += [a, np.zeros(int(gap * SR), np.float32)]
        t += d + gap
    full = np.concatenate(parts).astype(np.float32)
    if polish:
        out = polish_vo(full, f0=median_f0(full, SR), **POLISH)
        sr_out = OUT_SR
    else:
        out, sr_out = full, SR
    sf.write(os.path.join(out_dir, 'narration.wav'), out, sr_out, subtype='FLOAT')
    tl = {'duration': round(len(out) / sr_out, 3), 'lines': timeline, 'hook': story['hook'], 'name': story['name'],
          'voice': dict(voice=voice, speed=speed, model=MODEL, g2p='misaki', polish=bool(polish))}
    json.dump(tl, open(os.path.join(out_dir, 'timeline.json'), 'w'), indent=1)
    log(f'TOTAL {tl["duration"]:.2f} s')
    return tl


# --------------------------------------------------------------------------- polish
def median_f0(x, sr, fmin=60.0, fmax=300.0):
    """Median pitch (Hz) of the loud voiced 40 ms frames, by autocorrelation at 16 kHz."""
    from scipy.signal import resample_poly, butter, sosfilt
    x = sosfilt(butter(4, [50, 1000], 'band', fs=16000, output='sos'), resample_poly(x, 16000, sr))
    n, h, out = 640, 160, []
    for i in range(0, len(x) - n, h):
        fr = x[i:i + n] * np.hanning(n)
        ac = np.correlate(fr, fr, 'full')[n - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        lo, hi = int(16000 / fmax), int(16000 / fmin)
        k = lo + int(np.argmax(ac[lo:hi]))
        out.append((float((fr ** 2).mean()), 16000 / k, ac[k]))
    a = np.array(out)
    v = a[(a[:, 0] > np.percentile(a[:, 0], 60)) & (a[:, 2] > 0.55)]
    return float(np.median(v[:, 1])) if len(v) else None


def polish_vo(a, sr=SR, out_sr=OUT_SR, f0=None, lufs=-16.0, sib_mean=-17.5, sib_peak=-6.0):
    """24 kHz Kokoro -> 48 kHz voice-over: rumble cut (80 Hz), the vocoder's heavy fundamental down 5 dB at f0, a
    little less box (300 Hz) and a little presence (3.5 kHz), ~2:1 compression (2-3 dB on vowels), the 4.5-10 kHz
    band set to sib_mean dB under the loudness on average and de-essed so its 10 ms peaks stay near sib_peak, a touch
    of harmonic air above the model's 12 kHz ceiling, then `lufs` under a -1.5 dBFS look-ahead limiter."""
    import pedalboard as pb
    from scipy.signal import resample_poly
    x = resample_poly(a.astype(np.float64), out_sr // 1000, sr // 1000).astype(np.float32)
    fx = [pb.HighpassFilter(80.0), pb.PeakFilter(300.0, -1.5, 1.0), pb.PeakFilter(3500.0, 2.0, 0.9)]
    if f0:
        fx.append(pb.PeakFilter(float(f0), -5.0, 0.9))
    x = pb.Pedalboard(fx)(x, out_sr)
    x = x * (10 ** (-3 / 20) / (np.abs(x).max() + 1e-9))
    thr = _active_rms_db(x, out_sr) + 4.0
    x = pb.Pedalboard([pb.Compressor(threshold_db=thr, ratio=2.0, attack_ms=5.0, release_ms=120.0)])(x, out_sr)
    m, _ = sib_stats(x, out_sr)
    x = pb.Pedalboard([pb.PeakFilter(7000.0, float(np.clip(sib_mean - m, -8.0, 3.0)), 0.8)])(x, out_sr)
    x = deess(x, out_sr, sib_peak)
    x = x + _air(x, out_sr)
    return loud(x, out_sr, lufs)


def _lufs(x, sr):
    import pyloudnorm as pyln
    return pyln.Meter(sr).integrated_loudness(np.asarray(x, np.float64))


def sib_stats(x, sr):
    """(mean, 99th percentile) of the 4.5-10 kHz band in 10 ms frames of speech, dB re the integrated loudness."""
    from scipy.signal import butter, sosfiltfilt
    L = _lufs(x, sr)
    b = sosfiltfilt(butter(4, [4500.0, 10000.0], 'band', fs=sr, output='sos'), x)
    n = int(0.01 * sr)
    e = 10 * np.log10((b[:len(b) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-12)
    t = 10 * np.log10((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-12)
    act = t > t.max() - 35
    return float(10 * np.log10(np.mean(10 ** (e[act] / 10))) - L), float(np.percentile(e[act], 99) - L)


def _active_rms_db(x, sr, win=0.03):
    n = int(win * sr)
    e = 10 * np.log10((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-12)
    act = e[e > e.max() - 30]
    return float(10 * np.log10(np.mean(10 ** (act / 10))))


def deess(x, sr, peak_db=-6.0, ratio=4.0):
    """Split-band de-esser: 5-10 kHz turned down 4:1 above peak_db re the loudness, 2 ms attack, 40 ms release."""
    from scipy.signal import butter, sosfiltfilt, lfilter
    L = _lufs(x, sr)
    band = sosfiltfilt(butter(4, [5000.0, 10000.0], 'band', fs=sr, output='sos'), x)
    p = band.astype(np.float64) ** 2
    ar = np.exp(-1 / (0.040 * sr))
    from scipy.ndimage import maximum_filter1d
    pk = maximum_filter1d(p, int(0.002 * sr) * 2 + 1)            # ~2 ms attack: follow peaks at once
    env = np.maximum(pk, lfilter([1 - ar], [1, -ar], pk))          # 40 ms release
    lvl = 10 * np.log10(env + 1e-12) - L
    cut = np.clip((lvl - peak_db) * (1 - 1 / ratio), 0, 12)
    return (x - band + band * 10 ** (-cut / 20)).astype(np.float32)


def _air(x, sr, amt_db=-26.0):
    """Soft-clips the 3.5-11 kHz band and keeps only the new harmonics above 11.5 kHz."""
    from scipy.signal import butter, sosfiltfilt
    b = sosfiltfilt(butter(2, [3500.0, 11000.0], 'band', fs=sr, output='sos'), x)
    h = sosfiltfilt(butter(4, 11500.0, 'high', fs=sr, output='sos'), np.tanh(b * 6.0))
    return (h * 10 ** (amt_db / 20) * (np.abs(b).max() / (np.abs(h).max() + 1e-9))).astype(np.float32)


def limit(x, sr, ceil_db=-1.5, look=0.005, release=0.06):
    """Look-ahead peak limiter: only where a sample would pass ceil_db, held over the look-ahead, released smoothly."""
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    from scipy.signal import lfilter
    need = np.minimum(1.0, 10 ** (ceil_db / 20) / (np.abs(x) + 1e-12))
    if need.min() >= 1.0:
        return x
    w = max(3, int(look * sr))
    hold = minimum_filter1d(need, 2 * w + 1)
    a = np.exp(-1 / (release * sr))
    g = np.minimum(1 - lfilter([1 - a], [1, -a], 1 - hold), hold)
    return (x * np.minimum(uniform_filter1d(g, w), 1.0)).astype(np.float32)


def loud(x, sr, lufs, ceil_db=-1.5):
    for _ in range(2):
        x = limit((x * 10 ** ((lufs - _lufs(x, sr)) / 20)).astype(np.float32), sr, ceil_db)
    return x


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--say', required=True)
    ap.add_argument('--voice', default=VOICE)
    ap.add_argument('--speed', type=float, default=SPEED)
    ap.add_argument('--raw', action='store_true', help='skip the polish (24 kHz)')
    a = ap.parse_args()
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    s = say(a.say, a.voice, a.speed)
    path = os.path.join(HERE, 'out', 'say.wav')
    if a.raw:
        sf.write(path, s, SR)
    else:
        sf.write(path, polish_vo(s, f0=median_f0(s, SR)), OUT_SR)
    print(round(len(s) / SR, 2), 's ->', path)


if __name__ == '__main__':
    main()
