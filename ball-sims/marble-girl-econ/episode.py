"""episode: Marble Girl explains inflation with marble jars (Marble Pop, Dec 2026).
The town's money is a jar of 30 marbles, the town's stuff is six lollipops, so a lollipop costs five marbles (the
price tube holds five). Someone makes 30 more marbles: the jar doubles, the lollipops don't, and the price tube fills
to ten. Lines are (what she says, delivery): gap = pause after the line (s), speed = her pace for that line.
"""
LINES = [
    ("Why does everything cost more every year?", dict(gap=0.30)),                       # 0 hook
    ("Let me show you, with marbles!", dict(gap=0.40)),                                   # 1
    ("Pretend this jar is all the money in our town.", dict(gap=0.30)),                  # 2
    ("And these six lollipops are everything you can buy.", dict(gap=0.30)),            # 3
    ("So one lollipop costs five marbles.", dict(gap=0.55)),                              # 4
    ("But what if someone made more marbles?", dict(gap=1.30)),                           # 5 (the pour)
    ("Now our town has twice as many marbles,", dict(gap=0.20)),                          # 6
    ("but still only six lollipops.", dict(gap=0.40)),                                    # 7
    ("Everyone has more to spend, so the shop raises its price.", dict(gap=0.95)),       # 8 (the price drops in)
    ("Now one lollipop costs ten marbles!", dict(gap=0.45)),                              # 9
    ("That's inflation. More money, same stuff.", dict(gap=0.35)),                       # 10
    ("So every marble buys a little less.", dict(gap=0.45)),                              # 11
    ("Next time, I'll show you how to make your marbles grow!", dict(gap=0.9)),          # 12
]
YOUTUBE = dict(
    title="Why Does Everything Cost More? 🫙",
    description=("Marble Girl explains inflation with a jar of marbles and six lollipops.\n"
                 "Pick your lollipop in the comments 🔴🟡🟢🔵🟣🟠\n"
                 "Made with Blender\n"
                 "#marbles #inflation #economics #shorts"),
)
