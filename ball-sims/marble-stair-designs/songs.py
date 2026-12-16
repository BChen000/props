"""Songs for the staircase designs. Every marble lands on one tile per beat and each beat plays the next note of the
song, so a melody is written as one MIDI note per beat (here one beat = one eighth note):
    72 = C5 ...           a struck melody note
    -n                    note n held from the beat before: a soft sparkle an octave up instead of a new strike
    0                     rest: a soft sparkle from the chord
When several marbles land at once, the one furthest down the stairs plays the melody and the others add bass, chord
tones and sparkles (see music.py), so rounds with more marbles sound fuller.

Fields: design (designs/<name>.py), bpm (beats = eighth notes), melody and chords (one per beat), offsets (per
round, the beat each marble lands on the top tile, counted from the round's first marble; rounds follow each other
with no gap, so a song needs sum(last offset + T) beats), bar and pickup (beats per bar and before the first
downbeat, for the downbeat pulses), marble_shift (first marble colour), flash_beats (beats where every tile
flashes), file (output name).

The melodies are public domain and written from published sources or the tunes themselves, not from recordings:
- O Christmas Tree: the English tune as printed in "Singing Together", BBC, Autumn 1960 (ABC in F, L:1/8),
  moved up to C, sung A A B A.
- Pop Goes the Weasel: the sung tune (G G A A B D B G ...), as in Ryan's Mammoth Collection (1883) with the sung
  pick-ups, moved to C.
- When the Saints Go Marching In: the traditional spiritual's chorus in C, one beat per quarter note.
- Morning Mood: the flute theme of Grieg's Peer Gynt Suite No. 1 (1875), pentatonic, moved from E to C, one beat
  per eighth note in 6/8.
- Angels We Have Heard on High: the French carol "Les Anges dans nos campagnes" as sung to the tune Gloria
  (Barnes, 1937 Hymnal arrangement of the traditional melody), verse and the "Glo-o-o-ria" run, moved from F to C, one
  beat per quarter note (Dec 13 2026, for the facing staircases).
- Amazing Grace: the tune New Britain (Walker's Southern Harmony, 1835) in 3/4 moved to C, one beat per quarter
  note, each pair of eighths played as its first note (Dec 13 2026, for the wooden rainbow staircase).
- Ding Dong! Merrily on High: Arbeau's Branle de l'Official (1589) as sung to Woodward's carol, from the Carols for
  Choirs melody (folktunefinder.com tunes 20371/20372), moved to C, one beat per eighth note.
"""

G4, A4, B4 = 67, 69, 71
B5, C6 = 83, 84
C5, D5, E5, F5, G5, A5 = 72, 74, 76, 77, 79, 81


def _christmas_tree():
    a = [C5, C5, C5, -C5, -C5, D5,          # Christ-mas tree, ... O
         E5, E5, E5, -E5, -E5, E5,          # Christ-mas tree, ... how
         D5, E5, F5, -F5, B4, -B4,          # love-ly are thy
         D5, -D5, C5, -C5, -C5]             # branch-es
    ca = ["C"] * 6 + ["C"] * 6 + ["Dm"] * 4 + ["G7"] * 2 + ["G7", "G7", "C", "C", "C"]
    b = [G5, E5, A5, -A5, -A5, G5,          # on-ly green in the
         G5, F5, F5, -F5, -F5, F5,          # sum-mer time, But
         F5, D5, G5, -G5, -G5, F5,          # 'mid the win-ter's
         F5, E5, E5, -E5, -E5]              # frost and rime
    cb = ["C"] * 6 + ["F"] * 6 + ["G7"] * 6 + ["C"] * 5
    mel = [G4] + a + [G4] + a + [G5] + b + [G4] + a
    ch = ["C"] + ca + ["G7"] + ca + ["C"] + cb + ["G7"] + ca
    return mel, ch


def _weasel():
    v = [C5, -C5, C5, D5, -D5, D5,          # All a-round the
         E5, G5, E5, C5, -C5, G4,           # mul-ber-ry bush, the
         C5, -C5, C5, D5, -D5, D5,          # mon-key chased the
         E5, -E5, -E5, C5, -C5, G4,         # wea-sel, the
         C5, -C5, C5, D5, -D5, D5,          # mon-key thought 'twas
         E5, G5, E5, C5, -C5, 0,            # all in fun,
         A5, -A5, -A5, D5, -D5, F5,         # POP! goes the
         E5, -E5, -E5, C5, -C5, 0]          # wea-sel
    cv = (["C"] * 3 + ["G"] * 3 + ["C"] * 6) * 2 + ["C"] * 3 + ["G"] * 3 + ["C"] * 6 + ["F"] * 3 + ["G7"] * 3 + ["C"] * 6
    return v + v, cv + cv


def _saints():
    """When the Saints Go Marching In, the chorus in C, quarter-note beats (0 = rest, -n = held)."""
    oh = [0, C5, E5, F5]                                    # Oh when the
    mel = (oh + [G5, -G5, -G5, -G5]                         # saints
           + oh + [G5, -G5, -G5, -G5]                       # (oh when the) saints
           + oh + [G5, -G5, E5, -E5]                        # oh when the saints go
           + [C5, -C5, E5, -E5, D5, -D5, -D5, -D5]          # march-ing in
           + [0, E5, E5, D5, C5, -C5, C5, E5]               # oh Lord I want to be in
           + [G5, -G5, G5, F5, -F5, -F5, -F5, 0]            # that num-ber
           + [0, 0, E5, F5, G5, -G5, E5, -E5]               # when the saints go
           + [C5, -C5, D5, -D5, C5, -C5, -C5, -C5])         # march-ing in
    bars = ["C", "C", "C", "C", "C", "C", "C", "G7", "C", "C7", "F", "F", "C", "C", "G7", "C"]
    ch = [c for c in bars for _ in range(4)]
    return mel[:63], ch[:63]               # the rounds play 63 beats: the last held beat is the finale chord


def _morning():
    """Morning Mood (Grieg), the flute theme twice, moved to C: 5 3 2 1 2 3 / 5 3 2 1 2 3 2 / 3 5 3 5 6 3 6 7 5 3 2,
    then the answer ending 6 3 6 5 3 2 1; 6/8 with a long-short lilt, one beat per eighth note."""
    a1 = [G5, -G5, E5, D5, -D5, C5, D5, -D5, E5, -E5, -E5, -E5,       # 5 3 2 1 | 2 3
          G5, -G5, E5, D5, -D5, C5, D5, -D5, E5, D5, -D5, -D5]        # 5 3 2 1 | 2 3 2
    b1 = [E5, -E5, G5, E5, -E5, G5, A5, -A5, E5, A5, -A5, B5,         # 3 5 3 5 | 6 3 6 7
          G5, -G5, E5, D5, -D5, -D5, -D5, -D5, -D5, -D5, -D5, -D5]    # 5 3 2
    b2 = [E5, -E5, G5, E5, -E5, G5, A5, -A5, E5, A5, -A5, G5,         # 3 5 3 5 | 6 3 6 5
          E5, -E5, D5, C5, -C5, -C5, -C5, -C5, -C5, -C5, -C5, -C5]    # 3 2 1
    mel = a1 + b1 + a1 + b2
    c = lambda name: [name] * 6
    ca = c("C") * 4
    cb1 = c("C") + ["Am"] * 4 + ["G", "G"] + c("G") + c("G")
    cb2 = c("C") + ["Am"] * 4 + ["C", "C"] + ["C", "C", "G", "C", "C", "C"] + c("C")
    return mel, ca + cb1 + ca + cb2


F4, G4_, A4_ = 65, 67, 69


def _pad(mel, ch, n):
    """Cuts or pads (holding the last note and chord) a song to exactly n beats."""
    last = -abs([m for m in mel if m][-1])
    mel, ch = list(mel[:n]), list(ch[:n])
    return mel + [last] * (n - len(mel)), ch + [ch[-1]] * (n - len(ch))


def _lullaby():
    """Brahms' Lullaby (Wiegenlied, 1868), in C, 3/4, one beat per eighth note."""
    a = [E5, E5, G5, -G5, -G5, E5, E5, -E5, G5, -G5, -G5, -G5, E5, G5,      # lul-la-by and good night
         C6, -C6, B5, -B5, A5, -A5, A5, -A5, G5, -G5, -G5, -G5,             # with ro-ses be-dight
         D5, E5, F5, -F5, D5, -D5, D5, E5, F5, -F5, -F5, -F5, D5, F5,       # with lil-ies o'er-spread
         B5, A5, -A5, G5, -G5, B5, C6, -C6, -C6, -C6, -C6, -C6]             # is ba-by's wee bed
    ca = ["C"] * 14 + ["F"] * 6 + ["C"] * 6 + ["G7"] * 14 + ["G7"] * 6 + ["C"] * 6
    b = [C5, C5, C6, -C6, -C6, -C6, A5, F5, G5, -G5, -G5, -G5,             # lay thee down now and rest
         E5, C5, F5, -F5, G5, -G5, A5, -A5, G5, -G5, -G5, -G5,              # may thy slum-ber be blessed
         C5, C5, C6, -C6, -C6, -C6, A5, F5, G5, -G5, -G5, -G5,
         E5, C5, F5, -F5, E5, -E5, D5, -D5, C5, -C5, -C5, -C5]
    cb = ["C"] * 6 + ["F"] * 6 + ["C"] * 6 + ["G7"] * 6 + ["C"] * 6 + ["F"] * 6 + ["G7", "G7", "G7", "G7", "C", "C"] + ["C"] * 6
    return a + b, ca + cb


def _susanna():
    """Oh! Susanna (Foster, 1848), in C, one beat per eighth note: verse, answer, chorus, answer."""
    A = [C5, D5, E5, G5, G5, A5, G5, E5, C5, D5, E5, E5, D5, C5, D5, -D5, -D5, 0]
    B = [C5, D5, E5, G5, G5, A5, G5, E5, C5, D5, E5, E5, D5, D5, C5, -C5, -C5, 0]
    Ch = [F5, -F5, A5, -A5, A5, -A5, G5, G5, E5, C5, D5, -D5, -D5, 0]
    ca = ["C"] * 12 + ["G7"] * 6
    cb = ["C"] * 12 + ["G7", "G7", "C", "C", "C", "C"]
    cc = ["F"] * 6 + ["C"] * 4 + ["G7"] * 4
    return A + B + Ch + B + Ch + B, ca + cb + cc + cb + cc + cb


def _amazing_grace():
    """Amazing Grace (the tune New Britain, 1835), in C, 3/4, one beat per quarter note."""
    mel = [G4, C5, -C5, E5, C5, E5, -E5, D5, C5, -C5, A4, G4, -G4, G4,      # a-ma-zing grace how sweet the sound
           C5, -C5, E5, C5, E5, -E5, D5, G5, -G5, -G5, -G5, -G5, E5,          # that saved a wretch like me, I
           G5, -G5, E5, G5, E5, -E5, C5, G4, -G4, A4, C5, -C5, A4, G4, -G4, G4,   # once was lost but now am found was
           C5, -C5, E5, C5, E5, -E5, D5, C5, -C5, -C5, -C5, -C5]             # blind but now I see
    ch = (["C"] * 2 + ["C"] * 3 + ["C"] * 3 + ["F"] * 3 + ["C"] * 3
          + ["C"] * 3 + ["C"] * 3 + ["G"] * 6 + ["C"]
          + ["C"] * 3 + ["C"] * 3 + ["C"] * 3 + ["F"] * 3 + ["C"] * 3 + ["C"]
          + ["C"] * 3 + ["G7"] * 3 + ["C"] * 6)
    return mel, ch


def _itsy():
    """The Itsy Bitsy Spider (traditional), in C, 6/8, one beat per eighth note."""
    a = [G4, C5, -C5, C5, C5, -C5, D5, E5, -E5, -E5, E5, -E5, D5,          # the it-sy bit-sy spi-der
         C5, -C5, D5, E5, -E5, C5, -C5, -C5, -C5, -C5, 0, E5]              # up the wa-ter spout, down
    b = [-E5, -E5, F5, G5, -G5, -G5, G5, -G5, F5, E5, -E5, F5,             # came the rain and washed the
         G5, -G5, E5, -E5, -E5, -E5, -E5, -E5, 0, C5, -C5, -C5]            # spi-der out, out
    c = [D5, -D5, E5, E5, -E5, -E5, E5, -E5, D5, C5, -C5, D5,              # came the sun and dried up
         E5, -E5, C5, -C5, -C5, -C5, G4, -G4, G4, C5, -C5, C5]             # all the rain, and the it-sy
    d = [C5, -C5, D5, E5, -E5, E5, E5, -E5, D5, C5, -C5, D5,               # bit-sy spi-der went up the
         E5, -E5, C5, -C5, -C5, -C5, -C5, -C5, -C5, -C5, -C5, -C5]         # spout a-gain
    ch = (["C"] * 7 + ["G7"] * 6 + ["G7"] * 6 + ["C"] * 6
          + ["C"] * 6 + ["F"] * 6 + ["C"] * 6 + ["C"] * 6
          + ["G7"] * 6 + ["C"] * 6 + ["C"] * 12
          + ["C"] * 6 + ["G7"] * 6 + ["C"] * 12)
    return a + b + c + d, ch


def _hark():
    """Hark! The Herald Angels Sing (Mendelssohn, 1840), in C, one beat per quarter note."""
    mel = [G4, C5, -C5, C5, B4, C5, E5, -E5, D5,                     # hark the her-ald an-gels sing
           G5, G5, -G5, G5, F5, E5, D5, E5, -E5, -E5, -E5,            # glo-ry to the new-born king
           G4, C5, -C5, C5, B4, C5, E5, -E5, D5,                     # peace on earth and mer-cy mild
           G5, D5, -D5, D5, B4, A4, G4, -G4, -G4, -G4,               # God and sin-ners rec-on-ciled
           G5, G5, G5, C5, F5, E5, -E5, D5,                          # joy-ful all ye na-tions rise
           G5, G5, G5, C5, F5, E5, -E5, D5,                          # join the tri-umph of the skies
           A5, A5, A5, G5, F5, E5, F5, -F5, D5,                      # with th'an-gel-ic host pro-claim
           E5, F5, G5, -G5, C5, C5, D5, E5, -E5, D5, C5, -C5, -C5, -C5]   # Christ is born in Beth-le-hem
    ch = (["C"] * 6 + ["C", "G", "G"] + ["C"] * 4 + ["G"] * 2 + ["G7", "C"] + ["C"] * 3
          + ["C"] * 6 + ["C", "G", "G"] + ["G"] * 4 + ["G7", "G7"] + ["G"] * 4
          + ["C"] * 3 + ["F", "F", "C", "C", "G"] + ["C"] * 3 + ["F", "F", "C", "C", "G"]
          + ["F"] * 3 + ["C"] * 3 + ["F", "F", "G"]
          + ["C", "F", "C", "C", "F", "F", "C", "C", "C", "G7", "C", "C", "C", "C"])
    return mel, ch


# Dec 10 2026 batch: five more designs, songs not used on the channel before
E4, Gs4, Fs4, Bb4 = 64, 68, 66, 70
Eb5, Fs5, D6, Eb6, E6 = 75, 78, 86, 87, 88


def _greensleeves():
    """Greensleeves (English, 16th c.; also sung as What Child Is This), the verse in A minor, 3/4, one beat per eighth
    note: A | C-D | E.F E | D-B | G.A B | C-A | A.G# A | B-G# | E A | C-D | E.F E | D-B | G.A B | C.B A | G#.F# G# | A."""
    q = lambda n: [n, -n]
    h = lambda n: [n, -n, -n, -n]
    dq = lambda n: [n, -n, -n]
    mel = (q(A4)
           + h(C5) + q(D5) + dq(E5) + [F5] + q(E5) + h(D5) + q(B4) + dq(G4) + [A4] + q(B4)
           + h(C5) + q(A4) + dq(A4) + [Gs4] + q(A4) + h(B4) + q(Gs4) + h(E4) + q(A4)
           + h(C5) + q(D5) + dq(E5) + [F5] + q(E5) + h(D5) + q(B4) + dq(G4) + [A4] + q(B4)
           + dq(C5) + [B4] + q(A4) + dq(Gs4) + [Fs4] + q(Gs4) + [A4, -A4, -A4, -A4, -A4])
    bars = ["Am", "Am", "G", "G", "Am", "E", "E", "Am", "Am", "Am", "G", "G", "Am", "E", "Am"]
    ch = ["Am", "Am"] + [c for c in bars for _ in range(6)]
    return mel, ch


def _jolly():
    """Jolly Old Saint Nicholas (American, 19th c.), in C, one beat per quarter note, A B A B'
    (incipit 33332 22111 13666, as in hymnary.org)."""
    A = [E5, E5, E5, E5, D5, D5, D5, -D5, C5, C5, C5, C5, E5, -E5, -E5, -E5]
    B = [A5, A5, A5, A5, G5, G5, G5, -G5, D5, D5, E5, D5, G5, -G5, -G5, -G5]
    B2 = [A5, A5, A5, A5, G5, G5, G5, -G5, G5, F5, E5, D5, C5, -C5, -C5, -C5]
    ca = ["C"] * 4 + ["G"] * 4 + ["C"] * 8
    cb = ["F"] * 4 + ["C"] * 4 + ["G"] * 8
    cb2 = ["F"] * 4 + ["C"] * 4 + ["G7"] * 4 + ["C"] * 4
    return A + B + A + B2, ca + cb + ca + cb2


def _nachtmusik():
    """Eine kleine Nachtmusik (Mozart, K. 525, 1787), the opening theme moved from G to C, one beat per eighth note:
    C . G C . G | C G C E G | F . D F . D | F D B D G, then the answering run (its sixteenths as eighths), twice."""
    a = [C5, -C5, 0, G4, C5, -C5, 0, G4, C5, G4, C5, E5, G5, -G5, 0, 0,
         F5, -F5, 0, D5, F5, -F5, 0, D5, F5, D5, B4, D5, G4, -G4, 0, 0]
    run = [C5, C5, E5, D5, C5, C5, B4, B4, D5, F5, B4, D5,
           C5, C5, E5, D5, C5, C5, B4, B4, D5, F5, B4, C5]
    ca = ["C"] * 16 + ["G7"] * 16
    cr = ["C"] * 6 + ["G7"] * 6 + ["C"] * 6 + ["G7"] * 5 + ["C"]
    mel = a + run + a + run + [-C5] * 4
    return mel, ca + cr + ca + cr + ["C"] * 4


def _entertainer():
    """The Entertainer (Joplin, 1902), in C, its sixteenths played one per beat: the opening strain twice around the
    answer, then the C-D-E run to the cadence."""
    p1 = [D5, Eb5, E5, C6, -C6, E5, C6, -C6, E5, C6, -C6, -C6, -C6, C6, D6, Eb6,
          E6, C6, D6, E6, -E6, B5, D6, -D6, C6, -C6, -C6, -C6]
    p2 = [D5, Eb5, E5, C6, -C6, E5, C6, -C6, E5, C6, -C6, -C6, -C6, A5, G5, Fs5,
          A5, C6, E6, -E6, D6, C6, A5, D6, -D6, -D6, -D6, -D6]
    p4 = [C6, D6, E6, C6, D6, E6, -E6, C6, D6, C6, E6, C6, D6, E6, -E6, C6, D6, C6, E6, C6, D6, E6, -E6,
          B5, D6, C6, -C6, -C6, -C6]
    c1 = ["C"] * 16 + ["C", "C", "C", "C", "C", "G7", "G7", "G7", "C", "C", "C", "C"]
    c2 = ["C"] * 13 + ["Am", "Am", "D7", "D7", "Am", "Am", "Am", "D7", "D7", "D7", "D7", "G", "G", "G", "G"]
    c4 = ["C"] * 23 + ["G7", "G7", "C", "C", "C", "C"]
    return p1 + p2 + p1 + p4, c1 + c2 + c1 + c4


def _spring():
    """Spring (Vivaldi, The Four Seasons, 1725), the opening ritornello moved from E to C, one beat per eighth note:
    C | E E E D C G . . G F | E E E D C G . . G F | E F G F E D, then its echo, ending on C."""
    A = [E5, E5, E5, D5, C5, G5, -G5, -G5, G5, F5]
    B = [E5, F5, G5, F5, E5, D5, -D5, -D5]
    B2 = [E5, F5, G5, F5, E5, D5, C5, -C5]
    ca = ["C"] * 8 + ["G7"] * 2
    cb = ["C"] * 4 + ["G"] * 4
    cb2 = ["C", "C", "C", "G7", "C", "G7", "C", "C"]
    half = [C5] + A + A + B + A + A + B2
    hc = ["C"] + ca + ca + cb + ca + ca + cb2
    return half + half[1:] + [-C5], hc + hc[1:] + ["C"]


# Dec 12 2026: the pillar spiral (GJ's reference recording)
def _ding_dong():
    """Ding Dong! Merrily on High (tune: Branle de l'Official, Arbeau's Orchesographie, 1589; words G. R. Woodward,
    1924), moved to C, one beat per eighth note, from the Carols for Choirs melody (ABC on folktunefinder.com,
    tunes 20371/20372). Verse, sung twice: C C D.C B.A | G (dotted half) G | A C C B | C (half) C (half).
    Gloria: G. F E F G E | F. E D E F D | E. D C D E C | D. C B C D B | C. B A B C A | B. A G G | A C C B | C C."""
    q = lambda n: [n, -n]
    h = lambda n: [n, -n, -n, -n]
    run = lambda a, b, c, d, e: [a, -a, -a, b, c, d, e, c]
    verse = q(C5) + q(C5) + [D5, C5, B4, A4] + [G4] + [-G4] * 5 + q(G4) + q(A4) + q(C5) + q(C5) + q(B4) + h(C5) + h(C5)
    vc = ["C"] * 4 + ["Am"] * 4 + ["G"] * 8 + ["F"] * 4 + ["G7"] * 4 + ["C"] * 8
    gloria = (run(G5, F5, E5, F5, G5)[:7] + [E5] + run(F5, E5, D5, E5, F5)[:7] + [D5]
              + run(E5, D5, C5, D5, E5)[:7] + [C5] + run(D5, C5, B4, C5, D5)[:7] + [B4]
              + run(C5, B4, A4, B4, C5)[:7] + [A4]
              + [B4, -B4, -B4, A4] + q(G4) + q(G4) + q(A4) + q(C5) + q(C5) + q(B4) + h(C5) + h(C5))
    gc = (["C"] * 8 + ["Dm"] * 8 + ["Am"] * 8 + ["G"] * 8 + ["Am"] * 4 + ["F"] * 4 + ["G"] * 8
          + ["F"] * 4 + ["G7"] * 4 + ["C"] * 8)
    return verse + verse + gloria, vc + vc + gc


def _housetop():
    """Up on the Housetop (Benjamin Hanby, 1864): the note letters of noobnotes.net's transcription, moved from G to C,
    one beat per eighth note in 4/4; verse and chorus, 128 beats (Dec 15 2026, for the candy-cane staircase)."""
    h = lambda n, k=2: [n] + [-n] * (k - 1)
    up = h(G5) + [G5, A5] + h(G5) + h(E5) + h(C5) + h(E5) + h(G5, 4)                        # up on the housetop ... pause
    out = h(A5) + h(A5) + h(G5) + h(E5) + h(D5) + h(G5) + h(G5, 4)                          # out jumps good old Santa Claus
    down = h(G5) + [G5, A5] + h(G5) + h(E5) + [D5, -D5, C5, E5] + h(G5, 4)                  # down through the chimney ...
    joys = h(A5) + [A5, A5] + h(G5) + [G5, E5] + h(D5) + h(G5) + h(C5, 4)                   # all for the little ones' ...
    ho1 = h(F5) + h(F5) + h(A5, 4) + h(G5) + [G5, G5] + h(E5, 4)                            # ho ho ho! who wouldn't go!
    ho2 = h(D5) + h(F5) + h(F5, 4) + h(E5) + [G5, G5] + h(C5, 4)
    click = h(G5) + [G5, A5] + h(G5) + h(E5) + h(F5) + h(G5) + h(A5, 4)                     # ... click, click, click
    nick = h(G5) + [G5, A5] + h(G5) + [E5, E5] + h(D5) + h(G5) + h(C5, 4)                   # ... with good Saint Nick
    ch = (["C"] * 16 + ["F"] * 4 + ["C"] * 4 + ["G7"] * 8 + ["C"] * 16 + ["F"] * 4 + ["C"] * 4 + ["G7"] * 4 + ["C"] * 4
          + ["F"] * 8 + ["C"] * 8 + ["G7"] * 8 + ["C"] * 8 + ["C"] * 8 + ["F"] * 8 + ["C"] * 8 + ["G7"] * 4 + ["C"] * 4)
    return up + out + down + joys + ho1 + ho2 + click + nick, ch


def _alouette():
    """Alouette (French Canadian, McGill College Song Book, 1885), from the ABC in folktunefinder.com tune 109889 (G
    major, 4/4) moved to C, one beat per eighth note, sung A A B A, 128 beats (Dec 15 2026, for the rainbow bricks)."""
    h = lambda n, k=2: [n] + [-n] * (k - 1)
    a1 = h(C5, 3) + [D5] + h(E5) + h(E5) + [D5, C5, D5, E5] + h(C5) + h(G4)
    a2 = h(C5, 3) + [D5] + h(E5) + h(E5) + [D5, C5, D5, E5] + h(C5, 4)
    b = ([C5, D5, E5, F5, G5, G5] + h(G5) + [G5, A5, G5, F5, E5, D5] + h(C5)
         + ([G5, G5] + h(G5) + [G4, G4] + h(G4)) * 2)
    ca = ["C"] * 8 + ["G7"] * 4 + ["C"] * 4
    cb = ["C"] * 8 + ["G7"] * 4 + ["C"] * 4 + ["G7"] * 16
    return (a1 + a2) * 2 + b + a1 + a2, ca * 4 + cb + ca * 2


def _washerwoman():
    """The Irish Washerwoman (traditional jig, 1792 or earlier), from the ABC of folktunefinder.com tune 166613 (G
    major, 6/8) moved to C, one beat per eighth note: two pickup notes, then A A B, 146 beats (Dec 15 2026, for the
    rainbow the marbles paint)."""
    N = dict(D=67, E=69, F=71, G=72, A=74, B=76, c=77, d=79, e=81, f=83, g=84, a=86, b=88)
    q = lambda t: [N[x] for x in t.replace(" ", "")]
    a = q("BGG DGG BGB dcB cAA EAA cAc edc BGG DGG BGB dcB cBc Adc BGG G")
    b = q("gdg gdg gdg bag fdf fdf fdf agf egg dgg cgg Bgg cBc Adc BGG G")
    end = [84, 96]
    ca = ["C"] * 12 + ["G7"] * 12 + ["C"] * 12 + ["G7"] * 6 + ["C"] * 6
    cb = ["C"] * 12 + ["G7"] * 12 + ["F"] * 3 + ["C"] * 3 + ["F"] * 3 + ["C"] * 3 + ["G7"] * 6 + ["C"] * 6
    return (q("dc") + a + q("dc") + a + [-72] + q("g") + b + end, ["C"] * 2 + ca * 2 + cb)


def _jolly_good():
    """For He's a Jolly Good Fellow (the French tune Malbrouk, 18th century): the modern version's notes from a
    harmonica tab (mpurintun.powweb.com), with the rhythm of tunearch.org's 6/8 ABC of Marlbrouk, in C, one beat per
    eighth note: verse, "that nobody can deny" twice, verse, 121 beats (Dec 15 2026, for the cake staircase)."""
    h = lambda n, k=2: [n] + [-n] * (k - 1)
    v1 = h(E5) + [E5, E5, D5, E5] + h(F5, 3) + h(E5) + [E5] + h(D5) + [D5, D5, C5, D5] + h(E5, 3) + h(C5) + [C5]
    v2 = h(E5) + [E5, E5, D5, E5] + h(F5, 3) + h(A5) + [A5] + [G5, G5, G5] + h(F5) + [D5] + h(C5, 3) + h(C5)
    mid = [G5, G5, G5] + h(A5) + [A5] + h(G5, 3) + h(G5) + [G5] + [E5, E5, E5] + h(F5) + [F5] + h(E5, 3) + h(E5)
    cv1 = ["C"] * 12 + ["G7"] * 6 + ["C"] * 6
    cv2 = ["C"] * 6 + ["F"] * 6 + ["G7"] * 6 + ["C"] * 6
    cm = ["C"] * 3 + ["F"] * 3 + ["C"] * 6 + ["C"] * 3 + ["F"] * 3 + ["C"] * 6
    return ([C5] + v1 + v2 + [E5] + mid + [C5] + v1 + v2 + [C6], ["C"] + cv1 + cv2 + cm + cv1 + cv2)


VOICING = {
    "C": dict(bass=48, inner=[64, 67, 60], sp=[84, 88, 91]),
    "F": dict(bass=41, inner=[69, 60, 65], sp=[89, 93, 84]),
    "G": dict(bass=43, inner=[59, 62, 67], sp=[86, 91, 83]),
    "G7": dict(bass=43, inner=[59, 65, 67], sp=[86, 89, 91]),
    "Dm": dict(bass=50, inner=[62, 65, 69], sp=[86, 89, 93]),
    "Am": dict(bass=45, inner=[60, 64, 69], sp=[84, 88, 93]),
    "C7": dict(bass=48, inner=[64, 70, 60], sp=[84, 88, 94]),
    "E": dict(bass=40, inner=[56, 59, 64], sp=[88, 92, 95]),
    "Em": dict(bass=40, inner=[55, 59, 64], sp=[88, 91, 95]),
    "D7": dict(bass=50, inner=[60, 66, 69], sp=[86, 90, 93]),
    "E7": dict(bass=40, inner=[56, 62, 64], sp=[88, 92, 86]),
}
GAINS = [1.0, 0.55, 0.30, 0.26, 0.22, 0.17, 0.15, 0.13]

_tree_mel, _tree_ch = _christmas_tree()
_weasel_mel, _weasel_ch = _weasel()
_saints_mel, _saints_ch = _saints()
_morning_mel, _morning_ch = _morning()
_lull_mel, _lull_ch = _pad(*_lullaby(), 100)
_sus_mel, _sus_ch = _pad(*_susanna(), 100)
_grace_mel, _grace_ch = _pad(*_amazing_grace(), 54)
_itsy_mel, _itsy_ch = _pad(*_itsy(), 96)
_hark_mel, _hark_ch = _pad(*_hark(), 78)
_green_mel, _green_ch = _pad(*_greensleeves(), 97)
_jolly_mel, _jolly_ch = _jolly()
_nacht_mel, _nacht_ch = _pad(*_nachtmusik(), 117)
_ent_mel, _ent_ch = _pad(*_entertainer(), 114)
_spring_mel, _spring_ch = _pad(*_spring(), 114)
_ding_mel, _ding_ch = _ding_dong()


def _angels():
    l1 = [E5, E5, E5, G5, G5, F5, E5, -E5]          # An-gels we have heard on high
    l2 = [E5, D5, E5, G5, E5, D5, C5, -C5]          # sweet-ly sing-ing o'er the plains
    c1 = ["C"] * 5 + ["G7", "C", "C"]
    c2 = ["C", "G", "C", "C", "C", "G", "C", "C"]
    glo = [G5, A5, G5, F5, E5, F5, G5, F5, E5, D5, E5, F5, E5, D5, C5, D5]   # Glo-o-o-o-ria
    cg = ["C", "C", "F", "F", "C", "C", "G", "G", "C", "C", "F", "F", "G", "G", "G7", "G7"]
    return (l1 + l2) * 2 + glo * 2 + l1 + l2, (c1 + c2) * 2 + cg * 2 + c1 + c2



def _grace():
    m = [G4,
         C5, -C5, E5, E5, -E5, D5, C5, -C5, A4, G4, -G4, G4,         # A-ma-zing grace, how sweet the sound, that
         C5, -C5, E5, E5, -E5, D5, G5, -G5, -G5, -G5, -G5, E5,       # saved a wretch like me ... I
         G5, -G5, E5, E5, -E5, C5, G4, -G4, A4, A4, -A4, G4,         # once was lost, but now am found, was
         C5, -C5, E5, E5, -E5, D5, C5, -C5, -C5, -C5, -C5, 0]        # blind, but now I see
    bars = ["C", "C", "F", "C", "C", "C", "G", "G", "C", "C", "F", "C", "C", "G7", "C", "C"]
    return m, ["G"] + [b for b in bars for _ in range(3)]


def _danube():
    """The Blue Danube (Johann Strauss II, 1866): the first waltz theme, moved from D to C, one beat per quarter
    note in 3/4: "da da da daa, pom pom, pom pom" seven times, ending on a rising cadence."""
    B3, C4, D4, E4, F4, G4_ = 59, 60, 62, 64, 65, 67
    A4_, G5_, A5_, F5_, E5_ = 69, 79, 81, 77, 76

    def ph(a, b, c, top, p1, p2):
        return [a, a, b, c, -c if top is None else top, -c if top is None else -top, 0, p1, p1, 0, p2, p2]
    mel = (ph(C4, E4, G4_, None, G5_, E5_) + ph(C4, E4, G4_, None, G5_, F5_) + ph(B3, D4, A4_, None, A5_, F5_)
           + ph(B3, D4, A4_, None, A5_, E5_) + ph(C4, E4, G4_, C5, C6, G5_) + ph(C4, E4, G4_, C5, C6, A5_)
           + [G4_, A4_, B4, C5, -C5, -C5, E5, G5, C6, -C6, -C6, 0])
    ch = (["C"] * 12 + ["C"] * 6 + ["G7"] * 6 + ["G7"] * 12 + ["G7"] * 9 + ["C"] * 3 + ["C"] * 12 + ["C"] * 6
          + ["F"] * 6 + ["G"] * 3 + ["C"] * 9)
    return mel, ch


def _mozart40():
    """Mozart's Symphony No. 40 (1788), the first movement's theme, moved from G minor to A minor, one beat per
    eighth note: the theme, its answer a step lower, the theme again and a last A."""
    Gs5, C5_ = 80, 72
    p1 = [F5, E5, E5, -E5, F5, E5, E5, -E5, F5, E5, E5, -E5, C6, -C6, -C6, -C6,
          C6, -C6, B5, A5, A5, -A5, G5, F5, F5, -F5, E5, D5, D5, -D5, -D5, -D5]
    p2 = [E5, D5, D5, -D5, E5, D5, D5, -D5, E5, D5, D5, -D5, B5, -B5, -B5, -B5,
          B5, -B5, A5, Gs5, Gs5, -Gs5, F5, E5, E5, -E5, D5, C5_, C5_, -C5_, -C5_, -C5_]
    c1 = ["Am"] * 16 + ["Am"] * 4 + ["Dm"] * 8 + ["E7"] * 4
    c2 = ["E7"] * 24 + ["Am"] * 8
    return p1 + p2 + p1 + [E5, A5, -A5, -A5], c1 + c2 + c1 + ["Am"] * 4


def _farmer():
    """The Farmer in the Dell (traditional, 1820s), in C, 6/8, one beat per eighth note, two verses."""
    v = [G4,
         C5, -C5, C5, C5, -C5, C5,          # far-mer in the
         C5, -C5, -C5, -C5, -C5, D5,        # dell, the
         E5, -E5, E5, E5, -E5, E5,          # far-mer in the
         E5, -E5, -E5, -E5, -E5, 0,         # dell,
         G5, -G5, -G5, G5, -G5, A5,         # hi - ho, the
         G5, -G5, E5, C5, -C5, D5,          # der-ry-o, the
         E5, -E5, E5, D5, -D5, D5,          # far-mer in the
         C5, -C5, -C5, -C5, -C5, 0]         # dell
    cv = ["C"] + ["C"] * 36 + ["G7"] * 6 + ["C"] * 6
    return v + v[1:] + [G4, C6], cv + cv[1:] + ["C", "C"]


def _twelve_days():
    """The Twelve Days of Christmas (English carol, tune as set by Austin, 1909), in C, one beat per syllable: the
    first day, then the fifth day with its "five gold rings", ending on the partridge."""
    B4_ = 71
    day = [G4, G4, G4, C5, C5, C5, B4_, C5, D5, E5, F5, D5, E5, -E5, -E5, -E5]   # On the first day of Christ-mas ...
    partridge = [F5, G5, A5, F5, E5, C5, D5, C5, -C5, -C5, -C5, 0]              # a par-tridge in a pear tree
    rings = [G5, -G5, A5, -A5, B5, C6, -C6, -C6]                                # five gold rings
    cday = ["C"] * 8 + ["G7"] * 4 + ["C"] * 4
    cpar = ["F"] * 4 + ["C"] * 2 + ["G7"] + ["C"] * 5
    crings = ["G", "G", "F", "F", "G", "C", "C", "C"]
    return day + partridge + day + rings + partridge + [C6], cday + cpar + cday + crings + cpar + ["C"]


SONGS = {
    # Dec 14 2026: the classic staircase rebuilt in new materials, and climbing upward
    "blue-danube": dict(
        design="glass_stairs", bpm=160.0, melody=_danube()[0], chords=_danube()[1],
        offsets=[[0], [0, 6], [0, 4, 8], [0, 3, 6, 9, 12], [0, 2, 4, 6, 7, 9, 11, 13]],
        bar=3, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Glass_Staircase_Blue_Danube"),
    "mozart-40": dict(
        design="metal_stairs", bpm=220.0, melody=_mozart40()[0], chords=_mozart40()[1],
        offsets=[[0], [0, 6], [0, 5, 10], [0, 4, 8, 12, 16], [0, 2, 5, 7, 10, 12, 15, 18]],
        bar=8, pickup=2, marble_shift=0, flash_beats=[],
        file="Marble_Metal_Staircase_Mozart_40"),
    "farmer-in-the-dell": dict(
        design="brick_stairs", bpm=228.0, melody=_farmer()[0], chords=_farmer()[1],
        offsets=[[0], [0, 6], [0, 6, 12], [0, 5, 10, 15, 20], [0, 3, 6, 9, 12, 15, 18, 21]],
        bar=6, pickup=1, marble_shift=0, flash_beats=[],
        file="Marble_Brick_Staircase_Farmer_in_the_Dell"),
    # Dec 15 2026: the rising and brick staircases again, longer and changed
    "up-on-the-housetop": dict(
        design="candy_rise", bpm=228.0, melody=_housetop()[0], chords=_housetop()[1],
        offsets=[[0], [0, 6, 12], [0, 3, 6, 9, 12], [0, 3, 6, 9, 12, 15, 18, 21], list(range(14))],
        bar=8, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Candy_Cane_Staircase_Up_on_the_Housetop"),
    "alouette": dict(
        design="rainbow_bricks", bpm=228.0, melody=_alouette()[0], chords=_alouette()[1],
        offsets=[[0], [0, 6, 12], [0, 4, 8, 12, 16], list(range(0, 23, 2)), list(range(12)) + [14, 16, 18]],
        bar=8, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Rainbow_Brick_Staircase_Alouette"),
    "irish-washerwoman": dict(
        design="rainbow_bands", bpm=240.0, melody=_washerwoman()[0], chords=_washerwoman()[1],
        offsets=[[0], [0, 3], [0, 2, 4], [0, 3, 6], [0, 2, 4, 6], [0, 2, 4, 6, 8], list(range(15))],
        bar=6, pickup=2, marble_shift=0, flash_beats=[],
        file="Marbles_Paint_a_Rainbow_Irish_Washerwoman"),
    "jolly-good-fellow": dict(
        design="cake_stairs", bpm=240.0, melody=_jolly_good()[0], chords=_jolly_good()[1],
        offsets=[[0], [0, 6, 12], [0, 4, 8, 12, 16], list(range(0, 23, 2)), list(range(12))],
        bar=6, pickup=1, marble_shift=0, flash_beats=[],
        file="Marbles_Frost_the_Cake_Stairs_Jolly_Good_Fellow"),
    "twelve-days": dict(
        design="rising_stairs", bpm=150.0, melody=_twelve_days()[0], chords=_twelve_days()[1],
        offsets=[[0], [0, 3], [0, 2, 4], [0, 1, 3, 4, 6], [0, 1, 2, 3, 4, 5, 6, 7]],
        bar=4, pickup=2, marble_shift=0, flash_beats=[],
        file="Marble_Rising_Staircase_Twelve_Days_of_Christmas"),
    "christmas-tree": dict(
        design="spiral_ring", bpm=162.0, melody=_tree_mel, chords=_tree_ch,
        offsets=[[0], [0, 4, 8, 12], list(range(13))],
        bar=6, pickup=1, marble_shift=0, flash_beats=[],
        file="Marble_Spiral_Staircase_O_Christmas_Tree"),
    "pop-goes-the-weasel": dict(
        design="zigzag", bpm=210.0, melody=_weasel_mel, chords=_weasel_ch,
        offsets=[[0], [0, 3, 6, 9], list(range(16))],
        bar=6, pickup=0, marble_shift=0, flash_beats=[36, 84],
        file="Marble_Zigzag_Stairs_Pop_Goes_the_Weasel"),
    # rows of marbles march down the wide staircase side by side: 1 marble, rows of 3, rows of 5
    "saints": dict(
        design="wide", bpm=132.0, melody=_saints_mel, chords=_saints_ch,
        offsets=[[0], [b for b in (0, 4, 8, 12) for _ in range(3)], [b for b in (0, 3, 6, 9, 12, 15) for _ in range(5)]],
        bar=4, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Wide_Staircase_When_the_Saints"),
    # one by one down a tall, thin staircase of floating slats on needle-thin rods
    "morning-mood": dict(
        design="thin", bpm=176.0, melody=_morning_mel, chords=_morning_ch,
        offsets=[[0], [0, 6, 12], [0, 2, 4, 6, 8, 10, 12]],
        bar=6, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Thin_Staircase_Morning_Mood"),
    # Dec 6 2026 batch: five more staircase designs
    "lullaby": dict(
        design="star_stairs", bpm=150.0, melody=_lull_mel, chords=_lull_ch,
        offsets=[[0], [0, 6, 12], list(range(0, 18, 2))],
        bar=6, pickup=2, marble_shift=0, flash_beats=[],
        file="Marble_Star_Staircase_Brahms_Lullaby"),
    "amazing-grace": dict(
        design="rainbow_arch", bpm=96.0, melody=_grace_mel, chords=_grace_ch,
        offsets=[[0], list(range(0, 21, 3))],
        bar=3, pickup=1, marble_shift=0, flash_beats=[],
        file="Marble_Rainbow_Bridge_Amazing_Grace"),
    "oh-susanna": dict(
        design="stepping_stones", bpm=200.0, melody=_sus_mel, chords=_sus_ch,
        offsets=[[0], list(range(0, 17, 4)), list(range(0, 25, 2))],
        bar=4, pickup=2, marble_shift=0, flash_beats=[],
        file="Marble_Stepping_Stones_Oh_Susanna"),
    "itsy-bitsy": dict(
        design="diamond_slalom", bpm=190.0, melody=_itsy_mel, chords=_itsy_ch,
        offsets=[[0], [0, 6, 12], list(range(0, 25, 3))],
        bar=6, pickup=1, marble_shift=0, flash_beats=[],
        file="Marble_Slalom_Stairs_Itsy_Bitsy_Spider"),
    "hark-the-herald": dict(
        design="giant_steps", bpm=140.0, melody=_hark_mel, chords=_hark_ch,
        offsets=[[0], list(range(0, 17, 4)), list(range(0, 27, 2))],
        bar=4, pickup=1, marble_shift=0, flash_beats=[],
        file="Marble_Giant_Steps_Hark_the_Herald"),
    # Dec 10 2026 batch: five new designs
    "greensleeves": dict(
        design="helix_piano", bpm=180.0, melody=_green_mel, chords=_green_ch,
        offsets=[[0], list(range(0, 34, 3))],
        bar=6, pickup=2, marble_shift=0, flash_beats=[],
        file="Marble_Piano_Tower_Greensleeves"),
    "jolly-old-st-nicholas": dict(
        design="heart_sweep", bpm=116.0, melody=_jolly_mel, chords=_jolly_ch,
        offsets=[[0], [0, 3, 6], list(range(0, 17, 2))],
        bar=4, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Heart_Stairs_Jolly_Old_St_Nicholas"),
    "eine-kleine": dict(
        design="pill_wave", bpm=216.0, melody=_nacht_mel, chords=_nacht_ch,
        offsets=[[0], [0, 8], [0, 6, 12, 18], list(range(0, 30, 3))],
        bar=8, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Wave_Stairs_Eine_Kleine_Nachtmusik"),
    "entertainer": dict(
        design="wood_terraces", bpm=208.0, melody=_ent_mel, chords=_ent_ch,
        offsets=[[0], [0, 6], [0, 4, 8], [0, 4, 8, 12], [0, 2, 4, 6, 8]],
        bar=8, pickup=2, marble_shift=0, flash_beats=[],
        file="Marble_Wooden_Terraces_The_Entertainer"),
    "spring": dict(
        design="octagon_s", bpm=196.0, melody=_spring_mel, chords=_spring_ch,
        offsets=[[0], [0, 4, 8, 12], list(range(0, 37, 2))],
        bar=8, pickup=1, marble_shift=0, flash_beats=[],
        file="Marble_Octagon_Stairs_Vivaldi_Spring"),
    # Dec 12 2026: GJ's reference recording, rounds of 1, 2, 3, 5 and 8 marbles like it
    "ding-dong-merrily": dict(
        design="pillar_spiral", bpm=190.0, melody=_ding_mel, chords=_ding_ch,
        offsets=[[0], [0, 6], [0, 5, 10], [0, 4, 8, 12, 16], list(range(0, 22, 3))],
        bar=8, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Pillar_Spiral_Ding_Dong_Merrily"),
    # Dec 13 2026: GJ's "Two Marble Staircases Face Each Other" reference, 5 + 5 pillars, rounds of 1, 2, 3, 5, 10
    "angels-we-have-heard": dict(
        design="facing_stairs", bpm=150.0, melody=_angels()[0], chords=_angels()[1],
        offsets=[[0], [0, 4], [0, 3, 6], [0, 2, 4, 6, 8], [0, 1, 2, 3, 5, 6, 7, 9, 10, 12]],
        bar=4, pickup=0, marble_shift=0, flash_beats=[],
        file="Marble_Facing_Staircases_Angels_We_Have_Heard_on_High"),
    # Dec 13 2026: the rainbow staircase made of wood, one marble, then 2, then 8
    "amazing-grace": dict(
        design="wood_rainbow", bpm=116.0, melody=_grace()[0], chords=_grace()[1],
        offsets=[[0], [0, 5], list(range(0, 16, 2))],
        bar=3, pickup=1, marble_shift=0, flash_beats=[],
        file="Marble_Wooden_Rainbow_Staircase_Amazing_Grace"),
}
