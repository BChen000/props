"""The running order: a five-shot teaser, then every room top to bottom."""
import os

import levels
import make_video as M

#          room, from (seconds)
TEASER = [("slide", 9.6), ("glow", 9.0), ("giant", 12.6), ("flood", 8.9), ("tunnel", 13.6)]
SHOT = 0.9
TEASER_LEN = SHOT * len(TEASER) + 0.5          # ends on half a second of black

XF = 12                                        # frames of crossfade between rooms; the gold marble is in the same place in both


def frames_of(n):
    return int(round(M.Camera(levels.get(n)).length() * M.FPS))


def offsets():
    """({room: start in the finished video}, total length)"""
    t, o = TEASER_LEN, {}
    for i, n in enumerate(levels.ORDER):
        o[n] = t
        t += (frames_of(n) - (XF if i + 1 < len(levels.ORDER) else 0)) / M.FPS
    return o, t
