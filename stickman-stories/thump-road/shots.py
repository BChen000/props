"""The plates of The Thump-Thump Road: every background is a still rendered in Blender (blend_sets.py) from one camera,
a little wider than the frame (OVERSCAN), so the compositor (hybrid.py) can push in and pan on it while the 2D people
are drawn from the same camera. Pure Python: imported by Blender and by the compositor.

PLATES[key] = dict(set=..., state=..., cam=dict(eye, target, fov, roll), dof=(focus m, f-stop) or None,
                   hide=[object name prefixes left out], layers={name: [object name prefixes rendered alone]})
World: metres, Z up. His road runs along +Y at x 0 (top of the slabs at z 0), the canyon wall rises on -X, the drop is
on +X; the rival's smooth road is on the far wall at x ~ RIVAL_X.
"""
import math

# --------------------------------------------------------------------------- settings
OUT_W, OUT_H = 1080, 1920
OVERSCAN = 1.12                 # plates are 12 % wider and taller than the frame: room for a push-in and a pan
SLAB = 4.572                    # fifteen feet
GAP = 0.04                      # finger-wide, a little wider than life so it reads on a phone
ROAD_W = 7.0
RIVAL_X = 150.0                 # the far wall's road (the rival's), across the canyon
TOWN = (0.0, -400.0)            # the town, out on the desert plain


def cam(eye, target, fov=40.0, roll=0.0):
    return dict(eye=tuple(map(float, eye)), target=tuple(map(float, target)), fov=float(fov), roll=float(roll))


def around(target, dist, yaw, pitch, fov=40.0, roll=0.0):
    """A camera dist metres from target: yaw 0 looks along +Y from behind (-Y), + swings to the right (+X)."""
    tx, ty, tz = target
    ex = tx + dist * math.cos(pitch) * math.sin(yaw)
    ey = ty - dist * math.cos(pitch) * math.cos(yaw)
    ez = tz + dist * math.sin(pitch)
    return cam((ex, ey, ez), target, fov, roll)


def gap_y(k):
    """The y of the k-th gap on his road."""
    return k * SLAB


G = gap_y(6)                    # the gap the close-ups look at (y ~ 27.4)
GAP_STATE = dict(may=0.007, july=0.0012, shut=0.0)   # that gap in May (a coin fits), July (a sheet of paper), the heat
GAP_CX = 0.15                   # where along the gap the coin and the paper are
ENG = (1.2, G - 0.9)            # where the engineer works by that gap
BOSS = (-1.0, G - 1.4)
TWO = ((-0.35, G - 1.3), (0.55, G - 1.1))   # the boss and the engineer in a two-shot (0.9 m apart for the tall frame)

GAP_CAM = cam((0.16, G + 0.42, 0.33), (0.13, G - 0.03, 0.0), 40)    # low over the gap, looking into the sun: a dark slit
BURST_Y = 66.0                  # where the rival's road bursts up
CAR_THUMP = (1.75, G + 4.0, 0.0)                 # the cars' layers: where each is near its largest yet whole in the plate
CAR_SMOOTH = (RIVAL_X - 1.75, 37.0, 0.0)
CAR_FLY = (RIVAL_X - 1.75, BURST_Y + 0.5, 2.9, 15.0)     # the flying car's layer: on the crest, nose 15 deg up
BURST_CAM = cam((RIVAL_X + 4.5, BURST_Y - 38.0, 6.5), (RIVAL_X - 1.5, BURST_Y + 2.0, 0.5), 40)

PLATES = {
    # ---- his road, along the canyon
    'road_low': dict(set='road', cam=cam((0.9, G - 7.0, 0.55), (0.2, G + 30.0, 0.9), 42)),
    'road_saw': dict(set='road', cam=around((2.0, G - 0.9, 0.6), 3.6, -0.5, 0.12, 40), dof=(3.6, 4.0)),
    'boss_gap': dict(set='road', cam=cam((0.4, G - 2.6, 0.55), (-0.2, G + 0.6, 0.7), 40), dof=(2.9, 3.0)),
    'gap_close': dict(set='road', cam=GAP_CAM, dof=(0.56, 2.8),
                      layers={'slab_far': ['slab_05', 'line_5_', 'joint_06'], 'slab_near': ['slab_06', 'line_6_']},
                      hide=['slab_05', 'line_5_', 'joint_06']),
    'gap_may': dict(set='road', state='may', cam=GAP_CAM, dof=(0.56, 2.8)),
    'gap_july': dict(set='road', state='july', cam=GAP_CAM, dof=(0.56, 2.8)),
    'gap_shut': dict(set='road', state='shut', cam=GAP_CAM, dof=(0.56, 2.8)),
    'road_two': dict(set='road', cam=around((0.1, G - 1.2, 1.05), 4.2, 0.3, 0.05, 40), dof=(4.2, 4.0)),
    'boss_close': dict(set='road', cam=around((BOSS[0], BOSS[1], 1.25), 2.6, -0.35, 0.02, 38), dof=(2.6, 2.4)),
    'eng_close': dict(set='road', cam=around((ENG[0], ENG[1], 1.2), 2.5, 0.5, 0.03, 38), dof=(2.5, 2.4)),
    'road_walk': dict(set='road', cam=around((0.0, G - 4.0, 1.0), 9.0, 0.2, 0.08, 42)),
    'road_bench': dict(set='road', cam=around((-4.4, G + 12.0, 0.9), 5.0, 1.25, 0.06, 40), dof=(5.0, 4.0)),
    'road_side': dict(set='road', cam=cam((-2.6, G + 17.5, 1.25), (1.0, G + 6.0, 0.9), 40), dof=(11.0, 7.0),
                      layers={'car_thump': ['car_thump']}, catch={'car_thump': ['slab_', 'line_']}, hide=['car_']),
    'shack': dict(set='road', cam=cam((-2.1, G + 19.9, 1.55), (-4.0, G + 20.55, 1.62), 34), dof=(2.0, 2.8)),
    'eng_mid': dict(set='road', cam=around((ENG[0], ENG[1], 1.0), 5.0, 0.35, 0.05, 40), dof=(5.0, 3.5)),
    # ---- the canyon itself
    'canyon_air': dict(set='canyon', cam=cam((75.0, -230.0, 125.0), (75.0, 320.0, -55.0), 58)),
    'canyon_down': dict(set='road', cam=cam((7.5, G + 4.0, 3.0), (78.4, G + 45.0, -54.4), 70)),
    # ---- the rival's road on the far wall
    'rival_pour': dict(set='rival', state='pour', cam=cam((RIVAL_X - 6.5, 31.0, 2.4), (RIVAL_X + 0.2, 18.5, 1.1), 42),
                       dof=(11.0, 5.6)),
    'rival_ribbon': dict(set='rival', state='ribbon', cam=around((RIVAL_X, 60.0, 1.3), 6.0, 0.0, 0.05, 40),
                         dof=(6.0, 4.0)),
    'rival_side': dict(set='rival', cam=cam((RIVAL_X + 3.0, 50.0, 1.3), (RIVAL_X - 2.0, 36.0, 0.9), 40), dof=(13.5, 7.0),
                       layers={'car_smooth': ['car_smooth']}, catch={'car_smooth': ['rival_road_', 'rival_line_']},
                       hide=['car_']),
    'rival_sun': dict(set='rival', state='sun', cam=cam((RIVAL_X - 0.8, -4.0, 0.7), (RIVAL_X - 0.2, 60.0, 0.6), 40)),
    'rival_crack': dict(set='rival', state='sun', cam=cam((RIVAL_X - 1.0, 28.0, 1.1), (RIVAL_X + 0.2, 31.0, -0.05), 40),
                        dof=(3.2, 2.8)),
    'rival_wide': dict(set='rival', state='sun', cam=BURST_CAM),
    'rival_burst': dict(set='rival', state='burst', cam=BURST_CAM),
    'ramp_car': dict(set='rival', state='burst', cam=cam((RIVAL_X - 8.5, BURST_Y - 17.0, 5.2),
                                                       (RIVAL_X - 1.5, BURST_Y + 2.5, 2.6), 44),
                     layers={'car_fly': ['car_fly']}, hide=['car_']),
    # ---- town and office
    'town_banner': dict(set='town', cam=cam((TOWN[0] + 1.0, TOWN[1] - 14.0, 1.6), (TOWN[0], TOWN[1] + 10.0, 4.0), 44)),
    'town_news': dict(set='town', cam=around((TOWN[0] + 3.0, TOWN[1] + 2.0, 1.2), 3.4, 0.6, 0.04, 40),
                      dof=(3.4, 3.0)),
    'fork': dict(set='town', state='fork', cam=cam((TOWN[0] - 2.0, TOWN[1] + 40.0, 1.7), (TOWN[0] + 1.0, TOWN[1] + 60.0, 2.2), 42)),
    'office': dict(set='office', cam=cam((0.0, -2.3, 1.55), (0.0, 0.2, 0.95), 42), dof=(2.3, 2.8),
                   layers={'desk': ['desk_', 'blotter', 'button', 'lamp_', 'paperpile_']}),
}


def plate_size():
    return int(round(OUT_W * OVERSCAN / 2) * 2), int(round(OUT_H * OVERSCAN / 2) * 2)


def plate_fov(fov):
    """The vertical field of view a plate is rendered with, so that its middle 1/OVERSCAN is the frame at fov."""
    return math.degrees(2 * math.atan(math.tan(math.radians(fov) / 2) * OVERSCAN))
