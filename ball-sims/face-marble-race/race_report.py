"""A plain-text report of the race in build/race.npz, for picking seeds, timing the edit and writing the copy:
running order every 5 s, every lead change, every jet stream (and whether it gained places), the finish with gaps.

    python3 race_report.py           prints it and writes build/race_report.txt
"""
import os

import numpy as np

import settings as C
import faces as F


def report(race=None, names=None):
    race = race or dict(np.load(os.path.join(C.BUILD, "race.npz")))
    names = names or [n for n, _ in F.load(64)]
    s, fin, jet = race["s"], race["finish"], race["jet"]
    fps = C.FPS
    n = len(s)
    lines = [f"seed {C.SEED}, track {C.TRACK_SEED}, {len(names)} racers, finish line at {C.TRACK_LEN:.0f}", ""]
    lines.append("running order every 5 s")
    for k in range(0, n, 5 * fps):
        o = np.argsort(-s[k], kind="stable")
        gap = s[k, o[0]] - s[k, o[1]]
        lines.append(f"  {k / fps:5.1f}s  " + " > ".join(names[i] for i in o) + f"   (lead {gap:.1f} units)")
    lines.append("")
    lines.append("lead changes (from 3 s until the winner crosses)")
    lead = np.argmax(s, axis=1)
    count = 0
    for k in range(3 * fps + 1, min(n, int(fin.min() * fps))):
        if lead[k] != lead[k - 1]:
            count += 1
            lines.append(f"  {k / fps:5.2f}s  {names[lead[k]]} passes {names[lead[k - 1]]}")
    lines.append(f"  total {count}")
    lines.append("")
    lines.append("jet streams (places gained by the end of the push)")
    for k in range(1, n):
        for i in np.where((jet[k] > 0) & (jet[k - 1] <= 0))[0]:
            k1 = min(n - 1, k + int(C.JET_LEN * fps))
            p0 = int(np.sum(s[k] > s[k, i])) + 1
            p1 = int(np.sum(s[k1] > s[k1, i])) + 1
            lines.append(f"  {k / fps:5.2f}s  {names[i]:<12} P{p0} -> P{p1}")
    lines.append("")
    lines.append("finish")
    o = np.argsort(fin)
    for r, i in enumerate(o):
        tail = f"{fin[i]:.2f}s" if r == 0 else f"+{fin[i] - fin[o[0]]:.2f}s"
        lines.append(f"  {r + 1}. {names[i]:<12} {tail}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    txt = report()
    os.makedirs(C.BUILD, exist_ok=True)
    open(os.path.join(C.BUILD, "race_report.txt"), "w").write(txt)
    print(txt)
