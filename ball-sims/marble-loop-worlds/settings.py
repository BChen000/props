"""Canvas and episode choice. EPISODE=lava|clouds|aurora|synthwave|ocean, RES=540x960 and SPP=1 for drafts."""
import os
import episodes

W, H, FPS = 1080, 1920, 30
if os.environ.get("RES"):
    W, H = (int(v) for v in os.environ["RES"].split("x"))
SPP = int(os.environ.get("SPP", 9))        # extra samples for pixels with an edge in them (flat ones get 4)
EPISODE = os.environ.get("EPISODE", "lava")
E = episodes.EPISODES[EPISODE]
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "build", EPISODE)
R = 1.0                                    # marble radius
DIP, DIP_T = 0.22, 0.10                    # how far a tile sinks when hit, and how fast it springs back
OUT = os.environ.get("OUT", E["out"])
