#!/usr/bin/env python3
"""The final cut with words, for retention (GJ, Dec 10 2026: "add some good (not AI looking) text at the start …
keep it not verbose"). No re-render: it cuts the two renders, then draws the Blender-rendered brass words (texts.py)
over the picture.

  0:00  THE GOAL           one take (BONUS=intro): the rack sorted into a rainbow and its check sweep,
  0:04  9 WAYS TO SORT IT  then the marbles fly apart into the starting shuffle,
  0:06  WHICH IS FASTEST?  and wait for Bubble Sort's card
  then  each algorithm: its title card, then its name top left and a brass stopwatch top right that stops (and
        flashes) when the row is sorted; Bubble first, slow and fast sorts alternating
  end   the RESULTS board (fastest first), then the Bogo Sort bonus with its own stopwatch

  python3 make_video.py && BONUS=bogo BUILD_DIR=build/bogo python3 make_video.py \
    && BONUS=intro BUILD_DIR=build/intro python3 make_video.py && python3 texts.py && python3 final.py
  A soft background bed (music.py) runs under the whole cut, so cards and cuts flow.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))

# ===================================================================== SETTINGS
MAIN = os.path.join(HERE, "build", "1920x1080")
BOGO = os.path.join(HERE, "build", "bogo")
INTRO = os.path.join(HERE, "build", "intro")
TEXT = os.path.join(HERE, "build", "text")
OUT = os.path.join(HERE, "build", "final")
W, H, FPS = 1920, 1080, 30
ORDER = ["bubble", "quick", "insertion", "merge", "selection", "heap", "cocktail", "shell", "radix"]
RULE_S, RULE_Y, RULE_H = 5.5, 985, 62   # each sort's rule in plain words, under the rack as it starts
MUSIC_GAIN = 0.55                       # the background bed under the marbles
RESULTS_S = 5.0
HEAD_W = 1180                     # headline width on screen (px)
HEAD_Y = 128                      # headline centre
LABEL_H, LABEL_XY = 82, (52, 40)  # algorithm name, top left
CLOCK_H, CLOCK_RIGHT = 170, 1872  # stopwatch digits height, right edge
FADE = 0.02
# ================================================================= END SETTINGS


def run(cmd):
    subprocess.run(cmd, check=True)


def cut(src, t0, dur, out):
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-i", src, "-t", f"{dur:.3f}",
         "-af", f"afade=t=in:d={FADE},afade=t=out:st={max(0, dur - FADE):.3f}:d={FADE}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])


def still_clip(img, dur, wav, out):
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", f"{dur:.3f}", "-i", img, "-i", wav, "-t", f"{dur:.3f}",
         "-vf", f"scale={W}:{H},fps={FPS},fade=t=in:d=0.4,fade=t=out:st={dur - 0.4:.3f}:d=0.4", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])


def chime_wav(path, dur):
    import bells as B
    B.reset_rng()
    buf = np.zeros((2, int((dur + 2) * B.SR)))
    for j, m in enumerate((48, 60, 64, 67, 72, 76, 79, 84)):
        B.add(buf, B.bell(B.mtof(m), kind="bass" if m < 55 else "inner"), 0.1 + 0.04 * j, 0.16, -0.4 + 0.1 * j)
    for j, m in enumerate((84, 88, 91, 96, 100)):
        B.add(buf, B.bell(B.mtof(m), 0.6, kind="spark"), 0.5 + 0.09 * j, 0.06, -0.4 + 0.2 * j)
    B.write_wav(path, B.master(buf, dur))


# --------------------------------------------------------------------------------------------- the brass words
def load(name, height=None, width=None):
    im = Image.open(os.path.join(TEXT, name + ".png")).convert("RGBA")
    if width:
        im = im.resize((width, int(round(im.height * width / im.width))), Image.LANCZOS)
    elif height:
        im = im.resize((int(round(im.width * height / im.height)), height), Image.LANCZOS)
    return with_shadow(im)


def with_shadow(im, blur=9, off=(0, 7), alpha=0.75):
    pad = blur * 3
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = im.getchannel("A").point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", im.size, (10, 6, 16, 255))
    sh.putalpha(a)
    layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
    layer.paste(sh, (pad + off[0], pad + off[1]))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(layer)
    out.alpha_composite(im, (pad, pad))
    return out


def ease_back(u):
    u = min(1.0, max(0.0, u))
    c = 1.70158
    return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2


def paste(frame, spr, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01:
        return
    s = spr if abs(scale - 1) < 1e-3 else spr.resize((max(1, int(spr.width * scale)), max(1, int(spr.height * scale))),
                                                     Image.BILINEAR)
    a = np.asarray(s, np.float32)
    x0, y0 = int(round(cx - s.width / 2)), int(round(cy - s.height / 2))
    fx0, fy0 = max(0, x0), max(0, y0)
    fx1, fy1 = min(W, x0 + s.width), min(H, y0 + s.height)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    sub = a[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0]
    al = sub[..., 3:4] / 255.0 * alpha
    reg = frame[fy0:fy1, fx0:fx1].astype(np.float32)
    frame[fy0:fy1, fx0:fx1] = (reg * (1 - al) + sub[..., :3] * al).astype(np.uint8)


CARD_ZOOM, CARD_FADE = 0.035, 0.35   # as make_video.py renders its cards


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def grab(src, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32)


class Cards:
    """Swaps the title card baked into a render for the current build/cards/<key>.png: on the card's full frames it
    is the new card, and in its fades the old card's share is traded for the new one's (the old card taken from the
    nearest full frame), so a card can change without rendering the sort again."""

    def __init__(self):
        self.ev = []

    def add(self, key, src, c0, c1, off):
        im = Image.open(os.path.join(HERE, "build", "cards", key + ".png")).convert("RGB").resize((W, H), Image.LANCZOS)
        old_in = grab(src, c0 + CARD_FADE + 0.05)
        old_out = grab(src, c1 - CARD_FADE - 0.05)
        self.ev.append((c0 + off, c1 + off, im, old_in, old_out))

    def draw(self, fr, t):
        for c0, c1, im, old_in, old_out in self.ev:
            if c0 <= t < c1:
                u = (t - c0) / (c1 - c0)
                z = 1.0 + CARD_ZOOM * u
                w, h = W / z, H / z
                x0, y0 = (W - w) / 2, (H - h) * 0.42
                new = np.asarray(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h)), np.float32)
                a = min(smooth((t - c0) / CARD_FADE), smooth((c1 - t) / CARD_FADE))
                if a >= 0.999:
                    fr[:] = new.astype(np.uint8)
                else:
                    old = old_in if t - c0 < c1 - t else old_out
                    fr[:] = np.clip(fr + a * (new - old) + 0.5, 0, 255).astype(np.uint8)
                return


class Overlay:
    def __init__(self):
        self.heads = {k: load("head_" + k, width=HEAD_W if k != "goal" else int(HEAD_W * 0.72))
                      for k in ("goal", "ways", "fastest")}
        self.labels = {}
        self.rules = {}
        self.chars = {c: load("char_" + ({".": "dot"}.get(c, c)), height=CLOCK_H) for c in "0123456789.s"}
        self.events = []

    def label(self, key):
        if key not in self.labels:
            self.labels[key] = load("label_" + key, height=LABEL_H)
        return self.labels[key]

    def rule(self, key, t0, t1):
        self.events.append(("rule", key, t0, t1))

    def head(self, key, t0, t1):
        self.events.append(("head", key, t0, t1))

    def clock(self, key, t_show, t_start, t_stop, t_hide):
        self.events.append(("clock", key, t_show, t_start, t_stop, t_hide))

    def draw(self, frame, t):
        for e in self.events:
            if e[0] in ("head", "rule"):
                _, key, t0, t1 = e
                if t0 <= t < t1:
                    u = min(1.0, (t - t0) / 0.45)
                    s = u * u * (3 - 2 * u)
                    a = min(1.0, (t - t0) / 0.35, (t1 - t) / 0.35)
                    if e[0] == "head":
                        paste(frame, self.heads[key], W / 2, HEAD_Y, 0.95 + 0.05 * s, a)
                    else:
                        if key not in self.rules:
                            self.rules[key] = load("rule_" + key, height=RULE_H)
                        paste(frame, self.rules[key], W / 2, RULE_Y + 12 * (1 - s), 1.0, a)
            else:
                _, key, t_show, t_start, t_stop, t_hide = e
                if not (t_show <= t < t_hide):
                    continue
                a = min(1.0, (t - t_show) / 0.25, (t_hide - t) / 0.15)
                lab = self.label(key)
                paste(frame, lab, LABEL_XY[0] + lab.width / 2 - 27, LABEL_XY[1] + lab.height / 2 - 27, 1.0, a)
                secs = min(max(0.0, t - t_start), t_stop - t_start)
                txt = f"{secs:.1f}s"
                sc = 1.0
                if t >= t_stop:
                    sc = 1.0 + 0.22 * math.exp(-(t - t_stop) / 0.18) * (t - t_stop < 1.2)
                sprs = [self.chars[c] for c in txt]
                pad = 27
                widths = [s.width - 2 * pad for s in sprs]
                x = CLOCK_RIGHT - sum(widths) * sc
                for s, w in zip(sprs, widths):
                    paste(frame, s, x + w * sc / 2, 84, sc, a)
                    x += w * sc


# -------------------------------------------------------------------------------------------------- the cut
def main():
    os.makedirs(OUT, exist_ok=True)
    tl = json.load(open(os.path.join(MAIN, "timeline.json")))
    btl = json.load(open(os.path.join(BOGO, "timeline.json")))
    seg = {s["key"]: s for s in tl["segments"]}
    bseg = btl["segments"][0]
    main_mp4 = os.path.join(MAIN, "Marble_Sorting_Algorithms.mp4")
    bogo_mp4 = os.path.join(BOGO, "Marble_Sorting_Algorithms.mp4")
    sweep_end = lambda s: s["sort1"] + 0.15 + 0.06 * tl["n"] + 1.3
    ov = Overlay()
    cards = Cards()
    clips, chapters, t = [], [], 0.0

    def add(src, t0, dur, chapter=None, still=None):
        nonlocal t
        p = os.path.join(OUT, f"c{len(clips):02d}.mp4")
        if still:
            wav = os.path.join(OUT, "chime.wav")
            chime_wav(wav, dur)
            still_clip(still, dur, wav, p)
        else:
            cut(src, t0, dur, p)
        clips.append(p)
        if chapter:
            chapters.append((t, chapter))
        t0_final = t
        t += dur
        return t0_final

    # the hook, in one take: the finished rainbow, then it flies apart into the shuffle
    itl = json.load(open(os.path.join(INTRO, "timeline.json")))
    add(os.path.join(INTRO, "Marble_Sorting_Algorithms.mp4"), 0.0, itl["t_end"], "The goal")
    ov.head("goal", 0.35, 3.75)
    ov.head("ways", 4.05, 6.05)
    ov.head("fastest", 6.2, itl["t_end"] - 0.05)
    # the algorithms
    for k in ORDER:
        s = seg[k]
        f0 = add(main_mp4, s["card0"], sweep_end(s) - s["card0"] + 0.03, s["name"])
        off = f0 - s["card0"]
        ov.clock(k, s["card1"] + off - 0.1, s["sort0"] + off, s["sort1"] + off, sweep_end(s) + off - 0.05)
        ov.rule(k, s["card1"] + off + 0.1, s["card1"] + off + 0.1 + RULE_S)
        cards.add(k, main_mp4, s["card0"], s["card1"], off)
    add(None, 0, RESULTS_S, "Results", still=os.path.join(HERE, "build", "cards", "results.png"))
    f0 = add(bogo_mp4, 0.0, btl["t_end"], "Bonus: Bogo Sort")
    ov.clock("bogo", bseg["card1"] + f0 - 0.1, bseg["sort0"] + f0, bseg["sort1"] + f0, btl["t_end"] + f0 - 4.2)
    ov.rule("bogo", bseg["card1"] + f0 + 0.1, bseg["card1"] + f0 + 0.1 + RULE_S)
    cards.add("bogo", bogo_mp4, bseg["card0"], bseg["card1"], f0)
    lst = os.path.join(OUT, "list.txt")
    open(lst, "w").write("".join(f"file '{p}'\n" for p in clips))
    cat = os.path.join(OUT, "cat.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", cat])
    import music
    mwav = os.path.join(OUT, "music.wav")
    music.write(mwav, music.build(t))
    base = os.path.join(OUT, "base.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", cat, "-i", mwav, "-filter_complex",
         f"[1:a]volume={MUSIC_GAIN}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,"
         "loudnorm=I=-14:TP=-1.5:LRA=11[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "192k", "-ar", "48000", base])
    # the words over the picture
    final = os.path.join(OUT, "Marble_Sorting_Algorithms_final.mp4")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", base, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", base, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                            "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy",
                            "-movflags", "+faststart", final], stdin=subprocess.PIPE)
    n = 0
    while True:
        raw = dec.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()
        cards.draw(fr, n / FPS)
        ov.draw(fr, n / FPS)
        enc.stdin.write(fr.tobytes())
        n += 1
        if n % 900 == 0:
            print(f"overlay {n} frames", flush=True)
    enc.stdin.close()
    enc.wait()
    dec.wait()
    text = "\n".join(f"{int(c // 60)}:{int(c % 60):02d} {nm}" for c, nm in chapters)
    open(os.path.join(OUT, "chapters.txt"), "w").write(text + "\n")
    print(final)
    print(text)
    print(f"length {t:.1f} s, {n} frames")


if __name__ == "__main__":
    main()
