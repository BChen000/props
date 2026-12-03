"""layout: where things are, shared by library.py (Blender, the plates) and make_art.py (Kenji and the type), so the
drawing stands in the set from the same camera. Metres, Z up; the cameras look towards +Y, at the back wall.

YouTube's channel art sizes (Dec 2026): the avatar is uploaded square (800 x 800) and shown as a circle, down to
~36 px in comments. The banner is 2560 x 1440: TVs show all of it, desktops a 2560 x 423 strip across the middle,
phones only the middle 1546 x 423 (the part that always shows, so the name and Kenji go there).
"""

# --------------------------------------------------------------------------- the room
BACK_Y = 2.6                  # the back wall (bookshelves, fireplace, window)
ROOM_X = (-6.0, 6.0)
CEIL = 3.9
FIRE_X = -3.75                # the fireplace's centre on the back wall
SHELF_X = (-2.6, 2.85)        # the bookshelves between the fireplace and the window
WIN_X = 3.95                  # the window's centre
CHAIR = dict(at=(2.75, 0.75), yaw=-28.0)     # the wingback armchair (yaw in degrees; 0 faces the camera)
LAMP_AT = (3.55, 1.45)
TABLE_AT = (1.95, 0.25)

# --------------------------------------------------------------------------- the cameras (fov is vertical, degrees)
# dof: (focus distance m, f-stop); the f-stops are far below a real lens's so the shelves soften behind Kenji
CAMS = {
    'banner': dict(eye=(0.0, -7.0, 1.2), target=(0.0, 2.6, 1.2), fov=32.6, size=(2560, 1440), dof=(6.0, 0.45)),
    'avatar': dict(eye=(-0.35, -1.75, 1.24), target=(-1.62, 0.52, 1.16), fov=21.0, size=(1200, 1200),
                   dof=(2.6, 0.5)),
}
KENJI = {     # where Kenji stands for each plate, and which way he turns (degrees; 0 faces -Y)
    'banner': dict(at=(-1.35, -1.0), yaw=None),     # None: turned to face the camera
    'avatar': dict(at=(-1.62, 0.52), yaw=None),
}

# --------------------------------------------------------------------------- YouTube's safe areas
BANNER = (2560, 1440)
DESKTOP = (2560, 423)         # centred
SAFE = (1546, 423)            # centred: shows on every device
AVATAR = 800
