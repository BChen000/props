"""face: the marble girl's face controls. Her eyes and mouth are painted on (face_atlas.py), so the face is three
integer sliders on the rig's 'face' bone that pick the painted state: eye_L, eye_R (settings.EYES) and mouth
(settings.MOUTHS). Key them with constant interpolation; ../marble-girl-econ/animate.py drives the mouth from the
voice's phonemes.
"""
from settings import EYES, MOUTHS

DEFAULTS = {'eye_L': EYES.index('closed'), 'eye_R': EYES.index('closed'), 'mouth': MOUTHS.index('smile')}
EXPRESSIONS = {           # eye state, mouth shape
    'neutral': ('closed', 'smile'),
    'calm': ('closed', 'neutral'),
    'happy': ('happy', 'grin'),
    'joy': ('happy', 'aa'),
    'sleepy': ('sleepy', 'smile'),
    'surprised': ('wide', 'gasp'),
    'curious': ('open', 'oo'),
    'worried': ('squeeze', 'frown'),
    'smug': ('closed', 'smirk'),
}


def values(name):
    e, m = EXPRESSIONS[name]
    return {'eye_L': EYES.index(e), 'eye_R': EYES.index(e), 'mouth': MOUTHS.index(m)}
