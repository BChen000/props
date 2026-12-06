"""Which key is pressed when: slow single presses first, then quicker runs, the space bar last.
presses() -> list of (key index, start time s, pad centre offset (x, y) in the key, strength)."""
import numpy as np
import settings as C

# key index order follows keys.layout(): row 0 = 0..11, row 1 = 12..22, row 2 = 23..32, row 3 = 33..42, row 4 = 43..47
ORDER = [34, 24, 13, 35, 2, 33, 25, 14, 36, 3, 26, 23, 15, 37, 4, 27, 16, 12, 38, 5, 28, 17, 39, 6,
         29, 18, 40, 7, 30, 19, 41, 8, 31, 20, 42, 9, 32, 21, 10, 22, 11]
FINAL = 45


def presses():
    rng = np.random.default_rng(C.SEED + 3)
    out = []
    t = 0.6
    n = len(ORDER)
    for i, k in enumerate(ORDER):
        off = rng.normal(0, 0.0012, 2)
        out.append((k, t, off, rng.uniform(0.85, 1.1)))
        a = min(i / 22, 1.0)
        t += 0.9 * (1 - a) + 0.3 * a
        if t > C.DURATION - 4.4:
            break
    t = max(t + 0.3, C.DURATION - 3.6)
    out.append((FINAL, t, np.array([0.0, 0.0]), 1.15))
    return out


if __name__ == '__main__':
    P = presses()
    print(len(P), 'presses, last at', round(P[-1][1], 2))
