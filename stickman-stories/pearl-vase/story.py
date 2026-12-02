"""The Pearl Vase: the second video in the cut-out look of GJ's dragon-jar reference (Dec 1 2026): 2D drawn people
standing in a soft-lit 3D world. The story is the reference's, retold in new words with new things in it: eight
golden fish holding pearls over clams instead of dragons holding balls over frogs, a king and his castle instead of an
emperor and his palace.

An inventor puts a pearl in a golden fish's mouth and tells the king to run if it ever drops. The court laughs. A
pearl drops a month later and nothing happens, so they laugh harder, and the king throws him out, vase and all. He
lives alone on a hill. One night a pearl drops, then another, then all eight. He runs to the gates; the guards laugh
him off. By morning the castle is rubble. Inside the vase, a pendulum swings into a rod at the slightest tremble and
pops a fish's mouth open: one pearl is a far-off quake, all eight is the biggest one ever, right under their feet.

STORY lines are (scene, caption), (scene, caption, what the narrator says) or (scene, caption, what he says,
dict(speed=, gap=, commas=)), in screen order (../ballhead-toon/voice.py). Each dramatic beat has its own pause and
speed. The narrator's delivery (voice.PROSODY) gives every comma a real pause, makes the guard's question rise and
lifts the exclamations; *word* marks the word an exclamation peaks on.

GJ's notes on the first cut (Dec 1): no pause at "drops, run!", "Hey, it's the fish guy!" didn't sound like an
exclamation, the question didn't rise, and "...history [pause] was right beneath their feet" was unnatural. The ending
is now two sentences: the pause falls between them.
"""

TITLE = 'The Pearl Vase'
THUMB_T = ('hook', 1.05)    # out/thumb.png: this frame, caption and all
THUMB_CAPTION = True              # like the reference channel's thumbnails: a frame with its word on it
# YouTube copy, in the reference channel's way (Ricks Clips: "Why Perfect Railroads Don't Work", "The Ancient Jar
# That Warned an Empire", "How One Cart Stopped an Entire Army"): the description is the title, nothing else
YOUTUBE = dict(title='The Pearl Vase That Warned a Kingdom', description='The Pearl Vase That Warned a Kingdom')
VOICE = ('am_eric:0.5+am_fenrir:0.5', 1.11)   # GJ's pick for the ball-head Shorts (Dec 1)
MUSIC_DB = -18.0
PROSODY = 'v2'                         # the delivery of version 2 (before falling statement endings)
STORY = {
    'name': 'pearl_vase',
    'hook': ('', ''),
    'lines': [
        ('hook', "He slid a white pearl into a golden fish's mouth"),
        ('warn', "and warned the king, \"If this ever drops, run!\"",
         "and warned the king, \"If this ever drops, run!\"", dict(gap=0.3)),
        ('laugh', "The whole court cracked up.", "The whole court cracked up.", dict(gap=0.3)),
        ('vase', "You see, eight golden fish swam around a giant copper vase,"),
        ('clams', "each one holding a pearl over a clam's open shell."),
        ('walls', "But the king had the thickest walls in the land,"),
        ('nope', "and he wasn't going to run from a vase.", "and he wasn't going to run from a vase.",
         dict(gap=0.35)),
        ('false', "A month later, a pearl dropped,", "A month later, a pearl dropped...", dict(gap=0.4)),
        ('nothing', "and nothing happened.", "and nothing happened.", dict(speed=1.0, gap=0.25)),
        ('soup', "Not even a ripple in the king's soup.", "Not even a ripple in the king's soup.", dict(gap=0.3)),
        ('harder', "So they laughed even harder."),
        ('fishbowl', "The king called it the world's priciest fishbowl"),
        ('kicked', "and kicked the inventor out of the city, vase and all.",
         "and kicked the inventor out of the city, vase and all.", dict(gap=0.3)),
        ('hill', "So he hauled it up a lonely hill outside the walls"),
        ('alone', "and lived there by himself.", "and lived there by himself.", dict(speed=1.0, gap=0.45)),
        ('night', "Then one night, a pearl dropped.", "Then one night, a pearl dropped.", dict(speed=1.0, gap=0.4)),
        ('another', "Then a second.", "Then a second.", dict(speed=1.0, gap=0.3)),
        ('all', "Then all eight at once!", "Then all eight at once!", dict(gap=0.35)),
        ('gates', "He sprinted down to the city gates, yelling at everyone to get out!"),
        ('guard', "\"Hey, it's the fish guy! Are your clams hungry again?\"",
         "\"Hey, it's the *fish* guy! Are your clams hungry again?\"", dict(gap=0.3)),   # FISH guy: compound stress
        ('laughed', "The guards just laughed and sent him back up the hill.",
         "The guards just laughed and sent him back up the hill.", dict(gap=0.45)),
        ('rubble', "By morning, the castle was nothing but rubble.", "By morning, the castle was nothing but rubble.",
         dict(speed=1.0, gap=0.45)),
        ('inside', "Inside the vase, a heavy pendulum hung in the middle, with a little rod aimed at every fish."),
        ('nudge', "The tiniest tremble would swing it into one of the rods."),
        ('mouth', "That rod popped the fish's mouth open, and out fell the pearl.",
         "That rod popped the fish's mouth open, and out fell the pearl.", dict(gap=0.3)),
        ('far', "One pearl meant a small quake somewhere far away.",
         "One pearl meant a small quake somewhere far away.", dict(gap=0.35)),
        ('eight', "All eight meant the biggest earthquake in the kingdom's history.",
         "All eight meant the biggest earthquake in the kingdom's history.", dict(gap=0.45)),
        ('under', "And it was right under their feet.", "And it was right under their feet.", dict(speed=0.95)),
    ],
}

# sound effects: (scene, shot, seconds into that shot, kind, gain); build.py turns them into scene times
EVENTS = [
    ('hook', 1, 0.42, 'ding', 0.35),                                         # the pearl clicks into the mouth
    ('false', 1, 0.2, 'pop', 0.45), ('false', 1, 0.7, 'clink', 0.5), ('false', 1, 0.76, 'click', 0.45),
    ('kicked', 0, 0.3, 'thud', 0.4),
    ('night', 1, 0.25, 'pop', 0.45), ('night', 1, 0.76, 'clink', 0.5), ('night', 1, 0.8, 'click', 0.45),
    ('another', 0, 0.15, 'pop', 0.45), ('another', 0, 0.66, 'clink', 0.5), ('another', 0, 0.7, 'click', 0.45),
    ('all', 0, 0.2, 'pop', 0.5), ('all', 0, 0.72, 'clink', 0.45), ('all', 0, 0.8, 'clink', 0.4),
    ('all', 0, 0.88, 'click', 0.45), ('all', 0, 0.75, 'boom', 0.25),
    ('rubble', 0, 0.0, 'wind', 0.25),
    ('nudge', 1, 0.42, 'click', 0.5),
    ('mouth', 1, 0.0, 'pop', 0.45), ('mouth', 1, 0.5, 'clink', 0.5), ('mouth', 1, 0.54, 'click', 0.45),
    ('far', 1, 0.2, 'boom', 0.2),
    ('eight', 1, 0.05, 'boom', 0.5), ('eight', 1, 0.1, 'grind', 0.35),
    ('under', 0, 0.0, 'grind', 0.45), ('under', 0, 0.3, 'boom', 0.6),
]
