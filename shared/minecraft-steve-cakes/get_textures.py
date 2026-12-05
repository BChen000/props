import os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
JAR = os.environ.get("MC_JAR") or (sys.argv[1] if len(sys.argv) > 1 else "")
OUT = os.environ.get("TEX_DIR", os.path.join(HERE, "build", "tex"))
NAMES = {
    "steve": "entity/player/wide/steve",
    "cake_top": "block/cake_top",
    "cake_side": "block/cake_side",
    "cake_bottom": "block/cake_bottom",
    "oak_planks": "block/oak_planks",
    "water_still": "block/water_still",
    "grass_block_top": "block/grass_block_top",
    "dirt": "block/dirt",
    "stone": "block/stone",
}

if not JAR or not os.path.isfile(JAR):
    sys.exit("usage: python get_textures.py /path/to/<version>.jar  (or MC_JAR=...)")
os.makedirs(OUT, exist_ok=True)
with zipfile.ZipFile(JAR) as z:
    for name, path in NAMES.items():
        with open(os.path.join(OUT, name + ".png"), "wb") as f:
            f.write(z.read(f"assets/minecraft/textures/{path}.png"))
print(f"{len(NAMES)} textures -> {OUT}")
