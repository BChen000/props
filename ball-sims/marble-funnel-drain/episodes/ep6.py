"""Episode 6 of "Last Color Left WINS" (Marble Pop, Dec 2026): 480 colours. Every marble has its own colour
(RAINBOW_COLOURS), so the whole board is a rainbow confetti of hundreds of shades and the last marble left wins.
GJ asked for the 136K-view format "but dont just have a few colors but make like 100s of different colors".
Run with EPISODE=ep6.

Race: seed 46, the best of `pick_race.py races 45-58`: the last three marbles drain at 21.45, 22.74 and 24.13 s,
1.29 and 1.40 s apart, with 15 marbles left at 17 s and 10 when the camera reaches the hole. The four place
marbles still chime as they drop (4th, 3rd, 2nd, winner). The finale is timed as in episode 5.
"""
SEED = int(os.environ.get("SEED", 46))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_color_left_wins_ep6_rainbow")

RAINBOW_COLOURS = True
RAINBOW_SEED = int(os.environ.get("RAINBOW_SEED", 1))
LOOK["RH"] = SIM["RH"]

_T3, _T1 = 21.45, 24.13
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

THUMB = dict(t=8.3, T=(2.5, -21.0, 1.6), D=20.0, yaw=15.0, elev=33.0, hf=0.33, kd=24.0)
