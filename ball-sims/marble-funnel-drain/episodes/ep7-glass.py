"""Episode 7 of "Last Color Left WINS" (Marble Pop, Dec 2026): 480 glass marbles. Like episode 6, every marble has
its own colour (RAINBOW_COLOURS) and the last marble left wins, but every marble is now tinted glass
(GLASS_MARBLES): you see the wood and the other marbles through them, upside down, and each one throws a soft
shadow with a spot of focused, coloured light in it. GJ asked for "another one like this style but make it glass
marbles" (Dec 14 2026). Run with EPISODE=ep7-glass.

Race: seed 60, from `pick_race.py races 59-74`: 17 marbles left at 17 s and 10 when the camera reaches the hole;
3rd place drains at 22.49 s, 2nd 0.70 s later, and the last two circle the hole alone for 2.67 s before the winner
drops. The finale is timed as in episodes 5 and 6.
"""
SEED = int(os.environ.get("SEED", 60))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_color_left_wins_ep7_glass")

RAINBOW_COLOURS = True
RAINBOW_SEED = int(os.environ.get("RAINBOW_SEED", 2))
GLASS_MARBLES = True
LOOK["RH"] = SIM["RH"]

_T3, _T1 = 22.49, 25.86
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

THUMB = dict(t=8.3, T=(2.5, -21.0, 1.6), D=20.0, yaw=15.0, elev=33.0, hf=0.33, kd=24.0)
VOLUME_DB = -1.1   # this race's soundtrack is quieter: -15.4 LUFS at the shipped -2.5 dB, -14.0 at -1.1
