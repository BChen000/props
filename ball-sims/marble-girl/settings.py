"""settings: the marble girl's proportions, joints, palette and face layout (metres, Z up, she faces -Y).
Shipped values; girl_geo.py, face_atlas.py and build_girl.py all read them from here.
Her look follows GJ's lofi "marble girl" stream art (../marble-grand-prix/assets/girl/marble_girl_4x.png): an indigo
bob with blunt bangs and a top bun, teal headphones with pink caps, a mustard hoodie with white drawstrings and a
blue marble patch on the sleeve. Her features are painted on like the art's (closed lash eyes, a tiny smile); open,
wide and squeezed eyes and 14 mouth shapes let her talk to the camera."""
import numpy as np

# --------------------------------------------------------------------------- palette (sRGB 0-255)
PAL = dict(
    skin=(248, 198, 170), skin_shadow=(214, 150, 140), blush=(236, 120, 132),
    hair=(60, 42, 108), hair_hi=(136, 112, 204), hair_rim=(150, 120, 220), hair_tie=(226, 120, 160),
    hoodie=(228, 152, 48), hoodie_rib=(212, 138, 40), hoodie_inner=(176, 108, 34),
    string=(240, 232, 214), aglet=(70, 48, 38), grommet=(92, 66, 50),
    phones=(94, 146, 154), phones_dark=(62, 98, 106), phones_pink=(214, 72, 150),
    patch=(58, 108, 222),
    pants=(50, 46, 86), shoe=(246, 244, 248), sole=(176, 150, 222), lace=(236, 232, 244),
    iris=(44, 26, 62), iris_lo=(112, 78, 150), pupil=(12, 6, 18), sclera=(250, 246, 244),
    lash=(34, 22, 40), brow=(52, 38, 96), mouth=(122, 44, 70), tongue=(232, 118, 138),
    teeth=(255, 255, 252), lip=(176, 58, 70),
)


def lin(c):
    """sRGB 0-255 -> linear 0-1."""
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# --------------------------------------------------------------------------- skeleton (rest pose: A-pose)
ARM_DROP = np.radians(50.0)          # upper arm below horizontal
UPPER_ARM, FOREARM = 0.245, 0.215
FOREARM_DIR = np.array([0.60, -0.18, -0.78])
FOREARM_DIR = FOREARM_DIR / np.linalg.norm(FOREARM_DIR)

J = dict(
    root=(0.0, 0.0, 0.0),
    hips=(0.0, 0.010, 0.800), spine=(0.0, 0.010, 0.920), chest=(0.0, 0.012, 1.030),
    neck=(0.0, 0.018, 1.185), head=(0.0, 0.016, 1.311), head_top=(0.0, 0.016, 1.541),
    clav_L=(0.030, 0.014, 1.170), arm_L=(0.122, 0.015, 1.150),          # slim, sloping shoulders, like the art
    hip_L=(0.074, 0.012, 0.790), knee_L=(0.080, 0.000, 0.445), ankle_L=(0.082, 0.030, 0.092),
    ball_L=(0.082, -0.070, 0.022), toe_L=(0.082, -0.128, 0.022),
)
J = {k: np.array(v, float) for k, v in J.items()}
J['elbow_L'] = J['arm_L'] + UPPER_ARM * np.array([np.cos(ARM_DROP), 0.0, -np.sin(ARM_DROP)])
J['wrist_L'] = J['elbow_L'] + FOREARM * FOREARM_DIR

# hand frame (left hand): columns = local x (fingers), y (pinky side; the thumb is at -y), z (back of the hand)
_lx = FOREARM_DIR
_lz = np.array([1.0, 0.0, 0.0]) - _lx * _lx[0]
_lz /= np.linalg.norm(_lz)
_ly = np.cross(_lz, _lx)
HAND_FRAME_L = np.stack([_lx, _ly, _lz], 1)

# the hand in its own frame (origin at the wrist joint)
PALM_LEN = 0.074
HAND_SCALE = 0.90                   # the whole hand scaled about the wrist: small hands, like the art
FINGERS = dict(        # knuckle (x, y, z), spread about z (deg, + toward pinky), phalanx lengths, radii at the 4 joints
    index=dict(base=(0.071, -0.0245, 0.000), spread=-5.0, lens=(0.032, 0.020, 0.0165), r=(0.0101, 0.0097, 0.0092, 0.0087)),
    middle=dict(base=(0.0745, -0.0080, 0.0015), spread=-1.0, lens=(0.035, 0.022, 0.0175), r=(0.0104, 0.0100, 0.0095, 0.0089)),
    ring=dict(base=(0.0715, 0.0085, 0.000), spread=3.5, lens=(0.033, 0.021, 0.0165), r=(0.0099, 0.0095, 0.0090, 0.0085)),
    pinky=dict(base=(0.0650, 0.0235, -0.0025), spread=9.0, lens=(0.026, 0.0165, 0.0150), r=(0.0091, 0.0087, 0.0083, 0.0078)),
)
FINGER_REST_CURL = 9.0              # degrees per joint toward the palm in the rest pose
THUMB = dict(base=(0.020, -0.023, -0.011), yaw=-46.0, pitch=-36.0, lens=(0.030, 0.025, 0.0205),
             r=(0.0136, 0.0121, 0.0109, 0.0097), curl=(14.0, 12.0))

# --------------------------------------------------------------------------- head and face
HEAD = dict(cranium_c=(0.0, 0.020, 1.405), cranium_r=(0.094, 0.104, 0.106),     # set back: no bulging forehead
            face_c=(0.0, -0.040, 1.356), face_r=(0.063, 0.058, 0.084),            # an oval face that tapers to the chin
            jaw_c=(0.0, -0.026, 1.307), jaw_r=(0.060, 0.068, 0.050),            # a soft, round jaw (not angular)
            cheek_c=(0.041, -0.050, 1.336), cheek_r=0.032,          # soft round cheeks
            chin_c=(0.0, -0.046, 1.281), chin_r=0.027,
            k_face=0.022, k_jaw=0.034, k_chin=0.03, k_cheek=0.04)                  # blends: bigger = softer
# the head, hair and headphones are modelled in "head space" and scaled up about this point (a bigger, cuter head)
HEAD_SCALE, HEAD_PIVOT = 1.0, np.array([0.0, 0.016, 1.27])
HEAD_LIFT = np.array([0.0, 0.0, 0.008])        # the neck a little longer than the base model, like the art
BANGS_Z = 1.394                      # the fringe's lower edge (head space), its clump tips just above the lashes
# the hole in the bob follows the face's own outline (plus a margin), so her cheeks and jaw show their oval shape with
# the side hair close behind them; the fringe ends in pointed clumps (depth, spacing; a second finer set)
FACE_OPENING = dict(margin=0.004, min_hw=0.042, clump=(0.0062, 0.031), clump2=(0.0022, 0.019))
NOSE = dict(bridge=((0.0, -0.0905, 1.3640), (0.0, -0.1015, 1.3480)), bridge_r=0.0028, tip=(0.0, -0.1040, 1.3440),
            tip_r=0.0040, wing=(0.0045, -0.0985, 1.3430), wing_r=0.0027)                 # small and soft, like the art's

# --------------------------------------------------------------------------- painted features (head space)
# like the lofi art: thin painted lines on the smooth 3D face. Each feature is a square cell of face_atlas.py's
# atlas, front-projected onto the head around its centre.
FACE = dict(eye_x=0.0385, eye_z=1.371, eye_cell=0.068, mouth_z=1.293, mouth_cell=0.040)
BLUSH = dict(x=0.046, y=-0.078, z=1.340, rx=0.017, rz=0.011)
EYES = ['closed', 'happy', 'sleepy', 'open', 'wide', 'squeeze']
MOUTHS = ['smile', 'neutral', 'mbp', 'talk', 'aa', 'ee', 'oh', 'oo', 'fv', 'ch', 'grin', 'gasp', 'frown', 'smirk']
# --------------------------------------------------------------------------- lip sync
# misaki/espeak phoneme -> mouth cell
VISEME = {}
for ch in 'pbm':
    VISEME[ch] = 'mbp'
for ch in 'fv':
    VISEME[ch] = 'fv'
for ch in 'θðlntdɾ':
    VISEME[ch] = 'talk'
for ch in 'ʃʒʧʤ':
    VISEME[ch] = 'ch'
for ch in 'szkgɡŋhjrɹ':
    VISEME[ch] = 'ee'
for ch in 'ieɪɛA':                  # misaki: A = the diphthong in "say"
    VISEME[ch] = 'ee'
for ch in 'aæɑɐʌəɜɚɝᵻᵊI':          # I = the diphthong in "my"
    VISEME[ch] = 'aa'
for ch in 'oOɔɒWY':                 # O = "go", W = "now", Y = "boy"
    VISEME[ch] = 'oh'
for ch in 'uUʊwQ':
    VISEME[ch] = 'oo'
VOWELS = set('ieɪɛAaæɑɐʌəɜɚɝᵻᵊIoOɔɒWYuUʊQ')


def to_head_space(v):
    """Head-space (modelling) coordinates -> world: the head, hair and headphones are scaled about HEAD_PIVOT."""
    return HEAD_PIVOT + (np.asarray(v, float) - HEAD_PIVOT) * HEAD_SCALE + HEAD_LIFT
