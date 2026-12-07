"""Renders the plate (every key intact, full frame) and, for each frame, only the box around the keys that move.
comp.py pastes the boxes in frame order, so a finished key keeps its cracked look.
Run:  python3 render.py --plate            (full frame at t=0)
      python3 render.py --part 0/2         (every 2nd frame from 0; finished crops are skipped)
      python3 render.py --still 300 out.png  (one full frame, for checking)"""
import os, sys, json, math, argparse
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
import settings as C
import scene as S
import choreo

ap = argparse.ArgumentParser()
ap.add_argument('--plate', action='store_true')
ap.add_argument('--part', default=None)
ap.add_argument('--still', nargs=2, default=None)
ap.add_argument('--frames', default=None)
ap.add_argument('--threads', type=int, default=1)
a = ap.parse_args()

kos, cam = S.build()
sc = bpy.context.scene
sc.render.threads_mode = 'FIXED'
sc.render.threads = a.threads
bpy.context.view_layer.update()
starts = {}
for k, t0, off, st in choreo.presses():
    ko = kos[k]
    ko.k.press = dict(c=np.asarray(off, float), k=st)
    starts[k] = t0


def tau_of(i, t):
    if i not in starts:
        return None
    return t - starts[i]


def pose_all(t):
    active = []
    for i, ko in enumerate(kos):
        tau = tau_of(i, t)
        if tau is None or tau < 0:
            ko.pose(-1.0, 'rest')
        elif tau > C.T_ACTIVE:
            ko.pose(C.T_ACTIVE + 1, 'final')
        else:
            ko.pose(tau, round(tau, 5))
        if tau is not None and -1.5 / C.FPS <= tau <= C.T_ACTIVE + 2.5 / C.FPS:
            active.append(i)
    return active


def key_rect(i):
    ko = kos[i]
    k = ko.k
    mw = ko.goo.matrix_world
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (-0.002, C.KEY_H + 0.003):
                pts.append(Vector((sx * (k.w / 2 + 0.004), sy * (k.d / 2 + 0.004), z)))
    xs, ys = [], []
    for p in pts:
        v = world_to_camera_view(sc, cam, mw @ p)
        xs.append(v.x * C.WIDTH); ys.append((1 - v.y) * C.HEIGHT)
    return min(xs), min(ys), max(xs), max(ys)


def render_rect(rect, path):
    m = 26
    x0 = max(0, int(math.floor(rect[0])) - m); y0 = max(0, int(math.floor(rect[1])) - m)
    x1 = min(C.WIDTH, int(math.ceil(rect[2])) + m); y1 = min(C.HEIGHT, int(math.ceil(rect[3])) + m)
    r = sc.render
    r.use_border = True; r.use_crop_to_border = True
    r.border_min_x = x0 / C.WIDTH; r.border_max_x = x1 / C.WIDTH
    r.border_min_y = (C.HEIGHT - y1) / C.HEIGHT; r.border_max_y = (C.HEIGHT - y0) / C.HEIGHT
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    return [x0, y0, x1, y1]


os.makedirs(C.CROPS, exist_ok=True)
if a.plate:
    pose_all(0.0)
    sc.render.use_border = False
    sc.render.filepath = os.path.join(C.CROPS, 'plate.png')
    bpy.ops.render.render(write_still=True)
elif a.still:
    pose_all(int(a.still[0]) / C.FPS)
    sc.render.use_border = False
    sc.render.filepath = os.path.abspath(a.still[1])
    bpy.ops.render.render(write_still=True)
else:
    if a.frames:
        frames = [int(v) for v in a.frames.split(',')]
    else:
        i, n = (int(v) for v in a.part.split('/'))
        frames = list(range(i, C.N_FRAMES, n))
    for f in frames:
        js = os.path.join(C.CROPS, f'c_{f:04d}.json')
        if os.path.exists(js):
            continue
        act = pose_all(f / C.FPS)
        if not act:
            json.dump(None, open(js, 'w'))
            continue
        rects = [list(key_rect(i)) for i in act]
        merged = True
        while merged:
            merged = False
            for p in range(len(rects)):
                for q in range(p + 1, len(rects)):
                    A, B = rects[p], rects[q]
                    if A[0] - 60 < B[2] and B[0] - 60 < A[2] and A[1] - 60 < B[3] and B[1] - 60 < A[3]:
                        rects[p] = [min(A[0], B[0]), min(A[1], B[1]), max(A[2], B[2]), max(A[3], B[3])]
                        rects.pop(q); merged = True; break
                if merged:
                    break
        boxes = [render_rect(r, os.path.join(C.CROPS, f'c_{f:04d}_{j}.png')) for j, r in enumerate(rects)]
        json.dump(boxes, open(js, 'w'))
        box = boxes
        print('frame', f, 'keys', act, 'box', box, flush=True)
