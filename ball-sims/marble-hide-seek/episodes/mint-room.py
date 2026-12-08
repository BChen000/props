"""Hide and Seek in the mint room (Marble Pop, Dec 8 2026): a new hiding order, blue hides at the tower and wins,
mint walls, no words on screen.

    EPISODE=mint-room python3 make_video.py      # -> build/Marble_Hide_and_Seek_Mint.mp4
"""
NO_WORDS = True
HIDE_AT = {"RED": "bridge", "PURPLE": "pen", "GREEN": "corner", "YELLOW": "stack", "ORANGE": "tunnel",
           "BLUE": "base"}
WALL_SRGB = (190, 226, 212)
BASEBOARD_SRGB = (240, 246, 242)
FLOOR_SRGB = (212, 200, 186)
FILE = "Marble_Hide_and_Seek_Mint"
