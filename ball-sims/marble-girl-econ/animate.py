"""animate: Marble Girl explains inflation, built and rendered in Blender 4.0 EEVEE (CPU, through xvfb).
She sits at her lofi desk (../marble-girl/lofi_room.py) facing the camera; a jar of marbles (the town's money), six
lollipops (the town's stuff) and a glass price tube sit in front of her. Poses are blended per frame from BEATS,
her mouth follows the voice's phonemes, and the marbles come from sim.py.

  xvfb-run -a blender -b -P animate.py -- --stills 3.0,15.4,24.8      # check frames (build/stills/)
  xvfb-run -a blender -b -P animate.py -- --render                    # every needed frame (build/frames/)
Frames that already exist are skipped, so a stopped render resumes.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
GIRL = os.path.join(HERE, '..', 'marble-girl')
sys.path.insert(0, HERE)
sys.path.insert(0, GIRL)
import lofi_room as LR  # noqa: E402
import poses as PZ  # noqa: E402
from layout import (DESK, DESK_Z, FPS, JAR, LAMP, MARBLE_R, NOTEBOOK, POPS, ROOT_Z, T_OFF, TUBE)  # noqa: E402
from settings import EYES, MOUTHS, VISEME  # noqa: E402

RES = (int(os.environ.get('RES_X', 864)), int(os.environ.get('RES_Y', 1536)))   # upscaled to 1080x1920 by assemble.py
if os.environ.get('RES'):                                                    # or RES=540x960
    RES = tuple(int(v) for v in os.environ['RES'].lower().split('x'))
SAMPLES = int(os.environ.get('SAMPLES', 6))
ROOT_Y = 0.06
OUT_FRAMES = os.path.join(HERE, 'build', 'frames')
MARBLE_COLS = LR.MARBLE_COLS

# --------------------------------------------------------------------------- timing
TL = json.load(open(os.path.join(HERE, 'build', 'voice', 'timeline.json')))
LT = [(l['start'] + T_OFF, l['end'] + T_OFF) for l in TL['lines']]
END = TL['duration'] + T_OFF + 0.55
NF = int(math.ceil(END * FPS))


def L(i, k=0):
    return LT[i][k]


# --------------------------------------------------------------------------- poses (world space, she is seated)
def side(v, sd):
    return Vector(v) if sd == 'L' else Vector((-v[0], v[1], v[2]))


DZ = ROOT_Z
REST = dict(R=((-0.125, -0.215, 0.735), (0.18, -1.0, -0.12), (0.0, 0.1, -1.0), 'relaxed', (-0.42, 0.32, 0.80)),
            L=((0.105, -0.205, 0.735), (-0.18, -1.0, -0.12), (0.0, 0.1, -1.0), 'relaxed', (0.42, 0.32, 0.80)),
            spine=(2, 0, 0), head=(0, 0, 0))
POSES = {
    'read': dict(REST, spine=(9, 0, 0), head=(24, 0, -4)),
    'rest': REST,
    'present': dict(R=((-0.20, -0.25, 0.80), (-0.45, -0.85, 0.10), (-0.2, -0.3, 1.0), 'open', (-0.45, 0.25, 0.80)),
                    L=((0.20, -0.25, 0.80), (0.45, -0.85, 0.10), (0.2, -0.3, 1.0), 'open', (0.45, 0.25, 0.80)),
                    spine=(4, 0, 0), head=(-3, 0, 3)),
    'touch_jar': dict(REST, R=((-0.150, -0.272, 0.785), (-0.25, -0.45, 0.85), (-1.0, 0.0, 0.1), 'cup', (-0.45, 0.20, 0.82)),
                      spine=(6, 8, 2), head=(10, -16, 4)),
    'jar_wow': dict(REST, R=((-0.145, -0.25, 0.80), (-0.35, -0.55, 0.75), (-1.0, 0.0, 0.2), 'open', (-0.45, 0.22, 0.82)),
                    spine=(4, 6, 1), head=(4, -12, 6)),
    'lollipops': dict(REST, L=((0.085, -0.27, 0.80), (0.55, -0.75, 0.25), (0.3, -0.35, 0.9), 'open', (0.45, 0.25, 0.80)),
                      spine=(5, -8, -2), head=(8, 14, -4)),
    'point_tube': dict(REST, L=((0.150, -0.215, 0.865), (0.80, -0.55, -0.05), (0.0, 0.0, -1.0), 'point', (0.48, 0.20, 0.85)),
                       spine=(4, -10, -2), head=(8, 18, -3)),
    'idea': dict(REST, R=((-0.115, -0.135, 1.075), (0.05, -0.15, 1.0), (0.0, -1.0, 0.0), 'point', (-0.40, 0.10, 0.80)),
                 spine=(1, 0, 0), head=(-4, -5, 7)),
    'snap': dict(REST, R=((-0.17, -0.12, 1.15), (-0.15, -0.20, 1.0), (0.3, -1.0, 0.0), 'snap', (-0.42, 0.10, 0.85)),
                 spine=(0, 4, 0), head=(-2, -8, 5)),
    'cheeks': dict(R=((-0.084, -0.118, 1.000), (0.06, -0.16, 1.0), (1.0, -0.30, 0.0), 'open', (-0.32, 0.18, 0.82)),
                   L=((0.084, -0.118, 1.000), (-0.06, -0.16, 1.0), (-1.0, -0.30, 0.0), 'open', (0.32, 0.18, 0.82)),
                   spine=(-2, 0, 0), head=(-6, 0, 0)),
    'lesson': dict(REST, R=((-0.115, -0.15, 1.06), (0.0, -0.12, 1.0), (0.0, -1.0, 0.0), 'point', (-0.40, 0.10, 0.80)),
                   spine=(2, 4, 0), head=(-3, -4, 6)),
    'marble': dict(REST, R=((-0.07, -0.27, 0.93), (0.30, -0.35, 0.85), (0.3, 0.6, 0.6), 'pinch', (-0.42, 0.10, 0.76)),
                   spine=(6, 6, 0), head=(16, -8, 8)),
    'wave': dict(REST, R=((-0.165, -0.19, 1.04), (-0.10, -0.05, 1.0), (0.0, -1.0, 0.0), 'open', (-0.46, 0.18, 0.82)),
                 spine=(1, 6, 2), head=(-4, -6, 9)),
}
# (video time the move starts, pose, seconds to get there)
BEATS = [(0.0, 'read', 0.1), (0.45, 'rest', 0.55),
         (L(1, 0) + 0.15, 'present', 0.40),
         (L(2, 0) - 0.10, 'touch_jar', 0.45), (L(3, 0) - 0.10, 'lollipops', 0.45), (L(4, 0) + 0.10, 'point_tube', 0.40),
         (L(5, 0) - 0.05, 'idea', 0.40), (L(5, 1) - 0.25, 'snap', 0.30),
         (L(6, 0) + 0.05, 'jar_wow', 0.40), (L(7, 0) + 0.05, 'lollipops', 0.40), (L(8, 0) + 0.20, 'rest', 0.50),
         (L(9, 0) - 0.12, 'cheeks', 0.25), (L(10, 0) - 0.10, 'lesson', 0.40), (L(11, 0) - 0.15, 'marble', 0.45),
         (L(12, 0) - 0.10, 'rest', 0.35), (L(12, 0) + 1.15, 'wave', 0.40)]
# painted eye state per stretch of time
EYE_TRACK = [(0.0, 'closed'), (L(1, 0), 'happy'), (L(2, 0), 'closed'), (L(5, 0), 'closed'), (L(6, 0), 'happy'),
             (L(7, 0), 'closed'), (L(9, 0) - 0.12, 'wide'), (L(10, 0), 'closed'), (L(11, 0) + 0.5, 'sleepy'),
             (L(12, 0), 'happy')]
REST_MOUTH = [(0.0, 'smile'), (L(5, 0), 'smirk'), (L(5, 1), 'smile'), (L(9, 1), 'gasp'), (L(10, 0), 'smile'),
              (L(11, 1), 'frown'), (L(12, 0), 'grin')]
# camera shots: (start time, camera name)
SHOTS = [(0.0, 'face_med'), (L(2, 0) - 0.40, 'wide'), (L(5, 0) - 0.20, 'face_cu'), (14.85, 'jar_cu'),
         (16.30, 'wide'), (L(8, 0) - 0.10, 'price_cu'), (L(9, 0) - 0.05, 'face_cu'), (L(10, 0) - 0.30, 'face_med')]
CAMS = {   # location, target, lens (36 mm tall sensor), push-in over the shot (fraction of the distance)
    'face_med': ((0.0, -1.02, 1.12), (0.0, 0.0, 1.05), 45, 0.04),
    'wide': ((0.0, -1.12, 1.30), (0.0, -0.12, 0.93), 32, 0.03),
    'face_cu': ((0.0, -0.80, 1.19), (0.0, 0.0, 1.17), 55, 0.05),
    'jar_cu': ((-0.165, -0.72, 0.80), (-0.205, -0.30, 0.775), 55, 0.04),
    'price_cu': ((0.330, -0.74, 0.86), (0.225, -0.30, 0.805), 50, 0.04),
}
FULL_RATE = [(14.85, 16.35), (23.45, 24.45)]     # rendered every frame (marbles falling); the rest on twos
# the thumbnail (no text): she lifts the full jar (after the pour) in both hands and grins; its own camera
THUMB = dict(t=17.4, cam=((-0.07, -0.95, 1.035), (-0.03, -0.12, 1.04), 40), eyes='happy', mouth='grin', samples=24,
             jar=(-0.045, -0.300, 0.080),          # jar centre x, y and how far she lifts it
             pose=dict(R=((-0.1080, -0.262, 0.840), (0.02, -0.98, 0.18), (1.0, 0.0, 0.0), 'hold', (-0.40, 0.10, 0.75)),
                       L=((0.0180, -0.262, 0.840), (-0.02, -0.98, 0.18), (-1.0, 0.0, 0.0), 'hold', (0.40, 0.10, 0.75)),
                       spine=(4, 0, 0), head=(6, 0, 7)))


def smoother(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def pose_at(t):
    """(pose A, pose B, blend) at time t."""
    prev, cur, start, dur = None, BEATS[0][1], 0.0, 0.1
    for tb, name, d in BEATS:
        if tb <= t:
            prev, cur, start, dur = cur, name, tb, d
    s = smoother((t - start) / dur) if prev else 1.0
    return POSES[prev or cur], POSES[cur], s


def track(tr, t):
    v = tr[0][1]
    for tb, name in tr:
        if tb <= t:
            v = name
    return v


def lerp(a, b, s):
    return Vector(a) * (1 - s) + Vector(b) * s


def apply_pose(rig, t):
    A, B, s = pose_at(t)
    for sd in 'LR':
        a, b = A[sd], B[sd]
        wrist = lerp(a[0], b[0], s)
        fing = lerp(Vector(a[1]).normalized(), Vector(b[1]).normalized(), s)
        palm = lerp(Vector(a[2]).normalized(), Vector(b[2]).normalized(), s)
        if B is POSES['wave'] and sd == 'R':
            w = math.sin((t - 33.6) * 2 * math.pi * 2.0) * 0.45 * s
            fing = fing + Vector((w, 0, 0))
        wrist = wrist + Vector((0, ROOT_Y, 0)) * 0 + Vector((0, 0, 0))
        PZ.arm(rig, sd, tuple(wrist), tuple(fing), tuple(palm))
        PZ.elbow(rig, sd, tuple(lerp(a[4], b[4], s)))
        PZ.hand(rig, sd, b[3], mix=s, base=a[3])
    sp = [a * (1 - s) + b * s for a, b in zip(A['spine'], B['spine'])]
    hd = [a * (1 - s) + b * s for a, b in zip(A['head'], B['head'])]
    # breathing, and a little bob while she talks
    talk = 0.0
    for (t0, t1) in LT:
        if t0 - 0.05 <= t <= t1 + 0.1:
            talk = 1.0
    sp[0] += 0.8 * math.sin(t * 2 * math.pi / 3.6)
    hd[0] += talk * (1.6 * math.sin(t * 2 * math.pi * 1.7) + 0.8 * math.sin(t * 2 * math.pi * 2.9 + 1.0))
    hd[1] += talk * 1.2 * math.sin(t * 2 * math.pi * 0.9 + 0.4)
    hd[2] += 1.0 * math.sin(t * 2 * math.pi * 0.35)
    PZ.spine(rig, lean=sp[0], twist=sp[1], side=sp[2])
    PZ.head(rig, nod=hd[0], turn=hd[1], tilt=hd[2])


# --------------------------------------------------------------------------- lip sync
def mouth_track():
    """[(time, mouth state)] from the phonemes, held at least 2 frames, closed to the rest shape between lines."""
    keys = []
    for line in TL['lines']:
        prev = None
        for c, t0, t1 in line['phonemes']:
            v = VISEME.get(c)
            if v is None:
                continue
            t0 += T_OFF - 0.03
            if prev and v == prev[1]:
                continue
            if prev and t0 - prev[0] < 2.0 / FPS:
                continue
            keys.append((t0, v))
            prev = (t0, v)
        keys.append((line['end'] + T_OFF - 0.02, None))     # back to the rest mouth
    return keys


MOUTH_KEYS = mouth_track()


def mouth_at(t):
    v = None
    for tk, m in MOUTH_KEYS:
        if tk <= t:
            v = m
    return v or track(REST_MOUTH, t)


# --------------------------------------------------------------------------- set
def mat_glass(name, alpha=0.05, edge=0.75, glow=0.10):
    """Clear glass that still reads at a distance: see-through in the middle, glossy and faintly lit at the edges
    (Transparent mixed with Glossy by facing angle; a plain alpha fade makes the highlights vanish too)."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.blend_method = 'BLEND'
    m.shadow_method = 'NONE'
    m.show_transparent_back = False
    N, K = m.node_tree.nodes, m.node_tree.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial')
    tr = N.new('ShaderNodeBsdfTransparent')
    gl = N.new('ShaderNodeBsdfGlossy')
    gl.inputs['Color'].default_value = (0.95, 0.97, 1.0, 1.0)
    gl.inputs['Roughness'].default_value = 0.06
    lw = N.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.30
    fac = N.new('ShaderNodeMath')
    fac.operation = 'MULTIPLY_ADD'
    fac.use_clamp = True
    fac.inputs[1].default_value = edge
    fac.inputs[2].default_value = alpha
    K.new(lw.outputs['Facing'], fac.inputs[0])
    mix = N.new('ShaderNodeMixShader')
    K.new(fac.outputs[0], mix.inputs[0])
    K.new(tr.outputs[0], mix.inputs[1])
    K.new(gl.outputs[0], mix.inputs[2])
    em = N.new('ShaderNodeEmission')                      # a faint cool rim so the glass outline reads on dark wood
    em.inputs['Color'].default_value = (0.80, 0.86, 1.0, 1.0)
    sq = N.new('ShaderNodeMath')
    sq.operation = 'MULTIPLY'
    sq.inputs[1].default_value = glow
    K.new(lw.outputs['Facing'], sq.inputs[0])
    K.new(sq.outputs[0], em.inputs['Strength'])
    add = N.new('ShaderNodeAddShader')
    K.new(mix.outputs[0], add.inputs[0])
    K.new(em.outputs[0], add.inputs[1])
    K.new(add.outputs[0], out.inputs['Surface'])
    return m


def build_props():
    import bmesh
    g = LR.mat
    # the town jar: open glass, thick base
    jc = Vector((JAR['x'], JAR['y'], DESK_Z))
    jar = LR.prim('cylinder', radius=JAR['r_out'], depth=JAR['h'], vertices=64, end_fill_type='NGON')
    LR.add('money_jar', jar, mat_glass('money_glass', 0.05), jc + Vector((0, 0, JAR['h'] / 2)))
    sol = jar.modifiers.new('sol', 'SOLIDIFY')
    sol.thickness = JAR['r_out'] - JAR['r_in']
    bm = bmesh.new()
    bm.from_mesh(jar.data)
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.delete(bm, geom=top, context='FACES')
    bm.to_mesh(jar.data)
    bm.free()
    LR.bevel(jar, 0.003, 2)
    rim = LR.prim('torus', major_radius=(JAR['r_in'] + JAR['r_out']) / 2, minor_radius=(JAR['r_out'] - JAR['r_in']) / 2 + 0.001,
                  major_segments=64, minor_segments=10)
    LR.add('money_jar_rim', rim, mat_glass('money_glass_rim', 0.22), jc + Vector((0, 0, JAR['h'])))
    # lollipop stand: a wooden block with six swirly lollipops
    pc = Vector((POPS['x'], POPS['y'], DESK_Z))
    LR.box('pop_stand', (0.16, 0.055, 0.035), pc + Vector((0, 0, 0.0175)), LR.wood_mat('stand_wood', (180, 120, 70), (140, 88, 50), (1, 30, 1)), bev=0.006)
    cols = [((238, 92, 120), (255, 240, 244)), ((250, 186, 64), (255, 246, 220)), ((96, 196, 130), (236, 255, 240)),
            ((90, 150, 236), (232, 242, 255)), ((170, 110, 220), (246, 236, 255)), ((240, 120, 80), (255, 236, 226))]
    for i in range(6):
        x = (i % 3 - 1) * 0.052
        y = (0.012 if i < 3 else -0.012)
        h = 0.105 + (0.022 if i < 3 else 0.0)
        stick = LR.prim('cylinder', radius=0.0028, depth=h, vertices=12)
        LR.add(f'pop_stick{i}', stick, g('pop_stick', (248, 246, 240), rough=0.5), pc + Vector((x, y, 0.03 + h / 2)))
        disc = LR.prim('cylinder', radius=0.026, depth=0.011, vertices=48)
        LR.add(f'pop{i}', disc, swirl_mat(f'pop{i}', *cols[i]), pc + Vector((x, y - 0.002, 0.03 + h + 0.018)),
               (math.radians(90), 0, math.radians((i % 3 - 1) * 8)))
        LR.bevel(disc, 0.0045, 4)
    # the price tube: a glass test tube on a little wooden base
    tc = Vector((TUBE['x'], TUBE['y'], DESK_Z))
    base = LR.prim('cylinder', radius=0.032, depth=TUBE['base'], vertices=48)
    LR.add('tube_base', base, LR.wood_mat('stand_wood', (180, 120, 70), (140, 88, 50)), tc + Vector((0, 0, TUBE['base'] / 2)))
    LR.bevel(base, 0.003, 2)
    tube = LR.prim('cylinder', radius=TUBE['r_out'], depth=TUBE['h'], vertices=48, end_fill_type='NGON')
    LR.add('price_tube', tube, mat_glass('tube_glass', 0.07), tc + Vector((0, 0, TUBE['base'] + TUBE['h'] / 2)))
    sol = tube.modifiers.new('sol', 'SOLIDIFY')
    sol.thickness = TUBE['r_out'] - TUBE['r_in']
    bm = bmesh.new()
    bm.from_mesh(tube.data)
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.delete(bm, geom=top, context='FACES')
    bm.to_mesh(tube.data)
    bm.free()


def swirl_mat(name, c1, c2):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs[0])
    # spiral: angle + radius * k, banded
    at = nt.nodes.new('ShaderNodeMath')
    at.operation = 'ARCTAN2'
    nt.links.new(sep.outputs[0], at.inputs[0])
    nt.links.new(sep.outputs[1], at.inputs[1])
    ln = nt.nodes.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    cmb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep.outputs[0], cmb.inputs[0])
    nt.links.new(sep.outputs[1], cmb.inputs[1])
    nt.links.new(cmb.outputs[0], ln.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 300.0
    nt.links.new(ln.outputs['Value'], mul.inputs[0])
    add = nt.nodes.new('ShaderNodeMath')
    add.operation = 'ADD'
    nt.links.new(at.outputs[0], add.inputs[0])
    nt.links.new(mul.outputs[0], add.inputs[1])
    sn = nt.nodes.new('ShaderNodeMath')
    sn.operation = 'SINE'
    nt.links.new(add.outputs[0], sn.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[0].color = LR.lin(c1)
    ramp.color_ramp.elements[1].color = LR.lin(c2)
    nt.links.new(sn.outputs[0], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.12
    b.inputs['Coat Weight'].default_value = 0.8
    b.inputs['Subsurface Weight'].default_value = 0.2
    return m


MARBLES = []
HELD = None


def build_marbles(sim):
    global HELD
    tmp = LR.prim('uv_sphere', radius=MARBLE_R, segments=18, ring_count=10)
    for pl in tmp.data.polygons:
        pl.use_smooth = True
    me = tmp.data
    bpy.data.objects.remove(tmp)
    mats = [LR.mat(f'emarble{i}', c, rough=0.07, coat=0.9, spec=0.6) for i, c in enumerate(MARBLE_COLS)]
    me.materials.append(mats[0])
    for i in range(sim['pos'].shape[1]):
        ob = bpy.data.objects.new(f'm{i:02d}', me)
        bpy.context.scene.collection.objects.link(ob)
        ob.material_slots[0].link = 'OBJECT'
        ob.material_slots[0].material = mats[int(sim['color'][i])]
        ob.rotation_mode = 'QUATERNION'
        MARBLES.append(ob)
    HELD = bpy.data.objects.new('held_marble', me)
    bpy.context.scene.collection.objects.link(HELD)
    HELD.material_slots[0].link = 'OBJECT'
    HELD.material_slots[0].material = mats[4]


def set_marbles(sim, f, rig, t):
    f = min(f, sim['pos'].shape[0] - 1)
    for i, ob in enumerate(MARBLES):
        alive = sim['born'][i] <= f
        ob.hide_render = not alive
        ob.hide_viewport = not alive
        if alive:
            ob.location = Vector(sim['pos'][f, i].tolist())
            ob.rotation_quaternion = sim['quat'][f, i].tolist()
    show = L(11, 0) - 0.15 <= t < L(12, 0) - 0.10
    HELD.hide_render = not show
    if show:
        M = rig.matrix_world
        pb = rig.pose.bones
        a = M @ pb['index_03.R'].tail
        b = M @ pb['thumb_03.R'].tail
        HELD.location = (a + b) / 2 + (a - b).normalized().cross(Vector((0, 0, 1))) * 0.0


# --------------------------------------------------------------------------- scene
def setup():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(GIRL, 'build', 'marble_girl.blend'))
    sc = bpy.context.scene
    rig = bpy.data.objects['MarbleGirl_rig']
    pb = rig.pose.bones
    pb['root'].location = (0, ROOT_Y, ROOT_Z)
    for sd in 'LR':
        pb['thigh.' + sd].rotation_mode = 'XYZ'
        pb['thigh.' + sd].rotation_euler = (math.radians(88), 0, 0)
        pb['shin.' + sd].rotation_mode = 'XYZ'
        pb['shin.' + sd].rotation_euler = (math.radians(-92), 0, 0)
    LR.build(desk_y=DESK['y'], desk_depth=DESK['depth'], jar=False, notebook=NOTEBOOK, lamp=LAMP,
             mug=(-0.50, -0.16), speaker=(-0.74, -0.10))
    build_props()
    LR.lights(sc, ROOT_Z)
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name in ('fill', 'rim'):
            o.data.use_shadow = False
    LR.render_settings(sc, samples=SAMPLES, res=RES)
    e = sc.eevee
    e.use_ssr = False
    e.shadow_cube_size = '1024'
    e.sss_samples = 5
    cams = {}
    for nm, (loc, tgt, lens, push) in CAMS.items():
        c = bpy.data.objects.new('cam_' + nm, bpy.data.cameras.new('cam_' + nm))
        sc.collection.objects.link(c)
        c.data.lens = lens
        c.data.sensor_fit = 'VERTICAL'
        c.data.sensor_height = 36.0
        c.data.dof.use_dof = nm.endswith('cu')
        c.data.dof.aperture_fstop = 2.8
        cams[nm] = c
    sim = dict(np.load(os.path.join(HERE, 'build', 'sim.npz')))
    build_marbles(sim)
    return sc, rig, cams, sim


def shot_at(t):
    cur, start = SHOTS[0][1], 0.0
    for i, (ts, nm) in enumerate(SHOTS):
        if ts <= t:
            cur, start = nm, ts
    nxt = END
    for ts, nm in SHOTS:
        if ts > t:
            nxt = ts
            break
    return cur, (t - start) / max(nxt - start, 1e-3)


def place_camera(sc, cams, t):
    nm, u = shot_at(t)
    loc, tgt, lens, push = CAMS[nm]
    c = cams[nm]
    lv, tv = Vector(loc), Vector(tgt)
    k = push * smoother(u)
    c.location = lv + (tv - lv) * k
    c.rotation_euler = (tv - c.location).to_track_quat('-Z', 'Y').to_euler()
    c.data.dof.focus_distance = (tv - c.location).length if nm != 'face_cu' else (Vector((0, -0.06, 1.17)) - c.location).length
    sc.camera = c
    return nm


def pose_frame(sc, rig, cams, sim, f):
    t = f / FPS
    sc.frame_set(f)
    apply_pose(rig, t)
    PZ.face(rig, eye_L=track(EYE_TRACK, t), eye_R=track(EYE_TRACK, t), mouth=mouth_at(t))
    bpy.context.view_layer.update()
    set_marbles(sim, f, rig, t)
    return place_camera(sc, cams, t)


def render_thumb(sc, rig, cams, sim, out, res=(1080, 1920), samples=None):
    """The no-text thumbnail: the full jar, the lollipops and her big smile, from its own camera."""
    th = THUMB
    pose_frame(sc, rig, cams, sim, int(round(th['t'] * FPS)))
    PZ.face(rig, eye_L=th['eyes'], eye_R=th['eyes'], mouth=th['mouth'])
    if th.get('jar'):                                     # move the jar and the marbles in it together
        x, y, lift = th['jar']
        d = Vector((x - JAR['x'], y - JAR['y'], lift))
        base = dict(money_jar=Vector((JAR['x'], JAR['y'], DESK_Z + JAR['h'] / 2)),
                    money_jar_rim=Vector((JAR['x'], JAR['y'], DESK_Z + JAR['h'])))
        for nm, b in base.items():                        # absolute, so a second call doesn't move it again
            bpy.data.objects[nm].location = b + d
        for i, ob in enumerate(MARBLES):
            if sim['group'][i] == 'jar':
                ob.location += d
    if th.get('pose'):
        P = th['pose']
        for sd in 'LR':
            w, fi, pa, hp, pole = P[sd]
            PZ.arm(rig, sd, w, fi, pa)
            PZ.elbow(rig, sd, pole)
            PZ.hand(rig, sd, hp)
        PZ.spine(rig, lean=P['spine'][0], twist=P['spine'][1], side=P['spine'][2])
        PZ.head(rig, nod=P['head'][0], turn=P['head'][1], tilt=P['head'][2])
    loc, tgt, lens = th['cam']
    c = bpy.data.objects.get('cam_thumb') or bpy.data.objects.new('cam_thumb', bpy.data.cameras.new('cam_thumb'))
    if c.name not in sc.collection.objects:
        sc.collection.objects.link(c)
    c.data.lens = lens
    c.data.sensor_fit = 'VERTICAL'
    c.data.sensor_height = 36.0
    c.location = Vector(loc)
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.eevee.taa_render_samples = samples or th['samples']
    bpy.context.view_layer.update()
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)


def frames_to_render():
    out = []
    for f in range(NF):
        t = f / FPS
        full = any(a <= t <= b for a, b in FULL_RATE)
        cut = any(abs(t - ts) < 0.5 / FPS for ts, _ in SHOTS)
        if full or f % 2 == 0 or cut:
            out.append(f)
    return out


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    sc, rig, cams, sim = setup()
    if '--stills' in argv:
        ts = [float(x) for x in argv[argv.index('--stills') + 1].split(',')]
        os.makedirs(os.path.join(HERE, 'build', 'stills'), exist_ok=True)
        for t in ts:
            f = int(round(t * FPS))
            nm = pose_frame(sc, rig, cams, sim, f)
            sc.render.filepath = os.path.join(HERE, 'build', 'stills', f'still_{t:05.2f}.png')
            bpy.ops.render.render(write_still=True)
            print('still', t, nm, flush=True)
    if '--thumb' in argv:
        render_thumb(sc, rig, cams, sim, os.path.join(HERE, 'build', 'thumb.png'))
        print('thumb', flush=True)
    if '--render' in argv:
        import time
        os.makedirs(OUT_FRAMES, exist_ok=True)
        todo = frames_to_render()
        json.dump(dict(frames=todo, nf=NF, fps=FPS), open(os.path.join(HERE, 'build', 'frames.json'), 'w'))
        t0 = time.time()
        n = 0
        for f in todo:
            path = os.path.join(OUT_FRAMES, f'f{f:04d}.png')
            if os.path.exists(path):
                continue
            pose_frame(sc, rig, cams, sim, f)
            sc.render.filepath = path[:-4] + '_tmp.png'
            bpy.ops.render.render(write_still=True)
            os.replace(path[:-4] + '_tmp.png', path)
            n += 1
            print(f'frame {f} ({n}) {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    main()
