"""The Dragon Under the Hill: Polish legend of the Wawel Dragon (Smok Wawelski; told in Wincenty Kadlubek's chronicle,
c. 1200, and the shoemaker's version since the 16th century), retold for Fedora Fables in the Pearl Vase "(no outline)"
look. A dragon in the cave under the king's castle eats the town's cattle and sheep and every knight sent in. A
shoemaker's apprentice stuffs a sheepskin with sulfur; the dragon swallows it, drinks half the river and bursts. The
cave is still under Wawel Hill in Krakow, with a metal dragon outside that breathes real fire.

Narration: GJ's ElevenLabs read (narration.mp3, Dec 6 2026), timed by ../myth-kit/ext_voice.py. STORY lines are
(scene, caption) in screen order; the captions match the read word for word.
"""
TITLE = 'The Dragon Under the Hill'
THUMB_T = ('swallowed', 1.0)
THUMB_CAPTION = False
YOUTUBE = dict(title='A Shoemaker Killed a Dragon With One Sheep',
               description="Knights and princes all failed against the dragon of Wawel Hill. A shoemaker's apprentice beat it with a needle and thread.\n\nBased on the Polish legend of the Wawel Dragon.\n\n#shorts #legend #folklore #dragon")
MUSIC_DB = -19.0
# a bold, galloping bed: G minor, Gm - Eb - F - D
MUSIC = dict(BPM=104, PROG=[(43, (67, 70, 74)), (39, (63, 67, 70)), (41, (65, 69, 72)), (38, (62, 66, 69))],
             ARP=(0, 2, 1, 2, 0, 2, 3, 2))
STORY = {
    'name': 'wawel',
    'hook': ('', ''),
    'lines': [
        ('cave', "A dragon lived in a cave under the king's castle."),
        ('cattle', "Every week, it crawled out and ate the town's cattle."),
        ('sheep', "When the cattle ran out, it started on the sheep."),
        ('knights', "The king's knights rode into the cave, one after another."),
        ('noneback', "None of them came back."),
        ('promise', "So the king made a promise."),
        ('daughter', "Whoever killed the dragon would marry his daughter."),
        ('princes', "Princes came from every kingdom. All of them failed."),
        ('apprentice', "Then a poor shoemaker's apprentice walked up to the castle."),
        ('nosword', "He didn't have a sword. He had a sheepskin, a needle, and a sack of sulfur."),
        ('stuffed', "That night, he stuffed the sheepskin full of sulfur and sewed it shut."),
        ('dawn', "At dawn, he left it outside the cave."),
        ('swallowed', "The dragon smelled breakfast and swallowed it whole."),
        ('burn', "A few minutes later, its stomach started to burn."),
        ('river', "It ran to the river and drank."),
        ('drank1', "And drank."),
        ('drank2', "And drank."),
        ('half', "It drank until half the river was gone."),
        ('bang', "Then, with one enormous bang, the dragon burst."),
        ('married', "The shoemaker married the princess."),
        ('still', "And the cave is still there, under Wawel Hill in Kraków."),
        ('statue', "Outside it stands a metal dragon that breathes real fire every few minutes."),
    ],
}

EVENTS = [
    ('cave', 0, 0.3, 'thud', 0.3),
    ('cattle', 0, 0.4, 'yell', 0.2),
    ('knights', 0, 0.1, 'horn', 0.3),
    ('noneback', 0, 0.3, 'thud', 0.3),
    ('promise', 0, 0.2, 'ding', 0.2),
    ('princes', 1, 0.0, 'slap', 0.25),
    ('nosword', 1, 0.0, 'pop', 0.2),
    ('stuffed', 0, 0.3, 'rip', 0.2),
    ('swallowed', 0, 0.6, 'slap', 0.3),
    ('burn', 0, 0.4, 'buzz', 0.2),
    ('drank1', 0, 0.0, 'pop', 0.2),
    ('drank2', 0, 0.0, 'pop', 0.25),
    ('bang', 0, 0.5, 'thud', 0.5),
    ('married', 0, 0.2, 'ding', 0.25),
    ('statue', 0, 0.6, 'wind', 0.3),
]
