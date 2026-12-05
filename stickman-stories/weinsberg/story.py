"""The Women of Weinsberg: German legend (the siege of Weinsberg, 1140, told in the Royal Chronicle of Cologne),
retold for Fedora Fables in the Pearl Vase "(no outline)" look. A starving castle surrenders to an angry king, who
lets only the women leave with whatever they can carry on their backs. At dawn each one walks out carrying her husband,
and the king keeps his word. The ending names the hill: the Hill of Faithful Wives.

Narration: GJ's ElevenLabs read (narration.mp3, Dec 5 2026), timed by ../myth-kit/ext_voice.py. STORY lines are
(scene, caption) in screen order; the captions match the read word for word.
"""
TITLE = 'The Women of Weinsberg'
THUMB_T = ('husband', 0.8)
THUMB_CAPTION = False
YOUTUBE = dict(title='The Surrender That Tricked a King',
               description="A starving castle surrenders, and the furious king promises the women one thing: they may leave with whatever they can carry on their backs. The next morning, the gates open.\n\nBased on the German legend of the Women of Weinsberg, from the siege of 1140.\n\n#shorts #history #legend #folklore")
MUSIC_DB = -18.0
# a marching minor bed: E minor, Em - C - D - B
MUSIC = dict(BPM=92, PROG=[(40, (64, 67, 71)), (36, (60, 64, 67)), (38, (62, 66, 69)), (35, (59, 63, 66))],
             ARP=(0, 2, 1, 2, 0, 2, 3, 2))
STORY = {
    'name': 'weinsberg',
    'hook': ('', ''),
    'lines': [
        ('siege', "The king's army had surrounded the castle for weeks,"),
        ('starve', "and the people inside were starving."),
        ('gaveup', "Finally, the castle gave up."),
        ('furious', "The king was furious."),
        ('swore', "He swore every man inside would pay."),
        ('promise', "But he made one promise to the women."),
        ('leave', "\"You may leave, and take whatever you can carry on your back.\""),
        ('gates', "The gates creaked open the next morning."),
        ('expect', "The soldiers expected gold. Silver. Jewels."),
        ('first', "Instead, the first woman walked out bent nearly in half."),
        ('husband', "On her back, she was carrying her husband."),
        ('more', "Behind her came another. And another."),
        ('every', "Every woman in the castle carried a man."),
        ('shout', "The king's officers shouted. \"This is a trick! Stop them!\""),
        ('raised', "But the king raised his hand."),
        ('word', "\"A king's word is a king's word.\""),
        ('laugh', "Then he started to laugh."),
        ('free', "Every man walked free that day."),
        ('hill', "And the hill where they came out is still called the Hill of Faithful Wives."),
    ],
}

EVENTS = [
    ('siege', 0, 0.2, 'horn', 0.3),
    ('gaveup', 0, 0.3, 'flag', 0.0),
    ('furious', 0, 0.1, 'slap', 0.3),
    ('swore', 0, 0.1, 'thud', 0.3),
    ('leave', 0, 0.2, 'ding', 0.2),
    ('gates', 0, 0.2, 'grind', 0.35),
    ('expect', 1, 0.0, 'cash', 0.25), ('expect', 2, 0.0, 'cash', 0.25), ('expect', 3, 0.0, 'cash', 0.25),
    ('first', 0, 0.3, 'thud', 0.2),
    ('husband', 0, 0.2, 'boing', 0.25),
    ('more', 0, 0.0, 'thud', 0.2), ('more', 1, 0.0, 'thud', 0.2),
    ('shout', 0, 0.0, 'yell', 0.35),
    ('raised', 0, 0.2, 'whoosh', 0.25),
    ('laugh', 0, 0.2, 'yell', 0.25),
    ('free', 0, 0.2, 'ding', 0.25),
    ('hill', 0, 0.3, 'wind', 0.2),
]
EVENTS = [e for e in EVENTS if e[3] != 'flag']
