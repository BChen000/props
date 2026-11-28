"""Number 301: the story, its sound cues and its music (Story Time with Kenji, Nov 2026).

Tyler is the best caller in a phone-scam office that tricks grandparents into paying bail for a grandson in trouble.
Call 301 is his own grandma. She says his name, sends the money anyway, and hugs him when he shows up. He pays her
back in secret for three years. After she dies he finds every envelope unopened, and her note.

STORY lines are (scene, caption) or (scene, caption, what the narrator says) and run in screen order; every caption
is one spoken line. Card format: short phrases, one shot every one to five of them, like the reference Shorts.
"""

TITLE = 'Number 301'
LAYOUT = 'card'
THUMB_T = 33.6
THUMB_CAM = (1.12, 600, 1180, 540, 1000)    # the whole shot: the dimmed TOP CALLERS board, Tyler, Grandma's photo
STORY = {
    'name': 'number_301',
    'hook': ("He scammed 300 grandparents...", "number 301 was his own grandma"),
    'lines': [
        ('door1', "Tyler worked in an office"),
        ('door1', "with no name on the door."),
        ('floor', "Forty desks."),
        ('floor', "Forty phones."),
        ('script', "One script."),
        ('pitch', "\"Grandma, it's me.\""),
        ('pitch', "\"I'm in trouble.\""),
        ('pitch', "\"Please don't tell Mom.\""),
        ('story', "Then came the story."),
        ('story', "A car crash."),
        ('story', "A night in jail."),
        ('story', "Bail money, sent today."),
        ('top', "Tyler was the best caller they had."),
        ('tally', "Three hundred grandparents"),
        ('tally', "in two years."),
        ('tally', "He never felt a thing."),
        ('night', "Then one night,"),
        ('rose', "an old voice answered."),
        ('rose', "Soft. Worried."),
        ('rose', "\"Tyler?\""),
        ('rose', "\"Is that you?\""),
        ('froze', "He froze."),
        ('froze', "It was his grandma, Rose."),
        ('send', "\"Don't worry, sweetheart,\" she said."),
        ('send', "\"I'll send it right now.\""),
        ('hangup', "He hung up."),
        ('hangup', "Too late."),
        ('balance', "By morning, forty thousand dollars"),
        ('balance', "was gone."),
        ('savings', "Her life savings."),
        ('savings', "The money she'd put away"),
        ('savings', "for Tyler's college."),
        ('drive', "That afternoon,"),
        ('drive', "he drove to her house."),
        ('hug', "She hugged him at the door"),
        ('hug', "and cried."),
        ('hug', "\"You're out!\""),
        ('hug', "\"I paid the bail.\""),
        ('quit', "He couldn't tell her."),
        ('quit', "So he quit,"),
        ('jobs', "took two jobs,"),
        ('mailbox', "and every month for three years,"),
        ('mailbox', "slipped an envelope of cash"),
        ('mailbox', "into her mailbox."),
        ('mailbox', "\"From the bank.\""),
        ('photo', "Rose died last spring."),
        ('drawer', "In her nightstand,"),
        ('drawer', "Tyler found every envelope."),
        ('drawer', "Unopened."),
        ('note', "And a note."),
        ('note', "\"I knew it was you, sweetheart.\""),
        ('note', "\"I paid anyway.\""),
    ],
}

# music: an A-minor organ loop (Am F C E | Am F Dm E), same engine and voicing as the storytime-music presets
MUSIC = dict(preset=dict(chord=3.0, step=0.75, prog=[
    (33, 45, [69, 72, 76, 72]), (29, 41, [69, 72, 77, 72]), (36, 48, [67, 72, 76, 72]), (28, 40, [68, 71, 76, 71]),
    (33, 45, [69, 72, 76, 72]), (29, 41, [69, 72, 77, 72]), (38, 50, [69, 74, 77, 74]), (28, 40, [68, 71, 76, None])]),
    music_db=-3.5)

# sound effects: (scene, line index within that scene, offset s from that line's start, kind, gain[, length s or 'scene'])
EVENTS = [
    ('rose', 2, -0.1, 'boom', 0.6),                # "Tyler?"
    ('froze', 0, 0.0, 'whoosh', 0.4),              # "He froze."
    ('hangup', 0, 0.05, 'click', 0.8),             # "He hung up." (the headset hits the desk)
    ('balance', 1, 0.0, 'boom', 0.5),              # "was gone."
    ('mailbox', 2, 0.7, 'click', 0.5),             # the mailbox lid
    ('drawer', 2, 0.0, 'boom', 0.6),               # "Unopened."
    ('note', 2, 0.0, 'boom', 0.9),                 # "I paid anyway."
]
