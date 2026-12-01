"""From the physics recording to video frames: playback speed (real time while marbles roll, fast-forward while the
table is still, slow motion for the last shot's impact), marble positions per frame (with marbles dropping into
pockets), and the cues for text and sound.

    build(sim) -> dict(pos (frames, n, 3), vis, roll, sim_t, events [(video t, kind, data)], n_frames, colors, names,
                       winner, ...)
"""

import numpy as np

import settings as C
import sim as SIM

DROP_S = 0.2                   # a pocketed marble takes this long to sink out of sight


def roster():
    """Colours and names of the marbles in sim order (pool: the white cue first)."""
    cols = [m[1] for m in C.MARBLES]
    names = [m[0] for m in C.MARBLES]
    if C.GAME == "pool":
        cols = [C.CUE[1]] + cols
        names = [C.CUE[0]] + names
    return cols, names


def speed_profile(simd, ss):
    """Playback speed (sim s per video s) at sim times ss: real time while anything rolls, FAST while the table is
    still, a slow lead-in before each pool shot (for the aim line) and slow motion around the last curling shot's
    first impact."""
    RX, RZ, RS, hz = simd["RX"], simd["RZ"], simd["RS"], simd["hz"]
    v = np.hypot(np.diff(RX, axis=0), np.diff(RZ, axis=0)) * hz
    v = np.where(RS[1:] == 1, v, 0.0).max(1)
    v = np.concatenate([v, [0.0]])
    tr = np.arange(len(v)) / hz
    k = max(1, int(0.25 * hz))
    vs = np.convolve(v, np.ones(k) / k, mode="same")
    act = np.clip((vs - 0.8) / 2.5, 0, 1)
    sp = FASTF(act)
    s = np.interp(ss, tr, sp)
    shots = simd["shots"]
    if C.GAME == "golf":
        for t0 in shots[:, 0]:                         # a beat before every putt
            w = np.clip(1 - np.abs(ss - (t0 - 0.15)) / 0.2, 0, 1)
            s = s * (1 - w) + 0.6 * w
        hole = [r[0] for r in simd["ev"] if r[1] == SIM.EV_POCKET]
        if hole:                                       # slow motion as the winner drops
            w = np.clip(1 - np.abs(ss - hole[0]) / 0.7, 0, 1) ** 0.7
            s = s * (1 - w) + C.SLOWMO * w
    elif C.GAME == "pool":
        for t0 in shots[1:, 0]:                        # slow down while the aim line is shown
            w = np.clip(1 - np.abs(ss - (t0 - 0.2)) / 0.25, 0, 1)
            s = s * (1 - w) + 0.35 * w
    else:
        last = shots[-1, 0]
        hits = [r[0] for r in simd["ev"] if r[1] == SIM.EV_CLACK and r[0] > last]
        if hits:
            th = hits[0]
            w = np.clip(1 - np.abs(ss - th) / 0.45, 0, 1) ** 0.7
            s = s * (1 - w) + C.SLOWMO * w
    return s


def FASTF(act):
    return C.FAST + (1.0 - C.FAST) * act


def curling_cues(simd, v_of, names):
    """Lead changes, knock-aways and the final ranking for the curling game."""
    ev = []
    story = SIM.curling_story(simd)
    shots = simd["shots"]
    RX, RZ, RS, hz = simd["RX"], simd["RZ"], simd["RS"], simd["hz"]
    v = np.hypot(np.diff(RX, axis=0), np.diff(RZ, axis=0)) * hz
    vmax = np.where(RS[1:] == 1, v, 0.0).max(1)
    prev_leader, prev_d = None, None
    for k, (t, i, leader, d) in enumerate(story):
        t_shot = shots[k, 0]
        # the new leader is announced once everything has nearly stopped (well before it is completely still)
        a = int((t_shot + 0.4) * hz)
        slow = np.nonzero(vmax[a:int(t * hz)] < 3.0)[0]
        t_lead = (a + slow[0]) / hz if len(slow) else t
        if k == len(story) - 1:
            ev.append((v_of(t_shot), "last_shot", names[i]))
        ev.append((v_of(t_shot), "shot", (names[i], i)))
        if prev_leader is not None and np.isfinite(prev_d[prev_leader]) and d[prev_leader] > prev_d[prev_leader] + 2.0:
            hits = [r for r in simd["ev"] if r[1] == SIM.EV_CLACK and t_shot < r[0] <= t
                    and prev_leader in (int(r[5]), int(r[6]))]
            th = hits[0][0] if hits else t
            ev.append((v_of(th) + 0.15, "knock", (names[prev_leader], prev_leader)))
        if leader != prev_leader:
            ev.append((v_of(t_lead), "lead", (names[leader], leader)))
        prev_leader, prev_d = leader, d
    return ev, story


def pool_cues(simd, v_of, names):
    ev = []
    for t, i, ux, uz, v in simd["shots"]:
        ev.append((v_of(t), "shot", (float(ux), float(uz), float(v))))
    outs = SIM.pots(simd)
    for t, i, k in outs:
        ev.append((v_of(t), "out", names[i]))
    for r in simd["ev"]:
        if r[1] == SIM.EV_POCKET and int(r[5]) == 0:
            ev.append((v_of(r[0]), "scratch", None))
    return ev, outs


def build(simd, log=print):
    cols, names = roster()
    n = len(names)
    RX, RZ, RS, hz = simd["RX"], simd["RZ"], simd["RS"], simd["hz"]
    t_end_sim = (len(RX) - 1) / hz
    ss = np.arange(0.0, t_end_sim, 1.0 / 600.0)
    sp = speed_profile(simd, ss)
    # the intro: the first FIRST_SHOT sim seconds are stretched over INTRO_S video seconds
    sp = np.where(ss < C.FIRST_SHOT - 0.15, C.FIRST_SHOT / C.INTRO_S, sp)
    vt = np.concatenate([[0.0], np.cumsum(np.diff(ss) / (0.5 * (sp[1:] + sp[:-1])))])
    t_game = float(simd["marks"][-1][0])
    v_game = float(np.interp(t_game, ss, vt))

    def v_of(s):
        return float(np.interp(s, ss, vt))

    tail = (1.5 if C.GAME == "curling" else 0.9) + C.HOLD_S      # measuring (curling) and the winner card
    n_frames = int((v_game + tail) * C.FPS)
    ft = np.arange(n_frames) / C.FPS
    st = np.interp(ft, vt, ss)
    st = np.where(ft > v_game, t_game + (ft - v_game) * 0.25, st)  # creep on slowly at the end (nothing moves)
    st = np.minimum(st, t_end_sim)
    tr = np.arange(len(RX)) / hz
    k = np.clip(np.round(st * hz).astype(int), 0, len(RX) - 1)
    pos = np.zeros((n_frames, n, 3))
    vis = np.zeros((n_frames, n), bool)
    roll = np.zeros((n_frames, n), bool)
    y0 = C.FELT_Y + C.R
    pk = np.array(C.POCKETS, float).reshape(-1, 2)
    drops = {}                                             # marble -> list of (t, pocket)
    for r in simd["ev"]:
        if r[1] == SIM.EV_POCKET:
            drops.setdefault(int(r[5]), []).append((float(r[0]), int(r[6])))
    for i in range(n):
        pos[:, i, 0] = np.interp(st, tr, RX[:, i])
        pos[:, i, 2] = np.interp(st, tr, RZ[:, i])
        pos[:, i, 1] = y0
        s_ = RS[k, i]
        vis[:, i] = s_ == 1
        roll[:, i] = s_ == 1
        for td, kp in drops.get(i, []):                   # sink into the pocket: slide to its centre and drop
            j = np.nonzero((st >= td) & (st < td + DROP_S))[0]
            if len(j) == 0:
                continue
            u = (st[j] - td) / DROP_S
            e = np.array([np.interp(td, tr, RX[:, i]), np.interp(td, tr, RZ[:, i])])
            c = pk[kp]
            pos[j, i, 0] = e[0] + (c[0] - e[0]) * np.minimum(1, u * 1.6)
            pos[j, i, 2] = e[1] + (c[1] - e[1]) * np.minimum(1, u * 1.6)
            pos[j, i, 1] = y0 - 3.2 * u * u
            vis[j, i] = True
    ev = []
    if C.GAME == "golf":
        for t, i, ux, uz, v in simd["shots"]:
            ev.append((v_of(t), "shot", (names[int(i)], int(i))))
        for t, i, d in SIM.near_holes(simd):
            ev.append((v_of(t), "near", (names[i], i)))
        hole = [r for r in simd["ev"] if r[1] == SIM.EV_POCKET]
        th, wi = float(hole[0][0]), int(hole[0][5])
        winner = names[wi]
        ev.append((v_of(th), "hole", (winner, wi)))
        ev.append((v_of(th) + 0.75, "winner", winner))
        extra = dict(holed_by=winner)
    elif C.GAME == "curling":
        cues, story = curling_cues(simd, v_of, names)
        ev += cues
        d_end = story[-1][3]
        rank = [int(j) for j in np.argsort(d_end) if np.isfinite(d_end[j])]
        winner = names[rank[0]]
        ev.append((v_game + 0.15, "measure", [(names[j], j, float(d_end[j])) for j in rank]))
        ev.append((v_game + 1.5, "winner", winner))
        extra = dict(rank=rank, dist=[float(x) for x in d_end], story=[(float(a), b, c) for a, b, c, _ in story])
    else:
        cues, outs = pool_cues(simd, v_of, names)
        ev += cues
        alive = [i for i in range(1, n) if RS[-1, i] == 1]
        winner = names[alive[0]] if alive else names[outs[-1][1]]
        t_last = v_of(outs[-1][0]) if outs else v_game
        ev.append((max(t_last + 0.7, v_game + 0.1), "winner", winner))
        extra = dict(outs=[(float(a), names[b]) for a, b, _ in outs])
    for r in simd["ev"]:
        t = float(r[0])
        if r[1] == SIM.EV_CLACK:
            ev.append((v_of(t), "clack", (float(r[2]), float(r[3]), float(r[4]))))
        elif r[1] == SIM.EV_RAIL:
            ev.append((v_of(t), "rail", (float(r[2]), float(r[3]), float(r[4]))))
        elif r[1] == SIM.EV_POCKET:
            ev.append((v_of(t), "pocket", (float(r[2]), float(r[3]), float(r[4]))))
    ev.sort(key=lambda e: e[0])
    log(f"timeline: sim 0-{t_game:.1f} s -> {n_frames} frames ({n_frames / C.FPS:.2f} s); winner {winner}")
    return dict(pos=pos, vis=vis, roll=roll, sim_t=st, events=ev, n_frames=n_frames, colors=cols, names=names,
                winner=winner, v_game=v_game, **extra)
