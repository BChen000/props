"""Render a few frames to PNG for checking: python3 stills.py f1 f2 ... (RES=540x960 for drafts)."""
import os, subprocess, sys
import numpy as np
from PIL import Image
import settings as S, choreo as C

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(HERE, "build")


def render(frames, spp=S.SPP, w=S.W, h=S.H, tag="still"):
    scn = os.path.join(B, f"{tag}_scenes.bin")
    C.write_scenes(scn, frames)
    env = dict(os.environ, C_UNLIT=S.UNLIT, C_EDGE=S.EDGE, C_MARBLE=S.MARBLE, BASE_GLOW=str(S.BASE_GLOW))
    raw = subprocess.run([os.path.join(B, "loophop"), scn, os.path.join(B, "sky.bin"), str(w), str(h), str(spp),
                          "0", str(len(frames))], capture_output=True, env=env, check=True).stdout
    imgs = np.frombuffer(raw, np.uint8).reshape(len(frames), h, w, 3)
    paths = []
    for f, im in zip(frames, imgs):
        p = os.path.join(B, f"{tag}_{f:04d}.png")
        Image.fromarray(im).save(p)
        paths.append(p)
    return paths


if __name__ == "__main__":
    fr = [int(a) for a in sys.argv[1:]] or [0, 60, 150, 300]
    print(render(fr))
