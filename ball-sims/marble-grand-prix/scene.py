"""Look, light and the broadcast cameras of the Marble Pop Grand Prix.

Every camera shares one world key light (so shadows match between cuts). A camera is (position, target, vertical
field of view). G-buffers are traced at 3840x2160 so the virtual camera can crop and zoom up to 2x.
"""
import math
import os
import types

import numpy as np

import track as T

W, H = 1920, 1080          # output frame
GW, GH = 2880, 1620        # canvas the virtual camera crops from (G-buffer = canvas; zoom up to 1.5x at full detail)
FPS = 30
R = 1.0
LIGHT_ANG = math.radians(10.0)
LIGHT_COL = np.array([2.45, 2.25, 2.0])
L_WORLD = np.array([-0.42, 1.0, 0.52])
L_WORLD = L_WORLD / np.linalg.norm(L_WORLD)
SKY_Z = np.array([0.30, 0.25, 0.46])
SKY_H = np.array([0.36, 0.30, 0.50])
FLOOR_LIN = np.array([0.40, 0.21, 0.10])
BG_TOP = np.array([0.05, 0.035, 0.09])
BG_BOT = np.array([0.13, 0.09, 0.22])
BG_GLOW = np.array([0.20, 0.10, 0.34])
BG_GLOW_POS = (0.8, 0.0)
BG_GLOW_RAD = 0.7
VIG = 0.0
EXPOSURE = 0.82
FOG = (1.0e6, 1.0e6)


def srgb2lin(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def tonemap(lin):
    x = np.maximum(lin, 0) * EXPOSURE
    y = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    y = np.clip(y, 0, 1)
    return np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055)


def vignette(sx, sy):
    return np.ones_like(sx)


def look_at(pos, target, roll=0.0):
    pos = np.asarray(pos, float)
    fwd = np.asarray(target, float) - pos
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    if roll:
        c, s = math.cos(roll), math.sin(roll)
        right, up = right * c + up * s, -right * s + up * c
    return pos, fwd, right, up


def P(sec, off, d=0.0, h=1.0):
    """A point on the track: section start + off along s."""
    return T.point(T.SEC_START[sec] + off, d, h)


# name: (position, target, fovy_deg)
def _cams():
    c = {}
    c["wide_front"] = ((30.0, 132.0, 168.0), (28.0, 10.0, -30.0), 40.0)
    c["wide_left"] = ((-150.0, 115.0, 125.0), (22.0, 14.0, -22.0), 36.0)
    c["top_down"] = ((34.0, 340.0, 18.0), (32.0, 0.0, -24.0), 28.0)
    c["grid_front"] = (tuple(P("launch", 16, 0.0, 6.5)), tuple(P("grid", 18, 0.0, 1.0)), 30.0)
    c["grid_side"] = ((62.0, 53.0, -24.0), (66.0, 46.0, -47.0), 34.0)
    c["launch_chase"] = ((97.0, 54.0, -45.0), (25.0, 40.0, -47.0), 36.0)
    c["hairpin_top"] = ((-6.0, 74.0, -6.0), (-19.0, 36.0, -34.0), 40.0)
    c["hairpin_low"] = ((-4.0, 40.5, -36.0), (-26.0, 37.5, -35.0), 46.0)
    c["esses_side"] = ((8.0, 44.0, 22.0), (6.0, 32.0, -20.0), 44.0)
    c["cork_top"] = ((46.0, 78.0, 30.0), (44.0, 18.0, 7.0), 42.0)
    c["cork_side"] = ((92.0, 30.0, 34.0), (45.0, 21.0, 8.0), 38.0)
    c["rainbow_headon"] = ((-6.0, 15.5, 22.0), (40.0, 12.0, 20.0), 30.0)
    c["rainbow_side"] = ((24.0, 22.0, 72.0), (24.0, 11.0, 18.0), 40.0)
    c["bowl"] = ((-30.0, 30.0, 58.0), (-3.0, 9.0, 4.0), 40.0)
    c["underpass_low"] = ((-24.0, 15.0, -58.0), (6.0, 9.0, -42.0), 48.0)
    c["underpass_long"] = ((38.0, 22.0, -98.0), (2.0, 8.0, -40.0), 40.0)
    c["lastchance"] = ((36.0, 16.0, -50.0), (17.0, 7.0, -66.0), 42.0)
    c["summit_side"] = (tuple(P("summit", 17, -33.0, 21.0)), tuple(P("summit", 17, 0.0, 0.5)), 32.0)
    c["summit_wide"] = ((40.0, 30.0, -128.0), (40.0, 6.0, -70.0), 40.0)
    c["launch_low"] = (tuple(P("launch", 30, -16.0, 6.5)), tuple(P("launch", 30, 0.0, 1.0)), 42.0)
    c["esses_low"] = (tuple(P("esses", 32, 14.0, 6.0)), tuple(P("esses", 32, 0.0, 1.0)), 46.0)
    c["summit_back"] = (tuple(P("summit", 16, 26.0, 7.0)), tuple(P("summit", 17, 0.0, 1.5)), 36.0)
    c["finish_headon"] = (tuple(P("summit", 40, 0.0, 6.0)), tuple(P("summit", 12, 0.0, 1.0)), 30.0)
    c["tube_low"] = ((104.0, 7.0, -32.0), (84.0, 24.0, -58.0), 50.0)
    c["tube_top"] = ((98.0, 60.0, -28.0), (78.0, 46.0, -50.0), 40.0)
    c["room_wide"] = ((205.0, 120.0, 150.0), (20.0, 50.0, -90.0), 46.0)
    # close-ups: telephoto, above the road, looking back at the oncoming marbles
    c["launch_head"] = head("launch", 58, 28, h=4.5, fov=24)
    c["hairpin_head"] = head("hairpin", 34, 26, h=4.0, fov=28)
    c["esses_head"] = head("esses", 26, 22, h=3.8, fov=26)
    c["rainbow_tail"] = head("rainbow", 24, 22, h=4.0, fov=26)
    c["bowl_head"] = head("bowl", 36, 26, h=4.2, fov=26)
    c["chicane_head"] = head("underpass", 26, 30, h=4.0, fov=24)
    c["lastchance_head"] = head("summit", 4, 24, h=3.6, fov=28)
    # far away: the whole circuit small in the bedroom
    c["wide_left_t"] = ((-150.0, 115.0, 125.0), (22.0, 14.0, -22.0), 25.0)
    c["wide_back"] = ((215.0, 160.0, -190.0), (30.0, 12.0, -20.0), 30.0)
    return c


def head(sec, off, back, h=4.0, d=0.0, fov=26.0, th=1.0):
    """Camera above the road at sec+off, looking back `back` units at the oncoming marbles."""
    return (tuple(P(sec, off, d, h)), tuple(P(sec, off - back, 0.0, th)), fov)


CLOSE_CAMS = ("launch_head", "hairpin_head", "esses_head", "rainbow_tail", "bowl_head", "chicane_head",
              "lastchance_head")
FAR_CAMS = ("wide_left_t", "wide_back", "wide_front", "top_down", "room_wide")


CAMS = _cams()


def light_dir():
    return L_WORLD


def write_scene(path, name, meshpath, w, h, ns, na, cam=None):
    pos, fwd, right, up = look_at(*CAMS[name][:2]) if cam is None else cam
    fovy = math.radians(CAMS[name][2]) if cam is None else cam[4]
    with open(path, "w") as f:
        f.write(f"res {w} {h}\n")
        f.write("cam " + " ".join(f"{v:.9g}" for v in [*pos, *fwd, *right, *up, math.tan(fovy / 2), 0.0, 0.0]) + "\n")
        f.write("light " + " ".join(f"{v:.9g}" for v in [*L_WORLD, LIGHT_ANG, *LIGHT_COL]) + "\n")
        f.write("sky " + " ".join(f"{v:.9g}" for v in [*SKY_Z, *SKY_H]) + "\n")
        f.write("floor " + " ".join(f"{v:.9g}" for v in FLOOR_LIN) + "\n")
        f.write(f"fog {FOG[0]} {FOG[1]}\n")
        f.write("bg " + " ".join(f"{v:.9g}" for v in [*BG_TOP, *BG_BOT, *BG_GLOW, *BG_GLOW_POS, BG_GLOW_RAD, VIG,
                                                       EXPOSURE]) + "\n")
        f.write(f"samples {ns} {na}\n")
        f.write(f"mesh {meshpath}\n")


def module_for(name, w=GW, h=GH):
    """A scene 'module' for the compositor: camera, light and look at the canvas size."""
    pos, tgt, fov = CAMS[name]
    m = types.SimpleNamespace()
    m.W, m.H, m.FPS, m.R = w, h, FPS, R
    m.LIGHT_ANG, m.LIGHT_COL = LIGHT_ANG, LIGHT_COL
    m.SKY_Z, m.SKY_H, m.FLOOR_LIN, m.EXPOSURE = SKY_Z, SKY_H, FLOOR_LIN, EXPOSURE
    m.CAM_FOVY = math.radians(fov)
    m.CAM_SHIFT = (0.0, 0.0)
    cam = look_at(pos, tgt)
    m.camera = lambda: cam
    m.light_dir = light_dir
    m.vignette = vignette
    m.tonemap = tonemap
    m.srgb2lin = srgb2lin
    m.name = name
    return m


def project(name, p, w=GW, h=GH):
    pos, tgt, fov = CAMS[name]
    pos, fwd, right, up = look_at(pos, tgt)
    d = np.asarray(p, float) - pos
    zc = d @ fwd
    th = math.tan(math.radians(fov) / 2)
    nx = (d @ right) / (zc * th * (w / h))
    ny = (d @ up) / (zc * th)
    return (nx + 1) * 0.5 * w, (1 - ny) * 0.5 * h, zc
