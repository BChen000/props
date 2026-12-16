"""Joins the rooms behind the teaser, adds the soundtrack and checks the file.

    python3 finish.py            # build/out/marble_void_descent.mp4 and build/out/youtube_copy.txt"""
import os
import subprocess

import numpy as np

import levels
import make_video as M
from timeline import SHOT, TEASER, TEASER_LEN, XF, frames_of, offsets

X264 = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(M.FPS)]


def chunks(n):
    nf = int(round(M.Camera(levels.get(n)).length() * M.FPS)); d = os.path.join(M.BUILD, n, "chunks")
    out = [os.path.join(d, "c%04d.mp4" % c) for c in range(0, nf, M.CH)]
    miss = [f for f in out if not os.path.exists(f)]
    if miss: raise SystemExit("not rendered yet: " + ", ".join(os.path.relpath(f, M.BUILD) for f in miss[:5]))
    return out


def listing(files, path):
    with open(path, "w") as f: f.writelines("file '%s'\n" % os.path.abspath(p) for p in files)
    return path


def teaser():
    parts, nfs = [], int(round(SHOT * M.FPS))
    for i, (n, t) in enumerate(TEASER):
        f0 = int(round(t * M.FPS)); c = f0 // M.CH; fs = chunks(n)[c:c + 2]; out = os.path.join(M.BUILD, "teaser%d.mp4" % i); a = f0 - c * M.CH
        M.sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing(fs, out + ".txt"), "-vf", "trim=start_frame=%d:end_frame=%d,setpts=PTS-STARTPTS" % (a, a + nfs), *X264, out]); parts.append(out)
    blk = os.path.join(M.BUILD, "teaser_black.mp4"); k = int(round(TEASER_LEN * M.FPS)) - nfs * len(TEASER)
    M.sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=%dx%d:r=%d" % (M.W, M.H, M.FPS), "-frames:v", str(k), *X264, blk])
    return parts + [blk]


def decode(path, a=0, b=None):
    """Frames a to b of a file as RGB arrays."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "trim=start_frame=%d%s" % (a, "" if b is None else ":end_frame=%d" % b), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, M.H, M.W, 3)


def encode(frames, out):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (M.W, M.H), "-r", str(M.FPS), "-i", "-", *X264[:5], "16", *X264[6:], out], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit("encode failed: " + out)
    return out


def joined():
    """Every room's chunks, with the last XF frames of a room dissolved into the first XF of the next."""
    out, tail = [], None
    for i, n in enumerate(levels.ORDER):
        fs, nf = chunks(n), frames_of(n); d = os.path.join(M.BUILD, n)
        if tail is not None:
            a = decode(fs[0]).copy()
            for k in range(XF):
                u = (k + 1) / (XF + 1); u = u * u * (3 - 2 * u)
                a[k] = np.clip(tail[k] * (1 - u) + a[k] * u + 0.5, 0, 255).astype(np.uint8)
            fs[0] = encode(a, os.path.join(d, "lead.mp4"))
        if i + 1 < len(levels.ORDER):
            cut = nf - XF; c = cut // M.CH; rest = np.concatenate([decode(p) for p in fs[c:]]); keep = cut - c * M.CH
            tail = rest[keep:].copy(); fs = fs[:c] + ([encode(rest[:keep], os.path.join(d, "tail.mp4"))] if keep else [])
        out += fs
    return out


def probe(path, what, stream=None):
    return subprocess.check_output(["ffprobe", "-v", "error"] + (["-select_streams", stream] if stream else []) + ["-show_entries", what, "-of", "csv=p=0", path], text=True).strip()


def main():
    out = os.path.join(M.BUILD, "out"); os.makedirs(out, exist_ok=True); mp4 = os.path.join(out, "marble_void_descent.mp4")
    files = teaser() + joined()
    vid = os.path.join(M.BUILD, "video_noaudio.mp4")
    M.sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing(files, os.path.join(M.BUILD, "all.txt")), "-c", "copy", vid])
    M.sh(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(M.BUILD, "audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", mp4])
    off, total = offsets()
    print("planned %.2f s | video %s | audio %s | %.0f MB" % (total, probe(mp4, "stream=duration,nb_frames", "v"), probe(mp4, "stream=duration", "a"), os.path.getsize(mp4) / 1e6))
    stamp = lambda t: "%d:%02d" % (int(t) // 60, int(t) % 60)
    names = dict(stairs="The Endless Stairs", spiral="Rainbow Spiral", crossing="Four Doors", bounce="Bouncy Pads", glow="Lights Out", slide="The Slide", wheels="Wheel Room", floating="Zero Gravity", giant="The Giant", flood="The Flood",
                 tunnel="30 Doors", bottom="The Bottom", loop="...Again?")
    chap = "\n".join("%s %s" % ("0:00" if n == "stairs" else stamp(off[n]), names[n]) for n in levels.ORDER)
    with open(os.path.join(out, "youtube_copy.txt"), "w") as f: f.write(COPY % chap)


COPY = """TITLE
What's at the Bottom of the Marble Void? 🕳️

DESCRIPTION
One gold marble falls into the void. Every level is stranger than the last 🕳️
Which level was your favorite? Tell me in the comments 🟡

%s

Made with a homemade 3D marble sim
#marbles #satisfying #dreamcore #marblerun #asmr
"""

if __name__ == "__main__":
    main()
