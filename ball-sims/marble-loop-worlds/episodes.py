"""Every "Where does it loop?" world: song, path, tiles, marble, camera, light and sky settings.
Pick one with EPISODE=<name>. Songs are (midi, units) per landing, rests folded into the note before them."""
import numpy as np

A2, B2 = 45, 47


def sway(cycles):
    """Straight path with a sideways wander: whole cycles per loop keep it seamless."""
    def path(s, L):
        x = sum(a * np.sin(2 * np.pi * k * s / L + ph) for k, a, ph in cycles)
        return np.stack([x, s, 0 * s], -1)
    return path


def helix(drop, wobble=0.0, k=5):
    """One full turn to the left per loop, going down: the marble falls forever and ends where it began."""
    def path(s, L):
        a, r = 2 * np.pi * s / L, L / (2 * np.pi)
        r = r + wobble * np.sin(k * a)
        return np.stack([r * np.cos(a), r * np.sin(a), -drop * s / L], -1)
    return path


def braid(a, b, flip):
    """Two lanes that swap sides twice per loop, one passing over the other."""
    def path(s, L):
        ph = 2 * np.pi * s / L
        g = -1.0 if flip else 1.0
        return np.stack([g * a * np.cos(ph), s, -g * b * np.sin(ph)], -1)
    return path


# ---------------------------------------------------------------- 1. lava: falls forever down a spiral
_mk1 = [69, 71, 72, 74, 76, 72]
MOUNTAIN_KING = ([(n, 1) for n in _mk1] + [(76, 2)]
                 + [(75, 1), (71, 1), (75, 2), (74, 1), (70, 1), (74, 2)]
                 + [(n, 1) for n in _mk1] + [(76, 1), (81, 1)]
                 + [(79, 1), (76, 1), (72, 1), (76, 1), (79, 4)]
                 + [(n, 1) for n in (76, 78, 80, 81, 83, 80)] + [(83, 2)]
                 + [(84, 1), (80, 1), (84, 2), (83, 1), (80, 1), (83, 2)]
                 + [(n, 1) for n in (76, 78, 80, 81, 83, 80)] + [(83, 2)]
                 + [(84, 1), (80, 1), (84, 2), (83, 4)])

LAVA = dict(
    out="Marble_Where_Does_It_Loop_Lava_Spiral", song_name="In the Hall of the Mountain King (Grieg)",
    unit=60 / 128 / 2, voices=[dict(song=MOUNTAIN_KING, path=helix(72.0), marble=["#c4ecff"], mirror=0.0)],
    hop=(3.75, 0.80, 1.15, 0.90), rise=0.16, ref=76, shape=2, tile=(1.75, 1.75, 0.75),
    palette={69: "#2a4bff", 70: "#3a35ff", 71: "#2368ff", 72: "#1f86ff", 74: "#18a4ff", 75: "#6a4bff", 76: "#17c3ff",
             78: "#20d9ff", 79: "#25ecf0", 80: "#8a6bff", 81: "#3af7e0", 83: "#6ffbea", 84: "#b38cff"},
    glow=0.36, flash=(2.4, 0.13), fill_speed=13.0,
    cam=dict(back=15.0, up=9.2, ahead=10.0, look_up=-4.6, fovy=55, sxy=0.40, sz=0.8, follow=1.0, orbit=(0, 0), aim=-15),
    light=(-0.45, -0.35, 0.80), behind=5, ahead=66,
    particles=dict(n=420, box=(88, 88, 72), vel=(0, 0, 1), color="#ff7a24", bright=2.4, size=(1.2, 3.4), trail=0.05, kind=0),
    sky="lava",
    world=dict(C_UNLIT="#0c0708", C_EDGE="#ff5a1e", KEY=(1.65, 1.42, 1.25), AMB_TOP=(0.11, 0.045, 0.045), AMB_BOT=(0.34, 0.10, 0.03),
               STAR_GAIN=0, FOG_START=46, FOG_SCALE=60, FOG_MAX=0.90, EDGE_GAIN=0.95, EXPOSURE=1.08))

# ---------------------------------------------------------------- 2. sunset clouds: round glass tiles in daylight
FUR_ELISE = [(76, 1), (75, 1), (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1),
             (69, 3), (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (68, 1), (71, 1), (72, 3), (64, 1), (76, 1), (75, 1),
             (76, 1), (75, 1), (76, 1), (71, 1), (74, 1), (72, 1),
             (69, 3), (60, 1), (64, 1), (69, 1), (71, 3), (64, 1), (72, 1), (71, 1), (69, 4)]

CLOUDS = dict(
    out="Marble_Where_Does_It_Loop_Sunset_Clouds", song_name="Für Elise (Beethoven)",
    unit=0.25, voices=[dict(song=FUR_ELISE, path=sway([(1, 3.6, 0.4), (2, 2.6, 2.0), (4, 0.7, 0.7)]), marble=["#ff1f4b"], mirror=0.0)],
    hop=(4.2, 0.72, 1.20, 0.85), rise=0.36, ref=69, shape=1, tile=(1.95, 1.95, 0.55),
    palette={60: "#5b2bff", 64: "#3a55ff", 68: "#0f8dff", 69: "#00b4e6", 71: "#00c9a0", 72: "#35d04a", 74: "#ffc800", 75: "#ff8a00", 76: "#a02bff"},
    glow=0.40, flash=(1.5, 0.14), fill_speed=13.0,
    cam=dict(back=15.0, up=3.9, ahead=9.0, look_up=0.3, fovy=52, sxy=0.5, sz=0.9, follow=0.6, orbit=(0, 0)),
    light=(-0.55, -0.35, 0.75), behind=6, ahead=44,
    particles=dict(n=160, box=(70, 0, 44), vel=(0, 0, 0), color="#fff2d8", bright=0.55, size=(1.2, 2.8), trail=0.05, kind=0),
    sky="clouds",
    world=dict(C_UNLIT="#f3ecff", C_EDGE="#ffffff", KEY=(1.20, 1.00, 0.88), AMB_TOP=(0.24, 0.22, 0.42), AMB_BOT=(0.32, 0.13, 0.20),
               STAR_GAIN=0, FOG_START=60, FOG_SCALE=85, FOG_MAX=0.85, EDGE_GAIN=0.70, EDGE_W=0.05, OPACITY=0.45, LIT_ALB=0.55,
               EXPOSURE=0.95, BLOOM_T=1.15, BLOOM=0.34, VIG=0.40, GLOW_K=4.5))

# ---------------------------------------------------------------- 3. aurora ice: two marbles, one tune, two lanes
# Pachelbel's Canon over one ground (8 chords x 8 sixteenths): the running line passes from marble 1 to marble 2 halfway,
# while the other marble leaps through the long notes.
_run1 = [(81, 2), (78, 1), (79, 1), (81, 2), (78, 1), (79, 1)] + [(n, 1) for n in (81, 69, 71, 73, 74, 76, 78, 79)] \
      + [(78, 2), (74, 1), (76, 1), (78, 2), (66, 1), (67, 1)] + [(n, 1) for n in (69, 71, 69, 67, 69, 66, 67, 69)]
_run2 = [(67, 2), (71, 1), (69, 1), (67, 2), (66, 1), (64, 1)] + [(n, 1) for n in (66, 64, 62, 64, 66, 67, 69, 71)] \
      + [(67, 2), (71, 1), (69, 1), (71, 2), (73, 1), (74, 1)] + [(n, 1) for n in (69, 71, 73, 74, 76, 78, 79, 81)]
_long1 = [(78, 4), (74, 4), (76, 4), (73, 4), (74, 4), (71, 4), (73, 4), (69, 4)]
_long2 = [(71, 4), (67, 4), (69, 4), (66, 4), (71, 4), (67, 4), (73, 4), (76, 4)]

AURORA = dict(
    out="Marble_Where_Does_It_Loop_Two_Marbles", song_name="Canon in D (Pachelbel)",
    unit=60 / 64 / 4,
    voices=[dict(song=_run1 + _long2, path=braid(3.3, 3.0, False), marble=["#ff2f6e"], mirror=0.0, pal=("#ff2f86", "#ffb01f")),
            dict(song=_long1 + _run2, path=braid(3.3, 3.0, True), marble=["#f4fbff"], mirror=0.0, pal=("#3d6bff", "#33f0d0"))],
    hop=(3.05, 1.0, 1.10, 1.0), rise=0.10, ref=72, shape=0, tile=(1.45, 1.05, 0.42),
    palette=None, glow=0.40, flash=(2.0, 0.13), fill_speed=11.0,
    cam=dict(back=19.5, up=4.6, ahead=9.0, look_up=0.9, fovy=54, sxy=0.7, sz=1.1, follow=0.0, orbit=(0, 0)),
    light=(-0.40, -0.45, 0.80), behind=9, ahead=34,
    particles=dict(n=330, box=(70, 0, 46), vel=(0, 0, -1), color="#dff4ff", bright=0.8, size=(1.6, 4.2), trail=0.012, kind=0),
    sky="aurora",
    world=dict(C_UNLIT="#0b2130", C_EDGE="#8fe6ff", KEY=(1.40, 1.45, 1.50), AMB_TOP=(0.05, 0.15, 0.14), AMB_BOT=(0.03, 0.07, 0.09),
               STAR_GAIN=0.9, FOG_START=60, FOG_SCALE=150, FOG_MAX=0.9, OPACITY=0.72, LIT_SOLID=0.42, FLOOR=1, FLOOR_Z=-8.5, FLOOR_COL=(0.006, 0.022, 0.032),
               FLOOR_LINE=(0.20, 0.45, 0.50), EXPOSURE=1.08))

# ---------------------------------------------------------------- 4. synthwave: the tiles fly in at the last moment
CAN_CAN = ([(74, 4)] + [(n, 1) for n in (76, 79, 78, 76)] + [(81, 2), (81, 2)] + [(n, 1) for n in (81, 83, 78, 79)] + [(76, 2), (76, 2)]
           + [(n, 1) for n in (76, 79, 78, 76, 74, 86, 85, 83, 81, 79, 78, 76)]
           + [(74, 4)] + [(n, 1) for n in (76, 79, 78, 76)] + [(81, 2), (81, 2)] + [(n, 1) for n in (81, 83, 78, 79)] + [(76, 2), (76, 2)]
           + [(n, 1) for n in (76, 79, 78, 76, 74, 81, 76, 78)] + [(74, 4)])

SYNTHWAVE = dict(
    out="Marble_Where_Does_It_Loop_Last_Second_Tiles", song_name="Can-Can (Offenbach)",
    unit=60 / 128 / 2, voices=[dict(song=CAN_CAN, path=sway([(2, 3.4, 0.0), (3, 1.4, 1.1)]), marble=["#ffffff"], mirror=0.86)],
    hop=(3.7, 0.74, 1.10, 0.80), rise=0.30, ref=76, shape=0, tile=(2.1, 1.15, 0.24),
    palette={74: "#ff2bd6", 76: "#19e3ff", 78: "#ffe11f", 79: "#ff7a1a", 81: "#36ff8f", 83: "#ff3b6b", 85: "#8a6bff", 86: "#2f9bff"},
    glow=0.42, flash=(2.3, 0.13), fill_speed=15.0, anim="flyin", lead=1.05, settle=0.26, hold=0.50,
    cam=dict(back=15.5, up=3.7, ahead=8.0, look_up=0.35, fovy=52, sxy=0.5, sz=0.9, follow=0.22, orbit=(0, 0)),
    light=(-0.40, -0.45, 0.80), behind=9, ahead=12,
    particles=dict(n=200, box=(80, 0, 50), vel=(0, 0, 0), color="#ffb0f4", bright=0.8, size=(0.8, 1.4), trail=0.10, kind=0),
    sky="synth",
    world=dict(C_UNLIT="#140726", C_EDGE="#27e8ff", KEY=(1.35, 1.25, 1.40), AMB_TOP=(0.10, 0.05, 0.20), AMB_BOT=(0.14, 0.02, 0.12),
               STAR_GAIN=0.8, FOG_START=60, FOG_SCALE=130, FOG_MAX=0.9, EDGE_GAIN=1.5, EDGE_W=0.05, FLOOR=2, FLOOR_Z=-6.5, FLOOR_COL=(0.010, 0.002, 0.022),
               FLOOR_LINE=(1.0, 0.06, 0.75), SUN=1, SUN_EL=0.128, SUN_R=0.150, SUN_A=(1.05, 0.52, 0.03), SUN_B=(0.95, 0.03, 0.34), EXPOSURE=1.05))

# ---------------------------------------------------------------- 5. ocean: the marble steals every colour
TURKISH = ([(71, 1), (69, 1), (68, 1), (69, 1), (72, 4), (74, 1), (72, 1), (71, 1), (72, 1), (76, 4), (77, 1), (76, 1), (75, 1), (76, 1)]
           + [(n, 1) for n in (83, 81, 80, 81, 83, 81, 80, 81)] + [(84, 4), (81, 2), (84, 2)]
           + [(83, 2), (81, 2), (79, 2), (81, 2)] * 2 + [(83, 2), (81, 2), (79, 2), (78, 2), (76, 4)])

OCEAN = dict(
    out="Marble_Where_Does_It_Loop_Color_Thief", song_name="Turkish March (Mozart)",
    unit=0.1875, voices=[dict(song=TURKISH, path=sway([(1, 3.8, 1.2), (2, 2.4, 0.2), (3, 0.9, 2.2)]), marble=["steal"], mirror=0.0)],
    hop=(3.3, 0.80, 0.95, 0.95), rise=0.33, ref=74, shape=0, tile=(2.35, 0.92, 0.36),
    palette={68: "#2f6bff", 69: "#ffd21f", 71: "#ff3fa4", 72: "#25e07a", 74: "#ff6a1f", 75: "#16d8ff", 76: "#b04bff", 77: "#ff3b3b",
             78: "#19e0c0", 79: "#ff8f1f", 80: "#3a7bff", 81: "#ffe03a", 83: "#ff4fb0", 84: "#4cf07a"},
    glow=0.62, flash=(1.8, 0.10), fill_speed=0, anim="steal", steal_t=0.20,
    cam=dict(back=14.5, up=6.2, ahead=8.5, look_up=-0.9, fovy=52, sxy=0.45, sz=0.85, follow=0.55, orbit=(0, 0)),
    light=(-0.28, -0.30, 0.90), behind=6, ahead=50,
    particles=dict(n=260, box=(60, 0, 40), vel=(0, 0, 1), color="#c8f6ff", bright=0.9, size=(0.05, 0.26), trail=0.0, kind=1),
    sky="ocean",
    world=dict(C_UNLIT="#0a2c44", C_EDGE="#7fdcff", KEY=(1.15, 1.30, 1.32), AMB_TOP=(0.07, 0.25, 0.34), AMB_BOT=(0.04, 0.14, 0.20),
               STAR_GAIN=0, FOG_START=16, FOG_SCALE=62, FOG_MAX=0.97, EDGE_GAIN=0.55, OPACITY=0.80, FLOOR=3, FLOOR_Z=-10.5, FLOOR_COL=(0.27, 0.45, 0.44),
               EXPOSURE=1.05, BLOOM_T=0.95, VIG=0.5))

# ================================================================ round 2 (Dec 30 2026)
# Of the first five on Instagram, clouds got 20.5K and ocean 17.1K while the other three stopped at ~130 (as did all 15 Reels
# before them). The two hits share: a bright world (51-66% mean brightness, no dark areas; the misses 20-38%), a 12 s
# loop (the misses 15 s), one marble, the whole path in view, a piano classic. These five keep all of that.

# ---------------------------------------------------------------- 6. bubbles: every landing pops one
_nacht = [(79, 3), (74, 1), (79, 3), (74, 1), (79, 1), (74, 1), (79, 1), (83, 1), (86, 4), (84, 3), (81, 1), (84, 3), (81, 1), (84, 1), (81, 1), (78, 1), (81, 1), (74, 4)]
BUBBLES = dict(
    out="Marble_Where_Does_It_Loop_Bubble_Pop", song_name="Eine kleine Nachtmusik (Mozart)",
    unit=0.1875, voices=[dict(song=_nacht * 2, path=sway([(1, 3.4, 0.9), (2, 2.4, 0.3), (3, 0.8, 2.0)]), marble=["#ff4a12"], mirror=0.0)],
    hop=(3.7, 0.72, 1.05, 0.85), rise=0.30, ref=79, shape=6, tile=(1.72, 1.72, 1.72),
    palette=["#ff5fb0", "#35b6ff", "#ffd23a", "#8f6bff", "#2fe0a8"], pal_step=1,
    glow=0.0, flash=(0, 0.1), fill_speed=0, anim="pop",
    burst=dict(kind=3, n=18, life=0.55, ring=1.5, speed=6.5, up=5.0, g=13.0, size=0.17, color="tile", pale=0.45),
    cam=dict(back=14.5, up=4.6, ahead=9.0, look_up=-0.4, fovy=52, sxy=0.5, sz=0.9, follow=0.6, orbit=(0, 0)),
    light=(-0.50, -0.40, 0.77), behind=2, ahead=44,
    particles=dict(n=70, box=(60, 0, 44), vel=(0, 0, 1), color="#ffffff", bright=0.5, size=(0.05, 0.22), trail=0.0, kind=1),
    sky="noon",
    world=dict(C_UNLIT="#ffffff", C_EDGE="#ffffff", KEY=(1.25, 1.15, 1.00), AMB_TOP=(0.20, 0.28, 0.44), AMB_BOT=(0.20, 0.25, 0.34),
               STAR_GAIN=0, FOG_START=60, FOG_SCALE=90, FOG_MAX=0.80, EXPOSURE=0.92, BLOOM_T=1.3, BLOOM=0.28, VIG=0.28, GLOW_K=5))

# ---------------------------------------------------------------- 7. star thief: the ocean idea in cotton-candy clouds
KOROBEINIKI = [(76, 2), (71, 1), (72, 1), (74, 2), (72, 1), (71, 1), (69, 2), (69, 1), (72, 1), (76, 2), (74, 1), (72, 1), (71, 3), (72, 1), (74, 2), (76, 2),
               (72, 2), (69, 2), (69, 5), (74, 2), (77, 1), (81, 2), (79, 1), (77, 1), (76, 3), (72, 1), (76, 2), (74, 1), (72, 1),
               (71, 2), (71, 1), (72, 1), (74, 2), (76, 2), (72, 2), (69, 2), (69, 4)]
STARS = dict(
    out="Marble_Where_Does_It_Loop_Star_Thief", song_name="Korobeiniki (Russian folk song)",
    unit=0.1875, voices=[dict(song=KOROBEINIKI, path=sway([(1, 3.6, 2.4), (2, 2.4, 1.0), (3, 0.8, 0.2)]), marble=["steal"], mirror=0.0)],
    hop=(3.55, 0.78, 1.00, 0.92), rise=0.34, ref=73, shape=4, tile=(2.15, 2.15, 0.42),
    palette=["#ff2f7d", "#18b9ff", "#ffc400", "#8a3dff", "#14cf7a", "#ff6a10", "#2f5bff"], pal_step=3,
    glow=0.46, flash=(1.4, 0.10), fill_speed=0, anim="steal", steal_t=0.20,
    burst=dict(kind=4, n=5, life=0.65, ring=1.2, speed=0, up=0, g=0, size=0.75, color="#ffffff", pale=0.4),
    cam=dict(back=14.0, up=6.6, ahead=8.5, look_up=-1.3, fovy=52, sxy=0.45, sz=0.85, follow=0.55, orbit=(0, 0)),
    light=(-0.40, -0.35, 0.85), behind=6, ahead=48,
    particles=dict(n=130, box=(64, 0, 44), vel=(0, 0, 0), color="#fff4fa", bright=0.6, size=(1.2, 2.8), trail=0.04, kind=0),
    sky="cotton",
    world=dict(C_UNLIT="#fff4fb", C_EDGE="#ffffff", KEY=(1.10, 0.95, 0.92), AMB_TOP=(0.20, 0.21, 0.34), AMB_BOT=(0.27, 0.13, 0.25), AMB_REFL=0.6,
               STAR_GAIN=0, FOG_START=58, FOG_SCALE=85, FOG_MAX=0.82, EDGE_GAIN=0.45, EDGE_W=0.06, OPACITY=0.50, LIT_ALB=0.55,
               EXPOSURE=0.92, BLOOM_T=1.3, BLOOM=0.28, VIG=0.30, GLOW_K=4.5))

# ---------------------------------------------------------------- 8. bloom: buds open into flowers over a spring lake
_c, _d, _g = (60, 64, 67, 72, 76, 67, 72, 76), (60, 62, 69, 74, 77, 69, 74, 77), (59, 62, 67, 74, 77, 67, 74, 77)
PRELUDE = [(n, 1) for ch in (_c, _d, _g, _c) for n in ch * 2]
BLOOM = dict(
    out="Marble_Where_Does_It_Loop_Bloom", song_name="Prelude in C (Bach)",
    unit=0.1875, voices=[dict(song=PRELUDE, path=sway([(1, 4.0, 0.2), (2, 2.4, 1.6), (3, 0.8, 0.4)]), marble=["#1f3dff"], mirror=0.0)],
    hop=(3.05, 1.0, 0.95, 1.0), rise=0.07, ref=68, shape=5, tile=(1.42, 1.42, 0.30),
    palette={59: "#ff3b6b", 60: "#ff2f86", 62: "#ff5a3c", 64: "#ff7a1f", 67: "#ffb400", 69: "#ff5fa8", 72: "#d63cff", 74: "#8f4dff", 76: "#ff3fc0", 77: "#5a6bff"},
    glow=0.30, flash=(0.8, 0.14), fill_speed=15.0, anim="bloom",
    burst=dict(kind=2, n=5, life=0.9, ring=1.0, speed=4.0, up=5.5, g=5.0, size=0.26, color="tile", pale=0.45),
    cam=dict(back=14.0, up=7.0, ahead=8.5, look_up=-0.9, fovy=52, sxy=0.55, sz=0.9, follow=0.55, orbit=(0, 0)),
    light=(-0.45, -0.35, 0.82), behind=6, ahead=62,
    particles=dict(n=150, box=(60, 0, 40), vel=(0, 0, -1), color="#ffb3d0", bright=0.95, size=(0.14, 0.30), trail=0.0, kind=2),
    sky="spring",
    world=dict(C_UNLIT="#4fb52e", C_EDGE="#eaffc0", KEY=(1.25, 1.15, 0.98), AMB_TOP=(0.20, 0.28, 0.36), AMB_BOT=(0.14, 0.25, 0.20),
               STAR_GAIN=0, FOG_START=60, FOG_SCALE=150, FOG_MAX=0.60, FLOOR_FAR=420, EDGE_GAIN=0.30, EDGE_W=0.05, LIT_ALB=0.62, AMB_REFL=0.5,
               FLOOR=4, FLOOR_Z=-6.0, FLOOR_COL=(0.008, 0.115, 0.105), FLOOR_LINE=(0.025, 0.21, 0.16), FLOOR_F=0.20, WAVE=0.6,
               EXPOSURE=0.94, BLOOM_T=1.3, BLOOM=0.26, VIG=0.30, GLOW_K=3.5))

# ---------------------------------------------------------------- 9. gold: white stone turns to gold over a tropical sea
MOZART40 = ([(75, 1), (74, 1), (74, 2)] * 3 + [(82, 4), (82, 1), (81, 1), (79, 2), (79, 1), (77, 1), (75, 2), (75, 1), (74, 1), (72, 2), (72, 4)]
            + [(74, 1), (72, 1), (72, 2)] * 3 + [(81, 4), (81, 1), (79, 1), (78, 2), (78, 1), (75, 1), (74, 2), (74, 1), (72, 1), (70, 2), (70, 4)])
GOLD = dict(
    out="Marble_Where_Does_It_Loop_Turns_To_Gold", song_name="Symphony No. 40 (Mozart)",
    unit=0.1875, voices=[dict(song=MOZART40, path=sway([(1, 3.8, 0.8), (2, 2.4, 2.6), (3, 0.8, 1.2)]), marble=["#e8102e"], mirror=0.0)],
    hop=(3.45, 0.80, 1.00, 0.92), rise=0.34, ref=75, shape=7, tile=(2.15, 1.32, 0.42),
    palette=["#ffa820"], glow=0.06, flash=(1.0, 0.12), fill_speed=13.0, metal=1.0,
    burst=dict(kind=4, n=6, life=0.85, ring=1.35, speed=0, up=0, g=0, size=1.0, color="#fff0b8", pale=0.3),
    cam=dict(back=15.5, up=6.4, ahead=7.5, look_up=-1.0, fovy=52, sxy=0.5, sz=0.9, follow=0.58, orbit=(0, 0)),
    light=(-0.45, -0.35, 0.82), behind=6, ahead=48,
    particles=dict(n=60, box=(60, 0, 40), vel=(0, 0, 0), color="#ffffff", bright=0.35, size=(0.8, 1.6), trail=0.04, kind=0),
    sky="sea",
    world=dict(C_UNLIT="#f4efe6", C_EDGE="#ffffff", KEY=(1.00, 0.92, 0.80), AMB_TOP=(0.15, 0.20, 0.28), AMB_BOT=(0.06, 0.20, 0.23),
               STAR_GAIN=0, FOG_START=62, FOG_SCALE=150, FOG_MAX=0.60, FLOOR_FAR=420, EDGE_GAIN=0.10, EDGE_W=0.05, LIT_ALB=0.5, VEIN=0.30, AMB_REFL=0.6,
               FLOOR=4, FLOOR_Z=-6.5, FLOOR_COL=(0.002, 0.125, 0.185), FLOOR_LINE=(0.008, 0.30, 0.31), FLOOR_F=0.06, WAVE=1.4,
               EXPOSURE=0.95, BLOOM_T=1.3, BLOOM=0.30, VIG=0.30, GLOW_K=4))

# ---------------------------------------------------------------- 10. hearts: they fill up under a giant moon
_m1, _m3 = (68, 73, 76), (69, 73, 76)
MOONLIGHT = [(n, 1) for ch in [_m1] * 8 + [_m3, _m3, (69, 74, 78), (69, 74, 78), (68, 72, 78), (68, 73, 76), (68, 73, 75), (66, 72, 75)] for n in ch]
HEARTS = dict(
    out="Marble_Where_Does_It_Loop_Hearts", song_name="Moonlight Sonata (Beethoven)",
    unit=0.25, voices=[dict(song=MOONLIGHT, path=sway([(1, 3.6, 1.7), (2, 2.4, 0.6), (4, 0.6, 0.7)]), marble=["#ffae12"], mirror=0.0)],
    hop=(3.65, 1.0, 1.15, 1.0), rise=0.15, ref=72, shape=3, tile=(1.95, 1.95, 0.42),
    palette={66: "#ff1744", 68: "#ff1f5a", 69: "#ff2b6e", 72: "#ff3b86", 73: "#ff3f9e", 74: "#ff4bb0", 75: "#ff52b4", 76: "#ff5cc4", 78: "#ff6ad8"},
    glow=0.46, flash=(1.5, 0.14), fill_speed=10.0,
    burst=dict(kind=5, n=5, life=1.0, ring=0.9, speed=3.2, up=6.5, g=2.5, size=0.36, color="#ff2a6a", pale=0.0),
    cam=dict(back=14.5, up=6.0, ahead=9.0, look_up=0.1, fovy=52, sxy=0.55, sz=0.9, follow=0.42, orbit=(0, 0)),
    light=(-0.45, -0.35, 0.82), behind=6, ahead=52,
    particles=dict(n=120, box=(64, 0, 44), vel=(0, 0, 1), color="#ffe6f6", bright=0.6, size=(1.2, 2.8), trail=0.02, kind=0),
    sky="moon",
    world=dict(C_UNLIT="#fff0fa", C_EDGE="#ffffff", KEY=(1.10, 0.94, 0.96), AMB_TOP=(0.22, 0.16, 0.36), AMB_BOT=(0.22, 0.09, 0.24), AMB_REFL=0.7,
               STAR_GAIN=0.5, FOG_START=60, FOG_SCALE=130, FOG_MAX=0.70, FLOOR_FAR=420, EDGE_GAIN=0.55, EDGE_W=0.06, OPACITY=0.50, LIT_ALB=0.55,
               FLOOR=4, FLOOR_Z=-6.5, FLOOR_COL=(0.085, 0.040, 0.20), FLOOR_LINE=(0.15, 0.065, 0.28), FLOOR_F=0.36, WAVE=0.5,
               EXPOSURE=0.98, BLOOM_T=1.2, BLOOM=0.32, VIG=0.30, GLOW_K=4.5))

# ================================================================ round 3 (Dec 31 2026)
# Round 2 on Instagram a day later: gold 135K, stars 24.2K, bloom 22.6K, bubbles 22.1K, hearts 1.7K; ocean had grown to 76K
# while clouds stopped at 22.9K. Only the two that kept growing share bright teal water, flat rectangular bars and a fast,
# driving classic, so these five have all three. Notes checked against Mutopia scores, except Badinerie.
def seq(text, unit=1):
    """'83*2 86 83' -> [(83, 2), (86, 1), (83, 1)]"""
    return [(int(a.split("*")[0]), (int(a.split("*")[1]) if "*" in a else 1) * unit) for a in text.split()]


def teal(**kw):
    """The sea of round 3: open teal water under whatever sky the world has."""
    w = dict(C_UNLIT="#f4efe6", C_EDGE="#ffffff", KEY=(1.00, 0.93, 0.82), AMB_TOP=(0.16, 0.21, 0.28), AMB_BOT=(0.06, 0.20, 0.23), STAR_GAIN=0,
             FOG_START=62, FOG_SCALE=150, FOG_MAX=0.60, FLOOR_FAR=420, EDGE_GAIN=0.10, EDGE_W=0.05, LIT_ALB=0.5, AMB_REFL=0.6,
             FLOOR=4, FLOOR_Z=-6.5, FLOOR_COL=(0.002, 0.130, 0.170), FLOOR_LINE=(0.010, 0.31, 0.30), FLOOR_F=0.06, WAVE=1.3,
             EXPOSURE=0.96, BLOOM_T=1.3, BLOOM=0.30, VIG=0.30, GLOW_K=4)
    w.update(kw)
    return w


_cam3 = dict(back=15.5, up=6.4, ahead=7.5, look_up=-1.0, fovy=52, sxy=0.5, sz=0.9, follow=0.58, orbit=(0, 0))
_dust = dict(n=60, box=(60, 0, 40), vel=(0, 0, 0), color="#ffffff", bright=0.35, size=(0.8, 1.6), trail=0.04, kind=0)

# ---------------------------------------------------------------- 11. diamond: coal turns to diamond
BADINERIE = seq("83*2 86 83  78*2 83 78 74*2 78 74  71*4 66 71 74 71  73 71 73 71 70 73 76 73  74*2 71*2") * 2
DIAMOND = dict(
    out="Marble_Where_Does_It_Loop_Turns_To_Diamond", song_name="Badinerie (Bach)",
    unit=0.1875, voices=[dict(song=BADINERIE, path=sway([(1, 3.8, 2.0), (2, 2.4, 0.5), (3, 0.8, 1.9)]), marble=["#ff5a00"], mirror=0.0)],
    hop=(3.45, 0.80, 1.00, 0.92), rise=0.26, ref=74, shape=0, tile=(2.15, 1.30, 0.46),
    palette=["#cfeeff"], glow=0.10, flash=(1.4, 0.12), fill_speed=13.0,
    burst=dict(kind=4, n=7, life=0.80, ring=1.45, speed=0, up=0, g=0, size=1.15, color="#e8fbff", pale=0.2),
    in_phase=True, cam=_cam3, light=(-0.45, -0.35, 0.82), behind=6, ahead=48, particles=_dust, sky="isles",
    world=teal(BEFORE=1, AFTER=1, BEVEL=0.24, C_UNLIT="#101014", FLOOR_COL=(0.002, 0.150, 0.170), FLOOR_LINE=(0.015, 0.36, 0.32)))

# ---------------------------------------------------------------- 12. gold thief: it drinks the gold and leaves bare stone
CAPRICE24 = seq("69*3 69 69 72 71 69  76*3 64 64 68 66 64  81*3 81 81 82 81 79  77*3 74 74 77 76 74"
                "  79*3 79 79 81 79 77  76*3 72 72 76 74 72  77*3 75 64 76 74 71  69*4 69*4")
THIEF = dict(
    out="Marble_Where_Does_It_Loop_Gold_Thief", song_name="Caprice No. 24 (Paganini)",
    unit=0.1875, voices=[dict(song=CAPRICE24, path=sway([(1, 3.8, 3.4), (2, 2.4, 1.4), (3, 0.8, 0.6)]), marble=["#0c0c12", "#ffae1c"], mirror=-0.8)],
    hop=(3.45, 0.80, 1.00, 0.92), rise=0.26, ref=74, shape=7, tile=(2.15, 1.32, 0.42),
    palette=["#ffa820"], glow=0.06, flash=(0.35, 0.12), fill_speed=0, anim="steal", steal_t=0.20, metal=1.0,
    burst=dict(kind=3, n=9, life=0.40, ring=1.35, speed=0, up=0.9, g=0, size=0.17, color="#ffb82e", pale=0.0, suck=True),
    in_phase=True, cam=_cam3, light=(-0.45, -0.35, 0.82), behind=6, ahead=48, particles=dict(_dust, color="#ffe9b0", bright=0.5), sky="treasure",
    world=teal(C_UNLIT="#77787c", VEIN=0.45, KEY=(1.10, 0.92, 0.72), AMB_TOP=(0.17, 0.20, 0.25), FLOOR_COL=(0.002, 0.125, 0.150), FLOOR_LINE=(0.012, 0.30, 0.27)))

# ---------------------------------------------------------------- 13. paint: white bars burst into colour
FIFTH = seq("67 67 67 63*5  65 65 65 62*5  67 67 67 63 68 68 68 67 75 75 75 72*5  67 67 67 62 68 68 68 67 77 77 77 74*5"
            "  79 79 77 75*4 74 79 79 77 75*4 74 79 79 77 75*4 72*4 79*5")
PAINT = dict(
    out="Marble_Where_Does_It_Loop_Paints_Everything", song_name="Symphony No. 5 (Beethoven)",
    unit=0.15, voices=[dict(song=FIFTH, path=sway([(1, 3.8, 4.4), (2, 2.4, 2.2), (3, 0.8, 1.0)]), marble=["paint"], mirror=0.0)],
    hop=(3.35, 0.74, 0.95, 0.86), rise=0.27, ref=71, shape=7, tile=(2.15, 1.30, 0.42),
    palette=["#ff1f3d", "#ff7a12", "#ffd012", "#1fd65a", "#12c8ff", "#2d5bff", "#a23bff", "#ff3fb4"], glow=0.10, flash=(0.5, 0.12), fill_speed=16.0,
    burst=dict(kind=3, n=11, life=0.62, ring=0.9, speed=6.0, up=5.0, g=16.0, size=0.21, color="tile", pale=0.0),
    in_phase=True, cam=_cam3, light=(-0.45, -0.35, 0.82), behind=6, ahead=48, particles=_dust, sky="rainbow",
    world=teal(BEFORE=4, AFTER=2, C_UNLIT="#f3f1ec"))

# ---------------------------------------------------------------- 14. ice: wooden planks freeze and frost the water
WINTER = seq("79*2 79 79 79 79 79 79  80 72 80 72 80 72 80 72  73*2 73 73 73 73 73 73  79 73 79 73 79 73 79 73"
             "  72*2 72 72 72 72 72 72  77 72 77 72 77 72 77 72  70*2 70 70 70 70 70 70  76 70 76 70 76 70 76 70")
ICE = dict(
    out="Marble_Where_Does_It_Loop_Freezes_Everything", song_name="Winter (Vivaldi)",
    unit=0.1875, voices=[dict(song=WINTER, path=sway([(1, 3.8, 5.2), (2, 2.4, 0.9), (3, 0.8, 2.6)]), marble=["#ff1a4d"], mirror=0.0)],
    hop=(3.45, 0.80, 1.05, 0.92), rise=0.20, ref=74, shape=0, tile=(2.25, 1.22, 0.34),
    palette=["#bfeeff"], glow=0.08, flash=(1.0, 0.12), fill_speed=11.0,
    burst=dict(kind=4, n=6, life=0.80, ring=1.40, speed=0, up=0, g=0, size=0.95, color="#dff8ff", pale=0.3),
    in_phase=True, cam=dict(_cam3, up=6.8, look_up=-1.3), light=(-0.45, -0.35, 0.82), behind=6, ahead=48,
    particles=dict(n=150, box=(60, 0, 40), vel=(0, 0, -1), color="#ffffff", bright=0.9, size=(1.6, 3.6), trail=0.012, kind=0), sky="alps",
    world=teal(BEFORE=2, AFTER=3, FROST=5.6, BEVEL=0.08, FLOOR_Z=-2.3, FLOOR_COL=(0.002, 0.120, 0.150), FLOOR_LINE=(0.010, 0.28, 0.28), WAVE=0.9))

# ---------------------------------------------------------------- 15. jelly: stone turns to wobbling jelly
TOREADORS = seq("81*2 81 81 81 76 74 76  81*2 81 81 81 83 85 83  81*2 81 81 83 81 80 81  83*6 82 83"
                "  86*2 86 86 86 81 79 81  86*2 86 86 86 88 90 88  86*2 86 85 83*2 83 81  80*6 78 80")
TOREADORS = [(m - 12, u) for m, u in TOREADORS]
JELLY = dict(
    out="Marble_Where_Does_It_Loop_Turns_To_Jelly", song_name="Les Toreadors from Carmen (Bizet)",
    unit=0.1875, voices=[dict(song=TOREADORS, path=sway([(1, 3.8, 0.2), (2, 2.4, 3.0), (3, 0.8, 1.4)]), marble=["#ffd21a"], mirror=0.0)],
    hop=(3.45, 0.80, 1.05, 0.92), rise=0.30, ref=69, shape=7, tile=(2.15, 1.32, 0.52),
    palette=["#ff2448", "#ff8a14", "#3fdc2e", "#ff3fa8", "#9a3cff"], glow=0.22, flash=(1.0, 0.13), fill_speed=13.0, anim="jelly",
    burst=dict(kind=3, n=6, life=0.55, ring=1.0, speed=4.5, up=5.0, g=15.0, size=0.15, color="tile", pale=0.25),
    in_phase=True, cam=_cam3, light=(-0.45, -0.35, 0.82), behind=6, ahead=48, particles=dict(_dust, color="#ffe0f0"), sky="candy",
    world=teal(BEFORE=3, AFTER=4, AMB_TOP=(0.20, 0.20, 0.28), FLOOR_COL=(0.002, 0.150, 0.165), FLOOR_LINE=(0.015, 0.36, 0.31), EXPOSURE=1.0))

# ================================================================ round 4 (Dec 31 2026, evening)
# Three hours after posting, round 3 stood at paint 43K, ice 29.7K, diamond 24.5K, thief 23.9K and jelly 19.4K, while the
# three style experiments posted beside them stopped at 1.2-1.7K. Gold (137K), ocean (86K) and paint are still the three
# highest: bright bars that burst into strong colour. So: pale bars, vivid changes, the same teal water and camera.

# ---------------------------------------------------------------- 16. fireworks: every landing launches one (New Year's Eve)
AULD = [(m + 7, u) for m, u in seq("65*3 65 65*2 69*2  67*3 65 67*2 69*2  65*3 65 69*2 72*2  74*6 74*2  72*3 69 69*2 65*2  67*3 65 67*2 69*2  65*3 62 62*2 60*2  65*6 60*2")]
FIREWORKS = dict(
    out="Marble_Where_Does_It_Loop_Fireworks", song_name="Auld Lang Syne (traditional)",
    unit=0.1875, voices=[dict(song=AULD, path=sway([(1, 3.4, 1.0), (2, 2.2, 0.4), (3, 0.7, 2.0)]), marble=["#ffc21a"], mirror=0.0)],
    hop=(3.45, 0.78, 1.10, 0.88), rise=0.30, ref=74, shape=7, tile=(2.15, 1.32, 0.42),
    palette=["#ff2f5e", "#2fb4ff", "#ffc21f", "#b04bff", "#25e39a", "#ff7a1f", "#ff4fc8"], pal_step=2,
    glow=0.62, flash=(1.5, 0.14), fill_speed=13.0, fx=dict(kind="fireworks", life=2.1),
    burst=dict(kind=4, n=5, life=0.70, ring=1.4, speed=0, up=0, g=0, size=0.95, color="#fff0c8", pale=0.3),
    in_phase=True, cam=dict(_cam3, look_up=2.0, up=5.8), light=(-0.45, -0.35, 0.82), behind=6, ahead=40, particles=dict(_dust, color="#ffd9b0"), sky="nye",
    world=teal(C_UNLIT="#fff0ea", C_EDGE="#ffffff", KEY=(0.86, 0.66, 0.62), AMB_TOP=(0.17, 0.15, 0.30), AMB_BOT=(0.16, 0.10, 0.20), EDGE_GAIN=0.45, EDGE_W=0.06, OPACITY=0.62, LIT_ALB=0.55,
               FLOOR_COL=(0.004, 0.105, 0.150), FLOOR_LINE=(0.020, 0.26, 0.27), FLOOR_F=0.16, WAVE=1.0, MIRROR=0.6, STAR_GAIN=0.35, EXPOSURE=1.0, BLOOM_T=1.1, BLOOM=0.40, GLOW_K=5))

# ---------------------------------------------------------------- 17. fruit: white bars turn into slices
CUCARACHA = seq("60 60 60 65*3 69*2 60 60 60 65*3 69*5  65*2 65 64*2 64 62 62 60*5  60 60 60 64*3 67*2 60 60 60 64*3 67*5  72*2 74 72*2 70 69 67 65*5")
CUCARACHA = [(m + 9, u) for m, u in CUCARACHA]
FRUIT = dict(
    out="Marble_Where_Does_It_Loop_Turns_To_Fruit", song_name="La Cucaracha (traditional)",
    unit=0.1875, voices=[dict(song=CUCARACHA, path=sway([(1, 3.8, 2.8), (2, 2.4, 1.9), (3, 0.8, 0.8)]), marble=["#1f5bff"], mirror=0.0)],
    hop=(3.45, 0.80, 1.05, 0.92), rise=0.30, ref=74, shape=7, tile=(2.15, 1.36, 0.46),
    palette=["#ff2436", "#ff8a10", "#7fdc1c", "#ff1f86", "#ffd21a", "#ff5440"], glow=0.10, flash=(0.6, 0.12), fill_speed=17.0,
    burst=dict(kind=3, n=12, life=0.62, ring=0.9, speed=6.0, up=5.2, g=16.0, size=0.20, color="tile", pale=0.08),
    in_phase=True, cam=_cam3, light=(-0.45, -0.35, 0.82), behind=6, ahead=48, particles=_dust, sky="orchard",
    world=teal(BEFORE=4, AFTER=5, C_UNLIT="#f3f1ec", FLOOR_COL=(0.002, 0.140, 0.165), FLOOR_LINE=(0.014, 0.34, 0.30)))

# ---------------------------------------------------------------- 18. molten: white stone turns to lava over the sea
TOCCATA = seq("81 79 81*6  79 77 76 74 73 74*7  69 67 69*4 64 65 61 62*5  69 67 69 65 69 64 69 62 69 61 69 62 69 64 69 65 69 57 69 59 69 61 69 62 69 61 69 62 69 64")
MOLTEN = dict(
    out="Marble_Where_Does_It_Loop_Turns_To_Lava", song_name="Toccata and Fugue in D minor (Bach)",
    unit=0.1875, voices=[dict(song=TOCCATA, path=sway([(1, 3.8, 3.9), (2, 2.4, 2.8), (3, 0.8, 2.2)]), marble=["#12b7ff"], mirror=0.0)],
    hop=(3.45, 0.74, 1.05, 0.86), rise=0.17, ref=69, shape=7, tile=(2.15, 1.32, 0.46),
    palette=["#ff5a0c"], glow=0.55, flash=(1.0, 0.14), fill_speed=13.0, fx=dict(kind="lava", life=2.4),
    in_phase=True, cam=_cam3, light=(-0.45, -0.35, 0.82), behind=6, ahead=48, particles=dict(_dust, color="#ffd9b0", bright=0.45), sky="volcano",
    world=teal(BEFORE=4, AFTER=7, C_UNLIT="#f1ece4", KEY=(1.02, 0.90, 0.76), FLOOR_COL=(0.002, 0.125, 0.155), FLOOR_LINE=(0.012, 0.30, 0.28), GLOW_K=5))

# ---------------------------------------------------------------- 19. shatter: rainbow glass breaks under every landing
SUMMER = seq("86 84 82 81 79 78 76 74 72 70 69 67*5  91 89 87 86 84 82 81 79 77 75 74 72*5  94 93 91 89 87 86 84 82 81 79 77 75*5"
             "  86 84 82 81 79 78 76 74 72 70 69 67*5  74 67 67 67 74 67 67 67 74 67 67 67 74*4")
SHATTER = dict(
    out="Marble_Where_Does_It_Loop_Shatters_Glass", song_name="Summer (Vivaldi)",
    unit=0.15, voices=[dict(song=SUMMER, path=sway([(1, 3.8, 5.0), (2, 2.4, 0.2), (3, 0.8, 1.6)]), marble=["#f4f7ff"], mirror=0.92)],
    hop=(3.40, 0.74, 0.95, 0.86), rise=0.17, ref=79, shape=0, tile=(2.15, 1.26, 0.30),
    palette=["#ff2f6b", "#ff8a1a", "#ffd21a", "#35d95a", "#17c6ff", "#4a62ff", "#b04bff"], pal_step=1, glow=0.10, flash=(1.0, 0.10), fill_speed=0, anim="shatter",
    fx=dict(kind="splash", life=1.8),
    burst=dict(kind=4, n=6, life=0.45, ring=1.3, speed=0, up=0, g=0, size=0.9, color="#ffffff", pale=0.4),
    in_phase=True, cam=_cam3, light=(-0.45, -0.35, 0.82), behind=8, ahead=52, particles=_dust, sky="crystal",
    world=teal(AFTER=6, BEVEL=0.10, EDGE_W=0.055, FLOOR_COL=(0.002, 0.140, 0.180), FLOOR_LINE=(0.012, 0.33, 0.33)))

# ---------------------------------------------------------------- 20. butterflies: every bar flies away
# bars 1, 2, 3, 7 and 9 of the first movement (Mutopia's score), moved from E to C major; a unit is a sixteenth
_a = "76*2 76*2 76*2 74 72 79*6 79 77"
SPRING4 = seq(f"72*2 {_a} {_a} 76*2 77 79 77*2 76*2 74*2 71*2 67*2 72*2  79*2 77 76 77*2 79*2 81*2 79*4 72*2  81*2 79*4 77*2 76*2 74 72 74*2")
BUTTERFLY = dict(
    out="Marble_Where_Does_It_Loop_Butterflies", song_name="Spring (Vivaldi)",
    unit=0.15, voices=[dict(song=SPRING4, path=sway([(1, 3.8, 0.9), (2, 2.4, 3.4), (3, 0.8, 0.3)]), marble=["#ff2f5e"], mirror=0.0)],
    hop=(3.45, 0.80, 1.05, 0.92), rise=0.36, ref=75, shape=7, tile=(2.15, 1.32, 0.40),
    palette=["#ffb43a"], glow=0.10, flash=(0.5, 0.12), fill_speed=7.0, fx=dict(kind="butterflies", life=2.0, n=15, size=0.62,
        colors=["#ff8a10", "#1f8dff", "#ff3f8e", "#ffd21a", "#8a4bff", "#17c98a", "#ff4a2a"]),
    in_phase=True, cam=_cam3, light=(-0.45, -0.35, 0.82), behind=6, ahead=48, particles=dict(_dust, color="#fff6d8", bright=0.5), sky="meadow",
    world=teal(BEFORE=4, AFTER=8, C_UNLIT="#f6f1ea", KEY=(1.04, 0.95, 0.80), FLOOR_COL=(0.002, 0.135, 0.150), FLOOR_LINE=(0.018, 0.33, 0.27)))

EPISODES = {"lava": LAVA, "clouds": CLOUDS, "aurora": AURORA, "synthwave": SYNTHWAVE, "ocean": OCEAN,
            "bubbles": BUBBLES, "stars": STARS, "bloom": BLOOM, "gold": GOLD, "hearts": HEARTS,
            "diamond": DIAMOND, "thief": THIEF, "paint": PAINT, "ice": ICE, "jelly": JELLY,
            "fireworks": FIREWORKS, "fruit": FRUIT, "molten": MOLTEN, "shatter": SHATTER, "butterfly": BUTTERFLY}
