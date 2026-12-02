"""layout: where everything sits on the marble girl's desk for the inflation episode, and the event times.
Shared by sim.py (pybullet) and animate.py (Blender). Metres, Z up, she faces -Y; the camera looks from -Y."""
DESK_Z = 0.70
FPS = 24
T_OFF = 0.25                        # the narration starts this late in the video
ROOT_Z = -0.19                      # seated: the rig's root lowered
MARBLE_R = 0.0095
JAR = dict(x=-0.205, y=-0.300, r_in=0.040, r_out=0.0465, h=0.165, bottom=0.006)
TUBE = dict(x=0.262, y=-0.290, r_in=0.0112, r_out=0.0135, h=0.215, base=0.012)
POPS = dict(x=0.140, y=-0.310)      # the lollipop stand's centre
DESK = dict(y=-0.27, depth=0.46)    # the desk is in front of her, she faces the camera across it
NOTEBOOK = (0.0, -0.215)
LAMP = (0.50, -0.09)
# events (video seconds), set by hand from the line times in build/voice/timeline.json (+ T_OFF): the pour starts
# half a second after line 5 ends, the five price marbles drop between line 8 and line 9
POUR = (14.95, 15.95)               # 30 new marbles rain into the jar
TUBE_DROP = (23.62, 23.80, 23.98, 24.16, 24.34)   # the price goes up: 5 marbles into the tube
