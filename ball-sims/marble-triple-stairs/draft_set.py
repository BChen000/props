"""The empty set at low resolution, to check the camera and studio colour before a full trace, in seconds:
python3 draft_set.py three-blind-mice build/draft.png [width height]   (the song's look and camera)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "marble-raytrace-kit"))
from songs import SONGS

song = SONGS[sys.argv[1]]
out = sys.argv[2]
w, h = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (360, 640)
for k, v in song.get("cam", {}).items():
    os.environ.setdefault(k, str(v))
os.environ.setdefault("MARBLE_BPM", str(song["bpm"]))
import look
look.set_hue(song.get("hue", 0.0), song.get("sat", 1.0), song.get("bright", 1.0))
import scene as S
import tracers
from PIL import Image

d = os.path.join(HERE, "build", "draft")
os.makedirs(d, exist_ok=True)
S.write_scene(os.path.join(d, "scene.txt"), w, h, 9, 16)
tracers.render_static(tracers.build("boxtrace", os.path.join(HERE, "build")), os.path.join(d, "scene.txt"),
                      os.path.join(d, "g"))
Image.open(os.path.join(d, "g_preview.ppm")).save(out)
print(out)
