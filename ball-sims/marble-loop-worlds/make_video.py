"""One command per Short: sky, scene records, frames (C tracer), soundtrack, mux.
    EPISODE=ocean python3 make_video.py                          # 1080x1920
    EPISODE=ocean RES=540x960 SPP=1 python3 make_video.py        # quick draft"""
import hashlib
import inspect
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as S  # noqa: E402
import choreo as C  # noqa: E402
import skies  # noqa: E402


def newer(a, b):
    return os.path.exists(a) and os.path.getmtime(a) > os.path.getmtime(b)


def prepare():
    os.makedirs(S.BUILD, exist_ok=True)
    exe, src = os.path.join(HERE, "build", "loopworld"), os.path.join(HERE, "loopworld.c")
    if not newer(exe, src):
        subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", exe, src, "-lm"], check=True)
    skyp = os.path.join(S.BUILD, "sky.bin")
    key = hashlib.sha1((inspect.getsource(getattr(skies, S.E["sky"])) + str(skies.HAZE) + str(skies.SW)).encode()).hexdigest()
    if not (os.path.exists(skyp) and os.path.exists(skyp + ".key") and open(skyp + ".key").read() == key):
        skies.write(S.E["sky"], skyp)
        open(skyp + ".key", "w").write(key)
    world = os.path.join(S.BUILD, "world.txt")
    C.write_world(world)
    return exe, skyp, world


def loud_gain(wav, target=-13.0, ceiling=-1.0):
    """Static gain to -13 LUFS (no dynamic normalising, which would break the loop), kept under a -1 dB peak."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "ebur128=peak=sample", "-f", "null", "-"], capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    return min(target - float(tail.split("I:")[1].split("LUFS")[0]), ceiling - float(tail.split("Peak:")[1].split("dBFS")[0]))


def main():
    import music
    import bells as B
    t0 = time.time()
    tag = f"{S.W}x{S.H}"
    wav = os.path.join(S.BUILD, "music.wav")
    silent = os.path.join(S.BUILD, f"video_{tag}.mp4")
    sound_only = "--sound" in sys.argv                          # keep the finished picture, redo the music
    if not sound_only:
        exe, skyp, world = prepare()
        scn = os.path.join(S.BUILD, f"scenes_{tag}.bin")
        C.write_scenes(scn, range(C.NF))
    B.write_wav(wav, music.soundtrack())
    if not sound_only:
        tr = subprocess.Popen([exe, scn, skyp, world, str(S.W), str(S.H), str(S.SPP), "0", str(C.NF)], stdout=subprocess.PIPE)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}", "-r", str(S.FPS), "-i", "-",
                                "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", silent], stdin=tr.stdout)
        tr.stdout.close()
        enc.wait()
        if tr.wait() or enc.returncode:
            raise SystemExit("render failed")
    out = os.path.join(S.BUILD, f"{S.OUT}.mp4" if S.W == 1080 else f"{S.OUT}_{tag}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-af", f"volume={loud_gain(wav):.2f}dB", "-ar", "48000", "-shortest", "-movflags", "+faststart", out], check=True)
    print(f"{out}  ({C.NF} frames, {time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
