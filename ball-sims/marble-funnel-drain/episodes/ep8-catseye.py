"""Episode 8 of "Last Marble Left WINS" (Marble Pop, Dec 2026): 480 cat's-eye marbles. Like episode 7 every marble is
glass and has its own colour, but the glass is clear now and the colour is a cat's eye in its centre (CATS_EYE): four
or six twisted blades, in one colour or two, that tumble as the marble rolls and that the glass magnifies. GJ asked
for "another with cats eye marble in the center" (Dec 15 2026). Run with EPISODE=ep8-catseye.

Race: seed 77, from `pick_race.py races 61-84`: the last three marbles drain at 22.74, 23.83 and 24.90 s, 1.09 and
1.07 s apart, with 18 marbles left at 17 s and 7 when the camera reaches the hole. The finale is timed as in
episodes 5 to 7.
"""
SEED = int(os.environ.get("SEED", 77))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_marble_wins_ep8_catseye")

RAINBOW_COLOURS = True
RAINBOW_SEED = int(os.environ.get("RAINBOW_SEED", 3))
GLASS_MARBLES = True
CATS_EYE = True
GLASS.update(shadow=0.62, caustic=0.9, scatter=0.0)
LOOK["RH"] = SIM["RH"]
LOOK.update(EARLY=(0.56, 0.31, 0.145), LATE=(0.31, 0.145, 0.06), PORE=0.15)   # a honey-oak board, lighter than episode 7's
SHOTS["CLOSE"].update(kd=15.0)                     # more in focus, so the cat's eyes read

_T3, _T1 = 22.74, 24.90
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

THUMB = dict(t=8.3, T=(2.0, -17.6, 1.2), D=17.5, yaw=15.0, elev=36.0, hf=0.30, kd=15.0)
