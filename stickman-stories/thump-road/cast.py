"""The Thump-Thump Road's people, as ../ballhead-toon Person looks: the young engineer (yellow hard hat, teal vest),
his boss (bowler, mustard waistcoat, grey walrus mustache), the rival boss (top hat, plum suit), the crew, the newsboy,
townsfolk and drivers. pose(lib, who, at, ...) stands one of them in the world."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look  # noqa: E402,F401
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import people  # noqa: E402

LOOKS = {
    'eng': dict(hat='hardhat', hat_col='#F2C230', hair='short', hair_col='#5A3A22', outfit='vest', top='#2E8A7A',
                bottom='#3A3A44', build='slim', seed=3),
    'boss': dict(hat='bowler', hat_col='#2A2A30', hair='short', hair_col='#CFC8BC', outfit='waistcoat', top='#C8A030',
                 bottom='#4A3A2A', build='big', face=dict(mustache='walrus', mustache_col='#D8D2C8'), seed=9),
    'rival': dict(hat='tophat', hat_col='#1E1C22', hair='short', hair_col='#2A2020', outfit='suit', top='#4A2E5E',
                  bottom='#2A2230', build='tall', face=dict(mustache='handlebar', mustache_col='#2A2020'), seed=17),
    'crew1': dict(hat='hardhat', hat_col='#F07A22', hair='short', hair_col='#3A2A20', outfit='overalls', top='#3E5E8E',
                  build='big', face=dict(beard=True, beard_col='#5A3A22'), seed=21),
    'crew2': dict(hat='hardhat', hat_col='#F2C230', hair='short', hair_col='#1E1A1C', outfit='hivis', top='#E8E2D4',
                  build='regular', face=dict(mustache='chevron'), seed=23),
    'crew3': dict(hat='hardhat', hat_col='#F07A22', hair='short', hair_col='#8A5A34', outfit='overalls', top='#5A4A3A',
                  build='round', seed=25),
    'pour1': dict(hat='hardhat', hat_col='#FFFFFF', hair='short', hair_col='#3A2A20', outfit='hivis', top='#F2EEE6',
                  build='regular', seed=31),
    'pour2': dict(hat='hardhat', hat_col='#FFFFFF', hair='short', hair_col='#1E1A1C', outfit='overalls', top='#E8E4DC',
                  build='big', face=dict(mustache='walrus', mustache_col='#1E1A1C'), seed=33),
    'news': dict(hat='flatcap', hat_col='#6A5240', hair='short', hair_col='#8A5A34', outfit='vest', top='#8A6A4A',
                 bottom='#4A4A52', build='kid', seed=41),
    'town1': dict(hat='cowboy', hat_col='#8A6A44', hair='short', hair_col='#3A2A20', outfit='shirt_tie', top='#C8D8E8',
                  build='regular', face=dict(mustache='handlebar'), seed=43),
    'town2': dict(hat=None, hair='long', hair_col='#C8783A', outfit='dress', top='#C2563A', build='slim', seed=45),
    'town3': dict(hat='bowler', hat_col='#5A4A3A', hair='short', hair_col='#1E1A1C', outfit='suit', top='#3E5E4A',
                  build='round', seed=47),
    'town4': dict(hat='beanie', hat_col='#2E5E8E', hair='short', hair_col='#E0B050', outfit='tee', top='#E8B83A',
                  build='kid', seed=49),
    'driver': dict(hat='cap', hat_col='#3A3A44', hair='short', hair_col='#3A2A20', outfit='shirt_tie', top='#E8E2D4',
                   build='regular', seed=51),
    'lady': dict(hat=None, hair='bun', hair_col='#5A3A22', outfit='dress', top='#7A4E8E', build='slim', seed=53),
}
PP = {}


def person(who):
    if who not in PP:
        L = dict(LOOKS[who])
        try:
            PP[who] = people.Person(L)
        except Exception:
            L['hair'] = 'short'
            PP[who] = people.Person(L)
    return PP[who]


def pose(lib, who, at, yaw=0.0, z=0.0, **kw):
    return person(who).pose(lib, at=at, yaw=yaw, z=z, **kw)


def face_to(a, b):
    """The yaw that turns someone at a to face b (people face -Y at yaw 0)."""
    return math.atan2(b[0] - a[0], -(b[1] - a[1]))


def face_cam(at, cam_eye):
    return face_to(at, cam_eye[:2])
