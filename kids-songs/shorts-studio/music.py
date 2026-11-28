"""shorts-studio music: a soft piano bed under the whole Short, synthesized with numpy (no samples).

A four-chord progression, each chord held for four beats: the root an octave down on the first beat of each chord, and
an arpeggio note an octave up on every beat (root, third, fifth, third). Every note is a sine with two quieter
harmonics, a 1/80 s attack and a slow 1.6/s decay. It starts at full level right away (1.5 s fade-in), swells to 1.6x
over the last stretch, and is peak-normalized to 0.25 so the voice sits on top.

  python music.py AUD_DIR [sinister|tense|wholesome]    -> AUD_DIR/music.wav, as long as AUD_DIR/durs.json + 1.5 s
"""
import json
import os
import sys

import numpy as np
import soundfile as sf

# --------------------------------------------------------------------------- settings
SR = 24000
TAIL = 1.5                                   # seconds past the end of the narration
PROGS = {                                    # mood -> (four chords as MIDI notes, seconds per beat)
    'sinister': ([[50, 53, 57], [49, 52, 56], [46, 50, 53], [45, 48, 52]], 1.0),    # Dm, C#m, Bb, Am
    'tense': ([[57, 60, 64], [56, 60, 63], [53, 57, 60], [52, 56, 59]], .75),       # Am, Ab, F, E
    'wholesome': ([[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]], .7),    # C, G, Am, F
}
BASS_LEN, BASS_AMP = 3, 0.10                 # the root an octave down, on the first beat of each chord
ARP_LEN, ARP_AMP = 2.5, 0.05                 # one arpeggio note an octave up on every beat
ARP = [0, 1, 2, 1]                           # chord tones of the arpeggio
SWELL_AT, SWELL_OVER, SWELL = 0.72, 0.15, 0.6   # from 72 % of the way in, over 15 % of the length, up to 1.6x
FADE_IN, FADE_OUT = 1.5, 2.0
PEAK_DIV = 4                                 # peak level 1/4


def bed(tot, mood='sinister'):
    n = int(tot * SR)
    out = np.zeros(n)

    def note(f, t0, d, amp):
        i0 = int(t0 * SR)
        m = min(int(d * SR), n - i0)
        if m <= 0:
            return
        t = np.arange(m) / SR
        w = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.1 * np.sin(6 * np.pi * f * t)) * np.exp(-t * 1.6) * (1 - np.exp(-t * 80))
        out[i0:i0 + m] += amp * w

    def A(m):
        return 440 * 2 ** ((m - 69) / 12)

    prog, beat = PROGS[mood]
    t, k = 0.0, 0
    while t < tot:
        ch = prog[(k // 4) % 4]
        lift = 1.0 + SWELL * min(1, max(0, (t - tot * SWELL_AT) / (tot * SWELL_OVER)))
        if k % 4 == 0:
            note(A(ch[0] - 12), t, BASS_LEN, BASS_AMP * lift)
        note(A(ch[ARP[k % 4]] + 12), t, ARP_LEN, ARP_AMP * lift)
        t += beat
        k += 1
    fade = np.minimum(1, np.minimum(np.arange(n) / SR / FADE_IN, (n - np.arange(n)) / SR / FADE_OUT))
    out *= fade
    out /= np.abs(out).max() * PEAK_DIV
    return out


def make(durs, mood, path):
    """durs: the shot lengths in seconds -> a WAV of the bed, TAIL seconds longer than their sum."""
    sf.write(path, bed(sum(durs) + TAIL, mood), SR)
    return path


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    aud = sys.argv[1]
    print('wrote', make(json.load(open(os.path.join(aud, 'durs.json'))), sys.argv[2] if len(sys.argv) > 2 else 'sinister',
                        os.path.join(aud, 'music.wav')))
