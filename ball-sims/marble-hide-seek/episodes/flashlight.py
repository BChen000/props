"""Hide and Seek: Lights Out (Marble Pop, Dec 25 2026). Right after READY OR NOT! the lamps go out. The seeker clicks on a
flashlight and searches the dark playground: only what the beam touches can be seen, and every block throws a long shadow.
At TIME'S UP the lights come back on and the marble nobody found rolls out. A new cast, a plum mat, painted blocks and a
camera that looks across the room. No words on screen.

    EPISODE=flashlight python3 make_video.py      # -> build/Marble_Hide_and_Seek_Flashlight.mp4
"""
NO_WORDS = True
FLASHLIGHT = True
HIDERS = [("PINK", (255, 92, 176)), ("CYAN", (34, 205, 235)), ("LIME", (150, 228, 48)), ("ORANGE", (255, 134, 24)),
          ("PURPLE", (150, 76, 240)), ("YELLOW", (255, 214, 44))]
HIDE_AT = {"ORANGE": "bridge", "PURPLE": "pen", "LIME": "corner", "YELLOW": "stack", "PINK": "tunnel", "CYAN": "base"}
COUNT_FROM = 4
MAT_SRGB = (112, 88, 158)
WOOD_SRGB = (238, 214, 190)
WALL_SRGB = (150, 176, 214)
BASEBOARD_SRGB = (240, 242, 248)
FLOOR_SRGB = (196, 176, 160)
CAM_AZ = math.radians(-7.0)
CAM_EL = math.radians(57.0)
CAM_TARGET = (-1.0, 0.0, -9.0)
CAM_DIST = 141.0
FLASH.update(night=(0.036, 0.048, 0.10))
MUSIC_BPM = (108, 134, 160)
# a creeping tune of our own in A minor, as (midi, eighth notes): repeated until TIME'S UP cuts the music
_CREEP = [(57, 1), (60, 1), (64, 1), (60, 1), (63, 2), (62, 2), (57, 1), (60, 1), (64, 1), (69, 1), (68, 2), (64, 2),
          (65, 1), (64, 1), (62, 1), (60, 1), (59, 1), (60, 1), (62, 1), (59, 1), (57, 1), (56, 1), (57, 1), (59, 1), (57, 4),
          (69, 1), (68, 1), (69, 1), (64, 1), (67, 2), (65, 2), (62, 1), (65, 1), (69, 1), (65, 1), (64, 4),
          (60, 1), (62, 1), (63, 1), (64, 1), (62, 1), (60, 1), (59, 1), (57, 1), (56, 2), (59, 2), (57, 4)]
MUSIC_SONG = _CREEP * 4
THUMB_EVENT = "where"            # the beam on the five found marbles, five long shadows
THUMB_AFTER = 1.1
FILE = "Marble_Hide_and_Seek_Flashlight"
