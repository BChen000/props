"""Couldn't Read: the story, its sound cues and its music (Story Time with Kenji, title-bar format, Nov 2026).

Danny reaches eighth grade unable to read and hides it with jokes. The school librarian, Mrs. Rivera, catches him holding a
book upside down, asks if he wants to learn, and teaches him from the alphabet after school. Twelve years later his novel
is a bestseller, and its first page is dedicated to her.

STORY lines are (scene, caption) or (scene, caption, what the narrator says) and run in screen order; every caption
is one spoken line. In the title-bar format a line is a whole sentence, captioned low, under the hook that stays on top.
"""

TITLE = "Couldn't Read"
LAYOUT = 'bar'
THUMB_T = 28.8
STORY = {
    'name': 'couldnt_read',
    'hook': ("He couldn't read at 14...", "then he wrote a bestseller"),
    'lines': [
        ('class', "Danny made it to eighth grade without being able to read."),
        ('page', "Not one word."),
        ('fake', "He memorized everything he heard and faked the rest."),
        ('laugh', "When a teacher called on him, he made the class laugh instead."),
        ('backrow', "So they moved him to the back row and stopped asking."),
        ('kitchen', "Everyone decided he was lazy. Even his dad."),
        ('kitchen', "\"Just don't embarrass us,\" he said, without looking up."),
        ('library', "Then one lunch break, the school librarian found him alone in the corner,"),
        ('library', "holding a book upside down."),
        ('door', "Mrs. Rivera didn't laugh. She closed the door."),
        ('ask', "\"Do you want to learn?\" she asked."),
        ('letters', "Every day after school, they started from the alphabet."),
        ('letters', "A, B, C. Like a little kid.", "A. B. C. Like a little kid."),
        ('comics', "Comic books first. Then short stories."),
        ('comics', "He read slower than a first grader. But he read.", "He red slower than a first grader. But he red."),
        ('hallway', "A classmate saw them and told the whole school."),
        ('hallway', "\"Danny reads baby books!\""),
        ('night', "He almost quit. She wouldn't let him."),
        ('stack', "By spring, he finished his first real book. By summer, his tenth."),
        ('stack', "His grades started to climb."),
        ('writing', "Then he started writing stories of his own."),
        ('writing', "About a kid who hid in the back row."),
        ('bookstore', "Twelve years later, a novel came out with his name on the cover."),
        ('bookstore', "It sold over a million copies."),
        ('reading', "His first reading was in a small school library."),
        ('reading', "In the front row sat an old woman with a cane."),
        ('dedication', "The first page had just one line."),
        ('dedication', "\"For Mrs. Rivera, who asked.\""),
    ],
}

# music: a gentle C-major organ loop (C G Am F | C G F G), same engine and voicing as the storytime-music presets
MUSIC = dict(preset=dict(chord=3.0, step=0.75, prog=[
    (36, 48, [64, 67, 72, 67]), (31, 43, [62, 67, 71, 67]), (33, 45, [64, 69, 72, 69]), (29, 41, [65, 69, 72, 69]),
    (36, 48, [64, 67, 72, 67]), (31, 43, [62, 67, 71, 67]), (29, 41, [65, 69, 72, 69]), (31, 43, [62, 67, 71, None])]),
    music_db=-4.0)

# sound effects: (scene, line index within that scene, offset s from that line's start, kind, gain[, length s or 'scene'])
# offsets come from the phrase timings (shared/narration-check: check.py phrases)
EVENTS = [
    ('laugh', 0, 2.5, 'whoosh', 0.25),            # the class laughs
    ('kitchen', 1, 1.75, 'whoosh', 0.16),         # the newspaper page turns: "without looking up."
    ('library', 1, 0.0, 'boom', 0.45),            # "holding a book upside down."
    ('door', 0, 2.7, 'click', 0.6),               # she closes the door
    ('hallway', 1, 0.0, 'whoosh', 0.4),           # "Danny reads baby books!"
    ('bookstore', 0, 0.2, 'boom', 0.5),           # twelve years later
    ('bookstore', 1, 0.15, 'click', 0.5),         # the million-copies sticker lands
    ('dedication', 1, 0.0, 'boom', 0.8),          # "For Mrs. Rivera, who asked."
]
