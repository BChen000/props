"""poses: posing and keying helpers for the marble girl rig (bpy), in world terms so scripts don't need to know bone
rolls.
  arm(rig, 'R', wrist=(x, y, z), fingers=(dx, dy, dz), palm=(nx, ny, nz))   # IK hand target, world space
  hand(rig, 'R', 'point')                                                     # finger preset (HANDS)
  face(rig, eye_L=0, eye_R=0, mouth=3)  or  expression(rig, 'happy')         # painted states (face.py)
  spine(rig, lean=5, twist=-8), head(rig, nod=-6, turn=10, tilt=4)            # degrees
  key(rig, frame)                                                             # key everything above
"""
import math

import numpy as np
from mathutils import Euler, Matrix, Vector

import face as FACE

# finger curls in degrees per joint (01, 02, 03), positive toward the palm; 'spread' fans the fingers (deg)
HANDS = {
    'relaxed': dict(index=(10, 14, 8), middle=(14, 18, 10), ring=(18, 20, 12), pinky=(22, 22, 14), thumb=(4, 10, 8),
                    spread=0, swing=-12),
    'open': dict(index=(0, 2, 2), middle=(0, 2, 2), ring=(0, 2, 2), pinky=(0, 2, 2), thumb=(-6, 0, 0), spread=8),
    'fist': dict(index=(80, 95, 55), middle=(84, 98, 58), ring=(86, 98, 58), pinky=(88, 95, 55), thumb=(18, 38, 32),
                 spread=0, swing=-58),
    'point': dict(index=(0, 2, 0), middle=(82, 98, 58), ring=(86, 98, 58), pinky=(88, 95, 55), thumb=(16, 36, 30),
                  spread=0, swing=-50),
    'pinch': dict(index=(48, 52, 30), middle=(70, 80, 46), ring=(80, 86, 50), pinky=(84, 88, 50), thumb=(30, 34, 22),
                  spread=0, swing=-38),
    'cup': dict(index=(22, 26, 14), middle=(24, 28, 16), ring=(26, 30, 16), pinky=(28, 30, 18), thumb=(10, 14, 10),
                spread=2, swing=-22),
    'thumbs_up': dict(index=(84, 98, 58), middle=(86, 98, 58), ring=(86, 98, 58), pinky=(88, 95, 55),
                      thumb=(-12, -4, 0), spread=0),
    'snap': dict(index=(20, 26, 12), middle=(30, 36, 18), ring=(70, 85, 50), pinky=(78, 85, 50), thumb=(16, 22, 10),
                 spread=0, swing=-40),
    'hold': dict(index=(22, 28, 14), middle=(24, 30, 16), ring=(26, 30, 16), pinky=(28, 30, 18), thumb=(6, 10, 6),
                 spread=1, swing=40),           # round a jar: fingers wrap its front, the thumb up along its side
}
# 'swing' turns the thumb about its own pad axis (degrees). Negative tucks it across a fist or a pointing hand
# (without it the thumb stands out like a hitchhiker's); positive lays it along the index side, as in 'hold'.
FINGERS = ('thumb', 'index', 'middle', 'ring', 'pinky')
SPREAD_SIGN = dict(thumb=0.0, index=-1.0, middle=-0.3, ring=0.4, pinky=1.0)


def _pb(rig, name):
    return rig.pose.bones[name]


def set_world(rig, name, loc=None, rot=None):
    """Put a pose bone at a world location / rotation (3x3, bone axes as columns: x, y along the bone, z)."""
    pb = _pb(rig, name)
    Wi = rig.matrix_world.inverted()
    M = pb.matrix.copy()
    if rot is not None:
        R = Matrix(np.asarray(rot, float).tolist()).to_4x4()
        M = (Wi.to_3x3().to_4x4() @ R)
        M.translation = pb.matrix.translation
    if loc is not None:
        M.translation = Wi @ Vector(loc)
    pb.matrix = M


def arm(rig, sd, wrist, fingers, palm):
    """IK: wrist position, the direction the fingers point, the direction the palm faces (all world)."""
    y = np.asarray(fingers, float)
    y /= np.linalg.norm(y)
    z = np.asarray(palm, float)
    z = z - y * (z @ y)
    z /= np.linalg.norm(z)
    x = np.cross(y, z)
    set_world(rig, 'hand_ik.' + sd, loc=wrist, rot=np.stack([x, y, z], 1))


def elbow(rig, sd, pos):
    set_world(rig, 'elbow_pole.' + sd, loc=pos)


def hand(rig, sd, preset='relaxed', mix=1.0, base='relaxed'):
    """Finger curls from HANDS (blend `mix` of preset over `base`)."""
    A, B = HANDS[base], HANDS[preset]
    for fn in FINGERS:
        a, b = np.array(A[fn], float), np.array(B[fn], float)
        c = a * (1 - mix) + b * mix
        sp = (A['spread'] * (1 - mix) + B['spread'] * mix) * SPREAD_SIGN[fn]
        for i in range(3):
            pb = _pb(rig, f'{fn}_0{i + 1}.{sd}')
            pb.rotation_mode = 'XYZ'
            spz = math.radians(sp) * (1 if sd == 'L' else -1) if i == 0 else 0.0
            if fn == 'thumb' and i == 0:          # swing the thumb across toward the palm (opposition)
                sw = A.get('swing', 0.0) * (1 - mix) + B.get('swing', 0.0) * mix
                spz = math.radians(sw) * (1 if sd == 'L' else -1)
            pb.rotation_euler = Euler((math.radians(c[i]), 0.0, spz), 'XYZ')


def face(rig, **states):
    """Set the painted states: eye_L, eye_R, mouth (indices or names from settings.EYES / MOUTHS)."""
    from settings import EYES, MOUTHS
    pf = _pb(rig, 'face')
    for k, v in states.items():
        if isinstance(v, str):
            v = (MOUTHS if k == 'mouth' else EYES).index(v)
        pf[k] = int(v)


def expression(rig, name):
    face(rig, **FACE.values(name))


def _rot(rig, name, x=0.0, y=0.0, z=0.0):
    pb = _pb(rig, name)
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = Euler((math.radians(x), math.radians(y), math.radians(z)), 'XYZ')


def spine(rig, lean=0.0, twist=0.0, side=0.0):
    """Lean forward (+), twist toward her left (+), bend to her left (+): split over spine and chest."""
    _rot(rig, 'spine', lean * 0.5, twist * 0.4, -side * 0.5)
    _rot(rig, 'chest', lean * 0.5, twist * 0.6, -side * 0.5)


def head(rig, nod=0.0, turn=0.0, tilt=0.0):
    """Nod down (+), turn toward her left (+), tilt toward her left shoulder (+): split over neck and head."""
    _rot(rig, 'neck', nod * 0.35, turn * 0.35, -tilt * 0.35)
    _rot(rig, 'head', nod * 0.65, turn * 0.65, -tilt * 0.65)


def shoulders(rig, up_l=0.0, up_r=0.0):
    _rot(rig, 'shoulder.L', 0, 0, up_l)
    _rot(rig, 'shoulder.R', 0, 0, -up_r)


BODY_KEYS = ['spine', 'chest', 'neck', 'head', 'shoulder.L', 'shoulder.R', 'hips']


def key(rig, frame, body=True, arms=True, hands=True, face_=True):
    """Insert keys for the posed controls at `frame`."""
    pbs = rig.pose.bones
    names = []
    if body:
        names += BODY_KEYS
    if arms:
        names += ['hand_ik.L', 'hand_ik.R', 'elbow_pole.L', 'elbow_pole.R']
    for n in names:
        pb = pbs[n]
        pb.keyframe_insert('location', frame=frame)
        if pb.rotation_mode == 'QUATERNION':
            pb.keyframe_insert('rotation_quaternion', frame=frame)
        else:
            pb.keyframe_insert('rotation_euler', frame=frame)
    if hands:
        for sd in 'LR':
            for fn in FINGERS:
                for i in range(3):
                    pbs[f'{fn}_0{i + 1}.{sd}'].keyframe_insert('rotation_euler', frame=frame)
    if face_:
        pf = pbs['face']
        for nm in ('eye_L', 'eye_R', 'mouth'):
            pf.keyframe_insert(f'["{nm}"]', frame=frame)
