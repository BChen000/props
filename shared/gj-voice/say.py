"""gj-voice: GJ's Bricksplained narrator, offline. Pocket TTS (Kyutai, int8 ONNX through sherpa-onnx) clones the voice
from a 9-12 s clip of one of GJ's own ElevenLabs reads (refs/), one sentence at a time; then every statement that ends
on a rise is bent down to a fall (GJ: "NEVER end sentences with a HIGHER pitch unless it is a QUESTION"), the
sentences are joined with real pauses and the whole read is levelled to -16 LUFS.
  python get_models.py                                             (once: 98 MB, SHA-256 checked)
  python say.py "Sussy Steve is stuck between two magma blocks."   -> out/say.wav
  python say.py --script ../../blocksplained/monty-hall/script.py -o out/read.wav
      a whole script as one read, like the ElevenLabs file GJ sends: LINES[i][0] is the text, LINES[i][2] (if there)
      the pause after it; SAY respellings apply. Feed it to the prop's narration/place_read.py like his read.
  python say.py --lines lines.txt -o out/read.wav                  (one line per row)
  --ref insider|tax|monty|linked|<any.wav>   whose delivery to clone (default insider: closest to all four reads)
  --seed N       another take (the model samples)
  --takes 3      three takes per sentence, keeping the one closest to GJ's reads (needs get_models.py --check;
                 without those models it keeps the first take that doesn't end on a rise)
  --speed 1.0    --steps 5 (quality/speed)  --no-endings (leave the pitch alone)  --sr 48000
Writes out/<name>.json next to the wav: every sentence's start and end, and whether its ending was bent down."""
import argparse, json, os, re, sys, time, warnings
import numpy as np, soundfile as sf
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# --------------------------------------------------------------------------- settings
MODEL_DIR = os.environ.get('GJ_VOICE_MODELS', os.path.join(HERE, 'models', 'sherpa-onnx-pocket-tts-int8-2026-01-26'))
REF, STEPS, SPEED, SEED, SR_OUT = 'insider', 5, 1.0, 42, 48000
PAUSE = dict(sentence=0.38, line=0.55, comma_split=0.22, lead=0.15, tail=0.4)   # seconds of silence
LUFS = -16.0
FALL = dict(rise_db=0.8, end_floor=-0.5, to_median=-4.0, from_start=-2.5)      # endings: see bend_ending()
RESPELL = {'Blockruh-teez': 'Block-ruh-teez', 'Blockrates': 'Block-ruh-teez'}   # Pocket's best try at "Socrates"
THREADS = int(os.environ.get('GJ_VOICE_THREADS', '2'))
_tts = None


def tts():
    global _tts
    if _tts is None:
        import sherpa_onnx as so
        D = MODEL_DIR + '/'
        if not os.path.exists(D + 'lm_main.int8.onnx'):
            raise SystemExit('Pocket TTS model missing: run python get_models.py (or set GJ_VOICE_MODELS)')
        m = so.OfflineTtsModelConfig()
        m.pocket = so.OfflineTtsPocketModelConfig(
            lm_flow=D + 'lm_flow.int8.onnx', lm_main=D + 'lm_main.int8.onnx', encoder=D + 'encoder.onnx',
            decoder=D + 'decoder.int8.onnx', text_conditioner=D + 'text_conditioner.onnx',
            vocab_json=D + 'vocab.json', token_scores_json=D + 'token_scores.json')
        m.num_threads = THREADS
        _tts = so.OfflineTts(so.OfflineTtsConfig(model=m))
    return _tts


def load_ref(ref):
    p = ref if os.path.exists(ref) else os.path.join(HERE, 'refs', ref + '.flac')
    a, sr = sf.read(p, dtype='float32', always_2d=True)
    return a.mean(1), sr


def synth(text, ref, seed=SEED, speed=SPEED, steps=STEPS):
    import sherpa_onnx as so
    r, rsr = ref
    g = so.GenerationConfig()
    g.reference_audio = r.tolist(); g.reference_sample_rate = rsr
    g.num_steps = steps; g.speed = speed
    g.extra = {'max_reference_audio_len': '12', 'seed': str(seed)}
    a = tts().generate(text, g)
    return trim(np.array(a.samples, dtype=np.float32), a.sample_rate), a.sample_rate


def trim(a, sr=24000, rel=0.02, margin=0.02):
    idx = np.nonzero(np.abs(a) > max(np.abs(a).max() * rel, 1e-4))[0]
    if len(idx) == 0:
        return a
    m = int(margin * sr)
    return a[max(idx[0] - m, 0):min(idx[-1] + m, len(a))]


# --------------------------------------------------------------------------- endings
def _track(x, sr):
    import parselmouth
    p = parselmouth.Sound(x.astype(np.float64), sr).to_pitch_ac(time_step=0.005, pitch_floor=60, pitch_ceiling=400)
    f = p.selected_array['frequency']; t = p.xs()
    v = f > 0
    if v.sum() < 8:
        return t, f, v, 0.0
    med = np.median(f[v])
    return t, f, v & (f > 0.65 * med) & (f < 2.2 * med), med


def _last_word(t, ok):
    idx = np.nonzero(ok)[0]
    segs, s, p = [], idx[0], idx[0]
    for k in idx[1:]:
        if t[k] - t[p] > 0.06:
            segs.append((s, p)); s = k
        p = k
    segs.append((s, p))
    ts, te = t[segs[-1][0]], t[segs[-1][1]]
    if te - ts < 0.12 and len(segs) > 1:
        ts = t[segs[-2][0]]
    return ts, te


def ending(x, sr):
    """(rises?, start st, end st) of the last voiced word, in semitones against the sentence's median."""
    t, f, ok, med = _track(x, sr)
    if med == 0 or ok.sum() < 8:
        return False, 0.0, 0.0
    ts, te = _last_word(t, ok)
    w = (t >= ts) & (t <= te) & ok
    if w.sum() < 4:
        return False, 0.0, 0.0
    st = 12 * np.log2(f[w] / med)
    s0, en = st[:3].mean(), st[-4:].mean()
    return bool(en > s0 + FALL['rise_db'] or en > FALL['end_floor']), float(s0), float(en)


def bend_ending(x, sr):
    """Praat PSOLA on the last word: a small lift, then down to >= 4 st under the median (or 2.5 st under where the
    word starts, whichever is lower), like fix_el_endings.py does for GJ's ElevenLabs reads."""
    import parselmouth
    from parselmouth.praat import call
    t, f, ok, med = _track(x, sr)
    if med == 0 or ok.sum() < 8:
        return x
    ts, te = _last_word(t, ok)
    sel = (t >= ts) & (t <= ts + 0.03) & ok
    if not sel.any():
        return x
    fs = np.median(f[sel])
    tst = 12 * np.log2(min(med * 2 ** (FALL['to_median'] / 12), fs * 2 ** (FALL['from_start'] / 12)) / fs)
    snd = parselmouth.Sound(x.astype(np.float64), sr)
    man = call(snd, 'To Manipulation', 0.005, 60, 400); tier = call(man, 'Extract pitch tier')
    call(tier, 'Remove points between', ts - 0.002, te + 0.25)
    for tt in np.arange(ts, te + 0.011, 0.01):
        u = min(1, (tt - ts) / max(0.06, te - ts))
        g = np.sin(np.pi * u / 0.7) if u < 0.35 else 1.0 + (tst - 1.0) * ((u - 0.35) / 0.65) ** 2 * (3 - 2 * (u - 0.35) / 0.65)
        call(tier, 'Add point', float(tt), float(fs * 2 ** (g / 12)))
    call([tier, man], 'Replace pitch tier')
    res = call(man, 'Get resynthesis (overlap-add)').values[0][:len(x)].astype(np.float32)
    c0 = int(max(0, ts - 0.05) * sr); cf = int(0.02 * sr); r = np.linspace(0, 1, cf)
    out = x.copy()
    out[c0:c0 + cf] = x[c0:c0 + cf] * (1 - r) + res[c0:c0 + cf] * r
    out[c0 + cf:len(res)] = res[c0 + cf:]
    return out


# --------------------------------------------------------------------------- text
def sentences(text):
    """Split into sentences, keeping the end mark. A sentence ending in '?' is a question and may rise."""
    parts = re.findall(r'[^.!?]+(?:[.!?]+|$)', text.strip())
    return [p.strip() for p in parts if p.strip()]


def respell(text, say):
    for a, b in (say or {}).items():
        text = re.sub(r'\b%s\b' % re.escape(a), b, text)
    return text


_judge = None


def judge():
    """Scores a take by how close it sounds to GJ's reads (check_voice.py's two speaker models), or None when those
    models aren't downloaded. The centre of GJ's reads is cached in models/centre.npz."""
    global _judge
    if _judge is None:
        try:
            import check_voice as cv
            cv.extractors()
        except SystemExit:
            _judge = False
            return None
        cache = os.path.join(cv.MODELS, 'centre.npz')
        if os.path.exists(cache):
            z = np.load(cache); C, self_ = [z['c0'], z['c1']], list(z['self'])
        else:
            C, self_, _ = cv.centre(); np.savez(cache, c0=C[0], c1=C[1], self=np.array(self_))
        from scipy.signal import resample_poly

        def f(a, sr):
            x = resample_poly(a, 16000, sr).astype(np.float32)
            return float(np.mean([cv.embed(x, k) @ C[k] / self_[k] for k in range(2)]))
        _judge = f
    return _judge or None


def speak_sentence(s, ref, args):
    """args.takes takes; the kept one is the closest to GJ (when the speaker models are there), a rising statement
    ending counting against it; a question keeps its rise. Then a statement that still rises is bent down."""
    question = s.rstrip().endswith('?')
    J = judge() if args.takes > 1 else None
    best = None
    for k in range(args.takes):
        a, sr = synth(s, ref, args.seed + 1000 * k, args.speed, args.steps)
        rises, s0, en = (False, 0, 0) if question else ending(a, sr)
        score = (J(a, sr) if J else 0.0) - (0.15 if rises else 0.0) - (0.0 if J else en / 100)
        if best is None or score > best[3]:
            best = (a, sr, rises, score)
        if not J and (question or not rises):
            break
    a, sr, rises, _ = best
    bent = False
    if rises and args.endings:
        a = bend_ending(a, sr); bent = True
    return a, sr, bent


def read(lines, ref, args):
    """lines: [(text, pause after)] -> (audio at args.sr, sentence log)."""
    from scipy.signal import resample_poly
    out, log, t = [np.zeros(int(PAUSE['lead'] * args.sr), np.float32)], [], PAUSE['lead']
    for li, (text, pause) in enumerate(lines):
        ss = sentences(text)
        for si, s in enumerate(ss):
            t0 = time.time()
            a, sr, bent = speak_sentence(s, ref, args)
            if sr != args.sr:
                a = resample_poly(a, args.sr, sr).astype(np.float32)
            out.append(a)
            log.append(dict(line=li, text=s, start=round(t, 3), end=round(t + len(a) / args.sr, 3), bent=bent))
            t += len(a) / args.sr
            gap = PAUSE['sentence'] if si < len(ss) - 1 else (pause if pause is not None else PAUSE['line'])
            if li == len(lines) - 1 and si == len(ss) - 1:
                gap = PAUSE['tail']
            out.append(np.zeros(int(gap * args.sr), np.float32)); t += gap
            print(f'{li:02d}.{si} {len(a)/args.sr:5.2f}s {"bent" if bent else "    "} {time.time()-t0:4.1f}s  {s}', flush=True)
    a = np.concatenate(out)
    try:
        import pyloudnorm as pyln
        a = pyln.normalize.loudness(a, pyln.Meter(args.sr).integrated_loudness(a), LUFS)
        a = np.clip(a, -0.99, 0.99).astype(np.float32)
    except ImportError:
        a = (a / max(1e-6, np.abs(a).max()) * 0.8).astype(np.float32)
    return a, log


def load_script(path):
    import importlib.util
    spec = importlib.util.spec_from_file_location('gj_script', path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(mod)
    say = getattr(mod, 'SAY', {})
    return [(respell(L[0], say), L[2] if len(L) > 2 and isinstance(L[2], (int, float)) else None) for L in mod.LINES]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('text', nargs='?')
    ap.add_argument('--script'); ap.add_argument('--lines')
    ap.add_argument('-o', '--out', default=os.path.join(HERE, 'out', 'say.wav'))
    ap.add_argument('--ref', default=REF)
    ap.add_argument('--seed', type=int, default=SEED); ap.add_argument('--takes', type=int, default=1)
    ap.add_argument('--speed', type=float, default=SPEED); ap.add_argument('--steps', type=int, default=STEPS)
    ap.add_argument('--sr', type=int, default=SR_OUT)
    ap.add_argument('--no-endings', dest='endings', action='store_false')
    args = ap.parse_args()
    if args.script:
        lines = load_script(args.script)
    elif args.lines:
        lines = [(l.strip(), None) for l in open(args.lines) if l.strip()]
    elif args.text:
        lines = [(args.text, None)]
    else:
        ap.error('give text, --script or --lines')
    lines = [(respell(t, RESPELL), p) for t, p in lines]
    ref = load_ref(args.ref)
    t0 = time.time()
    a, log = read(lines, ref, args)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    sf.write(args.out, a, args.sr)
    json.dump(dict(ref=args.ref, seed=args.seed, sentences=log), open(os.path.splitext(args.out)[0] + '.json', 'w'), indent=1)
    print(f'wrote {args.out}: {len(a)/args.sr:.1f}s of speech in {time.time()-t0:.0f}s, '
          f'{sum(l["bent"] for l in log)} of {len(log)} endings bent down')


if __name__ == '__main__':
    main()
