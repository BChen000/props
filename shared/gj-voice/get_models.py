"""Downloads the models gj-voice needs into models/ and checks their SHA-256.
  python get_models.py            Pocket TTS (int8 ONNX, 98 MB archive, CC BY 4.0 weights by Kyutai), for say.py
  python get_models.py --check    also the two speaker-recognition models (56 MB) that check_voice.py scores with
  python get_models.py --verify   only reports what is there
All three come from the k2-fsa/sherpa-onnx GitHub releases."""
import hashlib, os, sys, tarfile, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get('GJ_VOICE_MODELS_DIR', os.path.join(HERE, 'models'))
REL = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/'
POCKET = ('sherpa-onnx-pocket-tts-int8-2026-01-26', REL + 'tts-models/sherpa-onnx-pocket-tts-int8-2026-01-26.tar.bz2',
          'f4da7c7bd465f7b91e89191487fe90504396a51d6f0bcf94d0787633e2657293')
SPEAKER = [('wespeaker_en_voxceleb_resnet34_LM.onnx', REL + 'speaker-recongition-models/wespeaker_en_voxceleb_resnet34_LM.onnx', None),
           ('3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx', REL + 'speaker-recongition-models/3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx', None)]
SPEAKER_SHA = {'wespeaker_en_voxceleb_resnet34_LM.onnx': 'e9848563da86f263117134dfd7ad63c92355b37de492b55e325400c9d9c39012',
               '3dspeaker_speech_campplus_sv_en_voxceleb_16k.onnx': '98daf9bcf1c8abf3db374fec4c27a5eda7c58705bb3f180d057b085a72a88bb5'}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def fetch(url, dst, want):
    if os.path.exists(dst) and (want is None or sha(dst) == want):
        return dst
    print('downloading', url, flush=True)
    tmp = dst + '.part'
    urllib.request.urlretrieve(url, tmp)
    got = sha(tmp)
    if want and got != want:
        os.remove(tmp)
        raise SystemExit(f'SHA-256 mismatch for {url}: {got}')
    os.replace(tmp, dst)
    return dst


def main():
    os.makedirs(DIR, exist_ok=True)
    name, url, want = POCKET
    model = os.path.join(DIR, name)
    if '--verify' in sys.argv:
        print('pocket tts:', 'ok' if os.path.exists(os.path.join(model, 'lm_main.int8.onnx')) else 'missing')
        for n, _, _ in SPEAKER:
            p = os.path.join(DIR, n)
            print(n + ':', ('ok ' + sha(p)[:12]) if os.path.exists(p) else 'missing (python get_models.py --check)')
        return
    if not os.path.exists(os.path.join(model, 'lm_main.int8.onnx')):
        arc = fetch(url, os.path.join(DIR, name + '.tar.bz2'), want)
        with tarfile.open(arc) as t:
            t.extractall(DIR)
        os.remove(arc)
    print('pocket tts ok:', model)
    if '--check' in sys.argv:
        for n, u, _ in SPEAKER:
            fetch(u, os.path.join(DIR, n), SPEAKER_SHA.get(n))
            print(n, 'ok')


if __name__ == '__main__':
    main()
