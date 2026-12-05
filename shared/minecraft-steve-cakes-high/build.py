"""Build build/steve_cakes.html: scene.html with textures read from your own Minecraft client jar.

python build.py path/to/26.3.jar      (or set MC_JAR; default: newest jar in ~/.minecraft/versions)
"""
import base64, glob, io, os, sys, zipfile
from PIL import Image

# ---- settings (shipped values) ----
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", os.path.join(HERE, "build", "steve_cakes.html"))
GRASS_TINT = (0x91, 0xBD, 0x59)
LEAF_TINT = (0x59, 0xAE, 0x30)
WATER_TINT = (0x3F, 0x76, 0xE4)
WATER_ALPHA = 200
PLAIN = ["cake_top", "cake_side", "cake_bottom", "oak_planks", "oak_log", "oak_log_top", "grass_block_side", "dirt"]
# -----------------------------------


def find_jar():
    if len(sys.argv) > 1:
        return sys.argv[1]
    if os.environ.get("MC_JAR"):
        return os.environ["MC_JAR"]
    home = os.path.expanduser("~")
    roots = [os.path.join(home, ".minecraft"), os.path.join(home, "Library", "Application Support", "minecraft"),
             os.path.join(os.environ.get("APPDATA", ""), ".minecraft")]
    jars = [j for r in roots for j in glob.glob(os.path.join(r, "versions", "*", "*.jar"))]
    if not jars:
        sys.exit("No Minecraft jar found: pass its path or set MC_JAR")
    return max(jars, key=os.path.getmtime)


def tint(im, rgb, alpha=None):
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            px[x, y] = (r * rgb[0] // 255, g * rgb[1] // 255, b * rgb[2] // 255, a if alpha is None else (alpha if a else 0))
    return im


def uri(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def main():
    jar = find_jar()
    z = zipfile.ZipFile(jar)
    load = lambda p: Image.open(io.BytesIO(z.read("assets/minecraft/textures/" + p + ".png"))).convert("RGBA")
    tex = {n: load("block/" + n) for n in PLAIN}
    tex["steve"] = load("entity/player/wide/steve")
    tex["grass_top"] = tint(load("block/grass_block_top"), GRASS_TINT)
    tex["leaves"] = tint(load("block/oak_leaves"), LEAF_TINT)
    tex["water"] = tint(load("block/water_still"), WATER_TINT, WATER_ALPHA)
    html = open(os.path.join(HERE, "scene.html")).read()
    html = html.replace("/*TEX*/{}", "{" + ",".join(f'"{k}":"{uri(v)}"' for k, v in tex.items()) + "}")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write(html)
    print(f"{OUT}  (textures from {jar})")


if __name__ == "__main__":
    main()
