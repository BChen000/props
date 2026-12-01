"""Joins the rendered parts, muxes the soundtrack (already -14 LUFS from audio2.py) and writes build/copy.txt with the
title, description and chapters that went up on YouTube."""
import json
import os
import subprocess

import render_video as RV

OUT = "build/Marble_Pop_Grand_Prix.mp4"
TITLE = "Marble F1 Grand Prix: A Finish Nobody Saw Coming (1K Special)"
LINK = "https://youtu.be/TCpXmE_An5U"
DISCORD = "https://discord.gg/GfbHfPHnn"
DESCRIPTION = """Thank you for 1,000 subscribers! To celebrate, here's the first Marble Pop Grand Prix: an F1-style race with \
16 marbles, 16 laps and real start lights, on a 3D track in the Marble Pop bedroom. One marble leads for most of the \
race… but Summit Hill has other plans.

Which marble were you cheering for? Tell us in the comments.

Made with Python: custom marble physics, 3D rendering and original music.

{chapters}

Join the Marble Pop Discord: {discord}

#marblerace #f1 #marblerun"""


def concat():
    js = RV.jobs()
    missing = [j["id"] for j in js if not os.path.exists(RV.part_path(j))]
    if missing:
        raise SystemExit(f"missing parts: {missing[:20]} ... ({len(missing)})")
    with open("build/parts/list.txt", "w") as f:
        for j in js:
            f.write(f"file '{os.path.basename(RV.part_path(j))}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "build/parts/list.txt", "-c",
                    "copy", "build/video_noaudio.mp4"], check=True)


def mux():
    tmp = OUT[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "build/video_noaudio.mp4", "-i", "build/soundtrack.wav",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-shortest", "-movflags", "+faststart", tmp],
                   check=True)
    os.replace(tmp, OUT)


def chapters():
    p = json.load(open("build/plan.json"))
    seg = {}
    for s in p["segments"]:
        seg.setdefault(s["kind"], s)
    rv0 = p["race_v0"]
    t_go = p["t_go"]

    def mmss(t):
        t = int(t)
        return f"{t // 60}:{t % 60:02d}"
    ch = [(0, "Track tour"),
          (seg["teams"]["v0"] / 30, "Meet the marbles"), (seg["grid"]["v0"] / 30, "Lights out"),
          (rv0 + 96 - t_go, "Golden Nugget takes the lead"), (rv0 + 299 - t_go, "Final lap"),
          (seg["replay"]["v0"] / 30, "Replay"), (seg["podium"]["v0"] / 30, "Podium & results")]
    return "\n".join(f"{mmss(t)} {name}" for t, name in ch)


def copy_txt():
    txt = f"TITLE\n{TITLE}\n\nDESCRIPTION\n" + DESCRIPTION.format(chapters=chapters(), discord=DISCORD) + \
        f"\n\nPOSTED\n{LINK}\n"
    open("build/copy.txt", "w").write(txt)


if __name__ == "__main__":
    concat()
    mux()
    copy_txt()
    print(chapters())
    print("->", OUT)
