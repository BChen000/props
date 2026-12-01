"""The Lemon King in the 3D ball-head look: the story, its sound cues and its voice (Nov 2026). The same story,
voice and cues as ../lemon-king (the 2D version); only the picture changed.

You're nine and run the best lemonade stand on Maple Street, until Kevin opens a cheaper, flashier one across the
street. Instead of a price war you spend your savings on every lemon in the grocery store. Kevin runs out, has to buy
his lemons from you, and so does every other stand. You're the Lemon King.

STORY lines are (scene, caption) or (scene, caption, what the narrator says), in screen order. Each line is spoken
on its own; chunk_captions() then splits it into the one- or two-word captions this format uses.
"""

TITLE = 'The Lemon King'
THUMB_T = 34.2
VOICE = ('am_puck', 0.82)              # Kokoro voice and speed: about 200 words a minute, brighter than am_michael
STORY = {
    'name': 'lemon_king',
    'hook': ('', ''),                  # this format has no title card
    'lines': [
        ('you', "You're nine years old,"),
        ('stand', "and you run the best lemonade stand on Maple Street."),
        ('line', "Fifty cents a cup. A line every day."),
        ('kevin', "Then Kevin opens a stand right across the street."),
        ('neon', "Bigger cups. A neon sign. Twenty-five cents."),
        ('empty', "Your line is gone."),
        ('think', "So you don't lower your price."),
        ('piggy', "You take your savings,"),
        ('store', "and buy every lemon in the grocery store."),
        ('out', "The next morning, Kevin runs out."),
        ('soldout', "He goes to the store. Empty."),
        ('buy', "So Kevin buys his lemons from you."),
        ('price', "Two dollars each."),
        ('summer', "By the end of summer, every stand on Maple Street buys from you."),
        ('kid', "You're not the lemonade kid anymore."),
        ('king', "You're the Lemon King."),
    ],
}

MUSIC_DB = -15.0                       # bed level against the narration (it is also ducked under the voice)

# sound effects: (scene, line index within that scene, offset s from that line's start, kind, gain)
EVENTS = [
    ('line', 0, 0.3, 'cash', 0.35),                # "Fifty cents a cup."
    ('neon', 0, 1.2, 'pop', 0.5),                  # the neon sign flicks on
    ('piggy', 0, 0.5, 'gavel', 0.4),               # the piggy bank breaks
    ('soldout', 0, 1.36, 'boom', 0.35),            # "Empty."
    ('price', 0, 0.0, 'cash', 0.45),               # "Two dollars each."
    ('king', 0, 0.55, 'ding', 0.5),                # the crown
]
