"""Staircase designs. Each module is a scene for ../../marble-raytrace-kit/compositor.py and ../choreo.py.

The studio colour (LOOK = hue, sat, bright) has to be applied to look.py before a design module copies the look
values, so read it with look_of() first, call look.set_hue(), import the design, then sync_look() it.
"""
import ast
import os

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ("spiral_ring", "zigzag", "wide", "thin", "star_stairs", "rainbow_arch", "stepping_stones", "diamond_slalom",
         "giant_steps", "helix_piano", "heart_sweep", "pill_wave", "wood_terraces", "octagon_s", "pillar_spiral",
         "facing_stairs", "wood_rainbow", "glass_stairs", "metal_stairs", "brick_stairs", "rising_stairs",
         "rainbow_bricks", "candy_rise", "rainbow_bands", "cake_stairs")


def look_of(name):
    """The LOOK dict of a design, read from its source without importing it."""
    src = open(os.path.join(HERE, name + ".py")).read()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "LOOK" for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def sync_look(D):
    """Copies look.py's (recoloured) studio values into an imported design module."""
    import look
    for k in ("FLOOR_LIN", "SKY_Z", "SKY_H", "DARK_LIN"):
        setattr(D, k, getattr(look, k))


def gradient(keys, n):
    """n sRGB colours blended evenly (in linear light) through the key colours."""
    import numpy as np
    from look import srgb2lin
    lin = np.array([srgb2lin(c) for c in keys])
    out = []
    for i in range(n):
        u = i / (n - 1) * (len(keys) - 1)
        j = min(int(u), len(keys) - 2)
        f = u - j
        c = lin[j] * (1 - f) + lin[j + 1] * f
        s = np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)
        out.append(tuple(int(round(v * 255)) for v in np.clip(s, 0, 1)))
    return out
