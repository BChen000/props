"""The Giant King: Norse myth (Thor's visit to the giant king of Utgard, told in the Prose Edda, 13th century, from much
older poems), retold for Fedora Fables in the Pearl Vase "(no outline)" look. The giants laugh at how small Thor is
and set him three tests: empty a drinking horn, lift the king's cat, wrestle the king's old nanny. He loses all
three. At the gate next morning the giant king tells him the truth: the horn's far end was in the ocean, the cat was
the serpent that circles the world, and the old woman was Old Age. Then the castle vanishes. The ending answers the
hook (how the strongest god lost to a horn, a cat and an old lady) and why the sea goes out every day.

STORY lines are (scene, caption), (scene, caption, what the narrator says) or (scene, caption, what he says,
dict(speed=, gap=, commas=)), in screen order (../ballhead-toon/voice.py). Voice rules (GJ, Dec 1-4): every comma a
real pause, statements end lower, questions rise, exclamations get one sharp accent and nothing sounds like moaning.
Dec 4: our own narrator voice (../myth-kit/narrator.py), and every sentence lands low on what you can hear.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'myth-kit'))
import narrator  # noqa: E402


TITLE = 'The Giant King'
THUMB_T = ('pulled', 1.2)
THUMB_CAPTION = True
YOUTUBE = dict(title='Why the Sea Goes Out Every Day',
               description="Thor, the god of thunder, loses three contests in one night: to a drinking horn, a cat and an old lady. The next morning, the giant king tells him what really happened.\n\nBased on the Norse myth of Thor's visit to Utgard-Loki, the giant king.\n\n#shorts #norsemythology #thor #mythology")
VOICE = narrator.VOICE          # our own narrator voice, every sentence landed low (GJ, Dec 4)
PROSODY = narrator.use()
MUSIC_DB = -18.0
# the bed slower and darker for the giants' hall: D minor, Dm - C - Bb - A
MUSIC = dict(BPM=88, PROG=[(38, (62, 65, 69)), (36, (60, 64, 67)), (34, (58, 62, 65)), (33, (57, 61, 64))],
             ARP=(0, 2, 1, 2, 0, 2, 3, 2))
STORY = {
    'name': 'giant_king',
    'hook': ('', ''),
    'lines': [
        ('hook', "The strongest god in the world lost three contests in one night,"),
        ('three', "to a drinking horn, a cat, and an old lady.", "to a drinking horn, a cat, and an old lady.",
         dict(gap=0.45)),
        ('thor', "You see, Thor, the god of thunder, had marched into the giant king's castle.",
         "You see, Thor, the god of thunder, had marched into the giant king's castle.", dict(gap=0.3)),
        ('tiny', "\"Is that Thor? He's so tiny!\"", "\"Is that Thor? He's so *tiny*!\"", dict(gap=0.35)),
        ('prove', "\"Show us what you can do.\"", "\"Show us what you can do.\"", dict(speed=1.0, gap=0.35)),
        ('horn', "First, they handed him a long drinking horn.", "First, they handed him a long drinking horn.",
         dict(gap=0.25)),
        ('gulp', "\"A real giant empties it in one gulp.\"", "\"A real giant empties it in one gulp.\"",
         dict(gap=0.3)),
        ('drank', "Thor drank until his face turned red,"),
        ('full', "but the horn was still almost full.", "but the horn was still almost full.", dict(speed=1.04, gap=0.35)),
        ('cat', "\"Then lift my cat off the floor.\"", "\"Then lift my cat off the floor.\"", dict(speed=1.02, gap=0.25)),
        ('pulled', "Thor pulled with all his might,"),
        ('paw', "and the cat lifted just one paw.", "and the cat lifted just one paw.", dict(speed=1.04, gap=0.35)),
        ('nanny', "\"Fine. Wrestle my old nanny.\"", "\"Fine. Wrestle my old nanny.\"", dict(gap=0.3)),
        ('lady', "A tiny old woman shuffled out with a cane,"),
        ('knee', "and slammed the god of thunder down onto one knee.",
         "and slammed the god of thunder down onto one knee.", dict(speed=1.03, gap=0.35)),
        ('roared', "The giants roared with laughter.", "The giants roared with laughter.", dict(gap=0.35)),
        ('gate', "But the next morning, the giant king walked him to the gate,"),
        ('truth', "and finally told him the truth.", "and finally told him the truth.", dict(speed=1.0, gap=0.5)),
        ('ocean', "\"The other end of that horn was in the ocean.\"",
         "\"The other end of that horn was in the ocean.\"", dict(speed=1.0, gap=0.35)),
        ('beach', "And the sea had pulled back from every beach in the world.",
         "And the sea had pulled back from every beach in the world.", dict(speed=1.0, gap=0.4)),
        ('serpent', "\"That cat was the serpent that wraps around the whole world.\"",
         "\"That cat was the serpent that wraps around the whole world.\"", dict(speed=1.02, gap=0.25)),
        ('sky', "\"You nearly pulled it into the sky.\"", "\"You nearly pulled it into the sky.\"", dict(speed=1.02, gap=0.35)),
        ('oldage', "\"And that old woman was Old Age herself. Nobody beats her.\"",
         "\"And that old woman was Old Age herself. Nobody beats her.\"", dict(gap=0.3)),
        ('terrified', "\"We were terrified of you.\"", "\"We were terrified of you.\"", dict(speed=1.0, gap=0.4)),
        ('hammer', "Thor raised his hammer,"),
        ('vanished', "but the whole castle vanished into the mist.", "but the whole castle vanished into the mist.",
         dict(gap=0.45)),
        ('why', "That's why the sea still pulls back from the shore every day.",
         "That's why the sea still pulls back from the shore every day.", dict(speed=1.03, gap=0.3)),
        ('refill', "It's still trying to refill after Thor's drink.",
         "It's still trying to refill after Thor's drink.", dict(speed=0.95)),
    ],
}

# sound effects by shot: (scene, shot, seconds into the shot, kind, gain). Kinds: ../ballhead-toon/sound.py's
EVENTS = [
    ('hook', 0, 0.1, 'yell', 0.25),
    ('three', 1, 0.0, 'clink', 0.25), ('three', 2, 0.0, 'boing', 0.25), ('three', 3, 0.0, 'click', 0.25),
    ('thor', 0, 0.2, 'thud', 0.25), ('thor', 0, 0.7, 'thud', 0.25), ('thor', 1, 0.2, 'thud', 0.25),
    ('tiny', 0, 0.0, 'yell', 0.3), ('tiny', 1, 0.0, 'yell', 0.3),
    ('horn', 0, 0.2, 'whoosh', 0.3),
    ('drank', 0, 0.2, 'splash', 0.2), ('drank', 1, 0.1, 'puff', 0.25),
    ('cat', 1, 0.1, 'thud', 0.2),
    ('pulled', 0, 0.3, 'grind', 0.25),
    ('paw', 0, 0.3, 'boing', 0.25), ('paw', 1, 0.0, 'yell', 0.3),
    ('lady', 0, 0.2, 'click', 0.2), ('lady', 0, 0.7, 'click', 0.2),
    ('knee', 0, 0.0, 'slap', 0.3),
    ('roared', 0, 0.0, 'yell', 0.4),
    ('gate', 0, 0.0, 'wind', 0.3),
    ('ocean', 1, 0.0, 'splash', 0.4), ('ocean', 1, 0.5, 'whoosh', 0.3),
    ('beach', 0, 0.0, 'wind', 0.25),
    ('serpent', 0, 0.0, 'grind', 0.2),
    ('sky', 0, 0.2, 'boom', 0.35),
    ('oldage', 1, 0.1, 'ding', 0.25),
    ('hammer', 0, 0.1, 'boom', 0.4), ('hammer', 0, 0.15, 'slap', 0.25),
    ('vanished', 0, 0.0, 'wind', 0.45),
    ('why', 0, 0.0, 'splash', 0.2), ('why', 1, 0.0, 'whoosh', 0.2),
    ('refill', 0, 0.2, 'splash', 0.25),
]
