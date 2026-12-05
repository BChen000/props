"""Anansi Buys the Stories: Ashanti folktale (Ghana, West Africa), retold for Fedora Fables in the Pearl Vase
"(no outline)" look. Every story belongs to the Sky God, locked in a golden box. A tiny spider, Anansi, climbs up to
buy them, and the price is the python, the leopard and the hornets. He tricks all three, climbs back up, and the Sky
God opens the box. The ending: why West Africa's old stories are called spider stories.

Narration: GJ's ElevenLabs read (narration.mp3, Dec 5 2026), timed by ../myth-kit/ext_voice.py. Captions follow the
read ("you are", "belonged").
"""
TITLE = 'Anansi Buys the Stories'
THUMB_T = ('back', 0.8)
THUMB_CAPTION = False
YOUTUBE = dict(title='How a Spider Bought Every Story in the World',
               description="Every story in the world belongs to the Sky God, and kings have failed to buy them. Then a tiny spider climbs up and asks for the price.\n\nBased on the Ashanti folktale of Anansi and the Sky God, from Ghana in West Africa.\n\n#shorts #folklore #anansi #mythology")
MUSIC_DB = -18.0
# a bright, bouncy bed: D major, D - G - A - D
MUSIC = dict(BPM=104, PROG=[(38, (62, 66, 69)), (43, (62, 67, 71)), (45, (64, 69, 73)), (38, (62, 66, 69))],
             ARP=(0, 1, 2, 1, 0, 2, 1, 2))
STORY = {
    'name': 'anansi',
    'hook': ('', ''),
    'lines': [
        ('sky', "Long ago, every story in the world belonged to the Sky God."),
        ('box', "He kept them locked in a golden box."),
        ('climb', "One day, a tiny spider named Anansi climbed all the way up to ask for them."),
        ('laughed', "The Sky God laughed. \"Kings have tried to buy them. What can you pay?\""),
        ('price', "\"Name your price.\""),
        ('bring', "\"Bring me the python, the leopard, and the hornets.\""),
        ('plan', "Anansi went home and made a plan."),
        ('bet', "He told the python, \"I bet you are not as long as that palm branch.\""),
        ('tied', "The python stretched out to prove it, and Anansi tied him to the branch."),
        ('pit', "He dug a pit on the leopard's path, and the leopard fell straight in."),
        ('water', "Then he poured water over the hornets' nest and shouted, \"It's raining! Hide in my gourd!\""),
        ('inside', "And every hornet flew inside."),
        ('back', "Anansi climbed back up with all three."),
        ('quiet', "The Sky God went quiet."),
        ('opened', "Then he opened the box."),
        ('why', "That's why, in West Africa, so many old stories are called spider stories."),
        ('belong', "They all belonged to Anansi."),
    ],
}

EVENTS = [
    ('sky', 0, 0.2, 'ding', 0.2),
    ('box', 0, 0.3, 'lock', 0.3),
    ('climb', 0, 0.2, 'boing', 0.2),
    ('laughed', 0, 0.0, 'yell', 0.25),
    ('bring', 1, 0.0, 'thud', 0.2), ('bring', 2, 0.0, 'thud', 0.2), ('bring', 3, 0.0, 'buzz', 0.25),
    ('plan', 0, 0.5, 'ding', 0.25),
    ('tied', 0, 0.8, 'rip', 0.25),
    ('pit', 0, 0.2, 'thud', 0.2), ('pit', 1, 0.0, 'thud', 0.4),
    ('water', 0, 0.2, 'splash', 0.35), ('water', 0, 0.4, 'buzz', 0.3),
    ('inside', 0, 0.2, 'buzz', 0.35), ('inside', 0, 1.0, 'pop', 0.3),
    ('back', 0, 0.2, 'boing', 0.2),
    ('opened', 0, 0.3, 'ding', 0.35),
    ('why', 0, 0.0, 'whoosh', 0.2),
    ('belong', 0, 0.3, 'ding', 0.2),
]
