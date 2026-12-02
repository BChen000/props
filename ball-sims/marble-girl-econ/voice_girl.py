"""voice_girl: the marble girl's voice, Kokoro v1.0 (full precision, misaki phonemes) through
../../stickman-stories/ballhead-toon/voice.py, with every phoneme timed so animate.py can move her mouth.

  python voice_girl.py              -> build/voice/narration.wav (48 kHz), build/voice/timeline.json
Each line is spoken on its own (delivery: real comma pauses, rising yes/no questions, exclamations), then the lines
are joined with their gaps. timeline.json: duration, lines [{i, text, start, end, phonemes: [[ph, t0, t1], ...]}].
"""
import hashlib
import json
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'stickman-stories', 'ballhead-toon'))
import voice as V  # noqa: E402

VOICE = os.environ.get('GIRL_VOICE', 'af_heart:0.75+af_bella:0.25')
SPEED = float(os.environ.get('GIRL_SPEED', '1.0'))
OUT = os.path.join(HERE, 'build', 'voice')


def say_ph(text, v=VOICE, speed=SPEED, prosody=V.PROSODY):
    """(audio 24 kHz, [(phoneme char, t0, t1)]) for one line; times in the trimmed audio."""
    k = V.kokoro()
    text, emph = V.parse_emph(text)
    ps = ' '.join(V.phonemes(text).split())
    vocab = k.tokenizer.vocab
    chars = [c for c in ps if c in vocab]
    toks = [vocab[c] for c in chars]
    sty = k._style_for(V.style(v), len(toks))
    if prosody is None:
        audio, dur = k._infer(toks, sty, speed)
    else:
        audio, dur = V.delivery(text, chars, toks, sty, speed, prosody, None, emph)
    audio = np.asarray(audio, np.float32)
    edges = np.r_[0.0, np.cumsum(np.asarray(dur, np.float64).ravel())]
    edges = edges * len(audio) / edges[-1] / V.SR
    env = np.abs(audio)
    idx = np.nonzero(env > max(env.max() * V.TRIM_REL, 1e-4))[0]
    m = int(V.TRIM_MARGIN * V.SR)
    a0, a1 = (max(idx[0] - m, 0), min(idx[-1] + m, len(audio))) if len(idx) else (0, len(audio))
    out = []
    for j, c in enumerate(chars):
        t0, t1 = edges[j + 1] - a0 / V.SR, edges[j + 2] - a0 / V.SR
        out.append((c, float(max(0.0, t0)), float(min(t1, (a1 - a0) / V.SR))))
    return audio[a0:a1], out


def narrate(lines, out_dir=OUT, v=VOICE, speed=SPEED, lead=0.35):
    """lines: [(text, dict(gap=..., speed=...)), ...] -> timeline dict (and narration.wav in out_dir)."""
    os.makedirs(os.path.join(out_dir, 'lines'), exist_ok=True)
    parts = [np.zeros(int(lead * V.SR), np.float32)]
    t = lead
    tl = []
    for i, (text, opt) in enumerate(lines):
        spd = opt.get('speed', speed)
        tag = hashlib.sha1(f'{text}|{v}|{spd}|{V.DELIVERY_REV}|ph'.encode()).hexdigest()[:10]
        cache = os.path.join(out_dir, 'lines', f'l{i:02d}_{tag}')
        if os.path.exists(cache + '.wav'):
            a, _ = sf.read(cache + '.wav', dtype='float32')
            ph = json.load(open(cache + '.json'))
        else:
            a, ph = say_ph(text, v, spd)
            sf.write(cache + '.wav', a, V.SR, subtype='FLOAT')
            json.dump(ph, open(cache + '.json', 'w'))
        d = len(a) / V.SR
        tl.append(dict(i=i, text=text, start=round(t, 4), end=round(t + d, 4),
                       phonemes=[[c, round(t + t0, 4), round(t + t1, 4)] for c, t0, t1 in ph]))
        gap = opt.get('gap', 0.32)
        parts += [a, np.zeros(int(gap * V.SR), np.float32)]
        t += d + gap
        print(f'{i:2d} {d:5.2f}s  {text}', flush=True)
    full = np.concatenate(parts).astype(np.float32)
    out = V.polish_vo(full, f0=V.median_f0(full, V.SR), **V.POLISH)
    sf.write(os.path.join(out_dir, 'narration.wav'), out, V.OUT_SR, subtype='FLOAT')
    tl = dict(duration=round(len(out) / V.OUT_SR, 3), voice=v, speed=speed, lines=tl)
    json.dump(tl, open(os.path.join(out_dir, 'timeline.json'), 'w'), indent=1)
    print(f'TOTAL {tl["duration"]:.2f} s')
    return tl


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    from episode import LINES
    narrate(LINES)
