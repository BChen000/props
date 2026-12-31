"""python3 check.py video.mp4: the step over the loop's seam against its neighbours, the biggest jump, loudness and stream specs."""
import subprocess
import sys
import numpy as np

p = sys.argv[1]
w, h = 270, 480
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.int16)
d = np.array([np.abs(v[i + 1] - v[i]).mean() for i in range(len(v) - 1)])
seam, near = np.abs(v[0] - v[-1]).mean(), np.concatenate([d[:4], d[-4:]])
mx = v.max(-1) / 255
print(f"{len(v)} frames; last->first step {seam:.2f}, its neighbours {near.min():.2f}-{near.max():.2f}, all steps {d.min():.2f}-{d.max():.2f} (biggest at frame {d.argmax()})")
print(f"brightness {mx.mean() * 100:.0f}%, dark pixels {(mx < 0.25).mean() * 100:.0f}%")
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
t = r[r.rfind("Summary:"):]
print("loudness", t.split("I:")[1].split("LUFS")[0].strip(), "LUFS, true peak", t.split("Peak:")[1].split("dBFS")[0].strip(), "dBFS")
print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip().replace("\n", " | "))
