"""The Thump-Thump Road: GJ's third reference (Dec 1 2026, a railroad story) retold with roads and cars. A young
engineer cuts gaps into a new highway every fifteen feet; his boss is furious, the rival company pours one seamless
road, the cars on his road go thump-thump and everyone switches. Then summer: his gaps close up in the heat, and on the
hottest day the perfect highway bursts up into a ramp right as a car drives onto it. The people and places are made up.

STORY lines are (scene, caption), (scene, caption, what the narrator says) or (scene, caption, what he says,
dict(speed=, gap=, commas=)), in screen order (../ballhead-toon/voice.py). GJ's rules for this voice (Dec 1): a comma
is a real pause, statements end lower, sarcasm is never said as a real question (the boss's "See?" is spoken as
"See."), and nothing may sound like moaning.
"""

TITLE = 'The Thump-Thump Road'
THUMB_T = ('see', 1.326)    # out/thumb.png: this frame, caption and all
THUMB_CAPTION = True              # like the reference channel's thumbnails: a frame with its word on it
# YouTube copy, in the reference channel's way (Ricks Clips: "Why Perfect Railroads Don't Work", "The Ancient Jar
# That Warned an Empire", "How One Cart Stopped an Entire Army"): the description is the title, nothing else
YOUTUBE = dict(title="Why Perfect Highways Don't Work", description="Why Perfect Highways Don't Work")
VOICE = ('am_eric:0.5+am_fenrir:0.5', 1.11)   # GJ's pick for the ball-head Shorts (Dec 1)
MUSIC_DB = -18.0
STORY = {
    'name': 'thump_road',
    'hook': ('', ''),
    'lines': [
        ('hook', "It's madness.", "It's madness.", dict(gap=0.3)),
        ('cut', "He cut gaps into a brand-new highway every fifteen feet.",
         "He cut gaps into a brand-new highway every fifteen feet.", dict(gap=0.3)),
        ('race', "You see, two companies are racing to build a highway along a canyon so deep you can't see the bottom,"),
        ('first', "and whoever finishes first gets every car in the country.",
         "and whoever finishes first gets every car in the country.", dict(gap=0.3)),
        ('youngest', "He's the youngest engineer on the job,"),
        ('finger', "and when his boss sees a finger-wide gap between every single slab,"),
        ('purple', "his face goes purple.", "his face goes purple.", dict(gap=0.25)),
        ('wreck', "\"You're wrecking my highway!\"", "\"You're *wrecking* my highway!\"", dict(gap=0.3)),
        ('wont', "But he won't fill a single one.", "But he won't fill a single one.", dict(gap=0.35)),
        ('other', "The other company pours their road in one long piece, perfectly smooth, and finishes first.",
         "The other company pours their road in one long piece, perfectly smooth, and finishes first.", dict(gap=0.3)),
        ('glide', "Their cars glide along the canyon without a sound,"),
        ('thump', "while his go thump-thump over every gap.", "while his go thump-thump over every gap.",
         dict(gap=0.3)),
        ('papers', "The newspapers start calling it the Thump-Thump Road,"),
        ('switch', "and everyone switches to the quiet highway.", "and everyone switches to the quiet highway.",
         dict(gap=0.4)),
        ('summer', "Then summer comes, and something strange happens.",
         "Then summer comes, and something strange happens.", dict(gap=0.3)),
        ('shrink', "His gaps start shrinking.", "His gaps start shrinking.", dict(gap=0.3)),
        ('may', "In May, you can fit a coin in them.", "In May, you can fit a coin in them.", dict(gap=0.25)),
        ('july', "By July, barely a sheet of paper.", "By July, barely a sheet of paper.", dict(gap=0.3)),
        ('thrilled', "And his boss is thrilled.", "And his boss is thrilled.", dict(gap=0.25)),
        ('see', "\"See? Even your gaps know you were wrong.\"", "\"See. Even your gaps know you were wrong.\"",
         dict(gap=0.4)),
        ('meanwhile', "Meanwhile, on the perfect highway, the concrete has started groaning in the afternoon sun,"),
        ('push', "pushing against itself like it wants to get out.",
         "pushing against itself like it wants to get out.", dict(gap=0.35)),
        ('hottest', "On the hottest day anyone can remember, his gaps finally close.",
         "On the hottest day anyone can remember, his gaps finally [close](/klˈOz/).", dict(gap=0.3)),   # the verb
        ('slab', "Slab touching slab.", "Slab touching slab.", dict(speed=1.0, gap=0.45)),
        ('burst', "And halfway along the canyon, the perfect highway bursts up into a ramp,"),
        ('car', "right as a car drives onto it.", "right as a car drives onto it.", dict(speed=0.97)),
    ],
}

# sound effects by shot: (scene, shot, seconds into the shot, kind, gain). Kinds: ../ballhead-toon/sound.py's and this
# episode's own (sfx.py: saw, groan, creak, engine, paper, coin). The thumps fall where scenes.thump_times() puts his
# car's wheels over the gaps (front axle, then back axle).
THUMPS = (0.29, 0.89, 1.204, 1.804)
EVENTS = [
    ('hook', 0, 0.05, 'thud', 0.3),                                           # the boss's fist on the desk
    ('cut', 0, 0.0, 'saw', 0.35), ('cut', 1, 0.0, 'saw', 0.16),
    ('race', 0, 0.0, 'wind', 0.3), ('race', 1, 0.0, 'wind', 0.35),
    ('first', 0, 0.2, 'yell', 0.25),
    ('purple', 0, 0.15, 'puff', 0.45), ('purple', 0, 0.75, 'puff', 0.4),
    ('wreck', 0, 0.3, 'puff', 0.35),
    ('other', 0, 0.0, 'grind', 0.16), ('other', 2, 0.25, 'click', 0.35), ('other', 2, 0.35, 'yell', 0.22),
    ('thump', 0, 0.0, 'engine', 0.25),
] + [('thump', 0, tc, 'thud', 0.55) for tc in THUMPS] + [
    ('papers', 0, 0.1, 'paper', 0.4),
    ('shrink', 0, 0.1, 'creak', 0.3),
    ('may', 0, 1.31, 'coin', 0.45),
    ('july', 0, 1.62, 'paper', 0.35),
    ('meanwhile', 1, 0.0, 'groan', 0.45), ('meanwhile', 1, 1.05, 'creak', 0.35),
    ('push', 0, 0.0, 'groan', 0.55), ('push', 0, 0.3, 'grind', 0.2),
    ('hottest', 1, 0.0, 'creak', 0.3), ('hottest', 1, 1.16, 'click', 0.4),
    ('burst', 0, 0.0, 'groan', 0.45), ('burst', 1, 0.0, 'boom', 0.65), ('burst', 1, 0.0, 'slap', 0.45),
    ('burst', 1, 0.05, 'grind', 0.3),
    ('car', 0, 0.0, 'engine', 0.3), ('car', 0, 1.35, 'whoosh', 0.45), ('car', 0, 1.7, 'wind', 0.3),
]
