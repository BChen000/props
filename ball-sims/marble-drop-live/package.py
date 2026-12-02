"""Packs everything the live game needs on the streaming Mac into build/marble_drop_hq.zip (a marble-drop-hq folder):
the game, the engine, the chat reader, the baked assets, Montserrat, and the music if you have it.

  python3 trace.py && python3 bake.py          # once: the board, marbles, shadow and sounds into build/assets
  MUSIC_FILE=/path/to/mix.m4a python3 package.py
"""
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "build", "marble_drop_hq.zip")
ASSETS = os.path.join(HERE, "build", "assets")
FONT = os.path.join(HERE, "..", "marble-raytrace-kit", "fonts", "Montserrat[wght].ttf")
CODE = ["marble_drop_hq.py", "board.py", "marble_drop.py", "chat_host.py"]


def main():
    if not os.path.exists(os.path.join(ASSETS, "board.json")):
        sys.exit("No baked assets: run python3 trace.py && python3 bake.py first.")
    if not os.path.exists(FONT):
        sys.exit("No Montserrat: run python3 ../marble-raytrace-kit/get_fonts.py first.")
    music = os.environ.get("MUSIC_FILE", "")
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f in CODE:
            z.write(os.path.join(HERE, f), f"marble-drop-hq/{f}")
        for root, _, files in os.walk(ASSETS):
            for f in sorted(files):
                p = os.path.join(root, f)
                z.write(p, "marble-drop-hq/assets/" + os.path.relpath(p, ASSETS))
        z.write(FONT, "marble-drop-hq/fonts/Montserrat[wght].ttf")
        if music:
            z.write(music, "marble-drop-hq/mix.m4a")
    print(f"{OUT} ({os.path.getsize(OUT) / 1e6:.1f} MB){'' if music else ', no music (set MUSIC_FILE)'}")


if __name__ == "__main__":
    main()
