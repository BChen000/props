"""Episode 12 of "Last Color Left WINS" (Marble Pop, Dec 23 2026): four metals, gold, blue titanium, rose gold and
silver, 120 marbles each (METAL_MARBLES), on a deep emerald board, spiralling the other way (MIRROR) and seen from an angle.
Race: seed 209, from `pick_race.py races 200-226`: the last three drain at 24.09, 24.98 and 25.95 s, with 26 marbles
left at 17 s and 10 when the camera reaches the hole. Run with EPISODE=ep12-metal.
"""
SEED = int(os.environ.get("SEED", 209))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_metal_left_wins_ep12")

PLACES = ["GOLD", "TITANIUM", "ROSE", "SILVER"]
TEAM_COLOURS = True
TEAM_SEED = int(os.environ.get("TEAM_SEED", 17))
METAL_MARBLES = True
MIRROR = True
LOOK.update(RH=SIM["RH"], EARLY=(0.016, 0.150, 0.095), LATE=(0.005, 0.055, 0.036), WOOD_SEED=23, PORE=0.2, F0F=0.035,
            EXPO=0.28)

_T3, _T1 = 24.09, 25.95
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

SHOTS["OPEN"] = dict(T=(9.0, 30.5, 1.5), D=24.0, yaw=0.0, elev=56.0, hf=0.27, kd=12.0)
SHOTS["MAIN"] = dict(T=(0.0, 1.0, 0.0), D=112.0, yaw=-24.0, elev=60.0, hf=0.20, kd=0.0)
SHOTS["MAIN2"] = dict(T=(0.0, 0.5, 0.0), D=62.0, yaw=-24.0, elev=56.0, hf=0.20, kd=0.0)
SHOTS["CLOSE"] = dict(T=(0.5, -20.0, 1.6), D=20.0, yaw=0.0, elev=30.0, hf=0.24, kd=22.0)
SHOTS["FINALE"] = dict(T=(0.0, 0.0, -0.2), D=18.0, yaw=-20.0, elev=42.0, hf=0.27, kd=14.0)
THUMB = dict(t=8.3, T=(0.5, -19.5, 1.6), D=20.0, yaw=0.0, elev=36.0, hf=0.30, kd=16.0)
VOLUME_DB = -1.5                               # quieter soundtrack: lands at -14 LUFS
