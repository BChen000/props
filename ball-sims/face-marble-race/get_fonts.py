"""Downloads Chakra Petch (Medium, SemiBold, Bold), the squared sci-fi font of the HUD, titles, GO! and the podium.

Chakra Petch is free under the SIL Open Font License 1.1 (https://fonts.google.com/specimen/Chakra+Petch).
The files come from the google/fonts GitHub repo at a pinned commit and are checked against their SHA-256.
They go to fonts/ next to this script (gitignored).
Usage:  python3 get_fonts.py
"""
import hashlib
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
COMMIT = "83c62e30d87daa70216dab6b984d00d20d96d585"
FILES = {
    "ChakraPetch-Medium.ttf": "d480f4f97405fac3600652e2e14fd0b14339031c0af4da11582994878f04d919",
    "ChakraPetch-SemiBold.ttf": "45264de3204ddbd5fb3e14a2402acd5c630d16650ae5fc221d2c52da46a6734b",
    "ChakraPetch-Bold.ttf": "65fbf76d95651697275e19db4d717c0e95a789ddd3476478b05292104db278a0",
}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    bad = 0
    os.makedirs(os.path.join(HERE, "fonts"), exist_ok=True)
    for name, want in FILES.items():
        out = os.path.join(HERE, "fonts", name)
        if os.path.exists(out) and sha(out) == want:
            print(f"ok       {out}")
            continue
        tmp = out + ".part"
        urllib.request.urlretrieve(f"https://raw.githubusercontent.com/google/fonts/{COMMIT}/ofl/chakrapetch/{name}", tmp)
        got = sha(tmp)
        if got != want:
            os.remove(tmp)
            print(f"FAILED   {name}: sha256 {got} != {want}")
            bad += 1
            continue
        os.replace(tmp, out)
        print(f"ok       {out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
