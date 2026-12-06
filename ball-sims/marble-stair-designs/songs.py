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


VOICING = {
    "C": dict(bass=48, inner=[64, 67, 60], sp=[84, 88, 91]),
    "F": dict(bass=41, inner=[69, 60, 65], sp=[89, 93, 84]),
    "G": dict(bass=43, inner=[59, 62, 67], sp=[86, 91, 83]),
    "G7": dict(bass=43, inner=[59, 65, 67], sp=[86, 89, 91]),
    "Dm": dict(bass=50, inner=[62, 65, 69], sp=[86, 89, 93]),
    "Am": dict(bass=45, inner=[60, 64, 69], sp=[84, 88, 93]),
    "C7": dict(bass=48, inner=[64, 70, 60], sp=[84, 88, 94]),
}
GAINS = [1.0, 0.55, 0.30, 0.26, 0.22, 0.17, 0.15, 0.13]

_tree_mel, _tree_ch = _christmas_tree()
_weasel_mel, _weasel_ch = _weasel()
_saints_mel, _saints_ch = _saints()
_morning_mel, _morning_ch = _morning()

SONGS = {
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
}
