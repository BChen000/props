"""The Ten Suns: Chinese myth (Hou Yi and the ten suns, told since the Huainanzi, 2nd century BC), retold for Fedora
Fables in the Pearl Vase "(no outline)" look. Ten sun brothers take turns crossing the sky until one morning all ten
rise at once and the world starts to burn. The emperor's archer climbs the tallest mountain and shoots them down one by
one, each turning into a three-legged golden crow as it falls. He reaches for his tenth arrow, and it's gone: the
emperor took it, because the world needs one sun. The ending answers the hook (why one sun, and why it hides at night).

STORY lines are (scene, caption), (scene, caption, what the narrator says) or (scene, caption, what he says,
dict(speed=, gap=, commas=)), in screen order (../ballhead-toon/voice.py). Voice rules (GJ, Dec 1-4): every comma a
real pause, statements end lower, questions rise, exclamations get one sharp accent and nothing sounds like moaning.
Dec 4: our own narrator voice (../myth-kit/narrator.py), and every sentence lands low on what you can hear.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'myth-kit'))
import narrator  # noqa: E402


TITLE = 'The Ten Suns'
THUMB_T = ('climb', 2.32)
THUMB_CAPTION = True
YOUTUBE = dict(title='Why the Sky Only Has One Sun',
               description='Ten suns rose at once and set the world on fire. One archer climbed the tallest mountain to shoot them down. So why is there still one left?\n\nBased on the Chinese legend of Hou Yi, the archer who shot down the suns.\n\n#shorts #mythology #chinesemythology #folklore')
VOICE = narrator.VOICE          # our own narrator voice, every sentence landed low (GJ, Dec 4)
PROSODY = narrator.use()
MUSIC_DB = -18.0
# the bed in a pentatonic key (D major pentatonic: D E F# A B), a plucked zither line over a slow drum
MUSIC = dict(BPM=92, PROG=[(38, (62, 66, 69)), (35, (59, 62, 66)), (33, (57, 62, 64)), (31, (55, 59, 62))],
             ARP=(0, 1, 2, 3, 2, 1, 0, 2))
STORY = {
    'name': 'ten_suns',
    'hook': ('', ''),
    'lines': [
        ('hook', "He pulled back his bow and aimed it straight at the sun.",
         "He pulled back his bow and aimed it straight at the sun.", dict(speed=1.0, gap=0.3)),
        ('allten', "All ten of them.", "All ten of them.", dict(speed=0.98, gap=0.45)),
        ('brothers', "You see, back then, the sky had ten suns,"),
        ('turns', "ten brothers who took turns, one sun each day.", "ten brothers who took turns, one sun each day.",
         dict(gap=0.3)),
        ('bored', "But one morning, they got bored,"),
        ('together', "and all ten rose at once.", "and all ten rose at once.", dict(speed=1.04, gap=0.4)),
        ('boil', "Rivers boiled away.", "Rivers boiled away.", dict(gap=0.22)),
        ('dust', "Crops turned to dust.", "Crops turned to dust.", dict(speed=1.0, gap=0.22)),
        ('rocks', "Even the rocks began to crack.", "Even the rocks began to crack.", dict(speed=1.05, gap=0.35)),
        ('begged', "The emperor begged them to stop,"),
        ('laughed', "but the suns just laughed.", "but the suns just laughed.", dict(speed=1.05, gap=0.3)),
        ('archer', "So he sent for the greatest archer in the land,"),
        ('climb', "who climbed the tallest mountain and drew his bow.",
         "who climbed the tallest mountain and drew his bow.", dict(speed=1.05, gap=0.3)),
        ('taunt', "\"Go ahead! Your little arrows can't even reach us!\"",
         "\"Go ahead! Your little arrows can't even *reach* us!\"", dict(gap=0.4)),
        ('fire', "He let go.", "He let go.", dict(speed=1.0, gap=0.5)),
        ('burst', "The first sun burst like a firework and fell from the sky.",
         "The first sun burst like a firework and fell from the sky.", dict(speed=1.04, gap=0.25)),
        ('crow', "When it hit the ground, it was just a golden crow with three legs.",
         "When it hit the ground, it was just a golden crow with three legs.", dict(speed=1.04, gap=0.35)),
        ('stopped', "The other suns stopped laughing.", "The other suns stopped laughing.", dict(gap=0.35)),
        ('two', "Two.", "Two.", dict(speed=0.95, gap=0.3)),
        ('three', "Three.", "Three.", dict(speed=0.95, gap=0.3)),
        ('scatter', "They tried to scatter, but he kept firing.", "They tried to scatter, but he kept firing.",
         dict(gap=0.25)),
        ('count', "Four, five, six, seven, eight.", "Four, five, six, seven, eight.", dict(gap=0.3, commas=0.16)),
        ('nine', "Nine!", "Nine!", dict(speed=0.95, gap=0.5)),
        ('last', "Only one sun was left, shaking in the sky.", "Only one sun was left, shaking in the sky.",
         dict(gap=0.4)),
        ('reach', "He reached back for his last arrow,", "He reached back for his last arrow,",
         dict(speed=1.0, gap=0.5)),
        ('gone', "and it was gone.", "and it was gone.", dict(speed=0.95, gap=0.55)),
        ('stole', "The emperor had slipped it out of his quiver.", "The emperor had slipped it out of his quiver.",
         dict(speed=1.02, gap=0.3)),
        ('freeze', "\"Stop! Without one sun, the whole world will freeze!\"",
         "\"Stop! Without one sun, the whole world will *freeze*!\"", dict(gap=0.4)),
        ('lowered', "So the archer lowered his bow,"),
        ('rules', "and the last sun never broke the rules again.", "and the last sun never broke the rules again.",
         dict(speed=1.02, gap=0.45)),
        ('today', "That's why there's only one sun in the sky today.",
         "That's why there's only one sun in the sky today.", dict(speed=1.03, gap=0.3)),
        ('hides', "And why every evening, it hides behind the mountains.",
         "And why every evening, it hides behind the mountains.", dict(gap=0.4)),
        ('incase', "Just in case.", "Just in case.", dict(speed=0.95)),
    ],
}

# sound effects by shot: (scene, shot, seconds into the shot, kind, gain). Kinds: ../ballhead-toon/sound.py's
EVENTS = [
    ('allten', 0, 0.05, 'whoosh', 0.35),
    ('together', 0, 0.25, 'whoosh', 0.4), ('together', 0, 0.55, 'ding', 0.18),
    ('boil', 0, 0.0, 'puff', 0.45), ('boil', 0, 0.45, 'puff', 0.35), ('boil', 0, 0.8, 'puff', 0.3),
    ('dust', 0, 0.1, 'wind', 0.25),
    ('rocks', 0, 0.15, 'grind', 0.4),
    ('fire', 0, 0.25, 'whoosh', 0.55),
    ('burst', 0, 0.1, 'boom', 0.55), ('burst', 0, 0.12, 'pop', 0.45), ('burst', 1, 0.0, 'whoosh', 0.3),
    ('crow', 0, 0.35, 'thud', 0.55), ('crow', 0, 0.38, 'puff', 0.35), ('crow', 1, 0.15, 'boing', 0.3),
    ('two', 0, 0.0, 'whoosh', 0.3), ('two', 0, 0.12, 'boom', 0.5), ('two', 0, 0.13, 'pop', 0.4),
    ('three', 0, 0.0, 'whoosh', 0.3), ('three', 0, 0.12, 'boom', 0.5), ('three', 0, 0.13, 'pop', 0.4),
    ('scatter', 0, 0.1, 'whoosh', 0.35), ('scatter', 1, 0.05, 'whoosh', 0.3), ('scatter', 1, 0.5, 'whoosh', 0.28),
    ('nine', 0, 0.1, 'boom', 0.65), ('nine', 0, 0.11, 'pop', 0.5),
    ('gone', 0, 0.05, 'click', 0.35),
    ('stole', 0, 0.1, 'clink', 0.3),
    ('incase', 0, 0.3, 'pop', 0.35),
]


def events(tl):
    """EVENTS plus one hit per word of 'Four, five, six, seven, eight.' (placed on the words, like the picture)."""
    ev = list(EVENTS)
    caps = tl.get('captions', [])
    for ln in tl['lines']:
        if ln['scene'] != 'count':
            continue
        start = ln['start']
        ws = [c for c in caps if ln['start'] - 0.01 <= c['start'] < ln['end'] + 0.01 for _ in c['text'].split()]
        for c in ws[:5]:
            off = c['start'] - start + 0.05
            ev += [('count', 0, round(off, 3), 'boom', 0.45), ('count', 0, round(off + 0.01, 3), 'pop', 0.35)]
    return ev
