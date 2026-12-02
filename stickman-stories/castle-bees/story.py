"""Castle Bees: the practice episode copying GJ's cheese-and-pirates reference (Dec 1 2026) beat for beat, with knights
and beehives in place of pirates and cheese.

Enemy knights march on the castle. While everyone grabs a sword, one guard (Barry, never named on screen) carries
beehives up the wall, picks the oldest ones, locks the biggest in a crate nobody may touch, slaps a hungry guard's
hand, and spends a freezing night lying on the crate to keep the bees warm. Next morning he waits until he can see
the knights' mustaches, then every hive drops at once. Warm, old, packed hives: the bees come out furious, crawl
through every gap in the armour, and with the enemy that close, not a single one misses.

STORY lines are (scene, caption), (scene, caption, what the narrator says) or (scene, caption, what he says, dict(speed=,
gap=)), in screen order. A line that doesn't end a sentence is spoken together with the next (../ballhead-toon/voice.py)
unless it sets a gap. What he says may force a pronunciation: [close](/klˈOs/) (the tagger read "that close" as the
verb). Dramatic beats get their own speed and pause (GJ: "That's when he acts. He rips off the blanket." was too quick).
build.py then splits the lines into the reference's one- or two-word captions.
"""

TITLE = 'Castle Bees'
THUMB_T = ('stairs', 0.922)    # out/thumb.png: this frame, caption and all
THUMB_CAPTION = True              # like the reference channel's thumbnails: a frame with its word on it
# YouTube copy, in the reference channel's way (Ricks Clips: "Why Perfect Railroads Don't Work", "The Ancient Jar
# That Warned an Empire", "How One Cart Stopped an Entire Army"): the description is the title, nothing else
YOUTUBE = dict(title='How Old Beehives Stopped an Entire Army', description='How Old Beehives Stopped an Entire Army')
VOICE = ('am_eric:0.5+am_fenrir:0.5', 1.11)   # GJ's pick (Dec 1): ~205 wpm, ~160 Hz, ~11 semitones of movement
MUSIC_DB = -18.0                       # the reference's bed sits ~18 dB under the voice, mostly below 300 Hz
PROSODY = None                         # v3 was spoken before voice.PROSODY (real comma pauses, question rises) existed
STORY = {
    'name': 'castle_bees',
    'hook': ('', ''),                  # no title card, as in the reference
    'lines': [
        ('march', "Enemy knights are marching straight for his castle,"),
        ('swords', "and while everyone else grabs their swords,"),
        ('stairs', "he's carrying beehives up the castle stairs."),
        ('captain', "His captain asks, \"Are we fighting them, or making them pancakes?\"",
         "His captain asks, \"Are we fighting them, or making them pancakes?\"", dict(gap=0.35)),   # let the joke land
        ('weirder', "But it gets weirder.", "But it gets weirder.", dict(speed=1.0)),
        ('cellar', "He picks only the oldest hives in the castle."),
        ('cobwebs', "So old, they're covered in cobwebs."),
        ('lineup', "And he lines them up along the whole castle wall."),
        ('crate', "Then he locks the biggest, oldest hive in a crate nobody's allowed to touch."),
        ('slap', "One hungry guard reaches for the honey, and he slaps his hand so hard the whole castle hears it.",
         "One hungry guard reaches for the honey, and he slaps his hand so hard the whole castle hears it.", dict(gap=0.3)),
        ('blizzard', "That night, a blizzard buries the castle.", "That night, a blizzard buries the castle.",
         dict(speed=1.0)),                                     # the mood drops: a beat slower
        ('heater', "So he wraps the crate in his blanket and lies on top of it like a human heater.",
         "So he wraps the crate in his blanket and lies on top of it like a human heater.", dict(gap=0.3)),
        ('cold', "\"If those bees get cold, we're all dead.\"", "\"If those bees get cold, we're all dead.\"",
         dict(speed=0.95, gap=0.4)),                           # his one line: slower, with room around it
        ('charge', "The next morning, the enemy horns blow, and their knights charge!"),
        ('scream', "Everyone screams at him to drop them!"),
        ('closer', "He just watches them get closer,", "He just watches them get closer...", dict(speed=1.0, gap=0.25)),
        ('closer', "and closer,", "and closer...", dict(speed=1.0, gap=0.25)),     # the tension: a beat on each 'closer'
        ('closer', "until they're so close he can see their mustaches.",
         "until they're so [close](/klˈOs/), he can see their mustaches.", dict(speed=1.0, gap=0.3)),
        ('acts', "That's when he acts.", "That's when he acts.", dict(speed=0.95, gap=0.5)),   # GJ: was too quick
        ('acts', "He rips off the blanket!", "He rips off the blanket!", dict(speed=1.05)),
        ('lift', "It takes three guards to lift the biggest hive, and they heave it right above the gate."),
        ('signal', "He gives the signal, and every guard tips his hive at once.",
         "He gives the signal, and every guard tips his hive at once.", dict(gap=0.3)),
        ('now', "Now!", "Now!", dict(speed=0.9, gap=0.35)),   # at 1.11 the shout clips to "No"
        ('drop', "Every hive drops, and the bees go pouring out over the knights!"),
        ('why', "Old hives hold the biggest swarms, and he kept them warm all night, so they come out furious."),
        ('armor', "Armor stops swords, but bees crawl through every gap."),
        ('end', "The bees fly every which way, but with the enemy that close,",
         "The bees fly every which way, but with the enemy that [close](/klˈOs/)...", dict(gap=0.45)),
        ('end', "not a single one misses.", "not a single one misses.", dict(speed=0.95)),   # the punchline, slower
    ],
}

# sound effects: (scene, shot, seconds into that shot, kind, gain). Shots are the cuts scenes.py makes (0 = the scene's
# first), so an effect stays on its action when a new voice or speed moves the cuts; build.py turns them into scene times.
EVENTS = [
    ('swords', 0, 0.6, 'clink', 0.35), ('swords', 1, 0.05, 'whoosh', 0.3),
    ('stairs', 0, 0.2, 'buzz', 0.12),
    ('cobwebs', 1, 0.1, 'puff', 0.5),
    ('lineup', 0, 0.55, 'thud', 0.25),
    ('crate', 1, 0.25, 'thud', 0.5), ('crate', 1, 0.5, 'lock', 0.45),          # the lid shuts, the shackle clicks
    ('slap', 2, 0.02, 'slap', 0.9), ('slap', 5, 0.02, 'whoosh', 0.3),
    ('blizzard', 0, 0.0, 'wind', 0.35),
    ('heater', 0, 0.3, 'puff', 0.3), ('heater', 1, 0.17, 'wind', 0.2),
    ('charge', 0, 0.15, 'horn', 0.5), ('charge', 1, 0.0, 'yell', 0.35),
    ('scream', 0, 0.1, 'yell', 0.4),
    ('closer', 3, 0.2, 'thud', 0.5),
    ('acts', 1, 0.02, 'rip', 0.6), ('acts', 1, 0.06, 'puff', 0.35),
    ('signal', 1, 0.3, 'whoosh', 0.3),
    ('now', 0, 0.05, 'boom', 0.3),
    ('drop', 0, 0.1, 'whoosh', 0.3), ('drop', 1, 0.03, 'thud', 0.6), ('drop', 2, -0.07, 'buzz', 0.5),
    ('why', 0, 0.1, 'buzz', 0.35), ('why', 2, 0.0, 'buzz', 0.45),
    ('armor', 0, 0.0, 'buzz', 0.3), ('armor', 0, 0.3, 'clink', 0.2),
    ('end', 0, 0.0, 'buzz', 0.35), ('end', 0, 0.1, 'yell', 0.3), ('end', 3, 0.0, 'ding', 0.3),
]
