"""The Thieves Who Watered the Garden: Indian folktale of Tenali Rama (Tenali Ramakrishna, poet at the Vijayanagara
court of Krishnadevaraya, 16th century), retold for Fedora Fables in the Pearl Vase "(no outline)" look. In a drought,
Tenali spots thieves in his garden, loudly tells his wife the jewels are going down the well, drops in a box of rocks,
and the thieves haul water all night, watering his garden.

Narration: GJ's ElevenLabs read (narration.mp3, Dec 6 2026), timed by ../myth-kit/ext_voice.py. STORY lines are
(scene, caption) in screen order; the captions match the read word for word.
"""
TITLE = 'The Thieves Who Watered the Garden'
THUMB_T = ('pulling', 1.2)
THUMB_CAPTION = False
YOUTUBE = dict(title='He Tricked Thieves Into Doing His Chores',
               description="During a drought, a famous trickster spots thieves hiding behind his house. He doesn't call the guards.\n\nBased on a folktale about Tenali Rama, the court poet of Vijayanagara.\n\n#shorts #folklore #india #story")
MUSIC_DB = -19.0
# a sly plucked bed: D minor, Dm - Gm - A - Dm
MUSIC = dict(BPM=100, PROG=[(38, (62, 65, 69)), (43, (62, 67, 70)), (45, (64, 69, 73)), (38, (62, 65, 69))],
             ARP=(0, 2, 1, 2, 0, 3, 1, 2))
STORY = {
    'name': 'tenali',
    'hook': ('', ''),
    'lines': [
        ('drought', "There was a drought, and Tenali Rama's garden was dying."),
        ('well', "The well behind his house was deep, and hauling water was hard work."),
        ('shadows', "One night, he saw shadows behind the bushes. Thieves."),
        ('guards', "He didn't call the guards."),
        ('inside', "Instead, he walked inside and spoke loudly to his wife."),
        ('safe', "\"With all these thieves around, our jewels aren't safe in the house.\""),
        ('hide', "\"Let's hide them at the bottom of the well.\""),
        ('box', "He filled a heavy box with rocks, carried it outside, and dropped it in."),
        ('splash', "Splash."),
        ('bed', "Then the two of them went to bed."),
        ('crept', "The thieves crept to the well."),
        ('pulling', "It was too deep to climb down, so they started pulling up the water."),
        ('bucket', "Bucket after bucket."),
        ('poured', "They poured it out onto the ground, all around the garden."),
        ('night', "They worked all night."),
        ('reached', "Just before sunrise, they finally reached the box."),
        ('opened', "They pulled it up and opened it."),
        ('rocks', "Rocks."),
        ('thanks', "Behind them, a voice said, \"Thank you.\""),
        ('door', "Tenali Rama was standing at the door."),
        ('weeks', "\"I haven't been able to water that garden in weeks.\""),
        ('ran', "The thieves ran, and they never came back."),
    ],
}

EVENTS = [
    ('drought', 0, 0.3, 'wind', 0.15),
    ('shadows', 0, 0.4, 'thud', 0.2),
    ('guards', 0, 0.2, 'boing', 0.2),
    ('box', 0, 0.3, 'thud', 0.25),
    ('splash', 0, 0.0, 'slap', 0.3),
    ('bed', 0, 0.3, 'pop', 0.2),
    ('bucket', 0, 0.0, 'pop', 0.2), ('bucket', 1, 0.0, 'pop', 0.2),
    ('night', 0, 0.2, 'wind', 0.15),
    ('reached', 0, 0.3, 'ding', 0.25),
    ('opened', 0, 0.4, 'lock', 0.25),
    ('rocks', 0, 0.0, 'thud', 0.35),
    ('thanks', 0, 0.3, 'ding', 0.25),
    ('ran', 0, 0.1, 'yell', 0.25),
]
