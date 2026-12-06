"""Sussy Steve's struggle yells ("ahhh", "nngh"), made offline with the Kokoro voice, then stretched, pitched and shaken
like someone yanking against a fence. Writes snd/ahh1.ogg ... snd/ahh5.ogg for index.html's cues."""
import os, sys, numpy as np, soundfile as sf, librosa
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'stickman-stories', 'ballhead-toon'))
import voice
SND = os.path.join(HERE, '..', 'snd')
VOICE = os.environ.get('AHH_VOICE', 'am_puck:0.6+am_fenrir:0.4')
TAKES = [  # name, text, speed, semitones, target length (s), shake depth
    ('ahh1', 'Aaaaahhhh! Nngh!', 0.7, 10, 2.0, 0.35),
    ('ahh2', 'Aaahh! Nngh!', 0.8, 5, 1.3, 0.45),
    ('ahh3', 'Nnngh, aahh!', 0.8, 2, 1.2, 0.5),
    ('ahh4', 'Aaaaaah! Hnngh!', 0.75, 11, 1.8, 0.3),
    ('ahh5', 'Hnngh!', 0.85, 1, 0.6, 0.4),
]
os.makedirs(SND, exist_ok=True)
rng = np.random.default_rng(3)
for name, text, spd, st, L, sh in TAKES:
    a = voice.say(text, VOICE, spd).astype(np.float32)
    a = librosa.effects.trim(a, top_db=35)[0]
    a = librosa.effects.time_stretch(a, rate=len(a) / voice.SR / L)
    a = librosa.effects.pitch_shift(a, sr=voice.SR, n_steps=st)
    t = np.arange(len(a)) / voice.SR
    jolt = 1 + sh * np.sin(2 * np.pi * (6.5 + rng.random() * 2) * t) * np.clip(t / 0.2, 0, 1)   # effort pulses
    a = np.tanh(2.2 * a * jolt) / np.tanh(2.2)                                                    # strain grit
    fade = np.minimum(1, (len(a) - np.arange(len(a))) / (0.08 * voice.SR))
    a = a * fade / (np.abs(a).max() + 1e-9) * 0.9
    sf.write(os.path.join(SND, name + '.ogg'), a, voice.SR, format='OGG', subtype='VORBIS')
    print(name, round(len(a) / voice.SR, 2), 's')
