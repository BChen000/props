"""Checks a finished Short: EPISODE=ocean python3 check.py [video.mp4]
picture seam (last frame -> first frame against ordinary neighbours), every landing's note in the soundtrack at the right
time, the soundtrack's seam, loudness, and the stream specs."""
import os
import subprocess
import sys
import numpy as np
import scipy.io.wavfile as wavf
import settings as S
import choreo as C

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(S.BUILD, f"{S.OUT}.mp4")
w, h = 270, 480
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.int16)
d = np.array([np.abs(v[i + 1] - v[i]).mean() for i in range(len(v) - 1)])
seam = np.abs(v[0] - v[-1]).mean()
near = np.concatenate([d[:4], d[-4:]])
print(f"{S.EPISODE}: {len(v)} frames (want {C.NF}); last->first step {seam:.2f}, its neighbours {near.min():.2f}-{near.max():.2f}, all steps {d.min():.2f}-{d.max():.2f}")
print(f"  biggest step at frame {d.argmax()}, darkest frame mean {v.mean((1, 2, 3)).min():.0f}")

sr, a = wavf.read(os.path.join(S.BUILD, "music.wav"))
m = a.astype(float).mean(1)
n = len(m)
jump = abs(int(a[0, 0]) - int(a[-1, 0]))
print(f"  soundtrack {n / sr:.3f} s; sample step over the seam {jump}, ordinary 99.9th percentile {np.percentile(np.abs(np.diff(a[:, 0].astype(int))), 99.9):.0f}")


def level(t0, dur, f):
    i = (np.arange(int(dur * sr)) + int(t0 * sr)) % n
    x = m[i] * np.hanning(len(i))
    return abs(np.dot(x, np.exp(-2j * np.pi * f * np.arange(len(i)) / sr)))


for k, vo in enumerate(C.VO):
    ok, miss = 0, []
    for i in range(vo.N):
        f = 440 * 2 ** ((vo.midi[i] - 69) / 12)
        up = level(vo.t[i], 0.07, f) / (level(vo.t[i] - 0.075, 0.07, f) + 1e-9)
        semis = [level(vo.t[i], 0.09, f * 2 ** (s / 12)) for s in (-2, 0, 2)]
        if up > 1.25 and semis[1] == max(semis):
            ok += 1
        else:
            miss.append((i, int(vo.midi[i]), round(up, 2)))
    print(f"  marble {k + 1}: {ok} of {vo.N} landings start their own note; not separable: {miss}")
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
t = r[r.rfind("Summary:"):]
print("  loudness", t.split("I:")[1].split("LUFS")[0].strip(), "LUFS, true peak", t.split("Peak:")[1].split("dBFS")[0].strip(), "dBFS")
print("  " + subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().replace("\n", " | "))
