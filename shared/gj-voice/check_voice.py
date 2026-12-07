"""How close a voice-over is to GJ's narrator: two speaker-recognition models (WeSpeaker ResNet34 and 3D-Speaker
CAM++, both trained on VoxCeleb) embed 6 s windows of GJ's four ElevenLabs reads (../gj-sounds/reads) and of the file
under test, and score the file's windows against the centre of his. A score is the cosine similarity; "% of GJ" divides
it by the score GJ's own reads get against that centre, so 100 % means "as close as his own reads are to each other".
  python get_models.py --check                       (once: the two speaker models, 56 MB)
  python check_voice.py out/read.wav [more.wav ...]
  python check_voice.py --reads                      (GJ's own reads, one by one, against the centre)"""
import os, sys, glob, warnings, numpy as np, soundfile as sf
from scipy.signal import resample_poly
warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.environ.get('GJ_VOICE_MODELS_DIR', os.path.join(HERE, 'models'))
READS = sorted(glob.glob(os.path.join(HERE, '..', 'gj-sounds', 'reads', '*.mp3')))
NAMES = ('wespeaker_en_voxceleb_resnet34_LM.onnx', '3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx')
WIN, SKIP = 6.0, 2.0
_ex = None


def load(path):
    if path.endswith('.mp3'):
        import subprocess
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                             capture_output=True, check=True).stdout
        return np.frombuffer(raw, np.float32).copy()
    a, sr = sf.read(path, dtype='float32', always_2d=True)
    a = a.mean(1)
    return resample_poly(a, 16000, sr).astype(np.float32) if sr != 16000 else a


def extractors():
    global _ex
    if _ex is None:
        import sherpa_onnx as so
        for n in NAMES:
            if not os.path.exists(os.path.join(MODELS, n)):
                raise SystemExit('speaker models missing: python get_models.py --check')
        _ex = [so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=os.path.join(MODELS, n), num_threads=2))
               for n in NAMES]
    return _ex


def embed(a, k, t0=0, t1=None):
    ex = extractors()[k]
    a = a[int(t0 * 16000):None if t1 is None else int(t1 * 16000)]
    s = ex.create_stream(); s.accept_waveform(16000, a); s.input_finished()
    e = np.array(ex.compute(s)); return e / np.linalg.norm(e)


def windows(a):
    d = len(a) / 16000
    ts = np.arange(SKIP, max(SKIP, d - WIN), WIN) if d > WIN + SKIP else [0]
    return [(t, min(d, t + WIN)) for t in ts]


def centre():
    C, self_ = [], []
    audio = [load(p) for p in READS]
    for k in range(len(NAMES)):
        E = np.array([embed(a, k, t0, t1) for a in audio for t0, t1 in windows(a)])
        c = E.mean(0); c /= np.linalg.norm(c); C.append(c); self_.append(float((E @ c).mean()))
    return C, self_, audio


def score(a, C, self_):
    out = []
    for k in range(len(NAMES)):
        E = np.array([embed(a, k, t0, t1) for t0, t1 in windows(a)])
        s = float((E @ C[k]).mean()); out.append((s, s / self_[k]))
    return out


def main():
    if not READS:
        raise SystemExit('no reads in ../gj-sounds/reads')
    C, self_, audio = centre()
    print(f'GJ\'s reads against their centre: ResNet34 {self_[0]:.3f}, CAM++ {self_[1]:.3f}  ({len(READS)} reads)')
    items = [(os.path.basename(p), a) for p, a in zip(READS, audio)] if '--reads' in sys.argv else \
            [(p, load(p)) for p in sys.argv[1:] if not p.startswith('--')]
    for name, a in items:
        (s0, p0), (s1, p1) = score(a, C, self_)
        print(f'{name}: ResNet34 {s0:.3f} ({p0:4.0%} of GJ)  CAM++ {s1:.3f} ({p1:4.0%} of GJ)  mean {(p0 + p1) / 2:4.0%}')


if __name__ == '__main__':
    main()
