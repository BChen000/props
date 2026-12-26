#!/usr/bin/env python3
"""One command for a staircase marble music Short in one of the new staircase designs: marbles hop down the tiles
one per beat, each hit playing the next note of the song; rounds with more and more marbles; no words on screen.

Usage:
  python3 make_video.py christmas-tree            # spiral tree staircase -> build/christmas-tree/<file>.mp4
  python3 make_video.py pop-goes-the-weasel       # zigzag staircase
  python3 make_video.py christmas-tree --stills 300,900      # PNG stills only
  python3 make_video.py christmas-tree --thumb-only          # just the thumbnail
Options: --thumb-frame N (default: the busiest beat of the last round), --no-thumb.
Environment: WORKERS (2), CRF (17), SPLIT (balanced | even), MARBLE_BPM (the song's bpm), BUILD_DIR,
STATIC_SAMPLES (49,64; 9,16 for quick drafts with MARBLE_RES=540x960).

Steps: design mesh + two static path traces, tiles white and tiles black (meshtrace, cached by scene + mesh hash)
-> choreography + catcher physics -> marble lighting table (meshtrace env mode) -> music -> tiles recoloured per
frame (each round's first marble paints its gradient down the stairs, palette.py) and marbles composited in WORKERS
processes -> concat -> AAC at -13 LUFS -> thumbnail.
"""
import argparse
import importlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "marble-raytrace-kit")
sys.path.insert(0, HERE)
sys.path.insert(0, KIT)

# ===================================================================== SETTINGS (shipped values)
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build"))
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
STATIC_SAMPLES = tuple(int(v) for v in os.environ.get("STATIC_SAMPLES", "49,64").split(","))   # key / ambient spp
GLOW_DECAY = 0.20               # s, tile glow after a hit
FINALE_GLOW = (1.0, 0.55)       # finale sweep: amplitude, decay (s)
FINALE_STEP = 0.030             # s between tiles in the finale sweep (top to bottom)
FLASH_GLOW = (0.85, 0.30)       # the "pop" flash: every tile, a quick wave down the stairs
FLASH_STEP = 0.012
# ================================================================= END SETTINGS

from songs import SONGS

ap = argparse.ArgumentParser()
ap.add_argument("song", choices=sorted(SONGS))
ap.add_argument("--stills", default="")
ap.add_argument("--thumb-only", action="store_true")
ap.add_argument("--no-thumb", action="store_true")
ap.add_argument("--thumb-frame", type=int, default=None)
ap.add_argument("--worker", nargs=3, metavar=("F0", "F1", "OUT"))
args = ap.parse_args()
SONG = SONGS[args.song]
os.environ.setdefault("MARBLE_BPM", str(SONG["bpm"]))

import numpy as np
from PIL import Image

import look
import designs
LOOK = dict(designs.look_of(SONG["design"]), **SONG.get("look", {}))
look.set_hue(LOOK.get("hue", 0.0), LOOK.get("sat", 1.0), LOOK.get("bright", 1.0))
D = importlib.import_module("designs." + SONG["design"])
designs.sync_look(D)
import choreo
import music
import tracers
import compositor as C
import pipeline as P
import palette

SONG_DIR = os.path.join(BUILD, args.song)
GPREFIX = os.path.join(SONG_DIR, "gw")          # tiles white
GPREFIX_B = os.path.join(SONG_DIR, "gb")        # tiles black (their specular highlights only)
SCENE_TXT = os.path.join(SONG_DIR, "scene.txt")
SCENE_B = os.path.join(SONG_DIR, "scene_black.txt")
MESH = os.path.join(SONG_DIR, "mesh.bin")
MESH_B = os.path.join(SONG_DIR, "mesh_black.bin")
GPREFIX_I = os.path.join(SONG_DIR, "gi")        # glass tiles: an opaque pass, only for the object ids
SCENE_I = os.path.join(SONG_DIR, "scene_ids.txt")
MESH_I = os.path.join(SONG_DIR, "mesh_ids.bin")
ID_PASS = getattr(D, "ID_PASS", False)
log = P.log


def static_render():
    """Two path traces of the set: tiles white and tiles black (see palette.py); each is cached by its hash."""
    os.makedirs(SONG_DIR, exist_ok=True)
    binary = tracers.build("meshtrace", BUILD)
    for alb, mesh, scene, prefix in ((palette.WHITE, MESH, SCENE_TXT, GPREFIX), (0.0, MESH_B, SCENE_B, GPREFIX_B)):
        D.build_mesh(tile_alb=(alb, alb, alb)).write(mesh)
        D.write_scene(scene, os.path.basename(mesh), 2 * D.W, 2 * D.H, *STATIC_SAMPLES)
        log(f"static set ({'white' if alb else 'black'} tiles): path tracing (cached after the first run)...")
        if tracers.render_static(binary, scene, prefix, prefix + ".log", deps=[mesh]):
            log("static set rendered")
    if ID_PASS:
        D.build_mesh(opaque=True).write(MESH_I)
        D.write_scene(SCENE_I, os.path.basename(MESH_I), 2 * D.W, 2 * D.H, 1, 1)
        log("object ids of the glass tiles: an opaque pass...")
        tracers.render_static(binary, SCENE_I, GPREFIX_I, GPREFIX_I + ".log", deps=[MESH_I])
    return binary


def env_table(binary):
    """Lighting of every distinct visible marble position (key-light visibility, ambient cube, gap, shadow reach)."""
    m = np.load(os.path.join(SONG_DIR, "marbles.npz"))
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
    res = tracers.env_query(binary, SCENE_TXT, np.array(pts, np.float32), SONG_DIR)
    env = np.full((nf, nm, 21), np.nan, np.float32)
    ok = idx >= 0
    env[ok] = res[idx[ok]]
    np.savez_compressed(os.path.join(SONG_DIR, "env.npz"), env=env)


def compositor():
    C.configure(D)
    tl = json.load(open(os.path.join(SONG_DIR, "timeline.json")))
    m = np.load(os.path.join(SONG_DIR, "marbles.npz"))
    envtab = np.load(os.path.join(SONG_DIR, "env.npz"))["env"]
    n_rounds = len(SONG["offsets"])
    names = (list(D.ROUND_PALETTES) * n_rounds)[:n_rounds]
    start = getattr(D, "START_PALETTE", None)       # the colours before the first marble, which then paints round 0's
    colors = palette.Repaint(D, ([start] if start else []) + names,
                             palette.switch_times(D, tl, n_rounds, start=bool(start)))
    if hasattr(D, "part_colors"):                   # a design with parts painted their own colours (rainbow_bands)
        colors = D.part_colors(tl)
    end = tl["n_frames"] / D.FPS + 1.0
    glows = []
    for k in range(D.T):
        ev = [(t, 1.0, GLOW_DECAY) for t in sorted({h["t"] for h in tl["hits"] if h["tile"] == k})]   # a row: one flash
        ev.append((tl["finale_t"] + 0.035 + k * FINALE_STEP, *FINALE_GLOW))
        ev += [(t + k * FLASH_STEP, *FLASH_GLOW) for t in tl.get("flashes", [])]
        glows.append(dict(oid=D.OID_TILE0 + k, col=colors(0.0)[k], events=ev, hold=[(-1.0, end)]))
    n_tiles = len(glows)
    glows += D.extra_glows(tl)

    def env_fn(f, mi, c):
        e = envtab[f, mi]
        if not np.isfinite(e[0]):
            return None
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    def spill(k, c):
        return D.spill(k, c) if k < n_tiles else None

    comp = palette.PaletteCompositor(GPREFIX, GPREFIX_B, [g["oid"] for g in glows[:n_tiles]], colors, m["pos"],
                                     m["vis"], tl["colors"], glows, titles=[], watermark=None, env_fn=env_fn,
                                     hidden_fn=lambda mi, c: D.hidden(c), spill_fn=spill,
                                     hold_level=getattr(D, "BASE_GLOW", 0.0),
                                     id_prefix=GPREFIX_I if ID_PASS else None, paint=getattr(D, "PAINT", ()))
    return comp, tl, m


def pick_thumb_frame(tl, m):
    """Of the last round's beats, the one with the most marbles on the stairs (the middle one of ties), one frame
    after the hit."""
    pos, vis = m["pos"], m["vis"]
    last_round = max(r for r, _ in tl["entries"])
    beats = sorted({h["beat"] for h in tl["hits"] if h["round"] == last_round})
    counts = []
    for b in beats:
        f = min(int(round((tl["t0"] + b * tl["tau"]) * D.FPS)) + 1, tl["n_frames"] - 1)
        on = sum(1 for h in tl["hits"] if h["beat"] == b)
        counts.append((on, f))
    most = max(c for c, _ in counts)
    frames = [f for c, f in counts if c == most]
    return frames[len(frames) // 2]


def thumbnail():
    comp, tl, m = compositor()
    f = args.thumb_frame if args.thumb_frame is not None else pick_thumb_frame(tl, m)
    out = os.path.join(SONG_DIR, "thumbnail.png")
    Image.fromarray(comp.render(f, title=False, watermark=False)).save(out)
    log(f"thumbnail (frame {f}) -> {out}")


def main():
    if args.worker:
        comp, _, _ = compositor()
        sys.exit(C.render_video(comp, int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
    need = choreo.beats_needed(SONG, D.T)
    if len(SONG["melody"]) < need:
        log(f"warning: the rounds play {need} beats but the melody has {len(SONG['melody'])}; extra beats ring C6")
    binary = static_render()
    tl, _, _ = choreo.build(D, SONG, SONG_DIR)
    log(f"timeline: {tl['n_frames']} frames ({tl['n_frames'] / D.FPS:.2f} s), {len(tl['entries'])} marbles, "
        f"{len(tl['impacts'])} catcher impacts")
    env_table(binary)
    if args.stills or args.thumb_only:
        if args.stills:
            comp, _, _ = compositor()
            for fs in args.stills.split(","):
                p = os.path.join(SONG_DIR, f"still_{int(fs):04d}.png")
                Image.fromarray(comp.render(int(fs))).save(p)
                log(p)
        if args.thumb_only:
            thumbnail()
        return
    wav = os.path.join(SONG_DIR, "music.wav")
    music.build(tl, SONG, D, wav)
    m = np.load(os.path.join(SONG_DIR, "marbles.npz"))
    parts = P.run_workers([sys.executable, __file__, args.song], tl["n_frames"], WORKERS, SONG_DIR,
                          P.frame_costs(m["pos"], m["vis"]))
    out = os.path.join(SONG_DIR, SONG["file"] + ".mp4")
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    if not args.no_thumb:
        thumbnail()


if __name__ == "__main__":
    main()
