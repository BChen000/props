#!/usr/bin/env python3
"""Cuts the final long-form for retention from the two renders, with no re-render:
a few seconds of teaser (the best moments of the fast sorts, ending on a check sweep and its chord), then the rain-in
and Bubble Sort, then the algorithms in an order that keeps slow and fast ones alternating, then the bonus nobody
was promised: Bogo Sort (build/bogo). Writes build/final/Marble_Sorting_Algorithms_final.mp4 and chapters.txt.

  python3 make_video.py && BONUS=bogo BUILD_DIR=build/bogo python3 make_video.py && python3 edit.py
"""
import json
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))

# ===================================================================== SETTINGS
MAIN = os.path.join(HERE, "build", "1920x1080")
BOGO = os.path.join(HERE, "build", "bogo")
OUT = os.path.join(HERE, "build", "final")
ORDER = ["bubble", "quick", "insertion", "merge", "selection", "heap", "cocktail", "shell", "radix"]
TEASER = [("quick", 1.9, 1.4), ("merge", -2.2, 2.0), ("radix", 2.8, 1.5), ("heap", 6.0, 1.3)]  # (algo, from sort0 (+) or sort1 (-), length)
TEASER_END = ("radix", 0.0, 2.0)          # from the end of radix sort: its check sweep and chord
FADE = 0.02                               # audio fade at every cut
# ================================================================= END SETTINGS


def run(cmd):
    subprocess.run(cmd, check=True)


def cut(src, t0, dur, out):
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-i", src, "-t", f"{dur:.3f}",
         "-af", f"afade=t=in:d={FADE},afade=t=out:st={max(0, dur - FADE):.3f}:d={FADE}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])


def main():
    os.makedirs(OUT, exist_ok=True)
    tl = json.load(open(os.path.join(MAIN, "timeline.json")))
    seg = {s["key"]: s for s in tl["segments"]}
    keys = [s["key"] for s in tl["segments"]]
    main_mp4 = os.path.join(MAIN, "Marble_Sorting_Algorithms.mp4")
    bogo_mp4 = os.path.join(BOGO, "Marble_Sorting_Algorithms.mp4")
    sweep_end = lambda k: seg[k]["sort1"] + 0.15 + 0.06 * tl["n"] + 1.3
    clips, chapters, t = [], [], 0.0

    def add(src, t0, dur, name=None):
        nonlocal t
        p = os.path.join(OUT, f"clip{len(clips):02d}.mp4")
        cut(src, t0, dur, p)
        clips.append(p)
        if name:
            chapters.append((t, name))
        t += dur

    for k, a, d in TEASER:
        add(main_mp4, (seg[k]["sort0"] + a) if a >= 0 else (seg[k]["sort1"] + a), d, "The marbles" if not clips else None)
    k, a, d = TEASER_END
    add(main_mp4, seg[k]["sort1"] + a, d)
    for k in ORDER:
        if k == keys[0]:
            add(main_mp4, 0.0, seg[k]["card0"])
            t0 = seg[k]["card0"]
        else:
            t0 = seg[k]["card0"]
        add(main_mp4, t0, sweep_end(k) - t0 + 0.05, seg[k]["name"])
    btl = json.load(open(os.path.join(BOGO, "timeline.json")))
    add(bogo_mp4, 0.0, btl["t_end"], "Bonus: Bogo Sort")
    lst = os.path.join(OUT, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in clips))
    final = os.path.join(OUT, "Marble_Sorting_Algorithms_final.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags",
         "+faststart", final])
    text = "\n".join(f"{int(c // 60)}:{int(c % 60):02d} {n}" for c, n in chapters)
    open(os.path.join(OUT, "chapters.txt"), "w").write(text + "\n")
    print(final)
    print(text)
    print(f"length {t:.1f} s")


if __name__ == "__main__":
    main()
