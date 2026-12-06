"""Songs for the triple staircase. Add a song by adding an entry to SONGS.

Three lanes of 16 tiles. Every marble hits one tile per beat, and each lane has its own line: a marble on lane L at
beat b plays `lines[L][b]`. Notes are MIDI numbers (72 = C5); a negative number holds the previous note (a soft
sparkle an octave up instead of a new strike). The lowest marble on a lane plays its line; more marbles on the same
lane at the same beat add the chord's bass and chord tones (see VOICING), so a crowded lane sounds fuller.

lanes    0 is at the back, 2 in front (nearest the camera)
rounds   per round, the marbles as (lane, beat offset from the round's start); rounds follow each other with no gap,
         so a song needs sum(max offset + 16) beats
chords   one chord name per beat (keys of VOICING)
cam      optional camera for this song: {"CAM_TARGET": "x,y,z", "CAM_AZ": deg, "CAM_EL": deg, "CAM_DIST": d}
hue, sat, bright   the studio colour (../marble-raytrace-kit/look.py's set_hue)

The melody is public domain:
- Three Blind Mice: the traditional round (first printed in Ravenscroft's Deuteromelia, 1609), in the 6/8 form
  sung today, in C, one beat per eighth note, written from the tune, not from a recording.
"""

VOICING = {"C": dict(bass=48, mid=[55, 64], sp=[88, 91]), "G": dict(bass=43, mid=[55, 62], sp=[86, 91]),
           "G7": dict(bass=43, mid=[53, 59], sp=[86, 89]), "F": dict(bass=41, mid=[57, 60], sp=[89, 93])}


def _three_blind_mice():
    """The round in three voices, each entering four bars (24 beats) after the one before; all three end together
    on bar 16. Voice 1 (front) sings A B C A, voice 2 (middle) A B C, voice 3 (back) A B."""
    C5, D5, E5, F5, G5, A5, B5, C6 = 72, 74, 76, 77, 79, 81, 83, 84
    A = [E5, -E5, -E5, D5, -D5, -D5, C5, -C5, -C5, -C5, -C5, -C5,          # Three blind mice,
         E5, -E5, -E5, D5, -D5, -D5, C5, -C5, -C5, -C5, -C5, -C5]          # three blind mice,
    B = [G5, -G5, -G5, F5, -F5, F5, E5, -E5, -E5, -E5, -E5, -E5,          # see how they run,
         G5, -G5, -G5, F5, -F5, F5, E5, -E5, -E5, -E5, -E5, G5]           # see how they run. They
    Cc = [C6, -C6, C6, B5, A5, B5, C6, -C6, G5, G5, -G5, G5,              # all ran af-ter the far-mer's wife, who
          C6, -C6, C6, B5, A5, B5, C6, -C6, G5, G5, -G5, G5]              # cut off their tails with a carv-ing knife. Did
    v1 = A + B + Cc + A
    v2 = [-E5] * 24 + A + B + Cc
    v3 = [-E5] * 48 + A + B
    v2[-1] = -G5                       # everyone ends together: no pick-up after the last bar
    v1[-1], v3[-1] = -C5, -E5
    bar_odd = ["C", "C", "C", "G7", "G7", "G7"]
    chords = (bar_odd + ["C"] * 6) * 8
    return [v3, v2, v1], chords


def _round_entries():
    """Voice 1 on lane 2 from beat 0, voice 2 on lane 1 from beat 24, voice 3 on lane 0 from beat 48: a marble every
    16 beats keeps each lane's line going (a marble crosses its 16 tiles in 16 beats); everything ends on beat 96. In
    the last four bars every lane gets extra marbles, which add the bass and chord tones."""
    e = [(2, b) for b in (0, 16, 32, 48, 64, 80)]
    e += [(1, b) for b in (24, 40, 56, 72, 80)]
    e += [(0, b) for b in (48, 64, 80)]
    e += [(lane, b) for lane in (0, 1, 2) for b in (74, 78) if (lane, b) not in e]
    return sorted(e, key=lambda x: (x[1], -x[0]))


_tbm_lines, _tbm_ch = _three_blind_mice()

SONGS = {
    "three-blind-mice": dict(
        name="Three Blind Mice",
        file="Marble_Triple_Stairs_Three_Blind_Mice",
        bpm=180.0,
        hue=20.0, sat=1.3, bright=0.45,
        cam={"CAM_TARGET": "23.5,9.0,0.0", "CAM_AZ": 58, "CAM_EL": 24, "CAM_DIST": 140},
        lines=_tbm_lines,
        chords=_tbm_ch,
        rounds=[_round_entries()],
    ),
}


def beats_needed(song, tiles=16):
    return sum(max(o for _, o in ents) + tiles for ents in song["rounds"])
