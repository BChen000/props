"""Urashima Taro: Japanese folktale (told since the Nihon Shoki, 8th century), retold for Fedora Fables in the Pearl
Vase "(no outline)" look. A young fisherman saves a turtle, which carries him to the sea princess's palace. After
three days he goes home with a box he must never open, and finds that three hundred years have passed. He opens it,
and a white cloud turns him into an old man: the box was holding his years.

Narration: GJ's ElevenLabs read (narration.mp3, Dec 5 2026), timed by ../myth-kit/ext_voice.py.
"""
TITLE = 'Urashima Taro'
THUMB_T = ('old', 0.9)
THUMB_CAPTION = False
YOUTUBE = dict(title='He Visited the Sea for Three Days. 300 Years Passed.',
               description="A young fisherman saves a turtle, and it carries him to a palace at the bottom of the sea. Three days later he goes home with a small box he must never open.\n\nBased on the Japanese folktale of Urashima Taro.\n\n#shorts #folklore #japanesefolklore #mythology")
MUSIC_DB = -18.0
# a gentle pentatonic bed: A minor, Am - F - G - Em
MUSIC = dict(BPM=84, PROG=[(45, (69, 72, 76)), (41, (65, 69, 72)), (43, (67, 71, 74)), (40, (64, 67, 71))],
             ARP=(0, 2, 1, 2, 0, 1, 2, 1))
STORY = {
    'name': 'urashima',
    'hook': ('', ''),
    'lines': [
        ('saved', "A young fisherman once saved a turtle from a group of kids on the beach."),
        ('next', "The next day, the turtle came back."),
        ('princess', "\"The princess of the sea wants to thank you.\""),
        ('down', "It carried him down to a palace at the bottom of the ocean."),
        ('feast', "There were feasts, music, and fish that danced."),
        ('missed', "After three days, he missed his mother."),
        ('gift', "The princess gave him a small lacquered box."),
        ('never', "\"Whatever happens, never open it.\""),
        ('home', "The turtle carried him home."),
        ('different', "But his village looked different."),
        ('face', "He didn't know a single face."),
        ('asked', "He asked an old man about his mother."),
        ('frowned', "The old man frowned. \"That family lived here three hundred years ago.\""),
        ('years', "Three days under the sea had been three hundred years on land."),
        ('sat', "He sat on the sand and looked at the box."),
        ('opened', "He opened it."),
        ('cloud', "A white cloud poured out,"),
        ('old', "and in a moment, he was an old man with a long white beard."),
        ('holding', "The box had been holding his years."),
    ],
}

EVENTS = [
    ('saved', 0, 0.2, 'yell', 0.2),
    ('next', 0, 0.3, 'splash', 0.3),
    ('down', 0, 0.2, 'splash', 0.35), ('down', 0, 0.8, 'whoosh', 0.25),
    ('feast', 0, 0.2, 'ding', 0.2),
    ('gift', 0, 0.4, 'ding', 0.2),
    ('home', 0, 0.3, 'splash', 0.25),
    ('different', 0, 0.2, 'wind', 0.2),
    ('years', 0, 0.2, 'whoosh', 0.3),
    ('opened', 0, 0.3, 'click', 0.3),
    ('cloud', 0, 0.0, 'puff', 0.45), ('cloud', 0, 0.4, 'wind', 0.3),
    ('old', 0, 0.3, 'boing', 0.2),
    ('holding', 0, 0.3, 'wind', 0.2),
]
