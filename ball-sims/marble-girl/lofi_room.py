"""lofi_room: the marble girl's bedroom from GJ's lofi stream art, built in Blender (4.0+, EEVEE): an indigo wall, a
round window with a night sky and a moon, a shelf of books, a wooden desk, a teal desk lamp, a jar of marbles, an
open notebook, a blue mug and a speaker. Also her pencil, and the EEVEE look (soft shadows, AO, bloom, AgX).

  import lofi_room as LR
  objs = LR.build(desk_y=-0.27, desk_depth=0.46, jar=False)    # in a scene that already has the girl
  LR.lights(scene, root_z=-0.19)
  LR.render_settings(scene, samples=32)
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

DESK_Z = 0.70
WALL_Y = 0.46
PAL = dict(wall=(58, 44, 128), wall_dark=(40, 30, 92), wood=(122, 70, 40), wood_dark=(84, 46, 26),
           frame=(236, 232, 240), lamp=(38, 104, 98), lid=(150, 148, 156), mug=(54, 112, 170), speaker=(36, 34, 46),
           page=(246, 240, 226), cover=(62, 116, 150), pencil=(240, 190, 60), eraser=(232, 120, 140),
           poster=(30, 28, 66), shelf=(118, 74, 46), pot=(206, 120, 84), leaf=(64, 140, 88))
BOOKS = [(206, 92, 70), (232, 172, 76), (98, 160, 120), (120, 102, 190), (70, 120, 176), (226, 128, 150), (90, 70, 130)]
MARBLE_COLS = [(232, 76, 84), (246, 168, 64), (250, 222, 92), (96, 196, 120), (80, 170, 226), (128, 104, 214),
               (236, 120, 186), (120, 220, 210), (245, 245, 245)]


def lin(c):
    c = np.asarray(c, float) / 255.0
    v = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return (*v, 1.0)


def mat(name, color, rough=0.5, metal=0.0, coat=0.0, emit=None, emit_str=0.0, alpha=None, sheen=0.0, spec=0.5):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Sheen Weight'].default_value = sheen
    b.inputs['Specular IOR Level'].default_value = spec
    if emit is not None:
        b.inputs['Emission Color'].default_value = lin(emit)
        b.inputs['Emission Strength'].default_value = emit_str
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND'
        m.shadow_method = 'NONE'
        m.show_transparent_back = False
    return m


def wood_mat(name, base, dark, scale=(1.0, 40.0, 1.0)):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = 2.0
    wv.inputs['Distortion'].default_value = 6.0
    wv.inputs['Detail'].default_value = 3.0
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = lin(dark)
    ramp.color_ramp.elements[1].color = lin(base)
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.38
    b.inputs['Coat Weight'].default_value = 0.25
    b.inputs['Coat Roughness'].default_value = 0.2
    return m


def add(name, me_obj, material=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, coll=None):
    ob = me_obj
    ob.name = name
    ob.location = loc
    ob.rotation_euler = rot
    if material is not None:
        ob.data.materials.clear()
        ob.data.materials.append(material)
    if smooth and ob.type == 'MESH':
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def prim(kind, **kw):
    getattr(bpy.ops.mesh, 'primitive_' + kind + '_add')(**kw)
    return bpy.context.object


def bevel(ob, w=0.004, seg=3):
    m = ob.modifiers.new('Bevel', 'BEVEL')
    m.width, m.segments = w, seg
    m.limit_method = 'ANGLE'
    return ob


def box(name, size, loc, material, rot=(0, 0, 0), bev=0.004):
    ob = prim('cube', size=1.0)
    ob.scale = size
    add(name, ob, material, loc, rot, smooth=False)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bev:
        bevel(ob, bev)
    return ob


def build(collection_name='LofiRoom', seed=7, desk_y=None, desk_depth=0.86, jar=True, notebook=(-0.04, -0.17),
          lamp=(0.56, 0.14), mug=(-0.56, -0.12), speaker=(-0.80, 0.18)):
    """The room. desk_y/desk_depth move the desk (default: against the wall, as in the art); jar=False leaves out the
    lidded jar of marbles; the other arguments place things on the desk (x, y)."""
    rnd = random.Random(seed)
    coll = bpy.data.collections.get(collection_name) or bpy.data.collections.new(collection_name)
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    before = set(bpy.data.objects)

    wall = mat('room_wall', PAL['wall'], rough=0.9, spec=0.3)
    # wall and floor
    box('wall', (6.0, 0.05, 3.2), (0, WALL_Y + 0.025, 1.6), wall, bev=0)
    box('floor', (6.0, 4.0, 0.05), (0, -1.0, -0.025), mat('room_floor', (52, 40, 70), rough=0.8), bev=0)
    # round window: a white ring frame, cross bars, the night sky and the moon behind
    wc = Vector((-0.44, WALL_Y, 1.28))
    ring = prim('torus', major_radius=0.30, minor_radius=0.045, major_segments=96, minor_segments=24)
    add('window_frame', ring, mat('window_frame', PAL['frame'], rough=0.45, coat=0.2), wc + Vector((0, -0.01, 0)),
        (math.radians(90), 0, 0))
    ring.scale = (1.0, 1.0, 0.75)
    for nm, sz, off in (('window_bar_h', (0.58, 0.03, 0.03), (0, -0.02, 0.0)), ('window_bar_v', (0.03, 0.03, 0.58), (0.06, -0.02, 0))):
        box(nm, sz, wc + Vector(off), mat('window_frame', PAL['frame']), bev=0.006)
    sky = bpy.data.materials.new('window_sky')
    sky.use_nodes = True
    nt = sky.node_tree
    em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = lin((206, 120, 190))
    ramp.color_ramp.elements[1].color = lin((48, 40, 130))
    ramp.color_ramp.elements.new(0.45).color = lin((110, 80, 170))
    nt.links.new(sep.outputs[2], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
    em.inputs['Strength'].default_value = 1.6
    nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs[0])
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    disc = prim('cylinder', radius=0.30, depth=0.004, vertices=64)
    add('window_sky', disc, sky, wc + Vector((0, -0.004, 0)), (math.radians(90), 0, 0), smooth=False)
    box('wall_hole', (0.001, 0.001, 0.001), wc, wall, bev=0)
    moon = prim('uv_sphere', radius=0.05, segments=32, ring_count=16)
    add('moon', moon, mat('moon', (250, 240, 200), emit=(255, 244, 205), emit_str=5.0), wc + Vector((0.13, -0.010, 0.15)))
    moon.scale = (1, 0.2, 1)
    for i in range(14):
        a = rnd.uniform(0, 2 * math.pi)
        r = 0.27 * math.sqrt(rnd.random())
        st = prim('uv_sphere', radius=0.004, segments=8, ring_count=6)
        add(f'star{i}', st, mat('star', (255, 255, 255), emit=(255, 250, 240), emit_str=6.0),
            wc + Vector((r * math.cos(a), -0.009, r * math.sin(a))))
    # shelf with books, a plant and a bowl
    sh = mat('shelf_wood', PAL['shelf'], rough=0.55)
    box('shelf', (0.62, 0.17, 0.026), (-0.95, WALL_Y - 0.085, 1.10), sh)
    x = -1.24
    for i in range(9):
        h = rnd.uniform(0.15, 0.22)
        w = rnd.uniform(0.022, 0.038)
        box(f'book{i}', (w, 0.13, h), (x + w / 2, WALL_Y - 0.08, 1.113 + h / 2), mat(f'book{i % 7}', BOOKS[i % 7], rough=0.6),
            rot=(0, math.radians(rnd.uniform(-2, 2)), 0), bev=0.002)
        x += w + 0.004
    pot = prim('cylinder', radius=0.035, depth=0.06, vertices=32)
    add('plant_pot', pot, mat('pot', (70, 110, 160), rough=0.5), (-0.86, WALL_Y - 0.09, 1.143))
    for i in range(7):
        lf = prim('uv_sphere', radius=0.03, segments=16, ring_count=8)
        a = i / 7 * 2 * math.pi
        add(f'leaf{i}', lf, mat('leaf', PAL['leaf'], rough=0.5), (-0.86 + 0.03 * math.cos(a), WALL_Y - 0.09 + 0.02 * math.sin(a),
                                                                  1.20 + rnd.uniform(0, 0.03)), (0, math.radians(40 * math.cos(a)), a))
        lf.scale = (1.4, 0.5, 0.25)
    bowl = prim('uv_sphere', radius=0.05, segments=32, ring_count=16)
    add('bowl', bowl, wood_mat('bowl_wood', (176, 116, 70), (130, 80, 46), (1, 1, 30)), (-0.74, WALL_Y - 0.09, 1.135))
    bowl.scale = (1.0, 1.0, 0.35)
    # a poster: three marbles on navy (no words on screen)
    box('poster', (0.42, 0.012, 0.52), (0.52, WALL_Y - 0.01, 1.42), mat('poster', PAL['poster'], rough=0.7), bev=0.002)
    for i, (c, dx, dz) in enumerate((((80, 120, 220), -0.08, 0.10), ((222, 90, 170), 0.0, 0.14), ((90, 190, 140), 0.08, 0.10))):
        mb = prim('uv_sphere', radius=0.05, segments=32, ring_count=16)
        add(f'poster_marble{i}', mb, mat(f'pm{i}', c, rough=0.15, coat=0.6), (0.52 + dx, WALL_Y - 0.022, 1.42 + dz))
        mb.scale = (1, 0.2, 1)
    # desk
    dy = WALL_Y - desk_depth / 2 if desk_y is None else desk_y
    front = dy - desk_depth / 2
    desk = box('desk', (1.9, desk_depth, 0.045), (0, dy, DESK_Z - 0.0225), wood_mat('desk_wood', PAL['wood'], PAL['wood_dark']),
               bev=0.006)
    box('desk_apron', (1.84, 0.03, 0.09), (0, front + 0.03, DESK_Z - 0.09), wood_mat('desk_wood', PAL['wood'], PAL['wood_dark']), bev=0.004)
    for sx in (-0.88, 0.88):
        box('desk_leg', (0.05, 0.05, DESK_Z - 0.05), (sx, front + 0.06, (DESK_Z - 0.05) / 2), wood_mat('desk_wood', PAL['wood'], PAL['wood_dark']))
    # lamp: base, two arm segments, a conical shade with a warm bulb
    lm = mat('lamp', PAL['lamp'], rough=0.35, coat=0.3)
    base = prim('cylinder', radius=0.075, depth=0.02, vertices=48)
    lx, ly = lamp
    add('lamp_base', base, lm, (lx, ly, DESK_Z + 0.01))
    j1, j2, head = Vector((lx, ly, DESK_Z + 0.02)), Vector((lx + 0.06, ly - 0.06, DESK_Z + 0.40)), Vector((lx - 0.16, ly - 0.18, DESK_Z + 0.44))
    for nm, a, b in (('lamp_arm1', j1, j2), ('lamp_arm2', j2, head)):
        d = b - a
        cyl = prim('cylinder', radius=0.011, depth=d.length, vertices=24)
        add(nm, cyl, lm, (a + b) / 2)
        cyl.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    for nm, p in (('lamp_joint1', j2), ('lamp_joint2', head)):
        add(nm, prim('uv_sphere', radius=0.018, segments=24, ring_count=12), lm, p)
    shade = prim('cone', radius1=0.085, radius2=0.025, depth=0.12, vertices=64, end_fill_type='NOTHING')
    add('lamp_shade', shade, lm, head + Vector((-0.04, -0.01, -0.04)))
    aim = Vector((lx - 0.55, ly - 0.25, DESK_Z)) - (head + Vector((-0.04, -0.01, -0.04)))
    shade.rotation_euler = (-aim).to_track_quat('Z', 'Y').to_euler()
    sol = shade.modifiers.new('Solidify', 'SOLIDIFY')
    sol.thickness = 0.003
    bulb = prim('uv_sphere', radius=0.022, segments=24, ring_count=12)
    add('lamp_bulb', bulb, mat('bulb', (255, 230, 190), emit=(255, 214, 160), emit_str=12.0),
        head + Vector((-0.04, -0.01, -0.04)) + aim.normalized() * 0.03)
    # jar of marbles with a metal lid
    jc = Vector((0.335, -0.075, DESK_Z))
    if not jar:
        jc = None
    if jc is None:
        pass
    else:
        _lidded_jar(jc, rnd)
    # open notebook
    nb = Vector((notebook[0], notebook[1], DESK_Z + 0.004))
    box('notebook_cover', (0.34, 0.24, 0.006), nb, mat('cover', PAL['cover'], rough=0.6), rot=(0, 0, math.radians(-6)), bev=0.002)
    for nm, dxx, rz in (('page_l', -0.082, 3), ('page_r', 0.082, -3)):
        box(nm, (0.158, 0.225, 0.006), nb + Vector((dxx, 0, 0.005)), mat('page', PAL['page'], rough=0.8),
            rot=(0, math.radians(rz), math.radians(-6)), bev=0.0015)
    # mug and speaker
    mug_ = prim('cylinder', radius=0.04, depth=0.09, vertices=48)
    add('mug', mug_, mat('mug', PAL['mug'], rough=0.35, coat=0.4), (mug[0], mug[1], DESK_Z + 0.045))
    bevel(mug_, 0.006, 3)
    hnd = prim('torus', major_radius=0.024, minor_radius=0.007, major_segments=32, minor_segments=12)
    add('mug_handle', hnd, mat('mug', PAL['mug']), (mug[0] - 0.045, mug[1], DESK_Z + 0.045), (math.radians(90), 0, 0))
    box('speaker', (0.15, 0.15, 0.20), (speaker[0], speaker[1], DESK_Z + 0.10), mat('speaker', PAL['speaker'], rough=0.6), bev=0.01)
    cone = prim('cylinder', radius=0.045, depth=0.01, vertices=48)
    add('speaker_cone', cone, mat('speaker_cone', (20, 20, 26), rough=0.4), (speaker[0], speaker[1] - 0.075, DESK_Z + 0.085),
        (math.radians(90), 0, 0))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in o.users_collection:
            c.objects.unlink(o)
        coll.objects.link(o)
    return {o.name: o for o in new}


def _lidded_jar(jc, rnd):
    """The art's jar of marbles with a metal lid."""
    jar = prim('cylinder', radius=0.068, depth=0.17, vertices=64)
    add('jar', jar, mat('jar_glass', (235, 240, 250), rough=0.05, alpha=0.16, spec=0.8), jc + Vector((0, 0, 0.085)))
    bevel(jar, 0.012, 4)
    lid = prim('cylinder', radius=0.071, depth=0.03, vertices=64)
    add('jar_lid', lid, mat('jar_lid', PAL['lid'], rough=0.3, metal=0.9), jc + Vector((0, 0, 0.185)))
    bevel(lid, 0.006, 3)
    rad = 0.0085
    tmp = prim('uv_sphere', radius=rad, segments=20, ring_count=12)
    for pl in tmp.data.polygons:
        pl.use_smooth = True
    sph = tmp.data
    sph.name = 'marble_mesh'
    bpy.data.objects.remove(tmp)
    mats = [mat(f'marble{i}', c, rough=0.08, coat=0.8, spec=0.6) for i, c in enumerate(MARBLE_COLS)]
    sph.materials.append(mats[0])
    pts = []
    zc = 0.004 + rad
    while zc < 0.135:
        for i in range(40):
            a = rnd.uniform(0, 2 * math.pi)
            r = (0.068 - 0.006 - rad) * math.sqrt(rnd.random())
            p = Vector((r * math.cos(a), r * math.sin(a), zc + rnd.uniform(-0.002, 0.002)))
            if all((p - q).length > 2 * rad * 0.98 for q in pts[-80:]):
                pts.append(p)
        zc += 2 * rad * 0.86
    for i, p in enumerate(pts):
        ob = bpy.data.objects.new(f'jar_marble{i}', sph)
        ob.location = jc + p
        bpy.context.scene.collection.objects.link(ob)
        ob.material_slots[0].link = 'OBJECT'
        ob.material_slots[0].material = mats[rnd.randrange(len(mats))]


def pencil(rig, side='R'):
    """A yellow pencil held in the hand (parented to the index finger's first bone)."""
    body = prim('cylinder', radius=0.0042, depth=0.15, vertices=6)
    add('pencil', body, mat('pencil', PAL['pencil'], rough=0.45), smooth=False)
    tip = prim('cone', radius1=0.0042, radius2=0.0006, depth=0.02, vertices=6)
    add('pencil_tip', tip, mat('pencil_wood', (230, 200, 160), rough=0.6), (0, 0, -0.085), smooth=False)
    er = prim('cylinder', radius=0.0044, depth=0.016, vertices=16)
    add('pencil_eraser', er, mat('eraser', PAL['eraser'], rough=0.6), (0, 0, 0.083))
    tip.parent = body
    er.parent = body
    return body


def lights(scene, root_z=-0.33):
    """The lofi light: a warm lamp on the desk, a warm soft key from the front right, a cool rim from the window,
    a dim violet room."""
    def L(name, kind, loc, aim, color, power, size=0.3, spot=None):
        ld = bpy.data.lights.new(name, kind)
        ld.color = color
        ld.energy = power
        if kind == 'AREA':
            ld.size = size
        if kind == 'SPOT':
            ld.spot_size = math.radians(spot or 70)
            ld.spot_blend = 0.6
            ld.shadow_soft_size = size
        if kind == 'POINT':
            ld.shadow_soft_size = size
        ld.use_contact_shadow = True
        ld.contact_shadow_distance = 0.05
        ob = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return ob
    head = Vector((0.0, 0.0, 1.40 + root_z))
    out = [L('lamp_light', 'SPOT', (0.36, -0.05, DESK_Z + 0.38), (-0.05, -0.15, DESK_Z), (1.0, 0.62, 0.32), 90, 0.05, 100),
           L('key', 'AREA', (0.85, -0.85, 1.30 + root_z + 0.33), head, (1.0, 0.74, 0.52), 36, 0.9),
           L('rim', 'AREA', (-0.55, 0.38, 1.45 + root_z + 0.33), head + Vector((0, 0.05, 0.05)), (0.62, 0.55, 1.0), 38, 0.6),
           L('fill', 'AREA', (-1.0, -1.2, 1.2 + root_z + 0.33), head, (0.50, 0.40, 0.95), 16, 1.5)]
    w = scene.world or bpy.data.worlds.new('room')
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.030, 0.020, 0.070, 1)
    bg.inputs['Strength'].default_value = 1.0
    return out


def render_settings(scene, samples=32, res=(1080, 1920), look='AgX - Punchy'):
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    e = scene.eevee
    e.taa_render_samples = samples
    e.use_soft_shadows = True
    e.shadow_cube_size = '2048'
    e.shadow_cascade_size = '2048'
    e.use_shadow_high_bitdepth = True
    e.use_gtao = True
    e.gtao_distance = 0.12
    e.gtao_factor = 1.0
    e.use_bloom = True
    e.bloom_threshold = 1.2
    e.bloom_intensity = 0.04
    e.bloom_radius = 5.0
    e.use_ssr = True
    e.use_ssr_halfres = True
    e.sss_samples = 7
    e.light_threshold = 0.004
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = look
    except TypeError:
        pass
    scene.render.film_transparent = False
