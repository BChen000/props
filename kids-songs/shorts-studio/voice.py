"""shorts-studio voice: one narration take per shot, word timings from speech recognition, then short captions.

Kokoro v1.0 (fp32 ONNX) speaks each shot's narration in one take with the voice am_michael at speed 1.04. The take is
trimmed and followed by 0.32 s of silence. The Zipformer recognizer (sherpa-onnx) transcribes it with token times, the
recognized words are aligned to the script with difflib, words it missed get times interpolated between their
neighbours, and captions.py groups the timed words into 1-3 word captions.

  python voice.py STORY.py OUT_DIR             -> OUT_DIR/voice.wav, shots.json, voice.key
  python voice.py STORY.py OUT_DIR --force     -> speak again even if nothing changed
  python voice.py --say "Find the key."        -> out/say.wav, to audition a line

shots.json has one entry per shot: key, dur (seconds, gap included), caps [[start, text]] and words [[start, word]],
with times from the start of the shot. voice.key fingerprints the lines and voice settings: when they haven't changed,
the take is reused and only the captions are redone. Get the models once with python get_models.py.
"""
import argparse
import difflib
import hashlib
import json
import os
import re
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import captions  # noqa: E402
import studio  # noqa: E402

# --------------------------------------------------------------------------- settings
VOICE, SPEED, LANG = 'am_michael', 1.04, 'en-us'
SR = 24000
GAP_END = 0.32                    # silence after each shot's take, seconds
TRIM_TH = 0.008                   # trim each take where it's quieter than this...
TRIM_KEEP = (.02, .06)            # ...keeping 20 ms before the first sound and 60 ms after the last
WORD_LEAD = 0.05                  # words and captions appear this much before the recognized onset
KOKORO = ('kokoro-v1.0.onnx', 'voices-v1.0.bin')
ASR = 'sherpa-onnx-zipformer-en-2023-06-26'
ASR_FILES = dict(encoder='encoder-epoch-99-avg-1.int8.onnx', decoder='decoder-epoch-99-avg-1.onnx',
                 joiner='joiner-epoch-99-avg-1.int8.onnx', tokens='tokens.txt')
ASR_THREADS = 2
KOKORO_DIRS = [os.environ.get('KOKORO_DIR', ''), os.path.join(HERE, 'models'),
               os.path.join(HERE, '..', '..', 'animal-docs', 'wildlore-narrator', 'models'), '/home/claude/models/kokoro']
ASR_DIRS = [os.environ.get('ASR_DIR', ''), os.path.join(HERE, 'models', ASR), os.path.join('/home/claude/models', ASR)]


def find(dirs, files, what):
    for d in dirs:
        if d and all(os.path.exists(os.path.join(d, f)) for f in files):
            return d
    raise SystemExit(f'{what} not found: run python3 {os.path.join(HERE, "get_models.py")}')


def load_tts():
    from kokoro_onnx import Kokoro
    d = find(KOKORO_DIRS, KOKORO, 'Kokoro v1.0 fp32 model (or set KOKORO_DIR)')
    return Kokoro(os.path.join(d, KOKORO[0]), os.path.join(d, KOKORO[1]))


def load_asr():
    import sherpa_onnx
    d = find(ASR_DIRS, ASR_FILES.values(), 'Zipformer recognizer (or set ASR_DIR)')
    m = {k: os.path.join(d, f) for k, f in ASR_FILES.items()}
    return sherpa_onnx.OfflineRecognizer.from_transducer(num_threads=ASR_THREADS, **m)


def trim(a, th=TRIM_TH):
    idx = np.where(np.abs(a) > th)[0]
    if len(idx) == 0:
        return a
    return a[max(0, idx[0] - int(TRIM_KEEP[0] * SR)): idx[-1] + int(TRIM_KEEP[1] * SR)]


def asr_words(rec, a):
    import scipy.signal as ss
    a16 = ss.resample_poly(a, 2, 3).astype(np.float32)  # 24 kHz -> 16 kHz
    st = rec.create_stream()
    st.accept_waveform(16000, a16)
    rec.decode_stream(st)
    r = st.result
    words = []
    for tok, t in zip(r.tokens, r.timestamps):
        if tok.startswith(('▁', ' ')) or not words:
            words.append([tok.replace('▁', '').strip().lower(), t])
        else:
            words[-1][0] += tok.lower()
    return words


def norm(w):
    return re.sub(r"[^a-z0-9']", '', w.lower())


def word_times(line, hyp, dur):
    """Start time of every script word: aligned to the recognized words, the rest interpolated, never decreasing."""
    words = line.split()
    sm = difflib.SequenceMatcher(a=[norm(w) for w in words], b=[h[0] for h in hyp], autojunk=False)
    times = [None] * len(words)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ('equal', 'replace'):
            for k in range(i2 - i1):
                jj = min(j1 + k, j2 - 1) if j2 > j1 else None
                if jj is not None:
                    times[i1 + k] = hyp[jj][1]
    known = [(k, t) for k, t in enumerate(times) if t is not None]
    if not known:
        known = [(0, 0.0)]
    for k in range(len(words)):
        if times[k] is None:
            prev = max([x for x in known if x[0] < k], default=(0, 0.0), key=lambda x: x[0])
            nxt = min([x for x in known if x[0] > k], default=(len(words), dur), key=lambda x: x[0])
            times[k] = prev[1] + (nxt[1] - prev[1]) * (k - prev[0]) / max(1, nxt[0] - prev[0])
    for k in range(1, len(times)):
        times[k] = max(times[k], times[k - 1])
    return words, times


def fingerprint(story):
    return hashlib.sha256(json.dumps([VOICE, SPEED, LANG, SR, GAP_END, TRIM_TH, TRIM_KEEP, WORD_LEAD, KOKORO, ASR,
                                      [list(s[:2]) for s in story.SHOTS]]).encode()).hexdigest()


def speak(story, out_dir, force=False):
    """story.SHOTS = [(narration, shot_key, picture_note), ...] -> out_dir/voice.wav + shots.json; returns the shots."""
    os.makedirs(out_dir, exist_ok=True)
    wav, js, kf = (os.path.join(out_dir, f) for f in ('voice.wav', 'shots.json', 'voice.key'))
    key = fingerprint(story)
    if not force and all(os.path.exists(p) for p in (wav, js, kf)) and open(kf).read() == key:
        shots = json.load(open(js))
        for s in shots:
            s['caps'] = captions.chunk(s['words'])
        json.dump(shots, open(js, 'w'), indent=1)
        print('voice: lines unchanged, reusing', wav, flush=True)
        return shots
    tts, rec = load_tts(), load_asr()
    shots, full, t0 = [], [], 0.0
    for i, (line, key_, _) in enumerate(story.SHOTS):
        a, _sr = tts.create(line, voice=VOICE, speed=SPEED, lang=LANG)
        a = trim(a)
        dur = len(a) / SR
        words, times = word_times(line, asr_words(rec, a), dur)
        seg = np.concatenate([a, np.zeros(int(GAP_END * SR), dtype=a.dtype)])
        full.append(seg)
        sdur = len(seg) / SR
        wl = [[max(0, t - WORD_LEAD), w] for t, w in zip(times, words)]
        shots.append({'key': key_, 'dur': sdur, 'caps': captions.chunk(wl), 'words': wl})
        t0 += sdur
        print(i, key_, round(sdur, 2), ' | '.join(c[1] for c in shots[-1]['caps']), flush=True)
    sf.write(wav, np.concatenate(full), SR)
    json.dump(shots, open(js, 'w'), indent=1)
    open(kf, 'w').write(key)
    print('voice: total', round(t0, 3), 's', flush=True)
    return shots


def say(text, path):
    a, _sr = load_tts().create(text, voice=VOICE, speed=SPEED, lang=LANG)
    a = trim(a)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    sf.write(path, a, SR)
    print('wrote', path, round(len(a) / SR, 2), 's')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('story', nargs='?')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--say')
    a = ap.parse_args()
    if a.say:
        say(a.say, os.path.join(HERE, 'out', 'say.wav'))
    elif a.story and a.out:
        speak(studio.load_module(a.story), a.out, a.force)
    else:
        ap.print_help()
