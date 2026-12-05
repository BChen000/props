import base64, json, os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
JAR = os.environ.get("MC_JAR", sys.argv[1] if len(sys.argv) > 1 else "")
OUT = os.environ.get("OUT", os.path.join(HERE, "out", "steve_cake_bridge.html"))
THREE_URL = os.environ.get("THREE_URL", "https://unpkg.com/three@0.160.0/build/three.module.js")
TEXTURES = {
    "steve": "assets/minecraft/textures/entity/player/wide/steve.png",
    "cake_top": "assets/minecraft/textures/block/cake_top.png",
    "cake_side": "assets/minecraft/textures/block/cake_side.png",
    "cake_bottom": "assets/minecraft/textures/block/cake_bottom.png",
    "oak_planks": "assets/minecraft/textures/block/oak_planks.png",
    "grass_block_top": "assets/minecraft/textures/block/grass_block_top.png",
    "dirt": "assets/minecraft/textures/block/dirt.png",
    "water_still": "assets/minecraft/textures/block/water_still.png",
}


def main():
    if not JAR or not os.path.isfile(JAR):
        sys.exit("usage: python build.py /path/to/minecraft-client.jar  (or MC_JAR=...)")
    with zipfile.ZipFile(JAR) as z:
        names = set(z.namelist())
        missing = [p for p in TEXTURES.values() if p not in names]
        if missing:
            sys.exit("jar is missing: " + ", ".join(missing))
        tex = {k: "data:image/png;base64," + base64.b64encode(z.read(p)).decode() for k, p in TEXTURES.items()}
    html = open(os.path.join(HERE, "scene.html")).read()
    html = html.replace("__THREE__", THREE_URL).replace("__TEX__", json.dumps(tex))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w").write(html)
    print(OUT)


if __name__ == "__main__":
    main()
