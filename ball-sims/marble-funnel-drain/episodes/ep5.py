"""Episode 5 of "Last Color Left WINS" (Marble Pop, Nov 2026): Red vs Green, two Christmas teams of 240, so the
whole race is a head-to-head duel. Run with EPISODE=ep5.

Race: seed 44, picked from seeds 31-62 with `pick_race.py races` (it passes all three checks): the last three marbles
drain at 23.16, 24.49 and 26.13 s, 1.33 and 1.64 s apart, with 20 marbles left at 17 s and 10 when the camera
reaches the hole. With two PLACES, the runner-up's colour is out when its last marble drops, and the winner's
last marble is the last one on the board.
The finale is timed as in episode 1: the camera reaches the hole 2.91 s before 3rd-last drops and holds until
0.21 s after the winner drops.
TEAM_SEED 2 was picked out of 40 with `pick_race.py teams`: 10/10 marbles left at 17 s, 5/5 when the camera reaches
the hole, and the last nine marbles alternate R R G R G R G R G.
"""
SEED = int(os.environ.get("SEED", 44))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "last_color_left_wins_ep5")

PLACES = ["GREEN", "RED"]                      # 1st = last marble into the hole, 2nd = the other team's last marble
TEAM_COLOURS = True
TEAM_SEED = int(os.environ.get("TEAM_SEED", 2))
LOOK["RH"] = SIM["RH"]                         # the hole drawn at its physics size

_T3, _T1 = 23.16, 26.13                        # 3rd-last and last drain (sim s) of seed 44
_CAM = _T3 - 2.91
SHOTS["CLOSE"] = dict(T=(-0.5, -20.6, 1.6), D=20.0, yaw=0.0, elev=29.0, hf=0.24, kd=28.0)
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

THUMB = dict(t=8.3, T=(2.5, -21.0, 1.6), D=20.0, yaw=15.0, elev=33.0, hf=0.33, kd=24.0)
VOLUME_DB = -1.8                               # this race's soundtrack is quieter; lands at -14.0 LUFS like episode 2
