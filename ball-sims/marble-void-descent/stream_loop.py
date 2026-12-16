"""The endless version for a livestream: the twelve rooms in a circle, with no teaser and no end. The bottom opens and
the gold marble falls into the first room again, so picture and sound repeat with no seam.

    python3 make_video.py frames      # the rooms, once (the long video's frames are reused)
    python3 make_video.py frames stairs_drop      # the loop's own first room
    python3 stream_loop.py            # -> build/stream/marble_void_loop.mp4 (--audio-only, --video-only: one part)

Stream it with void_stream.sh. The video is copied, not re-encoded, so it is encoded here at live settings."""
import os
import re
import subprocess
import sys

import numpy as np
from scipy.io import wavfile

import finish as F
import levels
import make_video as M
from timeline import XF, frames_of

ORDER = ["stairs_drop"] + [n for n in levels.ORDER if n not in ("stairs", "loop")]
RATE, PEAK, BUF = "8M", "9M", "18M"     # video bits a second: average, cap, buffer
GOP = 60                                # a keyframe every 2 s, as YouTube asks for live
LUFS = -16.0
OUT = os.path.join(M.BUILD, "stream")


def starts():
    """({room: its first frame}, frames in the loop); every room gives its last XF frames to the next one, the last to the first."""
    o, f = {}, 0
    for n in ORDER: o[n] = f; f += frames_of(n) - XF
    return o, f


def picture():
    """One list of files: each room with the previous room's last XF frames dissolved into its first ones."""
    d = os.path.join(OUT, "parts"); os.makedirs(d, exist_ok=True); out = []; tails = {}; body = {}
    for n in ORDER:
        fs, cut = F.chunks(n), frames_of(n) - XF; c = cut // M.CH; rest = np.concatenate([F.decode(p) for p in fs[c:]]); keep = cut - c * M.CH
        tails[n] = rest[keep:].copy(); body[n] = fs[:c] + ([F.encode(rest[:keep], os.path.join(d, n + "_tail.mp4"))] if keep else [])
    for i, n in enumerate(ORDER):
        a, t = F.decode(body[n][0]).copy(), tails[ORDER[i - 1]]
        for k in range(XF):
            u = (k + 1) / (XF + 1); u = u * u * (3 - 2 * u); a[k] = np.clip(t[k] * (1 - u) + a[k] * u + 0.5, 0, 255).astype(np.uint8)
        out += [F.encode(a, os.path.join(d, n + "_lead.mp4"))] + body[n][1:]
    return out


def sound(path):
    """The rooms' sound on a circle: what rings past the end of the loop is added to its start."""
    import audio as A
    o, nf = starts(); SR = A.SR; n = nf * SR // M.FPS; pre, post = 4 * SR, 9 * SR
    ir = A.reverb_ir(); y = A.mixed(*A.score(ORDER, {k: 4 + v / M.FPS for k, v in o.items()}, pre + n + post), ir)
    z = y[:, pre:pre + n].copy(); z[:, :post] += y[:, pre + n:]; z[:, -pre:] += y[:, :pre]
    z = np.tanh(z / 0.42) * 0.42; raw = path.replace(".wav", "_raw.wav"); wavfile.write(raw, SR, z.T.astype(np.float32))
    loud = lambda p: [float(re.findall(q, subprocess.run(["ffmpeg", "-nostats", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1]) for q in (r"I:\s+(-?[\d.]+) LUFS", r"Peak:\s+(-?[\d.]+) dBFS")]
    z *= 10 ** ((LUFS - loud(raw)[0]) / 20); assert np.abs(z).max() < 0.95
    wavfile.write(path, SR, np.round(z.T * 32767).astype(np.int16)); print("sound %.3f s, %s LUFS, peak %s dBFS" % (n / SR, *loud(path)), flush=True)


def main():
    os.makedirs(OUT, exist_ok=True); wav, vid, mp4 = (os.path.join(OUT, f) for f in ("loop.wav", "video.mp4", "marble_void_loop.mp4"))
    o, nf = starts(); print("loop: %d frames, %.2f s" % (nf, nf / M.FPS), flush=True)
    if "--video-only" not in sys.argv: sound(wav)
    if "--audio-only" in sys.argv: return
    src = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", F.listing(picture(), os.path.join(OUT, "parts.txt")), "-an"]
    enc = ["-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(M.FPS), "-g", str(GOP), "-keyint_min", str(GOP), "-sc_threshold", "0", "-b:v", RATE, "-maxrate", PEAK, "-bufsize", BUF, "-passlogfile", os.path.join(OUT, "x264")]
    M.sh(src + enc + ["-pass", "1", "-f", "null", "-"]); M.sh(src + enc + ["-pass", "2", vid])
    # lossless sound: an AAC track clicks where the file repeats
    M.sh(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "alac", "-movflags", "+faststart", mp4])
    print("planned %.3f s | video %s | sound %s | %.0f MB" % (nf / M.FPS, F.probe(mp4, "stream=duration,nb_frames", "v"), F.probe(mp4, "stream=duration", "a"), os.path.getsize(mp4) / 1e6))


if __name__ == "__main__":
    main()
