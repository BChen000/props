import asyncio, base64, os, shutil, subprocess, sys
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = os.environ.get("OUT_HTML", os.path.join(HERE, "out", "steve_cakes.html"))
FRAMES = os.path.join(HERE, "build", "frames")
MP4 = os.environ.get("OUT_MP4", os.path.join(HERE, "out", "steve_cakes.mp4"))
FPS = int(os.environ.get("FPS", 30))
DUR = float(os.environ.get("DUR", 5))
W, H = int(os.environ.get("W", 1280)), int(os.environ.get("H", 720))
CHROME = os.environ.get("CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
STILL = os.environ.get("STILL")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = await b.new_page(viewport={"width": W, "height": H})
        await pg.add_init_script("window.CAPTURE=true")
        await pg.goto("file://" + HTML)
        await pg.evaluate("ready")
        times = [float(STILL)] if STILL else [i / FPS for i in range(round(DUR * FPS))]
        os.makedirs(FRAMES, exist_ok=True)
        for i, t in enumerate(times):
            d = await pg.evaluate(f'(renderAt({t}),document.querySelector("canvas").toDataURL("image/png"))')
            name = os.path.join(HERE, "out", "still.png") if STILL else os.path.join(FRAMES, f"{i:04d}.png")
            open(name, "wb").write(base64.b64decode(d.split(",")[1]))
        await b.close()


os.makedirs(os.path.dirname(MP4), exist_ok=True)
asyncio.run(main())
if not STILL:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(FRAMES, "%04d.png"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", MP4], check=True)
    print("->", MP4)
else:
    print("->", os.path.join(HERE, "out", "still.png"))
