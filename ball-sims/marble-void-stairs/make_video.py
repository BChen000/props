"""Marble Void Stairs: one command from geometry to the finished Short.

    python3 make_video.py            # everything: scene, sim, bake, camera, frames, sound, mp4, thumbnail
    python3 make_video.py still 1.5 9 14.6 21.2   # full-size stills at these times into build/stills/
    python3 make_video.py frames     # only the frame render (resumes finished chunks)
"""
import os
import struct
import subprocess
import sys
import time

import numpy as np

import settings as S
import scene

HERE = S.HERE
B = S.BUILD
CH = 60  # frames per encoded chunk


def run(cmd, **kw):
    print("+", " ".join(cmd) if isinstance(cmd, list) else cmd, flush=True)
    subprocess.run(cmd, check=True, **kw)


def srgb_lin(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def compile_all():
    os.makedirs(B, exist_ok=True)
    for name, extra in (("sim", []), ("render", ["-fopenmp", "-ffast-math"])):
        src, exe = os.path.join(HERE, name + ".c"), os.path.join(B, name)
        if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
            run(["gcc", "-O3", "-march=native", *extra, "-o", exe, src, "-lm"])


def step_scene():
    os.makedirs(B, exist_ok=True)
    print("scene:", scene.write(os.path.join(B, "scene.txt")))
    look = {
        "light": S.LIGHT_DIR, "wall": srgb_lin(S.WALL_RGB), "wood": srgb_lin((190, 110, 56)),
        "plaster": srgb_lin((226, 223, 216)), "metal": srgb_lin((34, 34, 37)), "cable": srgb_lin((120, 122, 126)),
        "white": srgb_lin((240, 240, 236)), "cloud": srgb_lin((250, 250, 250)), "ambtint": S.AMB_TINT,
        "key": (S.KEY, 0, 0), "amb": (S.AMB, 0, 0), "sky": (S.SKY, 0, 0), "exposure": (S.EXPOSURE, 0, 0),
        "langle": (S.LIGHT_ANGLE, 0, 0), "mmin": S.MARBLE_MIN_LIGHT,
    }
    with open(os.path.join(B, "look.txt"), "w") as f:
        for k, v in look.items():
            f.write("%s %.6f %.6f %.6f\n" % (k, *v))
        for z, l in S.LIGHT_PROFILE:
            f.write("lp %.4f %.4f 0\n" % (z, l))


def step_sim():
    p = S.SIM
    t0 = time.time()
    run([os.path.join(B, "sim"), os.path.join(B, "scene.txt"), B, str(S.FPS), str(S.DURATION + 0.2), str(p["k"]), str(p["dt"]),
         str(p["e_wood"]), str(p["e_ball"]), str(p["e_wall"]), str(p["mu_wood"]), str(p["mu_ball"]), str(p["mu_metal"]),
         str(p["gamma_t"]), str(p["roll_damp"]), "-200", str(p["seed"])])
    print("sim %.0f s" % (time.time() - t0))
    raw = open(os.path.join(B, "pos_raw.bin"), "rb").read()
    frames, o = [], 0
    while o < len(raw):
        n = struct.unpack_from("<i", raw, o)[0]; o += 4
        frames.append(np.frombuffer(raw, np.float32, 3 * n, o).reshape(n, 3)); o += 12 * n
    nmax = max(len(f) for f in frames)
    arr = np.full((len(frames), nmax, 3), np.nan, np.float32)
    for i, f in enumerate(frames):
        arr[i, :len(f)] = f
    with open(os.path.join(B, "pos.bin"), "wb") as f:
        f.write(struct.pack("<ii", len(frames), nmax)); f.write(arr.tobytes())
    names = list(S.PALETTES)
    m = np.loadtxt(os.path.join(B, "marbles.txt"), ndmin=2)
    cols = np.zeros((nmax, 3), np.float32)
    for i, (ts, pal, idx) in enumerate(m):
        cols[i] = srgb_lin(S.PALETTES[names[int(pal)]][int(idx)])
    cols.tofile(os.path.join(B, "colors.bin"))
    print("marbles:", nmax, "frames:", len(frames))


def pchip(ts, ys, t):
    ts, ys = np.asarray(ts, float), np.asarray(ys, float)
    n = len(ts)
    h = np.diff(ts); dl = np.diff(ys) / h
    m = np.zeros(n)
    for i in range(1, n - 1):
        if dl[i - 1] * dl[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
    m[0], m[-1] = dl[0] * 0.0, dl[-1] * 0.0
    i = int(np.clip(np.searchsorted(ts, t) - 1, 0, n - 2))
    u = (t - ts[i]) / h[i]
    u = min(max(u, 0.0), 1.0)
    h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


def cam_at(t):
    K = S.CAMERA
    ts = [k[0] for k in K]
    ta = S.CAM_ACCEL_FROM
    tt = min(t, ta)
    pos = np.array([pchip(ts, [k[1][j] for k in K], tt) for j in range(3)])
    yaw = pchip(ts, [k[2] for k in K], tt)
    pitch = pchip(ts, [k[3] for k in K], tt)
    if t > ta:
        tau = t - ta
        last = K[-1]
        frac = min(1.0, tau / (last[0] - ta))
        p0 = np.array([pchip(ts, [k[1][j] for k in K], ta) for j in range(3)])
        pos = p0.copy()
        pos[:2] = p0[:2] + (np.array(last[1][:2]) - p0[:2]) * (frac * frac * (3 - 2 * frac))
        pos[2] = p0[2] - S.CAM_FALL["v0"] * tau - 0.5 * S.CAM_FALL["a"] * tau * tau
        yaw, pitch = last[2], last[3]
    pitch = max(-89.9, min(89.9, pitch))
    y, p = np.radians(yaw), np.radians(pitch)
    f = np.array([np.cos(p) * np.cos(y), np.cos(p) * np.sin(y), np.sin(p)])
    u = np.array([-np.sin(p) * np.cos(y), -np.sin(p) * np.sin(y), np.cos(p)])
    return pos, f, u


def door_glow(t):
    g = []
    for d in S.DOORS:
        x = 0.1
        if t >= d["t"] - 0.08:
            a = t - d["t"]
            x += 2.6 * np.exp(-max(a, 0) / 0.28) * min(1, (a + 0.08) / 0.08)
            if a < d["dur"]:
                x += 0.4 * min(1, max(a, 0) / 0.2)
            else:
                x += 0.4 * np.exp(-(a - d["dur"]) / 0.8)
        g.append(x)
    return g


def fade_at(t):
    a, b = S.FADE_OUT
    u = min(1, max(0, (t - a) / (b - a)))
    return 1 - u * u * (3 - 2 * u)


def step_cam(path=None):
    nf = int(round(S.DURATION * S.FPS))
    rec = 12 + 8 + 1
    out = [float(nf), float(rec)]
    for fr in range(nf):
        t = fr / S.FPS
        K = 1
        for (a, b, k) in S.MOTION_BLUR:
            if a <= t < b:
                K = k
        out.append(float(K))
        for s in range(K):
            ts = t if K == 1 else t + (s / (K - 1) - 0.5) * S.SHUTTER / S.FPS
            p, f, u = cam_at(ts)
            g = door_glow(ts) + [0] * (8 - len(S.DOORS))
            a, b = S.LIGHT_B_ON
            lb = min(1, max(0, (ts - a) / (b - a)))
            out += [ts, *p, *f, *u, S.VFOV, fade_at(t), *g, lb * lb * (3 - 2 * lb)]
    np.array(out, np.float32).tofile(path or os.path.join(B, "cam.bin"))
    return nf


def step_bake():
    bake = os.path.join(B, "bake.bin")
    key = open(os.path.join(B, "scene.txt")).read() + open(os.path.join(B, "look.txt")).read() + open(os.path.join(HERE, "render.c")).read()
    import hashlib
    h = hashlib.sha256(key.encode()).hexdigest()
    stamp = os.path.join(B, "bake.sha")
    if os.path.exists(bake) and os.path.exists(stamp) and open(stamp).read() == h:
        return
    t0 = time.time()
    run([os.path.join(B, "render"), "bake", os.path.join(B, "scene.txt"), os.path.join(B, "look.txt"), bake])
    open(stamp, "w").write(h)
    print("bake %.0f s" % (time.time() - t0))


def render_args(f0, f1, w=None, h=None, extra=None):
    return [os.path.join(B, "render"), "video", os.path.join(B, "scene.txt"), os.path.join(B, "look.txt"),
            os.path.join(B, "bake.bin"), os.path.join(B, "pos.bin"), os.path.join(B, "colors.bin"), os.path.join(B, "cam.bin"),
            str(w or S.W), str(h or S.H), str(f0), str(f1), str(S.AA_EXTRA if extra is None else extra)]


def step_stills(times, w=None, h=None):
    from PIL import Image
    w, h = w or S.W, h or S.H
    d = os.path.join(B, "stills"); os.makedirs(d, exist_ok=True)
    for t in times:
        fr = int(round(t * S.FPS))
        t0 = time.time()
        p = subprocess.run(render_args(fr, fr + 1, w, h), stdout=subprocess.PIPE, check=True)
        img = np.frombuffer(p.stdout, np.uint8).reshape(h, w, 3)
        Image.fromarray(img).save(os.path.join(d, "t%05.2f.png" % t))
        print("still %.2f s: %.1f s" % (t, time.time() - t0), flush=True)


def step_frames():
    nf = int(round(S.DURATION * S.FPS))
    d = os.path.join(B, "chunks"); os.makedirs(d, exist_ok=True)
    for c0 in range(0, nf, CH):
        c1 = min(nf, c0 + CH)
        out = os.path.join(d, "c%04d.mp4" % c0)
        if os.path.exists(out):
            continue
        tmp = os.path.join(d, "tmp_c%04d.mp4" % c0)
        t0 = time.time()
        rp = subprocess.Popen(render_args(c0, c1), stdout=subprocess.PIPE)
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{S.W}x{S.H}",
                               "-r", str(S.FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                               "-pix_fmt", "yuv420p", tmp], stdin=rp.stdout)
        rp.stdout.close()
        ff.wait(); rp.wait()
        if rp.returncode != 0 or ff.returncode != 0:
            raise SystemExit("chunk %d failed" % c0)
        os.rename(tmp, out)
        print("chunk %d-%d: %.0f s" % (c0, c1, time.time() - t0), flush=True)
    lst = os.path.join(d, "list.txt")
    with open(lst, "w") as f:
        for c0 in range(0, nf, CH):
            f.write("file 'c%04d.mp4'\n" % c0)
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(B, "video_noaudio.mp4")])


def step_mux():
    os.makedirs(os.path.join(B, "out"), exist_ok=True)
    run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "video_noaudio.mp4"), "-i", os.path.join(B, "audio.wav"),
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
         "-movflags", "+faststart", os.path.join(B, "out", "short.mp4")])


def step_thumb():
    from PIL import Image
    fr = int(round(S.THUMB_T * S.FPS))
    p = subprocess.run(render_args(fr, fr + 1, S.W, S.H, 8), stdout=subprocess.PIPE, check=True)
    img = np.frombuffer(p.stdout, np.uint8).reshape(S.H, S.W, 3)
    os.makedirs(os.path.join(B, "out"), exist_ok=True)
    Image.fromarray(img).save(os.path.join(B, "out", "thumbnail.jpg"), quality=93)



def step_preview(w=540, h=960):
    """Half-size preview of the whole video (no sound), to check motion and timing."""
    nf = int(round(S.DURATION * S.FPS))
    out = os.path.join(B, "preview.mp4")
    rp = subprocess.Popen(render_args(0, nf, w, h, 2), stdout=subprocess.PIPE)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(S.FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=rp.stdout)
    rp.stdout.close(); ff.wait(); rp.wait()
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    compile_all()
    if args and args[0] == "still":
        step_scene(); step_bake(); step_cam()
        step_stills([float(a) for a in args[1:]])
    elif args and args[0] == "frames":
        step_frames()
    elif args and args[0] == "sim":
        step_scene(); step_sim()
    elif args and args[0] == "cam":
        step_cam()
    elif args and args[0] == "preview":
        step_scene(); step_bake(); step_cam(); print(step_preview())
    else:
        step_scene(); step_sim(); step_bake(); step_cam()
        run([sys.executable, os.path.join(HERE, "audio.py")])
        step_frames(); step_mux(); step_thumb()
        print("done:", os.path.join(B, "out", "short.mp4"))
