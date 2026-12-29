"""Episode 15 (Marble Pop, Dec 25 2026): one infected marble. 479 marbles are pearl white, the first one through the shot
is toxic green, and every touch passes it on (INFECT). By the finale one healthy marble is left among the last seven, and it
gets away. Seen from straight above on a purple board.
Race: seed 245, from `pick_race.py races 230-255`: the last three drain at 21.34, 22.65 and 24.06 s. The infection (which marble
starts, rate, incubation, seed) was searched for one the last marble survives: 24 % are infected at 8 s, 60 % at 12 s, 85 % at 17 s. Run with EPISODE=ep15-infected.
"""
SEED = int(os.environ.get("SEED", 245))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "one_marble_infects_them_all_ep15")

RAINBOW_COLOURS = True                          # one winner, no teams (the colours come from INFECT)
INFECT = dict(zero=0, seed=4, incubate=0.8, rate=1.5, healthy="rainbow", infected=(0.08, 1.0, 0.02), fade=0.22)
GLOW.update(emit=2.6, core=2.2, tight=5.0, key=1.0, light=1.6, cap=0.9, near=1.35, far=3.6)
LOOK.update(RH=SIM["RH"], EARLY=(0.090, 0.040, 0.34), LATE=(0.045, 0.018, 0.20), WOOD_SEED=29, PORE=0.2, KI=1.7, BLOOM=1.1, WIDE=0.9)

_T3, _T1 = 21.34, 24.06
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

SPEED[0:2] = [(0.0, 0.40), (1.0, 0.40)]          # time to notice the green one
SHOTS["MAIN"] = dict(T=(0.0, 3.0, 0.0), D=122.0, yaw=0.0, elev=84.0, hf=0.20, kd=0.0)
SHOTS["MAIN2"] = dict(T=(0.0, 0.5, 0.0), D=46.0, yaw=0.0, elev=80.0, hf=0.20, kd=0.0)
SHOTS["FINALE"] = dict(T=(0.0, 0.0, -0.2), D=19.0, yaw=0.0, elev=62.0, hf=0.27, kd=10.0)
THUMB = dict(t=8.6, T=(0.0, 0.0, 0.0), D=66.0, yaw=0.0, elev=76.0, hf=0.20, kd=0.0)
VOLUME_DB = -1.3                               # lands at -14 LUFS
