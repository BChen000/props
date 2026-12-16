"""Helpers for building rooms.

    python3 tools.py info ROOM...          # when the gold marble leaves, its path, where the crowd is (after `make_video.py sim`)
    python3 tools.py camera [ROOM...]      # the camera's fastest turns and jumps, to catch jerks before rendering
    python3 tools.py seeds ROOM FROM TO    # tries seeds two at a time and prints when the gold marble leaves
"""
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import levels
import make_video as M


def info(n):
    L = levels.get(n); C = M.Camera(L); h, p = C.raw, M.load_pos(L); z = p[..., 2]
    print(n, "leaves", C.t_exit, "length %.2f" % C.length())
    print("  gold", " ".join("%d:(%.1f,%.1f,%.1f)" % (i / 30, *h[i]) for i in range(0, int(C.length() * 30), 30)))
    print("  crowd (alive, lowest 5 %, median z)", " ".join("%d:%d/%.1f/%.1f" % (i // 30, np.isfinite(z[i]).sum(), *np.nanpercentile(z[i], [5, 50])) for i in range(30, int(C.length() * 30), 90) if np.isfinite(z[i]).any()))
    if C.big is not None: print("  giant", " ".join("%.1f:(%.1f,%.1f,%.1f)" % (i / 30, *C.big[i]) for i in range(270, int(C.length() * 30), 30)))


def camera(n):
    L = levels.get(n); C = M.Camera(L); P, F, U = map(np.array, zip(*(C.at(i / 30) for i in range(int(C.length() * 30)))))
    a = lambda V: np.degrees(np.arccos(np.clip((V[1:] * V[:-1]).sum(1), -1, 1)))
    top = lambda q: " ".join("%.1fs:%.2f" % (i / 30, q[i]) for i in sorted(np.argsort(q)[::-1][:60:15]))
    print("%-9s %5.1f s | turn deg/frame %s | move m/frame %s | jerk deg %s" % (n, C.length(), top(a(F)), top(np.linalg.norm(np.diff(P, axis=0), axis=1)), top(57.3 * np.linalg.norm(np.diff(F, 2, axis=0), axis=1))))


def one_seed(job):
    n, s = job; L = levels.get(n); L.seed = s; L.name = "%s_seed%d" % (n, s); M.step_sim(L, quiet=True); C = M.Camera(L)
    fastest = np.linalg.norm(np.diff(C.raw, axis=0), axis=1).max(); shutil.rmtree(M.D(L)); return n, s, C.t_exit, round(float(fastest), 2)


if __name__ == "__main__":
    M.compile_all(); cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "seeds":
        with ProcessPoolExecutor(2) as ex:
            for r in ex.map(one_seed, [(args[0], s) for s in range(int(args[1]), int(args[2]))]): print("%s seed %d: leaves at %s s, fastest %.2f m a frame" % r, flush=True)
    else:
        for n in args or levels.ORDER: (info if cmd == "info" else camera)(n)
