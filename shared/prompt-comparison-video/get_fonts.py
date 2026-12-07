"""Downloads the two fonts into fonts/ from google/fonts at a pinned commit, checking SHA-256.

  Anton (headings; SIL OFL 1.1, Vernon Adams) and Arimo (body text, variable weight; SIL OFL 1.1, Steve Matteson).
  Arimo has the same metrics as Liberation Sans, which build.py falls back to when fonts/ is empty.
  python3 get_fonts.py          (skips files that are already there and match)
"""
import hashlib
import os
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("FONTS", os.path.join(HERE, "fonts"))
COMMIT = "5026800714d07231937d92eb4cceabf06e05d74e"
FILES = {
    "Anton-Regular.ttf": ("ofl/anton", "a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab"),
    "Arimo[wght].ttf": ("ofl/arimo", "e43898b143ec826ac8cb4034816458a7047fbe0836558de2a1f8c6223ae3e0ca"),
}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    bad = 0
    for name, (d, want) in FILES.items():
        p = os.path.join(OUT, name)
        if os.path.exists(p) and sha(p) == want:
            print(f"ok       {name}")
            continue
        url = f"https://raw.githubusercontent.com/google/fonts/{COMMIT}/{d}/{urllib.parse.quote(name)}"
        urllib.request.urlretrieve(url, p + ".part")
        if sha(p + ".part") != want:
            os.remove(p + ".part"); print(f"FAILED   {name}: checksum mismatch"); bad += 1; continue
        os.replace(p + ".part", p)
        print(f"fetched  {name}")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
