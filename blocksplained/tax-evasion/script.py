"""The script of "Tax Fraud in Minecraft", one line per entry: (text, caption colours by word, pause after the line in s).
The draft voice (narration/narrate.py) and GJ's ElevenLabs read (narration/place_read.py) both turn it into words.json:
every word of these lines in order, with its time. index.html finds its beats by these words, so the picture follows
whichever read is placed. Blockrates is spelled the way ElevenLabs says it like Socrates; the captions show "Blockrates"."""
G, R, Y, A, O, P, GR = '#55ff55', '#ff5555', '#ffdd33', '#55ffff', '#ffaa00', '#ff77cc', '#aaaaaa'
EM = '#55ff55'   # emeralds
LINES = [
    ("Sussy Steve just committed tax fraud!", {'sussy': P, 'steve': P, 'tax': R, 'fraud': R}, 0.4),
    ("If he doesn't pay up by sunrise, he gets the piston.", {'pay': Y, 'sunrise': O, 'piston': R}, 0.45),
    ("He sold his diamonds to the villagers for sixty emeralds.", {'diamonds': A, 'villagers': O, 'sixty': EM, 'emeralds': EM}, 0.3),
    ("In this village, every trade pays a tax: one emerald out of every ten.", {'tax': Y, 'one': EM, 'ten': EM}, 0.3),
    ("That pays for the iron golems, the lanterns and the paths.", {'golems': GR, 'lanterns': Y, 'paths': O}, 0.3),
    ("So Steve owed six emeralds.", {'steve': P, 'six': EM, 'emeralds': EM}, 0.35),
    ("But he wrote down that he only made twenty, and hid the other forty under his floor.", {'twenty': R, 'hid': R, 'forty': EM, 'floor': O}, 0.3),
    ("So he paid two.", {'two': R}, 0.45),
    ("Lying about your taxes is tax fraud. Hiding money so you don't pay is tax evasion. Both are crimes.", {'lying': R, 'fraud': R, 'hiding': R, 'evasion': R, 'crimes': R}, 0.4),
    ("Paying less by following the rules is different. That's tax avoidance, and it's legal.", {'rules': G, 'avoidance': G, 'legal': G}, 0.4),
    ("Then Blockruh-teez checks the books.", {'blockruh-teez': G, 'books': O}, 0.3),
    ("The villagers wrote down every trade. Sixty emeralds. Steve's book says twenty.", {'villagers': O, 'sixty': EM, 'emeralds': EM, "steve's": P, 'twenty': R}, 0.3),
    ("Numbers that don't match are how a lot of tax cheats get caught.", {'match': R, 'caught': R}, 0.35),
    ("Even Al Capone went to prison for tax evasion.", {'al': O, 'capone': O, 'prison': R, 'tax': R, 'evasion': R}, 0.4),
    ("Now Steve owes four more emeralds, plus a fine. And the sun is coming up.", {'steve': P, 'four': EM, 'emeralds': EM, 'fine': R, 'sun': O}, 0.4),
    ("Steve tries to run, and gets stuck between the iron bars.", {'steve': P, 'run': O, 'stuck': R, 'iron': GR, 'bars': GR}, 0.5),
    ("The Block Buster arrives. Steve pays every last emerald.", {'block': R, 'buster': R, 'steve': P, 'pays': G, 'emerald': EM}, 0.5),
    ("Looks like he found a new tax bracket.", {'tax': Y, 'bracket': Y}, 0.0),
]
SHOW = {'Blockruh-teez': 'Blockrates'}   # how a spelled-for-the-voice word is captioned
