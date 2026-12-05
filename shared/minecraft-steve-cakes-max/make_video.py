import os, sys, io, json, base64, zipfile, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
MC_JAR = os.environ.get("MC_JAR", "")
OUT = os.environ.get("OUT", os.path.join(HERE, "build"))
THREE_VER = os.environ.get("THREE_VER", "0.187.0")
FPS = os.environ.get("FPS", "30")
DUR = os.environ.get("DUR", "5")
CRF = os.environ.get("CRF", "18")
GRASS_XY = (51, 173)
WATER_RGB = (0x3F, 0x76, 0xE4)
STILLS = ["0.4", "2.08", "2.6", "4.7"]

from PIL import Image

TEX = {
    "steve": "entity/player/wide/steve.png",
    "cake_top": "block/cake_top.png", "cake_side": "block/cake_side.png", "cake_bottom": "block/cake_bottom.png",
    "planks": "block/oak_planks.png", "dirt": "block/dirt.png", "stone": "block/stone.png", "gravel": "block/gravel.png",
    "coal_ore": "block/coal_ore.png", "iron_ore": "block/iron_ore.png", "andesite": "block/andesite.png", "granite": "block/granite.png",
    "log": "block/oak_log.png", "log_top": "block/oak_log_top.png", "poppy": "block/poppy.png", "dandelion": "block/dandelion.png",
    "sun": "environment/celestial/sun.png", "shadow": "misc/shadow.png",
}
EXTRA = ["block/grass_block_top.png", "block/grass_block_side.png", "block/grass_block_side_overlay.png", "block/oak_leaves.png",
         "block/short_grass.png", "block/water_still.png", "environment/clouds.png", "colormap/grass.png", "colormap/foliage.png"]


def textures(jar):
    z = zipfile.ZipFile(jar)
    load = lambda p, m="RGBA": Image.open(io.BytesIO(z.read("assets/minecraft/textures/" + p))).convert(m)

    def tint(im, rgb):
        r, g, b, a = im.split()
        return Image.merge("RGBA", (r.point(lambda v: v * rgb[0] // 255), g.point(lambda v: v * rgb[1] // 255), b.point(lambda v: v * rgb[2] // 255), a))

    gc = load("colormap/grass.png", "RGB").getpixel(GRASS_XY)
    fc = load("colormap/foliage.png", "RGB").getpixel(GRASS_XY)
    side = load("block/grass_block_side.png")
    side.alpha_composite(tint(load("block/grass_block_side_overlay.png"), gc))
    cl = load("environment/clouds.png", "L")
    clouds = Image.new("RGBA", cl.size, (255, 255, 255, 0))
    clouds.putalpha(cl)
    ims = {k: load(p) for k, p in TEX.items()}
    ims.update(grass_top=tint(load("block/grass_block_top.png"), gc), grass_side=side, leaves=tint(load("block/oak_leaves.png"), fc),
               short_grass=tint(load("block/short_grass.png"), gc), water=tint(load("block/water_still.png"), WATER_RGB), clouds=clouds)
    out = {}
    for k, im in ims.items():
        b = io.BytesIO()
        im.save(b, "PNG", optimize=True)
        out[k] = "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "video"
    if not MC_JAR or not os.path.exists(MC_JAR):
        sys.exit("Set MC_JAR to a Minecraft client jar, e.g. MC_JAR=~/.minecraft/versions/26.3/26.3.jar")
    os.makedirs(OUT, exist_ok=True)
    html = open(os.path.join(HERE, "scene_template.html")).read()
    html = html.replace("__TEX__", json.dumps(textures(MC_JAR))).replace("__VER__", THREE_VER)
    scene = os.path.join(OUT, "scene.html")
    open(scene, "w").write(html)
    print("wrote", scene)
    if mode == "html":
        return
    three = os.path.join(OUT, "node_modules", "three", "build")
    if not os.path.exists(three):
        subprocess.run(["npm", "install", "--prefix", OUT, "--silent", f"three@{THREE_VER}"], check=True)
    env = dict(os.environ, FPS=FPS, DUR=DUR, CRF=CRF)
    if mode == "stills":
        args = ["stills", OUT] + (sys.argv[2:] or STILLS)
    else:
        args = ["video", os.path.join(OUT, "steve_cakes_bridge.mp4")]
    subprocess.run(["node", os.path.join(HERE, "capture.cjs"), scene, three] + args, check=True, env=env)


if __name__ == "__main__":
    main()
