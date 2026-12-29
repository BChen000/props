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

EPISODES = {"lava": LAVA, "clouds": CLOUDS, "aurora": AURORA, "synthwave": SYNTHWAVE, "ocean": OCEAN}
