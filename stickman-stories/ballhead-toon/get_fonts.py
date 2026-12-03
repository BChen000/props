"""Downloads the two fonts of the toon ball-head Shorts into fonts/ next to this script (gitignored):

  Komika Axis       the captions: white italic comic caps, as in GJ's cheese-and-pirates reference (Dec 1 2026).
                    Freeware by WolfBainX & Apostrophic Labs (1999-2001): "can be used as they are in any context
                    without permission ... except to produce material that is racist, criminal and/or illegal in
                    nature", and not to be modified or re-released (https://www.fontsquirrel.com/license/Komika-Axis).
                    So it is downloaded, never committed. The file is the one in the public SCCapstone/UofSCTourAR
                    repo (Git LFS), at a pinned commit, checked against its SHA-256.
  Montserrat        labels painted on props and hats. SIL Open Font License 1.1, from google/fonts at a pinned commit
                    (the same file as ../ballhead-3d/get_fonts.py).

Usage:  python3 get_fonts.py
"""
import hashlib
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = [
    ("Komika Axis",
     "https://media.githubusercontent.com/media/SCCapstone/UofSCTourAR/b6811291bbeee34fe0127d8984eed92405ec229e/"
     "TourAR/Assets/Media/Fonts/KOMIKAX_.ttf",
     "a6d750a82402c22e79ac360943b714726a63e1e5550b459ffbbee6906a7cb597", "KOMIKAX_.ttf"),
    ("Montserrat",
     "https://raw.githubusercontent.com/google/fonts/83c62e30d87daa70216dab6b984d00d20d96d585/ofl/montserrat/"
     "Montserrat%5Bwght%5D.ttf",
     "0f7b311b2f3279e4eef9b2f968bcdbab6e28f4daeb1f049f4f278a902bcd82f7", "Montserrat[wght].ttf"),
]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    bad = 0
    for name, url, want, fn in FONTS:
        out = os.path.join(HERE, "fonts", fn)
        if os.path.exists(out) and sha(out) == want:
            print(f"ok       {out}")
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = out + ".part"
        urllib.request.urlretrieve(url, tmp)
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
