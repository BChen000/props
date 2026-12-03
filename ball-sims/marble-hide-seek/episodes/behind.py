"""Hide and Seek: Behind You (Marble Pop, Dec 2 2026). The winner never really hides: while the seeker counts, it
creeps up right behind the seeker's back and stays there the whole search, sliding round whenever the seeker turns. At
TIME'S UP it hops out over the seeker's shoulder. No words on screen: sounds, eyes and glows tell it.

    EPISODE=behind python3 make_video.py      # -> build/Marble_Hide_and_Seek_Behind_You.mp4
The twist's timing and distances are the BEHIND_* settings in settings.py.
"""
NO_WORDS = True
BEHIND = True
SEEKER_FORWARD = 3.6            # the seeker counts a little further from the tower, so there's room behind it later
HIDE_AT = {"PURPLE": "bridge", "YELLOW": "pen", "BLUE": "corner", "RED": "stack", "GREEN": "tunnel",
           "ORANGE": "base"}
FILE = "Marble_Hide_and_Seek_Behind_You"
