import base64, functools, http.server, os, shutil, subprocess, sys, threading

HERE = os.path.dirname(os.path.abspath(__file__))
JAR = os.environ.get("MC_JAR", sys.argv[1] if len(sys.argv) > 1 else "")
W, H = map(int, os.environ.get("RES", "1280x720").split("x"))
FPS = int(os.environ.get("FPS", "30"))
CHROME = os.environ.get("CHROME", shutil.which("google-chrome") or shutil.which("chromium") or "")
OUT_DIR = os.path.join(HERE, "out")
MP4 = os.environ.get("MP4", os.path.join(OUT_DIR, "steve_cake_bridge.mp4"))
PREVIEW_FRAME = os.environ.get("PREVIEW_FRAME")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def three_url():
    local = os.path.join(HERE, "node_modules", "three", "build", "three.module.js")
    if not os.path.isfile(local):
        subprocess.run(["npm", "i", "--no-save", "--prefix", HERE, "three@0.160.0"], check=True, capture_output=True)
    return "/node_modules/three/build/three.module.js"


def main():
    from playwright.sync_api import sync_playwright
    env = dict(os.environ, MC_JAR=JAR, THREE_URL=three_url(), OUT=os.path.join(OUT_DIR, "_render.html"))
    subprocess.run([sys.executable, os.path.join(HERE, "build.py")], env=env, check=True, capture_output=True)
    frames = os.path.join(OUT_DIR, "frames")
    shutil.rmtree(frames, ignore_errors=True)
    os.makedirs(frames)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=HERE))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME or None, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": W, "height": H})
        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/out/_render.html?render")
        pg.wait_for_function("window.ready")
        pg.wait_for_timeout(1500)
        seconds = pg.evaluate("SETTINGS.seconds")
        times = [float(PREVIEW_FRAME)] if PREVIEW_FRAME else [i / FPS for i in range(round(seconds * FPS))]
        for i, t in enumerate(times):
            pg.evaluate(f"go({t})")
            d = pg.evaluate("document.querySelector('canvas').toDataURL('image/png')")
            open(os.path.join(frames, f"f{i:04d}.png"), "wb").write(base64.b64decode(d.split(",")[1]))
        b.close()
    srv.shutdown()
    if PREVIEW_FRAME:
        print(os.path.join(frames, "f0000.png"))
        return
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(frames, "f%04d.png"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", MP4], check=True)
    print(MP4)


if __name__ == "__main__":
    if not JAR or not os.path.isfile(JAR):
        sys.exit("usage: python render.py /path/to/minecraft-client.jar  (or MC_JAR=...)")
    main()
