"""Headless checks of the HQ board's physics (no picture, no sound):

  python3 sim_test.py spots     where marbles from each drop spot end up (bins 1-9), dropped one at a time
  python3 sim_test.py crowd     a busy board: rain-sized bursts and many viewers at once; counts kicks, pass-throughs,
                                pops and the slowest drop-to-bin time
"""
import os
import random
import sys
import time
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("MARBLE_DROP_RAIN_EVERY_MIN", "0")
os.environ.setdefault("MARBLE_DROP_IDLE_S", "1e9")
import marble_drop as md  # noqa: E402
import marble_drop_hq as hq  # noqa: E402
import board as B  # noqa: E402


class Quiet:
    def play_s(self, *a, **k):
        pass


def make():
    random.seed(int(os.environ.get("SEED", "1")))
    g = hq.GameHQ(Quiet())
    g.landed_log = []
    orig = g._land

    def land(m):
        orig(m)
        g.landed_log.append((m.id, m.spot, m.bucket, g.t - m.born, m.kicks))
    g._land = land
    return g


def spots(n=int(os.environ.get("N", "300"))):
    for spot in [int(x) for x in os.environ.get("SPOTS", "1,2,3,5").split(",")]:
        g = make()
        for i in range(n):
            g.pending.append((None, "house", "red", spot, "house"))
            for _ in range(18):                    # one every 0.6 s: they barely meet
                g.update()
        for _ in range(300):
            g.update()
        c = Counter(b for _, _, b, _, _ in g.landed_log)
        tot = sum(c.values())
        times = sorted(t for *_, t, _ in g.landed_log)
        print(f"spot {spot}: " + " ".join(f"{100 * c[k] / tot:4.1f}" for k in range(B.BINS))
              + f"  (% in bins 1-9 of {tot}; median {times[len(times) // 2]:.1f} s to a bin, "
              f"slowest {times[-1]:.1f} s, kicks {sum(k for *_, k in g.landed_log)})")


def crowd(seconds=600):
    g = make()
    start = time.time()
    pops = 0
    orig_remove = g._remove
    removed = []

    def remove(m):
        removed.append((m.id, m.landed is None))
        orig_remove(m)
    g._remove = remove
    for f in range(int(seconds * 30)):
        t = f / 30
        if f % 900 == 0:                           # a MARBLE RAIN every 30 s
            for i in range(30):
                g.pending.append((None, "house", "blue", random.randint(1, 9), "house"))
        if random.random() < 0.08:                 # a viewer every ~0.4 s, often the same spot
            g.pending.append(("v", f"u{f}", "red", random.choice([None, 1, 5, 9, 9, 3]), "player"))
        g.update()
    pops = sum(1 for _, never in removed if never)
    times = sorted(t for *_, t, _ in g.landed_log)
    kicks = sum(k for *_, k in g.landed_log)
    print(f"crowd: {len(g.landed_log)} landed, {pops} popped or lost before a bin, {kicks} kicks, "
          f"median {times[len(times) // 2]:.1f} s to a bin, slowest {times[-1]:.1f} s, "
          f"{len(g.marbles)} on the board at the end; {time.time() - start:.0f} s of CPU for {seconds} s")


if __name__ == "__main__":
    {"spots": spots, "crowd": crowd}[sys.argv[1]]()
