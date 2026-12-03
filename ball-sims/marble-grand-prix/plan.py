"""The whole video as a timeline: segments, camera shots (with a close / far rhythm), overlay events and the musical grid.
Writes build/plan.json and build/tower.npz.

Segments: tour (opens on the whole course) -> teams -> grid -> lights -> race -> replay -> podium -> girl_out (end card).
Pre-race segments are whole bars of the race music (BAR), so cuts land on the beat and lights out is the downbeat.

Video time v (seconds, 30 fps). Each 3D shot maps output frames to simulation time: sim = sim0 + (frame - v0)/30 * rate.
"""
import json
import math

import numpy as np

import track as T
import marbles as MB
from timing import Race, LAPS
from director import Director, available_cams

FPS = 30
NAME = lambda i: MB.TEAMS[i]["name"]

class TourRace:
    """Race-like view of the pace marble's recon lap for the director."""
    def __init__(self, path="build/tour.npz"):
        z = np.load(path)
        self.z = z
        self.s = z["s"].astype(np.float64)
        self.st = z["st"]
        self.lift = z["lift"].astype(np.float64)
        self.nf = len(self.s)

    def fi(self, t):
        return int(np.clip(round(t * 150), 0, self.nf - 1))


def section_entries(R, m, t0, t1):
    out = {}
    for f in range(R.fi(t0), R.fi(t1)):
        if R.st[f, m] == 1:
            sec = T.section_at(R.s[f, m])
            out.setdefault(sec, f / 150.0)
        elif R.st[f, m] == 3:
            out.setdefault("tube_up", f / 150.0)
    return out


# ---------------------------------------------------------------- musical grid (shared with score.py)
LOFI_BPM = 88.0
LOFI_BAR = 4 * 60 / LOFI_BPM
T_FINAL_LAP = 299.17        # the leader starts lap 16 (sim seconds)
RACE_GO = 1.0
BAR = (T_FINAL_LAP - RACE_GO) / 160.0     # 160 bars from lights out to the final lap (~128.8 BPM)
BEAT = BAR / 4


def build():
    race = Race()
    cams = available_cams()
    D = Director(race, cams)
    v = 0.0
    segs = []
    events = []

    def seg(kind, d, **kw):
        nonlocal v
        s = dict(kind=kind, v0=round(v * FPS), v1=round((v + d) * FPS), **kw)
        segs.append(s)
        v += d
        return s

    # the old opening (her room, 3 lofi bars) is gone: keep its length in the float timeline and shift everything
    # back at the end, so every later segment keeps exactly the frame lengths it had (the rendered parts stay valid)
    OFFSET = 3 * LOFI_BAR
    v = OFFSET
    music0 = v
    # 1. straight to the course: the track tour opens on the far view from the front, fitted to 15 bars --------
    tour = TourRace()
    ent = section_entries(tour, 16, 0.4, 25.0)
    t_tube_up = ent.get("tube_up", 19.0)
    sim_end = t_tube_up + (T.LIFT_TOP - T.LIFT_BOT) / 30.0 - 0.2
    D_t = Director(tour, cams)
    secs = ["tube", "launch", "hairpin", "esses", "corkscrew", "rainbow", "bowl", "chicane", "lastchance", "summit",
            "pitlane"]
    starts = [0.5 if s == "tube" else ent[s] for s in secs] + [sim_end]
    spans = [starts[k + 1] - starts[k] for k in range(len(secs))]
    Vk = [sp / (0.45 if s == "summit" else 0.85) for s, sp in zip(secs, spans)]
    target = 15 * BAR
    Vk = [x * target / sum(Vk) for x in Vk]
    tshots = []
    vcur = v
    slot = 0
    tour_pattern = ("medium", "far", "close", "close", "medium", "close", "far", "close", "close", "medium", "far")
    for k, sec in enumerate(secs):
        rate_k = spans[k] / Vk[k]
        forced = [(starts[k], starts[k + 1], "wide_front")] if sec == "tube" else []
        lens = {"far": (1.4, 3.0), "close": (1.2, 3.0), "medium": (1.4, 3.0)}
        used = [s["cam"] for s in tshots[-3:]]
        sh = D_t.plan_rhythm(round(vcur * FPS), starts[k], starts[k + 1], rate_k, lambda t: (16, [16]), forced=forced,
                             lens=lens, pattern=tour_pattern, slot0=slot, avoid=tuple(used))
        slot += sum(1 for s in sh if s["kind"] == "auto")
        for s in sh:
            s["kind"] = "tour"
        tshots += sh
        vcur = tshots[-1]["v1"] / FPS
    tour_end = round((v + target) * FPS)
    tshots[-1]["v1"] = tour_end
    tshots[0]["static_push"] = True        # the opening: the whole course, slow push-in
    seg("tour", target, shots=tshots, data="tour")
    # 4. teams: one marble per bar -----------------------------------------------------------
    cards = []
    t = v
    for i in range(16):
        cards.append(dict(team=i, t0=t, t1=t + BAR))
        t += BAR
    seg("teams", 16 * BAR, cards=cards)
    # 5. grid + lights: lights on every two beats, out on the downbeat of the race music --------------
    seg("grid", 2 * BAR, shots=[dict(cam="grid_front", tag="_gate", v0=round(v * FPS), v1=round((v + 2 * BAR) * FPS),
                                     sim0=0.0, rate=0.0, kind="grid")], data="race")
    lights = dict(on=[v + BEAT * (2 + 2 * k) for k in range(5)], out=v + 3 * BAR)
    seg("lights", 3 * BAR, shots=[dict(cam="grid_front", tag="_gate", v0=round(v * FPS), v1=round((v + 3 * BAR) * FPS),
                                       sim0=0.0, rate=0.0, kind="lights")], data="race", lights=lights)
    # 6. race --------------------------------------------------------------------------------
    t_go = RACE_GO
    race_end = 344.9
    race_v0 = v
    forced = [(1.0, 3.6, "grid_front"), (316.6, 319.5, "lastchance"), (319.5, 321.6, "finish_headon"),
              (321.6, 324.0, "summit_side"), (324.0, 326.5, "summit_wide"), (326.5, 328.5, "finish_headon"),
              (328.5, 331.0, "summit_side"), (331.0, 333.6, "summit_wide"), (333.6, 336.3, "finish_headon"),
              (336.3, 337.9, "lastchance"), (337.9, 340.6, "summit_side"), (340.6, race_end, "finish_headon")]
    if "lastchance_head" in cams:
        forced[1] = (316.6, 319.5, "lastchance_head")
    forced = [f for f in forced if f[2] in cams]
    ov = race.overtakes(top=4)

    def focus(t):
        o = race.order(t)
        for (te, a, b, p) in ov:
            if te - 3.0 <= t <= te + 1.2 and p <= 4:
                return a, [a, b]
        lead = o[0]
        if 299 < t < 325.5:
            return 3, [3]
        f_ = race.fi(t)
        if race.st[f_, lead] == 2:
            for m_ in o[1:]:
                if race.st[f_, m_] == 1:
                    return m_, [m_]
        g2 = race.gap(t, o[1])
        if g2 > 2.5 and (int(t // 13) % 2 == 1):
            return o[1], [o[1], o[2]]
        return lead, [lead, o[1]]

    rshots = D.plan_rhythm(round(v * FPS), t_go, race_end, 1.0, focus, forced=forced)
    zone = [T.SEC_START["lastchance"] - 25.0, T.FINISH_S + 6.0]
    for s in rshots:
        if s["kind"] == "forced" and s["sim0"] > 300:
            s["zone"] = zone
        s.setdefault("kind", "race")
    seg("race", race_end - t_go, shots=rshots, data="race", sim_go=t_go)

    def vt(simt):
        return race_v0 + (simt - t_go)
    for (tf, i, dtl, b) in race.fastest_laps():
        events.append(dict(kind="fl", t=vt(tf), i=i, dur=6.0))
    # 7. replay of the twist (slow motion) ---------------------------------------------------
    first = "lastchance_head" if "lastchance_head" in cams else "lastchance"
    rep = [(first, 317.4, 319.35, 0.42), ("finish_headon", 319.35, 321.6, 0.42), ("summit_wide", 321.6, 325.7, 0.42)]
    rshots2 = []
    vv = v
    for cam, a, b, rr in rep:
        if cam not in cams:
            continue
        n = round((b - a) / rr * FPS)
        rshots2.append(dict(cam=cam, v0=round(vv * FPS), v1=round(vv * FPS) + n, sim0=a, rate=rr, kind="replay",
                            zone=[T.SEC_START["lastchance"] - 25.0, T.FINISH_S + 6.0]))
        vv += n / FPS
    seg("replay", vv - v, shots=rshots2, data="race")
    # 8. podium + full classification at the side --------------------------------------------
    seg("podium", 8 * BAR, order=race.finish_order())
    # 9. back in her room (end screen) ----------------------------------------------------
    seg("girl_out", 5 * LOFI_BAR, lofi_bars=5)
    off_fr = round(OFFSET * FPS)
    off_t = off_fr / FPS
    for s in segs:
        s["v0"] -= off_fr
        s["v1"] -= off_fr
        for sh in s.get("shots", []):
            sh["v0"] -= off_fr
            sh["v1"] -= off_fr
        for c in s.get("cards", []):
            c["t0"] -= off_t
            c["t1"] -= off_t
        if "lights" in s:
            s["lights"] = dict(on=[x - off_t for x in s["lights"]["on"]], out=s["lights"]["out"] - off_t)
    for e in events:
        e["t"] -= off_t
    plan = dict(segments=segs, vo=[], events=events, total=v - off_t, fps=FPS, race_v0=race_v0 - off_t, t_go=t_go,
                cams=cams, music0=music0 - off_t, bar=BAR, lofi_bar=LOFI_BAR, final_lap=T_FINAL_LAP)
    json.dump(plan, open("build/plan.json", "w"), indent=1, default=float)
    print(f"total {v:.1f} s, race shots {len(rshots)}")
    return plan


def tower_rows(plan):
    """Smoothed tower row positions per race frame (for the tower animation)."""
    race = Race()
    seg = [s for s in plan["segments"] if s["kind"] == "race"][0]
    v0, v1 = seg["v0"], seg["v1"]
    n = v1 - v0
    y = np.zeros((n, 16), np.float32)
    pos = np.zeros((n, 16), np.int16)
    cur = None
    a = 1 - math.exp(-1 / FPS / 0.10)
    for k in range(n):
        t = plan["t_go"] + k / FPS
        o = race.order(t)
        tgt = np.zeros(16)
        for p, m in enumerate(o):
            tgt[m] = p
            pos[k, m] = p + 1
        cur = tgt.copy() if cur is None else cur + (tgt - cur) * a
        y[k] = cur
    gaps = np.zeros((n, 16), np.float32)
    for k in range(0, n, 15):
        t = plan["t_go"] + k / FPS
        for m in range(16):
            gaps[k:k + 15, m] = race.gap(t, m)
    np.savez_compressed("build/tower.npz", y=y, pos=pos, gaps=gaps)


if __name__ == "__main__":
    p = build()
    tower_rows(p)
    for s in p["segments"]:
        print(f"{s['kind']:8s} {s['v0'] / FPS:7.1f} - {s['v1'] / FPS:7.1f}  ({(s['v1'] - s['v0']) / FPS:5.1f} s)"
              + (f"  shots={len(s['shots'])}" if 'shots' in s else ""))
