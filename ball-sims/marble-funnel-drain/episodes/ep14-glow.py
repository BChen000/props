"""Episode 14 of "Last Color Left WINS" (Marble Pop, Dec 25 2026): lights out. Six neon colours, 80 marbles each, glow on a black
board and light it up as they go by (GLOW_MARBLES), seen low and from the side.
Race: seed 231, from `pick_race.py races 230-255`: the last three drain at 22.82, 24.19 and 24.93 s. Run with EPISODE=ep14-glow.
"""
SEED = int(os.environ.get("SEED", 231))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_color_left_wins_ep14_glow")

PLACES = ["NEONPINK", "NEONBLUE", "NEONLIME", "NEONORANGE", "NEONPURPLE", "NEONYELLOW"]        # 1st ... 6th
PALETTE.update(NEONPINK=(1.0, 0.03, 0.42), NEONBLUE=(0.02, 0.30, 1.0), NEONLIME=(0.16, 1.0, 0.04), NEONORANGE=(1.0, 0.20, 0.01),
               NEONPURPLE=(0.36, 0.04, 1.0), NEONYELLOW=(1.0, 0.72, 0.02))
FOURTH_OUT_AT = 13.6
MORE_OUT_AT = [11.6, 9.6]
TEAM_COLOURS = True
TEAM_SEED = int(os.environ.get("TEAM_SEED", 1))
GLOW_MARBLES = True
GLOW.update(emit=3.3, core=3.0, tight=5.5, key=0.14, light=2.6, cap=1.3, near=1.35, far=3.6)
LOOK.update(RH=SIM["RH"], EARLY=(0.16, 0.17, 0.42), LATE=(0.10, 0.10, 0.30), WOOD_SEED=19, PORE=0.25, KA=0.015, SB=0.5, SB2=0.15,
            C3=(0.10, 0.16, 0.36), C4=(0.30, 0.10, 0.28), BLOOM=1.35, WIDE=1.1, EXPO=0.30, F0F=0.035)

_T3, _T1 = 22.82, 24.93
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

SHOTS["OPEN"] = dict(T=(-9.0, 30.5, 1.5), D=26.0, yaw=0.0, elev=46.0, hf=0.27, kd=10.0)
SHOTS["MAIN"] = dict(T=(0.0, 0.0, 0.0), D=112.0, yaw=16.0, elev=57.0, hf=0.20, kd=0.0)
SHOTS["MAIN2"] = dict(T=(0.0, 0.5, 0.0), D=46.0, yaw=-12.0, elev=48.0, hf=0.20, kd=0.0)
SHOTS["CLOSE"] = dict(T=(-0.5, -19.5, 1.6), D=20.0, yaw=0.0, elev=29.5, hf=0.24, kd=20.0)
THUMB = dict(t=8.3, T=(-0.5, -17.5, 1.6), D=22.0, yaw=0.0, elev=38.0, hf=0.30, kd=8.0)
