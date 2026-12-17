"""Episode 9 of "Last Marble Left WINS" (Marble Pop, Dec 2026): one gold marble. 479 marbles wear one colour and a
single one is solid gold, so everyone watches the same marble the whole way: will it be the last one left? Made for
GJ's "make 3 more" (Dec 15 2026). Run with EPISODE=ep9-gold.

Race: seed 169, the best of seeds 85-190 for this idea: the marble that drains last is number 0, the very first one
through the opening shot, so the gold marble leads the flood on frame 1 and is the last one out. The last three drain
at 22.25, 23.00 and 24.10 s, 0.76 and 1.10 s apart, with 16 marbles left at 17 s and 8 when the camera reaches the
hole. The opening plays slower so the gold marble is seen, and the close-up follows it (follow=) along the near edge
of the swirl from 8.9 to 10.4 s.
"""
SEED = int(os.environ.get("SEED", 169))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_marble_wins_ep9_gold")

CROWD = tuple(float(v) for v in os.environ.get("CROWD", "0.17,0.012,0.52").split(","))
GOLD_ONE = dict(place=1, crowd=CROWD, vary=0.12, halo=(0.22, 1.7))
LOOK["RH"] = SIM["RH"]

SHOTS["OPEN"].update(T=(-11.0, 31.0, 1.5))
SHOTS["CLOSE"].update(follow=(0.0, 2.2, 0.6), D=21.0, elev=36.0, hf=0.27, kd=16.0)

_T3, _T1 = 22.25, 24.10
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (8.2, "MAIN"), (8.9, "CLOSE"), (10.4, "CLOSE"), (11.1, "MAIN"),
        (11.9, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.32), (0.62, 0.32), (1.15, 0.6), (1.75, 1.0), (3.2, 1.15), (7.8, 1.15), (8.8, 0.42), (10.35, 0.42), (11.0, 1.0),
         (12.6, 1.0), (13.2, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

THUMB = dict(t=9.35, T=(-7.0, -18.2, 1.2), D=17.5, yaw=10.0, elev=36.0, hf=0.30, kd=15.0)

SPLIT_AT = 350                                     # the slow close-up (frames 300-410) shared by both workers
