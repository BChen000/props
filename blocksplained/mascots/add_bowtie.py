import os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "assets", "sussy_steve_base.png")
OUT = os.environ.get("OUT", os.path.join(HERE, "out"))
BOW, KNOT, SHINE = (232, 72, 150, 255), (176, 36, 108, 255), (255, 150, 200, 255)
PIXELS = [(1,0,BOW),(2,0,SHINE),(5,0,SHINE),(6,0,BOW),(1,1,BOW),(2,1,BOW),(3,1,KNOT),(4,1,KNOT),(5,1,BOW),(6,1,BOW),(1,2,BOW),(2,2,KNOT),(5,2,KNOT),(6,2,BOW)]
os.makedirs(OUT, exist_ok=True)
im = Image.open(SRC).convert("RGBA")
for i, j, c in PIXELS:
    im.putpixel((20 + i, 36 + j), c)
im.save(os.path.join(OUT, "sussy_steve.png"))
