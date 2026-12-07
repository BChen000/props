"""Copies the note block samples the music uses out of GJ's Minecraft assets (never committed).

  python3 get_sounds.py <objects folder or objects.zip> <index.json> [out_dir=build/snd]

Objects are looked up by hash, so names with extra extensions (e.g. "<hash>.ogx" in a zip made on a Mac) work too.
"""
import json
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
NOTES = ["harp", "bass", "bell", "hat", "snare", "bd", "pling", "flute"]


def main(objects, index, out):
    os.makedirs(out, exist_ok=True)
    want = {n: f"note_{n}.ogg" for n in NOTES}
    if all(os.path.exists(os.path.join(out, f)) for f in want.values()):
        print("sounds ok", out)
        return
    objs = json.load(open(index))["objects"]
    hashes = {objs[f"minecraft/sounds/note/{n}.ogg"]["hash"]: f for n, f in want.items()}
    if zipfile.is_zipfile(objects):
        z = zipfile.ZipFile(objects)
        names = {os.path.basename(m).split(".")[0]: m for m in z.namelist()
                 if not m.endswith("/") and not os.path.basename(m).startswith("._")}
        for h, f in hashes.items():
            with z.open(names[h]) as s, open(os.path.join(out, f), "wb") as d:
                shutil.copyfileobj(s, d)
    else:
        for h, f in hashes.items():
            folder = os.path.join(objects, h[:2])
            hit = [x for x in os.listdir(folder) if x.split(".")[0] == h and not x.startswith("._")]
            shutil.copy(os.path.join(folder, hit[0]), os.path.join(out, f))
    print("copied", len(hashes), "sounds to", out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, "build", "snd"))
