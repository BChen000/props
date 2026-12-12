"""One command for the whole Short: sky, scene records, frames (C tracer), soundtrack, mux.
    python3 make_video.py            # 1080x1920, SPP from settings
    RES=540x960 SPP=1 python3 make_video.py   # quick draft"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as S  # noqa: E402
import choreo as C  # noqa: E402
import music  # noqa: E402
import sky  # noqa: E402
import bells as B  # noqa: E402

BUILD = os.path.join(HERE, "build")


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def build_tracer():
    exe = os.path.join(BUILD, "loophop")
    src = os.path.join(HERE, "loophop.c")
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        sh(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-o", exe, src, "-lm"])
    return exe


def loud_gain(wav, target=-13.0, ceiling=-1.0):
    """Static gain to -13 LUFS (no dynamic normalising, which would break the loop), kept under a -1 dB peak."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "ebur128=peak=sample", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    tail = r[r.rfind("Summary:"):]
    i_lufs = float(tail.split("I:")[1].split("LUFS")[0])
    peak = float(tail.split("Peak:")[1].split("dBFS")[0])
    return min(target - i_lufs, ceiling - peak)


def main():
    os.makedirs(BUILD, exist_ok=True)
    t0 = time.time()
    exe = build_tracer()
    skyp = os.path.join(BUILD, "sky.bin")
    if not os.path.exists(skyp):
        sky.write(skyp)
    tag = f"{S.W}x{S.H}"
    scn = os.path.join(BUILD, f"scenes_{tag}.bin")
    C.write_scenes(scn, range(C.NF))
    wav = os.path.join(BUILD, "music.wav")
    B.write_wav(wav, music.soundtrack())
    silent = os.path.join(BUILD, f"video_{tag}.mp4")
    env = dict(os.environ, C_UNLIT=S.UNLIT, C_EDGE=S.EDGE, C_MARBLE=S.MARBLE, BASE_GLOW=str(S.BASE_GLOW))
    tr = subprocess.Popen([exe, scn, skyp, str(S.W), str(S.H), str(S.SPP), "0", str(C.NF)], stdout=subprocess.PIPE, env=env)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}",
                            "-r", str(S.FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", silent], stdin=tr.stdout)
    tr.stdout.close()
    enc.wait()
    if tr.wait() or enc.returncode:
        raise SystemExit("render failed")
    out = os.path.join(BUILD, f"{S.OUT}.mp4" if S.W == 1080 else f"{S.OUT}_{tag}.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-af", f"volume={loud_gain(wav):.2f}dB", "-ar", "48000", "-shortest", out])
    print(f"{out}  ({C.NF} frames, {time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
