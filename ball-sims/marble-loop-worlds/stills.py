"""Render a few frames to PNG for checking: EPISODE=ocean python3 stills.py 0 60 150 (RES=540x960 for drafts)."""
import os
import subprocess
import sys
import numpy as np
from PIL import Image
import settings as S
import choreo as C
import make_video as M


def render(frames, spp=S.SPP, w=S.W, h=S.H, tag="still"):
    exe, skyp, world = M.prepare()
    scn = os.path.join(S.BUILD, f"{tag}_scenes.bin")
    C.write_scenes(scn, frames)
    raw = subprocess.run([exe, scn, skyp, world, str(w), str(h), str(spp), "0", str(len(frames))], capture_output=True, check=True).stdout
    paths = []
    for f, im in zip(frames, np.frombuffer(raw, np.uint8).reshape(len(frames), h, w, 3)):
        paths.append(os.path.join(S.BUILD, f"{tag}_{f:04d}.png"))
        Image.fromarray(im).save(paths[-1])
    return paths


if __name__ == "__main__":
    print(render([int(a) for a in sys.argv[1:]] or [0, 60, 150, 300]))
