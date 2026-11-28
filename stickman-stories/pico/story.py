"""Pico: the story, its sound cues and its music (Story Time with Kenji, Nov 2026).

A gray parrot at an animal shelter repeats the same ten digits every day. A new volunteer writes them down and dials
them. The old man who answers lost Pico in a storm three years earlier, the week his wife died; she had taught the bird
their number. When he walks in, Pico greets him in her voice.

STORY lines are (scene, caption) or (scene, caption, what the narrator says) and run in screen order; every caption
is one spoken line. Card format: short phrases, one shot every one to four of them, like the reference Shorts.
"""

TITLE = 'Pico'
LAYOUT = 'card'
THUMB_T = 12.95
STORY = {
    'name': 'pico',
    'hook': ("A parrot kept repeating a phone number...", "3 years later, someone finally called it"),
    'lines': [
        ('outside', "Every morning"),
        ('outside', "at the Oak Street animal shelter,"),
        ('perch', "a gray parrot named Pico"),
        ('perch', "repeated the same thing."),
        ('digits', "Ten numbers."),
        ('digits', "Over and over."),
        ('digits', "555-218-4470.", "Five, five, five... two, one, eight... four, four, seven, oh."),
        ('unknown', "Nobody knew where he came from."),
        ('schoolyard', "He'd flown into a schoolyard"),
        ('schoolyard', "during a thunderstorm,"),
        ('schoolyard', "soaked and shaking."),
        ('staff', "The staff thought it was just noise."),
        ('staff', "Parrots copy everything."),
        ('copies', "Microwaves."),
        ('copies', "Car alarms."),
        ('copies', "Ringtones."),
        ('volunteer', "Then a new volunteer,"),
        ('volunteer', "a girl named Maya,"),
        ('notebook', "started writing it down."),
        ('notebook', "Same ten digits."),
        ('notebook', "Same order."),
        ('notebook', "Every single day."),
        ('dial', "One night, she dialed it."),
        ('dial', "It rang."),
        ('dial', "And rang."),
        ('harold', "Then an old man answered."),
        ('harold', "\"Hello?\""),
        ('call', "\"I think I have your bird,\" Maya said."),
        ('call', "The line went quiet."),
        ('call', "Then she heard him crying."),
        ('memory', "His name was Harold."),
        ('memory', "Years ago, his wife had taught Pico"),
        ('memory', "their phone number,"),
        ('memory', "\"just in case.\""),
        ('window', "The week she died,"),
        ('window', "Pico flew out an open window"),
        ('window', "into a storm."),
        ('search', "Harold called every shelter"),
        ('search', "in three states."),
        ('search', "For three years."),
        ('drive', "The next morning,"),
        ('drive', "Harold drove four hours."),
        ('arrive', "The moment he walked in,"),
        ('arrive', "Pico went silent."),
        ('arrive', "Then he said something new."),
        ('voice', "\"Hello, Harold.\""),
        ('voice', "In his wife's voice."),
        ('home', "Pico never said the number again."),
        ('home', "He didn't need to."),
        ('home', "He was home."),
    ],
}

# music: a gentle F-major organ loop (F C Dm Bb | F C Bb C), same engine and voicing as the storytime-music presets
MUSIC = dict(preset=dict(chord=3.0, step=0.75, prog=[
    (41, 53, [69, 72, 77, 72]), (36, 48, [67, 72, 76, 72]), (38, 50, [69, 74, 77, 74]), (34, 46, [70, 74, 77, 74]),
    (41, 53, [69, 72, 77, 72]), (36, 48, [67, 72, 76, 72]), (34, 46, [70, 74, 77, 74]), (36, 48, [67, 72, 76, None])]),
    music_db=-4.0)

# sound effects: (scene, line index within that scene, offset s from that line's start, kind, gain[, length s or 'scene'])
EVENTS = [
    ('schoolyard', 1, 0.0, 'boom', 0.5),           # thunder: "during a thunderstorm,"
    ('copies', 0, 0.0, 'click', 0.4),              # "Microwaves."
    ('dial', 1, 0.0, 'click', 0.5),                # "It rang."
    ('dial', 2, 0.0, 'click', 0.5),                # "And rang."
    ('window', 2, 0.0, 'boom', 0.5),               # "into a storm."
    ('voice', 0, -0.1, 'boom', 0.7),               # "Hello, Harold."
]
