"""The Thump-Thump Road: one scene per narration line, cut on word positions (beats), every shot a Blender plate
(shots.PLATES) with the 2D people drawn over it from the same camera (hybrid.py), slow push-ins like the reference's.

Each scene is dict(set=..., draw=fn); fn(lib, t, x, st) returns hybrid's shot dict.
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look  # noqa: E402,F401
import cast as C  # noqa: E402
import fx2d as FX  # noqa: E402
import hybrid as H  # noqa: E402
import shots as SH  # noqa: E402
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import episode3d as E  # noqa: E402
import fx3d as F3  # noqa: E402

import stage  # noqa: E402

G, ENG, BOSS, TWO, RX = SH.G, SH.ENG, SH.BOSS, SH.TWO, SH.RIVAL_X

# the people's light, to sit them in the plates: the sun from where Blender's sun is (blend_sets.SUN: the morning sun
# in the east over his road and the town, the low afternoon sun in the west over the rival's road), and the office
stage.LIGHT['canyon'] = dict(stage.LIGHT['sunny'], sun_dir=(0.507, -0.604, 0.616), sun_col=(1.85, 1.62, 1.36),
                             amb_top=(0.38, 0.44, 0.62), amb_bot=(0.42, 0.3, 0.24), rim=0.3, rim_col=(1.0, 0.82, 0.6))
stage.LIGHT['canyon_pm'] = dict(stage.LIGHT['sunny'], sun_dir=(-0.70, -0.588, 0.407), sun_col=(1.95, 1.5, 1.05),
                                amb_top=(0.36, 0.4, 0.58), amb_bot=(0.46, 0.3, 0.22), rim=0.45, rim_col=(1.0, 0.75, 0.5))
LIGHT_OF = dict(road='canyon', canyon='canyon', town='canyon', rival='canyon_pm', office='office')
stage.LIGHT['office'] = dict(sun_dir=(-0.55, -0.25, 0.78), sun_col=(1.3, 1.08, 0.82), amb_top=(0.52, 0.44, 0.38),
                             amb_bot=(0.30, 0.22, 0.17), sky=None, fog_col=(0.30, 0.20, 0.14), fog_d=0.0,
                             ramp=(-0.45, 0.85), rim=0.25, rim_col=(1.0, 0.8, 0.55), head_lit_mul=1.15,
                             head_shade_mul=1.1)


# ---------------------------------------------------------------- helpers
def beats(x, *words):
    return [0.0] + [x.W[w] - 0.06 for w in words if w < len(x.W)]


def which(bt, t):
    k, since = E.shot(bt, t)
    return k, since


def dur(bt, k, x):
    return (bt[k + 1] if k + 1 < len(bt) else x.dur) - bt[k]


def push(since, d, z0=1.0, z1=1.07):
    return z0 + (z1 - z0) * E.ease(min(1.0, since / max(d, 0.05)))


def pose(lib, who, at, plate=None, z=0.0, yaw=None, turn=0.75, **kw):
    """Stand someone in the world; by default turned (turn x) towards the plate's camera."""
    if yaw is None:
        yaw = C.face_cam(at, SH.PLATES[plate]['cam']['eye']) * turn if plate else 0.0
    it, an = C.pose(lib, who, at, yaw=yaw, z=z, **kw)
    return it, an


def shot(plate, items=(), since=0.0, zoom=1.0, pan=(0.0, 0.0), **kw):
    kw.setdefault('light', LIGHT_OF[SH.PLATES[plate]['set']])
    return dict(plate=plate, items=list(items), cut=since, zoom=zoom, pan=pan, **kw)


def plate_project(pkey, pts):
    pc = SH.PLATES[pkey]['cam']
    pw, ph = SH.plate_size()
    return H.project(dict(pc, fov=SH.plate_fov(pc['fov'])), pts, pw, ph)


def moved(pkey, name, p0, p1, rot=0.0, z='front', a=1.0):
    """A Blender layer rendered with its object at p0, shown moved to p1: a 2D shift of the projected point, scaled by
    the change in depth about that point."""
    uv, zz = plate_project(pkey, [p0, p1])
    return dict(img=(pkey, name), anchor=(float(uv[0][0]), float(uv[0][1])), dx=float(uv[1][0] - uv[0][0]),
                dy=float(uv[1][1] - uv[0][1]), s=float(zz[0] / zz[1]), rot=rot, z=z, a=a)


def puffs_head(lib, an, t, seed=0, size=0.18):
    """Steam from both sides of a hat."""
    if 'head' not in an:
        return []
    h = np.asarray(an['head'])
    out = []
    for k, sx in enumerate((-1, 1)):
        tt = (t * 1.3 + k * 0.4) % 0.9
        out += F3.puffs(lib, h + np.array([sx * 0.42, 0, 0.32]), tt, n=4, size=size, seed=seed + k, life=0.9, rise=0.5,
                        spread=0.6)
    return out


# ---------------------------------------------------------------- 0 hook: the boss's office, his hand over FIRE
def s_hook(lib, t, x, st):
    d = x.dur
    it, _ = pose(lib, 'boss', (0.15, 1.15), yaw=0.0, expr='angry', arms=('hip', 'point'), talk=False, t=t,
                 look=(0, -0.4), lean=-0.12)
    return shot('office', it, t, zoom=push(t, d, 1.0, 1.1), pan=(0.0, 0.03),
                layers=[dict(img=('office', 'desk'), z='front')])


# ---------------------------------------------------------------- 1 cut: he saws the gaps
def s_cut(lib, t, x, st):
    bt = beats(x, 7)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    if k == 0:
        it, an = pose(lib, 'eng', (2.05, G - 1.55), 'road_saw', expr='determined', legs='kneel', arms=('front', 'front'),
                      t=t, look=(0, -0.3))
        fx = [FX.sparks((1.78, G - 0.05, 0.12), t)]
        return shot('road_saw', it, since, zoom=push(since, d, 1.0, 1.06), fx=fx)
    it, _ = pose(lib, 'eng', (1.1, G + 4.0 * SH.SLAB - 0.6), 'road_low', expr='determined', legs='kneel',
                 arms=('front', 'front'), t=t)
    return shot('road_low', it, since, zoom=push(since, d, 1.02, 1.1), pan=(0.02, 0.0))


# ---------------------------------------------------------------- 2 race: the canyon
def s_race(lib, t, x, st):
    bt = beats(x, 13)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    if k == 0:
        return shot('canyon_air', (), since, zoom=push(since, d, 1.0, 1.08), pan=(0.0, -0.02),
                    fx=[FX.birds((75.0, 10.0, 60.0), t, n=4, radius=30.0, seed=2, span=2.6)])
    # looking over the edge: the far wall fades into haze, birds wheel far below
    return shot('canyon_down', (), since, zoom=push(since, d, 1.0, 1.12), pan=(0.0, 0.03 * E.ease(min(1, since / d))),
                fx=[FX.birds((62.0, G + 70.0, -75.0), t, n=5, radius=22.0, seed=5, span=2.4),
                    FX.birds((48.0, G + 40.0, -40.0), t + 3.0, n=2, radius=12.0, seed=9, span=2.4)])


# ---------------------------------------------------------------- 3 first: the town's banner
def s_first(lib, t, x, st):
    d = x.dur
    TX, TY = SH.TOWN
    items = []
    for k, (who, at, ex, arms) in enumerate((('rival', (TX + 0.3, TY + 2.0), 'smug_grin', ('hold_high', 'hip')),
                                            ('town1', (TX - 1.6, TY + 4.0), 'happy', ('cheer', 'cheer')),
                                            ('town2', (TX + 1.9, TY + 4.5), 'happy', ('wave', 'down')),
                                            ('town3', (TX - 0.6, TY + 6.5), 'grin', ('cheer', 'down')),
                                            ('town4', (TX + 1.0, TY + 7.5), 'joy', ('cheer', 'cheer')))):
        it, _ = pose(lib, who, at, 'town_banner', expr=ex, arms=arms, t=t + k * 0.3, talk=(who == 'rival'))
        items += it
    return shot('town_banner', items, t, zoom=push(t, d, 1.0, 1.06))


# ---------------------------------------------------------------- 4 youngest: the crew on the planks
def s_youngest(lib, t, x, st):
    d = x.dur
    items = []
    for who, at, ex, arms in (('crew2', (-4.35, G + 11.0), 'neutral', ('hold', 'down')),
                              ('eng', (-4.35, G + 12.05), 'wide_grin', ('wave', 'down')),
                              ('crew3', (-4.35, G + 13.05), 'sleep', ('down', 'down'))):
        it, _ = pose(lib, who, at, 'road_bench', expr=ex, arms=arms, sit=0.43, t=t)
        items += it
    return shot('road_bench', items, t, zoom=push(t, d, 1.0, 1.06), pan=(0.03, 0.0))


# ---------------------------------------------------------------- 5 finger: the boss finds the gaps
def s_finger(lib, t, x, st):
    bt = beats(x, 5)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    if k == 0:
        u = min(1.0, since / max(d, 0.1))
        at = (-0.6, G + 3.5 - 3.0 * u)
        it, _ = pose(lib, 'boss', at, 'road_walk', expr='neutral', walk=since * 9, arms=('hip', 'down'), t=t,
                     look=(0, -0.2))
        return shot('road_walk', it, since, zoom=push(since, d, 1.0, 1.05))
    it, _ = pose(lib, 'boss', (-0.25, G + 0.75), 'boss_gap', expr='suspicious', legs='kneel', arms=('point', 'hip'),
                 t=t, look=(0.2, -0.5))
    return shot('boss_gap', it, since, zoom=push(since, d, 1.0, 1.08))


# ---------------------------------------------------------------- 6 purple
def s_purple(lib, t, x, st):
    d = x.dur
    it, an = pose(lib, 'boss', BOSS, 'boss_close', expr='mad', arms=('hip', 'hip'), t=t)
    return shot('boss_close', it + puffs_head(lib, an, t), t, zoom=push(t, d, 1.0, 1.12), shake=0.003 * min(1, t / 0.4))


# ---------------------------------------------------------------- 7 wreck
def s_wreck(lib, t, x, st):
    d = x.dur
    b, e = TWO
    items, an = pose(lib, 'boss', b, 'road_two', yaw=C.face_to(b, e) * 0.55, expr='mad', arms=('point', 'hip'),
                     talk=True, t=t, lean=-0.08)
    it2, _ = pose(lib, 'eng', e, 'road_two', yaw=C.face_to(e, b) * 0.5, expr='unimpressed', arms=('cross', 'cross'), t=t)
    return shot('road_two', items + it2 + puffs_head(lib, an, t, 3), t, zoom=push(t, d, 1.0, 1.05), shake=0.004)


# ---------------------------------------------------------------- 8 won't
def s_wont(lib, t, x, st):
    d = x.dur
    it, _ = pose(lib, 'eng', ENG, 'eng_close', expr='determined', arms=('cross', 'cross'), t=t,
                 head_tilt=0.12 * math.sin(t * 9) * min(1, t / 0.3) * (1 if t < 0.9 else 0))
    return shot('eng_close', it, t, zoom=push(t, d, 1.0, 1.08))


# ---------------------------------------------------------------- 9 other: the rival pours one long piece
def s_other(lib, t, x, st):
    bt = beats(x, 10, 12)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    if k == 0:
        items = []
        for who, at, arms in (('pour1', (RX - 2.2, 22.0), ('front', 'front')), ('pour2', (RX + 1.1, 22.6), ('point', 'hip'))):
            it, _ = pose(lib, who, at, 'rival_pour', expr='smile', arms=arms, t=t, walk=since * 4 if who == 'pour1' else None)
            items += it
        return shot('rival_pour', items, since, zoom=push(since, d, 1.0, 1.06))
    if k == 1:
        return shot('rival_sun', (), since, zoom=push(since, d, 1.0, 1.08))
    it, _ = pose(lib, 'rival', (RX - 0.3, 61.2), 'rival_ribbon', expr='smug_grin', arms=('front', 'hip'), t=t, talk=True)
    items = list(it)
    for k2, (who, at) in enumerate((('town1', (RX - 2.2, 63.5)), ('town2', (RX + 2.0, 63.8)))):
        it, _ = pose(lib, who, at, 'rival_ribbon', expr='happy', arms=('cheer', 'cheer'), t=t + k2)
        items += it
    return shot('rival_ribbon', items, since, zoom=push(since, d, 1.0, 1.06))


# ---------------------------------------------------------------- 10 glide: their car, silent
def car_people(lib, plate, base, t, riders, bob=0.0):
    items = []
    for who, (lx, ly), kw in riders:
        # feet on the car's floor (0.55 m up, inside the body, where the car layer hides them) and seated high, so the
        # heads clear the windscreen
        it, _ = pose(lib, who, (base[0] + lx, base[1] + ly), plate, z=base[2] + bob + 0.55, sit=0.5, t=t, **kw)
        items += it
    return items


def s_glide(lib, t, x, st):
    d = x.dur
    p0 = SH.CAR_SMOOTH
    y = 26.0 + 5.4 * t
    p1 = (p0[0], y, 0.0)
    riders = [('driver', (-0.38, 0.4), dict(expr='smile', arms=('front', 'front'))),
              ('rival', (0.42, -0.5), dict(expr='smug', arms=('hold', 'down')))]
    items = car_people(lib, 'rival_side', p1, t, riders)
    return shot('rival_side', items, t, zoom=push(t, d, 1.0, 1.04), layers=[moved('rival_side', 'car_smooth', p0, p1)],
                shadows=False)


# ---------------------------------------------------------------- 11 thump: his car, over every gap
THUMP_Y0, THUMP_V = G - 3.0, 5.0                    # where his car starts and how fast it comes (m, m/s)


def thump_times(until=4.0):
    """When a wheel drops over a gap: front axle 1.55 m ahead of the car's middle, back axle 1.45 m behind."""
    out = []
    for k in range(4, 9):
        for off in (1.55, -1.45):
            tc = (SH.gap_y(k) - off - THUMP_Y0) / THUMP_V
            if 0.0 <= tc <= until:
                out.append(round(tc, 3))
    return sorted(out)


def jolt(t):
    """The car's height: a quick kick after each gap, settling."""
    z = 0.0
    for tc in thump_times(t + 0.01):
        dt = t - tc
        if 0 <= dt < 0.4:
            z += 0.06 * (dt / 0.04) * math.exp(1 - dt / 0.04)
    return z


def s_thump(lib, t, x, st):
    d = x.dur
    p0 = SH.CAR_THUMP
    y = THUMP_Y0 + THUMP_V * t
    bob = jolt(t)
    p1 = (p0[0], y, 0.0)
    hit = bob > 0.025
    riders = [('driver', (-0.38, 0.4), dict(expr='shock' if hit else 'worried', arms=('front', 'front'))),
              ('lady', (0.42, -0.5), dict(expr='scared' if hit else 'worried', arms=('up', 'up')))]
    items = car_people(lib, 'road_side', p1, t, riders, jolt(max(0.0, t - 0.03)) * 1.8)
    ly = moved('road_side', 'car_thump', p0, (p1[0], p1[1], bob))
    return shot('road_side', items, t, zoom=push(t, d, 1.0, 1.04), layers=[ly], shadows=False,
                shake=0.005 * min(1.0, bob / 0.06))


# ---------------------------------------------------------------- 12 papers
def s_papers(lib, t, x, st):
    d = x.dur
    TX, TY = SH.TOWN
    at = (TX + 3.0, TY + 2.0)
    it, an = pose(lib, 'news', at, 'town_news', expr='wide_grin', arms=('front', 'front'), talk=True, t=t)
    it2, _ = pose(lib, 'town3', (TX + 1.6, TY + 4.2), 'town_news', expr='laugh', arms=('down', 'hip'), t=t)
    paper = FX.newspaper((at[0] - 0.1, at[1] - 0.42, 0.9 + 0.03 * math.sin(t * 6)), w_m=0.5, h_m=0.6)
    return shot('town_news', it + it2, t, zoom=push(t, d, 1.0, 1.07), fx=[paper])


# ---------------------------------------------------------------- 13 switch: everyone goes the smooth way
def s_switch(lib, t, x, st):
    d = x.dur
    TX, TY = SH.TOWN
    items = []
    for k, who in enumerate(('town1', 'town2', 'town3', 'town4', 'lady', 'driver')):
        u = t / max(d, 0.1)                       # off up the road, past the signpost, towards the smooth highway
        y = TY + 47.0 + k * 0.9 + 2.0 * u
        xx = TX - 1.5 + (k % 2) * 0.8 + 1.0 * u
        it, _ = pose(lib, who, (xx, y), yaw=math.pi - 0.5, expr='happy', walk=t * 8 + k, arms=('down', 'down'), t=t)
        items += it
    return shot('fork', items, t, zoom=push(t, d, 1.0, 1.05), pan=(0.045, 0.0))


# ---------------------------------------------------------------- 14 summer
def s_summer(lib, t, x, st):
    bt = beats(x, 4)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    if k == 0:
        return shot('shack', (), since, zoom=push(since, d, 1.0, 1.1), plate_fx=[FX.shimmer(t, 2.0, 0.0)])
    it, an = pose(lib, 'eng', (ENG[0] - 0.2, ENG[1]), 'eng_mid', expr='suspicious', arms=('chin', 'hip'), t=t,
                  look=(0, -0.4))
    return shot('eng_mid', it, since, zoom=push(since, d, 1.0, 1.06))


# ---------------------------------------------------------------- 15-17, 22: the gap close-up
def gap_layer(width):
    """The far slab moved so the gap is `width` metres (the plate's gap is SH.GAP), then the near slab over it again
    (it hides the far slab's front face, which the far slab's own layer shows whole). Anchored on the gap's far lip."""
    lip = (0.13, G - SH.GAP / 2, 0.0)
    return [moved('gap_close', 'slab_far', lip, (lip[0], lip[1] + (SH.GAP - width), 0.0), z='back'),
            dict(img=('gap_close', 'slab_near'), z='back')]


def s_shrink(lib, t, x, st):
    d = x.dur
    w = SH.GAP - 0.016 * E.ease(min(1, t / max(d, 0.1)))
    return shot('gap_close', (), t, zoom=push(t, d, 1.0, 1.08), layers=gap_layer(w))


def s_may(lib, t, x, st):
    d = x.dur
    return shot('gap_may', (), t, zoom=push(t, d, 1.04, 1.14), pan=(0.0, 0.01))


def s_july(lib, t, x, st):
    d = x.dur
    return shot('gap_july', (), t, zoom=push(t, d, 1.04, 1.14), pan=(0.0, 0.01))


# ---------------------------------------------------------------- 18 thrilled
def s_thrilled(lib, t, x, st):
    d = x.dur
    it, _ = pose(lib, 'boss', BOSS, 'boss_close', expr='laugh', arms=('cheer', 'hip'), t=t)
    return shot('boss_close', it, t, zoom=push(t, d, 1.04, 1.12))


# ---------------------------------------------------------------- 19 see
def s_see(lib, t, x, st):
    bt = beats(x, 4)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    b, e = TWO
    if k == 0:
        items, _ = pose(lib, 'boss', b, 'road_two', yaw=C.face_to(b, e) * 0.55, expr='smug_grin', arms=('point', 'hip'),
                        talk=True, t=t)
        it2, _ = pose(lib, 'eng', e, 'road_two', yaw=C.face_to(e, b) * 0.5, expr='unimpressed', arms=('down', 'down'), t=t)
        return shot('road_two', items + it2, since, zoom=push(since, d, 1.0, 1.05))
    it, _ = pose(lib, 'eng', ENG, 'eng_close', expr='side_eye', arms=('cross', 'cross'), t=t)
    return shot('eng_close', it, since, zoom=push(since, d, 1.02, 1.1))


# ---------------------------------------------------------------- 20 meanwhile / 21 push: the perfect road groans
def s_meanwhile(lib, t, x, st):
    bt = beats(x, 6)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    if k == 0:
        return shot('rival_sun', (), since, zoom=push(since, d, 1.0, 1.08), plate_fx=[FX.shimmer(t, 4.0, 0.45)])
    lines = FX.crack_lines((RX - 0.2, 31.0, 0.002), n=4, length=1.4, seed=5)
    return shot('rival_crack', (), since, zoom=push(since, d, 1.0, 1.06), fx=[FX.cracks(lines, since / max(d, 0.1))],
                shake=0.002 * min(1.0, since / 0.5), plate_fx=[FX.shimmer(t, 2.0, 0.3)])


def s_push(lib, t, x, st):
    d = x.dur
    lines = FX.crack_lines((RX - 0.2, 31.0, 0.002), n=4, length=1.4, seed=5) + \
        FX.crack_lines((RX + 0.4, 32.5, 0.002), n=5, length=1.8, seed=8)
    dust = FX.dust_cloud((RX - 0.2, 31.2, 0.05), 0.35, (t % 0.9) / 0.9, seed=3, alpha=0.5)
    chips = FX.debris((RX - 0.2, 31.0, 0.02), (t % 0.7), n=6, seed=int(t / 0.7) + 3, speed=1.6, size=0.03)
    return shot('rival_crack', (), t, zoom=push(t, d, 1.06, 1.14),
                fx=[FX.cracks(lines, 0.7 + 0.3 * t / max(d, 0.1)), dust, chips],
                shake=0.006, plate_fx=[FX.shimmer(t, 2.5, 0.3)])


# ---------------------------------------------------------------- 22 hottest / 23 slab
def s_hottest(lib, t, x, st):
    bt = beats(x, 7)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    if k == 0:
        it, an = pose(lib, 'eng', (ENG[0] - 0.2, ENG[1]), 'eng_mid', expr='worried', arms=('face', 'hip'), t=t)
        hd = np.asarray(an.get('head', (ENG[0], ENG[1], 1.5)))
        return shot('eng_mid', it, since, zoom=push(since, d, 1.0, 1.06), plate_fx=[FX.shimmer(t, 4.0, 0.3)],
                    fx=[FX.lines_hot(t), FX.sweat(tuple(hd + np.array([0, -0.2, 0.05])), t)])
    tc = x.W[10] - x.W[7] + 0.21 if len(x.W) > 10 else d * 0.85      # shut just after "close"
    w = 0.004 * (1 - E.ease(min(1, since / max(tc, 0.1))))
    return shot('gap_close', (), since, zoom=push(since, d, 1.06, 1.12), layers=gap_layer(max(0.0, w)))


def s_slab(lib, t, x, st):
    d = x.dur
    return shot('gap_shut', (), t, zoom=push(t, d, 1.12, 1.2))


# ---------------------------------------------------------------- 24 burst / 25 car
def s_burst(lib, t, x, st):
    bt = beats(x, 8)
    k, since = which(bt, t)
    d = dur(bt, k, x)
    if k == 0:
        return shot('rival_wide', (), since, zoom=push(since, d, 1.0, 1.05), shake=0.004 * since / max(d, 0.1),
                    plate_fx=[FX.shimmer(t, 3.0, 0.4)])
    u = since / max(d, 0.1)
    BY = SH.BURST_Y
    fx = [FX.debris((RX - 0.5, BY, 2.4), since, n=26, seed=6, speed=7.5, size=0.4),
          FX.dust_cloud((RX + 2.5, BY - 8.0, 0.8), 3.2, since / 0.9, seed=7, alpha=0.55),
          FX.dust_cloud((RX - 3.0, BY + 6.0, 0.8), 2.6, since / 1.1, seed=8, alpha=0.45), FX.flash(max(0.0, 0.6 - since * 3.0))]
    return shot('rival_burst', (), since, zoom=push(since, d, 1.0, 1.08), shake=0.012 * max(0.0, 1 - u), fx=fx)


CAR_V, CAR_LAUNCH, CAR_SLOW = 12.0, 1.41, 0.45   # m/s; when it leaves the crest (on "onto"); slow motion after


def car_path(t):
    """The car on the rival's road: along the flat, up the burst slab (15 deg) and off the crest, in slow motion."""
    BY = SH.BURST_Y
    if t < CAR_LAUNCH:
        y = BY - CAR_V * (CAR_LAUNCH - t)
        zc = max(0.0, (y - (BY - 10.0)) * math.tan(math.radians(15)))
        pitch = 14.0 * min(1.0, max(0.0, (y - (BY - 10.5)) / 1.5))
        return y, zc, pitch
    tt = (t - CAR_LAUNCH) * CAR_SLOW
    return BY + CAR_V * tt, 2.68 + 5.5 * tt - 4.9 * tt * tt, 14.0 + 6.0 * tt


def s_car(lib, t, x, st):
    d = x.dur
    BY = SH.BURST_Y
    p0 = SH.CAR_FLY[:3]                              # where the layer's car was rendered (on the crest, nose up)
    y, zc, pitch = car_path(t)
    p1 = (p0[0], y, zc)
    ly = moved('ramp_car', 'car_fly', p0, p1, rot=-0.4 * (pitch - SH.CAR_FLY[3]))
    riders = [('driver', (-0.38, 0.4), dict(expr='shock', arms=('up', 'up'))),
              ('lady', (0.42, -0.5), dict(expr='scared', arms=('up', 'up')))]
    items = car_people(lib, 'ramp_car', p1, t, riders)
    return shot('ramp_car', items, t, zoom=push(t, d, 1.0, 1.08), layers=[ly], shadows=False,
                fx=[FX.dust_cloud((RX + 1.5, BY - 9.0, 0.3), 1.6, 0.5 + t / 2.5, seed=9, alpha=0.35)])


SCENES = {name: dict(set=lambda lib: ([], {}), draw=fn) for name, fn in (
    ('hook', s_hook), ('cut', s_cut), ('race', s_race), ('first', s_first), ('youngest', s_youngest),
    ('finger', s_finger), ('purple', s_purple), ('wreck', s_wreck), ('wont', s_wont), ('other', s_other),
    ('glide', s_glide), ('thump', s_thump), ('papers', s_papers), ('switch', s_switch), ('summer', s_summer),
    ('shrink', s_shrink), ('may', s_may), ('july', s_july), ('thrilled', s_thrilled), ('see', s_see),
    ('meanwhile', s_meanwhile), ('push', s_push), ('hottest', s_hottest), ('slab', s_slab), ('burst', s_burst),
    ('car', s_car))}
