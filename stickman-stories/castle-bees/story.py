"""Castle Bees: the practice episode copying GJ's cheese-and-pirates reference (Dec 1 2026) beat for beat, with knights
and beehives in place of pirates and cheese.

Enemy knights march on the castle. While everyone grabs a sword, one guard (Barry, never named on screen) carries
beehives up the wall, picks the oldest ones, locks the biggest in a crate nobody may touch, slaps a hungry guard's
hand, and spends a freezing night lying on the crate to keep the bees warm. Next morning he waits until he can see
the knights' mustaches, then every hive drops at once. Warm, old, packed hives: the bees come out furious, crawl
through every gap in the armour, and with the enemy that close, not a single one misses.

STORY lines are (scene, caption) or (scene, caption, what the narrator says), in screen order. Each line is spoken on
its own; build.py then splits it into the reference's one- or two-word captions.
"""

TITLE = 'Castle Bees'
THUMB_T = 55.0                         # out/thumb.png: the 'Now!' shout, without its caption
VOICE = ('am_eric', 1.06)              # Kokoro voice and speed: ~205 words a minute, pitch ~165 Hz like the reference
MUSIC_DB = -18.0                       # the reference's bed sits ~18 dB under the voice, mostly below 300 Hz
STORY = {
    'name': 'castle_bees',
    'hook': ('', ''),                  # no title card, as in the reference
    'lines': [
        ('march', "Enemy knights are marching straight for his castle,"),
        ('swords', "and while everyone else grabs their swords,"),
        ('stairs', "he's carrying beehives up the castle stairs."),
        ('captain', "His captain asks, \"Are we fighting them, or making them pancakes?\""),
        ('weirder', "But it gets weirder."),
        ('cellar', "He picks only the oldest hives in the castle."),
        ('cobwebs', "So old, they're covered in cobwebs."),
        ('lineup', "And he lines them up along the whole castle wall."),
        ('crate', "Then he locks the biggest, oldest hive in a crate nobody's allowed to touch."),
        ('slap', "One hungry guard reaches for the honey, and he slaps his hand so hard the whole castle hears it."),
        ('blizzard', "That night, a blizzard buries the castle."),
        ('heater', "So he wraps the crate in his blanket and lies on top of it like a human heater."),
        ('cold', "\"If those bees get cold, we're all dead.\""),
        ('charge', "The next morning, the enemy horns blow, and their knights charge."),
        ('scream', "Everyone screams at him to drop them."),
        ('closer', "He just watches them get closer, and closer, until they're so close he can see their mustaches."),
        ('acts', "That's when he acts. He rips off the blanket."),
        ('lift', "It takes three guards to lift the biggest hive, and they heave it right above the gate."),
        ('signal', "He gives the signal, and every guard tips his hive at once."),
        ('now', "Now!"),
        ('drop', "Every hive drops, and the bees go pouring out over the knights."),
        ('why', "Old hives hold the biggest swarms, and he kept them warm all night, so they come out furious."),
        ('armor', "Armor stops swords, but bees crawl through every gap."),
        ('end', "The bees fly every which way, but with the enemy that close, not a single one misses."),
    ],
}

# sound effects: (scene, -1, seconds into the scene, kind, gain), timed to the shots in scenes.py
EVENTS = [
    ('swords', -1, 0.6, 'clink', 0.35), ('swords', -1, 1.15, 'whoosh', 0.3),
    ('stairs', -1, 0.2, 'buzz', 0.12),
    ('cobwebs', -1, 0.83, 'puff', 0.5),
    ('lineup', -1, 0.55, 'thud', 0.25),
    ('crate', -1, 1.07, 'thud', 0.5), ('crate', -1, 1.32, 'lock', 0.45),
    ('slap', -1, 2.52, 'slap', 0.9), ('slap', -1, 4.36, 'whoosh', 0.3),
    ('blizzard', -1, 0.0, 'wind', 0.35),
    ('heater', -1, 0.3, 'puff', 0.3), ('heater', -1, 1.5, 'wind', 0.2),
    ('charge', -1, 0.15, 'horn', 0.5), ('charge', -1, 1.54, 'yell', 0.35),
    ('scream', -1, 0.1, 'yell', 0.4),
    ('closer', -1, 2.71, 'thud', 0.5),
    ('acts', -1, 0.86, 'rip', 0.6), ('acts', -1, 0.9, 'puff', 0.35),
    ('signal', -1, 1.34, 'whoosh', 0.3),
    ('now', -1, 0.05, 'boom', 0.3),
    ('drop', -1, 0.1, 'whoosh', 0.3), ('drop', -1, 0.95, 'thud', 0.6), ('drop', -1, 1.6, 'buzz', 0.5),
    ('why', -1, 0.1, 'buzz', 0.35), ('why', -1, 3.06, 'buzz', 0.45),
    ('armor', -1, 0.0, 'buzz', 0.3), ('armor', -1, 0.3, 'clink', 0.2),
    ('end', -1, 0.0, 'buzz', 0.35), ('end', -1, 0.1, 'yell', 0.3), ('end', -1, 3.0, 'ding', 0.3),
]
