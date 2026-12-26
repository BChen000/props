#!/usr/bin/env python3
"""One command for a rainbow-staircase Short with a rule (episodes/<name>.py):

  python3 make_video.py vanish       # every round one step drops away and the marbles leap the gap
  python3 make_video.py bigger       # every round the marbles are bigger and the notes are deeper
  python3 make_video.py faster       # every round it gets faster, with comet tails
  python3 make_video.py nonstop      # marbles hop down and back up for ever, until every step is full
  python3 make_video.py swap         # two staircases: every hop is a jump across to the other one, past the marble coming back
  python3 make_video.py doubling     # twice as many marbles every round, two by two
  python3 make_video.py paint        # white marbles take the colour of every step they touch
  python3 make_video.py home         # every marble hops down until it finds the step of its own colour, and stays
  python3 make_video.py snowfall     # marbles knock the snow off a snowed-in staircase, in falling snow
  python3 make_video.py invisible    # the steps can only be seen while a marble hits them
  python3 make_video.py trampoline   # one step throws the marbles into the sky, higher every round
  python3 make_video.py rewind       # down the stairs, then everything runs backwards at double speed, and it loops
Options: --stills 100,400 (PNG stills only), --check (timeline and music only), --thumb-only, --no-thumb.
Environment: BUILD_DIR, MARBLE_RES (540x960 for drafts), STATIC_SAMPLES (49,64; 9,16 for drafts), WORKERS, CRF.

Steps: static set (path-traced once) -> poses of moving steps -> choreography and tray physics -> music -> frames in
2 workers -> mp4 at -13 LUFS -> thumbnail (a frame, no words).
"""
import argparse
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "marble-raytrace-kit")
CLASSIC = os.path.join(HERE, "..", "marble-stairs-song")
for p in (CLASSIC, KIT, HERE):              # HERE first: this folder's music.py, then the kit, then the classic stairs
    sys.path.insert(0, p)

# ===================================================================== SETTINGS
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build"))
WORKERS = int(os.environ.get("WORKERS", "2"))
CRF = int(os.environ.get("CRF", "17"))
STATIC_SAMPLES = tuple(int(v) for v in os.environ.get("STATIC_SAMPLES", "49,64").split(","))
GLOW_DECAY, FINALE_DECAY = 0.20, 0.50
PAINT_S = 0.10          # s a marble takes to change colour
# ================================================================= END SETTINGS

ap = argparse.ArgumentParser()
ap.add_argument("episode", choices=sorted(f[:-3] for f in os.listdir(os.path.join(HERE, "episodes")) if f.endswith(".py")))
ap.add_argument("--stills", default="")
ap.add_argument("--check", action="store_true")
ap.add_argument("--thumb-only", action="store_true")
ap.add_argument("--no-thumb", action="store_true")
ap.add_argument("--worker", nargs=3, metavar=("F0", "F1", "OUT"))
args = ap.parse_args()
spec = importlib.util.spec_from_file_location("episode", os.path.join(HERE, "episodes", args.episode + ".py"))
EP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(EP)
os.environ.setdefault("MARBLE_BPM", str(EP.BPM))
for _k, _v in getattr(EP, "ENV", {}).items():
    os.environ.setdefault(_k, str(_v))

import json

import numpy as np
from PIL import Image

import look
LOOK = tuple(float(v) for v in os.environ["LOOK"].split(",")) if os.environ.get("LOOK") else EP.LOOK    # LOOK=40,0.9,1: try a studio
look.set_hue(*LOOK)                         # before importing scene, which copies the studio colours
import scene as S
import engine
import music
import tracers
import compositor as C
import moving_set
import pipeline as P
import snow

OUT = os.path.join(BUILD, args.episode)
G = os.path.join(OUT, "g")
log = P.log


def scene_boxes():
    base = S._boxes()
    return EP.boxes(S, base) if hasattr(EP, "boxes") else base


S._boxes = S.boxes
S.boxes = scene_boxes
PLAN = EP.plan(S, engine)
N_FRAMES = None


def static_render():
    S.write_scene(os.path.join(OUT, "scene.txt"), 2 * S.W, 2 * S.H, *STATIC_SAMPLES)
    log("static set: path tracing (cached after the first run)...")
    tracers.render_static(tracers.build("boxtrace", BUILD), os.path.join(OUT, "scene.txt"), G, G + ".log")


def bare_render():
    """The set without its steps (episodes with `bare`), traced once."""
    boxes, txt = EP.bare(S, S._boxes()), os.path.join(OUT, "bare.txt")
    with open(txt, "w") as f:
        look.write_scene_header(f, S.camera(), S.CAM_FOVY, S.CAM_SHIFT, 2 * S.W, 2 * S.H, *STATIC_SAMPLES, S.FOG_START, S.FOG_DIST)
        look.write_boxes(f, boxes)
    tracers.render_static(tracers.build("boxtrace", BUILD), txt, os.path.join(OUT, "bare"), os.path.join(OUT, "bare.log"))


def rewound(fwd, wav, out, speed):
    """Appends the video to itself, backwards at `speed` x, picture and sound."""
    import subprocess
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    w, h = S.W, S.H
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", fwd, "-an", "-vf", f"select=not(mod(n\\,{speed}))", "-fps_mode", "vfr", "-f",
                          "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True, check=True).stdout
    size = w * h * 3 // 2
    k = len(raw) // size
    back = out[:-4] + "_back.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}", "-r", str(S.FPS), "-i",
                          "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(CRF), "-pix_fmt", "yuv420p", "-g", "60", back],
                         stdin=subprocess.PIPE)
    view = memoryview(raw)
    for i in range(k - 1, -1, -1):
        p.stdin.write(view[i * size:(i + 1) * size])
    p.stdin.close()
    p.wait()
    sr, x = wavfile.read(wav)
    x = x.astype(np.float64) / (32768.0 if x.dtype == np.int16 else 1.0)
    n = int(sum(1 for _ in range(0, N_FRAMES)) / S.FPS * sr)
    x = np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]
    y = resample_poly(x[::-1], 1, speed, axis=0)
    t = np.arange(int(0.42 * sr)) / sr                   # the tape catches: a falling squeal into a click, then it runs back
    f = 1500 * np.exp(-t * 7) + 70
    sq = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 6) * 0.20 * np.minimum(1, t / 0.004)
    m = np.concatenate([x, y])
    i0 = n - int(0.30 * sr)
    m[i0:i0 + len(sq)] += sq[:, None]
    r = np.random.default_rng(1).standard_normal(len(y))
    r = np.convolve(r, np.hanning(40) / 20, "same") * np.sin(np.pi * np.linspace(0, 1, len(y))) ** 0.5 * 0.012
    m[n:n + len(y)] += r[:, None]
    m = np.clip(m / max(1.0, np.abs(m).max() / 0.98), -1, 1)
    w2 = wav[:-4] + "_rewind.wav"
    wavfile.write(w2, sr, (m * 32767).astype(np.int16))
    return [fwd, back], w2


def poses(n_frames):
    if not PLAN.get("moves"):
        return None
    return moving_set.Poses(PLAN["moves"], n_frames, os.path.join(OUT, "poses"), STATIC_SAMPLES, S.boxes(), G)


def painted(comp, paint):
    """render() that first gives every marble its colour at that moment, blending over PAINT_S after each change."""
    keys = [[(t, np.array(S.srgb2lin(c))) for t, c in p] for p in paint]
    start, plain = comp.cols.copy(), comp.render

    def render(f, **k):
        t = f / S.FPS
        for m, ks in enumerate(keys):
            c = start[m]
            for (tk, col) in ks:
                u = min(1.0, max(0.0, (t - tk) / PAINT_S))
                if u <= 0:
                    break
                c = c + (col - c) * u
            comp.cols[m] = c
        return plain(f, **k)
    return render


def compositor():
    C.configure(S)
    tl = json.load(open(os.path.join(OUT, "timeline.json")))
    m = np.load(os.path.join(OUT, "marbles.npz"))
    amp, dec = PLAN.get("glow", lambda h: (1.0, GLOW_DECAY)), FINALE_DECAY
    els = PLAN.get("elements") or [(k, S.OID_TILE0 + k, S.TILE_LIN[k], (*S.tile_top(k), S.TILE_HX, S.TILE_HZ),
                                    0.035 + (S.T - 1 - k) * 0.045) for k in range(S.T)]
    els = els + PLAN.get("glow_boxes", [])      # (name, object id, linear colour, (x, top y, half x, half z[, z]), finale delay)
    glows = []
    for el in els:
        name, oid, col = el[:3]
        ev = [(h["t"], *amp(h)) for h in tl["hits"] if h["el"] == name]
        ev += [(t, a, d) for (n, t, a, d) in PLAN.get("glow_events", []) if n == name]
        ev.append((tl["finale_t"] + (el[4] if len(el) > 4 else 0.0), 1.0, dec))
        glows.append(dict(oid=oid, col=np.clip(col, 0, None), events=ev))

    def hidden(mi, c):                          # still inside the feeder tube
        return tl["entry"][mi] == "chute" and c[0] < 0.5 and (c - S.CH_PIVOT) @ S.CH_U < S.TUBE_MOUTH - 1.02 * S.R

    def spill(k, c):
        x, y, hx, hz, *z = els[k][3]
        z = z[0] if z else 0.0
        return np.array([min(max(c[0], x - hx), x + hx), y, min(max(c[2], z - hz), z + hz)])

    trail = None
    if "trail_s" in PLAN:
        sub, sv = m["sub"], m["subvis"]
        tub = [tl["entry"][i] == "chute" for i in range(len(tl["entry"]))]

        def trail(f, mi):
            """Where the marble was over the last trail_s(t) seconds, newest first, fading out."""
            L = PLAN["trail_s"](f / S.FPS)
            n = int(L * S.FPS * engine.SUB)
            if n < 2:
                return None
            i0 = f * engine.SUB
            out = []
            for j in range(1, n + 1):
                i = i0 - j
                if i < 0 or not sv[i, mi] or (tub[mi] and hidden(mi, sub[i, mi])):
                    break
                out.append((sub[i, mi], (1 - j / (n + 1)) ** 1.5 * PLAN.get("trail_level", 1.0)))
            if len(out) < 2 or np.linalg.norm(out[0][0] - out[-1][0]) < 0.8:
                return None
            return out

    kw = dict(hidden_fn=hidden, spill_fn=spill, radii=tl["radii"], trail_fn=trail,
              emit_fn=(lambda f: PLAN["emit"](f / S.FPS)) if "emit" in PLAN else None)
    ps = poses(tl["n_frames"])
    if "states" in PLAN:                        # a set that changes at given times: [(time, boxes), ...]
        st = snow.trace_states(PLAN["states"], os.path.join(OUT, "states"), tracers.build("boxtrace", BUILD),
                               STATIC_SAMPLES, log)
        comp = snow.States(G, m["pos"], m["vis"], tl["colors"], glows, states=st, **kw)
    elif ps is None:
        comp = C.Compositor(G, m["pos"], m["vis"], tl["colors"], glows, **kw)
    else:
        comp = moving_set.MovingSet(G, m["pos"], m["vis"], tl["colors"], glows, poses=ps, **kw)
    if "shown" in PLAN:                         # steps that come and go
        import ghost
        comp = ghost.Ghost(comp, C.Compositor(os.path.join(OUT, "bare"), m["pos"], m["vis"], tl["colors"],
                                              [dict(g, oid=250) for g in glows], **kw), S.boxes(), EP.bare(S, S._boxes()), PLAN["shown"])
    if "paint" in PLAN:                         # marbles that change colour: per marble [(time, sRGB), ...]
        comp.render = painted(comp, PLAN["paint"])
    if "puffs" in PLAN:                         # falling snow, and powder where a marble lands
        flakes, dry = snow.Snow(PLAN["puffs"]), comp.render
        comp.render = lambda f, **k: flakes.overlay(comp, f, dry(f, **k))
    shakes = PLAN.get("shakes", [])
    if shakes:
        import cv2
        plain = comp.render

        def render(f, **k):
            img = plain(f, **k)
            t, dx, dy = f / S.FPS, 0.0, 0.0
            for (ts, a) in shakes:
                d = t - ts
                if 0 <= d < 0.7:
                    e = a * S.W / 1080 * np.exp(-d / 0.13)
                    dx += e * 0.5 * np.sin(2 * np.pi * 11 * d + 0.6)
                    dy += e * np.cos(2 * np.pi * 9 * d)
            if abs(dx) + abs(dy) < 0.05:
                return img
            return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (S.W, S.H), flags=cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_REPLICATE)
        comp.render = render
    return comp, tl


def main():
    os.makedirs(OUT, exist_ok=True)
    if args.worker:
        comp, _ = compositor()
        sys.exit(C.render_video(comp, int(args.worker[0]), int(args.worker[1]), args.worker[2], CRF))
    if not args.thumb_only:
        tl = engine.build(PLAN, OUT)
        song = PLAN["song"]
        mlog = music.build(tl, song, os.path.join(OUT, "music.wav"))
        bad = [b for b in music.check(tl, song, mlog) if not (song.get("silent_ok") and "nothing lands" in b)]
        log(f"{args.episode}: {tl['n_frames']} frames ({tl['n_frames'] / S.FPS:.2f} s), {len(tl['colors'])} marbles, "
            f"{len(tl['impacts'])} impacts; {len(song['melody'])} beats, "
            + ("every beat plays its note" if not bad else f"{len(bad)} PROBLEMS: " + "; ".join(bad[:6])))
    tl = json.load(open(os.path.join(OUT, "timeline.json")))
    if args.check:
        return
    static_render()
    if "shown" in PLAN:
        bare_render()
    ps = poses(tl["n_frames"])
    thumb = PLAN["thumb_frame"](tl) if not args.no_thumb or args.thumb_only else None
    stills = [int(v) for v in args.stills.split(",") if v] or ([thumb] if args.thumb_only else [])
    if ps:
        need = None
        if stills:                              # only the poses these frames use
            need = set()
            for f in stills:
                need |= ps.needs(f)
        ps.trace(tracers.build("boxtrace", BUILD), log, need)
    if "states" in PLAN:
        snow.trace_states(PLAN["states"], os.path.join(OUT, "states"), tracers.build("boxtrace", BUILD), STATIC_SAMPLES, log)
    if stills:
        comp, _ = compositor()
        for f in sorted(stills):
            p = os.path.join(OUT, "thumbnail.png" if args.thumb_only else f"still_{f:04d}.png")
            Image.fromarray(comp.render(f)).save(p)
            log(p)
        return
    m = np.load(os.path.join(OUT, "marbles.npz"))
    parts = P.run_workers([sys.executable, __file__, args.episode], tl["n_frames"], WORKERS, OUT,
                          P.frame_costs(m["pos"], m["vis"]))
    out = os.path.join(OUT, EP.FILE + ".mp4")
    wav = os.path.join(OUT, "music.wav")
    if PLAN.get("rewind"):
        global N_FRAMES
        N_FRAMES = tl["n_frames"]
        import subprocess
        fwd, lst = os.path.join(OUT, "forward.mp4"), os.path.join(OUT, "fwd.txt")
        open(lst, "w").writelines(f"file '{os.path.abspath(q)}'\n" for q in parts)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", fwd], check=True)
        parts, wav = rewound(fwd, wav, out, PLAN["rewind"])
    P.mux(parts, wav, out)
    log(f"video -> {out}")
    if thumb is not None:
        comp, _ = compositor()
        Image.fromarray(comp.render(thumb)).save(os.path.join(OUT, "thumbnail.png"))
        log(f"thumbnail (frame {thumb})")


if __name__ == "__main__":
    main()
