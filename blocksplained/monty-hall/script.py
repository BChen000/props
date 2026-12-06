"""The script of "The Monty Hall Problem in Minecraft", one line per entry: (text, caption colours by word, pause after the
line in s). The draft voice (narration/narrate.py) and GJ's ElevenLabs read (narration/place_read.py) both turn it into
words.json: every word of these lines in order, with its time. index.html finds its beats by these words, so the picture
follows whichever read is placed. Blockrates is spelled the way ElevenLabs says it like Socrates; the captions show "Blockrates"."""
G, R, Y, A, O, P, GR, GO = '#55ff55', '#ff5555', '#ffdd33', '#55ffff', '#ffaa00', '#ff77cc', '#aaaaaa', '#ffcc33'
LINES = [
    ("Sussy Steve is stuck between two magma blocks, and only one of these three doors gets him out.",
     {'sussy': P, 'steve': P, 'stuck': R, 'magma': O, 'blocks': O, 'one': Y, 'three': Y, 'doors': Y, 'out': G}, 0.4),
    ("Behind one door is a lever that sets him free. Behind the other two: creepers. Pick a creeper, and he can't get out. And if he can't get out, he gets the piston.",
     {'lever': G, 'free': G, 'two': R, 'creepers': R, 'creeper': R, "can't": R, 'piston': R}, 0.4),
    ("He picks door number one.", {'picks': Y, 'one': Y}, 0.35),
    ("Then the Block Buster, who knows where the lever is, blasts open door number three. It's a creeper.",
     {'block': R, 'buster': R, 'knows': O, 'lever': G, 'blasts': R, 'three': Y, 'creeper': R}, 0.35),
    ("Now he offers Steve a deal: keep door one, or switch to door two?", {'deal': O, 'keep': Y, 'one': Y, 'switch': G, 'two': G}, 0.4),
    ("Steve figures it doesn't matter. Two doors left, so it's fifty-fifty.", {'steve': P, "doesn't": GR, 'matter': GR, 'fifty-fifty': O}, 0.4),
    ("But Blockruh-teez says: always switch.", {'blockruh-teez': G, 'always': G, 'switch': G}, 0.45),
    ("When Steve picked, he had a one in three chance of being right.", {'steve': P, 'one': Y, 'three': Y, 'right': G}, 0.3),
    ("That means two times out of three, the lever was behind one of the other doors.", {'two': O, 'three': O, 'lever': G, 'other': O, 'doors': O}, 0.35),
    ("And the Block Buster will never open the lever's door. He always shows a creeper.", {'block': R, 'buster': R, 'never': R, "lever's": G, 'creeper': R}, 0.35),
    ("So whenever the lever was over there, it's now behind door two.", {'lever': G, 'door': G, 'two': G}, 0.4),
    ("Staying wins one time in three. Switching wins two times in three.", {'staying': R, 'one': R, 'switching': G, 'two': G}, 0.45),
    ("Still not convinced? Imagine a hundred doors.", {'convinced': O, 'hundred': Y, 'doors': Y}, 0.35),
    ("Steve picks one, and the Block Buster blasts open ninety-eight creeper doors.", {'steve': P, 'one': Y, 'block': R, 'buster': R, 'blasts': R, 'ninety-eight': R, 'creeper': R}, 0.4),
    ("Would you really keep your first guess, or take the one door he skipped?", {'keep': R, 'first': R, 'skipped': G}, 0.45),
    ("Steve switches to door two. The lever!", {'steve': P, 'switches': G, 'two': G, 'lever': G}, 0.4),
    ("He's free. That's the Monty Hall problem.", {'free': G, 'monty': Y, 'hall': Y, 'problem': Y}, 0.45),
    ("And then he steps right onto another magma block.", {'steps': O, 'magma': R, 'block': R}, 0.0),
]
SHOW = {'Blockruh-teez': 'Blockrates'}   # how a spelled-for-the-voice word is captioned
SAY = {}
