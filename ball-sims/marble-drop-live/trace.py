"""Path-traces the static board once (cached by the scene file's hash) and writes a preview of it.

  python3 trace.py                 # full quality: 3840x2160 G-buffer for the 1920x1080 stream frame
  PREVIEW=1 python3 trace.py       # quick look: 1920x1080 G-buffer, few samples
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as S  # noqa: E402
import tracers  # noqa: E402  (from the raytrace kit, put on the path by scene.py)

BUILD = os.path.join(HERE, "build_preview" if os.environ.get("PREVIEW") else "build")
SAMPLES = (9, 16) if os.environ.get("PREVIEW") else (49, 64)
GPREFIX = os.path.join(BUILD, "g")


def build_tracer():
    os.makedirs(BUILD, exist_ok=True)
    src, out = os.path.join(HERE, "boxtrace.c"), os.path.join(BUILD, "boxtrace")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        subprocess.run(["gcc", *tracers.CFLAGS, "-o", out, src, "-lm"], check=True)
    return out


def trace():
    binary = build_tracer()
    scene_txt = os.path.join(BUILD, "scene.txt")
    S.write_scene(scene_txt, 2 * S.W, 2 * S.H, *SAMPLES)
    t = time.time()
    if tracers.render_static(binary, scene_txt, GPREFIX, GPREFIX + ".log"):
        print(f"traced the board in {time.time() - t:.0f} s", flush=True)
    return GPREFIX


if __name__ == "__main__":
    trace()
    import compositor as CO
    import numpy as np
    from PIL import Image
    CO.configure(S)
    comp = CO.Compositor(GPREFIX, np.zeros((1, 0, 3)), np.zeros((1, 0), bool), [], [], titles=[], watermark=None)
    Image.fromarray(comp.static8).save(os.path.join(BUILD, "plate_preview.png"))
    print(os.path.join(BUILD, "plate_preview.png"))
