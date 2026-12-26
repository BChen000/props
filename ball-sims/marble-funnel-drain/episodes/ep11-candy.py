"""Episode 11 of "Last Color Left WINS" (Marble Pop, Dec 23 2026): six candy colours, 80 marbles each, on a pink board.
Race: seed 212, from `pick_race.py races 200-226`: the last three drain at 22.43, 23.29 and 24.32 s, with 16 marbles
left at 17 s and 7 when the camera reaches the hole. Run with EPISODE=ep11-candy.
"""
SEED = int(os.environ.get("SEED", 212))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_color_left_wins_ep11_candy")

PLACES = ["LILAC", "MINT", "BUBBLEGUM", "SKY", "LEMON", "PEACH"]        # 1st ... 6th
FOURTH_OUT_AT = 13.6
MORE_OUT_AT = [11.6, 9.6]
TEAM_COLOURS = True
TEAM_SEED = int(os.environ.get("TEAM_SEED", 24))
LOOK.update(RH=SIM["RH"], EARLY=(0.92, 0.36, 0.50), LATE=(0.76, 0.19, 0.33), WOOD_SEED=11, PORE=0.15,
            C3=(1.2, 1.6, 3.0), C4=(3.0, 1.4, 2.4))

_T3, _T1 = 22.43, 24.32
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

SHOTS["MAIN2"] = dict(T=(0.0, 0.5, 0.0), D=66.0, yaw=0.0, elev=61.0, hf=0.20, kd=0.0)
SHOTS["CLOSE"] = dict(T=(-0.5, -20.0, 1.6), D=20.0, yaw=0.0, elev=31.0, hf=0.24, kd=24.0)
THUMB = dict(t=8.3, T=(-0.5, -18.5, 1.6), D=20.0, yaw=0.0, elev=40.0, hf=0.30, kd=14.0)
