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

Both melodies are public domain and written from published sources, not from recordings:
- O Christmas Tree: the English tune as printed in "Singing Together", BBC, Autumn 1960 (ABC in F, L:1/8),
  moved up to C, sung A A B A.
- Pop Goes the Weasel: the sung tune (G G A A B D B G ...), as in Ryan's Mammoth Collection (1883) with the sung
  pick-ups, moved to C.
"""

G4, A4, B4 = 67, 69, 71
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


VOICING = {
    "C": dict(bass=48, inner=[64, 67, 60], sp=[84, 88, 91]),
    "F": dict(bass=41, inner=[69, 60, 65], sp=[89, 93, 84]),
    "G": dict(bass=43, inner=[59, 62, 67], sp=[86, 91, 83]),
    "G7": dict(bass=43, inner=[59, 65, 67], sp=[86, 89, 91]),
    "Dm": dict(bass=50, inner=[62, 65, 69], sp=[86, 89, 93]),
    "Am": dict(bass=45, inner=[60, 64, 69], sp=[84, 88, 93]),
}
GAINS = [1.0, 0.55, 0.30, 0.26, 0.22, 0.17, 0.15, 0.13]

_tree_mel, _tree_ch = _christmas_tree()
_weasel_mel, _weasel_ch = _weasel()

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
}
