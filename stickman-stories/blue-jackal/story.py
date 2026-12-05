"""The Blue Jackal: an Indian fable from the Panchatantra (about 200 BC), retold for Fedora Fables in the Pearl Vase
"(no outline)" look. A skinny jackal steals scraps in town, the dogs chase him into a dyer's vat, and he walks back into
the jungle bright blue. Nobody has seen a blue animal, so he tells them the gods made him king, and the lion, the tiger
and the elephant wait on him. To keep his secret he banishes every other jackal. It works until the full moon: his old
pack howls in the distance, and he can't help howling back. The ending answers the hook (how a jackal ruled the jungle
for a month, and why it ended).

STORY lines are (scene, caption), (scene, caption, what the narrator says) or (scene, caption, what he says,
dict(speed=, gap=, commas=)), in screen order (../ballhead-toon/voice.py). Voice rules (GJ, Dec 1-4): every comma a
real pause, statements end lower, questions rise, exclamations get one sharp accent and nothing sounds like moaning.
Dec 4: our own narrator voice (../myth-kit/narrator.py), and every sentence lands low on what you can hear.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'myth-kit'))
import narrator  # noqa: E402


TITLE = 'The Blue Jackal'
THUMB_T = ('blue', 0.9)
THUMB_CAPTION = True
YOUTUBE = dict(title='The Jackal Who Turned Blue and Became King',
               description='A skinny jackal falls into a vat of blue dye, and the whole jungle bows down to him. Even the lion brings him breakfast. It works perfectly, until the full moon.\n\nBased on "The Blue Jackal" from the Panchatantra, India\'s ancient book of fables.\n\n#shorts #fables #panchatantra #folklore')
VOICE = narrator.VOICE          # our own narrator voice, every sentence landed low (GJ, Dec 4)
PROSODY = narrator.use()
MUSIC_DB = -18.0
# the bed over a drone in D with a flat second (D Eb F# G A Bb C), a sitar-ish pluck line, a hand-drum groove
MUSIC = dict(BPM=100, PROG=[(38, (62, 66, 69)), (38, (63, 66, 70)), (36, (60, 63, 67)), (38, (62, 66, 69))],
             ARP=(0, 1, 2, 1, 0, 2, 1, 3))
STORY = {
    'name': 'blue_jackal',
    'hook': ('', ''),
    'lines': [
        ('hook', "For one whole month, the king of the jungle was a jackal.",
         "For one whole month, the king of the jungle was a jackal.", dict(speed=1.04, gap=0.35)),
        ('blue', "A bright blue jackal.", "A bright blue jackal.", dict(speed=1.0, gap=0.35)),
        ('breakfast', "And the lion had to bring him breakfast.", "And the lion had to bring him breakfast.",
         dict(speed=1.04, gap=0.45)),
        ('scraps', "You see, he was a skinny jackal who stole scraps from town every night.",
         "You see, he was a skinny jackal who stole scraps from town every night.", dict(gap=0.25)),
        ('dogs', "One night, the town dogs caught him.", "One night, the town dogs caught him.", dict(gap=0.25)),
        ('ran', "He dashed over a wall,"),
        ('vat', "and landed with a splash in a giant vat of blue dye.",
         "and landed with a splash in a giant vat of blue dye.", dict(speed=1.04, gap=0.35)),
        ('morning', "By morning, he was bluer than the sky.", "By morning, he was bluer than the sky.",
         dict(gap=0.35)),
        ('froze', "When he crept back into the jungle, every animal froze.",
         "When he crept back into the jungle, every animal froze.", dict(gap=0.25)),
        ('never', "Nobody had ever seen a blue animal before.", "Nobody had ever seen a blue animal before.",
         dict(gap=0.3)),
        ('chest', "So he puffed out his chest.", "So he puffed out his chest.", dict(speed=1.0, gap=0.25)),
        ('gods', "\"The gods painted me blue, so I could be your king!\"",
         "\"The gods painted me blue, so I could be your *king*!\"", dict(gap=0.35)),
        ('believed', "And they believed him.", "And they believed him.", dict(gap=0.35)),
        ('lion', "The lion fetched his food.", "The lion fetched his food.", dict(gap=0.15)),
        ('tiger', "The tiger fanned him.", "The tiger fanned him.", dict(gap=0.15)),
        ('elephant', "The elephant carried him everywhere.", "The elephant carried him everywhere.",
         dict(gap=0.4)),
        ('problem', "But there was one problem.", "But there was one problem.", dict(gap=0.3)),
        ('smell', "Other jackals could smell what he really was.", "Other jackals could smell what he really was.",
         dict(gap=0.3)),
        ('banish', "So his first order as king was to chase every jackal out of the jungle.",
         "So his first order as king was to chase every jackal out of the jungle.", dict(gap=0.35)),
        ('worked', "It worked perfectly,", "It worked perfectly,", dict(gap=0.4)),
        ('moon', "until the full moon.", "until the full moon.", dict(speed=1.0, gap=0.45)),
        ('howl', "That night, far away, his old pack started to howl.",
         "That night, far away, his old pack started to howl.", dict(gap=0.3)),
        ('twitch', "His ears twitched.", "His ears twitched.", dict(gap=0.22)),
        ('itch', "His throat began to itch.", "His throat began to itch.", dict(gap=0.3)),
        ('look', "The lion turned and looked right at him.", "The lion turned and looked right at him.",
         dict(speed=1.0, gap=0.4)),
        ('held', "He held it in,", "He held it in,", dict(speed=0.92, gap=0.4)),
        ('heldmore', "and held it in,", "and held it in,", dict(speed=0.9, gap=0.45)),
        ('aoo', "and then he threw back his head and howled.", "and then he threw back his head and howled.",
         dict(speed=0.98, gap=0.5)),
        ('silent', "The whole jungle went silent.", "The whole jungle went silent.", dict(gap=0.35)),
        ('nojackal', "\"That's no king. That's a jackal!\"", "\"That's no king. That's a *jackal*!\"",
         dict(gap=0.35)),
        ('bolted', "He bolted, leaving a trail of blue footprints behind him.",
         "He bolted, leaving a trail of blue footprints behind him.", dict(gap=0.45)),
        ('color', "Because you can change your color,"),
        ('whoyouare', "but you can't change who you are.", "but you can't change who you are.",
         dict(speed=0.9)),
    ],
}

# sound effects by shot: (scene, shot, seconds into the shot, kind, gain). Kinds: ../ballhead-toon/sound.py's
EVENTS = [
    ('blue', 0, 0.1, 'ding', 0.2),
    ('breakfast', 0, 0.2, 'clink', 0.25),
    ('dogs', 0, 0.05, 'yell', 0.25), ('dogs', 1, 0.0, 'boing', 0.3),
    ('ran', 0, 0.1, 'whoosh', 0.4),
    ('vat', 0, 0.0, 'whoosh', 0.3), ('vat', 1, 0.0, 'splash', 0.6),
    ('morning', 1, 0.05, 'boing', 0.3),
    ('froze', 1, 0.0, 'click', 0.3),
    ('chest', 0, 0.15, 'puff', 0.3),
    ('gods', 1, 0.0, 'ding', 0.3),
    ('lion', 0, 0.3, 'clink', 0.25),
    ('tiger', 0, 0.1, 'whoosh', 0.18), ('tiger', 0, 0.55, 'whoosh', 0.16),
    ('elephant', 0, 0.2, 'thud', 0.3), ('elephant', 0, 0.75, 'thud', 0.3),
    ('banish', 1, 0.0, 'yell', 0.3),
    ('moon', 0, 0.1, 'wind', 0.25),
    ('howl', 0, 0.0, 'wind', 0.2),
    ('twitch', 0, 0.05, 'boing', 0.25),
    ('aoo', 0, 0.45, 'horn', 0.35),
    ('silent', 0, 0.0, 'wind', 0.2),
    ('nojackal', 0, 0.1, 'slap', 0.2),
    ('bolted', 0, 0.0, 'whoosh', 0.45), ('bolted', 0, 0.25, 'clink', 0.3),
]
