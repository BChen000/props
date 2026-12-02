"""Writes build/copy.txt: the YouTube title and description for the race in build/race.npz, in Marble Pop's style
(CLAUDE.md): a short title built on suspense, a one-line premise, a "Pick your ... in the comments" line with a
coloured circle per racer, a "Made with ..." line and a few hashtags. No spoilers: the winner is never named.

    python3 youtube_copy.py            -> build/copy.txt
    TITLE_COPY="..." python3 youtube_copy.py   your own title
"""
import os

import settings as C
import faces as F

CIRCLES = ["🔴", "🟠", "🟡", "🟢", "🔵", "🟣", "🟤", "⚪"]
TITLE_COPY = C.env("TITLE_COPY", f"Which Face Wins the {C.PLANET} Marble Race? 🪐")
MADE_WITH = C.env("MADE_WITH", "Made with real marble physics and a lot of space dust ✨")
TAGS = C.env("TAGS", f"#marblerace #marblerun #{C.PLANET.lower()} #shorts")


def copy_txt():
    names = [n for n, _ in F.load(64)]
    picks = "\n".join(f"{CIRCLES[i % len(CIRCLES)]} {n}" for i, n in enumerate(names))
    desc = (f"{len(names)} faces race down a ribbon track through space above {C.PLANET}. Who crosses the line first?\n\n"
            f"Pick your face in the comments 👇\n{picks}\n\n{MADE_WITH}\n\n{TAGS}")
    return f"TITLE\n{TITLE_COPY}\n\nDESCRIPTION\n{desc}\n"


if __name__ == "__main__":
    os.makedirs(C.BUILD, exist_ok=True)
    txt = copy_txt()
    open(os.path.join(C.BUILD, "copy.txt"), "w").write(txt)
    print(txt)
