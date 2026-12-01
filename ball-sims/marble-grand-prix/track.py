"""The Pop Valley Circuit: centerline, banking and sections of the Marble Pop Grand Prix track.

Units: marble radius R = 1. Page/plan coordinates: x right, z toward the front (camera side), y up.
Heading psi (deg): 0 -> +x, 90 -> +z.  The lap starts at the top of the Pop Tube (lift) and ends at its bottom.
"""
import math
import numpy as np
from scipy.ndimage import gaussian_filter1d

R = 1.0
HALF_W = 3.6          # road half width (wall inner face)
D_MAX = HALF_W - R    # marble center lateral limit
WALL_H = 1.5          # wall height above road
WALL_T = 0.45         # wall thickness
ROAD_T = 0.55         # road slab thickness
DS = 0.25             # sampling step along s

LIFT_XZ = np.array([84.0, -58.0])
LIFT_TOP = 47.0       # road height at the top exit
LIFT_BOT = 1.2        # road height where marbles enter the tube

# kind, length | (radius, angle), drop (positive = down), bank (deg, toward the inside), section
SEGS = [
    ("S", 3.0, 0.0, 0, "tube"),
    ("A", (7.0, 90.0), 0.3, 6, "tube"),
    ("S", 30.0, 1.1, 0, "grid"),
    ("S", 62.0, 6.5, 0, "launch"),
    ("A", (12.0, -180.0), 3.2, 24, "hairpin"),
    ("S", 7.0, 0.5, 0, "esses"),
    ("A", (17.0, 38.0), 1.4, 12, "esses"),
    ("A", (17.0, -76.0), 2.6, 12, "esses"),
    ("A", (17.0, 38.0), 1.4, 12, "esses"),
    ("S", 9.0, 0.8, 0, "esses"),
    ("A", (12.5, 450.0), 15.0, 20, "corkscrew"),
    ("S", 10.0, 0.4, 0, "rainbow"),
    ("A", (20.0, 90.0), 1.4, 14, "rainbow"),
    ("S", "L_RS", "D_RS", 0, "rainbow"),
    ("A", (23.0, 120.0), 1.8, 18, "bowl"),
    ("S", 6.0, 0.2, 0, "chicane"),
    ("A", (9.0, -40.0), 0.5, 10, "chicane"),
    ("A", (9.0, 40.0), 0.5, 10, "chicane"),
    ("S", "L_BS", 1.0, 0, "underpass"),
    ("A", (14.0, 60.0), 0.6, 22, "lastchance"),
    ("S", 6.0, 0.3, 0, "lastchance"),
    ("V", 40.0, None, 0, "summit"),
    ("A", (11.0, 70.0), 1.0, 8, "pitlane"),
    ("S", "L_END", 0.6, 0, "pitlane"),
]

SECTION_NAMES = {
    "tube": "THE POP TUBE", "grid": "START GRID", "launch": "LAUNCH STRAIGHT", "hairpin": "POP HAIRPIN",
    "esses": "JELLYBEAN ESSES", "corkscrew": "THE CORKSCREW", "rainbow": "RAINBOW STRAIGHT", "bowl": "THE BOWL",
    "chicane": "ZIGZAG CHICANE", "underpass": "THE UNDERPASS", "lastchance": "LAST CHANCE",
    "summit": "SUMMIT HILL", "pitlane": "TUBE ENTRY",
}

# summit profile (relative to the height where it starts), over its 40 units: dip, climb, crest, drop
SUMMIT_PROFILE = [(0.0, 0.0), (9.0, -0.12), (11.0, -0.12), (20.0, 0.66), (22.0, 0.75), (27.0, 0.75),
                  (40.0, -2.0)]
FINISH_U = 24.0       # finish line position inside the summit section


def _build(params):
    kinds, lens, kappa, slope, bank, sec = [], [], [], [], [], []
    for kind, a, drop, bk, name in SEGS:
        if kind == "A":
            r, ang = a
            L = r * math.radians(abs(ang))
            k = math.radians(ang) / L
        else:
            L = params[a] if isinstance(a, str) else a
            k = 0.0
        if isinstance(drop, str):
            drop = params[drop]
        n = max(1, int(round(L / DS)))
        for i in range(n):
            kappa.append(k)
            if kind == "V":
                u0, u1 = i * DS, (i + 1) * DS
                slope.append(-(np.interp(u1, *zip(*SUMMIT_PROFILE)) - np.interp(u0, *zip(*SUMMIT_PROFILE))) / DS)
            else:
                slope.append(drop / (n * DS))
            bank.append(bk * (1 if k >= 0 else -1) if k != 0 else 0.0)
            sec.append(name)
    kappa = np.array(kappa)
    slope = np.array(slope)
    bank = np.array(bank, float)
    # smooth curvature (clothoid-like entries), slope and bank; the summit keeps its own shape
    kappa_s = gaussian_filter1d(kappa, 2.5 / DS, mode="nearest")
    is_v = np.array([s == "summit" for s in sec])
    slope_s = gaussian_filter1d(slope, 3.0 / DS, mode="nearest")
    slope_v = gaussian_filter1d(slope, 1.2 / DS, mode="nearest")
    slope_s = np.where(is_v, slope_v, slope_s)
    bank_s = gaussian_filter1d(bank, 3.5 / DS, mode="nearest")
    psi = math.radians(90.0) + np.concatenate([[0], np.cumsum(kappa_s * DS)])
    dx = np.cos(psi[:-1]) * DS
    dz = np.sin(psi[:-1]) * DS
    x = LIFT_XZ[0] + np.concatenate([[0], np.cumsum(dx)])
    z = LIFT_XZ[1] + np.concatenate([[0], np.cumsum(dz)])
    y = LIFT_TOP - np.concatenate([[0], np.cumsum(slope_s * DS)])
    return dict(x=x, y=y, z=z, psi=psi, kappa=np.append(kappa_s, kappa_s[-1]),
                bank=np.radians(np.append(bank_s, bank_s[-1])), sec=sec + [sec[-1]])


def _solve():
    """Picks the two free straight lengths so the lap ends at the tube's foot, and the rainbow drop so it ends at
    LIFT_BOT."""
    p = {"L_RS": 80.0, "L_BS": 60.0, "D_RS": 4.0, "L_END": 8.0}
    for _ in range(6):
        t = _build(p)
        e = np.array([t["x"][-1], t["z"][-1]]) - LIFT_XZ
        J = np.zeros((2, 2))
        for j, k in enumerate(("L_RS", "L_BS")):
            q = dict(p)
            q[k] += 1.0
            tq = _build(q)
            J[:, j] = np.array([tq["x"][-1], tq["z"][-1]]) - LIFT_XZ - e
        step = np.linalg.solve(J, -e)
        p["L_RS"] += step[0]
        p["L_BS"] += step[1]
        t = _build(p)
        p["D_RS"] += t["y"][-1] - LIFT_BOT
    return p, _build(p)


PARAMS, T = _solve()
X, Y, Z = T["x"], T["y"], T["z"]
PSI, KAPPA, BANK, SEC = T["psi"], T["kappa"], T["bank"], T["sec"]
N = len(X)
S = np.arange(N) * DS
LENGTH = S[-1]

# frames: tangent (3D), lateral (banked, pointing left of travel... we use +d toward the curve's +psi side), up
_tan = np.stack([np.gradient(X, DS), np.gradient(Y, DS), np.gradient(Z, DS)], 1)
TAN = _tan / np.linalg.norm(_tan, axis=1, keepdims=True)
_lat0 = np.stack([-np.sin(PSI), np.zeros(N), np.cos(PSI)], 1)        # horizontal, toward increasing psi
_up0 = np.cross(_lat0, TAN)
_up0 /= np.linalg.norm(_up0, axis=1, keepdims=True)
_up0 *= np.sign(_up0[:, 1:2])
# bank: road tilts so its inside edge (toward the curve center) is lower; d > 0 is toward +psi (the curve center
# when kappa > 0)
cb, sb = np.cos(BANK)[:, None], np.sin(BANK)[:, None]
LAT = _lat0 * cb - _up0 * sb
UP = _up0 * cb + _lat0 * sb
CEN = np.stack([X, Y, Z], 1)

SEC_ARR = np.array(SEC)
SEC_START = {}
for i, s_ in enumerate(SEC):
    SEC_START.setdefault(s_, S[i])
GRID_S0 = SEC_START["grid"]
SUMMIT_S0 = SEC_START["summit"]
FINISH_S = SUMMIT_S0 + FINISH_U


def idx(s):
    return np.clip(np.asarray(s) / DS, 0, N - 1.000001)


def interp(arr, s):
    f = idx(s)
    i = np.floor(f).astype(int)
    w = f - i
    if arr.ndim == 1:
        return arr[i] * (1 - w) + arr[i + 1] * w
    return arr[i] * (1 - w)[..., None] + arr[i + 1] * w[..., None]


def point(s, d, h=R):
    """World position of a point at arc length s, lateral offset d, height h above the road."""
    return interp(CEN, s) + np.asarray(d)[..., None] * interp(LAT, s) + np.asarray(h)[..., None] * interp(UP, s)


def section_at(s):
    return SEC[int(idx(s))]


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    print("params", {k: round(v, 2) for k, v in PARAMS.items()})
    print("length", round(LENGTH, 1), "end", X[-1], Y[-1], Z[-1])
    for k, v in SEC_START.items():
        print(f"  {k:11s} s={v:7.1f}  y={np.interp(v, S, Y):5.1f}")
    # clearance check between far-apart parts of the track
    P = CEN[::4]
    sP = S[::4]
    dmin = 1e9
    for i in range(len(P)):
        far = np.abs(sP - sP[i]) > 30
        dd = np.linalg.norm(P[far] - P[i], axis=1)
        j = np.argmin(dd)
        if dd[j] < 12:
            print(f"close: s={sP[i]:.0f} ({SEC[i * 4]}) vs s={sP[far][j]:.0f} dist={dd[j]:.1f} "
                  f"dy={P[i][1] - P[far][j][1]:.1f}")
    fig, ax = plt.subplots(1, 2, figsize=(16, 7))
    sc = ax[0].scatter(X, Z, c=Y, s=2, cmap="viridis")
    for k, v in SEC_START.items():
        i = int(v / DS)
        ax[0].annotate(k, (X[i], Z[i]), fontsize=8)
    ax[0].plot(*LIFT_XZ, "ro")
    ax[0].set_aspect("equal")
    ax[0].invert_yaxis()
    plt.colorbar(sc, ax=ax[0])
    ax[1].plot(S, Y)
    for k, v in SEC_START.items():
        ax[1].axvline(v, color="gray", lw=0.5)
        ax[1].text(v, 48, k, rotation=90, fontsize=7)
    ax[1].axvline(FINISH_S, color="r")
    plt.savefig("track_plan.png", dpi=80)
