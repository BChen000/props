"""build_girl: assembles the rigged marble girl in Blender from build/geo (girl_geo.py) and saves
build/marble_girl.blend. Runs in Blender 4.0+ (the system blender; EEVEE Legacy renders it fast on a CPU):

  python3 girl_geo.py && blender -b -P build_girl.py        -> build/marble_girl.blend (~1 min)

The rig ('MarbleGirl_rig'):
  - body: root > hips > spine > chest > neck > head; shoulder/upper_arm/forearm/hand and three bones a finger
    (thumb too) a side; thigh/shin/foot/toe a side. Arms are IK: move hand_ik.L/R (it also turns the hand) and
    elbow_pole.L/R. Fingers are FK: rotate about local X to curl (positive = toward the palm).
  - face: her eyes and mouth are painted on like the lofi art (face_atlas.py). Three integer properties on the 'face'
    bone pick the painted state: eye_L, eye_R (settings.EYES) and mouth (settings.MOUTHS); drivers carry them into
    the head's material. Key them with constant interpolation.
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import face as FACE  # noqa: E402
from settings import EYES, J, MOUTHS  # noqa: E402

GEO = os.environ.get('GEO_DIR', os.path.join(HERE, 'build', 'geo'))
FACE_DIR = os.environ.get('FACE_DIR', os.path.join(HERE, 'build', 'face'))
OUT = os.environ.get('BLEND_PATH', os.path.join(HERE, 'build', 'marble_girl.blend'))
MX = np.array([-1.0, 1.0, 1.0])
FWD = np.array([0.0, -1.0, 0.0])
UP = np.array([0.0, 0.0, 1.0])


def side(p, sd):
    return np.asarray(p, float) * (MX if sd == 'R' else 1.0)


# --------------------------------------------------------------------------- bones
def bone_table(man):
    hb = {k: [np.array(x) for x in v] for k, v in man['hand_bones'].items()}
    B = {'root': (np.zeros(3), np.array([0, 0.30, 0.0]), UP, None, False)}
    B['hips'] = (J['hips'], J['spine'], FWD, 'root', True)
    B['spine'] = (J['spine'], J['chest'], FWD, 'hips', True)
    B['chest'] = (J['chest'], J['neck'], FWD, 'spine', True)
    B['neck'] = (J['neck'], J['head'], FWD, 'chest', True)
    B['head'] = (J['head'], J['head_top'], FWD, 'neck', True)
    for sd in 'LR':
        s = lambda k: side(J[k + '_L'], sd)
        B['shoulder.' + sd] = (s('clav'), s('arm'), UP, 'chest', True)
        B['upper_arm.' + sd] = (s('arm'), s('elbow'), FWD, 'shoulder.' + sd, True)
        B['forearm.' + sd] = (s('elbow'), s('wrist'), FWD, 'upper_arm.' + sd, True)
        h, t, z = hb['hand.' + sd]
        B['hand.' + sd] = (h, t, z, 'forearm.' + sd, True)
        for fn in ('thumb', 'index', 'middle', 'ring', 'pinky'):
            for i in (1, 2, 3):
                nm = f'{fn}_0{i}.{sd}'
                h, t, z = hb[nm]
                par = 'hand.' + sd if i == 1 else f'{fn}_0{i - 1}.{sd}'
                B[nm] = (h, t, z, par, True)
        B['thigh.' + sd] = (s('hip'), s('knee'), FWD, 'hips', True)
        B['shin.' + sd] = (s('knee'), s('ankle'), FWD, 'thigh.' + sd, True)
        B['foot.' + sd] = (s('ankle'), s('ball'), UP, 'shin.' + sd, True)
        B['toe.' + sd] = (s('ball'), s('toe'), UP, 'foot.' + sd, True)
        h, t, z = hb['hand.' + sd]
        B['hand_ik.' + sd] = (h, t, z, 'root', False)
        e = s('elbow')
        B['elbow_pole.' + sd] = (e + [0, 0.32, 0], e + [0, 0.32, 0.05], UP, 'root', False)
    top = J['head_top'] + [0, 0, 0.16]
    B['face'] = (top, top + [0, 0, 0.06], FWD, 'head', False)
    return B


def build_armature(B):
    arm = bpy.data.armatures.new('MarbleGirl')
    rig = bpy.data.objects.new('MarbleGirl_rig', arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = {}
    for nm, (h, t, z, par, de) in B.items():
        b = arm.edit_bones.new(nm)
        b.head, b.tail = Vector(h), Vector(t)
        b.align_roll(Vector(z))
        b.use_deform = de
        eb[nm] = b
    for nm, (h, t, z, par, de) in B.items():
        if par:
            eb[nm].parent = eb[par]
            eb[nm].use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'STICK'
    return rig


def _mdiff(a, b):
    return sum(abs(a[i][j] - b[i][j]) for i in range(3) for j in range(4))


def setup_constraints(rig):
    pb = rig.pose.bones
    for sd in 'LR':
        ik = pb['forearm.' + sd].constraints.new('IK')
        ik.target, ik.subtarget = rig, 'hand_ik.' + sd
        ik.pole_target, ik.pole_subtarget = rig, 'elbow_pole.' + sd
        ik.chain_count = 2
        cr = pb['hand.' + sd].constraints.new('COPY_ROTATION')
        cr.target, cr.subtarget = rig, 'hand_ik.' + sd
    for sd in 'LR':
        ik = pb['forearm.' + sd].constraints['IK']
        best = None
        names = ('upper_arm.' + sd, 'forearm.' + sd)
        for a in list(np.arange(-180, 181, 2.0)):
            ik.pole_angle = math.radians(a)
            bpy.context.view_layer.update()
            err = sum(_mdiff(pb[n].matrix, rig.data.bones[n].matrix_local) for n in names)
            if best is None or err < best[0]:
                best = (err, a)
        for a in np.arange(best[1] - 2, best[1] + 2.01, 0.1):
            ik.pole_angle = math.radians(a)
            bpy.context.view_layer.update()
            err = sum(_mdiff(pb[n].matrix, rig.data.bones[n].matrix_local) for n in names)
            if err < best[0]:
                best = (err, a)
        ik.pole_angle = math.radians(best[1])
        print(f'pole angle {sd}: {best[1]:.1f} deg (rest error {best[0]:.5f})')


def setup_face(rig):
    """eye_L, eye_R and mouth on the 'face' bone (the painted states)."""
    pf = rig.pose.bones['face']
    for nm, n in (('eye_L', len(EYES)), ('eye_R', len(EYES)), ('mouth', len(MOUTHS))):
        pf[nm] = int(FACE.DEFAULTS[nm])
        pf.id_properties_ui(nm).update(min=0, max=n - 1, default=int(FACE.DEFAULTS[nm]),
                                       description=', '.join(f'{i} {s}' for i, s in
                                                             enumerate(EYES if nm != 'mouth' else MOUTHS)))


# --------------------------------------------------------------------------- meshes
def srgb2lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def make_mesh(name, p, bones, kind, rig):
    v, f = p['v'], p['f']
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v))
    me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(f.size)
    me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32))
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    col = np.concatenate([srgb2lin(p['color']), np.ones((len(v), 1))], 1).astype(np.float32)
    ca = me.color_attributes.new('base', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', col.ravel())
    at = me.attributes.new('ao', 'FLOAT', 'POINT')
    at.data.foreach_set('value', p['ao'].astype(np.float32))
    if kind == 'hair':
        at = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        at.data.foreach_set('vector', v.astype(np.float32).ravel())
    vi = np.zeros(len(me.loops), np.int32)
    me.loops.foreach_get('vertex_index', vi)          # validate() may have dropped degenerate faces
    for key in p:
        if key.startswith('uv_'):
            uv = me.uv_layers.new(name=key)
            uv.data.foreach_set('uv', p[key][vi].astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me)
    ob['kind'] = kind
    W = p['W']
    for bi, bn in enumerate(bones):
        vg = ob.vertex_groups.new(name=bn)
        q = np.round(W[:, bi] * 1000).astype(int)
        for lv in np.unique(q):
            if lv > 0:
                vg.add(np.nonzero(q == lv)[0].tolist(), lv / 1000.0, 'REPLACE')
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    ob.parent = rig
    return ob


def node(nt, typ, x=0, y=0, **kw):
    n = nt.nodes.new(typ)
    n.location = (x, y)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


MAT = {}


def face_decals(nt, base_socket, bsdf, rig):
    """Paint the eyes and mouth over the skin: each feature's own UV picks a cell of its atlas, the cell index
    driven by the 'face' bone."""
    out = base_socket
    y = 700
    for feat, img_name, n, prop in (('eye_L', 'eyes.png', len(EYES), 'eye_L'), ('eye_R', 'eyes.png', len(EYES), 'eye_R'),
                                    ('mouth', 'mouths.png', len(MOUTHS), 'mouth')):
        uvn = node(nt, 'ShaderNodeUVMap', -2200, y, uv_map='uv_' + feat)
        sep = node(nt, 'ShaderNodeSeparateXYZ', -2000, y)
        nt.links.new(uvn.outputs['UV'], sep.inputs[0])
        cu = node(nt, 'ShaderNodeClamp', -1800, y + 60)
        nt.links.new(sep.outputs[0], cu.inputs['Value'])
        cu.inputs['Min'].default_value, cu.inputs['Max'].default_value = 0.002, 0.998
        cv = node(nt, 'ShaderNodeClamp', -1800, y - 60)
        nt.links.new(sep.outputs[1], cv.inputs['Value'])
        cv.inputs['Min'].default_value, cv.inputs['Max'].default_value = 0.002, 0.998
        idx = node(nt, 'ShaderNodeValue', -1800, y - 180)
        idx.label = prop
        fc = idx.outputs[0].driver_add('default_value')
        d = fc.driver
        d.type = 'SUM'
        var = d.variables.new()
        var.type = 'SINGLE_PROP'
        var.targets[0].id = rig
        var.targets[0].data_path = f'pose.bones["face"]["{prop}"]'
        add = node(nt, 'ShaderNodeMath', -1600, y, operation='ADD')
        nt.links.new(cu.outputs[0], add.inputs[0])
        nt.links.new(idx.outputs[0], add.inputs[1])
        div = node(nt, 'ShaderNodeMath', -1450, y, operation='DIVIDE')
        nt.links.new(add.outputs[0], div.inputs[0])
        div.inputs[1].default_value = float(n)
        comb = node(nt, 'ShaderNodeCombineXYZ', -1300, y)
        nt.links.new(div.outputs[0], comb.inputs[0])
        nt.links.new(cv.outputs[0], comb.inputs[1])
        img = bpy.data.images.get(img_name) or bpy.data.images.load(os.path.join(FACE_DIR, img_name))
        img.pack()
        tex = node(nt, 'ShaderNodeTexImage', -1100, y, image=img, interpolation='Cubic', extension='EXTEND')
        nt.links.new(comb.outputs[0], tex.inputs['Vector'])
        mix = node(nt, 'ShaderNodeMix', -800, y, data_type='RGBA', blend_type='MIX')
        nt.links.new(tex.outputs['Alpha'], mix.inputs['Factor'])
        nt.links.new(out, mix.inputs[6])
        nt.links.new(tex.outputs['Color'], mix.inputs[7])
        out = mix.outputs[2]
        y -= 420
    nt.links.new(out, bsdf.inputs['Base Color'])


def material(kind, man, rig=None, face=False):
    key = kind + ('_face' if face else '')
    if key in MAT:
        return MAT[key]
    m = bpy.data.materials.new('MG_' + key)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = node(nt, 'ShaderNodeOutputMaterial', 700, 0)
    bsdf = node(nt, 'ShaderNodeBsdfPrincipled', 400, 0)
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    col = node(nt, 'ShaderNodeVertexColor', -500, 150, layer_name='base')
    ao = node(nt, 'ShaderNodeAttribute', -500, -50, attribute_name='ao')
    mix = node(nt, 'ShaderNodeMix', -150, 150, data_type='RGBA', blend_type='MULTIPLY')
    mix.inputs['Factor'].default_value = 0.35 if kind == 'skin' else 0.5
    nt.links.new(col.outputs['Color'], mix.inputs[6])
    nt.links.new(ao.outputs['Fac'], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    if face:
        face_decals(nt, mix.outputs[2], bsdf, rig)
    I = bsdf.inputs

    def set_(k, v):
        I[k].default_value = v
    rough = dict(skin=0.5, eye=0.15, hair=0.42, fabric=0.85, rib=0.9, plastic=0.32, cushion=0.6, string=0.8,
                 metal=0.35, marble=0.06, lash=0.7, brow=0.7, teeth=0.25, tongue=0.3, shoe=0.5)
    set_('Roughness', rough.get(kind, 0.5))
    set_('Specular IOR Level', 0.35 if kind in ('skin', 'fabric', 'rib', 'string', 'lash', 'brow') else 0.5)
    if kind in ('skin', 'tongue', 'teeth'):
        set_('Subsurface Weight', 0.35 if kind == 'skin' else 0.15)
        set_('Subsurface Radius', (1.0, 0.35, 0.2))
        set_('Subsurface Scale', 0.006)
        m.use_sss_translucency = True
    if kind in ('fabric', 'rib', 'string'):
        set_('Sheen Weight', 0.5)
        set_('Sheen Roughness', 0.4)
        tex = node(nt, 'ShaderNodeTexNoise', -500, -350)
        tex.inputs['Scale'].default_value = 700.0
        tex.inputs['Detail'].default_value = 1.0
        tc = node(nt, 'ShaderNodeTexCoord', -750, -350)
        nt.links.new(tc.outputs['Generated'], tex.inputs['Vector'])
        bump = node(nt, 'ShaderNodeBump', 100, -350)
        bump.inputs['Strength'].default_value = 0.08
        bump.inputs['Distance'].default_value = 0.0003
        nt.links.new(tex.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    if kind == 'hair':
        # fine strands radiating from the crown: the angle round the crown, from the rest position (stable as she moves)
        rest = node(nt, 'ShaderNodeAttribute', -1300, -300, attribute_name='rest')
        sep = node(nt, 'ShaderNodeSeparateXYZ', -1100, -300)
        nt.links.new(rest.outputs['Vector'], sep.inputs[0])
        cx, cy, cz = man['crown']
        dx = node(nt, 'ShaderNodeMath', -900, -250, operation='SUBTRACT')
        nt.links.new(sep.outputs[0], dx.inputs[0])
        dx.inputs[1].default_value = cx
        dy = node(nt, 'ShaderNodeMath', -900, -400, operation='SUBTRACT')
        dy.inputs[0].default_value = cy
        nt.links.new(sep.outputs[1], dy.inputs[1])            # -(y - cy)
        at = node(nt, 'ShaderNodeMath', -700, -300, operation='ARCTAN2')
        nt.links.new(dx.outputs[0], at.inputs[0])
        nt.links.new(dy.outputs[0], at.inputs[1])
        wz = node(nt, 'ShaderNodeMath', -700, -500, operation='MULTIPLY')
        nt.links.new(sep.outputs[2], wz.inputs[0])
        wz.inputs[1].default_value = 37.0
        sw = node(nt, 'ShaderNodeMath', -550, -500, operation='SINE')
        nt.links.new(wz.outputs[0], sw.inputs[0])
        sw2 = node(nt, 'ShaderNodeMath', -400, -500, operation='MULTIPLY')
        nt.links.new(sw.outputs[0], sw2.inputs[0])
        sw2.inputs[1].default_value = 0.010
        add = node(nt, 'ShaderNodeMath', -400, -300, operation='ADD')
        nt.links.new(at.outputs[0], add.inputs[0])
        nt.links.new(sw2.outputs[0], add.inputs[1])
        mul = node(nt, 'ShaderNodeMath', -250, -300, operation='MULTIPLY')
        nt.links.new(add.outputs[0], mul.inputs[0])
        mul.inputs[1].default_value = 88.0
        sn = node(nt, 'ShaderNodeMath', -100, -300, operation='SINE')
        nt.links.new(mul.outputs[0], sn.inputs[0])
        bump = node(nt, 'ShaderNodeBump', 150, -300)
        bump.inputs['Strength'].default_value = 0.18
        bump.inputs['Distance'].default_value = 0.0004
        nt.links.new(sn.outputs[0], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
        set_('Coat Weight', 0.45)
        set_('Coat Roughness', 0.18)
        set_('Sheen Weight', 0.25)
        set_('Sheen Tint', (0.55, 0.45, 0.85, 1.0))
    if kind in ('plastic', 'marble'):
        set_('Coat Weight', 0.7 if kind == 'marble' else 0.2)
        set_('Coat Roughness', 0.05 if kind == 'marble' else 0.2)
    if kind == 'metal':
        set_('Metallic', 0.6)
    MAT[key] = m
    return m


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    man = json.load(open(os.path.join(GEO, 'manifest.json')))
    rig = build_armature(bone_table(man))
    setup_constraints(rig)
    setup_face(rig)
    coll = bpy.data.collections.new('MarbleGirl')
    bpy.context.scene.collection.children.link(coll)
    coll.objects.link(rig)
    bpy.context.scene.collection.objects.unlink(rig)
    for name, info in man['parts'].items():
        d = np.load(os.path.join(GEO, name + '.npz'))
        p = {k: d[k] for k in d.files}
        ob = make_mesh(name, p, info['bones'], info['kind'], rig)
        ob.data.materials.append(material(info['kind'], man, rig, face=(name == 'head')))
        coll.objects.link(ob)
        if name == 'hoodie':
            cs = ob.modifiers.new('CorrectiveSmooth', 'CORRECTIVE_SMOOTH')
            cs.iterations, cs.factor, cs.rest_source = 6, 0.5, 'ORCO'
    rig['marble_girl'] = 1
    bpy.context.view_layer.update()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print('wrote', OUT, len(man['parts']), 'meshes', len(rig.data.bones), 'bones')


if __name__ == '__main__':
    main()
