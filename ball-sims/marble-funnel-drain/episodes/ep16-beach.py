"""Episode 16 of "Last Marble Left WINS" (Marble Pop, Dec 25 2026): 480 beach balls, every one its own colour with white panels
(BEACH_BALLS), that visibly turn as they roll, on a turquoise board. The camera walks round the swirl during the push-in.
Race: seed 246, from `pick_race.py races 230-255`: the last three drain at 20.14, 21.60 and 22.37 s. Run with EPISODE=ep16-beach.
"""
SEED = int(os.environ.get("SEED", 246))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_beach_ball_left_wins_ep16")

RAINBOW_COLOURS = True
RAINBOW_SEED = 3
BEACH_BALLS = True
LOOK.update(RH=SIM["RH"], EARLY=(0.05, 0.52, 0.60), LATE=(0.02, 0.36, 0.46), WOOD_SEED=37, PORE=0.12, KI=2.2, KA=1.05)

_T3, _T1 = 20.14, 22.37
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

SHOTS["MAIN"] = dict(T=(0.0, 1.0, 0.0), D=112.0, yaw=-30.0, elev=58.0, hf=0.20, kd=0.0)
SHOTS["MAIN2"] = dict(T=(0.0, 0.5, 0.0), D=56.0, yaw=60.0, elev=52.0, hf=0.20, kd=0.0)
SHOTS["CLOSE"] = dict(T=(0.0, -19.5, 1.6), D=17.0, yaw=0.0, elev=32.0, hf=0.25, kd=18.0)
SHOTS["FINALE"] = dict(T=(0.0, 0.0, -0.2), D=17.0, yaw=80.0, elev=38.0, hf=0.27, kd=12.0)
THUMB = dict(t=8.3, T=(0.0, -18.5, 1.6), D=17.0, yaw=0.0, elev=40.0, hf=0.30, kd=10.0)
VOLUME_DB = -1.5                               # quieter soundtrack: lands at -14 LUFS
