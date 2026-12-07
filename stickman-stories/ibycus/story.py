"""The Cranes of Ibycus: ancient Greek legend (the poet Ibycus of Rhegium, 6th century BC; told by Plutarch and the
Suda, later in Schiller's ballad), retold for Fedora Fables in the Pearl Vase "(no outline)" look. Robbers kill the
poet on a lonely road to Corinth while cranes fly overhead, and he calls the cranes his witnesses. Weeks later, at the
crowded theater, cranes fly over and one robber blurts out "the witnesses of Ibycus", which nobody had been told.

Narration: GJ's ElevenLabs read (narration.mp3, Dec 6 2026), timed by ../myth-kit/ext_voice.py. STORY lines are
(scene, caption) in screen order; the captions match the read word for word.
"""
TITLE = 'The Cranes of Ibycus'
THUMB_T = ('cranes', 2.6)
THUMB_CAPTION = False
YOUTUBE = dict(title='Birds Solved His Murder',
               description="A poet is murdered on an empty road, and the only witnesses are birds. Weeks later, the killers sit in a crowded theater.\n\nBased on the ancient Greek legend of Ibycus, later made famous by Schiller's ballad.\n\n#shorts #history #greekmythology #legend")
MUSIC_DB = -19.0
# a slow, uneasy bed: A minor, Am - F - Dm - E
MUSIC = dict(BPM=84, PROG=[(45, (69, 72, 76)), (41, (65, 69, 72)), (38, (62, 65, 69)), (40, (64, 68, 71))],
             ARP=(0, 2, 1, 2, 0, 2, 3, 2))
STORY = {
    'name': 'ibycus',
    'hook': ('', ''),
    'lines': [
        ('poet', "Ibycus was a famous poet in ancient Greece."),
        ('walking', "He was walking alone to Corinth for a festival."),
        ('robbers', "In a quiet forest, two robbers jumped out of the trees."),
        ('alone', "He had no weapon, and nobody was around to help."),
        ('cranes', "The only things nearby were cranes, flying overhead."),
        ('fell', "As he fell, he looked up at them."),
        ('witness', "\"Cranes, you saw this. You will be my witnesses.\""),
        ('laughed', "The robbers laughed, took his things, and left him on the road."),
        ('found', "His body was found the next day."),
        ('angry', "All of Corinth was angry, but nobody had seen anything."),
        ('never', "The killers were never caught."),
        ('theater', "Weeks later, the whole city gathered in the open-air theater."),
        ('crowd', "Thousands of people were there, the murderers among them."),
        ('flock', "In the middle of the play, a flock of cranes flew over the theater."),
        ('lookup', "One of the robbers looked up and laughed."),
        ('blurt', "\"Look,\" he said to his friend. \"The witnesses of Ibycus.\""),
        ('turned', "The man in front of him turned around."),
        ('next', "So did the next one, and the next."),
        ('nobody', "Nobody had ever told the crowd about the cranes."),
        ('taken', "The two men were taken that same day."),
        ('confessed', "And they confessed to everything."),
        ('after', "The cranes had been his witnesses after all."),
    ],
}

EVENTS = [
    ('poet', 0, 0.2, 'ding', 0.2),
    ('robbers', 0, 0.4, 'slap', 0.3),
    ('cranes', 0, 0.2, 'wind', 0.2),
    ('fell', 0, 0.3, 'thud', 0.3),
    ('laughed', 0, 0.1, 'yell', 0.15),
    ('found', 0, 0.2, 'wind', 0.2),
    ('angry', 0, 0.1, 'yell', 0.3),
    ('never', 0, 0.2, 'thud', 0.25),
    ('theater', 0, 0.2, 'horn', 0.25),
    ('crowd', 0, 0.0, 'yell', 0.2),
    ('flock', 0, 0.3, 'wind', 0.25),
    ('turned', 0, 0.3, 'boing', 0.2),
    ('next', 0, 0.0, 'boing', 0.2), ('next', 1, 0.0, 'boing', 0.2),
    ('taken', 0, 0.2, 'lock', 0.3),
    ('confessed', 0, 0.2, 'thud', 0.25),
    ('after', 0, 0.3, 'wind', 0.2),
]
