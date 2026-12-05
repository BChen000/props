import os, base64, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", os.path.join(HERE, "out"))
VIEWER = os.environ.get("SKINVIEW3D", os.path.join(HERE, "node_modules", "skinview3d", "bundles", "skinview3d.bundle.js"))
SKINS = {"a": os.path.join(OUT, "blockrates.png"), "b": os.path.join(OUT, "sussy_steve.png")}
POSES = [("a", 0.45, 0.0), ("b", -0.45, 2.4)]
def uri(p): return "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()
js = open(VIEWER).read()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
    pg = b.new_page(viewport={"width": 900, "height": 1200})
    for n, rot, wave in POSES:
        html = f"""<html><body style="margin:0;background:transparent"><canvas id=c></canvas><script>{js}</script><script>
const v=new skinview3d.SkinViewer({{canvas:document.getElementById('c'),width:900,height:1200,skin:"{uri(SKINS[n])}",preserveDrawingBuffer:true}});
v.background=null;v.zoom=0.95;v.fov=40;v.playerObject.rotation.y={rot};v.globalLight.intensity=3;v.cameraLight.intensity=0.6;
v.playerObject.skin.leftArm.rotation.z={wave};v.render();</script></body></html>"""
        path = os.path.join(OUT, f"_r_{n}.html"); open(path, "w").write(html)
        pg.goto("file://" + path); pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(OUT, f"r_{n}.png"), omit_background=True)
    b.close()
