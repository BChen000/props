"""Songs for the rainbow staircase. Add a song by adding an entry to SONGS.

Every marble hits one tile per beat, and each beat plays the next note of the song, so the melody is written as one
MIDI note per beat:
    72 = C5 ... 81 = A5    a struck melody note
    -n                     note n held from the beat before: a soft sparkle an octave up instead of a new strike
    0                      rest: a soft sparkle from the chord
When several marbles hit at once, the highest tile plays the melody and the others add bass, chord tones and
sparkles (see VOICING), so later rounds with more marbles sound fuller.

rounds   marbles per round (the "1 MARBLE" ... "8 MARBLES" titles)
offsets  per round, the beat each marble leaves the chute, counted from the round's first marble. Rounds follow
         each other with no gap, so the song needs sum(last offset + 8) beats; make_video.py checks this.
chords   one chord name per beat (keys of VOICING)
optional:
hue           turns the studio (floor, sky, background, stand) around the colour wheel by this many degrees, so
              a video doesn't look like the others; the rainbow tiles keep their colours. 0 = the shipped blue-gray.
              100 rose pink (sat 0.9), -95 sage green (sat 0.7), 40 with bright 0.35 a dark indigo night
sat, bright   scale the studio's colourfulness and brightness after the turn (1 = as turned)
marble_shift  starts the marble colours at this index of timeline.MARBLE_SRGB (0 = the white first marble)
"""

G4, A4 = 67, 69
C5, D5, E5, F5, G5, A5 = 72, 74, 76, 77, 79, 81
C6, E6, G6, C7 = 84, 88, 91, 96

VOICING = {
    "C": dict(bass=48, inner=[64, 67, 60], sp=[84, 88, 91]),
    "F": dict(bass=41, inner=[69, 60, 65], sp=[89, 93, 84]),
    "G": dict(bass=43, inner=[59, 62, 67], sp=[86, 91, 83]),
    "G7": dict(bass=43, inner=[59, 65, 67], sp=[86, 89, 91]),
    "Am": dict(bass=45, inner=[60, 64, 69], sp=[84, 88, 93]),
    "Dm": dict(bass=50, inner=[62, 65, 69], sp=[86, 89, 93]),
    "E7": dict(bass=40, inner=[56, 62, 64], sp=[88, 92, 86]),
    "Bb": dict(bass=46, inner=[62, 65, 70], sp=[86, 89, 94]),
    "D7": dict(bass=50, inner=[60, 66, 69], sp=[86, 90, 93]),
}
GAINS = [1.0, 0.55, 0.30, 0.26, 0.22, 0.17, 0.15, 0.13]


def _twinkle():
    a1 = [C5, C5, G5, G5, A5, A5, G5, -G5]
    a2 = [F5, F5, E5, E5, D5, D5, C5, -C5]
    b = [G5, G5, F5, F5, E5, E5, D5, -D5]
    end = [E5, G5, C6, E6, G6, C7]
    ca1 = ["C"] * 4 + ["F"] * 2 + ["C"] * 2
    ca2 = ["F"] * 2 + ["C"] * 2 + ["G7"] * 2 + ["C"] * 2
    cb = ["C"] * 2 + ["F"] * 2 + ["C"] * 2 + ["G"] * 2
    return a1 + a2 + b + b + a1 + a2 + end, ca1 + ca2 + cb + cb + ca1 + ca2 + ["C"] * len(end)


def _jingle():
    p1 = [E5, E5, E5, -E5, E5, E5, E5, -E5, E5, G5, C5, D5, E5, -E5, 0, 0]
    p2 = [F5, F5, F5, F5, F5, E5, E5, E5, E5, D5, D5, E5, D5, -D5, G5, -G5]
    p4 = [F5, F5, F5, F5, F5, E5, E5, E5, G5, G5, F5, D5, C5, -C5, 0, 0]
    ch1 = ["C"] * 10 + ["C", "G"] + ["C"] * 4
    ch2 = ["F"] * 4 + ["C"] * 4 + ["C", "G", "G", "C"] + ["G7"] * 4
    ch4 = ["F"] * 4 + ["C"] * 4 + ["G7"] * 4 + ["C"] * 4
    return p1 + p2 + p1 + p4, ch1 + ch2 + ch1 + ch4


def _mary():
    a = [E5, D5, C5, D5, E5, E5, E5, -E5]
    b = [D5, D5, D5, -D5, E5, G5, G5, -G5]
    a2 = [E5, D5, C5, D5, E5, E5, E5, E5]
    end = [D5, D5, E5, D5, C5, -C5, 0, 0]
    ca = ["C"] * 8
    cb = ["G"] * 4 + ["C"] * 4
    cend = ["G7", "G7", "C", "G7"] + ["C"] * 4
    return (a + b + a2 + end) * 2, (ca + cb + ca + cend) * 2


def _macdonald():
    farm = [C5, C5, C5, G4, A4, A4, G4, -G4]
    eio = [E5, E5, D5, D5, C5, -C5, 0, 0]
    pickup = eio[:7] + [G4]
    run = [G4, C5, E5, G5, C6, E6, G6, C7]
    cf = ["C"] * 4 + ["F", "F", "C", "C"]
    ce = ["C", "C", "G7", "G7"] + ["C"] * 4
    return farm + pickup + farm + eio + farm + eio + run, (cf + ce) * 3 + ["C"] * len(run)


def _frere():
    a = [C5, D5, E5, C5]
    b = [E5, F5, G5, -G5]
    c = [G5, A5, G5, F5, E5, C5]
    d = [C5, G4, C5, -C5]
    ca, cb = ["C"] * 4, ["C", "G7", "C", "C"]
    cc, cd = ["C", "F", "C", "G7", "C", "C"], ["C", "G", "C", "C"]
    mel = a + a + b + b + c + c + d + d + c + c + d + d
    return mel, ca + ca + cb + cb + cc + cc + cd + cd + cc + cc + cd + cd


def _joy():
    B5 = 83
    joy = [C6, B5, A5, G5, F5, E5, D5, C5]
    king = [G5, A5, A5, B5, B5, C6, -C6, -C6]
    room = [C6, C6, B5, A5, G5, G5, F5, E5]
    sing1 = [E5, E5, E5, E5, E5, F5, G5, -G5]
    sing2 = [D5, D5, D5, D5, D5, E5, F5, -F5]
    end = [C5, C6, A5, G5, F5, E5, F5, E5, D5, C5, -C5, -C5]
    cj = ["C", "G", "F", "C", "F", "C", "G", "C"]
    ck = ["C", "F", "F", "G", "G", "C", "C", "C"]
    cr = ["C", "C", "G", "F", "C", "C", "G7", "C"]
    cs1 = ["C"] * 5 + ["G7", "C", "C"]
    cs2 = ["G"] * 5 + ["C", "G7", "G7"]
    ce = ["C", "C", "F", "C", "F", "C", "G7", "C", "G7", "C", "C", "C"]
    return joy + king + room + room + sing1 + sing2 + end, cj + ck + cr + cr + cs1 + cs2 + ce


def _silent():
    B5, D6, F6 = 83, 86, 89
    night = [G5, A5, G5, E5, -E5, -E5]
    calm = [D6, -D6, D6, B5, -B5, -B5]
    bright = [C6, -C6, C6, G5, -G5, -G5]
    round_ = [A5, -A5, A5, C6, B5, A5]
    sleep = [D6, -D6, D6, F6, D6, B5]
    peace = [C6, -C6, -C6, E6, -E6, -E6]
    sleep2 = [C6, G5, E5, G5, F5, D5]
    end = [C5, -C5, -C5, -C5, -C5, -C5]
    mel = night + night + calm + bright + round_ + night + round_ + night + sleep + peace + sleep2 + end
    c = lambda name: [name] * 6
    ch = (c("C") + c("C") + c("G7") + c("C") + c("F") + c("C") + c("F") + c("C") + c("G7") + c("C")
          + ["C"] * 3 + ["G7"] * 3 + c("C"))
    return mel, ch


# The arrangements below were written for the 16:9 rounds of ../longform-compilation. The -longform keys keep
# them apart from the posted Shorts' versions of the same tunes above, so both rebuild as they were.
B4, FS5, B5 = 71, 78, 83


def _joy_longform():
    B5 = 83
    p1 = [C6, B5, A5, G5, F5, E5, D5, C5, -C5]
    p2 = [G5, A5, A5, B5, B5, C6, -C6]
    p3 = [C6, C6, B5, A5, G5, G5, F5, E5, -E5]
    p5 = [E5, E5, E5, E5, E5, F5, G5, -G5]
    p6 = [F5, E5, D5, D5, D5, E5, F5, -F5]
    p7 = [E5, D5, C5, C6, A5, G5, F5, E5, F5, E5, D5, C5, -C5, -C5]
    c1 = ["C", "C", "F", "C", "F", "C", "G7", "C", "C"]
    c2 = ["C", "F", "F", "G", "G", "C", "C"]
    c3 = ["C", "C", "G", "F", "C", "C", "G7", "C", "C"]
    c5 = ["C", "C", "C", "C", "C", "G7", "C", "C"]
    c6 = ["G7", "C", "G", "G", "G", "C", "G7", "G7"]
    c7 = ["C", "G", "C", "C", "F", "C", "F", "C", "F", "C", "G7", "C", "C", "C"]
    return p1 + p2 + p3 + p3 + p5 + p6 + p7, c1 + c2 + c3 + c3 + c5 + c6 + c7


def _mary_longform():
    v = [E5, D5, C5, D5, E5, E5, E5, -E5, D5, D5, D5, -D5, E5, G5, G5, -G5,
         E5, D5, C5, D5, E5, E5, E5, E5, D5, D5, E5, D5, C5, -C5, -C5, 0]
    c = ["C"] * 8 + ["G7"] * 4 + ["C"] * 4 + ["C"] * 8 + ["G7"] * 4 + ["C"] * 4
    return v + v, c + c


def _oldmac_longform():
    l1 = [C5, C5, C5, G4, A4, A4, G4, -G4, E5, E5, D5, D5, C5, -C5, -C5, G4]
    l2 = [C5, C5, C5, G4, A4, A4, G4, -G4, E5, E5, D5, D5, C5, -C5, -C5, 0]
    c = ["C"] * 4 + ["F", "F", "C", "C"] + ["C", "C", "G7", "G7"] + ["C"] * 4
    return l1 + l2 + l1 + l2, c * 4


def _deck():
    a = [G5, F5, E5, D5, C5, D5, E5, C5, D5, E5, F5, D5, E5, D5, C5, B4, C5, -C5]
    b = [D5, E5, F5, D5, E5, F5, G5, D5, E5, FS5, G5, A5, B5, C6, B5, A5, G5, -G5]
    ca = ["C", "C", "C", "G7", "C", "G7", "C", "C", "G7", "C", "F", "G7", "C", "G7", "C", "G", "C", "C"]
    cb = ["G7", "C", "G7", "G7", "C", "G7", "C", "G7", "C", "G", "G", "F", "G", "C", "G", "F", "G", "G"]
    return a + a + b + a, ca + ca + cb + ca


def _merry():
    v = [G4, C5, C5, D5, C5, B4, A4, A4, A4, D5, D5, E5, D5, C5, B4, G4,
         G4, E5, E5, F5, E5, D5, C5, A4, G4, G4, A4, D5, B4, C5, -C5, 0]
    c = ["G7", "C", "C", "C", "C", "C", "F", "F", "F", "G", "G", "G", "G", "G", "G", "G",
         "G7", "C", "C", "C", "C", "C", "F", "F", "C", "C", "F", "G7", "G7", "C", "C", "C"]
    return v + v, c + c


def _old_man():
    """This Old Man, one beat per eighth note (the knick-knack paddywhack bars move in eighths). Quarter notes are a
    strike plus a hold, half notes a strike plus three holds. The last bar of the coda climbs to a high C."""
    q = lambda n: [n, -n]
    h = lambda n: [n, -n, -n, -n]
    C, D, E, F, G, A = C5, D5, E5, F5, G5, A5
    man = q(G) + q(E) + h(G)                                   # this old man / he played one
    knick = q(A) + q(G) + q(F) + q(E)                          # he played knick-knack
    thumb = q(D) + q(E) + h(F)                                 # on my thumb
    paddy = [E, F] + q(G) + q(C) + [C, C]                      # with a knick-knack paddy-
    bone = q(C) + [C, D, E, F] + q(G)                          # -whack, give a dog a bone
    home1 = q(G) + q(D) + q(D) + q(F)                          # this old man came
    home2 = q(E) + q(D) + h(C)                                 # rolling home
    coda = [G, -G, E, -E, G, -G, C6, -C6]
    mel = man + man + knick + thumb + paddy + bone + home1 + home2 + coda
    ch = (["C"] * 16 + ["F"] * 8 + ["G7"] * 8 + ["C"] * 16 + ["G7"] * 8
          + ["C", "C", "G7", "G7", "C", "C", "C", "C"] + ["C"] * 8)
    return mel, ch


def _yankee():
    """Yankee Doodle (traditional, public domain), the verse twice in C, one quarter note per beat, then a 3-note rise."""
    B4 = 71
    town = [C5, C5, D5, E5, C5, E5, D5, G4]         # Yan-kee Doo-dle went to town, a-
    pony = [C5, C5, D5, E5, C5, -C5, B4, -B4]       # rid-ing on a po-ny,
    cap = [C5, C5, D5, E5, F5, E5, D5, C5]          # stuck a feath-er in his cap and
    mac = [B4, G4, A4, B4, C5, -C5, C5, -C5]        # called it mac-a-ro-ni
    verse = town + pony + cap + mac
    cv = (["C"] * 4 + ["C", "C", "G", "G"] + ["C"] * 4 + ["C", "C", "G", "G"] + ["C"] * 4 + ["F", "F", "C", "C"]
          + ["G"] * 4 + ["C"] * 4)
    end = [E5, G5, C6]
    return verse + verse + end, cv + cv + ["C"] * len(end)



def _round_the_mountain():
    """She'll Be Coming 'Round the Mountain (traditional, printed in Sandburg's American Songbag, 1927), from the ABC
    in folktunefinder.com tune 188474 (D major, L:1/4) moved to C, one beat per quarter note, with the "toot, toot!"
    of the children's version in the long notes; then the second half again and a run up to C7."""
    pick = [G4, A4]
    half1 = [C5] * 4 + [A4, G4, 64, G4] + [C5, -C5, -C5, 0] + [C6, C6, C5, D5] \
        + [E5] * 4 + [G5, E5, D5, C5] + [D5, -D5, -D5, 0] + [86, 86, G5, F5]
    half2 = [E5] * 4 + [D5, C5, C5, C5] + [A4] * 4 + [D5, C5, 71, A4] + [G4] * 4 + [E5, D5, A4, 71]
    end1 = [C5, -C5, -C5, 0] + [C6, C6, G5, F5]
    end2 = [C5, -C5, -C5, 0] + [C5, E5, G5, C6, E6, G6, C7]
    c1 = ["C"] * 24 + ["G7"] * 8
    c2 = ["C"] * 8 + ["F"] * 8 + ["C"] * 4 + ["G7"] * 4
    return (pick + half1 + half2 + end1 + half2 + end2,
            ["C"] * 2 + c1 + c2 + ["C"] * 6 + ["G7"] * 2 + c2 + ["C"] * 11)


_tw_mel, _tw_ch = _twinkle()
_yd_mel, _yd_ch = _yankee()
_om2_mel, _om2_ch = _old_man()
_sn_mel, _sn_ch = _silent()
_jb_mel, _jb_ch = _jingle()
_ml_mel, _ml_ch = _mary()
_om_mel, _om_ch = _macdonald()
_fj_mel, _fj_ch = _frere()
_jw_mel, _jw_ch = _joy()

_joylf_mel, _joylf_ch = _joy_longform()
_marylf_mel, _marylf_ch = _mary_longform()
_omlf_mel, _omlf_ch = _oldmac_longform()
_deck_mel, _deck_ch = _deck()
_merry_mel, _merry_ch = _merry()


def _susanna():
    l1 = [C5, D5, E5, G5, G5, A5, G5, E5, C5, D5, E5, E5, D5, C5, D5, -D5]
    l2 = [C5, D5, E5, G5, G5, A5, G5, E5, C5, D5, E5, E5, D5, D5, C5, -C5]
    l3 = [F5, -F5, F5, A5, -A5, A5, A5, G5, G5, E5, C5, D5, -D5, -D5, -D5, 0]
    coda = [G5, C6, E6, G6, C7]
    c1 = ["C"] * 12 + ["G"] * 4
    c2 = ["C"] * 12 + ["G7", "G7", "C", "C"]
    c3 = ["F"] * 7 + ["C"] * 4 + ["G"] * 5
    return l1 + l2 + l3 + l2 + coda, c1 + c2 + c3 + c2 + ["C"] * len(coda)


def _spider():
    l1 = [G4, C5, C5, C5, D5, E5, E5, E5, D5, C5, D5, E5, C5, -C5, -C5, 0]
    l2 = [E5, E5, F5, G5, -G5, G5, F5, E5, F5, G5, E5, -E5]
    l3 = [C5, C5, D5, E5, -E5, E5, D5, C5, D5, E5, C5, -C5]
    l4 = [G4, G4, C5, C5, C5, D5, E5, E5, E5, D5, C5, D5, E5, C5, -C5, -C5]
    c1 = ["C"] * 8 + ["G7", "C", "G7", "C"] + ["C"] * 4
    c2 = ["C"] * 5 + ["G7"] * 5 + ["C"] * 2
    c3 = ["C"] * 5 + ["G7"] * 5 + ["C"] * 2
    c4 = ["C"] * 9 + ["G7"] * 4 + ["C"] * 3
    return l1 + l2 + l3 + l4, c1 + c2 + c3 + c4


def _clementine():
    """Oh My Darling, Clementine (Montrose, 1884) in C, one beat per syllable, the tune twice (verse, chorus)."""
    B4 = 71
    l1 = [C5, C5, C5, G4, E5, E5, E5, C5, C5, E5, G5, -G5, F5, E5, D5, -D5]      # In a cav-ern, in a can-yon, ...
    l2 = [D5, E5, F5, F5, E5, D5, E5, C5, C5, E5, D5, G4, B4, D5, C5, -C5]       # dwelt a min-er, for-ty nin-er, ...
    c1 = ["C"] * 12 + ["G7"] * 4
    c2 = ["G7"] * 4 + ["C"] * 4 + ["C", "C", "G7", "G7"] + ["G7", "G7", "C", "C"]
    return (l1 + l2) * 2 + [C6], (c1 + c2) * 2 + ["C"]


def _bonnie():
    """My Bonnie Lies Over the Ocean (Scottish traditional) in C, 3/4, one beat per quarter note, the verse twice."""
    E4, B4 = 64, 71
    a = [E5, D5, C5, D5, C5, A4, G4, E4, -E4, -E4, -E4, G4]          # Bon-nie lies o-ver the o-cean, my
    b = [E5, D5, C5, C5, B4, C5, D5, -D5, -D5, -D5, -D5, G4]         # Bon-nie lies o-ver the sea, my
    d = [A4, D5, C5, B4, A4, B4, C5, -C5, -C5, -C5, 0, G4]           # (oh) bring back my Bon-nie to me
    ca = ["C"] * 3 + ["F"] * 3 + ["C"] * 6
    cb = ["C"] * 3 + ["D7"] * 3 + ["G"] * 3 + ["G7"] * 3
    cd = ["D7"] * 3 + ["G7"] * 3 + ["C"] * 6
    verse = a + b + a[:-1] + [G4] + d
    cv = ca + cb + ca + cd
    return [G4] + verse + verse[:-1] + [0, G5, C6], ["C"] + cv + cv + ["C", "C"]


def _michael():
    """Michael, Row the Boat Ashore (spiritual, 19th century) in C, one beat per quarter note, two verses."""
    l1 = [C5, E5, G5, -G5, E5, G5, A5, -A5, G5, -G5, -G5, 0]          # Mi-chael, row the boat a-shore,
    h1 = [E5, G5, A5, -A5, G5, -G5, -G5, 0]                           # hal-le-lu-jah!
    l2 = [E5, G5, G5, -G5, E5, F5, E5, -E5, D5, -D5, -D5, 0]          # Mi-chael, row the boat a-shore,
    h2 = [C5, D5, E5, D5, C5, -C5, -C5, 0]                            # hal-le-lu-u-jah!
    c1 = ["C"] * 6 + ["F"] * 2 + ["C"] * 4
    ch1 = ["C", "C", "F", "F", "C", "C", "C", "C"]
    c2 = ["C"] * 4 + ["G7"] * 2 + ["C"] * 2 + ["G7"] * 4
    ch2 = ["C", "G7", "C", "G7", "C", "C", "C", "C"]
    v = l1 + h1 + l2 + h2
    cv = c1 + ch1 + c2 + ch2
    return v + v + [G5, C6], cv + cv + ["C", "C"]


def _swan():
    """Swan Lake, the oboe theme of Act 2 (Tchaikovsky, 1876), moved from B minor to A minor, one beat per eighth."""
    F4 = 65
    m1 = [E5, -E5, -E5, -E5, A4, B4, C5, D5]
    m2 = [E5, -E5, -E5, C5, E5, -E5, -E5, C5]
    m3 = [E5, -E5, -E5, A4, C5, A4, F4, C5]
    m4 = [A4, -A4, -A4, -A4, -A4, -A4, 0, 0]
    end = [A4, C5, E5, A5, -A5, -A5, -A5, 0]
    cm = ["Am"] * 8
    c3 = ["Am"] * 4 + ["F"] * 4
    ph = m1 + m2 + m3 + m4
    cp = cm + cm + c3 + cm
    return ph + ph + end, cp + cp + ["Am"] * 8


def _skip():
    """Skip to My Lou (American play-party song) in C, one beat per quarter note, chorus and verse."""
    B4 = 71
    a = [E5, -E5, C5, -C5, E5, E5, G5, -G5]          # Lou, Lou, skip to my Lou
    b = [D5, -D5, B4, -B4, D5, D5, F5, -F5]          # Lou, Lou, skip to my Lou
    e = [D5, E5, F5, E5, D5, -D5, C5, -C5]           # skip to my Lou, my dar-ling
    ca, cb = ["C"] * 8, ["G7"] * 8
    ce = ["G7"] * 6 + ["C"] * 2
    v = a + b + a + e
    cv = ca + cb + ca + ce
    return v + v + [C6], cv + cv + ["C"]


def _westminster():
    """The Westminster Quarters (Crotch, 1793), moved from E to C: the five changes as the clock plays them through
    the hour (1; 2 3; 4 5 1; 2 3 4 5), then the bell strikes twelve. One beat per quarter note."""
    C4 = 60
    ch = {1: [E5, D5, C5, G4], 2: [C5, E5, D5, G4], 3: [C5, D5, E5, C5], 4: [E5, C5, D5, G4], 5: [G4, D5, E5, C5]}
    harm = {1: "C", 2: "G7", 3: "C", 4: "G7", 5: "C"}
    mel, chords = [], []
    for c in (1, 2, 3, 4, 5, 1, 2, 3, 4, 5):
        n = ch[c]
        mel += n + [-n[-1], 0]
        chords += [harm[c]] * 6
    for _ in range(12):
        mel += [C4, 0]
        chords += ["C", "C"]
    return mel, chords


_cle_mel, _cle_ch = _clementine()
_bon_mel, _bon_ch = _bonnie()
_mic_mel, _mic_ch = _michael()
_swan_mel, _swan_ch = _swan()
_skip_mel, _skip_ch = _skip()
_west_mel, _west_ch = _westminster()

GLOW_MARBLES = [(150, 255, 150), (110, 245, 235), (215, 255, 110), (130, 200, 255), (255, 150, 220), (255, 200, 120),
                (190, 160, 255), (120, 255, 200), (255, 245, 150), (160, 230, 255)]
NEON_MARBLES = [(255, 40, 200), (60, 255, 80), (0, 230, 255), (255, 240, 40), (255, 120, 20), (170, 60, 255),
                (255, 50, 90), (40, 140, 255), (200, 255, 40), (255, 90, 255)]

_sus_mel, _sus_ch = _susanna()
_spi_mel, _spi_ch = _spider()

_rtm_mel, _rtm_ch = _round_the_mountain()

def _moonlight():
    """Moonlight Sonata, first movement (Beethoven, 1801), moved from C# minor to A minor: its triplets are already one
    note per beat. Bars 1 and 3 to 9 (bar 2 repeats bar 1), with the melody's notes on the triplets they start on."""
    t = lambda *n: list(n)
    am, e7 = t(64, 69, 72), t(64, 71, 74)
    bars = [(am * 4, ["Am"] * 12),
            (t(65, 69, 72) * 2 + t(65, 70, 74) * 2, ["F"] * 6 + ["Bb"] * 6),
            (t(64, 68, 74) + am + t(64, 69, 71) + t(62, 68, 71), ["E7"] * 3 + ["Am"] * 3 + ["E7"] * 6),
            (am * 3 + t(76, 69, 76), ["Am"] * 12),
            (t(76, 71, 74) + e7 * 2 + t(76, 71, 76), ["E7"] * 12),
            (t(76, 69, 72) + am + t(77, 69, 74) + t(65, 69, 74), ["Am"] * 6 + ["Dm"] * 6),
            (t(76, 67, 72) + t(64, 67, 72) + t(74, 67, 71) + t(79, 67, 71), ["C"] * 6 + ["G7"] * 6),
            (t(72, 67, 72) + t(64, 67, 72) * 3, ["C"] * 12)]
    return sum((b[0] for b in bars), []), sum((b[1] for b in bars), [])


def _tell():
    """William Tell overture, the gallop (Rossini, 1829), moved from E to C, one beat per sixteenth note: the 8-bar
    tune twice, then a run up to a high C."""
    G, C, D, E, B = G4, C5, D5, E5, 71
    g = [G, G, G, -G]
    a1 = g + g + [G, G, C, -C, D, -D, E, -E]
    a2 = g + [G, G, C, -C] + [E, E, D, -D, B, -B, G, -G]
    b2 = [C, E, G5, -G5, -G5, F5, E, D, C, -C, E, -E, C, -C, -C, -C]
    ca1 = ["C"] * 16
    ca2 = ["C"] * 8 + ["C"] * 2 + ["G7"] * 6
    cb2 = ["C"] * 5 + ["G7"] * 3 + ["C"] * 8
    run = [C, E, G5, C6, E6, G6, C7, -C7]
    return (a1 + a2 + a1 + b2) * 2 + run, (ca1 + ca2 + ca1 + cb2) * 2 + ["C"] * 8


def _surprise():
    """The Surprise Symphony, second movement (Haydn, 1791) in C, one beat per eighth note: the tiptoe tune, the tune
    again up to the famous bang (beat 62), then the tune once more with an ending of our own."""
    B4 = 71
    p1 = [C5, C5, E5, E5, G5, G5, E5, -E5, F5, F5, D5, D5, B4, B4, G4, -G4]
    p2 = [C5, C5, E5, E5, G5, G5, E5, -E5, C6, C6, 78, 78, G5, -G5, 0, 0]
    bang = p2[:12] + [G5, 0, G6, -G6]
    end = p2[:8] + [G5, F5, E5, D5, C5, -C5, C6, -C6]
    c1 = ["C"] * 8 + ["G7"] * 8
    c2 = ["C"] * 8 + ["C"] * 2 + ["D7"] * 2 + ["G"] * 4
    ce = ["C"] * 8 + ["G7"] * 4 + ["C"] * 4
    return p1 + p2 + p1 + bang + p1 + end, c1 + c2 + c1 + c2 + c1 + ce


def _prelude():
    """Prelude in C (Bach, Well-Tempered Clavier I, 1722), an octave up, one beat per sixteenth note: bars 1 to 11 with
    each bar's figure played once, so every marble plays one whole bar on its way down 8 steps, then a run up in C."""
    bars = [(60, 64, 67, 72, 76, "C"), (60, 62, 69, 74, 77, "Dm"), (59, 62, 67, 74, 77, "G7"), (60, 64, 67, 72, 76, "C"),
            (60, 64, 69, 76, 81, "Am"), (60, 62, 66, 69, 74, "D7"), (59, 62, 67, 74, 79, "G"), (59, 60, 64, 67, 72, "C"),
            (57, 60, 64, 67, 72, "Am"), (50, 57, 62, 66, 72, "D7"), (55, 59, 62, 67, 71, "G")]
    mel, ch = [], []
    for a, b, c, d, e, name in bars:
        mel += [n + 12 for n in (a, b, c, d, e, c, d, e)]
        ch += [name] * 8
    return mel + [C5, E5, G5, C6, E6, G6, C7, -C7], ch + ["C"] * 8


def _fifth():
    """Beethoven's Fifth, the opening (1808), moved from C minor to A minor, one beat per eighth note (the held notes are
    shorter than the orchestra's), closed with the four-note knock on E and A."""
    B4 = 71
    E, F, C, A, D6, B5 = E5, F5, C6, A5, 86, 83
    s1 = [E, E, E, C5, -C5, -C5, -C5, 0, D5, D5, D5, B4, -B4, -B4, -B4, 0]
    a = [E, E, E, C5, F, F, F, E, C, C, C, A, -A, -A, -A, 0]
    b = [E, E, E, B4, F, F, F, E, D6, D6, D6, B5, -B5, -B5, -B5, 0]
    c = [E6, E6, D6, C, E6, E6, D6, C, E6, E6, D6, C, -C, 0, 0, A, -A, 0, 0, F, -F, 0, 0] + [E, -E, -E, -E, -E, -E, 0, 0]
    d = [F, F, F, D5, -D5, -D5, -D5, 0, E, E, E, C5, -C5, -C5, -C5, 0]
    end = [E, E, E, A, -A, -A]
    cs = ["Am"] * 8 + ["E7"] * 8 + ["Am"] * 16 + ["E7"] * 16
    cc = ["Am"] * 19 + ["F"] * 4 + ["E7"] * 8
    return s1 + a + b + c + d + end, cs + cc + ["Dm"] * 8 + ["Am"] * 8 + ["E7"] * 3 + ["Am"] * 3


_moon_mel, _moon_ch = _moonlight()
_tell_mel, _tell_ch = _tell()
_sur_mel, _sur_ch = _surprise()
_pre_mel, _pre_ch = _prelude()
_fif_mel, _fif_ch = _fifth()
MOON_MARBLES = [(250, 250, 255), (150, 205, 255), (214, 188, 255), (255, 236, 190), (150, 236, 236), (255, 196, 226),
                (120, 160, 255)]

SONGS = {
    # Dec 23 2026: the classic staircase five more times, each with its own number, size and colours of tiles, camera,
    # studio, number of marbles and song (all new to the channel)
    "moonlight-sonata": dict(
        name="Moonlight Sonata", file="Marble_Staircase_Moonlight_Sonata", bpm=190.0,
        hue=12, sat=1.25, bright=0.30, words=False, marble_srgb=MOON_MARBLES, glow_decay=0.34,
        tiles=12, dx=2.7, dy=1.9, step=(1.2, 3.6, 0.4, 0.5), tray=(10.5, 5.6),
        tile_srgb=[(196, 226, 255), (130, 196, 255), (84, 150, 255), (84, 96, 240), (140, 84, 232), (214, 110, 236)],
        cam={"CAM_AZ": 124, "CAM_EL": 22, "CAM_DIST": 128, "CAM_TARGET": "20.3,12.8,0"},
        rounds=[1, 2, 4, 12], offsets=[[0], [0, 6], [0, 3, 6, 9], list(range(0, 34, 3))],
        melody=_moon_mel, chords=_moon_ch),
    "william-tell": dict(
        name="William Tell Overture", file="Marble_Staircase_William_Tell_Fast", bpm=320.0,
        hue=-15, sat=1.5, bright=1.1, words=False, marble_shift=3, glow_decay=0.16, vz=0.6,
        tiles=16, dx=2.5, dy=2.1, step=(1.2, 1.9, 1.1, 0.8), tray=(12.0, 6.0),
        tile_srgb=[(255, 226, 60), (255, 160, 30), (250, 84, 40), (236, 40, 80), (222, 40, 150)],
        cam={"CAM_AZ": 60, "CAM_EL": 19, "CAM_DIST": 146, "CAM_TARGET": "23.5,16.5,0"},
        rounds=[1, 2, 4, 14], offsets=[[0], [0, 8], [0, 4, 8, 12], list(range(0, 53, 4))],
        melody=_tell_mel, chords=_tell_ch),
    "surprise-symphony": dict(
        name="Surprise Symphony", file="Marble_Staircase_Surprise_Symphony", bpm=190.0,
        hue=105, sat=1.3, bright=1.05, words=False, marble_shift=2,
        tiles=10, dx=2.9, dy=2.2, step=(1.4, 4.4, 1.0, 1.1), tray=(13.0, 7.0),
        cam={"CAM_AZ": 71, "CAM_EL": 30, "CAM_DIST": 114, "CAM_TARGET": "18.5,10.8,0"},
        rounds=[1, 2, 3, 3, 13], offsets=[[0], [0, 3], [0, 3, 6], [0, 7, 13], list(range(0, 25, 2))],
        rain=dict(phases=[], bursts=[62, 80]), accents={62: 1.7, 63: 1.3, 80: 1.2},
        melody=_sur_mel, chords=_sur_ch),
    "prelude-in-c": dict(
        name="Prelude in C", file="Marble_Staircase_Bach_Prelude", bpm=216.0,
        hue=165, sat=0.45, bright=1.5, words=False, marble_shift=4,
        tiles=8, dx=3.6, dy=2.2, step=(1.7, 6.0, 1.3, 1.5), tray=(10.5, 6.0),
        tile_srgb=[(255, 120, 170), (255, 160, 120), (255, 216, 90), (130, 224, 130), (80, 205, 235), (120, 140, 250),
                   (190, 120, 245)],
        cam={"CAM_AZ": 108, "CAM_EL": 36, "CAM_DIST": 100, "CAM_TARGET": "16.5,8,0"},
        rounds=[1, 3, 5, 15],
        offsets=[[0], [0, 4, 8], [0, 4, 8, 12, 16], [0, 4, 8, 12, 16, 20] + list(range(24, 41, 2))],
        melody=_pre_mel, chords=_pre_ch),
    "beethoven-fifth": dict(
        name="Beethoven's Fifth", file="Marble_Staircase_Beethovens_Fifth", bpm=205.0,
        hue=140, sat=1.5, bright=0.28, words=False, marble_shift=0, finale="Am", glow_decay=0.26,
        tiles=6, dx=4.4, dy=4.2, step=(2.05, 4.2, 1.6, 1.9), tray=(12.5, 6.6),
        tile_srgb=[(255, 236, 110), (255, 178, 30), (255, 110, 20), (240, 50, 30), (176, 20, 44)],
        cam={"CAM_AZ": 50, "CAM_EL": 13, "CAM_DIST": 126, "CAM_TARGET": "19.5,13.6,0", "CAM_FOVY": 30},
        rounds=[1, 2, 3, 5, 6, 17],
        offsets=[[0], [0, 4], [0, 1, 2], [0, 1, 2, 3, 4], [0, 3, 6, 9, 12, 15],
                 [0, 1, 2, 6, 8, 9, 10, 15, 16, 17, 21, 24, 25, 26, 32, 35, 40]],
        melody=_fif_mel, chords=_fif_ch),
    # Dec 14 2026: seven variations of the classic staircase, each changing one thing a viewer sees at a glance
    "clementine": dict(
        name="Oh My Darling, Clementine", file="Marble_Staircase_Clementine_Low_Angle", bpm=138.0,
        hue=150, sat=1.1, bright=0.95, marble_shift=5, words=False,
        # ground level: the camera sits almost on the floor, so the stairs tower over it
        cam={"CAM_AZ": 32, "CAM_EL": 7, "CAM_DIST": 108, "CAM_TARGET": "15.5,11.5,0", "CAM_FOVY": 34},
        rounds=[1, 2, 3, 5, 8], offsets=[[0], [0, 4], [0, 3, 6], [0, 2, 4, 6, 8], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_cle_mel, chords=_cle_ch),
    "my-bonnie": dict(
        name="My Bonnie Lies Over the Ocean", file="Marble_Staircase_My_Bonnie_From_Above", bpm=150.0,
        hue=-150, sat=1.0, bright=1.0, marble_shift=9, words=False,
        # bird's-eye: looking down on the stairs from high above
        cam={"CAM_AZ": 34, "CAM_EL": 62, "CAM_DIST": 126, "CAM_TARGET": "15.5,8.5,0", "CAM_FOVY": 30},
        rounds=[1, 2, 3, 5, 8], offsets=[[0], [0, 6], [0, 6, 12], [0, 5, 10, 15, 20], [0, 3, 6, 9, 12, 15, 18, 21]],
        melody=_bon_mel, chords=_bon_ch),
    "michael-row": dict(
        name="Michael, Row the Boat Ashore", file="Marble_Staircase_Michael_Row_Reverse_Rainbow", bpm=126.0,
        hue=-40, sat=0.9, bright=1.05, marble_shift=2, words=False, reverse=True,
        rounds=[1, 2, 3, 5, 8], offsets=[[0], [0, 6], [0, 5, 10], [0, 3, 6, 9, 12], [0, 2, 4, 6, 8, 10, 12, 14]],
        melody=_mic_mel, chords=_mic_ch),
    "swan-lake": dict(
        name="Swan Lake", file="Marble_Staircase_Swan_Lake_Glass_Marbles", bpm=150.0,
        hue=30, sat=0.8, bright=0.75, marble_shift=1, words=False, mat="glass",
        rounds=[1, 2, 3, 5, 8], offsets=[[0], [0, 5], [0, 4, 8], [0, 3, 6, 8, 10], [0, 1, 2, 4, 5, 6, 8, 9]],
        melody=_swan_mel, chords=_swan_ch),
    "skip-to-my-lou": dict(
        name="Skip to My Lou", file="Marble_Staircase_Skip_to_My_Lou_Neon", bpm=168.0,
        hue=60, sat=1.3, bright=0.38, words=False, mat="neon", marble_srgb=NEON_MARBLES,
        rounds=[1, 2, 3, 5, 8], offsets=[[0], [0, 4], [0, 3, 6], [0, 2, 4, 6, 8], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_skip_mel, chords=_skip_ch),
    "westminster-chimes": dict(
        name="Westminster Chimes", file="Marble_Staircase_Midnight_Chimes_Glow_in_the_Dark", bpm=132.0,
        hue=40, sat=1.0, bright=0.5, words=False, mat="glow", dim=0.10, glow_decay=0.55, marble_srgb=GLOW_MARBLES,
        rounds=[1, 2, 3, 5, 8], offsets=[[0], [0, 6], [0, 5, 10], [0, 4, 8, 12, 16], [0, 2, 4, 6, 8, 9, 11, 12]],
        melody=_west_mel, chords=_west_ch),
    "yankee-doodle": dict(
        name="Yankee Doodle",
        file="Marble_Staircase_Yankee_Doodle_Head_On",
        bpm=120.0,
        hue=-70.0,
        sat=1.1,
        marble_shift=3,
        words=False,
        # head-on: from the tray end, looking up the stairs at the chute, so the marbles hop toward the camera
        cam={"CAM_AZ": 86, "CAM_EL": 28, "CAM_DIST": 72, "CAM_TARGET": "15,10.5,0", "CAM_FOVY": 30},
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 4], [0, 4, 8], [0, 2, 4, 6, 8], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_yd_mel,
        chords=_yd_ch,
    ),
    "twinkle": dict(
        name="Twinkle Twinkle Little Star",
        file="Marble_Staircase_Twinkle",
        bpm=112.5,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 1], [0, 1, 2], [0, 1, 2, 3, 4], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_tw_mel,
        chords=_tw_ch,
    ),
    "jingle-bells": dict(
        name="Jingle Bells",
        file="Marble_Staircase_Jingle_Bells",
        bpm=112.5,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 3], [0, 2, 4], [0, 2, 3, 5, 7], [0, 1, 2, 4, 5, 7, 8, 10]],
        melody=_jb_mel,
        chords=_jb_ch,
    ),
    "mary-lamb": dict(
        name="Mary Had a Little Lamb",
        file="Marble_Staircase_Mary_Had_a_Little_Lamb",
        bpm=112.5,
        hue=100.0,
        sat=0.9,
        marble_shift=1,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 3], [0, 3, 6], [0, 2, 4, 6, 8], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_ml_mel,
        chords=_ml_ch,
    ),
    "old-macdonald": dict(
        name="Old MacDonald Had a Farm",
        file="Marble_Staircase_Old_MacDonald",
        bpm=120.0,
        hue=-95.0,
        sat=0.7,
        marble_shift=5,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 1], [0, 2, 4], [0, 1, 2, 3, 4], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_om_mel,
        chords=_om_ch,
    ),
    "frere-jacques": dict(
        name="Frère Jacques (Are You Sleeping)",
        file="Marble_Staircase_Frere_Jacques",
        bpm=112.5,
        hue=40.0,
        bright=0.35,
        marble_shift=7,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 2], [0, 1, 2], [0, 1, 2, 4, 5], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_fj_mel,
        chords=_fj_ch,
    ),
    "joy-to-the-world": dict(
        name="Joy to the World",
        file="Marble_Staircase_Joy_to_the_World",
        bpm=112.5,
        hue=130.0,
        sat=1.7,
        bright=0.45,
        marble_shift=4,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 3], [0, 2, 4], [0, 1, 3, 4, 6], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_jw_mel,
        chords=_jw_ch,
    ),
    "this-old-man": dict(
        name="This Old Man",
        file="Marble_Staircase_This_Old_Man",
        bpm=168.0,
        hue=150.0,
        sat=1.2,
        marble_shift=8,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 5], [0, 4, 8], [0, 3, 6, 9, 12], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_om2_mel,
        chords=_om2_ch,
    ),
    "silent-night": dict(
        name="Silent Night",
        file="Marble_Staircase_Silent_Night",
        bpm=150.0,
        hue=172.0,
        sat=1.4,
        bright=0.42,
        marble_shift=11,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 6], [0, 4, 8], [0, 2, 5, 8, 11], [0, 1, 2, 3, 4, 5, 6, 7]],
        melody=_sn_mel,
        chords=_sn_ch,
    ),
    "mary-lamb-longform": dict(
        name="Mary Had a Little Lamb",
        file="Marble_Staircase_Mary_Had_a_Little_Lamb",
        bpm=112.5,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 3], [0, 2, 4], [0, 2, 3, 5, 7], [0, 1, 2, 4, 5, 7, 8, 10]],
        melody=_marylf_mel,
        chords=_marylf_ch,
    ),
    "old-macdonald-longform": dict(
        name="Old MacDonald Had a Farm",
        file="Marble_Staircase_Old_MacDonald",
        bpm=112.5,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 3], [0, 2, 4], [0, 2, 3, 5, 7], [0, 1, 2, 4, 5, 7, 8, 10]],
        melody=_omlf_mel,
        chords=_omlf_ch,
    ),
    "joy-to-the-world-longform": dict(
        name="Joy to the World",
        file="Marble_Staircase_Joy_to_the_World",
        bpm=112.5,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 3], [0, 2, 4], [0, 2, 3, 5, 7], [0, 1, 2, 4, 5, 7, 8, 10]],
        melody=_joylf_mel,
        chords=_joylf_ch,
    ),
    "deck-the-halls": dict(
        name="Deck the Halls",
        file="Marble_Staircase_Deck_the_Halls",
        bpm=112.5,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 4], [0, 3, 6], [0, 2, 4, 6, 8], [0, 2, 3, 5, 7, 9, 11, 14]],
        melody=_deck_mel,
        chords=_deck_ch,
    ),
    "merry-christmas": dict(
        name="We Wish You a Merry Christmas",
        file="Marble_Staircase_We_Wish_You_a_Merry_Christmas",
        bpm=112.5,
        rounds=[1, 2, 3, 5, 8],
        offsets=[[0], [0, 3], [0, 2, 4], [0, 2, 3, 5, 7], [0, 1, 2, 4, 5, 7, 8, 10]],
        melody=_merry_mel,
        chords=_merry_ch,
    ),
    # Dec 13 2026: the classic staircase made twice as long (16 tiles), one marble, then 4, then 16 on every tile
    "oh-susanna": dict(
        name="Oh! Susanna",
        file="Marble_Staircase_Oh_Susanna_16_Tiles",
        bpm=126,
        tiles=16, dx=2.6, dy=1.9, tray=(11.0, 6.0),
        rounds=[1, 4, 16],
        offsets=[[0], [0, 2, 4, 6], list(range(16))],
        melody=_sus_mel,
        chords=_sus_ch,
        hue=40, sat=0.9,
        marble_shift=5,
        cam=dict(CAM_TARGET="23.5,16.5,0.5", CAM_DIST=158),
        words=False,
    ),
    # Dec 13 2026: the classic 8-tile staircase, but after the first marble it rains marbles: each falls from above the
    # frame onto any tile, lands on a beat and hops down from there; light at first, then a downpour
    "itsy-bitsy-spider": dict(
        name="The Itsy Bitsy Spider",
        file="Marble_Staircase_Itsy_Bitsy_Spider_Rain",
        bpm=132,
        rounds=[1],
        offsets=[[0]],
        rain=dict(seed=3, phases=[(4, 16, 0.4), (16, 40, 0.85), (40, 56, 1.5)], z=2.7, weight=1.2),
        tray=(13.0, 6.5),
        melody=_spi_mel,
        chords=_spi_ch,
        hue=-120, sat=0.8, bright=0.75,
        marble_shift=6,
        words=False,
    ),
    # Dec 15 2026: the 16-tile Oh! Susanna staircase (26K views) made longer still: 24 tiles that fill the frame from top to
    # bottom, from the same angle
    "round-the-mountain": dict(
        name="She'll Be Coming 'Round the Mountain",
        file="Marble_Staircase_24_Tiles_Round_the_Mountain",
        bpm=170,
        tiles=24, dx=2.35, dy=2.1, tray=(10.5, 7.0),
        rounds=[1, 4, 24],
        offsets=[[0], [0, 2, 4, 6], list(range(24))],
        melody=_rtm_mel,
        chords=_rtm_ch,
        hue=75, sat=1.0, bright=0.65,
        marble_shift=1,
        cam=dict(CAM_TARGET="31.2,23.8,-1.2", CAM_DIST=188, CAM_FOG=240),
        words=False,
    ),
}

def beats_needed(song, tiles=8):
    return sum(offs[-1] + tiles for offs in song["offsets"])
