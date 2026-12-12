"""Settings for the "Where does it loop?" marble Short: one marble hops along a path of floating glass tiles in
space, every landing plays the next note of the song and lights its tile, and the video loops seamlessly.
Every value the video was made with is here; env vars override the few you'd change per episode."""
import os

W, H, FPS = 1080, 1920, 30
if os.environ.get("RES"):
    W, H = (int(v) for v in os.environ["RES"].split("x"))
SPP = int(os.environ.get("SPP", 9))            # samples per pixel (rotated grid)

# ---- song: one (midi, beats) per landing; rests are folded into the hop before them -------------------------
BPM = 128.0
E5, B4, C5, D5, A4, F5, A5, G5 = 76, 71, 72, 74, 69, 77, 81, 79
# Korobeiniki (Russian folk song, 1861), the A section in A minor, two bars per line
SONG = [
    (E5, 1), (B4, .5), (C5, .5), (D5, 1), (C5, .5), (B4, .5),
    (A4, 1), (A4, .5), (C5, .5), (E5, 1), (D5, .5), (C5, .5),
    (B4, 1.5), (C5, .5), (D5, 1), (E5, 1),
    (C5, 1), (A4, 1), (A4, 2.5),                                   # A (rest) | (rest) D
    (D5, 1), (F5, .5), (A5, 1), (G5, .5), (F5, .5),
    (E5, 1.5), (C5, .5), (E5, 1), (D5, .5), (C5, .5),
    (B4, 1), (B4, .5), (C5, .5), (D5, 1), (E5, 1),
    (C5, 1), (A4, 1), (A4, 2),                                     # A (rest) -> loops to E5
]
CHORDS = ["Am", "Am", "E", "Am", "Dm", "Am", "E", "Am"]            # one per bar (4 beats)
PICKUP_BEATS = 0.0

# ---- path -----------------------------------------------------------------------------------------------------
R = 1.0                                         # marble radius
SLAB = (4.6, 2.3, 0.55)                         # tile width (across), depth (along the path), thickness
HOP_D0, HOP_DP = 3.5, 0.78                      # hop length = HOP_D0 * (T / eighth) ** HOP_DP
HOP_H0, HOP_HP = 1.05, 0.90                     # apex above the straight line = HOP_H0 * (T / eighth) ** HOP_HP
PITCH_RISE = 0.42                               # tile height per semitone above A4
SWAY = [(2, 4.2, 0.3), (3, 1.6, 1.9), (5, 0.6, 0.7)]   # (cycles per loop, amplitude, phase) of the sideways wander
DIP, DIP_T = 0.22, 0.10                         # how far a tile sinks when hit, and how fast it springs back

# ---- light-up -------------------------------------------------------------------------------------------------
FILL_SPEED = 15.0                               # colour spreads from the impact point (units/s)
FLASH, FLASH_T = 2.2, 0.13                      # extra glow on impact and its decay
BASE_GLOW = 0.34                                # glow of a lit tile after the flash
# cool candy colours by pitch (sRGB), A4 .. A5, so the gold marble stands out on every tile
PITCH_COLORS = {
    69: "#ff4f9a",   # A  pink
    71: "#e650ff",   # B  magenta
    72: "#4f86ff",   # C  blue
    74: "#2fd0ff",   # D  cyan
    76: "#2ff0b0",   # E  mint
    77: "#8ef05a",   # F  lime
    79: "#c9f24a",   # G  chartreuse
    81: "#ff6ad5",   # A' rose
}
MARBLE = "#ffb21f"                              # glossy gold
UNLIT = "#120f24"                               # smoky glass
EDGE = "#a99bff"                                # thin edge glow of an unlit tile

# ---- camera ---------------------------------------------------------------------------------------------------
CAM_BACK, CAM_UP = 16.5, 4.6                    # behind and above the (smoothed) marble
CAM_LOOK_AHEAD, CAM_LOOK_UP = 8.0, -0.2
CAM_FOVY = 52.0
CAM_SMOOTH_XY, CAM_SMOOTH_Z = 0.45, 0.9         # seconds (gaussian sigma, wrapped around the loop)
CAM_YAW_FOLLOW = 0.55

# ---- space ----------------------------------------------------------------------------------------------------
LIGHT_DIR = (-0.40, -0.45, 0.80)                 # towards the key light (behind the camera, so the shadow falls ahead)
STREAKS = 420
STREAK_TRAIL = 0.11                             # seconds of motion each streak shows
STREAK_DRIFT_LOOPS = 1                          # streak field flows past this many path lengths per loop

OUT = os.environ.get("OUT", "Marble_Where_Does_It_Loop_Korobeiniki")
