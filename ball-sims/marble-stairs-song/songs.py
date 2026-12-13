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


_sus_mel, _sus_ch = _susanna()
_spi_mel, _spi_ch = _spider()

SONGS = {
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
}


def beats_needed(song, tiles=8):
    return sum(offs[-1] + tiles for offs in song["offsets"])
