#!/usr/bin/env python3
"""One command for a marble table-game Short. Curling (the default): eight marbles take turns rolling up a felt lane
toward a painted house, knocking each other around, and the one closest to the centre wins. Pool (EPISODE=pool):
a white cue marble breaks a rack of eight and keeps potting until one coloured marble is left. Mini golf
(EPISODE=golf): every colour putts once past a wooden wall, and the first marble in the hole wins. Real physics (sim.py)
decides everything; rendered on the CPU with ../marble-raytrace-kit (one path-traced static set, marbles painted on
every frame), text and sound from the channel's kits.

Usage:
  python3 make_video.py                         # -> build/Marble_Curling.mp4 + build/thumbnail.png/.jpg
  python3 make_video.py --stills 30,300,640
  python3 make_video.py --thumb-only [--thumb-frame N]
  PREVIEW=1 python3 make_video.py --stills 300  # half-size set and frames
  python3 sim.py --search 1-300                 # rank games for a new episode, then SEED=<n>
Environment: SEED (default settings.SHIPPED_SEED), EPISODE, WATERMARK, WORKERS, CRF, BUILD_DIR, PREVIEW.
"""
import argparse
import os
import pickle
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "marble-raytrace-kit")
sys.path.insert(0, HERE)
sys.path.insert(0, KIT)

ap = argparse.ArgumentParser()
ap.add_argument("--stills", default="")
ap.add_argument("--thumb-only", action="store_true")
ap.add_argument("--no-thumb", action="store_true")
ap.add_argument("--thumb-frame", type=int, default=None)
ap.add_argument("--max-frames", type=int, default=None)
ap.add_argument("--worker", nargs=3, metavar=("F0", "F1", "OUT"))
args = ap.parse_args()

import numpy as np
from PIL import Image

import settings as C
import scene as S
import table as TB
import bake
import sim as SIM
import timeline as TL
import overlays
import audio
import tracers
import compositor as CO
import pipeline as P

BUILD = C.BUILD
MESH_BIN = os.path.join(BUILD, "mesh.bin")
TLP = os.path.join(BUILD, "timeline.pkl")
G, GT, SC = os.path.join(BUILD, "g"), os.path.join(BUILD, "gt"), os.path.join(BUILD, "scene.txt")
log = P.log


def static_render():
    S.write_scene(SC, os.path.basename(MESH_BIN), 2 * S.W, 2 * S.H, *C.STATIC_SAMPLES)
    binary = tracers.build("meshtrace", BUILD)
    log("static set: path tracing (cached after the first run)...")
    fresh = tracers.render_static(binary, SC, G, G + ".log", deps=[MESH_BIN])
    if fresh or not os.path.exists(GT + "_D.f32") or os.path.getmtime(GT + "_D.f32") < max(
            os.path.getmtime(os.path.join(HERE, "bake.py")), os.path.getmtime(os.path.join(HERE, "settings.py"))):
        bake.bake(G, GT, log)


def env_table():
    """Lighting for every marble position over the felt (0.5-radius grid), from meshtrace's env mode."""
    out = os.path.join(BUILD, "env.npz")
    gx = np.arange(C.X0, C.X1 + 0.01, 0.5)
    gz = np.arange(C.Z0, C.Z1 + 0.01, 0.5)
    X, Z = np.meshgrid(gx, gz, indexing="ij")
    Y = np.full_like(X, C.FELT_Y + C.R)
    pts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    key = tracers.file_hash(SC, MESH_BIN)
    if os.path.exists(out) and str(np.load(out)["key"]) == key:
        return
    log(f"marble lighting: {len(pts)} positions...")
    res = tracers.env_query(tracers.build("meshtrace", BUILD), SC, pts, BUILD)
    np.savez(out, key=key, gx=gx, gz=gz, env=res.reshape(len(gx), len(gz), 21))


def make_env_fn():
    d = np.load(os.path.join(BUILD, "env.npz"))
    gx, gz, tab = d["gx"], d["gz"], d["env"]

    def env_fn(f, mi, c):
        fx = np.clip((c[0] - gx[0]) / (gx[1] - gx[0]), 0, len(gx) - 1.001)
        fz = np.clip((c[2] - gz[0]) / (gz[1] - gz[0]), 0, len(gz) - 1.001)
        i, k = int(fx), int(fz)
        a, b = fx - i, fz - k
        e = (tab[i, k] * (1 - a) * (1 - b) + tab[i + 1, k] * a * (1 - b) + tab[i, k + 1] * (1 - a) * b +
             tab[i + 1, k + 1] * a * b)
        return float(e[0]), e[1:19].reshape(6, 3).astype(np.float64), float(e[19]), float(e[20])

    return env_fn


def glow_list(tl):
    """Curling: the button glows in the colour of whoever leads (one glow element per colour, lit while it leads,
    with a pulse when it takes the lead). Pool: nothing glows."""
    if C.GAME != "curling":
        return []
    leads = [(t, v[1]) for t, k, v in tl["events"] if k == "lead"]
    t_meas = next(t for t, k, _ in tl["events"] if k == "measure")
    t_win = next(t for t, k, _ in tl["events"] if k == "winner")
    win_i = tl["names"].index(tl["winner"])
    out = []
    a, dec = C.BUTTON_GLOW
    for i, col in enumerate(tl["colors"]):
        holds, evs = [], []
        for k, (t, j) in enumerate(leads):
            if j != i:
                continue
            t1 = leads[k + 1][0] if k + 1 < len(leads) else t_meas
            holds.append((t, t1))
            evs.append((t, a, dec))
        if i == win_i:
            holds.append((t_win, tl["n_frames"] / C.FPS + 1))
            evs += [(t_win, 0.8, 0.6), (t_win + 0.5, 0.5, 0.5)]
        if holds:
            out.append(dict(oid=TB.OID_BUTTON, col=S.srgb2lin(col), events=evs, hold=holds))
    return out


def compositor(watermark):
    CO.configure(S)
    CO.WATERMARK_Y = C.WATERMARK_Y
    with open(TLP, "rb") as fh:
        tl = pickle.load(fh)
    comp = CO.Compositor(GT, tl["pos"], tl["vis"], tl["colors"], glow_list(tl), titles=[],
                         watermark=watermark or None, env_fn=make_env_fn(), hold_level=C.GLOW_HOLD)
    ov = overlays.Overlay(tl, lambda p: S.project(p)[:2])
    return comp, ov, tl


def frame(comp, ov, tl, f, text=True):
    img = comp.render(f, title=False, watermark=text)
    return ov.draw(img, f, tl["pos"]) if text else img


def render_part(f0, f1, outp):
    comp, ov, tl = compositor(C.WATERMARK)
    tmp = outp[:-4] + ".part.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}", "-r",
           str(S.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(C.CRF), "-pix_fmt",
           "yuv420p", "-g", "60", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for f in range(f0, f1):
        p.stdin.write(frame(comp, ov, tl, f).tobytes())
        if (f - f0) % 60 == 0:
            print(f"[{f0}-{f1}] frame {f} elapsed {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
    p.stdin.close()
    rc = p.wait()
    if rc == 0:
        os.replace(tmp, outp)
    return rc


def tame_peaks(parts, wav, out):
    """The kit's mux limits the soundtrack's sample peaks, but the AAC encode of these clacks can still overshoot
    0 dBFS (pool came out at +0.5 and golf at +1.2 dBFS true peak). If the finished file's true peak is above
    -1 dBFS, mux it again with a firmer limiter (TAME_LIMIT); the loudness then lands a little under -13 LUFS."""
    tp = P.loudness(out)[1]
    if tp <= -1.0:
        return
    integ, _ = P.loudness(wav)
    af = f"volume={P.LOUDNESS - integ:.2f}dB,alimiter=limit={C.TAME_LIMIT:.2f}:level=false"
    tmp = out[:-4] + ".tame.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", af, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, out)
    i2, tp2 = P.loudness(out)
    log(f"true peak {tp:+.1f} dBFS: muxed again with a limiter at {C.TAME_LIMIT:.2f} -> {i2:.1f} LUFS, {tp2:+.1f} dBFS")


def thumb_frame(tl):
    """Default thumbnail: curling, the moment the last shot reaches the house (everyone on the felt, no text);
    pool, just after the break."""
    shots = [t for t, k, _ in tl["events"] if k == "shot"]
    if C.GAME == "curling":
        t = shots[-1] + 0.9
    elif C.GAME == "golf":
        t = next(t for t, k, _ in tl["events"] if k == "hole") - 0.25
    else:
        t = shots[0] + 0.35
    return min(tl["n_frames"] - 1, int(t * C.FPS))


def main():
    os.makedirs(BUILD, exist_ok=True)
    if args.worker:
        sys.exit(render_part(int(args.worker[0]), int(args.worker[1]), args.worker[2]))
    TB.build_mesh(log).write(MESH_BIN)
    static_render()
    seed = C.SEED or C.SHIPPED_SEED
    simd = SIM.run(seed)
    log(f"game: seed {seed}, {SIM.score(simd)[1]}")
    tl = TL.build(simd, log)
    with open(TLP, "wb") as fh:
        pickle.dump(tl, fh)
    env_table()
    if args.stills or args.thumb_only:
        comp, ov, tl = compositor(C.WATERMARK)
        for f in [int(x) for x in args.stills.split(",") if x]:
            p = os.path.join(BUILD, f"still_{f:04d}.png")
            Image.fromarray(frame(comp, ov, tl, f)).save(p)
            log(p)
        if args.thumb_only:
            f = args.thumb_frame if args.thumb_frame is not None else thumb_frame(tl)
            img = frame(comp, ov, tl, f, text=False)
            Image.fromarray(img).save(os.path.join(BUILD, "thumbnail.png"))
            Image.fromarray(img).save(os.path.join(BUILD, "thumbnail.jpg"), quality=92)
            log(f"thumbnail (frame {f})")
        return
    wav = os.path.join(BUILD, "sound.wav")
    audio.build(tl, wav, log)
    nfr = min(tl["n_frames"], args.max_frames or tl["n_frames"])
    cuts = [round(nfr * i / C.WORKERS) for i in range(C.WORKERS + 1)]
    jobs = [(cuts[i], cuts[i + 1], os.path.join(BUILD, f"part_{i:02d}.mp4")) for i in range(C.WORKERS)]
    log(f"rendering {nfr} frames in {len(jobs)} parts...")
    procs = [subprocess.Popen([sys.executable, __file__, "--worker", str(a), str(b), o]) for a, b, o in jobs]
    if any(p.wait() for p in procs):
        sys.exit("a render worker failed")
    out = os.path.join(BUILD, C.FILE + ".mp4")
    P.mux([j[2] for j in jobs], wav, out)
    tame_peaks([j[2] for j in jobs], wav, out)
    log(f"video -> {out}")
    if not args.no_thumb:
        comp, ov, tl = compositor(C.WATERMARK)
        f = args.thumb_frame if args.thumb_frame is not None else thumb_frame(tl)
        img = frame(comp, ov, tl, f, text=False)
        Image.fromarray(img).save(os.path.join(BUILD, "thumbnail.png"))
        Image.fromarray(img).save(os.path.join(BUILD, "thumbnail.jpg"), quality=92)
        log(f"thumbnail (frame {f})")


if __name__ == "__main__":
    main()
