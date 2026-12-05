import base64, json, os

HERE = os.path.dirname(os.path.abspath(__file__))

SETTINGS = {
    "W": int(os.environ.get("W", 1280)),
    "H": int(os.environ.get("H", 720)),
    "DUR": float(os.environ.get("DUR", 5)),
    "CAKES": int(os.environ.get("CAKES", 5)),
}
TEX_DIR = os.environ.get("TEX_DIR", os.path.join(HERE, "build", "tex"))
THREE = os.environ.get("THREE_JS", os.path.join(HERE, "node_modules", "three", "build", "three.min.js"))
OUT = os.environ.get("OUT_HTML", os.path.join(HERE, "out", "steve_cakes.html"))
NAMES = ["steve", "cake_top", "cake_side", "cake_bottom", "oak_planks", "water_still", "grass_block_top", "dirt", "stone"]

tex = {n: "data:image/png;base64," + base64.b64encode(open(os.path.join(TEX_DIR, n + ".png"), "rb").read()).decode() for n in NAMES}
three = open(THREE).read()
scene = open(os.path.join(HERE, "scene.js")).read()
html = (
    '<!DOCTYPE html><html><head><meta charset="utf-8"><title>Steve Cake Bridge</title>'
    "<style>body{margin:0;background:#000;display:flex;justify-content:center;align-items:center;height:100vh}"
    "canvas{max-width:100vw;max-height:100vh}</style></head><body>"
    f"<script>{three}</script><script>const TEX={json.dumps(tex)};const SETTINGS={json.dumps(SETTINGS)};</script>"
    f"<script>{scene}</script></body></html>"
)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(html)
print("->", OUT)
