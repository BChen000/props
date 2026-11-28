"""The stream thumbnail (1280x720, no text beyond the board's own sign): the board a few seconds into a MARBLE RAIN,
pegs lit, without the side panels.

  python3 thumbnail.py [out.jpg] [seconds into the rain, default 2.6]
"""
import os
import random
import sys

import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("MARBLE_DROP_RAIN_EVERY_MIN", "0")
import marble_drop as md  # noqa: E402
import marble_drop_hq as hq  # noqa: E402


class Quiet:
    def play_s(self, *a, **k):
        pass


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "build", "thumbnail.jpg")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 2.6
    random.seed(4)
    g = hq.GameHQ(Quiet())
    g.draw_panels = lambda canvas: None
    g.last_human = 0.0
    for i in range(40):
        g.pending.append((None, "house", list(md.COLORS)[i % len(md.COLORS)], random.randint(2, 8), "house"))
    for _ in range(int(secs * md.FPS)):
        g.update()
    g.banners, g.popups = [], []
    frame = np.zeros((md.H, md.W, 4), np.uint8)
    canvas = skia.Surface(frame).getCanvas()
    g.draw_static(canvas)
    g.draw(canvas)
    img = skia.Image.fromarray(frame, colorType=skia.kRGBA_8888_ColorType).resize(1280, 720)
    img.save(out, skia.kJPEG, 92)
    print(out, len(g.marbles), "marbles on the board")


if __name__ == "__main__":
    main()
