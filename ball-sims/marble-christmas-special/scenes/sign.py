"""The MERRY CHRISTMAS sign: neon letters on a wooden board with string lights, two stars, snow and hanging ornaments."""
from common import *
from scipy.interpolate import CubicSpline
def arc_(cx, cy, rx, ry, a0, a1, n=22): a = np.radians(np.linspace(a0, a1, n)); return np.c_[cx + rx * np.cos(a), cy + ry * np.sin(a)]
def smooth_(P, n=44): P = np.array(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; return CubicSpline(d, P)(np.linspace(0, d[-1], n))
# letters as strokes: (width, strokes) for a letter one unit tall
GL = {'M': (.86, [[(0, 0), (0, 1)], [(0, 1), (.43, .36)], [(.43, .36), (.86, 1)], [(.86, 1), (.86, 0)]]), 'E': (.58, [[(0, 0), (0, 1)], [(0, 1), (.58, 1)], [(0, .52), (.50, .52)], [(0, 0), (.58, 0)]]),
      'R': (.62, [[(0, 0), (0, 1)], np.r_[[(0, 1.)], arc_(.34, .74, .28, .26, 90, -90), [(0, .48)]], [(.30, .48), (.62, 0)]]), 'Y': (.76, [[(0, 1), (.38, .47)], [(.76, 1), (.38, .47)], [(.38, .47), (.38, 0)]]),
      'C': (.68, [arc_(.40, .5, .40, .5, 47, 313, 34)]), 'H': (.66, [[(0, 0), (0, 1)], [(.66, 0), (.66, 1)], [(0, .52), (.66, .52)]]), 'I': (.0, [[(0, 0), (0, 1)]]),
      'S': (.60, [smooth_([(.57, .83), (.46, .95), (.30, 1), (.13, .95), (.03, .80), (.08, .64), (.30, .53), (.52, .42), (.60, .25), (.50, .06), (.30, 0), (.12, .05), (.0, .19)])]), 'T': (.70, [[(0, 1), (.70, 1)], [(.35, 1), (.35, 0)]]), 'A': (.80, [[(0, 0), (.40, 1)], [(.40, 1), (.80, 0)], [(.14, .33), (.66, .33)]])}
SW, SH, TB_ = 2.98, 1.22, .068        # half width and half height of the board, tube radius
CN = ['red', 'green', 'gold', 'white', 'red', 'green', 'gold', 'red', 'white', 'green', 'gold', 'red', 'white', 'green']; NEON = {'red': (1.15, .022, .030), 'green': (.020, .80, .095), 'gold': (1.05, .50, .035), 'white': (.86, .84, .80)}
up = np.array([0, 0, 1.])
def letters(SC, rt, fh):
    """[(strokes, centre)] for the 14 letters. SC is the sign's centre, rt its right, fh the way away from the viewer."""
    LET = []
    for word, h, z in (('MERRY', .84, .16), ('CHRISTMAS', .725, -.90)):
        gp = .285 * h; w = sum(GL[c][0] for c in word) * h + gp * (len(word) - 1); x = -w / 2
        for c in word:
            cw = GL[c][0] * h; st_ = [SC + np.array([rt * (x + p[0] * h) + up * (z + p[1] * h) - fh * .13 for p in np.asarray(s, float)]) for s in GL[c][1]]; LET.append((st_, SC + rt * (x + cw / 2) + up * (z + h / 2) - fh * .13)); x += cw + gp
    return LET
def sign_mats(m):
    m.mat('neon', (.045, .045, .045), .05, emis=(1.12,) * 3); m.mat('board', lin('#3a2012'), 0, tex=5, p=(.42, 1.6), c2=lin('#24120a'), rough=.6); m.mat('starl', tuple(.055 * np.array(lin('#ffd24a'))), .05, emis=(1.7, .98, .16))
def sign(m, SC, rt, fh, LET):
    """Adds the sign. Returns the glow index of each letter and of the stars; light groups: 1 MERRY, 2 CHRISTMAS, 3 stars."""
    BR = np.stack([rt, fh, up], 1); S_ = lambda a, b, z: SC + rt * a + fh * b + up * z
    for j in range(5): m.box(S_(0, 0, -SH + SH * 2 * (j + .5) / 5), (SW, .07, SH / 5 - .008), 'board', .16, BR, bevel=.02)
    for sx in (-1, 1):
        q = S_(sx * SW * .86, .16, 0); m.tube([(q[0], q[1], -.3), (q[0], q[1], SC[2] + SH + .28)], .11, 'candy', 20, uvs=(1, .85)); mound(m, (q[0], q[1], SC[2] + SH + .34), .17, .17, .12, seed=3 + sx)
    for k in range(4): mound(m, S_(-SW * .75 + k * SW * .5, 0, SH - .015), SW * .27, .13, .13 + .03 * (k % 2), BR, seed=k, power=2.6)
    per = [(-SW + .02, SH - .03), (-SW + .02, -SH + .03), (SW - .02, -SH + .03), (SW - .02, SH - .03)]; kb = 0
    for (a0, z0), (a1, z1) in zip(per[:-1], per[1:]):
        n = int(math.hypot(a1 - a0, z1 - z0) / .235)
        for q in range(n): f = q / n; m.bulb(S_(a0 + (a1 - a0) * f, -.11, z0 + (z1 - z0) * f), XLIGHTS[kb % 4], .036, .035, 1.4, 0); kb += 1
    for k, a in enumerate(np.linspace(-SW * .93, SW * .93, 7)): rr = .17 if k % 2 == 0 else .13; q = S_(a, -.02, -SH - .16 - rr - (.12 if k % 2 else 0)); m.tube([S_(a, -.02, -SH), q + (0, 0, rr)], .009, 'goldm', 6, cap=False); m.sphere(q, rr, ['redm', 'goldm', 'greenm', 'silverm'][k % 4], 26); m.lathe([(rr * .3, 0), (rr * .3, rr * .36), (0, rr * .36)], 'goldm', 14, q + (0, 0, rr * .93), smooth=False)
    gl = [m.glow() for _ in range(len(LET))]; gs = m.glow()
    for i, (st_, c) in enumerate(LET):
        for s in st_: m.tube(s, TB_ if i > 4 else TB_ * 1.08, 'neon', 14, vc=NEON[CN[i]], glow=gl[i])
        m.bulbs.append([*(c - fh * .5), 3.4, *(np.array(NEON[CN[i]]) * .36), 1 if i < 5 else 2])
    for a in (-1, 1): star5(m, S_(a * 2.40, -.16, .60), .36, 'starl', .30, glow=gs, face=-fh); m.bulbs.append([*S_(a * 2.4, -.7, .6), 3.5, .55, .33, .08, 3])
    return gl, gs
