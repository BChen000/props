"""Choreography of the Marble Jukebox: a red coin marble drops into the hub and the machine lights up; then every
note is a marble that leaves the jar, falls through the clear tube into the hub, shoots down the ray of its bar,
drops through the funnel, strikes the bar on the beat, bounces forward into the trough, queues for the lift, rides
it up and rolls back into the jar. build(outdir) writes timeline.json and marbles.npz (pos, vis).
"""
import json
import math
import os

import numpy as np

import scene as S

# ===================================================================== SETTINGS
QUARTER_BPM = 116.0
EIGHTH = 60.0 / QUARTER_BPM / 2
T0 = 2.7                      # first strike
COIN_T = 0.30                 # coin marble appears at the top of the drop tube
TAIL = 3.4                    # seconds after the last strike
DWELL = 0.10                  # time in the hub
V_DROP0, V_RAY0, V_FUN0 = 2.0, 5.0, 6.0
DROP_START = 62.5             # hidden inside the pedestal; visible below the arch (DROP_TOP)
MIN_GAP = 0.13                # releases at least this far apart; the earlier marble waits longer in the hub
BOUNCE_UP, BOUNCE_FWD = 0.42, 0.20
LIFT_V, LIFT_GAP = 17.0, 0.17
RAIL_V = 13.0
JAR_PILE_Y = 75.4
COIN_SRGB = (243, 48, 39)
# ================================================================= END SETTINGS

NOTE_BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def m(name):
    letter, rest, acc = name[0], name[1:], 0
    while rest and rest[0] in "#b":
        acc += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + NOTE_BASE[letter] + acc


def minuet():
    """Minuet in G (Petzold, once credited to Bach), the A section as in marble-stairs-loops/medleys.py."""
    a = [("D5", 1), ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("C5", 0.5), ("D5", 1), ("G4", 1), ("G4", 1),
         ("E5", 1), ("C5", 0.5), ("D5", 0.5), ("E5", 0.5), ("F#5", 0.5), ("G5", 1), ("G4", 1), ("G4", 1),
         ("C5", 1), ("D5", 0.5), ("C5", 0.5), ("B4", 0.5), ("A4", 0.5), ("B4", 1), ("C5", 0.5), ("B4", 0.5),
         ("A4", 0.5), ("G4", 0.5)]
    end1 = [("F#4", 1), ("G4", 0.5), ("A4", 0.5), ("B4", 0.5), ("G4", 0.5), ("A4", 3)]
    end2 = [("A4", 1), ("B4", 0.5), ("A4", 0.5), ("G4", 0.5), ("F#4", 0.5), ("G4", 3)]
    out, b = [], 0
    for name, q in a + end1 + a + end2:
        d = int(round(q * 2))
        out.append((b, m(name), d))
        b += d
    chords = ["G", "G", "C", "G", "C", "G", "D", "D", "G", "G", "C", "G", "C", "G", "D7", "G"]
    return out, chords


CHORD_PCS = {"G": {7, 11, 2}, "C": {0, 4, 7}, "D": {2, 6, 9}, "D7": {2, 6, 9, 0}}


def score():
    """[(beat, midi, kind)] kind: melody | harmony | finale."""
    mel, chords = minuet()
    notes = [(b, p, "melody") for b, p, d in mel]
    for bar in range(8, 16):
        beat = bar * 6
        top = [p for b, p, d in mel if b == beat]
        if not top:
            continue
        top = top[0]
        cands = [p for p in S.PITCHES if p % 12 in CHORD_PCS[chords[bar]] and 3 <= top - p <= 9]
        if bar == 15:
            continue
        if cands:
            notes.append((beat, max(cands), "harmony"))
    last = max(b for b, p, d in mel)
    for p in (71, 74, 79):
        notes.append((last, p, "finale"))
    notes.sort()
    return notes, last


def fall_time(h, v0, g=S.G):
    return (-v0 + math.sqrt(v0 * v0 + 2 * g * h)) / g


def ray_profile(i):
    d = S.ray_dir(i)
    a = S.G * (-d[1]) * 5.0 / 7.0
    s0, s1 = S.HUB_R - 0.8, S.RAY_R - 0.5
    L = s1 - s0
    t = (-V_RAY0 + math.sqrt(V_RAY0 ** 2 + 2 * a * L)) / a
    return d, a, s0, s1, t


def strike_centre(i):
    return np.array([S.bar_x(i), 16.09, S.PATH_Z])


def pre_strike(i):
    hub_y = S.HUB[1]
    t_drop = fall_time(DROP_START - hub_y, V_DROP0)
    d, a, s0, s1, t_ray = ray_profile(i)
    e = S.ray_end(i)
    y_f0 = e[1] - 0.9
    h = y_f0 - strike_centre(i)[1]
    t_f = fall_time(h, V_FUN0)
    v_hit = V_FUN0 + S.G * t_f
    return dict(t_drop=t_drop, t_ray=t_ray, t_fun=0.07, t_fall=t_f, v_hit=v_hit, y_f0=y_f0,
                total=t_drop + DWELL + t_ray + 0.07 + t_f)


def bar_surface_y(i, z):
    """Height of a marble centre resting on bar i at depth z (the bar is tilted toward the camera)."""
    nz, ny = S.BAR_N[2], S.BAR_N[1]
    c0 = np.array([0.0, S.BAR_Y, 0.0]) + S.BAR_N * (S.BAR_T / 2 + S.R)
    along_z, along_y = ny, -nz
    w = (z - c0[2]) / along_z
    return c0[1] + along_y * w, abs(w) <= S.bar_len(i) / 2 + 0.6


def build(outdir, seed=5):
    rng = np.random.default_rng(seed)
    notes, last_beat = score()
    strikes = []
    for beat, pitch, kind in notes:
        i = S.PITCHES.index(pitch)
        strikes.append(dict(t=T0 + beat * EIGHTH, bar=i, pitch=pitch, kind=kind))
    t_end = strikes[-1]["t"] + TAIL
    nf = int(math.ceil(t_end * S.FPS))
    nm = len(strikes) + 1
    pos = np.full((nf, nm, 3), -100.0, np.float32)
    vis = np.zeros((nf, nm), bool)
    ts = np.arange(nf) / S.FPS
    colors = [S.BAR_SRGB[s["bar"]] for s in strikes] + [COIN_SRGB]
    ray_hold = [[] for _ in range(S.NB)]
    impacts = []
    lift_free = 0.0
    landings = []

    # coin marble (last index): drops into the hub and stays there
    hub_y = S.HUB[1]
    t_drop = fall_time(DROP_START - hub_y, V_DROP0)
    ci = nm - 1
    for f, t in enumerate(ts):
        u = t - COIN_T
        if 0 <= u <= t_drop:
            y = DROP_START - (V_DROP0 * u + 0.5 * S.G * u * u)
            if y < S.DROP_TOP + 0.4:
                pos[f, ci] = (0.0, y, S.PATH_Z)
                vis[f, ci] = True
    coin_hub_t = COIN_T + t_drop

    # ray starts: marbles on nearby rays leave the hub at least RAY_GAP apart; an early marble waits in its funnel
    RAY_GAP = 0.27
    want = []
    for s in strikes:
        P = pre_strike(s["bar"])
        want.append(s["t"] - P["t_fall"] - P["t_fun"] - P["t_ray"])
    ray0 = list(want)
    rel = [ray0[k] - DWELL - pre_strike(strikes[k]["bar"])["t_drop"] for k in range(len(strikes))]
    order = sorted(range(len(strikes)), key=lambda k: rel[k])
    for j in range(len(order) - 2, -1, -1):
        ka, kb = order[j], order[j + 1]
        if rel[kb] - rel[ka] < MIN_GAP:
            rel[ka] -= MIN_GAP - (rel[kb] - rel[ka])
    for k, s in enumerate(strikes):
        i = s["bar"]
        P = pre_strike(i)
        T = s["t"]
        t_rel = rel[k]
        t_hub = t_rel + P["t_drop"]
        t_ray0 = ray0[k]
        t_ray1 = t_ray0 + P["t_ray"]
        t_wait0 = t_ray1 + P["t_fun"]
        t_fall0 = T - P["t_fall"]
        s["v0r"] = V_RAY0
        s["t_wait0"] = t_wait0
        d, a, s0, s1, _ = ray_profile(i)
        e = S.ray_end(i)
        ray_hold[i].append((t_ray0, t_ray1))
        v = P["v_hit"]
        vx = rng.uniform(-0.6, 0.6)
        vy, vz = BOUNCE_UP * v, BOUNCE_FWD * v
        c_hit = strike_centre(i)
        t_land = None
        tt = 0.0
        while tt < 3.0:
            tt += 1 / 600
            y = c_hit[1] + vy * tt - 0.5 * S.G * tt * tt
            z = c_hit[2] + vz * tt
            if y < S.TROUGH_RIM + 0.55 and S.TROUGH_Z0 - 0.6 <= z <= S.TROUGH_Z1 + 0.6 and vy - S.G * tt < 0:
                t_land = T + tt
                break
        if t_land is None:
            raise SystemExit(f"note {k}: the bounce misses the trough")
        landings.append((t_land, k))
        s.update(t_rel=t_rel, t_hub=t_hub, t_ray0=t_ray0, t_ray1=t_ray1, t_fall0=t_fall0, t_land=t_land, vx=vx, vy=vy,
                 vz=vz, v_hit=v)
        impacts.append(dict(t=round(t_land, 5), kind="floor", speed=round(float(abs(vy - S.G * (t_land - T))), 3),
                            x=round(float(c_hit[0] + vx * (t_land - T)), 3), z=0.0))

    # the lift queue, in landing order
    lift_t = {}
    for t_land, k in sorted(landings):
        e = max(t_land + 0.45, lift_free)
        lift_t[k] = e
        lift_free = e + LIFT_GAP

    y_lift0, y_lift1 = S.LIFT_Y0 + 3.6, S.RET_A[1]
    t_lift = (y_lift1 - y_lift0) / LIFT_V
    ra = np.array([S.LIFT_X, S.RET_A[1]])
    rb = np.array(S.RET_B, float)
    rail_len = np.linalg.norm(rb - ra)
    t_rail = rail_len / RAIL_V
    rail_dir = (rb - ra) / rail_len
    jvx, jvy = rail_dir[0] * RAIL_V, rail_dir[1] * RAIL_V
    jar_drop = fall_time(S.RET_B[1] - JAR_PILE_Y, -jvy)

    for k, s in enumerate(strikes):
        i = s["bar"]
        P = pre_strike(i)
        d, a, s0, s1, _ = ray_profile(i)
        e = S.ray_end(i)
        c_hit = strike_centre(i)
        T = s["t"]
        L0 = lift_t[k]
        for f, t in enumerate(ts):
            p = None
            if s["t_rel"] <= t < s["t_hub"]:
                u = t - s["t_rel"]
                yy = DROP_START - (V_DROP0 * u + 0.5 * S.G * u * u)
                p = (0.0, yy, S.PATH_Z) if yy < S.DROP_TOP + 0.4 else None
            elif s["t_hub"] <= t < s["t_ray0"]:
                p = (0.0, S.HUB[1], S.PATH_Z)
            elif s["t_ray0"] <= t < s["t_ray1"]:
                u = t - s["t_ray0"]
                ss = s0 + s["v0r"] * u + 0.5 * a * u * u
                q = S.HUB + d * ss
                p = (q[0], q[1], S.PATH_Z)
            elif s["t_ray1"] <= t < s["t_wait0"]:
                u = (t - s["t_ray1"]) / P["t_fun"]
                q = e * (1 - u) + np.array([e[0], P["y_f0"]]) * u
                p = (q[0], q[1], S.PATH_Z)
            elif s["t_wait0"] <= t < s["t_fall0"]:
                p = (e[0], P["y_f0"], S.PATH_Z)
            elif s["t_fall0"] <= t < T:
                u = t - s["t_fall0"]
                p = (c_hit[0], P["y_f0"] - (V_FUN0 * u + 0.5 * S.G * u * u), S.PATH_Z)
            elif T <= t < s["t_land"]:
                u = t - T
                p = (c_hit[0] + s["vx"] * u, c_hit[1] + s["vy"] * u - 0.5 * S.G * u * u, c_hit[2] + s["vz"] * u)
            elif L0 <= t < L0 + t_lift:
                u = t - L0
                p = (S.LIFT_X, y_lift0 + LIFT_V * u, 0.0)
            elif L0 + t_lift <= t < L0 + t_lift + t_rail:
                u = (t - L0 - t_lift) / t_rail
                q = ra * (1 - u) + rb * u
                p = (q[0], q[1], 0.0)
            elif L0 + t_lift + t_rail <= t < L0 + t_lift + t_rail + jar_drop:
                u = t - L0 - t_lift - t_rail
                p = (S.RET_B[0] + jvx * u, S.RET_B[1] + jvy * u - 0.5 * S.G * u * u, 0.0)
            if p is not None:
                pos[f, k] = p
                vis[f, k] = True
        s["t_jar"] = L0 + t_lift + t_rail + jar_drop
        impacts.append(dict(t=round(s["t_jar"], 5), kind="ball", speed=6.0, x=float(S.RET_B[0]), z=0.0))

    tl = dict(fps=S.FPS, n_frames=nf, eighth=EIGHTH, t0=T0, coin_t=COIN_T, coin_hub_t=coin_hub_t,
              finale_t=max(s["t"] for s in strikes), colors=[list(map(int, c)) for c in colors],
              notes=[dict(t=s["t"], bar=s["bar"], pitch=s["pitch"], kind=s["kind"], marble=k)
                     for k, s in enumerate(strikes)],
              ray_hold=ray_hold, impacts=sorted(impacts, key=lambda q: q["t"]), titles=[])
    os.makedirs(outdir, exist_ok=True)
    json.dump(tl, open(os.path.join(outdir, "timeline.json"), "w"))
    np.savez_compressed(os.path.join(outdir, "marbles.npz"), pos=pos, vis=vis)
    return tl, pos, vis


if __name__ == "__main__":
    tl, pos, vis = build(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "tl_test"))
    print(tl["n_frames"], "frames", len(tl["notes"]), "notes", "max on screen", int(vis.sum(1).max()))
    hub_times = sorted(n["t"] for n in tl["notes"])
    print("first strike", tl["notes"][0]["t"], "last", tl["finale_t"])
