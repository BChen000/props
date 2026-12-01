"""Renders the plan (build/plan.json) to video parts: one H.264 file per shot / card block, same settings, joined later.

    python3 render_video.py --list                 # jobs and their cost estimate
    python3 render_video.py --jobs 0,5,9           # render these jobs
    python3 render_video.py --workers 2            # everything, split over 2 processes
    python3 render_video.py --still <video_seconds>  # one PNG
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

import scene
import track as T
import marbles as MB
import overlay as OV
import frames as FR
import gpcomp as C
from director import vcam_track, project_many, GW, GH

FPS = 30
PLAN = None
W, H = 1920, 1080


def load_plan():
    global PLAN
    if PLAN is None:
        PLAN = json.load(open("build/plan.json"))
    return PLAN


# ---------------------------------------------------------------- jobs
def jobs():
    p = load_plan()
    out = []
    for si, s in enumerate(p["segments"]):
        if "shots" in s:
            for k, sh in enumerate(s["shots"]):
                out.append(dict(seg=si, shot=k, v0=sh["v0"], v1=sh["v1"], kind=s["kind"]))
        else:
            # split long 2D segments into ~4 s chunks
            v = s["v0"]
            while v < s["v1"]:
                e = min(s["v1"], v + 120)
                out.append(dict(seg=si, shot=None, v0=v, v1=e, kind=s["kind"]))
                v = e
    for i, j in enumerate(out):
        j["id"] = i
        n = j["v1"] - j["v0"]
        j["cost"] = n * (1.0 if j["kind"] in ("race", "tour", "replay", "cold", "grid", "lights", "title") else
                         0.45 if j["kind"] in ("girl_in", "girl_out") else 0.25)
    return out


# ---------------------------------------------------------------- 3D shots
_world = {}
_tower = None
_tw = None
_map = None


def world(name):
    if name not in _world:
        _world[name] = FR.World(f"build/{name}.npz")
    return _world[name]


def ring_levels(W_, t):
    """Pink rings up the Pop Tube glow as marbles pass them."""
    f = int(np.clip(round(t * 150), 0, W_.nf - 1))
    hs = W_.lift[f][W_.st[f] == 3]
    lv = []
    for k in range(6):
        hk = 4.0 + k * (T.LIFT_TOP - T.LIFT_BOT - 7.0) / 5.0 - 1.0
        lv.append(float(np.max(np.exp(-np.abs(hs - hk) / 1.6))) if len(hs) else 0.0)
    return lv


def shot_glows(seg, sh, W_):
    gl = []
    sim0, rate, v0 = sh["sim0"], sh["rate"], sh["v0"]
    lamp_col = np.array([1.0, 0.04, 0.05])
    lights = seg.get("lights")
    for k in range(5):
        if lights:
            on, off = lights["on"][k], lights["out"]
            fn = (lambda vv, on=on, off=off: 1.0 if on <= vv < off else 0.0)
        else:
            fn = (lambda vv: 0.0)
        gl.append(dict(oid=10 + k, col=lamp_col, fn=fn, sig=(10, 3), pad=40))
    for k in range(6):
        gl.append(dict(oid=60 + k, col=np.array([0.95, 0.22, 0.62]),
                       fn=(lambda vv, k=k: ring_levels(W_, sim0 + (vv * FPS - v0) / FPS * rate)[k] * 0.9),
                       sig=(8, 3), pad=30))
    return gl


def focus_points(seg_kind, sh, W_, k):
    t = sh["sim0"] + k / FPS * sh["rate"]
    f = int(np.clip(round(t * 150), 0, W_.nf - 1))
    vis = W_.vis[f]
    P = W_.pos[f]
    if seg_kind == "tour":
        ids = [16]
        return P[ids], np.ones(1)
    zone = sh.get("zone")
    if zone:
        ids = [i for i in range(17) if vis[i] and W_.st[f, i] == 1 and zone[0] <= W_.s[f, i] <= zone[1]]
        if ids:
            return P[ids], np.ones(len(ids))
        return None, None
    foc = sh.get("focus")
    if foc:
        ids = [i for i in foc if vis[i]]
        if ids:
            x, y, zc = project_many(sh["cam"], P[ids])
            inside = (x > -60) & (x < GW + 60) & (y > -60) & (y < GH + 60) & (zc > 1)
            ids = [i for i, ok in zip(ids, inside) if ok]
        if ids:
            return P[ids], np.ones(len(ids))
    from timing import Race
    global _race_obj
    if "_race_obj" not in globals():
        _race_obj = Race()
    o = _race_obj.order(t)
    ids = [i for i in range(17) if vis[i]]
    if not ids:
        return None, None
    x, y, zc = project_many(sh["cam"], P[ids])
    inside = (x > -100) & (x < GW + 100) & (y > -100) & (y < GH + 100) & (zc > 1)
    ids = [i for i, ok in zip(ids, inside) if ok]
    if not ids:
        return None, None
    w = np.array([1.0 / (1.0 + (o.index(i) if i in o else 16) * 0.6) for i in ids])
    if seg_kind in ("replay", "cold") or sh.get("kind") == "forced":
        w = np.ones(len(ids))
    return P[ids], w


class RLim:
    """Marble radius in output pixels at zoom 1 for points seen by `cam`; limit = largest radius we allow."""
    def __init__(self, cam, limit):
        self.cam, self.limit = cam, limit
        self.foc = (GH / 2) / math.tan(math.radians(scene.CAMS[cam][2]) / 2)

    def __call__(self, P):
        x, y, zc = project_many(self.cam, np.atleast_2d(P))
        return self.foc / np.maximum(zc, 1e-3) * (W / GW)


def render_3d(job, out_path):
    p = load_plan()
    seg = p["segments"][job["seg"]]
    sh = seg["shots"][job["shot"]]
    W_ = world(seg.get("data", "race"))
    cam = sh["cam"]
    tag = sh.get("tag", "")
    C.configure(scene.module_for(cam))
    comp = C.Compositor(f"build/g/{cam}{tag}", shot_glows(seg, sh, W_))
    n = sh["v1"] - sh["v0"]
    kind = seg["kind"]
    scale = sh.get("scale")
    if sh.get("static_push"):
        vc = []
        for k in range(n):
            e = (k / max(n - 1, 1))
            e = e * e * (3 - 2 * e)
            vc.append((1160 + 20 * e, 758 + 12 * e, 1.44 + 0.14 * e))
    elif kind in ("title", "grid", "lights") or sh["rate"] == 0:
        vc = [(GW / 2, GH / 2, 1.0 + 0.10 * k / max(n - 1, 1)) for k in range(n)]
    elif scale == "far":
        vc = vcam_track(cam, lambda k: focus_points(kind, sh, W_, k), n, zbias=1.0, zmax=1.12, margin=(900, 700),
                        smooth=1.2)
    elif scale == "close":
        vc = vcam_track(cam, lambda k: focus_points(kind, sh, W_, k), n, zbias=1.0, zmax=2.0, margin=(80, 70),
                        smooth=0.45, rmax=RLim(cam, 125.0), xbias=0.07 if kind == "race" else 0.0)
    else:
        zb = 0.95 if cam in ("wide_front", "top_down", "room_wide") else 1.0
        vc = vcam_track(cam, lambda k: focus_points(kind, sh, W_, k), n, zbias=zb,
                        smooth=0.6 if kind != "replay" else 0.9, xbias=0.05 if kind == "race" else 0.0)
    enc = Encoder(out_path)
    for k in range(job["v0"] - sh["v0"], job["v1"] - sh["v0"]):
        v_frame = sh["v0"] + k
        v_sec = v_frame / FPS
        t = sh["sim0"] + k / FPS * sh["rate"]
        if sh["rate"] > 0:
            act = W_.marbles(t, rate=sh["rate"])
            can = comp.render(v_frame / FPS, act)
        else:
            # frozen simulation: marbles don't move; only the lamps change
            key = tuple(round(g["fn"](v_frame / FPS), 3) for g in comp.glist)
            if getattr(comp, "_frozen_key", None) != key:
                comp._frozen = comp.render(v_frame / FPS, W_.marbles(t, rate=0.05))
                comp._frozen_key = key
            can = comp._frozen
        cx, cy, z = vc[k]
        frame = np.ascontiguousarray(FR.crop_out(can, cx, cy, z))
        if kind == "title" and k < 12:
            a = (1 - k / 12) ** 2
            frame[:] = np.clip(frame * (1 - a) + np.array([255, 240, 255]) * a, 0, 255).astype(np.uint8)
        draw_3d_overlays(frame, seg, sh, v_sec, t, W_, k)
        enc.write(frame)
    enc.close()


def draw_3d_overlays(frame, seg, sh, v_sec, t, W_, k):
    global _tower, _map
    p = load_plan()
    kind = seg["kind"]
    if kind == "race":
        if _tower is None:
            _tower = OV.Tower()
            _map = OV.MiniMap()
            globals()["_tw"] = np.load("build/tower.npz")
        tw = globals()["_tw"]
        kr = int(np.clip(round(v_sec * FPS) - seg["v0"], 0, len(tw["y"]) - 1))
        from timing import Race
        global _race_obj
        if "_race_obj" not in globals():
            _race_obj = Race()
        lap = _race_obj.leader_lap(t)
        rows = []
        fl_on = [e for e in p["events"] if e["kind"] == "fl" and e["t"] <= v_sec <= e["t"] + e["dur"]]
        fl_i = fl_on[-1]["i"] if fl_on else None
        for m in range(16):
            pos = int(tw["pos"][kr, m])
            g = float(tw["gaps"][kr, m])
            fin = _race_obj.fin_t[m] > 0 and t >= _race_obj.fin_t[m]
            if pos == 1:
                gap = "WINNER" if fin else "LEADER"
            else:
                gap = f"+{g:.1f}"
            flags = []
            if fin:
                flags.append("fin")
            if fl_i == m and not fin:
                flags.append("fl")
            rows.append((m, float(tw["y"][kr, m]), pos, gap, flags))
        OV.Tower.draw(_tower, frame, dict(lap=lap, laps=16, rows=rows))
        f = int(np.clip(round(t * 150), 0, W_.nf - 1))
        dots = []
        for m in range(17):
            if W_.vis[f, m]:
                dots.append((m, float(W_.pos[f, m, 0]), float(W_.pos[f, m, 2])))
        OV.MiniMap.draw(_map, frame, dots, leader=_race_obj.order(t)[0])
    elif kind == "replay":
        tint = frame.astype(np.float32)
        frame[:] = np.clip(tint * 0.96 + np.array([4, 2, 10]), 0, 255).astype(np.uint8)
    elif kind == "lights":
        L = seg["lights"]
        n_on = sum(1 for x in L["on"] if v_sec >= x)
        OV.start_lights(frame, n_on, alpha=1.0)
    elif kind == "tour":
        sec = None
        f = int(np.clip(round(t * 150), 0, W_.nf - 1))
        if W_.st[f, 16] == 1:
            sec = T.section_at(float(W_.s[f, 16]))
        elif W_.st[f, 16] == 3:
            sec = "tube"


# ---------------------------------------------------------------- 2D segments
def bg_purple():
    k = ("bgp",)
    if k not in OV._cache:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
        base = np.stack([60 - 30 * r, 32 - 16 * r, 120 - 50 * r], -1)
        rings = (np.sin(r * 60) > 0.6) * 8
        img = np.clip(base + rings[..., None] * np.array([1.2, 0.8, 2.0]), 0, 255).astype(np.uint8)
        OV._cache[k] = img
    return OV._cache[k].copy()


# ---------------------------------------------------------------- the marble girl's room
_GS = None


def render_girl(job, enc, seg):
    global _GS
    import girlscene as G
    if _GS is None:
        _GS = G.GirlScene()
    p = load_plan()
    dur = (seg["v1"] - seg["v0"]) / FPS
    for v_frame in range(job["v0"], job["v1"]):
        t = (v_frame - seg["v0"]) / FPS
        if seg["kind"] == "girl_in":
            cam = G.path_in(t, dur, p["lofi_bar"])
        else:
            cam = G.path_out(t, dur)
        enc.write(_GS.frame(t + (0 if seg["kind"] == "girl_in" else 40.0), **cam))


# ---------------------------------------------------------------- teams: marble centre stage, name in a lower third
def team_card2(i, dt):
    frame = bg_purple()
    t = MB.TEAMS[i]
    col = t["cols"][0]
    if "band" not in OV._cache:
        yy, xx = np.mgrid[0:H, 0:W]
        OV._cache["band"] = ((xx + yy * 0.5) > (W * 0.45)) & ((xx + yy * 0.5) < (W * 0.45 + 260))
    band = OV._cache["band"]
    frame[band] = (frame[band] * 0.5 + np.array(col) * 0.5).astype(np.uint8)
    size = 600
    s = OV.ease_out(dt / 0.35)
    ic = MB.render_icon(i, size, rot=dt * 2.0, tilt=0.45)
    im = Image.fromarray(ic)
    if s < 0.999:
        im = im.resize((max(2, int(size * s)), max(2, int(size * s))), Image.BILINEAR)
    sh = OV.rgba(size + 200, 120)
    ImageDraw.Draw(sh).ellipse((100, 20, size + 100, 100), fill=(10, 4, 24, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    OV.blit(frame, OV.arr(sh), 1040 - (size + 200) / 2, 800 - 60)
    OV.blit(frame, np.asarray(im), 1040 - im.width / 2, 470 - im.height / 2)
    k = ("lower3", i)
    if k not in OV._cache:
        name = t["name"].upper()
        f = OV.font(64, 900)
        tw = OV.text_size(name, f)[0]
        wbox = max(560, tw + 200)
        lt = OV.rgba(wbox + 40, 190)
        d = ImageDraw.Draw(lt)
        d.rounded_rectangle((0, 20, wbox, 170), 26, fill=(26, 14, 54, 232))
        d.rounded_rectangle((0, 20, 26, 170), 13, fill=tuple(col) + (255,))
        d.text((58, 78), name, font=f, fill=OV.WHITE, anchor="lm")
        d.rounded_rectangle((58, 116, 178, 156), 12, fill=tuple(col) + (255,))
        d.text((118, 136), t["code"], font=OV.font(28, 900), fill=OV.PURPLE_D if sum(col) > 380 else OV.WHITE,
               anchor="mm")
        for j, c in enumerate(t["cols"][:3]):
            d.ellipse((196 + j * 44, 120, 228 + j * 44, 152), fill=tuple(c) + (255,), outline=(255, 255, 255, 255),
                      width=2)
        d.text((wbox - 30, 136), f"P{i + 1}", font=OV.font(30, 800), fill=OV.LAV, anchor="rm")
        sh_, pad = OV.shadowed(lt, 10, 140)
        OV._cache[k] = (OV.arr(sh_), pad)
    spr, pad = OV._cache[k]
    a = min(1.0, max(0.0, (dt - 0.05) / 0.2))
    x = 70 - (1 - OV.ease_out((dt - 0.05) / 0.35)) * 120
    OV.blit(frame, spr, x - pad, 830 - pad, a)
    return frame


def render_teams2(job, enc, seg):
    for v_frame in range(job["v0"], job["v1"]):
        v_sec = v_frame / FPS
        cur = seg["cards"][0]
        for c in seg["cards"]:
            if c["t0"] <= v_sec + 1e-6:
                cur = c
        enc.write(team_card2(cur["team"], v_sec - cur["t0"]))


# ---------------------------------------------------------------- podium (centre-right) + classification (left edge)
def results_rows(order):
    from timing import Race
    race = Race()
    ft = race.fin_t
    t_win = ft[order[0]]
    rows = []
    for p, m in enumerate(order):
        k = ("res2", p, m)
        if k not in OV._cache:
            im = OV.rgba(560, 52)
            d = ImageDraw.Draw(im)
            gold = [(255, 200, 40), (210, 214, 230), (226, 146, 80)]
            d.rounded_rectangle((0, 0, 559, 51), 14, fill=(26, 14, 54, 225))
            d.rounded_rectangle((0, 0, 56, 51), 14, fill=(gold[p] if p < 3 else (70, 50, 120)) + (255,))
            d.text((28, 26), str(p + 1), font=OV.font(28, 900), fill=OV.PURPLE_D if p < 3 else OV.WHITE, anchor="mm")
            im.alpha_composite(OV.icon(m, 40), (66, 6))
            d.text((118, 26), MB.TEAMS[m]["name"], font=OV.font(26, 800), fill=OV.WHITE, anchor="lm")
            g = ft[m] - t_win
            d.text((546, 26), "" if p == 0 else f"+{g:.2f}", font=OV.font(22, 700), fill=OV.LAV, anchor="rm")
            OV._cache[k] = OV.arr(im)
        rows.append(OV._cache[k])
    return rows


def render_podium2(job, enc, seg):
    order = seg["order"]
    rows = results_rows(order)
    rng = np.random.default_rng(5)
    conf = rng.random((150, 6))
    n_tot = seg["v1"] - seg["v0"]
    for v_frame in range(job["v0"], job["v1"]):
        v_sec = v_frame / FPS
        dt = v_sec - seg["v0"] / FPS
        frame = bg_purple()
        cx0 = 1240
        steps = [(1, cx0, 600, 300), (2, cx0 - 380, 690, 220), (3, cx0 + 380, 740, 180)]
        for (pl, cx, top, hgt) in steps:
            a = min(1.0, max(0.0, (dt - 0.2 * pl) / 0.3))
            k = ("step", pl)
            if k not in OV._cache:
                im = OV.rgba(320, 1080 - top)
                d = ImageDraw.Draw(im)
                colr = {1: (255, 200, 40), 2: (210, 214, 230), 3: (226, 146, 80)}[pl]
                d.rounded_rectangle((0, 0, 319, 1080 - top + 30), 24, fill=colr + (255,))
                d.text((160, 90), str(pl), font=OV.font(120, 900), fill=OV.PURPLE_D, anchor="mm")
                OV._cache[k] = OV.arr(im)
            rise = (1 - OV.ease_out((dt - 0.2 * pl) / 0.5)) * 300
            OV.blit(frame, OV._cache[k], cx - 160, top + rise, a)
            m = order[pl - 1]
            s = 290 if pl == 1 else 230
            ic = MB.render_icon(m, s, rot=dt * 1.5 + pl)
            bounce = abs(math.sin(dt * 3.0 + pl)) * (18 if pl == 1 else 8)
            OV.blit(frame, ic, cx - s / 2, top - s + 6 - bounce + rise, a)
        for p, spr in enumerate(rows):
            a = min(1.0, max(0.0, (dt - 0.6 - p * 0.07) / 0.25))
            if a > 0:
                OV.blit(frame, spr, 48 + (1 - a) * -80, 92 + p * 57, a)
        cols = [(255, 200, 40), (255, 104, 178), (44, 196, 196), (255, 255, 255), (150, 110, 240)]
        img = Image.fromarray(frame)
        d = ImageDraw.Draw(img)
        for c in conf:
            x = 640 + c[0] * (W - 640) + math.sin(dt * 2 + c[1] * 6) * 40
            y = (c[2] * -H + dt * (140 + c[3] * 160)) % (H + 40) - 20
            r = 6 + c[4] * 6
            ang = dt * 4 + c[5] * 6
            dx, dy = math.cos(ang) * r, math.sin(ang) * r * 0.5
            d.polygon([(x - dx, y - dy), (x + dy, y - dx * 0.4), (x + dx, y + dy), (x - dy, y + dx * 0.4)],
                      fill=cols[int(c[1] * 5) % 5])
        frame = np.asarray(img).copy()
        left = seg["v1"] - v_frame
        if left <= 8:
            a = ((8 - left + 1) / 8) ** 2
            frame = np.clip(frame * (1 - a) + np.array([255, 240, 255]) * a, 0, 255).astype(np.uint8)
        enc.write(frame)


RENDER_2D = dict(teams=render_teams2, podium=render_podium2, girl_in=render_girl, girl_out=render_girl)


# ---------------------------------------------------------------- encoder
class Encoder:
    def __init__(self, path):
        self.path = path
        self.tmp = path[:-4] + ".part.mp4"
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
               "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-g", "60",
               self.tmp]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    def write(self, frame):
        self.p.stdin.write(np.ascontiguousarray(frame[..., :3]).tobytes())

    def close(self):
        self.p.stdin.close()
        rc = self.p.wait()
        if rc == 0:
            os.replace(self.tmp, self.path)
        return rc


def part_path(job):
    return f"build/parts/{job['seg']:02d}_{job['v0']:06d}_{job['v1']:06d}.mp4"


def render_job(job):
    os.makedirs("build/parts", exist_ok=True)
    out = part_path(job)
    if os.path.exists(out):
        return
    p = load_plan()
    seg = p["segments"][job["seg"]]
    t0 = time.time()
    if job["shot"] is not None:
        sh = seg["shots"][job["shot"]]
        if not os.path.exists(f"build/g/{sh['cam']}{sh.get('tag', '')}_D.f16"):
            print(f"job {job['id']} waiting for camera {sh['cam']}", flush=True)
            return
        render_3d(job, out)
    else:
        enc = Encoder(out)
        RENDER_2D[seg["kind"]](job, enc, seg)
        enc.close()
    print(f"job {job['id']} {seg['kind']} {job['v1'] - job['v0']} fr {time.time() - t0:.1f}s", flush=True)


def still(v_sec):
    p = load_plan()
    vf = int(round(v_sec * FPS))
    for j in jobs():
        if j["v0"] <= vf < j["v1"]:
            j = dict(j, v0=vf, v1=vf + 1)
            seg = p["segments"][j["seg"]]

            class Grab:
                def __init__(self):
                    self.f = None

                def write(self, fr):
                    self.f = fr

                def close(self):
                    return 0
            g = Grab()
            if j["shot"] is not None:
                global Encoder
                E0 = Encoder
                Encoder = lambda path: g
                render_3d(j, None)
                Encoder = E0
            else:
                RENDER_2D[seg["kind"]](j, g, seg)
            Image.fromarray(g.f).save(f"build/still_{v_sec:07.2f}.png")
            print("still", v_sec, seg["kind"])
            return


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--jobs", default="")
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--worker", default="")
    ap.add_argument("--still", default="")
    a = ap.parse_args()
    if a.still:
        for s in a.still.split(","):
            still(float(s))
    elif a.list:
        js = jobs()
        print(len(js), "jobs, cost", sum(j["cost"] for j in js))
    elif a.jobs:
        kinds = a.jobs.split(",")
        for j in jobs():
            if str(j["id"]) in kinds or j["kind"] in kinds:
                render_job(j)
    elif a.worker:
        k, n = (int(x) for x in a.worker.split("/"))
        js = sorted(jobs(), key=lambda j: -j["cost"])
        loads = [0.0] * n
        mine = []
        for j in js:
            w = int(np.argmin(loads))
            loads[w] += j["cost"]
            if w == k:
                mine.append(j)
        for j in sorted(mine, key=lambda j: j["id"]):
            render_job(j)
    elif a.workers:
        procs = [subprocess.Popen([sys.executable, __file__, "--worker", f"{k}/{a.workers}"]) for k in range(a.workers)]
        for p_ in procs:
            p_.wait()
