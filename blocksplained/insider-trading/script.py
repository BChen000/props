"""The script of "Insider Trading in Minecraft", told by Blockrates, one line per entry: (text, caption colours by word,
pause after the line in s). The draft voice (narration/narrate.py) and GJ's ElevenLabs read (narration/place_read.py) both
turn it into words.json: every word of these lines in order, with its time. index.html finds its beats by these words, so the
picture follows whichever read is placed. Senator Goldblock and his golf buddy are made up (no real people, no party)."""
G, R, Y, A, O, P, GR, GO = '#55ff55', '#ff5555', '#ffdd33', '#55ffff', '#ffaa00', '#ff77cc', '#aaaaaa', '#ffcc33'
MC = '#ffcc33'   # Minecoins
LINES = [
    ("Insider trading, explained using Minecraft.", {'insider': GO, 'trading': GO, 'minecraft': G}, 0.45),
    ("This is the Deepslate Mining Company. You can buy a small piece of it, called a share, for ten Minecoins.",
     {'deepslate': A, 'mining': A, 'company': A, 'share': Y, 'ten': MC, 'minecoins': MC}, 0.35),
    ("When the mine does well, everyone wants a share, and the price goes up.", {'everyone': O, 'share': Y, 'price': G, 'up': G}, 0.4),
    ("Now meet Senator Goldblock. On Monday, behind closed doors, the village council votes to buy every diamond this mine digs up.",
     {'senator': GO, 'goldblock': GO, 'monday': O, 'closed': R, 'doors': R, 'council': O, 'diamond': A}, 0.35),
    ("The deal goes public on Friday. Until then, nobody outside that room knows.", {'deal': A, 'friday': O, 'nobody': R, 'knows': R}, 0.35),
    ("So the senator buys a thousand shares, at ten Minecoins each.", {'senator': GO, 'buys': G, 'thousand': Y, 'shares': Y, 'ten': MC, 'minecoins': MC}, 0.35),
    ("Friday comes. The news is out, and the price jumps to fifty.", {'friday': O, 'news': A, 'price': G, 'jumps': G, 'fifty': MC}, 0.35),
    ("He sells, and turns ten thousand Minecoins into fifty thousand.", {'sells': G, 'ten': MC, 'thousand': MC, 'minecoins': MC, 'fifty': MC}, 0.45),
    ("That's insider trading: buying or selling with important news the public doesn't have yet.",
     {'insider': GO, 'trading': GO, 'news': A, 'public': O, "doesn't": R}, 0.45),
    ("Why is that a crime?", {'crime': R}, 0.4),
    ("The players who sold him those shares didn't know about the deal. He won because he peeked at everyone's cards.",
     {'players': O, 'sold': O, "didn't": R, 'know': R, 'peeked': R, 'cards': R}, 0.4),
    ("Telling a friend counts too. If the senator tips off his golf buddy, and his buddy buys, they're both guilty.",
     {'friend': O, 'senator': GO, 'golf': G, 'buddy': G, 'buys': Y, 'both': R, 'guilty': R}, 0.4),
    ("Lawmakers aren't exempt. In the US, the STOCK Act of 2012 says so, and makes them report their trades within forty-five days.",
     {'lawmakers': GO, "aren't": R, 'exempt': R, 'stock': A, 'act': A, '2012': A, 'report': Y, 'forty-five': Y, 'days': Y}, 0.4),
    ("Big trades right before big news are the first thing investigators check.", {'big': Y, 'trades': Y, 'news': A, 'investigators': R, 'check': R}, 0.4),
    ("In real life, that means giving back every coin, fines up to three times the profit, and up to twenty years in prison.",
     {'coin': MC, 'fines': R, 'three': R, 'times': R, 'twenty': R, 'years': R, 'prison': R}, 0.5),
    ("As I always say, the only true wisdom is knowing you know nothing. On the stock market, it's also the law.",
     {'wisdom': G, 'know': G, 'nothing': G, 'stock': A, 'market': A, 'law': Y}, 0.0),
]
SHOW = {}   # how a spelled-for-the-voice word is captioned
SAY = {'2012': 'twenty-twelve'}   # how the draft voice says a word it would otherwise split in two (captions keep the original)
