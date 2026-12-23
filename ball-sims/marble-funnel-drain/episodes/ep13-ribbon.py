"""Episode 13 of "Last Marble Left" (Marble Pop, Dec 23 2026): 600 marbles whose colours follow the order they pour in
(RAINBOW_ORDER), so the flood is a rainbow ribbon that winds round the hole, on a cream board seen from higher up.
Race: seed 3 of 1-16: the last three drain at 24.10, 25.55 and 26.72 s, with 8 marbles left when the camera reaches the
hole. Run with EPISODE=ep13-ribbon.
"""
SEED = int(os.environ.get("SEED", 3))
SIM["seed"] = SEED
RECORDED_SIM = os.path.join(HERE, "assets", f"drain600_seed{SEED}.npz")
OUT_NAME = os.environ.get("OUT_NAME", "rainbow_ribbon_drain_ep13")
SIM.update(N=600, pour=4.4, RH=2.4)

RAINBOW_COLOURS = True
RAINBOW_ORDER = True
LOOK.update(RH=SIM["RH"], EARLY=(0.88, 0.72, 0.50), LATE=(0.68, 0.50, 0.31), WOOD_SEED=31, PORE=0.15, KI=1.8)

_T3, _T1 = 24.10, 26.72
_CAM = _T3 - 2.91
KEYS = [(0.0, "OPEN"), (1.05, "OPEN"), (2.55, "MAIN"), (6.6, "MAIN"), (7.25, "CLOSE"), (8.65, "CLOSE"), (9.3, "MAIN"),
        (10.2, "MAIN"), (_CAM - 0.6, "MAIN2"), (_CAM, "FINALE"), (_T1 + 0.21, "FINALE"), (_T1 + 1.51, "OPEN")]
SPEED = [(0.0, 0.55), (1.15, 0.55), (1.75, 1.0), (6.6, 1.0), (7.2, 0.45), (8.7, 0.45), (9.3, 1.0), (12.0, 1.0),
         (12.6, 1.3), (_CAM - 1.25, 1.3), (_CAM - 0.55, 0.7), (_T1 + 0.16, 0.7), (_T1 + 0.56, 1.15), (60.0, 1.15)]
T_END = _T1 + 1.51

SHOTS["MAIN"] = dict(T=(0.0, 3.0, 0.0), D=122.0, yaw=0.0, elev=74.0, hf=0.20, kd=0.0)
SHOTS["MAIN2"] = dict(T=(0.0, 0.5, 0.0), D=62.0, yaw=0.0, elev=72.0, hf=0.20, kd=0.0)
THUMB = dict(t=4.65, T=(0.0, -1.5, 0.0), D=112.0, yaw=0.0, elev=72.0, hf=0.20, kd=0.0)
VOLUME_DB = -1.5                               # quieter soundtrack: lands at -14 LUFS
