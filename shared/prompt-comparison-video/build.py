"""Same-prompt comparison video (16:9, 1920x1080, 30 fps): title, the test, the prompt, all runs side by side,
each run "with sound" next to its stats, the numbers, what I saw, which one wins.

  python3 build.py <clips_dir> <objects> <index>          the whole video -> out/<name>.mp4
  python3 build.py <clips_dir> <objects> <index> --stills  one PNG per scene in out/stills/ (seconds)

<objects> is Minecraft's assets/objects folder or a zip of it and <index> its asset index (e.g. 34.json);
only the note block samples are read from them, for the music.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.environ.get("CONFIG", os.path.join(HERE, "comparison.json"))
OUT = os.environ.get("OUT", os.path.join(HERE, "out"))
BUILD = os.environ.get("BUILD", os.path.join(HERE, "build"))
FONTS = os.environ.get("FONTS", os.path.join(HERE, "fonts"))
W, H, FPS = 1920, 1080, 30
CRF = int(os.environ.get("CRF", "18"))
JOBS = int(os.environ.get("JOBS", "6"))
MUSIC_GAIN = float(os.environ.get("MUSIC_GAIN", "1.5"))
BG_BLUR, BG_TINT, BG_MIX, BG_ZOOM = 26, (24, 28, 40), 0.58, 0.06

WHITE = (245, 246, 248)
LGRAY = (205, 208, 214)
GRAY = (160, 165, 174)
ORANGE = (214, 140, 52)
NAVY = (21, 23, 31)
GREEN_DOT = (88, 190, 110)
BLUE_DOT = (95, 145, 235)

C = json.load(open(CONFIG))
MODELS = C["models"]
CLIPS = os.environ.get("CLIPS", HERE)

_fonts = {}


def F(kind, size):
    key = (kind, size)
    if key in _fonts:
        return _fonts[key]
    if kind == "anton":
        p = os.path.join(FONTS, "Anton-Regular.ttf")
        if not os.path.exists(p):
            p = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
        f = ImageFont.truetype(p, size)
    else:
        bold = kind == "sansb"
        p = os.path.join(FONTS, "Arimo[wght].ttf")
        if os.path.exists(p):
            f = ImageFont.truetype(p, size)
            f.set_variation_by_name("Bold" if bold else "Regular")
        else:
            f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf" % ("Bold" if bold else "Regular"), size)
    _fonts[key] = f
    return f


def timeline():
    d = C["durations"]
    tl, t = [], 0.0
    for kind in ("title", "test", "prompt", "side"):
        tl.append((kind, None, t, d[kind])); t += d[kind]
    for i, m in enumerate(MODELS):
        tl.append(("ws", i, t, d["with_sound"])); t += d["with_sound"]
        tl.append(("clip", i, t, m["frames"] / FPS)); t += m["frames"] / FPS
    for kind in ("numbers", "saw", "wins"):
        tl.append((kind, None, t, d[kind])); t += d[kind]
    return tl, t


_bg = None


def bg_base():
    global _bg
    if _bg is None:
        b = C["background"]
        p = os.path.join(BUILD, "bgframe.png")
        if not os.path.exists(p):
            os.makedirs(BUILD, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(b["t"]), "-i", os.path.join(CLIPS, MODELS[b["model"]]["clip"]),
                            "-frames:v", "1", "-vf", f"scale={W}:{H}", p + ".tmp.png"], check=True)
            os.replace(p + ".tmp.png", p)
        im = Image.open(p).convert("RGB").filter(ImageFilter.GaussianBlur(BG_BLUR))
        _bg = Image.blend(im, Image.new("RGB", (W, H), BG_TINT), BG_MIX)
    return _bg


def bg(gt):
    z = 1.0 + BG_ZOOM * (gt / 130.0)
    cw, ch = W / z, H / z
    x0, y0 = (W - cw) / 2, (H - ch) / 2
    return bg_base().transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR).convert("RGBA")


def text_layer(txt, font, fill, shadow=True):
    asc, desc = font.getmetrics()
    pad = 16
    im = Image.new("RGBA", (int(font.getlength(txt)) + 4 + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad + 2, pad + 3), txt, font=font, fill=(0, 0, 0, 150))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)))
    ImageDraw.Draw(im).text((pad, pad), txt, font=font, fill=tuple(fill) + (255,))
    return im, pad


class El:
    def __init__(self, im, x, y, start, rise=14, dur=0.45):
        self.im, self.x, self.y, self.start, self.rise, self.dur = im, x, y, start, rise, dur


def T(txt, font, fill, x, y, start, anchor="l", shadow=True, rise=14):
    im, pad = text_layer(txt, font, fill, shadow)
    if anchor == "c":
        x = x - (im.width - 2 * pad) / 2
    return El(im, x - pad, y - pad, start, rise)


def dot(x, y, color, start, r=7):
    im = Image.new("RGBA", (2 * r + 2, 2 * r + 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([1, 1, 2 * r + 1, 2 * r + 1], fill=tuple(color) + (255,))
    return El(im, x - r - 1, y - r - 1, start)


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def compose(base, els, t, dur, fade_out=0.4):
    out_a = 1 - ease((t - (dur - fade_out)) / fade_out) if fade_out and t > dur - fade_out else 1
    for e in els:
        if t < e.start:
            continue
        p = ease((t - e.start) / e.dur)
        a = p * out_a
        if a <= 0:
            continue
        im = e.im
        if a < 1:
            arr = np.array(im)
            arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * a).astype(np.uint8)
            im = Image.fromarray(arr, "RGBA")
        base.alpha_composite(im, (int(e.x), int(e.y + e.rise * (1 - p))))
    return base


def heading(txt, y, start=0.1, size=96):
    return T(txt, F("anton", size), WHITE, W / 2, y, start, "c")


def bullets(lines, color, y0, step, start, gap=0.35, size=38):
    f = F("sans", size)
    x = (W - max(f.getlength(s) for s in lines) - 40) / 2
    els = []
    for k, s in enumerate(lines):
        st = start + k * gap
        els.append(dot(x + 8, y0 + k * step + size * 0.62, color, st))
        els.append(T(s, f, WHITE, x + 40, y0 + k * step, st))
    return els


def wrap(txt, font, maxw):
    lines, cur = [], ""
    for w_ in txt.split(" "):
        t = (cur + " " + w_).strip()
        if font.getlength(t) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w_
    lines.append(cur)
    return lines


def scene_title():
    t = C["title"]
    return [T(t["headline"], F("anton", 140), LGRAY, W / 2, 300, 0.15, "c", rise=20),
            T(t["versus"], F("sansb", 44), GRAY, W / 2, 548, 0.55, "c"),
            T(t["subtitle"], F("sans", 36), GRAY, W / 2, 628, 0.85, "c"),
            T(t["tag"], F("sansb", 34), ORANGE, W / 2, 760, 1.25, "c")]


def scene_test():
    return [heading("THE TEST", 120)] + bullets(C["test"], GREEN_DOT, 340, 88, 0.5, 0.45, 40)


def scene_prompt():
    f = F("sans", 40)
    els, y, t, maxw = [heading("THE PROMPT", 100)], 300, 0.5, 1500
    for para in C["prompt"]:
        for line in wrap(para, f, maxw):
            els.append(T(line, f, WHITE, (W - maxw) / 2, y, t))
            y += 58; t += 0.12
        y += 34
    return els


def scene_ws(i):
    m = MODELS[i]
    return [heading("WITH SOUND", 430, 0.05, 92), T(m["name"], F("sansb", 56), m["color"], W / 2, 570, 0.2, "c")]


def scene_numbers():
    els = [heading("THE NUMBERS", 95)]
    cols = [330, 870, 1080, 1290, 1530]
    for x, h in zip(cols[1:], ["tokens", "cost", "time", "LUFS"]):
        els.append(T(h, F("sansb", 34), GRAY, x, 300, 0.35, shadow=False))
    for r, m in enumerate(MODELS):
        y, st = 372 + r * 92, 0.6 + r * 0.35
        els.append(T(m["name"], F("sansb", 42), m["color"], cols[0], y, st))
        for x, v in zip(cols[1:], [m["tokens"], m["cost"], m["time"].replace("about ", ""), m["lufs"]]):
            els.append(T(v, F("sans", 42), WHITE, x, y, st))
    for k, line in enumerate(C["footnotes"]):
        els.append(T(line, F("sans", 30), GRAY, W / 2, 830 + 48 * k, 2.4 + 0.2 * k, "c", shadow=False))
    return els


def scene_saw():
    return [heading("WHAT I SAW", 105)] + bullets(C["saw"], BLUE_DOT, 300, 92, 0.5, 0.5, 38)


def scene_wins():
    return [heading("WHICH ONE WINS?", 380, 0.1, 128),
            T(C["wins"]["line"], F("sansb", 46), LGRAY, W / 2, 575, 0.6, "c"),
            T(C["wins"]["small"], F("sans", 38), GRAY, W / 2, 655, 1.0, "c")]


SCENES = {"title": scene_title, "test": scene_test, "prompt": scene_prompt, "numbers": scene_numbers,
          "saw": scene_saw, "wins": scene_wins}
V = ["-c:v", "libx264", "-crf", str(CRF), "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS),
     "-video_track_timescale", "15360"]


def render_text_scene(els, dur, gt0, out, fade_in_black=False, fade_out_black=False, fade_out=0.4):
    n = int(round(dur * FPS))
    tmp = out[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-"] + V + [tmp], stdin=subprocess.PIPE)
    blk = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    for f in range(n):
        t = f / FPS
        c = compose(bg(gt0 + t), els, t, dur, fade_out)
        if fade_in_black and t < 0.5:
            c = Image.blend(blk, c, ease(t / 0.5))
        if fade_out_black and t > dur - 1.0:
            c = Image.blend(c, blk, ease((t - (dur - 1.0)) / 1.0))
        p.stdin.write(c.convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)


def ff(args, out):
    tmp = out[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + args + V + ["-an", tmp], check=True)
    os.replace(tmp, out)


def navy():
    return "color=c=0x%02x%02x%02x:s=%dx%d:r=%d" % (NAVY + (W, H, FPS))


def panel_png(i):
    m = MODELS[i]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((1395, 330), m["name"], font=F("sansb", 54), fill=tuple(m["color"]) + (255,))
    rows = [f"effort: {C['effort']}", f"tokens: {m['tokens']}", f"cost: {m['cost']}", f"time: {m['time']}",
            f"loudness: {m['lufs']} LUFS"]
    for k, s in enumerate(rows):
        d.text((1395, 422 + k * 66), s, font=F("sans", 38), fill=WHITE + (255,))
    p = os.path.join(BUILD, f"panel{i}.png")
    im.save(p)
    return p


def render_clip(i, out):
    m = MODELS[i]
    cw, chh = 1260, 709
    fc = (f"{navy()}[bg];[0:v]fps={FPS},scale={cw}:{chh}:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop=30[c];"
          f"[1:v]format=rgba,fade=in:st=0.15:d=0.4:alpha=1[p];"
          f"[bg][c]overlay=70:{(H - chh) // 2}:shortest=1[a];[a][p]overlay=0:0,format=yuv420p[o]")
    ff(["-i", os.path.join(CLIPS, m["clip"]), "-loop", "1", "-framerate", str(FPS), "-i", panel_png(i),
        "-filter_complex", fc, "-map", "[o]", "-frames:v", str(m["frames"])], out)


SIDE_POS = [(100, 66), (980, 66), (100, 596), (980, 596)]


def render_side(dur, out):
    n = int(round(dur * FPS))
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, m in enumerate(MODELS):
        x, y = SIDE_POS[i]
        d.text((x + 420 - F("sansb", 38).getlength(m["name"]) / 2, y - 52), m["name"], font=F("sansb", 38),
               fill=tuple(m["color"]) + (255,))
    lab = os.path.join(BUILD, "side.png")
    im.save(lab)
    ins, fc = [], f"{navy()}[b0];"
    for i, m in enumerate(MODELS):
        ins += ["-i", os.path.join(CLIPS, m["clip"])]
        fc += f"[{i}:v]fps={FPS},scale=840:472:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop={n}[c{i}];"
    ins += ["-loop", "1", "-framerate", str(FPS), "-i", lab]
    for i in range(4):
        x, y = SIDE_POS[i]
        fc += f"[b{i}][c{i}]overlay={x}:{y}:shortest=1[b{i + 1}];"
    fc += f"[b4][4:v]overlay=0:0,fade=in:d=0.3,fade=out:st={dur - 0.35}:d=0.35,format=yuv420p[o]"
    ff(ins + ["-filter_complex", fc, "-map", "[o]", "-frames:v", str(n)], out)


def render_scene(idx):
    tl, _ = timeline()
    k, i, s, d = tl[idx]
    out = os.path.join(BUILD, f"s{idx:02d}.mp4")
    if os.path.exists(out) and os.environ.get("FORCE") != "1":
        return out
    if k in SCENES:
        render_text_scene(SCENES[k](), d, s, out, fade_in_black=(k == "title"), fade_out_black=(k == "wins"),
                          fade_out=0.0 if k == "wins" else 0.4)
    elif k == "ws":
        render_text_scene(scene_ws(i), d, s, out, fade_out=0.25)
    elif k == "clip":
        render_clip(i, out)
    elif k == "side":
        render_side(d, out)
    return out


def audio(tl, total, out):
    import music
    sr, bar = music.SR, 60 / music.BPM * 4
    side_end = [s + d for k, _, s, d in tl if k == "side"][0]
    num_start = [s for k, _, s, d in tl if k == "numbers"][0]
    b_side, b_num, b_end = int(side_end / bar), int(num_start / bar), int(total / bar)
    sections = {"keys": [(0, b_side + 1), (b_num, b_end - 1)], "harp": [(1, b_side + 1), (b_num + 1, b_end - 1)],
                "bass": [(2, b_side + 1), (b_num, b_end - 1)], "drums": [(4, b_side), (b_num + 1, b_end - 2)],
                "bell": [(4, b_side), (b_num + 2, b_end - 2)], "end": [(b_end - 1, b_end)]}
    mus = music.render(total + 6, sections, os.path.join(BUILD, "snd"))
    n = int(total * sr)
    mus = mus[:n] if mus.shape[0] >= n else np.pad(mus, ((0, n - mus.shape[0]), (0, 0)))
    tg = np.arange(n) / sr
    pts = [(0, 1.0), (side_end - 0.6, 1.0), (side_end + 0.2, 0.0)]
    for k, i, s, d in tl:
        if k == "ws":
            pts += [(s, 0.0), (s + 0.01, 0.0)]
        if k == "numbers":
            pts += [(s, 0.0), (s + 0.8, 1.0)]
    pts.sort()
    env = np.interp(tg, [p[0] for p in pts], [p[1] for p in pts]).astype(np.float32)
    mix = np.tanh(mus * 2.2) / 2.2 * (env * np.clip((total - tg) / 2.5, 0, 1))[:, None] * MUSIC_GAIN
    for k, i, s, d in tl:
        if k != "clip":
            continue
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(CLIPS, MODELS[i]["clip"]), "-f", "f32le",
                              "-ac", "2", "-ar", str(sr), "-"], capture_output=True, check=True).stdout
        a = np.frombuffer(raw, np.float32).reshape(-1, 2)[: int(d * sr)]
        st = int(s * sr)
        m_ = min(len(a), n - st)
        mix[st:st + m_] += a[:m_] * np.minimum(1, np.arange(m_) / (0.02 * sr))[:, None]
    if np.abs(mix).max() > 1:
        mix = np.tanh(mix)
    raw = os.path.join(BUILD, "mix.f32")
    mix.astype(np.float32).tofile(raw)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", raw, "-c:a", "aac",
                    "-b:a", "256k", out], check=True)


def stills():
    tl, _ = timeline()
    d = os.path.join(OUT, "stills")
    os.makedirs(d, exist_ok=True)
    for k, i, s, dur in tl:
        if k in SCENES or k == "ws":
            els = SCENES[k]() if k in SCENES else scene_ws(i)
            t = min(dur - 0.6, 3.0) if k != "ws" else 1.2
            compose(bg(s + t), els, t, dur).convert("RGB").save(os.path.join(d, f"{k}{'' if i is None else i}.png"))
    print("stills in", d)


def main():
    global CLIPS
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 3:
        sys.exit(__doc__)
    CLIPS = os.path.abspath(args[0])
    os.makedirs(BUILD, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    if "--stills" in sys.argv:
        return stills()
    subprocess.run([sys.executable, os.path.join(HERE, "get_sounds.py"), args[1], args[2], os.path.join(BUILD, "snd")], check=True)
    tl, total = timeline()
    bg_base()
    with ThreadPoolExecutor(JOBS) as ex:
        list(ex.map(lambda i: subprocess.run([sys.executable, __file__, "--scene", str(i)], check=True,
                                             env=dict(os.environ, CLIPS=CLIPS)), range(len(tl))))
    sys.path.insert(0, HERE)
    audio(tl, total, os.path.join(BUILD, "audio.m4a"))
    with open(os.path.join(BUILD, "list.txt"), "w") as fl:
        for idx in range(len(tl)):
            fl.write(f"file 's{idx:02d}.mp4'\n")
    vid = os.path.join(BUILD, "video_only.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(BUILD, "list.txt"),
                    "-c", "copy", vid], check=True)
    final = os.path.join(OUT, C["name"] + ".mp4")
    tmp = final[:-4] + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid, "-i", os.path.join(BUILD, "audio.m4a"), "-map", "0:v",
                    "-map", "1:a", "-c", "copy", "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, final)
    print(final, f"{total:.1f} s")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--scene":
        render_scene(int(sys.argv[2]))
    else:
        main()
