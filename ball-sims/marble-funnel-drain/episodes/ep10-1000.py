"""Episode 10 of "Last Marble Left" (Marble Pop, Dec 17 2026): 1,000 marbles in 1,000 colours. Episode 6 (480 shiny
marbles, every one its own colour) reached 184K views, and GJ asked for "another variation of this style": the same
shiny marbles, wood and camera moves with about twice the marbles. Run with EPISODE=ep10-1000.

Race: seed 3, the best of 1-18: the last three marbles drain 1.50 and 1.54 s apart, with 22 marbles left when the
camera reaches the hole.

1,000 marbles don't fit on the 480-marble board, so the walls, the flood and the wide shots are about 1.4 times
bigger (WORLD and GRID follow), and the hole is 2.7 instead of 2.2: that drains 1,000 marbles in the time 480 took.
Its sims and renders go to build/ep10-1000/.
"""
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build", "ep10-1000"))
SEED = int(os.environ.get("SEED", 3))
SIM.update(N=1000, T=30.0, seed=SEED, pour=4.2, sx0=-18.0, sx1=18.0, sy0=72.5, sy1=75.5, RH=2.7,
           BA=33.0, BB=64.0, BYC=16.0, BRC=19.0)
WORLD = (-62.0, -92.0, 124.0, 188.0)
GRID = (-45.0, -60.0, 90.0, 165.0)
RECORDED_SIM = os.path.join(HERE, "assets", f"drain1000_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_marble_wins_ep10_1000")

RAINBOW_COLOURS = True
RAINBOW_SEED = int(os.environ.get("RAINBOW_SEED", 3))
LOOK["RH"] = SIM["RH"]

SHOTS["OPEN"] = dict(T=(-15.0, 50.5, 1.5), D=24.0, yaw=0.0, elev=56.0, hf=0.27, kd=12.0)
SHOTS["MAIN"] = dict(T=(0.0, 1.0, 0.0), D=178.0, yaw=0.0, elev=66.0, hf=0.20, kd=0.0)
SHOTS["MAIN2"] = dict(T=(0.0, 0.5, 0.0), D=96.0, yaw=0.0, elev=63.0, hf=0.20, kd=0.0)
SHOTS["CLOSE"] = dict(T=(0.0, -26.5, 1.6), D=20.0, yaw=0.0, elev=29.0, hf=0.24, kd=28.0)

_T3, _T1 = 20.79, 23.83
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (7.0, "MAIN"), (7.65, "CLOSE"), (9.05, "CLOSE"), (9.7, "MAIN"),
        (10.6, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (7.0, 1.0), (7.6, 0.45), (9.1, 0.45), (9.7, 1.0), (12.4, 1.0),
         (13.0, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

SPLIT_AT = int(os.environ.get("SPLIT_AT", 335))

THUMB = dict(t=8.3, T=(1.5, -27.0, 1.6), D=21.0, yaw=15.0, elev=33.0, hf=0.33, kd=24.0)
