#!/usr/bin/env python3
"""The Marble Jukebox, episode 1 (Minuet in G): static set path-traced once, marbles composited per frame.

  python3 make_video.py                 -> build/Marble_Jukebox_Minuet.mp4 + thumbnail.png
  python3 make_video.py --stills 300,500
Environment: WATERMARK (default none), WORKERS (2), CRF (17), MARBLE_RES (e.g. 540x960 for a draft).
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ap = argparse.ArgumentParser()
ap.add_argument("--stills", default="")
ap.add_argument("--no-thumb", action="store_true")
ap.add_argument("--thumb-frame", type=int, default=None)
ap.add_argument("--worker", nargs=3, metavar=("F0", "F1", "OUT"))
args = ap.parse_args()

import numpy as np
from PIL import Image

import scene as S
import timeline
import music
import tracers
import compositor as C
import pipeline as P

BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build", f"{S.W}x{S.H}"))
WATERMARK = os.environ.get("WATERMARK", "")
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
SAMPLES = tuple(int(v) for v in os.environ.get("SAMPLES", "49,64").split(","))
NOTE_GLOW = (1.0, 0.30)
NEON_GLOW = (0.85, 0.45)
SWEEP_GLOW = (0.9, 0.40)
GPREFIX = os.path.join(BUILD, "g")
SCENE_TXT = os.path.join(BUILD, "scene.txt")
MESH = os.path.join(BUILD, "mesh.bin")
log = P.log


def static_render():
    os.makedirs(BUILD, exist_ok=True)
    S.build_mesh().write(MESH)
    S.write_scene(SCENE_TXT, os.path.basename(MESH), 2 * S.W, 2 * S.H, *SAMPLES)
    binary = tracers.build("meshtrace", BUILD)
    log("static set: path tracing (cached after the first run)...")
    if tracers.render_static(binary, SCENE_TXT, GPREFIX, GPREFIX + ".log", deps=[MESH]):
        log("static set rendered")
    return binary


def env_table(binary):
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    pos, vis = m["pos"], m["vis"]
    nf, nm = vis.shape
    keys, pts = {}, []
    idx = np.full((nf, nm), -1, np.int64)
    for f in range(nf):
        for j in range(nm):
            if not vis[f, j]:
                continue
            k = tuple(np.round(pos[f, j], 3))
            if k not in keys:
                keys[k] = len(pts)
                pts.append(pos[f, j])
            idx[f, j] = keys[k]
    log(f"marble lighting: {len(pts)} positions...")
    res = tracers.env_query(binary, SCENE_TXT, np.array(pts, np.float32), BUILD)
    env = np.full((nf, nm, 21), np.nan, np.float32)
    ok = idx >= 0
    env[ok] = res[idx[ok]]
    np.savez_compressed(os.path.join(BUILD, "env.npz"), env=env)


def neon_angles(i):
    span = (math.pi - 2 * math.radians(7.0)) / S.NB
    a1 = math.pi - math.radians(7.0) - span * i
    return a1 - span, a1


def compositor(watermark):
    C.configure(S)
    tl = json.load(open(os.path.join(BUILD, "timeline.json")))
    m = np.load(os.path.join(BUILD, "marbles.npz"))
    envtab = np.load(os.path.join(BUILD, "env.npz"))["env"]
    ct, ft = tl["coin_hub_t"], tl["finale_t"]
    glows = []
    for i in range(S.NB):
        ev = [(n["t"], *NOTE_GLOW) for n in tl["notes"] if n["bar"] == i]
        ev += [(ct + 0.20 + 0.065 * i, *SWEEP_GLOW), (ft + 0.10 + 0.06 * (S.NB - 1 - i), *SWEEP_GLOW)]
        glows.append(dict(oid=S.OID_BAR0 + i, col=S.srgb2lin(S.BAR_SRGB[i]), events=ev))
    for i in range(S.NB):
        ev = [(ct + 0.16 + 0.065 * i, *SWEEP_GLOW), (ft + 0.06 + 0.06 * (S.NB - 1 - i), *SWEEP_GLOW)]
        glows.append(dict(oid=S.OID_RAY0 + i, col=S.srgb2lin(S.BAR_SRGB[i]), events=ev,
                          hold=[tuple(h) for h in tl["ray_hold"][i]]))
    for i in range(S.NB):
        ev = [(n["t"], *NEON_GLOW) for n in tl["notes"] if n["bar"] == i]
        ev += [(ct + 0.12 + 0.065 * i, *SWEEP_GLOW), (ft + 0.02 + 0.06 * (S.NB - 1 - i), *SWEEP_GLOW)]
        glows.append(dict(oid=S.OID_NEON0 + i, col=S.srgb2lin(S.BAR_SRGB[i]), events=ev))
    glows.append(dict(oid=S.OID_HUB, col=S.srgb2lin((255, 214, 120)), events=[(ct, 0.55, 0.5)]))

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        if not np.isfinite(e[0]):
            return None
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    def spill(k, c):
        if k < S.NB:
            L = S.bar_len(k) / 2
            return np.array([min(max(c[0], S.bar_x(k) - S.BAR_W / 2), S.bar_x(k) + S.BAR_W / 2), S.BAR_TOP_Y,
                             min(max(c[2], -L), L)])
        if k < 2 * S.NB:
            i = k - S.NB
            d = S.ray_dir(i)
            a = S.HUB + d * (S.HUB_R - 0.8)
            b = S.ray_end(i)
            q = np.array([c[0], c[1]])
            u = np.clip(np.dot(q - a, b - a) / np.dot(b - a, b - a), 0, 1)
            p = a + (b - a) * u
            return np.array([p[0], p[1], S.PATH_Z - S.R - 0.2])
        if k < 3 * S.NB:
            a0, a1 = neon_angles(k - 2 * S.NB)
            ang = math.atan2(c[1] - S.ARCH_C[1], c[0] - S.ARCH_C[0])
            ang = min(max(ang, a0), a1)
            return np.array([S.ARCH_C[0] + S.NEON_R * math.cos(ang), S.ARCH_C[1] + S.NEON_R * math.sin(ang), S.NEON_Z])
        return np.array([S.HUB[0], S.HUB[1], S.PATH_Z + 2.0])

    return C.Compositor(GPREFIX, m["pos"], m["vis"], tl["colors"], glows, titles=[],
                        watermark=watermark or None, env_fn=env_fn, spill_fn=spill, hold_level=0.32), tl


def thumbnail(comp, tl):
    f = args.thumb_frame
    if f is None:
        ts = [n["t"] for n in tl["notes"] if n["kind"] == "harmony"]
        f = int(round((ts[len(ts) // 2] + 0.02) * S.FPS))
    out = os.path.join(BUILD, "thumbnail.png")
    Image.fromarray(comp.render(f, title=False, watermark=False)).save(out)
    log(f"thumbnail (frame {f}) -> {out}")


def main():
    os.makedirs(BUILD, exist_ok=True)
    if args.worker:
        comp, _ = compositor(WATERMARK)
        sys.exit(C.render_video(comp, int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
    binary = static_render()
    tl, pos, vis = timeline.build(BUILD)
    log(f"timeline: {tl['n_frames']} frames ({tl['n_frames'] / S.FPS:.2f} s), {len(tl['notes'])} notes")
    env_table(binary)
    if args.stills:
        comp, _ = compositor(WATERMARK)
        for fs in [s for s in args.stills.split(",") if s]:
            p = os.path.join(BUILD, f"still_{int(fs):04d}.png")
            Image.fromarray(comp.render(int(fs))).save(p)
            log(p)
        return
    wav = os.path.join(BUILD, "music.wav")
    music.build(tl, wav)
    parts = P.run_workers([sys.executable, __file__], tl["n_frames"], WORKERS, BUILD, P.frame_costs(pos, vis))
    out = os.path.join(BUILD, "Marble_Jukebox_Minuet.mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    if not args.no_thumb:
        comp, _ = compositor(None)
        thumbnail(comp, tl)


if __name__ == "__main__":
    main()
