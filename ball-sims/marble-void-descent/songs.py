"""The tunes, one per room, written note by note (all public domain, plus an original run for the thirty doors).
Each function returns notes: (seconds from the room's start, midi, seconds, velocity, instrument, pan)."""
import math

N = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
CH = dict(C=(48, 52, 55), G=(43, 47, 50, 55), G7=(43, 53, 55, 59), Am=(45, 52, 57, 60), F=(41, 48, 53, 57), Em=(40, 47, 52, 55), Dm=(38, 50, 53, 57), D7=(38, 50, 54, 60),
          D=(38, 50, 54, 57), Bm=(35, 47, 50, 54), A7=(45, 49, 52, 55), Gj=(43, 59, 62, 66), Dj=(38, 57, 61, 66), E7=(40, 50, 56, 59))


def m(s):
    return 12 * (int(s[-1]) + 1) + N[s[0]] + s.count("#") - s.count("b")


def gymnopedie(bpm=72.0, bars=8, box="box", t0=0.0, mel_gain=1.0, drop=False):
    beat = 60 / bpm; out = []
    for b in range(bars):
        ch = CH["Gj"] if b % 2 == 0 else CH["Dj"]; t = t0 + 3 * b * beat
        out.append((t, ch[0], 3 * beat + 0.4, 0.9, "bass", 0))
        for i, q in enumerate(ch[1:]):
            out += [(t + beat + 0.012 * i, q, 2 * beat + 0.8, 0.42, "pad", 0), (t + beat + 0.012 * i, q, 2.2, 0.36, box, (-0.3, 0, 0.3)[i])]
    mel = [(2, 1, 78), (2, 2, 81), (3, 0, 79), (3, 1, 78), (3, 2, 73), (4, 0, 71), (4, 1, 73), (4, 2, 74), (5, 0, 69), (6, 0, 66), (8, 1, 78), (8, 2, 81), (9, 0, 79), (9, 1, 78), (9, 2, 73)]
    for b, q, p in mel:
        if b < bars: out += [(t0 + (3 * b + q) * beat, p, 2.6, 1.0 * mel_gain, box, 0.08), (t0 + (3 * b + q) * beat, p + 12, 1.5, 0.18 * mel_gain, box, -0.15)]
    return out


def bach(t0, t1, bpm=92.0):
    """Prelude in C, The Well-Tempered Clavier (1722)."""
    bars = ["C4 E4 G4 C5 E5", "C4 D4 A4 D5 F5", "B3 D4 G4 D5 F5", "C4 E4 G4 C5 E5", "C4 E4 A4 E5 A5", "C4 D4 F#4 A4 D5", "B3 D4 G4 D5 G5", "B3 C4 E4 G4 C5", "A3 C4 E4 G4 C5", "D3 A3 D4 F#4 C5", "G3 B3 D4 G4 B4"]
    q = 60 / bpm / 4; out = []
    for b, row in enumerate(bars):
        c = [m(x) for x in row.split()]
        for h in range(2):
            for i, k in enumerate((0, 1, 2, 3, 4, 2, 3, 4)):
                t = t0 + (16 * b + 8 * h + i) * q
                if t < t1: out.append((t, c[k], 1.6 if k > 1 else 2.4, (0.85, 0.7, 0.62, 0.66, 0.8, 0.55, 0.6, 0.66)[i], "harp", (k - 2) * 0.22)); out.append((t, c[k] + 12, 1.2, 0.30 if k > 1 else 0.0, "box", (k - 2) * 0.22))
        t = t0 + 16 * b * q
        if t < t1 - 1: out += [(t, c[0] - 12, 16 * q + 0.3, 0.8, "bass", 0)] + [(t, p, 16 * q + 0.6, 0.30, "pad", 0) for p in c[1:4]]
    return out


def canon(t0, beat=1.0):
    """Pachelbel's Canon (about 1690), moved to C: a chord every `beat` seconds; a voice joins every time round."""
    ch = ["C", "G", "Am", "Em", "F", "C", "F", "G"]; out = []
    l1 = [76, 74, 72, 71, 69, 67, 69, 71]; l2 = [84, 83, 81, 79, 77, 76, 77, 74]
    l3 = [84, 88, 91, 89, 88, 84, 88, 86, 84, 81, 84, 79, 77, 81, 79, 77]
    l4 = [88, 84, 79, 84, 86, 83, 79, 83, 84, 81, 76, 81, 83, 79, 76, 79, 81, 77, 72, 77, 79, 76, 72, 76, 81, 77, 72, 77, 83, 79, 74, 79]
    roots = [48, 43, 45, 40, 41, 36, 41, 43]
    for c in range(3):
        for i in range(8):
            t = t0 + (8 * c + i) * beat
            if 8 * c + i >= 18: continue
            out.append((t, roots[i], beat + 0.2, 0.9, "bass", 0))
            tri = CH[ch[i]][-3:]
            for k, p in enumerate(tri): out += [(t, p + 12 if p < 52 else p, beat + 0.5, 0.26 + 0.1 * c, "pad", 0), (t + beat / 2, p + 12, 0.5, 0.40, "pizz", 0.3 * (k - 1)), (t + (0.25 if k else 0) * beat, p + 12, 0.5, 0.34, "pizz", 0.3 * (k - 1))]
            out.append((t, l1[i], 1.4 * beat, 0.8 if c == 0 else 0.35, "box", -0.2))
            if c == 1:
                out += [(t, l2[i], 1.2 * beat, 0.55, "box", 0.25)] + [(t + k * beat / 2, l3[2 * i + k], 0.9, 0.85, "harp", 0.1) for k in range(2)] + [(t, 0, 0.3, 0.5, "kick", 0), (t + beat / 2, 0, 0.1, 0.30, "shaker", 0.2)]
            if c == 2 or c == 1 and i >= 0: out += [(t + k * beat / 4, l4[(4 * i + k) % 32], 0.5, 0.30 if c == 1 else 0.6, "glock", 0.35 * math.sin(k + i)) for k in range(4)]
    return out


def surprise(t0, e=0.4):
    """Haydn, "Surprise" Symphony (1791), the Andante: eighth notes of `e` seconds, so a pad is hit on every other note."""
    C4, D4, E4, F4, G4, B3, G3, C5, Fs = 60, 62, 64, 65, 67, 59, 55, 72, 66
    p = [C4, C4, E4, E4, G4, G4, E4, 0, F4, F4, D4, D4, B3, B3, G3, 0, C4, C4, E4, E4, G4, G4, E4, 0, C5, C5, Fs, Fs, G4, 0, 0, 0]
    ch = ["C", "C", "C", "C", "G7", "G7", "G7", "G7", "C", "C", "C", "C", "D7", "D7", "G", "G"]
    out = []
    for r in range(2):
        for i, n in enumerate(p):
            t = t0 + (32 * r + i) * e
            if t > t0 + 34 * e: break
            if n: out += [(t, n + 12, 0.5, 0.95, "pizz", 0.0), (t, n + 24, 0.5, 0.45, "marimba", 0.15)]
            if i % 2 == 0: out.append((t, CH[ch[(i // 2) % 16]][0], 0.4, 0.85, "pizzbass", 0))
            else: out += [(t, q + 12 if q < 55 else q, 0.3, 0.30, "pizz", 0.35) for q in CH[ch[(i // 2) % 16]][1:]]
            if i % 2: out.append((t, 0, 0.1, 0.28, "shaker", -0.2))
        t = t0 + (32 * r + 28) * e          # the surprise
        if r == 0: out += [(t, q, 1.4, 1.2, "strings", 0) for q in (43, 55, 59, 62, 67, 71, 74, 79)] + [(t, 0, 0.8, 1.2, "timp", 0), (t, 0, 1.5, 0.7, "crash", 0)]
    return out, lambda t: CH[ch[int(max(0, (t - t0) / e / 2)) % 16]]


def sugarplum(t0, t1, s=0.2):
    """Tchaikovsky, Dance of the Sugar Plum Fairy (1892), on a celesta; `s` seconds a sixteenth."""
    ph = [(0, "G5"), (1, "E5"), (2, "G5"), (4, "F#5"), (6, "D#5"), (8, "E5"), (10, "D5"), (11, "D5"), (12, "D5"), (14, "C#5"), (15, "C#5"), (16, "C#5"), (18, "C5"), (19, "C5"), (20, "C5"), (22, "B4"), (24, "C5"), (26, "B4")]
    out = []
    bassl = [(0, 40, (52, 55, 59)), (4, 35, (51, 57, 59)), (8, 40, (52, 55, 59)), (12, 38, (52, 55, 59)), (16, 37, (52, 55, 57)), (20, 45, (52, 57, 60)), (24, 35, (51, 57, 60)), (28, 40, (52, 55, 59))]
    end = 0
    for r in range(4):
        o = t0 + 32 * r * s
        if o > t1 - 2: break
        for b, n in ph:
            t = o + b * s
            if t < t1: out += [(t, m(n) + 12, 1.1, 0.9, "celesta", 0.1), (t, m(n), 0.9, 0.35, "celesta", -0.1)]
        for b, n in [(28, "E5"), (28.5, "D5"), (29, "C5"), (29.5, "B4"), (30, "A#4"), (30.5, "B4")]:
            if o + b * s < t1: out.append((o + b * s, m(n), 0.8, 0.55, "bassoon", -0.25))
        for b, lo, tri in bassl:
            t = o + b * s
            if t < t1: out += [(t, lo, 0.6, 0.8, "pizzbass", -0.1), (t + 2 * s, lo, 0.6, 0.45, "pizzbass", -0.1)] + [(t + k * s, p, 0.4, 0.42, "pizz", 0.25) for k in (1, 3) for p in tri] + [(t, p, 4.2 * s, 0.14, "pad", 0) for p in tri]
    return out


def cancan(t0, t1, bpm=146.0):
    """Offenbach, Galop infernal (1858)."""
    A = [[(72, 4), (74, 1), (77, 1), (76, 1), (74, 1)], [(79, 2), (79, 2), (79, 1), (81, 1), (76, 1), (77, 1)], [(74, 2), (74, 2), (74, 1), (77, 1), (76, 1), (74, 1)], [(72, 1), (84, 1), (83, 1), (81, 1), (79, 1), (77, 1), (76, 1), (74, 1)]]
    E = [(72, 1), (67, 1), (74, 1), (76, 1), (72, 4)]; H = ["C", "C", "G", "C", "C", "C", "G", "C"]
    q = 60 / bpm / 4; out = []; r = 0
    while t0 + 64 * r * q < t1 - 1:
        for b, bar in enumerate(A + A[:3] + [E]):
            t = t0 + (64 * r + 8 * b) * q; k = 0
            for p, d in bar:
                tt = t + k * q; k += d
                if tt < t1: out += [(tt, p + (12 if r % 2 else 0), 0.5, 0.85, "glock" if r % 2 else "marimba", 0.12), (tt, p, 0.35, 0.6, "pizz", -0.1)] + ([(tt, p + 12, 0.3, 0.35, "piccolo", 0.3)] if r >= 1 else [])
            c = CH[H[b]]
            for j in range(4):
                tt = t + 2 * j * q
                if tt >= t1: continue
                if j % 2 == 0: out += [(tt, c[0] if j == 0 else c[0] + 7, 0.3, 0.9, "pizzbass", 0), (tt, 0, 0.2, 0.75, "kick", 0)]
                else: out += [(tt, p + 12 if p < 52 else p, 0.22, 0.34, "strings", 0.2) for p in c[1:]] + [(tt, 0, 0.12, 0.45, "snare", 0.1)]
                out.append((tt + q, 0, 0.05, 0.22, "hat", 0.25))
        r += 1
    return out


def daisy(t0, t1, beat=0.30):
    """Daisy Bell (Harry Dacre, 1892) as a fast fairground waltz."""
    mel = [(74, 3), (71, 3), (67, 3), (62, 3), (64, 1), (66, 1), (67, 1), (64, 2), (67, 1), (62, 6), (69, 3), (74, 3), (71, 3), (67, 3), (64, 1), (66, 1), (67, 1), (69, 2), (71, 1), (69, 6)]
    ch = ["G", "G", "G", "G", "C", "G", "D7", "D7", "D7", "D7", "G", "G", "A7", "A7", "D7", "D7"]
    out = []; k = 0
    for p, d in mel:
        t = t0 + k * beat; k += d
        if t < t1: out += [(t, p + 12, d * beat * 0.95, 0.75, "calliope", 0.1), (t, p, d * beat * 0.95, 0.4, "calliope", -0.1), (t, p + 12, 0.8, 0.45, "glock", 0.25)]
    for b, c in enumerate(ch):
        t = t0 + 3 * b * beat
        if t < t1:
            out += [(t, CH[c][0] if b % 2 == 0 else CH[c][0] + 7, 0.4, 0.9, "pizzbass", 0), (t, 0, 0.2, 0.6, "kick", 0)]
            out += [(t + j * beat, (p + 12 if p < 55 else p), 0.2, 0.34, "calliope", 0.3 * (-1) ** j) for j in (1, 2) for p in CH[c][1:]] + [(t + j * beat, 0, 0.08, 0.35, "snare", 0.2) for j in (1, 2)]
    return out


def danube(t0, t1, beat=0.40, t_float=8.8):
    """Johann Strauss II, The Blue Danube (1866), in C."""
    def ph(a, b, c, top, p1, p2): return [(0, a, 1), (1, a, 1), (2, b, 1), (3, c, 1), (4, top, 2), (5, p1, 1), (6, p1, 1), (8, p2, 1), (9, p2, 1)]
    ps = [ph(60, 64, 67, 67, 79, 76), ph(60, 64, 67, 67, 79, 77), ph(59, 62, 69, 69, 81, 77), ph(59, 62, 69, 69, 81, 76), ph(60, 64, 67, 72, 84, 79)]
    ch = ["C", "C", "C", "C", "C", "C", "G7", "G7", "G7", "G7", "G7", "G7", "G7", "G7", "C", "C", "C", "C", "C", "C"]
    out = []
    for r, p in enumerate(ps):
        for b, n, d in p:
            t = t0 + (12 * r + b) * beat
            if t >= t1: continue
            fl = t > t_float; hi = b in (5, 6, 8, 9)
            if hi: out += [(t, n, 0.7, 0.55, "harp", 0.2), (t, n + 12, 1.4, 0.55 if fl else 0.3, "box", 0.25), (t, n - 12, 0.5, 0.35, "pizz", -0.2)]
            else: out += [(t, n, d * beat + 0.35, 0.75, "strings", -0.1), (t, n + 12, d * beat + 0.35, 0.45, "strings", 0.1), (t, n + 24, 1.6, 0.45 if fl else 0.2, "box", 0)]
    for b in range(21):
        t = t0 + (1 + 3 * b) * beat
        if t >= t1: break
        c = CH[ch[min(b, 19)]]; fl = t > t_float
        out += [(t, c[0], 2.8 * beat, 0.8, "bass", 0)] + [(t + j * beat, p + 12 if p < 52 else p, 0.4 if not fl else 0.9, 0.30, "pizz" if not fl else "harp", 0.3) for j in (1, 2) for p in c[1:]]
        if fl: out += [(t, p + 12, 3.6 * beat, 0.34, "pad", 0) for p in c[-3:]]
    return out


def mountain_king(t0, t_slam, t1):
    """Grieg, In the Hall of the Mountain King (1875): creeping at first, then faster and faster."""
    B, Cs, D, E, Fs, F, C = 59, 61, 62, 64, 66, 65, 60
    p1 = [(B, 1), (Cs, 1), (D, 1), (E, 1), (Fs, 1), (D, 1), (Fs, 2), (F, 1), (Cs, 1), (F, 2), (E, 1), (C, 1), (E, 2)]
    p2 = [(B, 1), (Cs, 1), (D, 1), (E, 1), (Fs, 1), (D, 1), (Fs, 1), (71, 1), (69, 1), (Fs, 1), (D, 1), (Fs, 1), (69, 4)]
    out = []; t = t0; e = 0.272; r = 0
    while t < t1 - 0.3:
        up = (0, 7, 0, 7, 12, 12, 12, 12)[min(r, 7)]; loud = min(1.0, 0.40 + 0.10 * r)
        for ph in (p1, p2):
            pos = 0
            for n, d in ph:
                if t < t1:
                    lo = n - 12 + up
                    out += [(t, lo, 0.35, 0.95 * loud + 0.1, "pizz", -0.2), (t, lo - 12, 0.4, 0.7 * loud, "pizzbass", 0)]
                    if r >= 1: out.append((t, lo + 12, 0.3, 0.6 * loud, "bassoon", 0.25))
                    if r >= 2: out += [(t, lo + 12, d * e * 0.9, 0.7 * loud, "strings", -0.1), (t, lo + 24, 0.4, 0.5 * loud, "glock", 0.3)]
                for k in range(d):
                    tt = t + k * e
                    if tt < t1:
                        if (pos + k) % 2 == 1: out += [(tt, q, 0.2, 0.30 * loud, "pizz", 0.35) for q in (54, 59, 62)]
                        if r >= 2: out.append((tt, 0, 0.2, 0.8 * loud, "kick" if (pos + k) % 2 == 0 else "snare", 0))
                        if r >= 3 and (pos + k) % 4 == 2: out.append((tt, 0, 1.0, 0.35, "crash", 0))
                pos += d; t += d * e
            e *= 0.955 if t > t_slam - 3 else 0.985
        r += 1
    return out


def ode(t0, t1, beat=0.46):
    """Beethoven, Ode to Joy (1824), as the gate opens."""
    p1 = [76, 76, 77, 79, 79, 77, 76, 74, 72, 72, 74, 76, (76, 1.5), (74, 0.5), (74, 2)]; p2 = p1[:12] + [(74, 1.5), (72, 0.5), (72, 2)]
    c1 = ["C", "C", "G", "G", "C", "C", "C", "G"]; c2 = ["C", "C", "G", "G", "C", "C", "G", "C"]; out = []; r = 0; t = t0
    while t < t1:
        for q, cs in ((p1, c1), (p2, c2)):
            b = 0
            for n in q:
                n, d = n if isinstance(n, tuple) else (n, 1); tt = t + b * beat; b += d
                if tt < t1: out += [(tt, n, d * beat * 1.05, 0.85, "brass", 0), (tt, n - 12, d * beat * 1.05, 0.6, "strings", -0.2), (tt, n + 12, 1.2, 0.55, "glock", 0.25), (tt, n - 5 if n - 5 in (71, 72, 74, 67, 69) else n - 4, d * beat, 0.4, "strings", 0.2)]
            for i, c in enumerate(cs):
                tt = t + 2 * i * beat
                if tt >= t1: continue
                ch = CH[c]; out += [(tt, ch[0], 1.9 * beat, 1.0, "bass", 0), (tt, ch[0] + 12, 0.5, 0.7, "pizzbass", 0)] + [(tt, p + 12 if p < 52 else p, 2.2 * beat, 0.36, "pad", 0) for p in ch[-3:]]
                for k in range(4):
                    out.append((tt + k * beat / 2, (ch[-3:] + (ch[-2] + 12,))[k] + 12, 0.5, 0.4, "harp", 0.4 * (-1) ** k))
                out += [(tt, 0, 0.3, 1.0, "kick", 0), (tt + beat, 0, 0.3, 0.8, "snare", 0), (tt + beat / 2, 0, 0.08, 0.3, "hat", 0.2), (tt + 1.5 * beat, 0, 0.08, 0.3, "hat", 0.2)]
                if i % 4 == 0: out.append((tt, 0, 1.6, 0.6, "crash", 0))
            t += 16 * beat
        r += 1
    return out


def doors(t0, n, beat):
    """An original run: every door bursts on the next note of a climb, over four chords."""
    prog = [(48, (60, 64, 67, 72)), (43, (59, 62, 67, 74)), (45, (60, 64, 69, 76)), (41, (60, 65, 69, 77))]
    scale = [60, 64, 67, 72, 71, 74, 79, 83, 72, 76, 81, 84, 77, 81, 84, 89, 79, 84, 88, 91, 83, 86, 91, 95, 84, 88, 93, 96, 89, 93]
    out = []
    for k in range(n):
        t = t0 + k * beat; lo, tri = prog[(k // 4) % 4]; g = min(1.0, 0.5 + k / 24)
        out += [(t, scale[k], 1.8, 0.95, "box", 0.35 * (-1) ** k), (t, scale[k], 0.7, 0.7 * g, "glock", 0.35 * (-1) ** k), (t, 0, 0.3, 0.85 * g, "kick", 0)]
        if k % 4 == 0: out += [(t, lo, 4 * beat, 0.95, "bass", 0)] + [(t, p, 4 * beat + 0.5, 0.40 * g + 0.1, "pad", 0) for p in tri] + ([(t, p + 12, 4 * beat, 0.35 * g, "strings", 0) for p in tri[:3]] if k >= 8 else [])
        for j in range(4):
            out.append((t + j * beat / 4, tri[(j + k) % 4] + (12 if j % 2 else 0), 0.6, 0.38, "harp", 0.5 * math.sin(j * 2 + k)))
            if k >= 12: out.append((t + j * beat / 4, 0, 0.05, 0.2 + 0.1 * (j == 2), "hat", 0.2))
        if k >= 8: out.append((t + beat / 2, 0, 0.1, 0.5 * g, "snare", 0.1))
    t = t0 + n * beat
    out += [(t, p, 3.4, 0.7, "strings", 0) for p in (48, 55, 60, 64, 67, 72, 76)] + [(t, 36, 3, 1, "bass", 0), (t, 108, 2.5, 0.8, "box", 0), (t, 0, 2.4, 0.9, "crash", 0)]
    return out
