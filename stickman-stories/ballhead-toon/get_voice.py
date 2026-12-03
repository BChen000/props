"""Download the narrator's model for voice.py: Kokoro v1.0 at full precision and its voice pack (Apache-2.0, ~354 MB),
from the kokoro-onnx GitHub release model-files-v1.0 (https://github.com/thewh1teagle/kokoro-onnx), checked by SHA-256.

  python get_voice.py          -> models/ next to this file (gitignored), unless a checked copy is already in
                                  KOKORO_DIR or /home/claude/models/kokoro
  python get_voice.py DIR      -> DIR

voice.py also needs misaki's G2P and spaCy's small English model; ../../setup.sh stickman-stories installs both.
"""
import hashlib
import os
import sys
import urllib.request

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = {
    "kokoro-v1.0.onnx": (325532387, "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    "voices-v1.0.bin": (28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}
HERE = os.path.dirname(os.path.abspath(__file__))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def have(d):
    return d and all(os.path.exists(os.path.join(d, n)) and os.path.getsize(os.path.join(d, n)) == s
                     for n, (s, _) in FILES.items())


def main():
    if len(sys.argv) < 2:
        for d in (os.environ.get("KOKORO_DIR", ""), "/home/claude/models/kokoro"):
            if have(d):
                print("have", d)
                return
    dest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "models")
    os.makedirs(dest, exist_ok=True)
    for name, (size, digest) in FILES.items():
        out = os.path.join(dest, name)
        if os.path.exists(out) and os.path.getsize(out) == size:
            print("have", out)
            continue
        print("downloading", name, "...", flush=True)
        urllib.request.urlretrieve(BASE + name, out + ".part")
        if sha256(out + ".part") != digest:
            os.remove(out + ".part")
            raise SystemExit(f"{name}: checksum mismatch, download removed")
        os.replace(out + ".part", out)
        print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
