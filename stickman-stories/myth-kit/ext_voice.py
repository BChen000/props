"""ext_voice: an outside narration (GJ's ElevenLabs reads, Dec 5 2026) in place of ../ballhead-toon/voice.py.

  tl = ext_voice.narrate(story, out_dir, 'narration.mp3')

Writes out_dir/narration.wav (48 kHz mono float) and returns the same timeline voice.narrate does: each STORY line's
start/end and its caption words timed by the Zipformer recognizer (kids-songs/shorts-studio/models), matched to the
caption words in order, so captions follow the real read.
"""
import difflib
import json
import os
import re
import subprocess

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ZF = os.path.join(HERE, '..', '..', 'kids-songs', 'shorts-studio', 'models', 'sherpa-onnx-zipformer-en-2023-06-26')


def _norm(w):
    return re.sub(r"[^a-z0-9]", '', w.lower())


def recognize(path):
    import sherpa_onnx
    r = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=os.path.join(ZF, 'encoder-epoch-99-avg-1.int8.onnx'), decoder=os.path.join(ZF, 'decoder-epoch-99-avg-1.onnx'),
        joiner=os.path.join(ZF, 'joiner-epoch-99-avg-1.int8.onnx'), tokens=os.path.join(ZF, 'tokens.txt'), num_threads=2)
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ar', '16000', '-ac', '1', '-f', 'f32le', '-'],
                                     capture_output=True, check=True).stdout, np.float32)
    s = r.create_stream()
    s.accept_waveform(16000, a)
    r.decode_stream(s)
    W = []
    for tok, t in zip(s.result.tokens, s.result.timestamps):
        if tok[:1] in ' ▁' or not W:
            W.append([tok.strip(' ▁'), float(t), float(t)])
        else:
            W[-1][0] += tok
            W[-1][2] = float(t)
    for k, w in enumerate(W):
        nxt = W[k + 1][1] if k + 1 < len(W) else w[2] + 0.4
        w[2] = min(w[2] + 0.22, nxt - 0.02)
    return W


def narrate(story, out_dir, src):
    os.makedirs(out_dir, exist_ok=True)
    wav = os.path.join(out_dir, 'narration.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ar', '48000', '-ac', '1', '-c:a', 'pcm_f32le', wav],
                   check=True)
    dur = sf.info(wav).duration
    cache = os.path.join(out_dir, 'asr.json')
    if os.path.exists(cache) and json.load(open(cache)).get('src') == os.path.getmtime(src):
        W = json.load(open(cache))['words']
    else:
        W = recognize(src)
        json.dump(dict(src=os.path.getmtime(src), words=W), open(cache, 'w'))
    cap = [(i, w) for i, ln in enumerate(story['lines']) for w in ln[1].split()]
    a, b = [_norm(w) for _, w in cap], [_norm(w[0]) for w in W]
    t = [None] * len(cap)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        tag, i1, i2, j1, j2 = blk
        if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
            for k in range(i2 - i1):
                t[i1 + k] = (W[j1 + k][1], W[j1 + k][2])
        elif tag == 'replace' and j2 > j1:          # spread the heard words' span over the caption words
            s0, s1 = W[j1][1], W[j2 - 1][2]
            n = i2 - i1
            for k in range(n):
                t[i1 + k] = (s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n)
    for k in range(len(t)):                          # any caption word not heard: between its neighbours
        if t[k] is None:
            p = t[k - 1][1] if k and t[k - 1] else 0.0
            q = next((t[j][0] for j in range(k + 1, len(t)) if t[j]), dur)
            t[k] = (p, max(p + 0.05, min(q, p + 0.3)))
    lines = []
    for i, ln in enumerate(story['lines']):
        ws = [(w, *t[k]) for k, (j, w) in enumerate(cap) if j == i]
        lines.append({'i': i, 'scene': ln[0], 'text': ln[1], 'start': round(ws[0][1], 3), 'end': round(ws[-1][2], 3),
                      'words': [[w, round(s, 3), round(e, 3)] for w, s, e in ws]})
    for k in range(len(lines) - 1):                  # each line runs until the next one starts
        lines[k]['end'] = max(lines[k]['end'], lines[k]['end'])
    tl = {'duration': round(dur + 0.6, 3), 'lines': lines, 'hook': story['hook'], 'name': story['name'],
          'voice': dict(voice='elevenlabs', src=os.path.basename(src))}
    if dur + 0.6 > dur:                              # a short tail of silence after the last word
        a_, sr = sf.read(wav, dtype='float32')
        sf.write(wav, np.concatenate([a_, np.zeros(int(0.6 * sr), np.float32)]), sr, subtype='FLOAT')
    json.dump(tl, open(os.path.join(out_dir, 'timeline.json'), 'w'), indent=1)
    for ln in lines:
        print(f"{ln['i']:2d} {ln['start']:6.2f}-{ln['end']:6.2f}  {ln['text']}")
    return tl
