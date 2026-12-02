"""The jukebox soundtrack: every bar a marble strikes rings as a mallet bell (melody "lead", harmony "inner"),
panned by the bar's place; the coin clinks into the hub and the machine powers up with a rising sparkle run; the
last chord gets a sparkle run down the rainbow; marbles clack softly into the trough and the jar.
Sound design: ../marble-raytrace-kit/bells.py (seeded).
"""
import os
import sys

import numpy as np

import scene as S
import bells as B

SEED = 23
MEL_LEVEL, HARM_LEVEL, FIN_LEVEL = 0.34, 0.22, 0.26
PAD_S = 3.0


def build(tl, out_wav):
    B.reset_rng()
    rng = np.random.default_rng(SEED)
    total = tl["n_frames"] / tl["fps"]
    buf = np.zeros((2, int((total + PAD_S) * B.SR)))
    cache = {}

    def note(mm, kind):
        if (mm, kind) not in cache:
            cache[(mm, kind)] = B.bell(B.mtof(mm), kind=kind)
        return cache[(mm, kind)]

    for n in tl["notes"]:
        pan = float(np.clip(S.bar_x(n["bar"]) / 15.0, -0.75, 0.75))
        if n["kind"] == "melody":
            B.add(buf, note(n["pitch"], "lead"), n["t"], MEL_LEVEL * (1 + rng.uniform(-0.05, 0.05)), pan)
        elif n["kind"] == "harmony":
            B.add(buf, note(n["pitch"], "inner"), n["t"], HARM_LEVEL * (1 + rng.uniform(-0.05, 0.05)), pan)
        else:
            B.add(buf, note(n["pitch"], "inner"), n["t"], FIN_LEVEL, pan)
            B.add(buf, note(n["pitch"], "lead"), n["t"], FIN_LEVEL * 0.6, pan)

    ct = tl["coin_hub_t"]
    y, g = B.impact_sound("ball", 9.0, rng)
    B.add(buf, y, ct, 0.22, 0.0)
    B.add(buf, note(91, "spark"), ct + 0.02, 0.10, 0.0)
    for j, p in enumerate(S.PITCHES):
        B.add(buf, note(p + 12, "spark"), ct + 0.18 + 0.065 * j, 0.085, -0.6 + 1.2 * j / (S.NB - 1))

    ft = tl["finale_t"]
    for j, p in enumerate(reversed(S.PITCHES)):
        B.add(buf, note(p + 12, "spark"), ft + 0.10 + 0.06 * j, 0.07, 0.6 - 1.2 * j / (S.NB - 1))

    for im in tl["impacts"]:
        pan = float(np.clip(im["x"] / 18.0, -0.7, 0.7))
        y, g = B.impact_sound(im["kind"], im["speed"], rng)
        B.add(buf, y, im["t"], g * (0.55 if im["kind"] == "floor" else 0.45), pan)

    B.write_wav(out_wav, B.master(buf, total))
