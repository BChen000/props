#!/usr/bin/env python3
"""Marble Drop LIVE: an interactive marble game for a YouTube livestream, drawn live on your Mac.

Viewers type in chat to drop a marble with their name on it. It bounces down a board of pegs, ringing a bell on
every hit, and lands in a bucket for points; today's top droppers show on the left. Every new like drops a LIKE
marble and a Super Chat drops ten. When chat is quiet the board plays by itself, with a MARBLE RAIN every 10 minutes.

Once:  python3 -m pip install skia-python pymunk numpy grpcio
       Chat and likes use the same Google sign-in as chat_host.py: keep chat_host.py and client_secret*.json
       in this folder. Without them the game still runs, it just can't see chat.
Run:   python3 marble_drop.py                                   asks for the stream key, streams for 11 hours
       python3 marble_drop.py --record demo.mp4 --seconds 60 --fake-chat     a test video with pretend viewers
While it runs, type in this Terminal window and press Enter to drop marbles yourself, without the chat:
       red 5      one marble named MOD (HOST_NAME) at spot 5; any color, any spot, or neither
       x10 blue   ten at once (up to 50)
       rain       a MARBLE RAIN now
       Your marbles score no points, so viewers keep the leaderboard.
"""
import argparse
import errno
import json
import math
import os
import platform
import queue
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections import deque
from datetime import datetime

import numpy as np
import pymunk
import skia

# ---------------------------------------------------------------------------------------------- settings
# Each setting can be overridden with an environment variable named MARBLE_DROP_<NAME>.
HOURS = 11.0                 # stop streaming after this long (YouTube only archives streams under 12 hours)
VIDEO_BITRATE = "4500k"
MUSIC = "mix.m4a"            # background music file next to this script ("" for none)
MUSIC_GAIN = 0.18
SFX_GAIN = 0.55
IDLE_S = 15.0                # when no viewer has dropped a marble for this long...
HOUSE_EVERY_S = 2.5          # ...the board drops one of its own this often
RAIN_EVERY_MIN = 10.0        # a MARBLE RAIN this often (0 = never)
RAIN_MARBLES = 30
USER_COOLDOWN_S = 4.0        # one viewer can drop again after this long...
USER_MAX_ON_BOARD = 2        # ...and have at most this many marbles falling at once
MEGA_MARBLES = 10            # marbles for a Super Chat, Super Sticker or new membership
MAX_MARBLES = 80
LIKE_POLL_S = 60.0           # check the like count this often (1 YouTube quota unit each time)
MAX_LIKE_MARBLES = 10        # at most this many LIKE marbles per check
HOST_NAME = "MOD"            # the name on marbles you drop by typing in the Terminal
TITLE = "MARBLE DROP"
CALL_TO_ACTION = "TYPE IN CHAT TO DROP YOUR MARBLE!"
BUCKETS = [100, 30, 10, 5, 50, 5, 10, 30, 100]

for _name in [n for n in list(globals()) if n.isupper()]:
    _env = os.environ.get("MARBLE_DROP_" + _name)
    if _env is not None:
        _cur = globals()[_name]
        globals()[_name] = (_env if isinstance(_cur, str) else
                            [int(x) for x in _env.split(",")] if isinstance(_cur, list) else type(_cur)(float(_env)))

HERE = os.path.dirname(os.path.abspath(__file__))
SCORES_FILE = os.path.join(HERE, "marble_drop_scores.json")
RTMP_URL = os.environ.get("MARBLE_DROP_RTMP", "rtmp://a.rtmp.youtube.com/live2")

W, H, FPS = 1920, 1080, 30
SR = 44100
SPF = SR // FPS                      # audio samples per video frame (1470)
STRIP_X0, STRIP_X1 = 656, 1264       # the middle 9:16 strip that the Shorts feed shows: the whole game lives here
CX = (STRIP_X0 + STRIP_X1) / 2
BX0, BX1 = 680, 1240                 # board walls
BALL_R, PEG_R = 13, 6
SPAWN_Y = 188
PEG_Y0, PEG_ROWS, PEG_DY, PEG_DX = 258, 13, 46, 56
BUCKET_TOP, FLOOR_Y = 868, 1040
BUCKET_W = (BX1 - BX0) / len(BUCKETS)

COLORS = {"red": (255, 82, 82), "orange": (255, 150, 56), "yellow": (255, 214, 64), "green": (76, 222, 128),
          "cyan": (64, 224, 240), "blue": (72, 140, 255), "purple": (168, 112, 255), "pink": (255, 112, 196),
          "white": (236, 238, 250)}
ALIASES = {"gold": "yellow", "violet": "purple", "teal": "cyan", "aqua": "cyan", "lime": "green", "rose": "pink",
           "rojo": "red", "azul": "blue", "verde": "green", "rosa": "pink", "amarillo": "yellow", "morado": "purple",
           "naranja": "orange", "blanco": "white"}
VALUE_COLORS = {100: (255, 214, 64), 50: (255, 112, 196), 30: (168, 112, 255), 10: (72, 140, 255), 5: (64, 224, 200)}
NAVY_TOP, NAVY_BOTTOM = (9, 13, 38), (20, 26, 70)
NEON = (70, 224, 255)


def log(text):
    print(datetime.now().strftime("%H:%M:%S ") + text, flush=True)


def rgb(c, a=255):
    return skia.Color(int(c[0]), int(c[1]), int(c[2]), int(a))


def mix(c1, c2, t):
    return tuple(a + (b - a) * t for a, b in zip(c1, c2))


def typeface(bold=True):
    style = skia.FontStyle.Bold() if bold else skia.FontStyle.Normal()
    for family in ("Avenir Next", "Poppins", "Helvetica Neue", "Arial", "DejaVu Sans"):
        tf = skia.Typeface.MakeFromName(family, style)
        if tf and tf.getFamilyName().lower() == family.lower():
            return tf
    return skia.Typeface.MakeFromName(None, style) or skia.Typeface.MakeDefault()


TF_BOLD = typeface(True)
_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = skia.Font(TF_BOLD, size)
    return _fonts[size]


def text(canvas, s, x, y, size, color, align="center", alpha=255, outline=0, outline_color=(0, 0, 0), glow=0):
    f = font(size)
    w = f.measureText(s)
    x0 = x - w / 2 if align == "center" else x - w if align == "right" else x
    if glow:
        canvas.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color=rgb(color, alpha * 0.8),
                                                   MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, glow)))
    if outline:
        canvas.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color=rgb(outline_color, alpha * 0.85),
                                                   Style=skia.Paint.kStroke_Style, StrokeWidth=outline,
                                                   StrokeJoin=skia.Paint.kRound_Join))
    canvas.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color=rgb(color, alpha)))
    return w


# ---------------------------------------------------------------------------------------------- sound

def bell(freq, seconds=1.1):
    t = np.arange(int(SR * seconds)) / SR
    attack = np.minimum(1.0, t / 0.002)
    s = (np.sin(2 * np.pi * freq * t) * np.exp(-t * 3.2)
         + 0.42 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 5.0)
         + 0.22 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t * 8.0)
         + 0.10 * np.sin(2 * np.pi * freq * 4.2 * t) * np.exp(-t * 12.0))
    s *= attack
    return (s / np.abs(s).max()).astype(np.float32)


def note(semitones_from_c4):
    return 261.63 * 2 ** (semitones_from_c4 / 12)


PENTA = [0, 2, 4, 7, 9]


def penta(i):
    return 12 * (i // 5) + PENTA[i % 5]


class Audio:
    """Mixes the bells of the game with looping background music, one video frame of sound at a time."""

    def __init__(self, music_path):
        self.voices = []          # [samples, position, left gain, right gain, start delay in samples]
        self.cache = {}
        self.music = None         # the whole track, decoded once: a long-running decoder could stall the game
        self.music_pos = 0
        if music_path and os.path.exists(music_path) and shutil.which("ffmpeg"):
            r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", music_path,
                                "-f", "s16le", "-ar", str(SR), "-ac", "2", "pipe:1"],
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE)
            if r.returncode == 0 and len(r.stdout) >= SR * 4:
                self.music = np.frombuffer(r.stdout, np.int16).reshape(-1, 2)
                log(f"Music: {os.path.basename(music_path)}, {len(self.music) / SR / 60:.1f} min, looping.")
            else:
                log(f"Music: couldn't read {os.path.basename(music_path)}; playing bells only.")

    def sample(self, semis):
        if semis not in self.cache:
            self.cache[semis] = bell(note(semis))
        return self.cache[semis]

    def play(self, semis, gain, x=CX, delay_frames=0):
        if len(self.voices) > 48:
            self.voices.pop(0)
        pan = max(-1.0, min(1.0, (x - CX) / 320))
        angle = (pan + 1) * math.pi / 4
        self.voices.append([self.sample(semis), 0, gain * math.cos(angle) * 1.2, gain * math.sin(angle) * 1.2,
                            int(delay_frames * SPF)])

    def frame(self):
        out = np.zeros((SPF, 2), np.float32)
        keep = []
        for v in self.voices:
            samples, pos, gl, gr, delay = v
            start = min(delay, SPF)
            v[4] = max(0, delay - SPF)
            n = min(SPF - start, len(samples) - pos)
            if n > 0:
                chunk = samples[pos:pos + n]
                out[start:start + n, 0] += chunk * gl
                out[start:start + n, 1] += chunk * gr
                v[1] = pos + n
            if v[1] < len(samples):
                keep.append(v)
        self.voices = keep
        out *= SFX_GAIN
        if self.music is not None:
            n = len(self.music)
            idx = (self.music_pos + np.arange(SPF)) % n
            out += self.music[idx].astype(np.float32) * (MUSIC_GAIN / 32768)
            self.music_pos = (self.music_pos + SPF) % n
        return (np.tanh(out) * 32000).astype(np.int16).tobytes()

    def close(self):
        pass


# ---------------------------------------------------------------------------------------------- game

def marble_sprite(color):
    size = 2 * BALL_R + 10
    surf = skia.Surface(size, size)
    c = surf.getCanvas()
    m = size / 2
    c.drawCircle(m + 1.5, m + 2.5, BALL_R, skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 110),
                                                      MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 2)))
    shader = skia.GradientShader.MakeRadial(
        skia.Point(m - BALL_R * 0.35, m - BALL_R * 0.4), BALL_R * 1.55,
        [rgb(mix(color, (255, 255, 255), 0.55)), rgb(color), rgb(mix(color, (0, 0, 0), 0.5))], [0.0, 0.45, 1.0])
    c.drawCircle(m, m, BALL_R, skia.Paint(AntiAlias=True, Shader=shader))
    c.drawOval(skia.Rect.MakeXYWH(m - BALL_R * 0.6, m - BALL_R * 0.72, BALL_R * 0.62, BALL_R * 0.4),
               skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 215)))
    return surf.makeImageSnapshot()


PEGS = []                            # (x, y, row): 9 pegs on even rows, 8 on odd rows
for _row in range(PEG_ROWS):
    for _k in (range(-4, 5) if _row % 2 == 0 else range(-4, 4)):
        PEGS.append((CX + (_k + (0 if _row % 2 == 0 else 0.5)) * PEG_DX, PEG_Y0 + _row * PEG_DY, _row))
BUMPS = [(x, PEG_Y0 + r * PEG_DY) for r in range(1, PEG_ROWS, 2) for x in (BX0, BX1)]   # wall bumps on odd rows

BALL, PEG, WALL = 1, 2, 3


class Marble:
    __slots__ = ("id", "body", "shape", "color", "sprite", "name", "uid", "kind", "born", "landed", "settle", "bucket")


class Scores:
    """Today's points per viewer, kept in a file so a restart doesn't lose them."""

    def __init__(self):
        try:
            with open(SCORES_FILE, encoding="utf-8") as f:
                self.d = json.load(f)
        except (OSError, ValueError):
            self.d = {}
        self._today()

    def _today(self):
        day = datetime.now().strftime("%Y-%m-%d")
        if self.d.get("day") != day:
            self.d = {"day": day, "players": {}, "drops": 0, "likes": 0}

    def add(self, uid, name, points):
        self._today()
        p = self.d["players"].setdefault(uid, {"name": name, "points": 0, "drops": 0})
        p["name"], p["points"], p["drops"] = name, p["points"] + points, p["drops"] + 1

    def count(self, key, n=1):
        self._today()
        self.d[key] = self.d.get(key, 0) + n

    def top(self, n):
        self._today()
        return sorted(self.d["players"].values(), key=lambda p: (-p["points"], p["name"].lower()))[:n]

    def save(self):
        try:
            with open(SCORES_FILE + ".tmp", "w", encoding="utf-8") as f:
                json.dump(self.d, f)
            os.replace(SCORES_FILE + ".tmp", SCORES_FILE)
        except OSError:
            pass


HOST_UID = "host"                    # marbles typed into the Terminal


def clean_name(name):
    name = re.sub(r"\s+", " ", (name or "").lstrip("@")).strip()
    return (name[:13] + "…") if len(name) > 14 else name or "viewer"


class Game:
    def __init__(self, audio):
        self.audio = audio
        self.t = 0.0
        self.frame_no = 0
        self.space = pymunk.Space()
        self.space.gravity = (0, 900)
        self.space.iterations = 12
        self.marbles = {}
        self.next_id = 1
        self.pending = []                  # spawns waiting for room: (name, uid, color, column, kind)
        self.last_spawn = -1.0
        self.last_human = -1e9
        self.last_house = 0.0
        self.next_rain = RAIN_EVERY_MIN * 60 if RAIN_EVERY_MIN > 0 else float("inf")
        self.users = {}                    # uid -> last drop time
        self.peg_flash = {}                # peg index -> (color, time)
        self.bucket_flash = [0.0] * len(BUCKETS)
        self.bucket_color = [(255, 255, 255)] * len(BUCKETS)
        self.popups = []                   # [text, x, y, color, time, size]
        self.particles = []                # [x, y, vx, vy, color, time]
        self.banners = []                  # [text, color, time, seconds, size]
        self.feed = []                     # recent results for the panel
        self.hits = []
        self.scores = Scores()
        self.panels_dirty = True
        self.color_cycle = 0
        self.sprites = {name: marble_sprite(c) for name, c in COLORS.items()}
        self._build()

    def _build(self):
        static = self.space.static_body
        for i, (x, y, _) in enumerate(PEGS):
            s = pymunk.Circle(static, PEG_R, (x, y))
            s.elasticity, s.friction, s.collision_type = 0.55, 0.25, PEG
            s.peg = i
            self.space.add(s)
        for x, y in BUMPS:
            s = pymunk.Circle(static, 10, (x, y))
            s.elasticity, s.friction, s.collision_type = 0.5, 0.3, WALL
            self.space.add(s)
        walls = [((BX0, 120), (BX0, FLOOR_Y)), ((BX1, 120), (BX1, FLOOR_Y)), ((BX0, FLOOR_Y), (BX1, FLOOR_Y))]
        walls += [((BX0 + i * BUCKET_W, BUCKET_TOP), (BX0 + i * BUCKET_W, FLOOR_Y)) for i in range(1, len(BUCKETS))]
        for a, b in walls:
            s = pymunk.Segment(static, a, b, 2.5)
            s.elasticity, s.friction, s.collision_type = 0.35, 0.4, WALL
            self.space.add(s)

        def on_peg(arbiter, space, data):
            if not arbiter.is_first_contact:
                return
            ball, peg = arbiter.shapes if arbiter.shapes[0].collision_type == BALL else arbiter.shapes[::-1]
            self.hits.append((peg.peg, ball.marble, arbiter.total_impulse.length))

        if hasattr(self.space, "on_collision"):
            self.space.on_collision(BALL, PEG, post_solve=on_peg)
        else:                                                   # pymunk 6
            handler = self.space.add_collision_handler(BALL, PEG)
            handler.post_solve = on_peg

    # ------------------------------------------------------------------ requests from chat, likes, the house
    def request(self, ev):
        kind = ev[0]
        if kind == "drop":
            _, uid, name, msg = ev
            now = self.t
            if now - self.users.get(uid, -1e9) < USER_COOLDOWN_S:
                return
            if sum(1 for m in self.marbles.values() if m.uid == uid and m.landed is None) >= USER_MAX_ON_BOARD:
                return
            if any(p[1] == uid for p in self.pending):
                return
            self.users[uid] = now
            words = re.findall(r"[a-záéíóúñ]+|\d+", (msg or "").lower())
            color = next((ALIASES.get(w, w) for w in words if ALIASES.get(w, w) in COLORS), None)
            if color is None:
                color = list(COLORS)[sum(map(ord, uid)) % len(COLORS)]
            column = next((int(w) for w in words if w.isdigit() and 1 <= int(w) <= len(BUCKETS)), None)
            self.pending.append((clean_name(name), uid, color, column, "player"))
            self.last_human = now
        elif kind == "host":                             # typed into the Terminal: no cooldown, no points
            text = ev[1].lower()
            if text in ("help", "?"):
                return "Type: red 5 (color and spot, both optional), x10 blue (ten at once), rain (MARBLE RAIN)."
            if text == "rain":
                self.next_rain = self.t
                return "MARBLE RAIN!"
            m = re.search(r"\bx(\d+)\b", text)
            count = max(1, min(int(m.group(1)), 50)) if m else 1
            words = re.findall(r"[a-záéíóúñ]+|\d+", re.sub(r"\bx\d+\b", " ", text))
            color = next((ALIASES.get(w, w) for w in words if ALIASES.get(w, w) in COLORS), None)
            column = next((int(w) for w in words if w.isdigit() and 1 <= int(w) <= len(BUCKETS)), None)
            start = random.randrange(len(COLORS))
            for i in range(count):
                self.pending.append((HOST_NAME, HOST_UID, color or list(COLORS)[(start + i) % len(COLORS)], column,
                                     "player"))
            self.last_human = self.t
            return (f"{count} {HOST_NAME} marble{'s' if count > 1 else ''}" + (f", {color}" if color else "")
                    + (f", spot {column}" if column else "") + ".")
        elif kind == "mega":
            _, uid, name, what = ev
            for i in range(MEGA_MARBLES):
                self.pending.append((clean_name(name), uid, list(COLORS)[i % len(COLORS)], None, "player"))
            self.banner(f"MEGA DROP! THANK YOU {clean_name(name).upper()}", (255, 214, 64), 4.0, 30)
            self.last_human = self.t
        elif kind == "likes":
            n = min(ev[1], MAX_LIKE_MARBLES)
            self.scores.count("likes", ev[1])
            self.panels_dirty = True
            for _ in range(n):
                self.pending.append(("LIKE", "like", "pink", None, "like"))
            if n:
                self.banner(f"+{ev[1]} LIKE{'S' if ev[1] > 1 else ''}! THANK YOU", (255, 112, 196), 2.5, 32)

    def banner(self, s, color, seconds=2.5, size=40):
        self.banners = [b for b in self.banners if self.t - b[2] < b[3]][-2:]
        self.banners.append([s, color, self.t, seconds, size])

    def _spawn(self, name, uid, color, column, kind):
        m = Marble()
        m.id, m.name, m.uid, m.kind, m.color = self.next_id, name, uid, kind, color
        self.next_id += 1
        m.sprite = self.sprites[color]
        m.born, m.landed, m.settle, m.bucket = self.t, None, 0.0, None
        if column:
            x = BX0 + (column - 0.5) * BUCKET_W + random.uniform(-6, 6)
        else:
            x = CX + random.uniform(-150, 150)
        x = min(max(x, BX0 + BALL_R + 4), BX1 - BALL_R - 4)
        body = pymunk.Body(1, pymunk.moment_for_circle(1, 0, BALL_R))
        body.position = (x, SPAWN_Y)
        body.velocity = (random.uniform(-25, 25), 0)
        shape = pymunk.Circle(body, BALL_R)
        shape.elasticity, shape.friction, shape.collision_type = 0.45, 0.25, BALL
        shape.marble = m.id
        m.body, m.shape = body, shape
        self.space.add(body, shape)
        self.marbles[m.id] = m
        if kind == "player":
            self.audio.play(penta(15), 0.25, x)

    # ------------------------------------------------------------------ simulation
    def update(self):
        dt = 1 / FPS
        self.t += dt
        self.frame_no += 1
        t = self.t
        if t >= self.next_rain:
            self.next_rain = t + RAIN_EVERY_MIN * 60
            self.banner("MARBLE RAIN!", (64, 224, 240), 3.0, 52)
            for i in range(RAIN_MARBLES):
                self.pending.append((None, "house", list(COLORS)[i % len(COLORS)], random.randint(1, len(BUCKETS)),
                                     "house"))
        if t - self.last_human > IDLE_S and t - self.last_house > HOUSE_EVERY_S and not self.pending:
            self.last_house = t
            self.color_cycle += 1
            self.pending.append((None, "house", list(COLORS)[self.color_cycle % len(COLORS)], None, "house"))
        if self.pending and t - self.last_spawn > 0.12 and len(self.marbles) < MAX_MARBLES:
            self.last_spawn = t
            self._spawn(*self.pending.pop(0))

        self.hits = []
        for _ in range(4):
            self.space.step(dt / 4)
        played = 0
        for peg, mid, impulse in self.hits:
            m = self.marbles.get(mid)
            if m is None:
                continue
            self.peg_flash[peg] = (COLORS[m.color], t)
            if played < 6 and impulse > 25:
                row = PEGS[peg][2]
                self.audio.play(penta(PEG_ROWS - 1 - row), min(1.0, max(0.18, impulse / 450)) * 0.32, PEGS[peg][0])
                played += 1

        for m in list(self.marbles.values()):
            p, v = m.body.position, m.body.velocity
            if m.landed is None:
                if p.y > BUCKET_TOP + 4:
                    m.settle = m.settle + dt if v.length < 90 else 0.0
                    if m.settle > 0.2 or p.y > FLOOR_Y - BALL_R - 6:
                        self._land(m)
                elif t - m.born > 40 or p.y > H + 60 or p.x < BX0 - 40 or p.x > BX1 + 40:
                    self._remove(m)
            elif t - m.landed > 1.4:
                self._remove(m)

        for k in [k for k, (_, t0) in self.peg_flash.items() if t - t0 > 0.35]:
            del self.peg_flash[k]
        self.popups = [p for p in self.popups if t - p[4] < 1.4]
        self.particles = [q for q in self.particles if t - q[5] < 1.5]
        for q in self.particles:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[3] += 700 * dt
        self.banners = [b for b in self.banners if t - b[2] < b[3]]

    def _land(self, m):
        m.landed = self.t
        b = min(len(BUCKETS) - 1, max(0, int((m.body.position.x - BX0) // BUCKET_W)))
        m.bucket = b
        points = BUCKETS[b]
        x = BX0 + (b + 0.5) * BUCKET_W
        self.bucket_flash[b] = self.t
        self.bucket_color[b] = COLORS[m.color]
        jackpot = points == max(BUCKETS)
        if m.kind == "player":
            if m.uid != HOST_UID:
                self.scores.add(m.uid, m.name, points)
                self.scores.count("drops")
            self.feed = ([(m.name, points, m.color)] + self.feed)[:6]
            self.panels_dirty = True
            self.popups.append([f"+{points} {m.name}", x, BUCKET_TOP - 10, VALUE_COLORS[points], self.t, 24])
        else:
            self.popups.append([f"+{points}", x, BUCKET_TOP - 10, VALUE_COLORS[points], self.t, 24])
        base = {100: 17, 50: 15, 30: 13, 10: 11, 5: 10}[points]
        self.audio.play(penta(base), 0.28, x)
        self.audio.play(penta(base + 2), 0.22, x, delay_frames=3)
        if jackpot:
            for i, step in enumerate((15, 17, 18, 20)):
                self.audio.play(penta(step), 0.3, x, delay_frames=4 + 4 * i)
            for _ in range(50):
                ang = random.uniform(math.pi * 1.1, math.pi * 1.9)
                speed = random.uniform(250, 650)
                self.particles.append([x, FLOOR_Y - 30, math.cos(ang) * speed, math.sin(ang) * speed,
                                       random.choice(list(COLORS.values())), self.t])
            if m.kind == "player":
                self.banner(f"JACKPOT! {m.name.upper()} +{points}", (255, 214, 64), 3.0, 40)

    def _remove(self, m):
        self.space.remove(m.body, m.shape)
        del self.marbles[m.id]

    # ------------------------------------------------------------------ drawing
    def draw_static(self, canvas):
        paint = skia.Paint(Shader=skia.GradientShader.MakeLinear(
            [skia.Point(0, 0), skia.Point(0, H)], [rgb(NAVY_TOP), rgb(NAVY_BOTTOM)]))
        canvas.drawRect(skia.Rect.MakeWH(W, H), paint)
        for i in range(70):                                              # faint stars
            rnd = random.Random(i)
            canvas.drawCircle(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.8, 2.0),
                              skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, rnd.randint(30, 90))))
        board = skia.Rect.MakeLTRB(STRIP_X0 + 10, 140, STRIP_X1 - 10, 1064)
        canvas.drawRoundRect(board, 26, 26, skia.Paint(AntiAlias=True, Color=rgb(NEON, 120),
                                                       MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)))
        canvas.drawRoundRect(board, 26, 26, skia.Paint(AntiAlias=True, Color=skia.Color(14, 19, 52, 245)))
        canvas.drawRoundRect(board, 26, 26, skia.Paint(AntiAlias=True, Color=rgb(NEON, 200),
                                                       Style=skia.Paint.kStroke_Style, StrokeWidth=3))
        text(canvas, TITLE, CX, 76, 60, (255, 255, 255), glow=10)
        for i in range(len(BUCKETS)):                                    # drop arrows
            x = BX0 + (i + 0.5) * BUCKET_W
            path = skia.Path()
            path.moveTo(x - 7, 210)
            path.lineTo(x + 7, 210)
            path.lineTo(x, 219)
            path.close()
            canvas.drawPath(path, skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 60)))
            text(canvas, str(i + 1), x, 204, 14, (255, 255, 255), alpha=70)
        glow = skia.Paint(AntiAlias=True, Color=rgb(NEON, 90), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5))
        core = skia.Paint(AntiAlias=True, Color=skia.Color(215, 245, 255))
        for x, y, _ in PEGS:
            canvas.drawCircle(x, y, PEG_R + 4, glow)
            canvas.drawCircle(x, y, PEG_R, core)
        for x, y in BUMPS:
            canvas.drawCircle(x, y, 10, skia.Paint(AntiAlias=True, Color=rgb(NEON, 210)))
        for i, value in enumerate(BUCKETS):
            r = skia.Rect.MakeLTRB(BX0 + i * BUCKET_W + 3, BUCKET_TOP, BX0 + (i + 1) * BUCKET_W - 3, FLOOR_Y)
            canvas.drawRect(r, skia.Paint(Color=rgb(VALUE_COLORS[value], 56)))
            text(canvas, str(value), r.centerX(), FLOOR_Y - 16, 25 if value < 100 else 23, VALUE_COLORS[value])
        line = skia.Paint(AntiAlias=True, Color=rgb(NEON, 210), StrokeWidth=4, Style=skia.Paint.kStroke_Style,
                          StrokeCap=skia.Paint.kRound_Cap)
        for i in range(1, len(BUCKETS)):
            x = BX0 + i * BUCKET_W
            canvas.drawLine(x, BUCKET_TOP, x, FLOOR_Y, line)
        canvas.drawLine(BX0, 230, BX0, FLOOR_Y, line)
        canvas.drawLine(BX1, 230, BX1, FLOOR_Y, line)
        canvas.drawLine(BX0, FLOOR_Y, BX1, FLOOR_Y, line)
        self.draw_panels(canvas)

    def draw_panels(self, canvas):
        def panel(x0, title, color):
            r = skia.Rect.MakeLTRB(x0, 140, x0 + 560, 1064)
            canvas.drawRoundRect(r, 24, 24, skia.Paint(AntiAlias=True, Color=skia.Color(16, 22, 58, 225)))
            canvas.drawRoundRect(r, 24, 24, skia.Paint(AntiAlias=True, Color=rgb(color, 170),
                                                       Style=skia.Paint.kStroke_Style, StrokeWidth=3))
            text(canvas, title, x0 + 280, 205, 34, color)

        left = 48
        panel(left, "TOP DROPPERS TODAY", (255, 214, 64))
        top = self.scores.top(8)
        if not top:
            text(canvas, "Nobody yet. Be the first!", left + 280, 300, 26, (255, 255, 255), alpha=200)
        medals = [(255, 214, 64), (210, 220, 235), (230, 150, 90)]
        for i, p in enumerate(top):
            y = 285 + i * 78
            canvas.drawRoundRect(skia.Rect.MakeXYWH(left + 24, y - 44, 512, 64), 16, 16,
                                 skia.Paint(AntiAlias=True, Color=skia.Color(255, 255, 255, 18 if i % 2 else 30)))
            text(canvas, str(i + 1), left + 62, y, 30, medals[i] if i < 3 else (180, 190, 220))
            text(canvas, p["name"], left + 100, y, 30, (255, 255, 255), align="left")
            text(canvas, str(p["points"]), left + 516, y, 30, (255, 214, 64), align="right")
        text(canvas, f"{self.scores.d.get('drops', 0)} marbles dropped today", left + 280, 1000, 24, (160, 175, 215))
        text(canvas, f"{self.scores.d.get('likes', 0)} likes", left + 280, 1036, 22, (255, 112, 196))

        right = W - 48 - 560
        panel(right, "HOW TO PLAY", NEON)
        lines = [("Type anything in chat", (255, 255, 255)), ("to drop your marble!", (255, 255, 255)),
                 ("Add a color: red, blue, pink…", (190, 205, 240)),
                 ("Add a number 1-9 to pick a spot", (190, 205, 240)),
                 ("Every like drops a LIKE marble", (255, 112, 196)),
                 ("Super Chat = MEGA DROP", (255, 214, 64))]
        for i, (s, c) in enumerate(lines):
            text(canvas, s, right + 280, 268 + i * 48 + (12 if i >= 2 else 0), 27, c)
        text(canvas, "LAST DROPS", right + 280, 640, 30, NEON)
        if not self.feed:
            text(canvas, "Waiting for your marble…", right + 280, 700, 25, (255, 255, 255), alpha=170)
        for i, (name, points, color) in enumerate(self.feed):
            y = 700 + i * 58
            canvas.drawImage(self.sprites[color], right + 60, y - 26)
            text(canvas, name, right + 108, y, 27, (255, 255, 255), align="left")
            text(canvas, f"+{points}", right + 510, y, 28, VALUE_COLORS[points], align="right")

    def draw(self, canvas):
        t = self.t
        pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.6)
        text(canvas, CALL_TO_ACTION, CX, 122, 24, (255, 214, 64), alpha=165 + 90 * pulse, glow=6 if pulse > 0.6 else 0)
        for b, t0 in enumerate(self.bucket_flash):
            k = 1 - (t - t0) / 0.6
            if 0 < k <= 1:
                r = skia.Rect.MakeLTRB(BX0 + b * BUCKET_W + 3, BUCKET_TOP, BX0 + (b + 1) * BUCKET_W - 3, FLOOR_Y)
                canvas.drawRect(r, skia.Paint(Color=rgb(self.bucket_color[b], 110 * k)))
        for peg, (color, t0) in self.peg_flash.items():
            k = 1 - (t - t0) / 0.35
            x, y, _ = PEGS[peg]
            canvas.drawCircle(x, y, PEG_R + 7, skia.Paint(AntiAlias=True, Color=rgb(color, 200 * k),
                                                          MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 5)))
            canvas.drawCircle(x, y, PEG_R, skia.Paint(AntiAlias=True, Color=rgb(mix((215, 245, 255), color, k))))
        fade = skia.Paint()
        sampling = skia.SamplingOptions()
        half = BALL_R + 5
        for m in self.marbles.values():
            p = m.body.position
            if m.landed is not None and t - m.landed > 0.6:
                fade.setAlphaf(max(0.0, 1 - (t - m.landed - 0.6) / 0.8))
                canvas.drawImage(m.sprite, p.x - half, p.y - half, sampling, fade)
            else:
                canvas.drawImage(m.sprite, p.x - half, p.y - half)
        for m in self.marbles.values():
            if m.name and m.landed is None:
                p = m.body.position
                text(canvas, m.name, p.x, p.y - BALL_R - 7, 19, (255, 255, 255), outline=4,
                     outline_color=(10, 14, 40))
        for q in self.particles:
            k = 1 - (t - q[5]) / 1.5
            canvas.drawCircle(q[0], q[1], 3.5, skia.Paint(AntiAlias=True, Color=rgb(q[4], 255 * k)))
        for s, x, y, color, t0, size in self.popups:
            k = (t - t0) / 1.4
            text(canvas, s, x, y - 60 * k, size, color, alpha=255 * min(1, 2.2 * (1 - k)), outline=4,
                 outline_color=(10, 14, 40))
        for s, color, t0, seconds, size in self.banners[-1:]:
            k = (t - t0) / seconds
            alpha = 255 * min(1.0, k * 8, (1 - k) * 5)
            y = 560
            w = font(size).measureText(s)
            scale = min(1.0, 560 / (w + 40))
            canvas.save()
            canvas.translate(CX, y)
            canvas.scale(scale, scale)
            canvas.drawRoundRect(skia.Rect.MakeLTRB(-w / 2 - 22, -size - 4, w / 2 + 22, size * 0.45),
                                 20, 20, skia.Paint(AntiAlias=True, Color=skia.Color(8, 10, 30, int(alpha * 0.8))))
            text(canvas, s, 0, 0, size, color, alpha=alpha, glow=8)
            canvas.restore()


# ---------------------------------------------------------------------------------------------- inputs

class FakeChat:
    """Pretend viewers, for test videos."""
    NAMES = ["kid3", "MarbleFan", "sky_blue", "Zoe", "pixelpanda", "Leo_7", "ruby", "TacoCat", "luna", "gamer_gus"]
    WORDS = ["", "", "red", "blue", "pink please", "green 5", "gold!!", "purple 1", "9", "orange", "hi", "lets go"]

    def __init__(self):
        self.next = 1.0
        self.next_like = 12.0
        self.next_mega = 25.0

    def events(self, t):
        out = []
        if t >= self.next:
            self.next = t + random.uniform(0.8, 3.0)
            name = random.choice(self.NAMES)
            out.append(("drop", "fake-" + name, "@" + name, random.choice(self.WORDS)))
        if t >= self.next_like:
            self.next_like = t + random.uniform(15, 30)
            out.append(("likes", random.randint(1, 3)))
        if t >= self.next_mega:
            self.next_mega = t + 60
            out.append(("mega", "fake-mega", "@SuperFan", "Super Chat"))
        return out


class YouTubeChat:
    """Reads the live chat and like count of the broadcast that this game streams to (via chat_host.py)."""

    def __init__(self, stream_key):
        self.key = stream_key
        self.events = queue.Queue()
        self.ok = False
        self.ref, self.msgs, self.slowest = None, 0, 0.0
        try:
            sys.path.insert(0, HERE)
            import chat_host as ch
        except ImportError:
            log("Chat is off: chat_host.py isn't in this folder.")
            return
        self.ch = ch
        secret = ch.find_client_secret()
        if not secret:
            log("Chat is off: no client_secret*.json in this folder (see chat_host.py for the Google setup).")
            return
        try:
            import grpc
        except ImportError:
            log("Chat is off: run  python3 -m pip install grpcio  once.")
            return
        self.grpc = grpc
        self.state = ch.State()
        self.yt = ch.YouTube(ch.Google(secret), self.state)
        target = ch.GRPC_TARGET
        channel = (grpc.insecure_channel(target) if os.environ.get("CHAT_HOST_GRPC_INSECURE")
                   else grpc.secure_channel(target, grpc.ssl_channel_credentials()))
        self.stream_list = channel.unary_stream(ch.GRPC_METHOD, request_serializer=lambda b: b,
                                                response_deserializer=lambda b: b)
        self.ok = True
        threading.Thread(target=self._run, daemon=True).start()

    def _find_broadcast(self):
        streams = self.yt.call("GET", "/liveStreams", {"part": "id,cdn", "mine": "true", "maxResults": 50})
        ids = [s["id"] for s in streams.get("items", [])
               if s.get("cdn", {}).get("ingestionInfo", {}).get("streamName") == self.key]
        if not ids:
            return None
        for b in self.yt.live_now():
            if b.get("contentDetails", {}).get("boundStreamId") in ids:
                return b
        return None

    def _run(self):
        ch = self.ch
        while True:
            try:
                b = self._find_broadcast()
            except Exception as e:                               # network, sign-in, quota
                log(f"Chat: couldn't look for the live stream ({e}); trying again in a minute.")
                time.sleep(60)
                continue
            if not b:
                time.sleep(30)
                continue
            log(f"Chat: reading the chat of \"{b['snippet'].get('title', '')}\".")
            chat = type("ChatRef", (), {})()
            chat.id, chat.tag, chat.alive, chat.call, chat.connects = b["snippet"]["liveChatId"], "[game]", True, None, []
            self.ref = chat
            seen, order = set(), deque()
            raw = queue.Queue()
            reader = threading.Thread(target=ch.read_chat, args=(chat, self.yt.google, self.state, raw, self.grpc,
                                                                 self.stream_list), daemon=True)
            reader.start()
            joined = time.time()
            likes, next_likes = None, 0.0
            while chat.alive:
                try:
                    _, items = raw.get(timeout=1)
                    if items is None:
                        break
                    late = 0.0
                    for m in items:
                        if m["id"]:
                            if m["id"] in seen:
                                continue                         # already seen before a reconnect
                            seen.add(m["id"])
                            order.append(m["id"])
                            if len(order) > 5000:
                                seen.discard(order.popleft())
                        at = ch.parse_time(m["at"])
                        if at < joined - 15:
                            continue                             # chat history from before the game joined
                        if m["type"] == ch.TEXT and m["text"]:
                            self.events.put(("drop", m["author"] or m["name"], m["name"], m["text"]))
                        elif m["type"] in ch.KINDS:
                            self.events.put(("mega", m["author"], m["name"], ch.KINDS[m["type"]]))
                        else:
                            continue
                        self.msgs += 1
                        late = max(late, time.time() - at)
                    self.slowest = max(self.slowest, late)
                    if late > 60:
                        log(f"Chat: messages reached the game up to {late / 60:.1f} min late.")
                except queue.Empty:
                    pass
                if time.time() >= next_likes:
                    next_likes = time.time() + LIKE_POLL_S
                    try:
                        r = self.yt.call("GET", "/videos", {"part": "statistics", "id": b["id"]})
                        count = int(((r.get("items") or [{}])[0].get("statistics") or {}).get("likeCount", 0))
                        if likes is not None and count > likes:
                            self.events.put(("likes", count - likes))
                        likes = count if likes is None else max(likes, count)
                    except Exception as e:
                        log(f"Chat: couldn't read the like count ({e}).")
            chat.alive = False
            log("Chat: the stream's chat ended; looking for the stream again.")
            time.sleep(30)

    def poll(self):
        out = []
        while True:
            try:
                out.append(self.events.get_nowait())
            except queue.Empty:
                return out

    def report(self):
        """Chat numbers since the last report, for the status line every 10 minutes."""
        if not self.ok:
            return ""
        now = time.time()
        conns = sum(1 for t in list(self.ref.connects) if now - t < 600) if self.ref else 0
        text = f"; chat: {self.msgs} messages, {conns} connections"
        if self.msgs:
            text += f", slowest message {self.slowest:.0f} s"
        self.msgs, self.slowest = 0, 0.0
        return text


class Console:
    """Lines typed into this Terminal window while the game runs (see the top of this file)."""

    def __init__(self):
        self.lines = queue.Queue()
        if hasattr(signal, "SIGTTIN"):
            signal.signal(signal.SIGTTIN, signal.SIG_IGN)    # run in the background, reading must fail, not freeze us
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        buf = b""
        while True:
            try:
                if os.isatty(0) and os.tcgetpgrp(0) != os.getpgrp():
                    time.sleep(1)                        # running in the background: the Terminal isn't ours to read
                    continue
                chunk = os.read(0, 1024)             # not sys.stdin: a thread waiting there can crash Python on exit
            except OSError as e:
                if e.errno == errno.EIO:
                    time.sleep(1)
                    continue
                return
            if not chunk:
                return
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.decode("utf-8", "replace").strip()
                if text:
                    self.lines.put(("host", text))

    def poll(self):
        out = []
        while True:
            try:
                out.append(self.lines.get_nowait())
            except queue.Empty:
                return out


# ---------------------------------------------------------------------------------------------- output

def pick_video_encoder(variants=None):
    """The first H.264 encoder setup that works with this ffmpeg: the Mac's hardware encoder, else libx264."""
    kbps = int(float(VIDEO_BITRATE.lower().rstrip("k")))
    rate = ["-b:v", VIDEO_BITRATE, "-maxrate", VIDEO_BITRATE, "-bufsize", f"{2 * kbps}k"]
    if variants is None:
        variants = []
        if platform.system() == "Darwin":
            variants += [["-c:v", "h264_videotoolbox", "-allow_sw", "1", "-realtime", "1", "-profile:v", "high"],
                         ["-c:v", "h264_videotoolbox"]]
        variants.append(["-c:v", "libx264", "-preset", "veryfast"])
    for v in variants:
        test = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                               f"color=c=black:s={W}x{H}:r={FPS}", "-t", "0.3", *v, *rate, "-pix_fmt", "yuv420p",
                               "-f", "null", "-"], capture_output=True, stdin=subprocess.DEVNULL)
        if test.returncode == 0:
            return v + rate
    sys.exit("This ffmpeg can't encode H.264 video.")


class Output:
    """ffmpeg encoding the frames and sound to YouTube (or to a file). Frames go in through stdin, sound through a
    named pipe; each has its own writer thread so neither can block the other."""

    def __init__(self, target, record, video):
        self.dead = False
        self.tmp = tempfile.mkdtemp(prefix="marble_drop_")
        self.fifo = os.path.join(self.tmp, "sound.pcm")
        os.mkfifo(self.fifo)
        cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-framerate", str(FPS),
               "-probesize", "32", "-analyzeduration", "0", "-thread_queue_size", "64", "-i", "pipe:0",
               "-f", "s16le", "-ar", str(SR), "-ac", "2", "-probesize", "32", "-analyzeduration", "0",
               "-thread_queue_size", "1024", "-i", self.fifo,
               *video, "-pix_fmt", "yuv420p", "-g", str(2 * FPS), "-keyint_min", str(2 * FPS),
               "-c:a", "aac", "-b:a", "160k", "-ar", str(SR)]
        cmd += (["-movflags", "+faststart", target] if record else ["-f", "flv", target])
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        self.vq, self.aq = queue.Queue(maxsize=4), queue.Queue(maxsize=900)
        threading.Thread(target=self._video, daemon=True).start()
        threading.Thread(target=self._audio, daemon=True).start()

    def _video(self):
        try:
            while True:
                data = self.vq.get()
                if data is None:
                    break
                self.proc.stdin.write(data)
            self.proc.stdin.close()
        except (BrokenPipeError, OSError, ValueError):
            self.dead = True

    def _audio(self):
        # Unbuffered: each frame's sound must reach ffmpeg at once. A buffered pipe holds it back until 64 KB pile
        # up (macOS), while ffmpeg 7+ stops taking pictures until the sound arrives, and the game freezes.
        try:
            with open(self.fifo, "wb", buffering=0) as f:
                while True:
                    data = self.aq.get()
                    if data is None:
                        break
                    view = memoryview(data)
                    while view:
                        view = view[f.write(view):]
        except (BrokenPipeError, OSError):
            self.dead = True

    def push(self, video, audio):
        # Sound first, into a long queue: ffmpeg must never wait for a frame's sound while we wait for it to take
        # the frame's picture, or both sides stall.
        for q, data in ((self.aq, audio), (self.vq, video)):
            while not self.dead:
                try:
                    q.put(data, timeout=0.5)
                    break
                except queue.Full:
                    if self.proc.poll() is not None:
                        self.dead = True
        if self.proc.poll() is not None:
            self.dead = True

    def close(self, wait=True):
        for q in (self.vq, self.aq):
            try:
                q.put(None, timeout=2)
            except queue.Full:
                pass
        if wait:
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        else:
            self.proc.kill()
        shutil.rmtree(self.tmp, ignore_errors=True)


# ---------------------------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Marble Drop LIVE")
    ap.add_argument("--key", help="YouTube stream key (asked for if missing)")
    ap.add_argument("--record", help="write a test video to this file instead of streaming")
    ap.add_argument("--seconds", type=float, default=60, help="length of the test video")
    ap.add_argument("--fake-chat", action="store_true", help="pretend viewers drop marbles")
    ap.add_argument("--fast", action="store_true", help="test video: render as fast as possible")
    ap.add_argument("--stills", help="test video: also save these seconds as PNGs, e.g. 10,30")
    args = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg isn't installed.")

    if args.record:
        target, seconds = args.record, args.seconds
    else:
        key = args.key or os.environ.get("MARBLE_DROP_KEY") or input("Stream key: ").strip()
        key = re.sub(r"\s", "", key)
        if not key:
            sys.exit("No stream key.")
        target, seconds = f"{RTMP_URL}/{key}", HOURS * 3600
        if shutil.which("caffeinate"):
            subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])

    audio = Audio(os.path.join(HERE, MUSIC) if MUSIC else None)
    game = Game(audio)
    chat = YouTubeChat(key) if not args.record else None
    fake = FakeChat() if args.fake_chat else None
    console = Console()
    stills = {int(round(float(s) * FPS)) for s in args.stills.split(",")} if args.stills else set()

    frame = np.zeros((H, W, 4), np.uint8)
    surface = skia.Surface(frame)
    canvas = surface.getCanvas()
    background = None
    video = pick_video_encoder()
    log(f"Video encoder: {video[1]}.")
    out = Output(target, bool(args.record), video)
    total = int(seconds * FPS)
    if args.record:
        log(f"Recording {seconds:g} s to {target}.")
    else:
        log(f"Streaming for {seconds / 3600:g} hours. Keep this window open; Ctrl+C stops the game.")
        log("Type red 5, x10 blue or rain here and press Enter to drop marbles yourself.")
    start = time.time()
    next_frame = start
    slow_frames, last_report, last_save = 0, start, start
    try:
        for n in range(total):
            for ev in (chat.poll() if chat and chat.ok else []) + (fake.events(game.t) if fake else []) + console.poll():
                said = game.request(ev)
                if said:
                    log(said)
            game.update()
            if game.panels_dirty or background is None:
                if background is None or n % 15 == 0:         # redraw the panels at most twice a second
                    canvas.clear(skia.ColorBLACK)
                    game.draw_static(canvas)
                    background = frame.copy()
                    game.panels_dirty = False
            np.copyto(frame, background)
            game.draw(canvas)
            if n in stills:
                skia.Image.fromarray(frame, colorType=skia.kRGBA_8888_ColorType).save(
                    os.path.splitext(target)[0] + f"_{n / FPS:05.1f}s.png", skia.kPNG)
            out.push(frame.tobytes(), audio.frame())
            if out.dead:
                if args.record:
                    sys.exit("ffmpeg stopped while recording.")
                log("Connection to YouTube dropped; reconnecting in 5 s.")
                out.close(wait=False)
                time.sleep(5)
                out = Output(target, False, video)
                next_frame = time.time()
            now = time.time()
            if not args.fast:
                next_frame += 1 / FPS
                if next_frame > now:
                    time.sleep(next_frame - now)
                elif now - next_frame > 1.0:
                    slow_frames += 1
                    next_frame = now
            if now - last_save > 60:
                game.scores.save()
                last_save = now
            if now - last_report > 600 and not args.record:
                last_report = now
                log(f"{len(game.marbles)} marbles on the board, {game.scores.d.get('drops', 0)} viewer drops today"
                    + (f", fell behind real time {slow_frames} times" if slow_frames else "")
                    + (chat.report() if chat else ""))
    except KeyboardInterrupt:
        log("Stopping.")
    finally:
        game.scores.save()
        out.close()
        audio.close()
    elapsed = time.time() - start
    log(f"Done: {n + 1} frames in {elapsed:.1f} s ({(n + 1) / elapsed:.1f} fps).")


if __name__ == "__main__":
    main()
