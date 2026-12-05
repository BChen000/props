"""Hide and Seek: In Plain Sight (Marble Pop, Dec 5 2026). The winner doesn't hide at all: while the others race off
to the bridge, the pen, the corner, the stack and the tunnel, green rolls a few lengths into the open and sits still
on the felt, the same colour as the felt. The seeker searches everywhere else, rolls right past it and ends up
looking around with green just in front of it. At TIME'S UP green's colour comes back and it bounces. A new tiptoe
tune (our own) speeds up as hiders are found, and the room is peach. No words on screen.

    EPISODE=plain-sight python3 make_video.py      # -> build/Marble_Hide_and_Seek_In_Plain_Sight.mp4
"""
NO_WORDS = True
CAMO = True
CAMO_AT = (2.2, 6.8)
HIDE_AT = {"YELLOW": "bridge", "BLUE": "pen", "ORANGE": "corner", "PURPLE": "stack", "RED": "tunnel",
           "GREEN": "base"}
WALL_SRGB = (238, 206, 186)
BASEBOARD_SRGB = (246, 240, 234)
FLOOR_SRGB = (222, 204, 184)
MUSIC_BPM = (112, 138, 166)
# a tiptoe tune of our own in E minor, as (midi, eighth notes): 8 bars, repeated until TIME'S UP cuts the music
_TIPTOE = [(64, 1), (67, 1), (71, 2), (70, 1), (71, 1), (67, 2),
           (64, 1), (67, 1), (71, 1), (76, 1), (75, 2), (71, 2),
           (72, 1), (71, 1), (69, 1), (67, 1), (66, 1), (67, 1), (69, 2),
           (66, 1), (64, 1), (63, 1), (66, 1), (64, 4),
           (67, 1), (71, 1), (74, 2), (73, 1), (74, 1), (71, 2),
           (67, 1), (71, 1), (74, 1), (79, 1), (78, 2), (74, 2),
           (76, 1), (74, 1), (72, 1), (71, 1), (69, 1), (71, 1), (72, 2),
           (71, 1), (69, 1), (67, 1), (66, 1), (64, 4)]
MUSIC_SONG = _TIPTOE * 3
THUMB_EVENT = "where"            # the seeker looking round, green sitting right in front of it
THUMB_AFTER = 1.2
FILE = "Marble_Hide_and_Seek_In_Plain_Sight"
