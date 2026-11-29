"""The table-games soundtrack, from the physics events and the channel's sound kit (../battle-audio, synthesized,
seeded; adapted from ../marble-spin-dish/audio.py): marbles rolling on felt (soft noise through low resonances,
following their speed), glassy clacks when they touch, wooden knocks off the rails, a quiet suspense pulse under
the game, and the game cues. Curling: a whoosh as each shot rolls in, a bright chord for every new leader, an impact
for a knock-away, a riser for the last shot and the measuring ring, then the brass fanfare with claps and a happy
loop. Pool: the cue strike, a hollow plonk and a falling two-note bell for every marble that drops, a low bwomp for
a scratch, then the same win. Golf: a putt tick, a falling "aww" for every near miss, a plonk and a rising run when
the winner drops.
"""
import os
import sys

import numpy as np
import scipy.signal as sig

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "battle-audio"))
import battle_audio as ba

import settings as C

RES = [(380, 2.0, 0.5), (900, 2.0, 1.0), (2100, 2.5, 0.35)]
LEAD_CHORD = [(76, 79, 84), (77, 81, 84), (79, 83, 86), (81, 84, 88)]


def build(tl, out_wav, log=print):
    ba.reset_rng(C.SOUND_SEED)
    SR = ba.SR
    nf = tl["n_frames"]
    dur = nf / C.FPS + 0.3
    n = int(dur * SR)
    L, Rr = np.zeros(n), np.zeros(n)
    ev = tl["events"]
    t_win = next(t for t, k, _ in ev if k == "winner")
    t_hot = next((t for t, k, _ in ev if k in ("last_shot",)), None)
    if t_hot is None:                                   # pool: the pulse gets hotter for the final two
        outs = [t for t, k, _ in ev if k == "out"]
        t_hot = outs[-2] if len(outs) >= 2 else t_win - 4
    pulse = ba.suspense_music(t_win, 128)
    gain = np.interp(np.arange(len(pulse)) / SR, [0, t_hot - 0.5, t_hot, t_win - 0.3, t_win],
                     [0.22, 0.22, 0.32, 0.38, 0.0])
    ba.add_st(L, Rr, pulse * gain, 0.0)
    ba.add_st(L, Rr, ba.pop(0.45, 700), 0.05)
    lead_k = 0
    for t, k, v in ev:
        if k == "clack":
            sp, x, z = v
            g = min(1.0, sp / 30.0) ** 1.1 * 0.55
            f = np.random.default_rng(int(t * 1000) + 3).uniform(3100, 3900)
            ba.add_st(L, Rr, ba.clack(g, f), t, 1.0, np.clip(x / 16, -0.8, 0.8))
        elif k == "rail":
            sp, x, z = v
            y = ba.bandpass(ba.noise(0.06), 500, 1700) * ba.env_ad(int(0.06 * SR), 0.0005, 0.014)
            y += np.sin(2 * np.pi * 620 * np.arange(int(0.06 * SR)) / SR) * ba.env_ad(int(0.06 * SR), 0.0008, 0.025)
            ba.add_st(L, Rr, y, t, min(1.0, sp / 28.0) * 0.38, np.clip(x / 16, -0.8, 0.8))
        elif k == "shot" and C.GAME == "golf":
            ba.add_st(L, Rr, ba.clack(0.45, 2700), t, 1.0)
            ba.add_st(L, Rr, ba.whoosh(0.35, 0.12, 400, 2400), t)
        elif k == "near":
            aww = ba.sweep_sine(620, 330, 0.45, 2) * ba.env_ad(int(0.45 * SR), 0.01, 0.2)
            ba.add_st(L, Rr, aww, t + 0.05, 0.22)
            ba.add_st(L, Rr, ba.whoosh(0.3, 0.2, 600, 4500), t - 0.1)
        elif k == "hole":
            plonk = ba.sweep_sine(240, 120, 0.3, 4) * ba.env_ad(int(0.3 * SR), 0.002, 0.1)
            ba.add_st(L, Rr, plonk, t, 0.6)
            for q in range(4):
                ba.add_st(L, Rr, ba.clack(0.2 / (q + 1), 2200 - 200 * q), t + 0.06 + 0.07 * q, 1.0)
            for q, m in enumerate((72, 76, 79, 84, 88)):
                ba.add_st(L, Rr, ba.note("tri", m, 0.22, 0.28), t + 0.12 + 0.06 * q)
        elif k == "shot":
            if C.GAME == "curling":
                ba.add_st(L, Rr, ba.whoosh(0.5, 0.22, 300, 2600), t - 0.1)
            else:
                ux, uz, sp = v
                ba.add_st(L, Rr, ba.clack(min(1.0, sp / 40.0) * 0.8 + 0.2, 2600), t, 1.0)
                ba.add_st(L, Rr, ba.tick(0.25, 1800), t)
        elif k == "lead":
            notes = LEAD_CHORD[lead_k % len(LEAD_CHORD)]
            lead_k += 1
            for q, m in enumerate(notes):
                ba.add_st(L, Rr, ba.note("tri", m, 0.35, 0.22), t + 0.035 * q)
            ba.add_st(L, Rr, ba.ding(0.18, 2093.0, 0.7), t + 0.1)
        elif k == "knock":
            ba.add_st(L, Rr, ba.hit_sfx(False, 0.45), t - 0.15)
            ba.add_st(L, Rr, ba.whoosh(0.3, 0.25, 600, 5000), t - 0.1)
        elif k == "last_shot":
            ba.add_st(L, Rr, ba.riser(1.0, 0.16), t - 1.0)
            ba.add_st(L, Rr, ba.ding(0.3, 1568.0, 0.8), t)
        elif k == "measure":
            ba.add_st(L, Rr, ba.riser(1.3, 0.2, 300, 4200), t)
        elif k == "pocket":
            plonk = ba.sweep_sine(210, 120, 0.25, 4) * ba.env_ad(int(0.25 * SR), 0.002, 0.08)
            ba.add_st(L, Rr, plonk, t, 0.5)
            for q in range(3):
                ba.add_st(L, Rr, ba.clack(0.16 / (q + 1), 2300 - 250 * q), t + 0.05 + 0.06 * q, 1.0)
        elif k == "out":
            ba.add_st(L, Rr, ba.note("tri", 74, 0.12, 0.35), t + 0.05)
            ba.add_st(L, Rr, ba.note("tri", 67, 0.22, 0.35), t + 0.17)
        elif k == "scratch":
            ba.add_st(L, Rr, ba.sweep_sine(180, 70, 0.4, 2) * ba.env_ad(int(0.4 * SR), 0.004, 0.18), t + 0.05, 0.45)
        elif k == "winner":
            ba.add_st(L, Rr, ba.brass_fanfare(1.0), t, 0.9)
            ba.add_st(L, Rr, ba.crash(0.45, 1.6), t + 0.32)
            for q in range(6):
                ba.add_st(L, Rr, ba.clap(0.35), t + 0.5 + q * 0.18, 1.0, -0.3 + 0.12 * q)
            tail = dur - (t + 1.6)
            if tail > 0.3:
                ol = ba.outro_loop(tail, 118)
                ol *= np.minimum(1.0, np.arange(len(ol)) / (0.4 * SR))
                ba.add_st(L, Rr, ol, t + 1.6, 0.45)
    # rolling on felt, following the marbles' speed
    pos = tl["pos"]
    sp = np.linalg.norm(np.gradient(pos[:, :, [0, 2]], axis=0), axis=-1) * C.FPS
    w = np.where(tl["roll"], np.clip(sp / 30.0, 0, 1.5) ** 1.2, 0.0)
    pan = np.clip(pos[:, :, 0] / 16.0, -1, 1)
    lw, rw = (w * (1 - pan) / 2).sum(1), (w * (1 + pan) / 2).sum(1)
    tf = (np.arange(nf) + 0.5) / C.FPS
    ts = np.arange(n) / SR
    nz = ba.noise(dur)[:n]
    bank = np.zeros(n)
    for f, q, g in RES:
        b, a = sig.iirpeak(f / (SR / 2), q)
        bank += g * sig.lfilter(b, a, nz)
    L += 0.05 * bank * np.sqrt(np.interp(ts, tf, lw) + 1e-9)
    Rr += 0.05 * bank * np.sqrt(np.interp(ts, tf, rw) + 1e-9)
    ba.master_and_write(L, Rr, out_wav, limit=0.46)
    log("soundtrack written")
