#!/usr/bin/env python3
"""Marble Drop HQ: the Marble Drop live game on a path-traced maple peg board.

Viewers type in chat to drop a glossy marble from one of 9 spots; it bounces down 13 rows of brass pegs (each peg
flashes the marble's colour and rings a bell, pitched by row) into one of 9 bins worth 100, 30, 10, 5, 50, 5, 10, 30
and 100 points, then drains through the slot in the bin floor, so the board never clogs. Likes drop LIKE marbles, a
Super Chat drops 10, and a MARBLE RAIN falls every 10 minutes.

The board, marbles and shadows come from the raytrace kit (trace.py + bake.py, run once; the result is the assets
folder). Live, this file only runs the physics and paints the baked pieces, 30 times a second. Chat, likes, scores,
streaming and the Terminal commands are marble_drop.py's.

Needs, in the same folder: marble_drop.py, chat_host.py, assets/, fonts/Montserrat[wght].ttf, mix.m4a (music),
and for chat: client_secret*.json.

Run:   python3 marble_drop_hq.py                                   asks for the stream key, streams for 11 hours
       python3 marble_drop_hq.py --record demo.mp4 --seconds 60 --fake-chat     a test video with pretend viewers
While it runs, type in this Terminal window: red 5 (a MOD marble), x10 blue (ten), rain (a MARBLE RAIN now).
"""
import json
import math
import os
import random
import sys

import numpy as np
import pymunk
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import marble_drop as md  # noqa: E402
import board as B  # noqa: E402

# ---------------------------------------------------------------------------------------------- settings
# Each can be overridden with an environment variable named MARBLE_DROP_<NAME>, like the engine's settings.
G = 210.0                    # gravity, marble radii per second squared
DRAG = 6.0                   # per second: marbles roll down a tilted board, so they never fly (top speed G / DRAG)
E_MARBLE, E_PEG, E_WALL = 0.5, 0.2, 0.45        # bounciness (pymunk multiplies the two in a contact)
FRICTION = 0.05
SUBSTEPS = 8                 # physics steps per video frame
SPAWN_EVERY_S = 0.16         # at most one new marble this often
PEG_SIDE_KEEP = 0.3          # share of a marble's sideways speed it keeps when it hits a peg...
PEG_ROUND = 0.8              # pegs' radius in the physics (0 = the diamonds' exact shape)
PEG_KICK = 5.5               # ...plus a push of this many radii per second to a random side: a fair coin per peg,
                             # so marbles spread like a real Galton board's (bell-shaped bins) instead of running
                             # along the lattice's diagonals
BUMP_KICK = 16.0             # the rail bumps throw marbles back in this hard (radii per second), so the rails
                             # aren't a fast lane to the 100s
PEG_JITTER = 0.0             # plus a random sideways nudge of up to this many radii per second
STUCK_S = 0.8                # a marble that hardly moves for this long gets a kick (longer after each kick)
PEG_GAIN, LAND_GAIN, CLICK_GAIN = 0.20, 0.42, 0.10
VIDEO_BITRATE = "7000k"      # sharper than the first Marble Drop (4500k); YouTube's 1080p30 range goes to 10 Mbps
TITLE = "MARBLE DROP"
CALL_TO_ACTION = "TYPE IN CHAT TO DROP YOUR MARBLE!"

for _name in ("G", "DRAG", "PEG_ROUND", "PEG_SIDE_KEEP", "PEG_KICK", "BUMP_KICK", "PEG_JITTER", "E_MARBLE", "E_PEG", "E_WALL", "FRICTION", "SUBSTEPS", "SPAWN_EVERY_S", "PEG_GAIN", "LAND_GAIN", "CLICK_GAIN", "VIDEO_BITRATE",
              "TITLE", "CALL_TO_ACTION"):
    _env = os.environ.get("MARBLE_DROP_" + _name)
    if _env is not None:
        globals()[_name] = _env if isinstance(globals()[_name], str) else type(globals()[_name])(float(_env))
md.VIDEO_BITRATE = VIDEO_BITRATE

ASSETS = os.environ.get("MARBLE_DROP_ASSETS") or next(                 # next to this file (the zip for the Mac),
    (p for p in (os.path.join(HERE, "assets"), os.path.join(HERE, "build", "assets"))   # or bake.py's output
     if os.path.isdir(p)), os.path.join(HERE, "assets"))
U = 10.0                     # physics units per marble radius
VALUE_COLORS = {100: (255, 206, 64), 50: (255, 112, 196), 30: (178, 128, 255), 10: (96, 160, 255), 5: (64, 226, 196)}
GOLD = (255, 206, 64)
INK = (10, 14, 34)
BALL, PEG, WALL, BUMP = 1, 2, 3, 4
SOLID = pymunk.ShapeFilter(categories=0b10)                  # marbles hit everything...
GHOST = pymunk.ShapeFilter(categories=0b10, mask=0b01)       # ...except a kicked-loose one, which skips marbles
SCALE = list(range(14))      # peg bells: sounds peg0 (low) .. peg13 (high); top rows ring high


def load(path):
    img = skia.Image.open(path)
    if img is None:
        sys.exit(f"Missing {path}: keep the assets folder next to this script.")
    return img


# ---------------------------------------------------------------------------------------------- text

_TF = {}


def typeface(weight):
    """Montserrat (in fonts/) at a weight, else the engine's system font."""
    if weight not in _TF:
        path = next((p for p in (os.path.join(HERE, "fonts", "Montserrat[wght].ttf"),
                                 os.path.join(HERE, "..", "marble-raytrace-kit", "fonts", "Montserrat[wght].ttf"))
                     if os.path.exists(p)), "")
        tf = skia.Typeface.MakeFromFile(path) if path else None
        if tf is not None:
            try:
                coords = skia.FontArguments.VariationPosition.Coordinates(
                    [skia.FontArguments.VariationPosition.Coordinate(0x77676874, float(weight))])   # 'wght'
                args = skia.FontArguments()
                args.setVariationDesignPosition(skia.FontArguments.VariationPosition(coords))
                tf = tf.makeClone(args) or tf
            except Exception:
                pass
        _TF[weight] = tf or md.TF_BOLD
    return _TF[weight]


_FONTS = {}


def font(size, weight=800):
    key = (size, weight)
    if key not in _FONTS:
        f = skia.Font(typeface(weight), size)
        f.setEdging(skia.Font.Edging.kSubpixelAntiAlias)
        f.setSubpixel(True)
        _FONTS[key] = f
    return _FONTS[key]


def txt(canvas, s, x, y, size, color, weight=800, align="center", alpha=255, outline=0.0, outline_color=INK,
        glow=0.0, shadow=0.0):
    f = font(size, weight)
    w = f.measureText(s)
    x0 = x - w / 2 if align == "center" else x - w if align == "right" else x
    if shadow:
        canvas.drawString(s, x0, y + shadow, f, skia.Paint(
            AntiAlias=True, Color=md.rgb((0, 0, 0), alpha * 0.55),
            MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(1.0, shadow * 0.8))))
    if glow:
        canvas.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color=md.rgb(color, alpha * 0.75),
                                                   MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, glow)))
    if outline:
        canvas.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color=md.rgb(outline_color, alpha * 0.9),
                                                   Style=skia.Paint.kStroke_Style, StrokeWidth=outline,
                                                   StrokeJoin=skia.Paint.kRound_Join))
    canvas.drawString(s, x0, y, f, skia.Paint(AntiAlias=True, Color=md.rgb(color, alpha)))
    return w


def fit(s, size, weight, width):
    """The largest size up to `size` at which s fits in width."""
    while size > 9 and font(size, weight).measureText(s) > width:
        size -= 1
    return size


def poly(points):
    p = skia.Path()
    p.moveTo(*points[0])
    for q in points[1:]:
        p.lineTo(*q)
    p.close()
    return p


# ---------------------------------------------------------------------------------------------- sound

class AudioHQ(md.Audio):
    """The engine's mixer and music, playing the baked bells and knocks (assets/sounds.npz) by name."""

    def __init__(self, music_path):
        super().__init__(music_path)
        with np.load(os.path.join(ASSETS, "sounds.npz")) as z:
            self.named = {k: z[k].astype(np.float32) / 16384.0 for k in z.files}

    def play_s(self, name, gain, x=md.CX, delay_frames=0):
        if len(self.voices) > 64:
            self.voices.pop(0)
        pan = max(-1.0, min(1.0, (x - md.CX) / 330))
        angle = (pan + 1) * math.pi / 4
        self.voices.append([self.named[name], 0, gain * math.cos(angle) * 1.25, gain * math.sin(angle) * 1.25,
                            int(delay_frames * md.SPF)])


# ---------------------------------------------------------------------------------------------- game

class Marble:
    __slots__ = ("id", "body", "shape", "color", "name", "uid", "kind", "born", "landed", "bucket", "still",
                 "kicks", "ghost_until", "spot", "sx", "sy")


class GameHQ(md.Game):
    def __init__(self, audio):
        self.audio = audio
        self.t = 0.0
        self.frame_no = 0
        self.marbles = {}
        self.next_id = 1
        self.pending = []                  # (name, uid, color, column, kind)
        self.last_spawn = -1.0
        self.last_human = -1e9
        self.last_house = 0.0
        self.next_rain = md.RAIN_EVERY_MIN * 60 if md.RAIN_EVERY_MIN > 0 else float("inf")
        self.users = {}
        self.peg_flash = {}                # peg -> (colour, time, strength)
        self.peg_rang = {}                 # peg -> last bell time
        self.bin_flash = [(0.0, -9.0)] * B.BINS
        self.spot_flash = [-9.0] * B.BINS
        self.popups = []                   # [text, x, y, colour, time]
        self.particles = []                # [x, y, vx, vy, colour, time, size]
        self.banners = []                  # [text, colour, time, seconds, size]
        self.feed = []
        self.hits, self.clicks, self.bumps = [], [], []
        self.scores = md.Scores()
        self.panels_dirty = True
        self.color_cycle = 0
        with open(os.path.join(ASSETS, "board.json")) as f:
            self.geo = json.load(f)
        self.Hm = np.array(self.geo["homography"])
        self.plate = load(os.path.join(ASSETS, "plate.png"))
        self.front = load(os.path.join(ASSETS, "front.png"))
        self.shadow = load(os.path.join(ASSETS, "shadow.png"))
        self.sprites = {c: load(os.path.join(ASSETS, "marbles", c + ".png")) for c in md.COLORS}
        self.half = self.geo["sprite_half"]
        self.sc = self.geo["sprite_center"]
        self.shoff = self.geo["shadow_offset"]
        self.peg_paths = [poly(p["quad"]) for p in self.geo["pegs"]]
        self.bin_paths = [poly(b["quad"]) for b in self.geo["bins"]]
        self.bump_paths = [poly(b["quad"]) for b in self.geo["bumps"]]
        self.bump_flash = {}
        self.lin = skia.SamplingOptions(skia.FilterMode.kLinear)
        self.mult = skia.Paint(BlendMode=skia.BlendMode.kMultiply)
        self.space = pymunk.Space()
        self.space.gravity = (0, -G * U)
        self.space.damping = math.exp(-DRAG)
        self.space.iterations = 12
        self._build()

    def to_screen(self, x, y):
        p = self.Hm @ np.array([x / U, y / U, 1.0])
        return p[0] / p[2], p[1] / p[2]

    def _build(self):
        st = self.space.static_body
        h = B.PEG_HALF * math.sqrt(2) * U
        for i, (x, y, _) in enumerate(B.PEGS):
            if PEG_ROUND:                                           # round in the physics: bounces scatter like a
                s = pymunk.Circle(st, PEG_ROUND * U, (x * U, y * U))   # real peg board's, instead of running down
            else:                                                   # the diamonds' 45-degree faces in a diagonal
                s = pymunk.Poly(st, [(x * U + h, y * U), (x * U, y * U + h), (x * U - h, y * U), (x * U, y * U - h)],
                                radius=0.2)
            s.elasticity, s.friction, s.collision_type = E_PEG, FRICTION, PEG
            s.peg = i
            self.space.add(s)
        hb = B.BUMP_HALF * U
        for i, (x, y, _) in enumerate(B.BUMPS):
            s = pymunk.Poly(st, [(x * U + hb, y * U), (x * U, y * U + hb), (x * U - hb, y * U), (x * U, y * U - hb)],
                            radius=0.2)
            s.elasticity, s.friction, s.collision_type = E_WALL, FRICTION, BUMP
            s.bump = i
            self.space.add(s)
        segs = []
        r = 0.5
        for sx in (-1, 1):
            segs.append(((sx * (B.HALF * U + r), B.PLINTH_TOP * U), (sx * (B.HALF * U + r), B.HEADER_Y0 * U), r))
        segs.append(((-B.HALF * U, B.HEADER_Y0 * U + r), (B.HALF * U, B.HEADER_Y0 * U + r), r))
        for x in B.WALL_X[1:-1]:
            segs.append(((x * U, B.PLINTH_TOP * U), (x * U, B.BIN_TOP * U - B.WALL_T / 2 * U), B.WALL_T / 2 * U))
        for (x0, y0, x1, y1) in B.FLOORS:
            segs.append(((x0 * U, y0 * U - r), (x1 * U, y1 * U - r), r))
        for a, b, rad in segs:
            s = pymunk.Segment(st, a, b, rad)
            s.elasticity, s.friction, s.collision_type = E_WALL, FRICTION, WALL
            self.space.add(s)

        def on_peg(arbiter, space, data):
            if arbiter.is_first_contact:
                ball, peg = arbiter.shapes if arbiter.shapes[0].collision_type == BALL else arbiter.shapes[::-1]
                self.hits.append((peg.peg, ball.marble, arbiter.total_impulse.length))

        def on_ball(arbiter, space, data):
            if arbiter.is_first_contact:
                self.clicks.append((arbiter.shapes[0].marble, arbiter.total_impulse.length))

        def on_bump(arbiter, space, data):
            if arbiter.is_first_contact:
                ball, bump = arbiter.shapes if arbiter.shapes[0].collision_type == BALL else arbiter.shapes[::-1]
                self.bumps.append((ball.marble, arbiter.total_impulse.length))
                self.bump_flash[bump.bump] = self.t

        for kind, fn in ((PEG, on_peg), (BALL, on_ball), (BUMP, on_bump)):
            if hasattr(self.space, "on_collision"):
                self.space.on_collision(BALL, kind, post_solve=fn)
            else:                                                       # pymunk 6
                self.space.add_collision_handler(BALL, kind).post_solve = fn

    def request(self, ev):
        """The engine's chat rules, plus a line in the Terminal for every chat drop, so you can see chat arrive."""
        said = super().request(ev)
        if ev[0] == "drop":
            return f"Chat: {md.clean_name(ev[2])}: {(ev[3] or '').strip()[:40]}"
        if ev[0] == "mega":
            return f"Chat: {md.clean_name(ev[2])} sent a {ev[3]}: MEGA DROP"
        return said

    # ------------------------------------------------------------------ spawning
    def _spawn_x(self, column):
        if column:                                                  # spots 1 and 9 sit a little in from the rails,
            x = B.BIN_X[column - 1]                                 # so their marbles meet the pegs too
            return x - math.copysign(min(0.7, max(0.0, abs(x) - B.BIN_X[-2])), x) + random.uniform(-0.35, 0.35)
        return random.choice(B.BIN_X[1:-1]) + random.uniform(-0.35, 0.35)

    def _clear(self, x):
        y = B.DROP_Y * U
        for m in self.marbles.values():
            p = m.body.position
            if abs(p.y - y) < 2.15 * U and abs(p.x - x * U) < 2.15 * U:
                return False
        return True

    def _spawn(self, name, uid, color, column, kind):
        x = self._spawn_x(column)
        if not self._clear(x):
            if column:
                return False                                        # wait for that spot to clear
            x = next((c + random.uniform(-0.3, 0.3) for c in random.sample(B.BIN_X[1:-1], 7) if self._clear(c)), None)
            if x is None:
                return False
        m = Marble()
        m.id, m.name, m.uid, m.kind, m.color = self.next_id, name, uid, kind, color
        self.next_id += 1
        m.born, m.landed, m.bucket, m.still, m.kicks, m.ghost_until = self.t, None, None, 0.0, 0, 0.0
        m.spot = min(range(B.BINS), key=lambda k: abs(B.BIN_X[k] - x))
        body = pymunk.Body(1, pymunk.moment_for_circle(1, 0, U))
        body.position = (x * U, B.DROP_Y * U)
        body.velocity = (random.uniform(-4, 4), -random.uniform(5, 15))
        shape = pymunk.Circle(body, U)
        shape.elasticity, shape.friction, shape.collision_type = E_MARBLE, FRICTION, BALL
        shape.marble = m.id
        shape.filter = SOLID
        m.body, m.shape = body, shape
        m.sx, m.sy = self.to_screen(*body.position)
        self.space.add(body, shape)
        self.marbles[m.id] = m
        self.spot_flash[m.spot] = self.t
        self.audio.play_s("drop", 0.25 if kind == "player" else 0.12, m.sx)
        return True

    # ------------------------------------------------------------------ simulation
    def update(self):
        dt = 1 / md.FPS
        self.t += dt
        self.frame_no += 1
        t = self.t
        if t >= self.next_rain:
            self.next_rain = t + md.RAIN_EVERY_MIN * 60
            self.banner("MARBLE RAIN!", (90, 220, 255), 3.0, 54)
            for i in range(md.RAIN_MARBLES):
                self.pending.append((None, "house", list(md.COLORS)[i % len(md.COLORS)],
                                     random.randint(1, B.BINS), "house"))
        if t - self.last_human > md.IDLE_S and t - self.last_house > md.HOUSE_EVERY_S and not self.pending:
            self.last_house = t
            self.color_cycle += 1
            self.pending.append((None, "house", list(md.COLORS)[self.color_cycle % len(md.COLORS)], None, "house"))
        if self.pending and t - self.last_spawn > SPAWN_EVERY_S and len(self.marbles) < md.MAX_MARBLES:
            for i, p in enumerate(self.pending[:6]):                # the first one whose spot is free
                if self._spawn(*p):
                    self.pending.pop(i)
                    self.last_spawn = t
                    break

        self.hits, self.clicks, self.bumps = [], [], []
        for _ in range(SUBSTEPS):
            self.space.step(dt / SUBSTEPS)

        for peg, mid, impulse in self.hits:                    # a peg knocks the sideways speed out of a marble,
            m = self.marbles.get(mid)                             # so each row sends it one step left or right
            if m is not None:
                vel = m.body.velocity
                kick = random.choice((-1, 1)) * PEG_KICK + random.uniform(-PEG_JITTER, PEG_JITTER)
                m.body.velocity = (vel.x * PEG_SIDE_KEEP + kick * U, vel.y)
        rang = 0
        for peg, mid, impulse in self.hits:
            m = self.marbles.get(mid)
            if m is None:
                continue
            strength = min(1.0, impulse / 220.0)
            self.peg_flash[peg] = (md.COLORS[m.color], t, max(0.45, strength))
            if rang < 5 and impulse > 40 and t - self.peg_rang.get(peg, -1) > 0.07:
                row = B.PEGS[peg][2]
                note = SCALE[max(0, min(len(SCALE) - 1, B.ROWS - row))]
                self.audio.play_s(f"peg{note}", PEG_GAIN * (0.35 + 0.65 * strength) * (1.0 if m.kind != "house"
                                                                                          else 0.7),
                                  m.sx)
                self.peg_rang[peg] = t
                rang += 1
        for mid, impulse in self.clicks[:2]:
            m = self.marbles.get(mid)
            if m is not None and impulse > 60:
                self.audio.play_s(f"click{random.randrange(4)}", CLICK_GAIN * min(1.0, impulse / 300), m.sx)
        for i, (mid, impulse) in enumerate(self.bumps):
            m = self.marbles.get(mid)
            if m is None:
                continue
            vel = m.body.velocity                                   # rail bumps push marbles back in
            inward = -1 if m.body.position.x > 0 else 1
            m.body.velocity = (vel.x * PEG_SIDE_KEEP + inward * BUMP_KICK * U, vel.y)
            if i < 2 and impulse > 60:
                self.audio.play_s(f"bump{random.randrange(4)}", 0.18 * min(1.0, impulse / 300), m.sx)

        for m in list(self.marbles.values()):
            p, v = m.body.position, m.body.velocity
            m.sx, m.sy = self.to_screen(p.x, p.y)
            y = p.y / U
            if m.ghost_until and self.t > m.ghost_until:
                m.shape.filter, m.ghost_until = SOLID, 0.0
            if m.landed is None and y < B.BIN_TOP - 1.2:
                self._land(m)
            if y < B.PLINTH_TOP - 1.8 or t - m.born > 45 or abs(p.x / U) > B.HALF + 3:
                self._remove(m)
                continue
            self._unjam(m, v, dt)

        for k in [k for k, (_, t0, _) in self.peg_flash.items() if t - t0 > 0.45]:
            del self.peg_flash[k]
        for k in [k for k, t0 in self.bump_flash.items() if t - t0 > 0.5]:
            del self.bump_flash[k]
        self.popups = [p for p in self.popups if t - p[4] < 1.6]
        self.particles = [q for q in self.particles if t - q[5] < 1.6]
        for q in self.particles:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            q[3] += 900 * dt
        self.banners = [b for b in self.banners if t - b[2] < b[3]]

    def _unjam(self, m, v, dt):
        """Marbles can balance on a peg tip or wedge against each other in a gap. One that has hardly moved for
        STUCK_S gets a kick; after 3 kicks it passes through other marbles for a moment; after 12 s it pops."""
        if self.t - m.born < 0.6 or m.landed is not None and m.body.position.y / U < B.PLINTH_TOP:
            return
        if v.length < 1.2 * U:
            m.still += dt
        else:
            m.still = max(0.0, m.still - 2 * dt)
            return
        if m.still > STUCK_S * (1 + m.kicks):
            m.kicks += 1
            side = random.choice((-1, 1))
            m.body.velocity = (v.x + side * random.uniform(5, 8) * U, v.y + random.uniform(2.5, 4.5) * U)
            if m.kicks >= 3:
                m.shape.filter = GHOST
                m.ghost_until = self.t + 0.6
        if m.still > 12.0:
            for _ in range(12):
                ang = random.uniform(0, 2 * math.pi)
                self.particles.append([m.sx, m.sy, math.cos(ang) * 160, math.sin(ang) * 160 - 120,
                                       md.COLORS[m.color], self.t, 3.0])
            self._remove(m)

    def _land(self, m):
        m.landed = self.t
        x = m.body.position.x / U
        b = min(B.BINS - 1, max(0, int((x + B.HALF) // B.DX)))
        m.bucket = b
        points = B.VALUES[b]
        geo = self.geo["bins"][b]
        bx, by = geo["top"]
        self.bin_flash[b] = (md.COLORS[m.color], self.t)
        col = VALUE_COLORS[points]
        jackpot = points == max(B.VALUES)
        if m.kind == "player":
            if m.uid != md.HOST_UID:
                self.scores.add(m.uid, m.name, points)
                self.scores.count("drops")
            self.feed = ([(m.name, points, m.color)] + self.feed)[:6]
            self.panels_dirty = True
            self.popups.append([f"+{points} {m.name}", bx, by, col, self.t])
        elif jackpot or m.kind == "like":                            # the house's marbles only call out a 100
            self.popups.append([f"+{points}", bx, by, col, self.t])
        gain = LAND_GAIN * (1.0 if m.kind == "player" else 0.6)
        self.audio.play_s(f"clunk{random.randrange(4)}", gain, bx)
        spark = {100: 96, 50: 91, 30: 88, 10: 84, 5: 84}[points]
        self.audio.play_s(f"spark{spark}", gain * 0.35, bx, delay_frames=1)
        if jackpot:
            for i, n in enumerate((60, 64, 67, 72)):
                self.audio.play_s(f"inner{n}", 0.30, bx, delay_frames=2 + 3 * i)
            for i, n in enumerate((84, 88, 91, 96)):
                self.audio.play_s(f"spark{n}", 0.16, bx, delay_frames=14 + 2 * i)
            for _ in range(60):
                ang = random.uniform(math.pi * 1.15, math.pi * 1.85)
                speed = random.uniform(300, 760)
                self.particles.append([bx, by, math.cos(ang) * speed, math.sin(ang) * speed,
                                       random.choice(list(md.COLORS.values())), self.t, random.uniform(3, 6)])
            if m.kind == "player":
                self.banner(f"JACKPOT! {m.name.upper()} +{points}", GOLD, 3.2, 42)
        elif points == 50 and m.kind == "player":
            for _ in range(22):
                ang = random.uniform(math.pi * 1.2, math.pi * 1.8)
                speed = random.uniform(200, 480)
                self.particles.append([bx, by, math.cos(ang) * speed, math.sin(ang) * speed,
                                       VALUE_COLORS[50], self.t, random.uniform(2.5, 4.5)])

    # ------------------------------------------------------------------ static layer (plate, sign, panels)
    def draw_static(self, canvas):
        canvas.drawImage(self.plate, 0, 0)
        g = self.geo
        (x0, y0), (x1, _), (_, y1), _ = g["sign"]
        cx = (x0 + x1) / 2
        hgt = y1 - y0
        size = fit(TITLE, int(hgt * 0.56), 900, (x1 - x0) * 0.86)
        tx = y0 + hgt * 0.56
        shader = skia.GradientShader.MakeLinear([skia.Point(0, tx - size * 0.8), skia.Point(0, tx)],
                                                [md.rgb((255, 238, 160)), md.rgb((255, 178, 40))])
        f = font(size, 900)
        w = f.measureText(TITLE)
        canvas.drawString(TITLE, cx - w / 2, tx, f, skia.Paint(
            AntiAlias=True, Color=md.rgb((255, 170, 30), 150), MaskFilter=skia.MaskFilter.MakeBlur(
                skia.kNormal_BlurStyle, 9)))
        canvas.drawString(TITLE, cx - w / 2, tx, f, skia.Paint(AntiAlias=True, Shader=shader))
        cta = fit(CALL_TO_ACTION, int(hgt * 0.2), 800, (x1 - x0) * 0.9)
        txt(canvas, CALL_TO_ACTION, cx, y0 + hgt * 0.86, cta, (236, 244, 255), 800)
        for k, d in enumerate(g["drops"]):                         # the 9 drop spots: navy badges, like the sign
            nx, ny = d["num"]
            canvas.drawCircle(nx, ny + 1.5, 13.5, skia.Paint(AntiAlias=True, Color=md.rgb((0, 0, 0), 70),
                                                             MaskFilter=skia.MaskFilter.MakeBlur(
                                                                 skia.kNormal_BlurStyle, 2.5)))
            canvas.drawCircle(nx, ny, 13, skia.Paint(AntiAlias=True, Color=md.rgb((24, 30, 64))))
            canvas.drawCircle(nx, ny, 13, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=1.5,
                                                     Color=md.rgb((255, 206, 64), 150)))
            txt(canvas, str(k + 1), nx, ny + 6.5, 17, (255, 255, 255), 800)
            ax, ay = d["arrow"]
            canvas.drawPath(poly([(ax - 5, ay - 2), (ax + 5, ay - 2), (ax, ay + 4)]),
                            skia.Paint(AntiAlias=True, Color=md.rgb((24, 30, 64), 200)))
        for b in g["bins"]:
            vx, vy = b["value_at"]
            txt(canvas, str(b["value"]), vx, vy + 9, 25, VALUE_COLORS[b["value"]], 900, shadow=2.0)
        self.draw_panels(canvas)

    def draw_panels(self, canvas):
        def panel(x, y, w, h, accent):
            r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), 26, 26)
            canvas.drawRRect(r, skia.Paint(AntiAlias=True, Color=md.rgb((0, 0, 0), 90),
                                           MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)))
            canvas.drawRRect(r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
                [skia.Point(0, y), skia.Point(0, y + h)], [md.rgb((16, 22, 52), 228), md.rgb((10, 14, 36), 236)])))
            canvas.drawRRect(r, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2,
                                           Color=md.rgb((255, 255, 255), 38)))
            canvas.drawRect(skia.Rect.MakeXYWH(x + 40, y + 2, w - 80, 3), skia.Paint(
                AntiAlias=True, Color=md.rgb(accent, 200),
                MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 2)))

        lx, ly, lw, lh = 62, 118, 540, 846
        panel(lx, ly, lw, lh, GOLD)
        txt(canvas, "TOP DROPPERS TODAY", lx + lw / 2, ly + 66, 32, GOLD, 900, glow=6)
        top = self.scores.top(10)
        if not top:
            txt(canvas, "Nobody yet. Be the first!", lx + lw / 2, ly + 160, 26, (225, 232, 255), 700)
        medal = [(255, 206, 64), (210, 220, 236), (226, 150, 90)]
        for i, p in enumerate(top):
            y = ly + 128 + i * 62
            if i < 3:
                canvas.drawCircle(lx + 54, y, 19, skia.Paint(AntiAlias=True, Color=md.rgb(medal[i])))
                txt(canvas, str(i + 1), lx + 54, y + 8, 22, INK, 900)
            else:
                txt(canvas, str(i + 1), lx + 54, y + 8, 22, (170, 184, 230), 800)
            name = p["name"]
            size = fit(name, 27, 700, 300)
            txt(canvas, name, lx + 90, y + 9, size, (240, 244, 255), 700, align="left")
            txt(canvas, f"{p['points']:,}", lx + lw - 34, y + 9, 27, GOLD, 900, align="right")
        d = self.scores.d
        foot = f"{d.get('drops', 0):,} marbles dropped today   ·   {d.get('likes', 0):,} likes"
        txt(canvas, foot, lx + lw / 2, ly + lh - 32, fit(foot, 22, 700, lw - 50), (160, 176, 226), 700)

        rx, ry, rw, rh = 1318, 118, 540, 846
        panel(rx, ry, rw, rh, (90, 220, 255))
        txt(canvas, "HOW TO PLAY", rx + rw / 2, ry + 66, 34, (110, 226, 255), 900, glow=6)
        lines = [("Type anything in chat", (240, 244, 255)), ("to drop your marble!", (240, 244, 255)),
                 ("Add a color: red, blue, pink...", (200, 214, 255)), ("Add a number 1-9 to pick a spot", (200, 214, 255)),
                 ("Every like drops a LIKE marble", (255, 140, 206)), ("Super Chat = MEGA DROP", GOLD)]
        for i, (s, c) in enumerate(lines):
            txt(canvas, s, rx + rw / 2, ry + 128 + i * 44 + (12 if i >= 2 else 0), fit(s, 27, 750, rw - 60), c, 750)
        txt(canvas, "LAST DROPS", rx + rw / 2, ry + 482, 32, (110, 226, 255), 900, glow=6)
        if not self.feed:
            txt(canvas, "Waiting for your marble...", rx + rw / 2, ry + 560, 25, (200, 214, 255), 700)
        for i, (name, points, color) in enumerate(self.feed):
            y = ry + 548 + i * 48
            spr = self.sprites[color]
            s = 30
            canvas.drawImageRect(spr, skia.Rect.MakeXYWH(rx + 50 - s / 2, y - s / 2 - 8, s, s), self.lin)
            txt(canvas, name, rx + 80, y + 1, fit(name, 25, 700, 300), (240, 244, 255), 700, align="left")
            txt(canvas, f"+{points}", rx + rw - 40, y + 1, 26, VALUE_COLORS[points], 900, align="right")

    # ------------------------------------------------------------------ every frame
    def draw(self, canvas):
        t = self.t
        add = skia.BlendMode.kPlus
        for k, (col, t0) in enumerate(self.bin_flash):                 # bins light up in the marble's colour
            a = 1.0 - (t - t0) / 0.9
            if a > 0:
                canvas.drawPath(self.bin_paths[k], skia.Paint(AntiAlias=True, Color=md.rgb(col, 120 * a),
                                                              BlendMode=add))
        for k, t0 in enumerate(self.spot_flash):                       # the drop spot a marble came from
            a = 1.0 - (t - t0) / 0.6
            if a > 0:
                nx, ny = self.geo["drops"][k]["num"]
                canvas.drawCircle(nx, ny, 16 + 6 * (1 - a), skia.Paint(
                    AntiAlias=True, Color=md.rgb((255, 214, 110), 230 * a), Style=skia.Paint.kStroke_Style,
                    StrokeWidth=3, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 1.5)))
        ms = list(self.marbles.values())
        ox, oy = self.shoff
        for m in ms:
            canvas.drawImage(self.shadow, m.sx + ox, m.sy + oy, self.lin, self.mult)
        h, (cx, cy) = self.half, self.sc
        for m in ms:
            grow = min(1.0, (t - m.born) / 0.12)
            if grow < 1.0:
                s = 0.55 + 0.45 * grow
                canvas.drawImageRect(self.sprites[m.color], skia.Rect.MakeXYWH(
                    m.sx - cx * s, m.sy - cy * s, 2 * h * s, 2 * h * s), self.lin)
            else:
                canvas.drawImage(self.sprites[m.color], m.sx - cx, m.sy - cy, self.lin)
        for m in ms:                                                    # pegs, walls and the plinth in front
            r = skia.Rect.MakeLTRB(math.floor(m.sx - h - 2), math.floor(m.sy - h - 2), math.ceil(m.sx + h + 2),
                                   math.ceil(m.sy + h + 2))
            canvas.drawImageRect(self.front, r, r)
        for k, t0 in self.bump_flash.items():                        # rail bumps flash white-gold when they fire
            a = math.exp(-(t - t0) / 0.14)
            if a > 0.04:
                canvas.drawPath(self.bump_paths[k], skia.Paint(AntiAlias=True, Color=md.rgb((255, 226, 150), 200 * a),
                                                               BlendMode=add))
        for peg, (col, t0, s) in self.peg_flash.items():
            a = s * math.exp(-(t - t0) / 0.16)
            if a < 0.03:
                continue
            canvas.drawPath(self.peg_paths[peg], skia.Paint(AntiAlias=True, Color=md.rgb(col, 230 * a),
                                                            BlendMode=add))
            px, py = self.geo["pegs"][peg]["c"]
            canvas.drawCircle(px, py, 17, skia.Paint(AntiAlias=True, Color=md.rgb(col, 120 * a),
                                                     MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 9),
                                                     BlendMode=add))
        for m in ms:
            if m.name and m.kind != "house" and m.landed is None:
                a = min(1.0, (t - m.born) / 0.2)
                txt(canvas, m.name, m.sx, m.sy - 19, 15, (255, 255, 255), 800, alpha=235 * a, outline=3.5)
        for p in self.popups:
            s, x, y, col, t0 = p
            k = (t - t0) / 1.6
            a = 1.0 if k < 0.65 else max(0.0, 1 - (k - 0.65) / 0.35)
            size = fit(s, 24, 900, 520)
            w = font(size, 900).measureText(s)
            x = min(max(x, md.STRIP_X0 + 10 + w / 2), md.STRIP_X1 - 10 - w / 2)
            txt(canvas, s, x, y - 52 * k, size, col, 900, alpha=255 * a, outline=4)
        for q in self.particles:
            a = max(0.0, 1 - (t - q[5]) / 1.6)
            canvas.drawCircle(q[0], q[1], q[6], skia.Paint(AntiAlias=True, Color=md.rgb(q[4], 255 * a)))
        for i, (s, col, t0, secs, size) in enumerate(self.banners):
            k = (t - t0) / secs
            a = min(1.0, (t - t0) / 0.18, (1 - k) / 0.2)
            pop = 1.0 + 0.18 * max(0.0, 1 - (t - t0) / 0.18)
            size = fit(s, int(size * pop), 900, 560)
            y = 400 + i * 74
            f = font(size, 900)
            w = f.measureText(s)
            r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(md.CX - w / 2 - 26, y - size - 10, w + 52, size + 34), 22,
                                      22)
            canvas.drawRRect(r, skia.Paint(AntiAlias=True, Color=md.rgb((8, 12, 32), 205 * a)))
            canvas.drawRRect(r, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2.5,
                                           Color=md.rgb(col, 190 * a)))
            txt(canvas, s, md.CX, y + 6, size, col, 900, alpha=255 * a, glow=8)


if __name__ == "__main__":
    md.Audio = AudioHQ
    md.Game = GameHQ
    md.main()
