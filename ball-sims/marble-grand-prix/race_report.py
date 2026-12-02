import numpy as np
import track as T
from timing import Race
import marbles as MB
r = Race()
code = lambda i: MB.TEAMS[i]["code"]
name = lambda i: MB.TEAMS[i]["name"]
ev = r.ev
def sec(s): return T.section_at(s)
# lap leader table
lt = r.lap_times()
first = {}
for i, l in lt.items():
    for (L, t) in l:
        first.setdefault(L, []).append((t, i))
for L in sorted(first):
    xs = sorted(first[L])
    print(f"lap {L:2d} done t={xs[0][0]:6.1f}  " + " ".join(f"{code(i)}+{t - xs[0][0]:.1f}" for t, i in xs[:5]))
print("overtakes (top6):")
for t, a, b, p in r.overtakes():
    f = r.fi(t)
    print(f"  t={t:6.1f} lap {r.leader_lap(t):2d} {code(a)} passes {code(b)} for P{p} at {sec(r.s[f, a])}")
print("hops of top-6 marbles:")
for e in ev[ev[:, 1] == 5]:
    t, i = e[0], int(e[2])
    o = r.order(t)
    if i in o[:5]:
        print(f"  t={t:6.1f} {code(i)} P{o.index(i) + 1} loses {100 * (1 - e[4]):.0f}% at {sec(e[5])}")
k = ev[ev[:, 1] == 3][0]
print("kick", k)
s, u = r.s[:, 3], r.u[:, 3]
f0 = int(k[0] * 150)
for f in range(f0, f0 + 150 * 6, 30):
    print(f"   GLD t={f / 150:.2f} s={s[f] - T.SUMMIT_S0:6.2f} u={u[f]:6.2f}")
print("finish times", [(code(i), round(r.fin_t[i], 2)) for i in r.finish_order()])
