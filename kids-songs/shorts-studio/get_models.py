"""Download the models voice.py uses (Apache-2.0, ~425 MB in all), checking every file's SHA-256.

- Kokoro v1.0, fp32 ONNX, and its voice pack, from the kokoro-onnx GitHub release model-files-v1.0
  (https://github.com/thewh1teagle/kokoro-onnx). The Wildlore narrator uses the same two files.
- The English Zipformer transducer sherpa-onnx-zipformer-en-2023-06-26 from the sherpa-onnx GitHub release
  asr-models (https://github.com/k2-fsa/sherpa-onnx; trained with icefall on LibriSpeech). The 308 MB archive also
  holds fp32 weights and test clips; it's streamed and only the four files voice.py loads are kept (72 MB).

  python get_models.py            -> models/ next to this file (gitignored)
  python get_models.py --check    -> only report
voice.py also finds Kokoro in KOKORO_DIR, ../../animal-docs/wildlore-narrator/models or /home/claude/models/kokoro, and
the recognizer in ASR_DIR or /home/claude/models/sherpa-onnx-zipformer-en-2023-06-26, so nothing is downloaded twice.
"""
import hashlib
import os
import sys
import tarfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import voice  # noqa: E402

KOKORO_URL = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/'
KOKORO_FILES = {
    'kokoro-v1.0.onnx': (325532387, '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'),
    'voices-v1.0.bin': (28214398, 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'),
}
ASR_URL = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{voice.ASR}.tar.bz2'
ASR_FILES = {
    'encoder-epoch-99-avg-1.int8.onnx': (68778564, '52a48f46c17b19a36fe3927c4d59479bb16eeb2493313ed82c4bf775c2cb8bc8'),
    'decoder-epoch-99-avg-1.onnx': (2092621, '8740937f38aeb155e7ccc0623fe4053d10b9db36a0d4f264e79d7a6debe2246a'),
    'joiner-epoch-99-avg-1.int8.onnx': (259335, '48de5d6467a2ab1e72cb5c4d828330be06524d877bc458118b6a4198ca031357'),
    'tokens.txt': (5048, '49e3c2646595fd907228b3c6787069658f67b17377c60aeb8619c4551b2316fb'),
}
DEST = os.path.join(HERE, 'models')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def have(dirs, files):
    """The first folder that already holds all the files at their sizes, or None."""
    for d in dirs:
        if d and all(os.path.exists(os.path.join(d, f)) and os.path.getsize(os.path.join(d, f)) == n for f, (n, _) in files.items()):
            return d
    return None


def kokoro(check):
    d = have(voice.KOKORO_DIRS, KOKORO_FILES)
    if d:
        print('have', os.path.abspath(d))
        return True
    if check:
        print('missing Kokoro v1.0 fp32 model')
        return False
    os.makedirs(DEST, exist_ok=True)
    for name, (size, digest) in KOKORO_FILES.items():
        out = os.path.join(DEST, name)
        if os.path.exists(out) and os.path.getsize(out) == size:
            continue
        print('downloading', name, '...', flush=True)
        urllib.request.urlretrieve(KOKORO_URL + name, out + '.part')
        if sha(out + '.part') != digest:
            os.remove(out + '.part')
            raise SystemExit(f'{name}: checksum mismatch, download removed')
        os.replace(out + '.part', out)
        print('wrote', out, os.path.getsize(out), 'bytes')
    return True


def asr(check):
    d = have(voice.ASR_DIRS, ASR_FILES)
    if d:
        print('have', os.path.abspath(d))
        return True
    if check:
        print('missing', voice.ASR)
        return False
    dest = os.path.join(DEST, voice.ASR)
    os.makedirs(dest, exist_ok=True)
    print('streaming', ASR_URL, '(308 MB) ...', flush=True)
    got = set()
    with urllib.request.urlopen(ASR_URL) as r, tarfile.open(fileobj=r, mode='r|bz2') as tf:
        for m in tf:
            name = os.path.basename(m.name)
            if not m.isfile() or name not in ASR_FILES:
                continue
            part = os.path.join(dest, name + '.part')
            with tf.extractfile(m) as src, open(part, 'wb') as f:
                for b in iter(lambda: src.read(1 << 20), b''):
                    f.write(b)
            if sha(part) != ASR_FILES[name][1]:
                os.remove(part)
                raise SystemExit(f'{name}: checksum mismatch, removed')
            os.replace(part, os.path.join(dest, name))
            got.add(name)
            print('wrote', os.path.join(dest, name), os.path.getsize(os.path.join(dest, name)), 'bytes', flush=True)
    if got != set(ASR_FILES):
        raise SystemExit(f'archive was missing {sorted(set(ASR_FILES) - got)}')
    return True


if __name__ == '__main__':
    chk = '--check' in sys.argv
    ok = kokoro(chk) & asr(chk)
    sys.exit(0 if ok else 1)
