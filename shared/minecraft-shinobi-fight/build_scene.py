"""Builds the whole Shinobi Steve vs Akatsuki Steve fight (set, two rigs, weapons, jutsu effects, summons, cameras, lights)
and saves build/scene.blend. Run get_assets.py first. Needs bpy 5.3 (pip install bpy==5.3.0) and Pillow."""
import bpy, math, random, json, os
from mathutils import Vector, Euler, Matrix
from PIL import Image

# ------------------------------------------------------------------ settings (shipped values)
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get('BUILD', os.path.join(HERE, 'build'))
TEX = os.path.join(BUILD, 'tex') + os.sep        # written by get_assets.py
OUT = os.path.join(BUILD, 'scene.blend')
RES = (1280, 720)
FPS = 30
SAMPLES = 8
END = 405                                         # 13.5 s, the same length as the Steve vs creeper test
PX = 1 / 16
R = math.radians
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, END
scn.render.fps = FPS
col = scn.collection
EVENTS = []                                       # (frame, sound, volume) for mix_audio.py
def sfx(f, name, vol=1.0):
    EVENTS.append((int(f), name, vol))

# ------------------------------------------------------------------ materials
_img = {}
def img(name):
    if name not in _img:
        im = bpy.data.images.load(TEX + name + '.png')
        _img[name] = im
    return _img[name]

def tex_mat(name, image, alpha=False, emit=0.0, flash=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 1.0
    b.inputs['Specular IOR Level'].default_value = 0.0
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img(image)
    t.interpolation = 'Closest'
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if alpha:
        nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if emit:
        nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
    if flash:
        v = nt.nodes.new('ShaderNodeValue'); v.name = 'Flash'; v.outputs[0].default_value = 0
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(v.outputs[0], mx.inputs[0])
        nt.links.new(t.outputs['Color'], mx.inputs[6])
        mx.inputs[7].default_value = (1, 1, 1, 1)
        nt.links.new(mx.outputs[2], b.inputs['Base Color'])
        b.inputs['Emission Color'].default_value = (1, 1, 1, 1)
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 2.5
        nt.links.new(v.outputs[0], mu.inputs[0])
        nt.links.new(mu.outputs[0], b.inputs['Emission Strength'])
    return m

def sprite_mat(name, image, nframes, tintcol, strength, interp='Closest'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    sc = nt.nodes.new('ShaderNodeSeparateColor')
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 1 / nframes
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(image); t.interpolation = interp; t.extension = 'CLIP'
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1
    tint.inputs[7].default_value = (*tintcol, 1)
    am = nt.nodes.new('ShaderNodeMath'); am.operation = 'MULTIPLY'
    L = nt.links.new
    L(tc.outputs['UV'], sep.inputs[0]); L(sep.outputs[0], mul.inputs[0])
    L(oi.outputs['Color'], sc.inputs[0]); L(mul.outputs[0], add.inputs[0]); L(sc.outputs[0], add.inputs[1])
    L(add.outputs[0], comb.inputs[0]); L(sep.outputs[1], comb.inputs[1]); L(comb.outputs[0], t.inputs['Vector'])
    L(t.outputs['Color'], tint.inputs[6]); L(tint.outputs[2], em.inputs['Color'])
    L(t.outputs['Alpha'], am.inputs[0]); L(oi.outputs['Alpha'], am.inputs[1])
    L(am.outputs[0], mix.inputs[0]); L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs['Surface'])
    return m

# ------------------------------------------------------------------ mesh helpers
def make_obj(name, faces, mats, parent=None, loc=(0, 0, 0)):
    """faces: list of (verts[4], uvs[4], mat_index)"""
    verts, polys = [], []
    for vs, uv, mi in faces:
        n = len(verts)
        verts.extend(vs)
        polys.append((n, n + 1, n + 2, n + 3))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], polys)
    uvl = me.uv_layers.new(name='UV')
    for i, (vs, uv, mi) in enumerate(faces):
        for k in range(4):
            uvl.data[i * 4 + k].uv = uv[k]
        me.polygons[i].material_index = mi
    for m in mats:
        me.materials.append(m)
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob

def empty(name, parent=None, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.2
    col.objects.link(ob)
    ob.parent = parent
    ob.location = loc
    return ob

def mc_box(x0, y0, z0, w, h, d, u, v, tw, th, rows=None, top_src='top', bot_src='bottom', inflate=0.0, flat=None, mi=0):
    """px-space box. Returns faces. rows=(a,b): which rows of the side texture strip (full part height h_full implied)."""
    a, b = rows if rows else (0, h)
    x1, y1, z1 = x0 + w, y0 + d, z0 + (b - a)
    e = inflate
    X0, Y0, Z0, X1, Y1, Z1 = [c * PX for c in (x0 - e, y0 - e, z0 - e, x1 + e, y1 + e, z1 + e)]
    sv0, sv1 = v + d + a, v + d + b
    def uvr(l, t, r, bt):
        if flat:
            l, t = flat; r, bt = l + 1, t + 1
        return [(l / tw, 1 - t / th), (l / tw, 1 - bt / th), (r / tw, 1 - bt / th), (r / tw, 1 - t / th)]
    def cap(src):
        if src == 'top':
            return uvr(u + d, v, u + d + w, v + d)
        return uvr(u + d + w, v, u + d + 2 * w, v + d)
    F = []
    F.append(([(X0, Y0, Z1), (X0, Y0, Z0), (X1, Y0, Z0), (X1, Y0, Z1)], uvr(u + d, sv0, u + d + w, sv1), mi))  # front
    F.append(([(X0, Y1, Z1), (X0, Y1, Z0), (X0, Y0, Z0), (X0, Y0, Z1)], uvr(u, sv0, u + d, sv1), mi))  # right(-X)
    F.append(([(X1, Y0, Z1), (X1, Y0, Z0), (X1, Y1, Z0), (X1, Y1, Z1)], uvr(u + d + w, sv0, u + 2 * d + w, sv1), mi))  # left
    F.append(([(X1, Y1, Z1), (X1, Y1, Z0), (X0, Y1, Z0), (X0, Y1, Z1)], uvr(u + 2 * d + w, sv0, u + 2 * d + 2 * w, sv1), mi))  # back
    F.append(([(X0, Y1, Z1), (X0, Y0, Z1), (X1, Y0, Z1), (X1, Y1, Z1)], cap(top_src), mi))
    F.append(([(X1, Y1, Z0), (X1, Y0, Z0), (X0, Y0, Z0), (X0, Y1, Z0)], cap(bot_src), mi))
    return F

def cube_faces(cx, cy, cz, s, uvrect=(0, 0, 1, 1), mis=(0, 0, 0)):
    """axis aligned cube, mis = (top, side, bottom) material indices"""
    h = s / 2
    X0, X1, Y0, Y1, Z0, Z1 = cx - h, cx + h, cy - h, cy + h, cz - h, cz + h
    l, b, r, t = uvrect
    uv = [(l, t), (l, b), (r, b), (r, t)]
    return [
        ([(X0, Y0, Z1), (X0, Y0, Z0), (X1, Y0, Z0), (X1, Y0, Z1)], uv, mis[1]),
        ([(X0, Y1, Z1), (X0, Y1, Z0), (X0, Y0, Z0), (X0, Y0, Z1)], uv, mis[1]),
        ([(X1, Y0, Z1), (X1, Y0, Z0), (X1, Y1, Z0), (X1, Y1, Z1)], uv, mis[1]),
        ([(X1, Y1, Z1), (X1, Y1, Z0), (X0, Y1, Z0), (X0, Y1, Z1)], uv, mis[1]),
        ([(X0, Y1, Z1), (X0, Y0, Z1), (X1, Y0, Z1), (X1, Y1, Z1)], uv, mis[0]),
        ([(X1, Y1, Z0), (X1, Y0, Z0), (X0, Y0, Z0), (X0, Y1, Z0)], uv, mis[2]),
    ]

# ------------------------------------------------------------------ keyframe helpers
def kloc(ob, f, v):
    ob.location = v; ob.keyframe_insert('location', frame=f)
def krot(ob, f, deg):
    ob.rotation_euler = [R(a) for a in deg]; ob.keyframe_insert('rotation_euler', frame=f)
def kscale(ob, f, s):
    ob.scale = (s, s, s) if not hasattr(s, '__len__') else s; ob.keyframe_insert('scale', frame=f)
def show(ob, f, size=1.0):
    kscale(ob, f - 1, 0.0001); kscale(ob, f, size)
def hide(ob, f, size=1.0):
    kscale(ob, f - 1, size); kscale(ob, f, 0.0001)


# ------------------------------------------------------------------ materials
def flat_tex(name, rgb, var=0.10, size=16, seed=1):
    """a 16x16 pixel-noise texture in one colour, like a Minecraft block"""
    rnd = random.Random(seed)
    im = bpy.data.images.new(name, size, size)
    px = []
    for i in range(size * size):
        k = 1 + rnd.uniform(-var, var)
        px += [min(1, rgb[0] / 255 * k), min(1, rgb[1] / 255 * k), min(1, rgb[2] / 255 * k), 1]
    im.pixels = px
    im.pack()
    _img[name] = im
    return name

def glow_mat(name, rgb, strength, alpha=1.0, tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    c = (*rgb, 1)
    b.inputs['Base Color'].default_value = c
    b.inputs['Emission Color'].default_value = c
    b.inputs['Emission Strength'].default_value = strength
    b.inputs['Roughness'].default_value = 0.35
    b.inputs['Alpha'].default_value = alpha
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tex); t.interpolation = 'Closest'
        nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Color'], b.inputs['Emission Color'])
    if alpha >= 1.0:                              # pure glow: no lit surface, so the dusk sky can't tint it pink
        if tex:
            nt.links.remove(b.inputs['Base Color'].links[0])
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
        b.inputs['Specular IOR Level'].default_value = 0.0
    return m

def plain(name, rgb, rough=0.8, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = ((rgb[0] / 255) ** 2.2, (rgb[1] / 255) ** 2.2, (rgb[2] / 255) ** 2.2, 1)
    b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    return m

M = {
    'shinobi': tex_mat('shinobi', 'shinobi', alpha=True),
    'akatsuki': tex_mat('akatsuki', 'akatsuki', alpha=True),
    'grass_top': tex_mat('grass_top', 'grass_top'),
    'grass_side': tex_mat('grass_side', 'grass_side'),
    'dirt': tex_mat('dirt', 'dirt'),
    'stone': tex_mat('stone', 'stone'),
    'cobble': tex_mat('cobble', 'cobblestone'),
    'log': tex_mat('log', 'oak_log'),
    'log_top': tex_mat('log_top', 'oak_log_top'),
    'leaves': tex_mat('leaves', 'leaves', alpha=True),
    'tuft': tex_mat('tuft', 'short_grass', alpha=True),
}
M['explosion'] = sprite_mat('explosion', 'explosion', 16, (0.95, 0.84, 0.74), 0.9)
M['fire'] = sprite_mat('fire', 'explosion', 16, (1.0, 0.3, 0.04), 0.4)
M['smoke'] = sprite_mat('smoke', 'smoke', 12, (0.36, 0.31, 0.33), 1.0)
M['steam'] = sprite_mat('steam', 'smoke', 12, (0.85, 0.88, 0.92), 0.9)
M['poof'] = sprite_mat('poof', 'smoke', 12, (0.95, 0.93, 0.9), 1.1)
M['flash'] = sprite_mat('flash', 'flash', 1, (1.0, 0.85, 0.55), 2.2, 'Linear')
M['chakra_b'] = sprite_mat('chakra_b', 'flash', 1, (0.25, 0.6, 1.0), 3.0, 'Linear')
M['chakra_r'] = sprite_mat('chakra_r', 'flash', 1, (1.0, 0.18, 0.08), 3.0, 'Linear')
M['bolt_glow'] = sprite_mat('bolt_glow', 'flash', 1, (0.4, 0.65, 1.0), 3.0, 'Linear')
M['sun'] = sprite_mat('sun', 'sun', 1, (1.0, 0.62, 0.25), 3.2)
M['water'] = glow_mat('water', (0.12, 0.45, 1.0), 1.6, 0.72, flat_tex('water_px', (60, 150, 255), 0.25, seed=3))
M['water_hi'] = glow_mat('water_hi', (0.8, 0.95, 1.0), 4.0)
M['firecube'] = glow_mat('firecube', (1.0, 0.3, 0.0), 1.0, 1.0, flat_tex('fire_px', (255, 140, 20), 0.25, seed=4))
M['firecore'] = glow_mat('firecore', (1.0, 0.62, 0.08), 1.4)
M['bolt'] = glow_mat('bolt', (0.6, 0.82, 1.0), 40.0)
M['spark'] = glow_mat('spark', (1.0, 0.8, 0.35), 25.0)
M['eye_red'] = glow_mat('eye_red', (1.0, 0.05, 0.03), 12.0)
M['crack'] = plain('crack', (25, 22, 20), 1.0)
M['dust'] = tex_mat('dust', 'dirt')
for k, (rgb, v, sd) in {'toad': ((70, 118, 48), 0.14, 11), 'toad_belly': ((214, 196, 130), 0.1, 12), 'toad_spot': ((214, 112, 40), 0.12, 13),
                        'wolf': ((40, 34, 36), 0.18, 14), 'wolf_ember': ((230, 90, 20), 0.2, 15), 'eye_y': ((250, 210, 60), 0.05, 16),
                        'black': ((14, 12, 14), 0.05, 17), 'white': ((240, 240, 236), 0.04, 18), 'mouth': ((120, 40, 40), 0.1, 19)}.items():
    M[k] = tex_mat(k, flat_tex(k + '_px', rgb, v, seed=sd))
M['wolf_ember'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.9
nt_ = M['wolf_ember'].node_tree; nt_.links.new(nt_.nodes['Image Texture'].outputs['Color'], nt_.nodes['Principled BSDF'].inputs['Emission Color'])
for k in ('eye_y',):
    nt_ = M[k].node_tree; nt_.links.new(nt_.nodes['Image Texture'].outputs['Color'], nt_.nodes['Principled BSDF'].inputs['Emission Color'])
    nt_.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.0
cm = bpy.data.materials.new('cloud'); cm.use_nodes = True
cb = cm.node_tree.nodes['Principled BSDF']
cb.inputs['Base Color'].default_value = (1, 0.85, 0.85, 1); cb.inputs['Roughness'].default_value = 1
cb.inputs['Emission Color'].default_value = (1, 0.45, 0.4, 1); cb.inputs['Emission Strength'].default_value = 0.35
M['cloud'] = cm
gm = bpy.data.materials.new('farground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.36, 0.07, 1)
gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
M['far'] = gm

def box_faces(cx, cy, cz, sx, sy, sz, mi=0):
    X0, X1, Y0, Y1, Z0, Z1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2
    uv = [(0, 1), (0, 0), (1, 0), (1, 1)]
    return [([(X0, Y0, Z1), (X0, Y0, Z0), (X1, Y0, Z0), (X1, Y0, Z1)], uv, mi),
            ([(X0, Y1, Z1), (X0, Y1, Z0), (X0, Y0, Z0), (X0, Y0, Z1)], uv, mi),
            ([(X1, Y0, Z1), (X1, Y0, Z0), (X1, Y1, Z0), (X1, Y1, Z1)], uv, mi),
            ([(X1, Y1, Z1), (X1, Y1, Z0), (X0, Y1, Z0), (X0, Y1, Z1)], uv, mi),
            ([(X0, Y1, Z1), (X0, Y0, Z1), (X1, Y0, Z1), (X1, Y1, Z1)], uv, mi),
            ([(X1, Y1, Z0), (X1, Y0, Z0), (X0, Y0, Z0), (X0, Y1, Z0)], uv, mi)]

def prism(p, q, t):
    """a thin square beam from p to q, thickness t"""
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    a = d.orthogonal().normalized() * t / 2
    b = d.cross(a).normalized() * t / 2
    c = [p + a + b, p - a + b, p - a - b, p + a - b, q + a + b, q - a + b, q - a - b, q + a - b]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    F = []
    for i in range(4):
        j = (i + 1) % 4
        F.append(([c[i], c[j], c[j + 4], c[i + 4]], uv, 0))
    F.append(([c[3], c[2], c[1], c[0]], uv, 0)); F.append(([c[4], c[5], c[6], c[7]], uv, 0))
    return F

# ------------------------------------------------------------------ terrain (a grassy valley, flat in the middle)
def hsh(ix, iy, k=0):
    random_state = (ix * 73856093) ^ (iy * 19349663) ^ (k * 83492791)
    return ((random_state * 2654435761) & 0xFFFFFFFF) / 0xFFFFFFFF

def hills(ix, iy):
    x, y = ix + 0.5, iy
    r = math.hypot(x * 0.8, y)
    if r < 22:
        return 0
    n = math.sin(x * 0.21 + 1.3) + math.sin(y * 0.17 + 0.5) + math.sin((x + y) * 0.11) + math.sin((x - y) * 0.07 + 2)
    return int(max(0, min(7, (r - 22) / 5 * (0.9 + 0.55 * n))))

GX0, GX1, GY0, GY1 = -40, 40, -40, 40
def build_terrain(name, hf):
    F = []
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for ix in range(GX0, GX1):
        for iy in range(GY0, GY1):
            H = hf(ix, iy)
            x0, x1, y0, y1 = ix, ix + 1, iy - .5, iy + .5
            topm = 0
            if abs(ix + 0.5) < 9 and abs(iy) < 4 and hsh(ix, iy, 9) < 0.28:
                topm = 2                                       # trampled dirt in the fighting area
            F.append(([(x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H)], uv, topm))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = ix + dx, iy + dy
                if not (GX0 <= nx < GX1 and GY0 <= ny < GY1):
                    continue
                Hn = hf(nx, ny)
                for z in range(Hn, H):
                    mi = 1 if z == H - 1 else (3 if z < H - 2 else 2)
                    if dx == 1:   q = [(x1, y0, z), (x1, y1, z), (x1, y1, z + 1), (x1, y0, z + 1)]
                    elif dx == -1: q = [(x0, y1, z), (x0, y0, z), (x0, y0, z + 1), (x0, y1, z + 1)]
                    elif dy == 1: q = [(x1, y1, z), (x0, y1, z), (x0, y1, z + 1), (x1, y1, z + 1)]
                    else:         q = [(x0, y0, z), (x1, y0, z), (x1, y0, z + 1), (x0, y0, z + 1)]
                    F.append((q, uv, mi))
    return make_obj(name, F, [M['grass_top'], M['grass_side'], M['dirt'], M['stone']])
build_terrain('terrain', hills)
B = 900
uvq = [(0, 0), (1, 0), (1, 1), (0, 1)]
ring = []
for (x0, x1, y0, y1) in [(-B, GX0, -B, B), (GX1, B, -B, B), (GX0, GX1, -B, GY0 - .5), (GX0, GX1, GY1 - .5, B)]:
    ring.append(([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], uvq, 0))
make_obj('far_ground', ring, [M['far']])

tree_cells = set()
def tree(ix, iy, hgt):
    base = hills(ix, iy)
    F = []
    for k in range(hgt):
        F += cube_faces(ix + .5, iy, base + k + .5, 1, mis=(1, 0, 1))
    top = base + hgt
    for dz, rad in ((-2, 2), (-1, 2), (0, 1), (1, 1)):
        for ax in range(-rad, rad + 1):
            for ay in range(-rad, rad + 1):
                if rad == 2 and abs(ax) == 2 and abs(ay) == 2 and hsh(ix + ax, iy + ay, dz) < 0.6: continue
                if rad == 1 and dz == 1 and abs(ax) == 1 and abs(ay) == 1: continue
                if ax == 0 and ay == 0 and dz < 0: continue
                F += cube_faces(ix + ax + .5, iy + ay, top + dz + .5, 1, mis=(2, 2, 2))
    make_obj(f'tree_{ix}_{iy}', F, [M['log'], M['log_top'], M['leaves']])
    for ax in range(-1, 2):
        for ay in range(-1, 2):
            tree_cells.add((ix + ax, iy + ay))
for (tx, ty, th) in [(-16, 12, 6), (-21, 8, 5), (-9, 17, 5), (8, 16, 6), (-2, 21, 6), (18, 11, 5), (24, 15, 6), (13, 19, 5),
                     (-26, 14, 6), (28, 6, 5), (-12, -22, 5), (10, -21, 6), (30, -12, 5), (-30, -10, 6)]:
    tree(tx, ty, th)
def tuft_faces(x, y, z, s=1.0):
    uv = [(0, 1), (0, 0), (1, 0), (1, 1)]
    a = 0.42 * s
    return [([(x - a, y - a, z + s), (x - a, y - a, z), (x + a, y + a, z), (x + a, y + a, z + s)], uv, 0),
            ([(x - a, y + a, z + s), (x - a, y + a, z), (x + a, y - a, z), (x + a, y - a, z + s)], uv, 0)]
F = []
for ix in range(-26, 27):
    for iy in range(-24, 25):
        if (ix, iy) in tree_cells or (abs(ix + .5) < 10 and abs(iy) < 3) or (abs(ix + .5) < 16 and -14 < iy < -2):
            continue
        if hsh(ix, iy, 11) > 0.18:
            continue
        F += tuft_faces(ix + .5 + (hsh(ix, iy, 5) - .5) * .3, iy + (hsh(ix, iy, 6) - .5) * .3, hills(ix, iy))
make_obj('plants', F, [M['tuft']])

cim = Image.open(TEX + 'clouds.png').convert('RGBA')
CS, CZ, CT = 6.0, 46.0, 2.2
def cl(i, j):
    p = cim.getpixel((i % 256, j % 256)); return p[3] > 0 and p[0] > 128
F = []
N = 56
for i in range(N):
    for j in range(N):
        if not cl(i, j): continue
        x0, y0 = (i - N / 2) * CS, (j - N / 2) * CS
        x1, y1, z0, z1 = x0 + CS, y0 + CS, CZ, CZ + CT
        F.append(([(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)], uvq, 0))
        F.append(([(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)], uvq, 0))
        if not cl(i + 1, j): F.append(([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], uvq, 0))
        if not cl(i - 1, j): F.append(([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], uvq, 0))
        if not cl(i, j + 1): F.append(([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], uvq, 0))
        if not cl(i, j - 1): F.append(([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], uvq, 0))
clouds = make_obj('clouds', F, [M['cloud']])
kloc(clouds, 1, (0, 0, 0)); kloc(clouds, END, (0, 9, 0))

# ------------------------------------------------------------------ sky, sun, lights (dusk)
SUN_VIS = Vector((0.15, 1.0, 0.13)).normalized()      # sun low behind the fighters, seen from the -Y side cameras
SUN_DIR = Vector((-0.55, -1.0, 0.42)).normalized()     # key light comes from the camera side, so both fighters are lit
w = bpy.data.worlds.new('World'); scn.world = w; w.use_nodes = True
nt = w.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
cr = ramp.color_ramp
cr.elements[0].position = 0.0; cr.elements[0].color = (1.0, 0.36, 0.07, 1)
cr.elements[1].position = 1.0; cr.elements[1].color = (0.015, 0.02, 0.10, 1)
for p, c in [(0.07, (0.95, 0.27, 0.16, 1)), (0.2, (0.5, 0.17, 0.33, 1)), (0.45, (0.12, 0.09, 0.32, 1))]:
    e = cr.elements.new(p); e.color = c
dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; dot.inputs[1].default_value = SUN_VIS
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 5
mx0 = nt.nodes.new('ShaderNodeMath'); mx0.operation = 'MAXIMUM'; mx0.inputs[1].default_value = 0
mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs[7].default_value = (1.0, 0.55, 0.12, 1)
gs = nt.nodes.new('ShaderNodeMath'); gs.operation = 'MULTIPLY'; gs.inputs[1].default_value = 0.75
bg = nt.nodes.new('ShaderNodeBackground')
lp = nt.nodes.new('ShaderNodeLightPath'); mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs[3].default_value = 2.1; mr.inputs[4].default_value = 0.62
nt.links.new(lp.outputs['Is Camera Ray'], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs['Strength'])
ow = nt.nodes.new('ShaderNodeOutputWorld')
L = nt.links.new
L(tc.outputs['Generated'], sep.inputs[0]); L(sep.outputs[2], ramp.inputs[0])
L(tc.outputs['Generated'], dot.inputs[0]); L(dot.outputs['Value'], mx0.inputs[0]); L(mx0.outputs[0], pw.inputs[0])
L(pw.outputs[0], gs.inputs[0]); L(gs.outputs[0], mix.inputs[0]); L(ramp.outputs[0], mix.inputs[6])
L(mix.outputs[2], bg.inputs[0]); L(bg.outputs[0], ow.inputs[0])
sd = bpy.data.lights.new('Sun', 'SUN'); sd.energy = 4.2; sd.color = (1.0, 0.62, 0.36); sd.angle = R(3)
sun = bpy.data.objects.new('Sun', sd); col.objects.link(sun)
sun.rotation_euler = SUN_DIR.to_track_quat('Z', 'Y').to_euler()
rd = bpy.data.lights.new('Rim', 'SUN'); rd.energy = 2.5; rd.color = (1.0, 0.45, 0.2); rd.angle = R(4)
rim = bpy.data.objects.new('Rim', rd); col.objects.link(rim)
rim.rotation_euler = Vector((0.1, 1.0, 0.25)).normalized().to_track_quat('Z', 'Y').to_euler()
hs = 46
sunq = make_obj('sun_disc', [([(-hs, hs, 0), (-hs, -hs, 0), (hs, -hs, 0), (hs, hs, 0)], [(0, 1), (0, 0), (1, 0), (1, 1)], 0)], [M['sun']])
sunq.location = SUN_VIS * 420
sunq.rotation_euler = (-SUN_VIS).to_track_quat('-Z', 'Y').to_euler()
sunq.color = (0, 0, 0, 1)
for a in ('visible_diffuse', 'visible_glossy', 'visible_shadow'):
    setattr(sunq, a, False)

def point_light(name, rgb, radius=0.4):
    d = bpy.data.lights.new(name, 'POINT'); d.color = rgb; d.energy = 0; d.shadow_soft_size = radius
    o = bpy.data.objects.new(name, d); col.objects.link(o)
    return o
def klight(o, f, e, loc=None):
    o.data.energy = e; o.data.keyframe_insert('energy', frame=f)
    if loc is not None:
        kloc(o, f, loc)

# ------------------------------------------------------------------ camera-facing sprites
proxy = empty('cam_proxy')
quad = [([(-.5, .5, 0), (-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0)], [(0, 1), (0, 0), (1, 0), (1, 1)], 0)]
def nolight(o):
    for a in ('visible_diffuse', 'visible_glossy', 'visible_shadow'):
        setattr(o, a, False)
_sp = [0]
def sprite(mat, nfr, f0, life, p0, p1, s0, s1, alpha=1.0, parent=None):
    _sp[0] += 1
    o = make_obj(f'sp_{mat}_{_sp[0]}', quad, [M[mat]], parent)
    c = o.constraints.new('COPY_ROTATION'); c.target = proxy
    nolight(o)
    f0 = int(f0); life = max(2, int(life))
    kscale(o, 1, 0.0001); kscale(o, f0 - 1, 0.0001); kscale(o, f0, s0); kscale(o, f0 + life - 1, s1); kscale(o, f0 + life, 0.0001)
    kloc(o, f0, p0); kloc(o, f0 + life, p1)
    for f in range(f0, f0 + life):
        idx = min(nfr - 1, int((f - f0) / life * nfr))
        a = alpha if nfr > 1 else alpha * (1 - (f - f0) / life) ** 1.5
        o.color = (idx / nfr, 0, 0, a)
        o.keyframe_insert('color', frame=f)
    return o
def flash(f, p, s=3.0, life=6, mat='flash'):
    return sprite(mat, 1, f, life, p, p, s * 0.5, s * 0.85)
def smoke_burst(f, c, n, rad, mat='smoke', up=2.0, size=(1.0, 1.8), life=(26, 44), spread=(1, 1, 0.5)):
    for i in range(n):
        d = Vector((random.uniform(-1, 1) * spread[0], random.uniform(-1, 1) * spread[1], random.uniform(0, 1) * spread[2]))
        p0 = Vector(c) + d * rad
        out = d.normalized() if d.length > 0 else Vector((0, 0, 1))
        sprite(mat, 12, f + random.randint(0, 5), random.randint(*life), p0, p0 + out * rad * 0.7 + Vector((0, 0, up * random.uniform(0.5, 1))),
               random.uniform(*size), random.uniform(size[1], size[1] * 1.7), 0.92)
def fire_burst(f, c, n, rad, life=(14, 22), size=(1.2, 2.2)):
    for i in range(n):
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.3, 1))).normalized() * random.uniform(0.1, rad)
        p0 = Vector(c) + d
        sprite('fire', 16, f + random.randint(0, 4), random.randint(*life), p0, p0 + d * 0.6 + Vector((0, 0, 0.5)), random.uniform(*size), random.uniform(size[1], size[1] * 1.6))

# ------------------------------------------------------------------ physics bits (sparks, fragments, droplets)
G = 24.0
def ballistic(o, p, v, f0, life, floor=0.0, s=0.2, spin=14, fade=True, bounce=0.3):
    p = Vector(p); v = Vector(v)
    rot = Vector((random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6)))
    av = Vector([random.uniform(-spin, spin) for _ in range(3)])
    kscale(o, 1, 0.0001); kscale(o, f0 - 1, 0.0001); kscale(o, f0, 1)
    rest = False
    for f in range(f0, min(END, f0 + life) + 1):
        o.location = p; o.rotation_euler = rot
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        if rest: break
        for _ in range(2):
            dt = 1 / 60
            v.z -= G * dt; p = p + v * dt; rot = rot + av * dt
            if p.z < floor + s / 2:
                p.z = floor + s / 2
                v.z = -v.z * bounce; v.x *= 0.5; v.y *= 0.5; av *= 0.4
                if v.length < 0.8: rest = True; v = Vector((0, 0, 0)); av = Vector((0, 0, 0))
    if fade:
        fe = min(END, f0 + life)
        kscale(o, max(f0 + 1, fe - 6), 1); kscale(o, fe, 0.0001)
_spk = [None]
def sparks(f, c, n=14, speed=7, mat='spark', size=0.06, life=10, grav=True):
    for i in range(n):
        o = make_obj(f'spark_{f}_{i}', box_faces(0, 0, 0, size, size, size * 2.6), [M[mat]])
        nolight(o)
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.4, 1))).normalized()
        ballistic(o, c, d * speed * random.uniform(0.5, 1.2), f, random.randint(life - 3, life + 3), floor=-5, s=size, spin=30)
def frag(name, mat, s, quadrant=True):
    q = random.choice([(0, 0, .5, .5), (.5, 0, 1, .5), (0, .5, .5, 1), (.5, .5, 1, 1)]) if quadrant else (0, 0, 1, 1)
    return make_obj(name, cube_faces(0, 0, 0, s, q), [M[mat]])
def debris(f, c, n, rad=0.6, up=(4, 9), out=(1.5, 5), mats=('dirt', 'dirt', 'grass_top', 'stone'), size=(0.18, 0.34), life=45, bias=None):
    for i in range(n):
        ang = random.uniform(0, 2 * math.pi)
        d = Vector((math.cos(ang), math.sin(ang), 0))
        if bias is not None:
            d = (d + Vector(bias)).normalized()
        p = Vector(c) + d * random.uniform(0, rad)
        v = d * random.uniform(*out) + Vector((0, 0, random.uniform(*up)))
        s = random.uniform(*size)
        o = frag(f'deb_{f}_{i}', random.choice(mats), s)
        ballistic(o, p, v, f + random.randint(0, 2), life, s=s)
def dust_ring(f, c, n=10, rad=0.9):
    for i in range(n):
        a = i / n * 2 * math.pi + random.uniform(-.2, .2)
        d = Vector((math.cos(a), math.sin(a), 0))
        p0 = Vector(c) + d * 0.3 + Vector((0, 0, 0.15))
        sprite('smoke', 12, f + random.randint(0, 2), random.randint(14, 22), p0, p0 + d * rad * 1.6 + Vector((0, 0, 0.35)), 0.5, 1.1, 0.7)

# ------------------------------------------------------------------ fighters
class Fighter:
    def __init__(s, name, skin, rotz):
        sm = [M[skin]]
        s.name = name; s.rotz = rotz; s.last_rz = rotz; s.last_lean = 0
        s.root = empty(name + '_root'); s.root.scale = (0.94,) * 3
        s.hips = empty(name + '_hips', s.root, (0, 0, 12 * PX))
        s.torso = make_obj(name + '_torso', mc_box(-4, -2, 0, 8, 12, 4, 16, 16, 64, 64), sm, s.hips)
        s.head = make_obj(name + '_head', mc_box(-4, -4, 0, 8, 8, 8, 0, 0, 64, 64), sm, s.torso, (0, 0, 12 * PX))
        def limb(n, parent, pivot, u, v, top_first, lower_caps):
            up = make_obj(n, mc_box(-2, -2, -4 if top_first else -6, 4, 12, 4, u, v, 64, 64, rows=(0, 6), top_src='top', bot_src=lower_caps),
                          sm, parent, [c * PX for c in pivot])
            lo = make_obj(n + '_lo', mc_box(-2, -2, -6, 4, 12, 4, u, v, 64, 64, rows=(6, 12), top_src=lower_caps, bot_src='bottom'),
                          sm, up, (0, 0, (-4 if top_first else -6) * PX))
            return up, lo
        s.armR, s.foreR = limb(name + '_armR', s.torso, (-6, 0, 10), 40, 16, True, 'bottom')
        s.armL, s.foreL = limb(name + '_armL', s.torso, (6, 0, 10), 32, 48, True, 'bottom')
        s.legR, s.shinR = limb(name + '_legR', s.hips, (-2, 0, 0), 0, 16, False, 'top')
        s.legL, s.shinL = limb(name + '_legL', s.hips, (2, 0, 0), 16, 48, False, 'top')
        s.armR.rotation_mode = 'ZYX'; s.armL.rotation_mode = 'ZYX'
        s.handR = empty(name + '_handR', s.foreR, (0, -0.5 * PX, -5.5 * PX))
        s.handL = empty(name + '_handL', s.foreL, (0, -0.5 * PX, -5.5 * PX))
        s.mouth = empty(name + '_mouth', s.head, (0, -4.6 * PX, 2.0 * PX))
        s.chest = empty(name + '_chest', s.torso, (0, -2.5 * PX, 8 * PX))
    def P(s, f, **k):
        """aR/aL=(fwd,out,twist) fR/fL=bend lR/lL=(fwd,out) sR/sL=bend to=(lean,side,twist) hd=(down,tilt,turn)
        hp=(dz,lean[,side,twist]) root=(x,y,z[,rotz])"""
        if 'aR' in k: a = k['aR']; krot(s.armR, f, (-a[0], a[1], a[2]))
        if 'aL' in k: a = k['aL']; krot(s.armL, f, (-a[0], -a[1], a[2]))
        if 'fR' in k: krot(s.foreR, f, (-k['fR'], 0, 0))
        if 'fL' in k: krot(s.foreL, f, (-k['fL'], 0, 0))
        if 'lR' in k: a = k['lR']; krot(s.legR, f, (-a[0], a[1], 0))
        if 'lL' in k: a = k['lL']; krot(s.legL, f, (-a[0], -a[1], 0))
        if 'sR' in k: krot(s.shinR, f, (k['sR'], 0, 0))
        if 'sL' in k: krot(s.shinL, f, (k['sL'], 0, 0))
        if 'to' in k: krot(s.torso, f, k['to'])
        if 'hd' in k: krot(s.head, f, k['hd'])
        if 'hp' in k:
            a = k['hp']; dz = a[0]
            if dz == 'auto':
                lr, ll = k.get('lR', (0, 0)), k.get('lL', (0, 0))
                dz = -min(leg_drop(lr[0], k.get('sR', 0)), leg_drop(ll[0], k.get('sL', 0)))
            lean = a[1]
            if abs(lean) < 90:                        # keep flips from unwinding
                lean = lean + 360 * round((s.last_lean - lean) / 360)
            s.last_lean = lean
            kloc(s.hips, f, (0, 0, 12 * PX + dz))
            krot(s.hips, f, (lean, a[2] if len(a) > 2 else 0, a[3] if len(a) > 3 else 0))
        if 'root' in k:
            a = k['root']
            if len(a) > 3:
                rz = a[3]
            else:                                    # same facing, but the nearest turn to the last one (no unwinding spins)
                rz = s.rotz + 360 * round((s.last_rz - s.rotz) / 360)
            s.last_rz = rz
            kloc(s.root, f, a[:3]); krot(s.root, f, (0, 0, rz))
    def pose(s, f, base, **k):
        d = dict(POSES[base]); d.update(k); s.P(f, **d)

def leg_drop(th, sh):
    return (12 - (6 * math.cos(R(th)) + 6 * math.cos(R(sh - th)))) * PX

POSES = {
    'rest':   dict(aR=(0, 4, 0), aL=(0, 4, 0), fR=6, fL=6, lR=(0, 0), lL=(0, 0), sR=0, sL=0, to=(0, 0, 0), hd=(0, 0, 0), hp=(0, 0)),
    'stance': dict(aR=(55, 22, 0), aL=(35, 26, 0), fR=95, fL=80, lR=(24, 8), lL=(-18, 8), sR=34, sL=10, to=(14, 0, -12), hd=(-10, 0, 12), hp=('auto', 0)),
    'crouch': dict(aR=(40, 30, 0), aL=(30, 30, 0), fR=70, fL=60, lR=(70, 12), lL=(20, 12), sR=110, sL=80, to=(30, 0, 0), hd=(-22, 0, 0), hp=('auto', 0)),
    'sign':   dict(aR=(62, -32, 0), aL=(62, -32, 0), fR=92, fL=92, lR=(16, 10), lL=(-10, 10), sR=22, sL=8, to=(6, 0, 0), hd=(6, 0, 0), hp=('auto', 0)),
    'run':    dict(aR=(-70, 14, 0), aL=(-70, 14, 0), fR=20, fL=20, to=(38, 0, 0), hd=(-30, 0, 0)),
    'guard':  dict(aR=(85, -34, 0), aL=(95, -28, 0), fR=112, fL=118, lR=(26, 8), lL=(-20, 8), sR=36, sL=12, to=(18, 0, 0), hd=(-14, 0, 0), hp=('auto', 0)),
    'tuck':   dict(aR=(60, 20, 0), aL=(60, 20, 0), fR=90, fL=90, lR=(100, 10), lL=(100, 10), sR=130, sL=130, to=(30, 0, 0), hd=(-20, 0, 0), hp=(0, 0)),
}
SIGNS = {   # small differences in how the hands meet, one per seal
    'tiger':   dict(aR=(70, -34, 0), aL=(70, -34, 0), fR=100, fL=100, hd=(4, 0, 0)),
    'serpent': dict(aR=(56, -30, 30), aL=(60, -30, -30), fR=86, fL=86, hd=(8, 0, 0)),
    'dog':     dict(aR=(50, -26, 0), aL=(68, -34, 0), fR=80, fL=108, hd=(10, 0, 0)),
    'ram':     dict(aR=(76, -36, 0), aL=(74, -36, 0), fR=112, fL=112, hd=(2, 0, 0)),
    'horse':   dict(aR=(62, -26, -40), aL=(62, -26, 40), fR=88, fL=88, hd=(6, 0, 0)),
    'bird':    dict(aR=(82, -30, 20), aL=(82, -30, -20), fR=118, fL=118, hd=(0, 0, 0)),
    'boar':    dict(aR=(46, -36, 0), aL=(46, -36, 0), fR=72, fL=72, hd=(10, 0, 0)),
    'monkey':  dict(aR=(58, -28, 0), aL=(66, -30, 0), fR=88, fL=94, hd=(6, 0, 0)),
    'ox':      dict(aR=(52, -30, 10), aL=(72, -32, -10), fR=84, fL=100, hd=(8, 0, 0)),
    'hare':    dict(aR=(56, -22, 0), aL=(76, -34, 0), fR=68, fL=106, hd=(6, 0, 0)),
}
S = Fighter('shinobi', 'shinobi', 90)
A = Fighter('akatsuki', 'akatsuki', -90)

# red eyes for the akatsuki fighter (on when he means it)
eyesA = make_obj('akatsuki_eyes', box_faces(-2.5 * PX, -4.06 * PX, 3.5 * PX, 1.0 * PX, 0.1 * PX, 1.0 * PX) +
                 box_faces(2.5 * PX, -4.06 * PX, 3.5 * PX, 1.0 * PX, 0.1 * PX, 1.0 * PX), [M['eye_red']], A.head)
kscale(eyesA, 1, 0.0001)

# ------------------------------------------------------------------ weapons (pixel items, one voxel thick)
def vox(name, grid, pal, grip, parent, scale=1.0):
    F = []; mats = []; keys = {}
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == '.': continue
            if ch not in keys:
                keys[ch] = len(mats); mats.append(pal[ch])
            F += box_faces((c - grip[0]) * PX * scale, 0, -(r - grip[1]) * PX * scale, PX * scale, PX * scale * 1.2, PX * scale, keys[ch])
    o = make_obj(name, F, mats, parent)
    return o
KUNAI = ["..rr..", ".r..r.", "..rr..", "..hH..", "..Hh..", "..hH..", "..Hh..", ".gggg.", "bbbbbb", ".bBBb.", ".bBBb.", "..bB..", "..bB..", "...b.."]
KARAMBIT = [".rr.....", "r..r....", ".rr.....", ".hh.....", ".hh.....", ".hh.....", ".hk.....", "..bb....", "..bbe...", "...bbe..",
            "....bbe.", ".....be.", "......e.", ".....ee.", "....e..."]
pal_k = {'r': plain('k_ring', (150, 152, 158), 0.3, 1.0), 'h': plain('k_wrap', (160, 128, 84)), 'H': plain('k_wrap2', (96, 72, 44)),
         'g': plain('k_guard', (60, 60, 66), 0.4, 1.0), 'b': plain('k_blade', (70, 72, 80), 0.25, 1.0), 'B': plain('k_edge', (190, 196, 206), 0.15, 1.0)}
pal_c = {'r': plain('c_ring', (40, 40, 44), 0.3, 1.0), 'h': plain('c_grip', (20, 18, 22)), 'k': plain('c_bolt', (200, 30, 36), 0.5, 0.0, 0.5),
         'b': plain('c_blade', (58, 60, 68), 0.25, 1.0), 'e': plain('c_edge', (210, 60, 70), 0.2, 1.0, 0.6)}
kunai = vox('kunai', KUNAI, pal_k, (2.5, 4.5), S.handR, 1.15)
kunai.rotation_euler = (R(-75), 0, 0)
karam = vox('karambit', KARAMBIT, pal_c, (1.5, 4.5), A.handR, 1.15)
karam.rotation_euler = (R(-70), 0, 0)
def weapon_off(o, f): hide(o, f)
def weapon_on(o, f): show(o, f)
kscale(kunai, 1, 1); kscale(karam, 1, 0.0001)

# chakra glows at the hands
def hand_glow(F, f, mat, s=0.5, life=6):
    o = make_obj(f'glow_{F.name}_{f}', quad, [M[mat]], F.handR)
    o.location = (6 * PX, 0, -1 * PX)   # between the two hands, which meet inward of the right hand
    c = o.constraints.new('COPY_ROTATION'); c.target = proxy
    nolight(o)
    kscale(o, 1, 0.0001); kscale(o, f - 1, 0.0001); kscale(o, f, s * 1.6); kscale(o, f + 2, s); kscale(o, f + life, 0.0001)
    o.color = (0, 0, 0, 1); o.keyframe_insert('color', frame=f)
    return o
def signs(F, f0, names, gap, mat):
    f = f0
    for n in names:
        F.pose(f - 2, 'sign')
        F.P(f, **SIGNS[n])
        F.P(f + gap - 2, **SIGNS[n])
        hand_glow(F, f, mat)
        sfx(f, 'random_pop', 0.35)
        f += gap
    return f

# ------------------------------------------------------------------ jutsu builders
def catmull(pts, u):
    n = len(pts) - 1
    u = max(0.0, min(0.99999, u)) * n
    i = int(u); t = u - i
    p0 = Vector(pts[max(0, i - 1)]); p1 = Vector(pts[i]); p2 = Vector(pts[min(n, i + 1)]); p3 = Vector(pts[min(n, i + 2)])
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t)

def dragon(name, pts, f0, f1, fend, mat, hi, nseg=26, s0=1.0, s1=0.34, gap=0.034, burst='water', burst_dir=(0, 0, 1)):
    """a blocky dragon whose body follows pts; the head reaches the end at f1; from f1 to fend it bursts head to tail"""
    segs = []
    for i in range(nseg):
        sz = s0 * (1 - i / nseg) + s1 * i / nseg
        if i == 0:
            Fh = box_faces(0, 0, 0, sz * 1.25, sz * 1.05, sz * 1.0) + box_faces(0, 0.62 * sz, -0.18 * sz, sz * 0.8, sz * 0.5, sz * 0.45)   # head + snout
            o = make_obj(f'{name}_head', Fh, [M[mat]])
            ey = make_obj(f'{name}_eyes', box_faces(0.36 * sz, 0.2 * sz, 0.32 * sz, 0.2 * sz, 0.2 * sz, 0.16 * sz) +
                          box_faces(-0.36 * sz, 0.2 * sz, 0.32 * sz, 0.2 * sz, 0.2 * sz, 0.16 * sz), [M[hi]], o)
            for sx in (-1, 1):
                make_obj(f'{name}_horn{sx}', prism((sx * 0.3 * sz, -0.1 * sz, 0.5 * sz), (sx * 0.55 * sz, -0.75 * sz, 1.0 * sz), 0.12 * sz), [M[hi]], o)
        else:
            o = make_obj(f'{name}_{i}', cube_faces(0, 0, 0, sz), [M[mat] if i % 4 else M[hi]])
        nolight(o) if mat == 'firecube' else None
        segs.append((o, sz))
    L = 300
    tab = [catmull(pts, k / L) for k in range(L + 1)]
    acc = [0.0]
    for k in range(L):
        acc.append(acc[-1] + (tab[k + 1] - tab[k]).length)
    tot = acc[-1]
    def at(sdist):
        sdist = max(0, min(tot, sdist))
        lo, hi_ = 0, L
        while hi_ - lo > 1:
            m = (lo + hi_) // 2
            if acc[m] < sdist: lo = m
            else: hi_ = m
        return tab[lo], (tab[min(L, lo + 1)] - tab[lo])
    spacing = gap * tot
    for i, (o, sz) in enumerate(segs):
        kscale(o, 1, 0.0001); kscale(o, f0 - 1, 0.0001)
        prev = None
        for f in range(f0, f1 + 1):
            u = (f - f0) / (f1 - f0)
            u = u * (2 - u) * 0.55 + u * 0.45            # eases in quickly, keeps speed at the end
            d = u * tot - i * spacing
            p, t = at(d)
            wob = math.sin(f * 0.6 + i * 0.7) * 0.12 * (1 - i / nseg)
            o.location = p + Vector((0, wob, wob * 0.5))
            e = t.normalized().to_track_quat('Y', 'Z').to_euler() if t.length > 1e-6 else Euler()
            if prev: e.make_compatible(prev)
            prev = e.copy()
            o.rotation_euler = e
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
            kscale(o, f, 0.0001 if d < 0 else (1.0 + (0.25 if i == 0 else 0.0)))
        # burst, head first
        fb = f1 + int(i * (fend - f1) / nseg)
        kscale(o, fb, 1.0); kscale(o, fb + 2, 0.0001)
        if i % 2 == 0:
            p = Vector(o.location)
            for j in range(3 if burst == 'water' else 2):
                b = make_obj(f'{name}_drop_{i}_{j}', cube_faces(0, 0, 0, random.uniform(0.12, 0.26)), [M[mat]])
                if mat == 'firecube': nolight(b)
                v = Vector((random.uniform(-3, 3), random.uniform(-3, 3), random.uniform(2, 7))) + Vector(burst_dir) * 2
                ballistic(b, p, v, fb + 1, 30, s=0.2, bounce=0.1)
            if burst == 'water':
                sprite('steam', 12, fb, random.randint(20, 30), p, p + Vector((0, 0, 1.2)), 0.8, 1.6, 0.75)
            else:
                sprite('fire', 16, fb, random.randint(8, 12), p, p + Vector((0, 0, 0.5)), 0.6, 1.0)
    return segs, at, tot, spacing

def fireball(f0, f1, p0, p1, r=0.9):
    """a ball of fire blocks with a flame trail that flies from p0 to p1"""
    core = empty(f'fireball_{f0}')
    F = []
    for i in range(60):
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        if d.length > 1: continue
        F += cube_faces(*(d * r * 0.8), random.uniform(0.18, 0.34))
    o = make_obj(f'fireball_cubes_{f0}', F, [M['firecube']], core); nolight(o)
    c2 = make_obj(f'fireball_core_{f0}', cube_faces(0, 0, 0, r * 1.1), [M['firecore']], core); nolight(c2)
    kscale(core, 1, 0.0001); kscale(core, f0 - 1, 0.0001); kscale(core, f0, 0.2); kscale(core, f0 + 4, 1.0); kscale(core, f1, 1.25); kscale(core, f1 + 1, 0.0001)
    for f in range(f0, f1 + 1):
        u = (f - f0) / (f1 - f0)
        core.location = Vector(p0).lerp(Vector(p1), u)
        core.keyframe_insert('location', frame=f)
        krot(core, f, (f * 23, f * 17, f * 31))
        if (f - f0) % 1 == 0:
            p = Vector(core.location) + Vector((random.uniform(-.3, .3), random.uniform(-.3, .3), random.uniform(-.3, .3)))
            sprite('fire', 16, f, random.randint(8, 12), p, p + Vector((0, 0, 0.6)), r * 1.1, r * 1.5)
    lt = point_light(f'fireball_light_{f0}', (1.0, 0.45, 0.12), 0.6)
    klight(lt, f0 - 1, 0, p0); klight(lt, f0, 900, p0); klight(lt, f1, 1400, p1); klight(lt, f1 + 6, 3000, p1); klight(lt, f1 + 22, 0, p1)
    return core

_bolt_meshes = []
def bolt_mesh(k):
    rnd = random.Random(100 + k)
    pts = [Vector((0, 0, 0))]
    n = 7
    for i in range(1, n + 1):
        pts.append(Vector((rnd.uniform(-.16, .16), rnd.uniform(-.16, .16), i / n)))
    pts[-1] = Vector((0, 0, 1))
    F = []
    for i in range(n):
        F += prism(pts[i], pts[i + 1], 0.035)
    # a fork
    j = rnd.randint(2, 4)
    F += prism(pts[j], pts[j] + Vector((rnd.uniform(-.3, .3), rnd.uniform(-.3, .3), 0.25)), 0.025)
    me = make_obj(f'boltmesh_{k}', F, [M['bolt']]).data
    bpy.data.objects.remove(bpy.data.objects[f'boltmesh_{k}'])
    return me
for k in range(12):
    _bolt_meshes.append(bolt_mesh(k))
_nb = [0]
def bolts(f0, f1, ends, count=3, glow=True):
    """flickering lightning: every frame `count` bolts between points that ends(f) returns as (a, b) pairs"""
    prefs = bpy.context.preferences.edit
    prefs.keyframe_new_interpolation_type = 'CONSTANT'
    objs = []
    for c in range(count):
        _nb[0] += 1
        o = bpy.data.objects.new(f'bolt_{_nb[0]}', _bolt_meshes[c % 12]); col.objects.link(o); nolight(o)
        objs.append(o)
        kscale(o, 1, 0.0001); kscale(o, f0 - 1, 0.0001)
    for f in range(f0, f1 + 1):
        pairs = ends(f)
        for c, o in enumerate(objs):
            if c >= len(pairs) or random.random() < 0.18:
                kscale(o, f, 0.0001); continue
            a, b = (Vector(pairs[c][0]), Vector(pairs[c][1]))
            o.data = _bolt_meshes[random.randrange(12)] if False else o.data
            d = b - a
            o.location = a; o.keyframe_insert('location', frame=f)
            o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.rotation_euler.rotate_axis('Z', random.uniform(0, 6.28))
            o.keyframe_insert('rotation_euler', frame=f)
            sc = random.uniform(0.8, 1.6)
            o.scale = (sc, sc, max(0.05, d.length)); o.keyframe_insert('scale', frame=f)
    for o in objs:
        kscale(o, f1 + 1, 0.0001)
    prefs.keyframe_new_interpolation_type = 'BEZIER'
    return objs

def hand_pos(F, f, hand='R'):
    scn.frame_set(f)
    return (F.handR if hand == 'R' else F.handL).matrix_world.translation.copy()

def earth_wall(f0, x, width=5, height=3, name='wall'):
    blocks = {}
    for j in range(width):
        for k in range(height):
            b = make_obj(f'{name}_{j}_{k}', cube_faces(0, 0, 0, 1, mis=(0, 0, 0)), [M['stone'] if (j + k) % 3 else M['cobble']])
            y = j - (width - 1) / 2
            c = Vector((x, y, k + .5))
            t = f0 + abs(y) * 1 + k * 1.5
            t = int(t)
            kloc(b, 1, c - Vector((0, 0, height + 1))); kloc(b, t, c - Vector((0, 0, height + 0.6)))
            kloc(b, t + 4, c + Vector((0, 0, 0.12))); kloc(b, t + 6, c)
            blocks[(j, k)] = (b, c)
    for j in range(width):
        y = j - (width - 1) / 2
        dust_ring(f0 + int(abs(y)), (x, y, 0), 4, 0.8)
    debris(f0 + 1, (x, 0, 0.1), 16, rad=2.4, up=(3, 7), out=(1, 3), mats=('dirt', 'stone', 'grass_top'))
    return blocks

def shatter(blocks, f, center, push=(-1, 0, 0)):
    for (j, k), (b, c) in blocks.items():
        kscale(b, f - 1, 1.0); kscale(b, f, 0.0001)
        for sx in (-.25, .25):
            for sy in (-.25, .25):
                for sz in (-.25, .25):
                    if random.random() < 0.35: continue
                    p = c + Vector((sx, sy, sz))
                    d = (p - Vector(center)); d.z *= 0.5
                    v = d.normalized() * random.uniform(4, 10) + Vector(push) * random.uniform(2, 6) + Vector((0, 0, random.uniform(2, 7)))
                    s = random.choice([0.5, 0.4, 0.3])
                    o = frag(f'shard_{f}_{j}_{k}_{sx}{sy}{sz}', 'stone' if random.random() < .6 else 'cobble', s)
                    ballistic(o, p, v, f, 60, s=s)

def spikes(f0, xs, y=0.0, hgt=2.6, name='spike'):
    out = []
    for i, x in enumerate(xs):
        f = f0 + i * 2
        o = make_obj(f'{name}_{i}', box_faces(0, 0, 0, 0.8, 0.8, 1.0) + box_faces(0, 0, 0.75, 0.5, 0.5, 0.5) + box_faces(0, 0, 1.15, 0.25, 0.25, 0.3),
                     [M['stone']])
        o.rotation_euler = (R(random.uniform(-14, 14)), R(random.uniform(-14, 14)), R(random.uniform(0, 90)))
        kloc(o, 1, (x, y, -2.5)); kloc(o, f - 1, (x, y, -2.5)); kloc(o, f + 2, (x, y, 0.5 * hgt / 2 + 0.25)); kloc(o, f + 4, (x, y, 0.5 * hgt / 2))
        kscale(o, f - 1, (1, 1, hgt / 2)); kscale(o, f + 2, (1, 1, hgt / 1.6)); kscale(o, f + 4, (1, 1, hgt / 2))
        kloc(o, 300, (x, y, 0.5 * hgt / 2)); kloc(o, 312, (x, y, -2.8))       # sink back before the summons
        debris(f, (x, y, 0.1), 6, rad=0.4, up=(4, 8), out=(1, 3))
        dust_ring(f, (x, y, 0), 6, 0.7)
        sfx(f, f'dig_stone{i % 4 + 1}', 0.9)
        out.append(o)
    return out

def crack_web(f, c, n=9, length=2.4, name='crack'):
    F = []
    for i in range(n):
        a = i / n * 2 * math.pi + random.uniform(-.25, .25)
        p = Vector(c) + Vector((0, 0, 0.012))
        for k in range(4):
            a += random.uniform(-.5, .5)
            q = p + Vector((math.cos(a), math.sin(a), 0)) * length / 4 * random.uniform(0.7, 1.2)
            d = (q - p); nrm = Vector((-d.y, d.x, 0)).normalized() * 0.05 * (1 - k / 5)
            F.append(([p - nrm, q - nrm * 0.6, q + nrm * 0.6, p + nrm], uvq, 0))
            p = q
    o = make_obj(f'{name}_{f}', F, [M['crack']])
    kscale(o, 1, 0.0001); kscale(o, f - 1, 0.0001); kscale(o, f, (0.3, 0.3, 1)); kscale(o, f + 3, (1, 1, 1))
    return o

# ------------------------------------------------------------------ summons
def creature_part(name, parent, faces, mats, loc=(0, 0, 0)):
    return make_obj(name, faces, mats, parent, loc)
def toad(x, rotz):
    root = empty('toad_root'); root.location = (x, 0, 0); root.rotation_euler = (0, 0, R(rotz))
    body = empty('toad_body', root, (0, 0, 0))
    T = [M['toad'], M['toad_belly'], M['toad_spot'], M['eye_y'], M['black'], M['mouth']]
    F = box_faces(0, 0, 2.0, 4.4, 4.6, 2.6, 0) + box_faces(0, -2.36, 1.5, 3.6, 0.2, 1.5, 1)          # body + pale chin/belly front
    for (sx, sy, sz) in ((-1.2, 0.8, 3.33), (1.1, 1.6, 3.33), (0.2, 0.2, 3.33), (-1.6, -0.9, 3.33), (1.5, -0.4, 3.33)):
        F += box_faces(sx, sy, sz, 0.7, 0.7, 0.08, 2)                                                   # orange spots on the back
    F += box_faces(0, -2.31, 2.45, 3.8, 0.1, 0.18, 5)                                                   # mouth line
    creature_part('toad_mesh', body, F, T)
    eyes = []
    for sx in (-1, 1):
        e = creature_part(f'toad_eye{sx}', body, box_faces(0, 0, 0, 1.1, 1.1, 1.0, 3) + box_faces(0, -0.5, 0.0, 0.5, 0.15, 0.7, 4), T, (sx * 1.35, -1.55, 3.55))
        eyes.append(e)
    legs = []
    for sx in (-1, 1):
        legs.append(creature_part(f'toad_back{sx}', body, box_faces(0, 0, 0, 1.3, 2.6, 1.6, 0) + box_faces(0, -1.0, -0.7, 1.4, 1.4, 0.3, 0), T, (sx * 2.6, 1.0, 0.9)))
        legs.append(creature_part(f'toad_front{sx}', body, box_faces(0, 0, 0, 0.8, 0.8, 1.6, 0) + box_faces(0, -0.4, -0.7, 1.1, 1.3, 0.25, 0), T, (sx * 1.7, -1.7, 0.8)))
    # a pipe-free, scroll-free toad: a red sash so it reads as a ninja summon
    creature_part('toad_sash', body, box_faces(0, 0.3, 2.15, 4.5, 0.5, 2.7, 2), T)
    return root, body, eyes, legs
def wolf(x, rotz):
    root = empty('wolf_root'); root.location = (x, 0, 0); root.rotation_euler = (0, 0, R(rotz))
    body = empty('wolf_body', root, (0, 0, 0))
    T = [M['wolf'], M['wolf_ember'], M['eye_y'], M['black'], M['white']]
    F = box_faces(0, 0.4, 2.5, 2.0, 4.4, 1.9, 0) + box_faces(0, -1.4, 2.7, 2.3, 1.4, 2.2, 0)          # body + shoulders/mane
    for k in range(5):
        F += box_faces(0, -0.9 + k * 0.8, 3.47, 0.6, 0.35, 0.06, 1)                                    # ember stripes on the back
        F += box_faces(1.01, -0.9 + k * 0.8, 2.6, 0.04, 0.3, 0.9, 1); F += box_faces(-1.01, -0.9 + k * 0.8, 2.6, 0.04, 0.3, 0.9, 1)
    creature_part('wolf_mesh', body, F, T)
    head = creature_part('wolf_head', body, box_faces(0, 0, 0, 1.6, 1.4, 1.4, 0) + box_faces(0, -1.0, -0.25, 0.9, 0.9, 0.7, 0) +
                         box_faces(0, -1.46, -0.05, 0.3, 0.06, 0.25, 3) +
                         box_faces(-0.55, 0.1, 0.9, 0.4, 0.3, 0.5, 0) + box_faces(0.55, 0.1, 0.9, 0.4, 0.3, 0.5, 0) +
                         box_faces(-0.45, -0.71, 0.2, 0.35, 0.04, 0.18, 2) + box_faces(0.45, -0.71, 0.2, 0.35, 0.04, 0.18, 2) +
                         box_faces(0, -1.0, -0.62, 0.8, 0.8, 0.06, 4), T, (0, -2.5, 3.5))
    legs = []
    for sx in (-1, 1):
        for sy in (-1.3, 1.9):
            legs.append(creature_part(f'wolf_leg{sx}{sy}', body, box_faces(0, 0, -0.85, 0.6, 0.6, 1.7, 0) + box_faces(0, 0, -1.55, 0.62, 0.62, 0.3, 1), T, (sx * 0.65, sy, 1.7)))
    tail = creature_part('wolf_tail', body, box_faces(0, 0.9, 0, 0.5, 1.8, 0.5, 0) + box_faces(0, 1.9, 0, 0.5, 0.4, 0.5, 1), T, (0, 2.6, 3.0))
    tail.rotation_euler = (R(35), 0, 0)
    return root, body, head, legs, tail

# ================================================================== CHOREOGRAPHY
SX0, AX0 = -3.4, 3.4
# ---- 1. standoff (1-27)
S.pose(1, 'rest', root=(SX0, 0, 0), hd=(-4, 0, 0))
A.pose(1, 'rest', root=(AX0, 0, 0), hd=(6, 0, 0), aR=(2, 6, 0), aL=(2, 6, 0))
S.pose(10, 'rest', root=(SX0, 0, 0), hd=(-2, 0, 0), to=(-3, 0, 0))
S.pose(16, 'stance', root=(SX0, 0, 0)); S.pose(26, 'stance', to=(16, 0, -14), hd=(-12, 0, 12))
A.P(8, aR=(30, 10, 0), fR=60, hd=(10, 0, 0))
weapon_on(karam, 10); sfx(10, 'item_trident_throw1', 0.6)
A.P(12, aR=(60, 20, 0), fR=40)
A.P(14, aR=(60, 20, 0), fR=40)
krot(karam, 10, (-70, 0, 0)); krot(karam, 17, (-70 - 720, 0, 0))                   # spins the karambit round its ring
A.pose(18, 'stance', root=(AX0, 0, 0), hd=(-14, 0, 12))
kscale(eyesA, 19, 0.0001); kscale(eyesA, 20, 1.0); sfx(20, 'item_trident_thunder1', 0.35)
A.pose(26, 'stance', to=(18, 0, -14))
# anticipation crouch
S.pose(27, 'crouch', root=(SX0 - 0.15, 0, 0)); A.pose(27, 'crouch', root=(AX0 + 0.15, 0, 0))

# ---- 2. dash and clash (28-55)
def run(F, f0, f1, x0, x1, per=4, z=0.0):
    f = f0; s_ = 1
    n = 0
    while f <= f1:
        u = (f - f0) / max(1, (f1 - f0))
        x = x0 + (x1 - x0) * u
        F.pose(f, 'run', root=(x, 0, z + (0.08 if n % 2 else 0.0)), lR=(55 * s_, 6), lL=(-40 * s_, 6), sR=70 if s_ > 0 else 20, sL=20 if s_ > 0 else 70,
               hp=(-0.06, 0))
        sfx(f, f'step_grass{random.randint(1, 6)}', 0.35)
        s_ = -s_; f += per; n += 1
run(S, 29, 39, SX0, -0.75); run(A, 29, 39, AX0, 0.75)
smoke_burst(29, (SX0, 0, 0.1), 4, 0.4, 'smoke', 0.6, (0.4, 0.8), (14, 20)); smoke_burst(29, (AX0, 0, 0.1), 4, 0.4, 'smoke', 0.6, (0.4, 0.8), (14, 20))
# wind-up and clash at 41
S.P(39, aR=(160, 40, 0), fR=40, to=(30, 0, -20)); A.P(39, aR=(160, 40, 0), fR=40, to=(30, 0, -20))
S.pose(41, 'stance', root=(-0.55, 0, 0), aR=(105, 10, 0), fR=20, to=(24, 0, 16), hd=(-14, 0, 0), lR=(40, 8), sR=40)
A.pose(41, 'stance', root=(0.55, 0, 0), aR=(105, 10, 0), fR=20, to=(24, 0, 16), hd=(-14, 0, 0), lR=(40, 8), sR=40)
flash(41, (0, -0.1, 1.75), 2.6); sparks(41, (0, 0, 1.75), 22, 8)
sfx(41, 'random_anvil_land', 0.55); sfx(41, 'entity_player_attack_strong1', 0.9); sfx(41, 'item_shield_block1', 0.8)
# blade lock, trembling
for f in range(42, 50, 2):
    j = 1 if (f // 2) % 2 else -1
    S.P(f, aR=(105 + j * 3, 10, 0), to=(26, 0, 16 + j * 2), root=(-0.55 + j * 0.02, 0, 0))
    A.P(f, aR=(105 - j * 3, 10, 0), to=(26, 0, 16 - j * 2), root=(0.55 + j * 0.02, 0, 0))
sparks(45, (0, 0, 1.75), 6, 4)
kscale(eyesA, 44, 1.0); kscale(eyesA, 46, 1.6); kscale(eyesA, 48, 1.0)
# A drops into a spinning low sweep (50-57), S jumps over it (50-63) and lands a spinning kick on A's guard (59)
A.pose(50, 'crouch', root=(0.75, 0, 0), lL=(85, 30), sL=0, aL=(20, 60, 0), aR=(30, 60, 0))
A.P(53, root=(0.75, 0, 0, -90 - 180)); A.P(56, root=(0.8, 0, 0, -90 - 360))
dust_ring(53, (0.7, 0, 0), 10, 1.4); sfx(51, 'entity_player_attack_sweep1', 1.0)
S.pose(49, 'crouch', root=(-0.6, 0, 0))
S.pose(53, 'tuck', root=(-0.4, 0, 1.25)); sfx(50, 'mob_breeze_jump1', 0.5)
S.P(55, root=(-0.3, 0, 1.35, 90 + 180)); S.P(57, root=(-0.25, 0, 1.2, 90 + 300), lR=(95, 25), sR=0, lL=(30, 10), sL=90, to=(-10, 0, 0))
S.P(59, root=(-0.2, 0, 0.9, 90 + 360), lR=(95, 10), sR=0)
A.pose(57, 'guard', root=(0.75, 0, 0))
A.pose(59, 'guard', root=(0.9, 0, 0), to=(-6, 0, 0))
A.pose(63, 'guard', root=(1.45, 0, 0), to=(4, 0, 0)); dust_ring(60, (0.9, 0, 0), 8, 1.0)
flash(59, (0.55, -0.1, 1.5), 1.6); sparks(59, (0.6, 0, 1.5), 8, 5, size=0.05)
sfx(59, 'entity_player_attack_knockback1', 1.0); sfx(59, 'item_mace_smash_air1', 0.6)
S.pose(62, 'crouch', root=(-0.4, 0, 0)); dust_ring(62, (-0.4, 0, 0), 6, 0.8); sfx(62, 'step_stone2', 0.8)
S.pose(65, 'stance', root=(-0.45, 0, 0))
# A's karambit combo: high slash (67, S ducks), backhand (71, S blocks), rising slash (75, S bends back)
A.pose(65, 'stance', root=(0.5, 0, 0), aR=(165, 45, 0), fR=30, to=(10, 0, -30))
A.P(68, aR=(20, -30, 0), fR=10, to=(30, 0, 26), root=(0.4, 0, 0)); sfx(67, 'entity_player_attack_sweep2', 1.0)
S.pose(67, 'crouch', root=(-0.5, 0, 0), to=(40, 0, 0), hd=(-30, 0, 0))
A.P(70, aR=(95, 70, 60), fR=60, to=(16, 0, -30)); A.P(72, aR=(95, -30, 60), fR=20, to=(16, 0, 30))
S.pose(70, 'stance', root=(-0.55, 0, 0), aR=(90, -10, 0), fR=70, to=(18, 0, 10))
S.P(72, aR=(92, -6, 0), fR=66, to=(18, 0, 14), root=(-0.62, 0, 0))
flash(72, (-0.05, -0.15, 1.35), 1.8); sparks(72, (0, 0, 1.35), 16, 7)
sfx(72, 'item_shield_block2', 0.9); sfx(72, 'random_anvil_land', 0.35)
A.P(74, aR=(10, 20, 0), fR=40, to=(34, 0, 0)); A.P(77, aR=(170, 10, 0), fR=10, to=(-8, 0, 0)); sfx(75, 'entity_player_attack_sweep3', 1.0)
S.P(75, to=(-36, 0, 0), hd=(-30, 0, 0), aR=(40, 50, 0), aL=(40, 50, 0), lR=(40, 8), sR=70, hp=(-0.15, -12))
S.P(77, to=(-42, 0, 0), root=(-0.7, 0, 0))
# S palm strike (80) sends A flying (80-92)
S.P(79, aR=(30, 30, 0), fR=60, aL=(20, 20, 0), fL=110, to=(-10, 0, -30), hd=(-6, 0, 20), lR=(30, 8), sR=40, hp=(-0.1, 0))
S.pose(81, 'stance', root=(-0.15, 0, 0), aL=(88, 4, 0), fL=0, aR=(-30, 30, 0), fR=40, to=(24, 0, 32), hd=(-12, 0, -16), lR=(50, 6), sR=50, lL=(-30, 6), sL=10)
A.P(80, aR=(170, 10, 0), root=(0.35, 0, 0), to=(-6, 0, 0))
A.P(81, root=(0.45, 0, 0.1), to=(-30, 0, 0), hd=(-30, 0, 0), aR=(40, 70, 0), aL=(40, 70, 0), fR=20, fL=20, lR=(-10, 10), lL=(40, 10), sR=20, sL=60)
flash(81, (0.25, -0.2, 1.4), 3.2); sparks(81, (0.3, 0, 1.4), 10, 6, size=0.05)
smoke_burst(81, (0.5, 0, 1.4), 6, 0.3, 'steam', 0.2, (0.4, 0.8), (8, 12), spread=(1, 1, 1))
sfx(81, 'entity_player_attack_crit1', 1.0); sfx(81, 'damage_hit1', 0.9); sfx(81, 'entity_player_attack_knockback2', 0.8)
A.P(86, root=(2.6, 0, 0.75), hp=(0, -40), to=(-20, 0, 0))
A.P(91, root=(3.9, 0, 0.15), hp=(0, -10), to=(10, 0, 0))
A.pose(93, 'crouch', root=(4.4, 0, 0), lL=(10, 12), sL=100, lR=(80, 12), sR=100, aL=(-30, 50, 0), fL=0, to=(36, 0, 0))
A.pose(97, 'crouch', root=(4.65, 0, 0), lL=(10, 12), sL=100, lR=(80, 12), sR=100, aL=(-20, 50, 0), fL=0, to=(30, 0, 0))
debris(92, (4.2, 0, 0), 12, 0.5, up=(2, 5), out=(1, 3), bias=(1, 0, 0)); dust_ring(92, (4.3, 0, 0), 10, 1.2); sfx(92, 'step_grass3', 1.0); sfx(93, 'dig_grass2', 0.8)
# S backflips home (83-96)
S.P(83, root=(-0.4, 0, 0.0), hp=(0, 0)); S.pose(85, 'crouch', root=(-0.5, 0, 0))
S.pose(89, 'tuck', root=(-1.6, 0, 1.3), hp=(0, -180)); S.P(93, root=(-2.8, 0, 0.9), hp=(0, -340))
S.pose(96, 'crouch', root=(SX0, 0, 0), hp=('auto', 0)); dust_ring(96, (SX0, 0, 0), 8, 0.8); sfx(96, 'step_grass2', 0.8)

# ---- 3. hand signs: earth wall vs fire ball (97-156)
weapon_off(kunai, 98)
S.pose(98, 'sign', root=(SX0, 0, 0))
endS = signs(S, 100, ['tiger', 'serpent', 'dog', 'ram'], 5, 'chakra_b')            # 100,105,110,115
A.pose(100, 'stance', root=(AX0 + 1.2, 0, 0))
weapon_off(karam, 101)
endA = signs(A, 104, ['horse', 'tiger', 'serpent', 'tiger'], 4, 'chakra_r')         # 104,108,112,116
kscale(eyesA, 104, 1.0); kscale(eyesA, 108, 1.5); kscale(eyesA, 112, 1.0)
# S slams both palms down: earth wall at 121
S.pose(119, 'crouch', root=(SX0, 0, 0), aR=(70, 20, 0), aL=(70, 20, 0), fR=0, fL=0, to=(55, 0, 0), hd=(-40, 0, 0))
S.P(121, aR=(95, 14, 0), aL=(95, 14, 0), to=(68, 0, 0))
crack_web(121, (SX0 + 0.6, 0, 0), 8, 2.0); sfx(121, 'item_mace_smash_ground1', 1.0); sfx(122, 'dig_stone1', 1.0); sfx(125, 'dig_stone3', 0.9)
wallB = earth_wall(121, -1.6)
S.pose(130, 'stance', root=(SX0, 0, 0))
# A inhales and breathes a fire ball at 127
A.pose(118, 'sign', root=(AX0 + 1.2, 0, 0), to=(-20, 0, 0), hd=(-30, 0, 0), aR=(100, -30, 0), fR=130, aL=(40, 20, 0), fL=90)
A.P(124, to=(-28, 0, 0), hd=(-34, 0, 0), hp=(0.04, 0))
A.P(127, to=(24, 0, 0), hd=(6, 0, 0), aR=(105, -40, 0), fR=140, hp=(-0.05, 0))
A.P(140, to=(20, 0, 0), hd=(4, 0, 0))
mouthA = hand_pos(A, 127)
scn.frame_set(127); mA = A.mouth.matrix_world.translation.copy()
fireball(127, 139, mA + Vector((-0.4, 0, 0)), (-1.0, 0, 1.4), 1.0)
sfx(126, 'mob_blaze_shoot', 1.0); sfx(127, 'mob_ghast_fireball', 0.9)
# impact 139: explosion, wall shatters
fire_burst(139, (-1.2, 0, 1.5), 20, 1.8, life=(12, 18), size=(1.2, 2.0))
flash(139, (-1.2, -0.3, 1.5), 9, 8)
smoke_burst(141, (-1.5, 0, 0.6), 18, 1.8, 'smoke', 2.6, (1.2, 2.0), (30, 46))
shatter(wallB, 140, (-0.4, 0, 1.5))
sfx(139, 'random_explode1', 1.4); sfx(140, 'random_explode3', 0.9); sfx(142, 'dig_stone2', 0.7); sfx(147, 'dig_stone4', 0.5)
for i in range(10):
    p = Vector((-1.5 + random.uniform(-1.5, 1.5), random.uniform(-1.6, 1.6), 0.25))
    sprite('fire', 16, 144 + i * 3, 18, p, p + Vector((0, 0, 0.6)), 0.8, 1.2)
# S leaps out above the blast and signs in the air (134-156)
S.pose(133, 'crouch', root=(SX0 + 0.2, 0, 0))
S.pose(137, 'tuck', root=(-2.8, 0, 2.6), hp=(0, 0)); sfx(134, 'mob_breeze_jump2', 0.6)
S.pose(141, 'sign', root=(-2.6, 0, 3.6), lR=(40, 10), sR=70, lL=(10, 10), sL=40, hp=(0, 0))
signs(S, 143, ['bird', 'ox'], 5, 'chakra_b')
S.pose(150, 'tuck', root=(-2.4, 0, 2.6), hp=(0, -20))
S.pose(156, 'crouch', root=(-2.4, 0, 0), hp=('auto', 0)); dust_ring(156, (-2.4, 0, 0), 8, 1.0); sfx(156, 'step_stone3', 0.8)

# ---- 4. water dragon vs lightning hand (157-206)
S.pose(160, 'sign', root=(-2.4, 0, 0)); signs(S, 160, ['tiger'], 4, 'chakra_b')
S.pose(165, 'stance', root=(-2.4, 0, 0), aR=(90, 6, 0), aL=(90, 6, 0), fR=0, fL=0, to=(20, 0, 0), hd=(-14, 0, 0))
S.P(182, aR=(92, 4, 0), aL=(92, 4, 0), to=(24, 0, 0))
wpts = [(-1.4, 0, -1.0), (-1.0, 0.4, 1.2), (-0.4, 1.6, 2.8), (0.6, 0.2, 3.8), (1.4, -1.4, 3.2), (2.2, -0.6, 2.2), (3.0, 0, 1.6), (4.6, 0, 1.4)]
segsW, atW, totW, spW = dragon('waterdragon', wpts, 165, 186, 196, 'water', 'water_hi', nseg=24, s0=1.05, s1=0.4, gap=0.03)
smoke_burst(165, (-1.4, 0, 0.2), 8, 0.8, 'steam', 1.2, (0.8, 1.4), (16, 24))
debris(165, (-1.4, 0, 0.1), 12, 0.5, up=(5, 9), out=(1, 3), mats=('dirt', 'stone'))
sfx(165, 'liquid_heavy_splash', 1.1); sfx(170, 'liquid_swim1', 0.8); sfx(176, 'liquid_swim3', 0.8); sfx(172, 'mob_enderdragon_growl1', 0.35)
wl = point_light('water_light', (0.3, 0.6, 1.0), 0.8)
for f in range(165, 197, 3):
    scn.frame_set(f); klight(wl, f, 0 if f > 194 else 500, segsW[0][0].matrix_world.translation.copy())
# A: lightning hand (148-200)
A.pose(148, 'stance', root=(AX0 + 1.2, 0, 0))
A.pose(152, 'stance', root=(AX0 + 1.2, 0, 0), aR=(25, 26, 0), fR=10, aL=(62, -48, 0), fL=96, to=(26, 0, -10), hd=(-16, 0, 10))
A.P(170, aR=(28, 28, 0), fR=12)
def ends_hand(f):
    scn.frame_set(f)
    h = A.handR.matrix_world.translation.copy()
    out = []
    for k in range(4):
        d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.6, 1))).normalized() * random.uniform(0.35, 0.8)
        out.append((h, h + d))
    return out
bolts(152, 199, ends_hand, 4)
for f in range(152, 200, 6):
    scn.frame_set(f); p = A.handR.matrix_world.translation.copy()
    sprite('bolt_glow', 1, f, 7, p, p, 1.1, 1.3)
bl = point_light('bolt_light', (0.45, 0.65, 1.0), 0.2)
for f in range(151, 201, 2):
    scn.frame_set(f); klight(bl, f, 0 if f in (151, 200) else random.uniform(120, 420), A.handR.matrix_world.translation.copy() + Vector((0, -0.2, 0)))
for f in (152, 160, 168, 176): sfx(f, 'item_trident_riptide1' if f % 16 else 'item_trident_riptide2', 0.5)
sfx(152, 'ambient_weather_thunder2', 0.35)
# A charges straight through the dragon (174-186), lightning thrust forward
run(A, 172, 182, AX0 + 1.2, 2.8, per=3)
A.P(183, aR=(88, 2, 0), fR=0, aL=(-40, 30, 0), fL=20, to=(30, 0, 20), hd=(-22, 0, 0), lR=(50, 6), lL=(-40, 6), sR=50, sL=20, root=(2.6, 0, 0.05), hp=(-0.1, 0))
# the head meets the lightning at 186: the dragon bursts and lightning runs along it
flash(186, (2.4, -0.3, 1.5), 4.5, 7, 'bolt_glow'); sparks(186, (2.3, 0, 1.5), 16, 8, 'bolt', 0.05)
sfx(186, 'ambient_weather_thunder1', 1.0); sfx(186, 'liquid_splash', 1.0); sfx(188, 'random_fizz', 0.9)
def ends_body(f):
    out = []
    for k in range(5):
        i = random.randrange(0, len(segsW) - 1)
        scn.frame_set(f)
        a = segsW[i][0].matrix_world.translation.copy(); b = segsW[min(len(segsW) - 1, i + 3)][0].matrix_world.translation.copy()
        out.append((a, b))
    return out
bolts(186, 195, ends_body, 5)
# A keeps charging through the spray to S (187-200), S blocks with the kunai (200)
weapon_on(kunai, 190)
run(A, 186, 197, 2.6, -1.3, per=3)
A.P(199, aR=(88, 2, 0), fR=0, aL=(-40, 30, 0), fL=20, to=(32, 0, 20), hd=(-22, 0, 0), lR=(55, 6), lL=(-40, 6), sR=50, sL=20, root=(-1.55, 0, 0.0), hp=(-0.12, 0))
S.pose(196, 'guard', root=(-2.4, 0, 0))
S.pose(199, 'guard', root=(-2.4, 0, 0), aR=(96, -24, 0), fR=100)
flash(200, (-1.95, -0.25, 1.4), 6, 8, 'bolt_glow'); sparks(200, (-2.0, 0, 1.4), 24, 9, 'bolt', 0.05); sparks(200, (-2.0, 0, 1.4), 10, 6)
def ends_clash(f):
    c = Vector((-2.0, 0, 1.4))
    return [(c, c + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.5, 1))).normalized() * random.uniform(0.6, 1.4)) for _ in range(5)]
bolts(200, 205, ends_clash, 5)
sfx(200, 'ambient_weather_thunder3', 0.9); sfx(200, 'item_shield_block3', 1.0); sfx(200, 'random_anvil_land', 0.4)
klight(bl, 200, 2500, (-2.0, -0.4, 1.4)); klight(bl, 203, 1500); klight(bl, 207, 0)
S.pose(205, 'crouch', root=(-3.5, 0, 0)); A.pose(205, 'crouch', root=(-0.2, 0, 0), aR=(40, 30, 0))
dust_ring(203, (-3.4, 0, 0), 8, 1.0); dust_ring(203, (-0.3, 0, 0), 8, 1.0)
weapon_on(karam, 205)

# ---- 5. aerial exchange, thrown kunai, earth spikes (206-268)
S.pose(209, 'crouch', root=(-3.5, 0, 0)); A.pose(209, 'crouch', root=(0.4, 0, 0))
sfx(210, 'mob_breeze_jump1', 0.6); sfx(211, 'mob_breeze_jump3', 0.6)
S.pose(214, 'tuck', root=(-2.0, 0, 1.9)); A.pose(214, 'tuck', root=(1.6, 0, 1.9))
S.P(218, root=(-0.6, 0, 2.6), aR=(150, 30, 0), fR=30, lR=(40, 10), sR=60, lL=(-10, 10), sL=30, to=(20, 0, -20))
A.P(218, root=(0.6, 0, 2.6), aR=(150, 30, 0), fR=30, lR=(40, 10), sR=60, lL=(-10, 10), sL=30, to=(20, 0, -20))
S.P(220, aR=(100, 0, 0), fR=10, to=(30, 0, 20), root=(-0.5, 0, 2.7)); A.P(220, aR=(100, 0, 0), fR=10, to=(30, 0, 20), root=(0.5, 0, 2.7))
flash(220, (0, -0.15, 4.25), 3.0); sparks(220, (0, 0, 4.2), 20, 8)
sfx(220, 'random_anvil_land', 0.5); sfx(220, 'entity_player_attack_strong2', 1.0)
A.P(223, root=(0.5, 0, 2.9, -90 - 200), lR=(90, 10), sR=0, to=(-10, 0, 0))
A.P(225, root=(0.45, 0, 2.8, -90 - 360), lR=(95, 10), sR=0)
S.P(223, root=(-0.55, 0, 2.75), to=(20, 0, 0)); S.P(225, root=(-0.7, 0, 2.6), to=(-40, 0, 0), hd=(-30, 0, 0))
flash(225, (-0.25, -0.1, 4.0), 2.2); sfx(225, 'entity_player_attack_knockback1', 1.0); sfx(225, 'damage_hit3', 0.8)
S.pose(229, 'tuck', root=(-2.0, 0, 1.6), hp=(0, 160)); S.P(233, root=(-3.0, 0, 0.6), hp=(0, 330))
S.pose(236, 'crouch', root=(-3.3, 0, 0), aL=(30, 40, 0), fL=0, hp=('auto', 0)); dust_ring(236, (-3.3, 0, 0), 10, 1.2); debris(236, (-3.3, 0, 0), 8, 0.4, up=(2, 5)); sfx(236, 'step_stone1', 1.0)
A.pose(229, 'tuck', root=(1.6, 0, 1.6)); A.pose(235, 'stance', root=(2.6, 0, 0)); dust_ring(235, (2.6, 0, 0), 6, 0.8); sfx(235, 'step_grass4', 0.7)
# S throws three kunai (238, 241, 244); A deflects each (244, 247, 250)
for k, f in enumerate((238, 241, 244)):
    S.pose(f - 2, 'stance', root=(-3.2, 0, 0), aR=(150, 30, 0), fR=60, to=(0, 0, -26))
    S.P(f, aR=(80, -10, 0), fR=0, to=(26, 0, 20))
    sfx(f, 'item_trident_throw1', 0.8)
    kn = vox(f'thrown_kunai_{k}', KUNAI, pal_k, (2.5, 4.5), None, 1.15)
    p0 = Vector((-2.8, -0.15, 1.45 + k * 0.12)); p1 = Vector((2.25, -0.1, 1.3 + k * 0.15)); fh = f + 6
    kscale(kn, 1, 0.0001); kscale(kn, f - 1, 0.0001); kscale(kn, f, 1.0)
    kloc(kn, f, p0); kloc(kn, fh, p1); krot(kn, f, (0, -90, 0)); krot(kn, fh, (0, -90, 0))          # blade first along +x
    out = Vector((random.uniform(-1, 1), random.uniform(-1.5, 1.5), 1)).normalized()
    kloc(kn, fh + 10, p1 + out * 2.8 + Vector((-1.2, 0, 0))); krot(kn, fh + 10, (random.uniform(-600, 600), 700, 0))
    kloc(kn, fh + 18, p1 + out * 3.6 + Vector((-1.6, 0, -2.4))); kscale(kn, fh + 18, 1.0); kscale(kn, fh + 19, 0.0001)
    sw = [(160, -40, 0), (20, 70, 0), (100, 40, 50)][k]
    A.P(fh - 2, aR=sw, fR=30, to=(10, 0, -20 if k % 2 else 20))
    A.P(fh, aR=(90, -20 if k % 2 else 40, 0), fR=20, to=(16, 0, 20 if k % 2 else -20), root=(2.6 + k * 0.08, 0, 0))
    flash(fh, (2.2, -0.2, 1.35 + k * 0.15), 1.6); sparks(fh, (2.2, 0, 1.35 + k * 0.15), 12, 6)
    sfx(fh, f'item_shield_block{k + 3}', 0.9); sfx(fh, 'random_anvil_land', 0.25)
# S slams the ground: a line of earth spikes runs at A (253-264); A backflips off (262-272)
S.pose(252, 'crouch', root=(-3.2, 0, 0), aR=(85, 20, 0), fR=0, to=(55, 0, 0), hd=(-40, 0, 0)); weapon_off(kunai, 252)
crack_web(253, (-2.6, 0, 0), 7, 1.6); sfx(253, 'item_mace_smash_ground2', 1.0)
spikes(254, [-1.6, -0.6, 0.4, 1.4, 2.3, 3.0], hgt=2.8)
S.pose(262, 'stance', root=(-3.2, 0, 0))
A.pose(259, 'crouch', root=(2.85, 0, 0)); sfx(262, 'mob_breeze_jump2', 0.5)
A.pose(263, 'tuck', root=(3.4, 0, 2.4), hp=(0, -150)); A.P(268, root=(4.4, 0, 1.0), hp=(0, -330))
A.pose(271, 'crouch', root=(4.6, 0, 0), hp=('auto', 0)); dust_ring(271, (4.6, 0, 0), 8, 1.0); sfx(271, 'step_grass1', 0.8)

# ---- 6. summoning (272-334)
weapon_off(karam, 272)
for F_, x, mat in ((S, -3.2, 'chakra_b'), (A, 4.6, 'chakra_r')):
    F_.pose(272, 'stance', root=(x, 0, 0), aR=(100, -30, 0), fR=150, hd=(4, 0, 0))                # thumb to the mouth
    F_.P(275, aR=(60, 30, 0), fR=60)
    F_.pose(276, 'sign', root=(x, 0, 0))
    signs(F_, 278, ['boar', 'dog', 'bird', 'monkey', 'ram'], 3, mat)                              # 278..290
    F_.pose(293, 'crouch', root=(x, 0, 0), aR=(85, 20, 0), fR=0, to=(55, 0, 0), hd=(-40, 0, 0), aL=(-40, 40, 0), fL=10)
sfx(276, 'mob_evocation_illager_cast1', 0.8); sfx(277, 'mob_evocation_illager_cast2', 0.7)
crack_web(294, (-2.6, 0, 0), 10, 3.4); crack_web(294, (3.95, 0, 0), 10, 3.4)
TX, WX = -6.6, 7.6
smoke_burst(294, (TX, 0, 0.5), 30, 3.4, 'poof', 2.4, (2.0, 3.0), (14, 24), spread=(1, 1, 1))
smoke_burst(294, (WX, 0, 0.5), 30, 3.4, 'poof', 2.4, (2.0, 3.0), (14, 24), spread=(1, 1, 1))
flash(294, (TX, -1, 2), 7, 6); flash(294, (WX, -1, 2), 7, 6)
sfx(294, 'random_explode2', 0.9); sfx(294, 'item_mace_smash_ground_heavy', 1.0); sfx(295, 'random_pop', 1.0)
troot, tbody, teyes, tlegs = toad(TX, 90)
wroot, wbody, whead, wlegs, wtail = wolf(WX, -90)
for o in (troot, wroot):
    kscale(o, 1, 0.0001); kscale(o, 295, 0.0001); kscale(o, 297, 0.9); kscale(o, 301, 1.38); kscale(o, 304, 1.3)
# fighters stand on the summons' heads/backs once the smoke hides them
TOP_T, TOP_W = 3.31 * 1.3, 3.46 * 1.3
S.pose(296, 'stance', root=(TX + 0.4, 0, TOP_T)); A.pose(296, 'stance', root=(WX - 0.4, 0, TOP_W))
S.pose(318, 'stance', root=(TX + 0.4, 0, TOP_T), hd=(-14, 0, 12)); A.pose(318, 'stance', root=(WX - 0.4, 0, TOP_W))
kscale(eyesA, 300, 1.0); kscale(eyesA, 304, 1.7); kscale(eyesA, 310, 1.0)
# the toad puffs up, the wolf howls with flames on its back
for f, s in ((304, 1.0), (308, 1.12), (312, 1.0), (315, 1.08), (318, 1.0)):
    kscale(tbody, f, (s, s, 1 + (s - 1) * 0.6))
for e in teyes:
    kscale(e, 305, 1.0); kscale(e, 306, (1, 1, 0.1)); kscale(e, 308, 1.0)
krot(whead, 300, (0, 0, 0)); krot(whead, 306, (40, 0, 0)); krot(whead, 314, (44, 0, 0)); krot(whead, 318, (-10, 0, 0))
sfx(305, 'mob_frog_idle1', 1.0); sfx(306, 'mob_wolf_growl1' if False else 'mob_enderdragon_growl2', 0.6)
wolf_fire = point_light('wolf_fire', (1.0, 0.45, 0.12), 1.2)
klight(wolf_fire, 297, 0, (WX, 0, 4.2)); klight(wolf_fire, 302, 1500); klight(wolf_fire, 330, 1500); klight(wolf_fire, 352, 0)
for f in range(300, 352, 2):
    p = Vector((WX + random.uniform(-1.5, 1.5), random.uniform(-0.8, 0.8), 3.6))
    sprite('fire', 16, f, random.randint(10, 15), p, p + Vector((0, 0, 1.2)), 0.9, 1.4)
# summons charge and collide at 331; the fighters leap off at 319
kloc(troot, 318, (TX, 0, 0)); kloc(troot, 324, (TX + 2.2, 0, 3.0)); kloc(troot, 330, (-2.3, 0, 0.3)); kloc(troot, 333, (-2.9, 0, 0))
krot(tbody, 318, (0, 0, 0)); krot(tbody, 324, (-14, 0, 0)); krot(tbody, 331, (10, 0, 0)); krot(tbody, 336, (0, 0, 0))
for lg in tlegs:
    krot(lg, 318, (0, 0, 0)); krot(lg, 322, (-40, 0, 0)); krot(lg, 330, (10, 0, 0))
kloc(wroot, 318, (WX, 0, 0)); kloc(wroot, 326, (5.0, 0, 0.6)); kloc(wroot, 331, (2.4, 0, 0.4)); kloc(wroot, 334, (3.0, 0, 0))
krot(wbody, 318, (0, 0, 0)); krot(wbody, 326, (12, 0, 0)); krot(wbody, 331, (-10, 0, 0)); krot(wbody, 336, (0, 0, 0))
for i, lg in enumerate(wlegs):
    for f in range(318, 332, 3):
        krot(lg, f, (40 if (f // 3 + i) % 2 else -40, 0, 0))
sfx(318, 'mob_frog_long_jump', 1.0); sfx(320, 'mob_enderdragon_growl3', 0.5)
for f in (320, 323, 326, 329): sfx(f, 'step_stone4', 0.8)
flash(331, (0.0, -1.5, 2.6), 10, 8); smoke_burst(331, (0, 0, 1.2), 22, 2.6, 'smoke', 2.4, (1.6, 2.6), (24, 36))
debris(331, (0, 0, 0.2), 30, 2.0, up=(6, 12), out=(3, 8)); crack_web(331, (0, 0, 0), 12, 4.2)
sfx(331, 'random_explode4', 1.3); sfx(331, 'item_mace_smash_ground_heavy', 1.0); sfx(333, 'mob_frog_hurt1', 0.8)
# summons vanish in smoke at 352 (their time is up)
for o, x in ((troot, -2.9), (wroot, 3.0)):
    kscale(o, 351, 1.3); kscale(o, 353, 0.0001)
    smoke_burst(351, (x, 0, 1.2), 16, 2.6, 'poof', 2.0, (2.0, 3.0), (20, 30), spread=(1, 1, 1))
sfx(351, 'random_pop', 1.0); sfx(352, 'random_pop', 0.8)
S.pose(319, 'crouch', root=(TX + 0.6, 0, TOP_T)); A.pose(319, 'crouch', root=(WX - 0.6, 0, TOP_W))
sfx(320, 'mob_breeze_jump1', 0.6)
S.pose(326, 'tuck', root=(-3.0, 0, 6.2), hp=(0, -200)); A.pose(326, 'tuck', root=(3.2, 0, 6.2), hp=(0, -200))

# ---- 7. slow-motion clash in the air, then the last jutsu (334-405)
weapon_on(kunai, 328); weapon_on(karam, 328)
S.P(332, root=(-1.2, 0, 6.6), hp=(0, -360), aR=(160, 40, 0), fR=30, lR=(30, 10), sR=50, lL=(-20, 10), sL=40, to=(10, 0, -20))
A.P(332, root=(1.2, 0, 6.6), hp=(0, -360), aR=(160, 40, 0), fR=30, lR=(30, 10), sR=50, lL=(-20, 10), sL=40, to=(10, 0, -20))
S.P(336, root=(-0.5, 0, 6.7), aR=(100, 0, 0), fR=10, to=(30, 0, 22), hd=(-20, 0, 0))
A.P(336, root=(0.5, 0, 6.7), aR=(100, 0, 0), fR=10, to=(30, 0, 22), hd=(-20, 0, 0))
flash(336, (0, -0.2, 8.3), 7, 14); sparks(336, (0, 0, 8.2), 40, 5, life=22)          # slow sparks: slow motion
smoke_burst(336, (0, 0, 8.2), 10, 0.5, 'steam', 0.2, (0.8, 1.6), (20, 30), spread=(1, 0.4, 1))
sfx(336, 'random_anvil_land', 0.7); sfx(336, 'entity_player_attack_crit2', 1.0); sfx(337, 'item_trident_thunder2', 0.4)
S.P(346, root=(-0.56, 0, 6.85), to=(32, 0, 24)); A.P(346, root=(0.56, 0, 6.85), to=(32, 0, 24))     # hang, slow
kscale(eyesA, 338, 1.0); kscale(eyesA, 342, 1.8); kscale(eyesA, 348, 1.0)
S.pose(352, 'tuck', root=(-2.0, 0, 5.0), hp=(0, 0)); A.pose(352, 'tuck', root=(2.0, 0, 5.0), hp=(0, 0))
S.pose(360, 'crouch', root=(-3.6, 0, 0), hp=('auto', 0)); A.pose(360, 'crouch', root=(3.6, 0, 0), hp=('auto', 0))
dust_ring(360, (-3.6, 0, 0), 10, 1.2); dust_ring(360, (3.6, 0, 0), 10, 1.2); sfx(360, 'step_stone2', 1.0); sfx(360, 'step_grass5', 0.8)
weapon_off(kunai, 362); weapon_off(karam, 362)
S.pose(362, 'sign', root=(-3.6, 0, 0)); A.pose(362, 'sign', root=(3.6, 0, 0))
signs(S, 364, ['tiger', 'dog'], 3, 'chakra_b'); signs(A, 364, ['horse', 'tiger'], 3, 'chakra_r')
S.pose(370, 'stance', root=(-3.6, 0, 0), aR=(90, 6, 0), aL=(90, 6, 0), fR=0, fL=0, to=(22, 0, 0), hd=(-14, 0, 0))
A.pose(370, 'stance', root=(3.6, 0, 0), aR=(90, 6, 0), aL=(90, 6, 0), fR=0, fL=0, to=(22, 0, 0), hd=(-14, 0, 0))
S.P(384, to=(26, 0, 0)); A.P(384, to=(26, 0, 0))
wp2 = [(-3.0, 0, 1.6), (-2.4, 0.9, 3.0), (-1.4, -0.6, 3.6), (-0.6, 0.4, 2.8), (0.1, 0, 2.4)]
fp2 = [(3.0, 0, 1.6), (2.4, -0.9, 3.0), (1.4, 0.6, 3.6), (0.6, -0.4, 2.8), (-0.1, 0, 2.4)]
segsW2 = dragon('waterdragon2', wp2, 370, 384, 392, 'water', 'water_hi', nseg=20, s0=1.0, s1=0.4, gap=0.04)[0]
segsF2 = dragon('firedragon', fp2, 370, 384, 392, 'firecube', 'firecore', nseg=20, s0=1.0, s1=0.4, gap=0.04, burst='fire')[0]
for f in range(370, 385, 2):
    scn.frame_set(f); p = segsF2[0][0].matrix_world.translation.copy()
    sprite('fire', 16, f, 10, p, p + Vector((0, 0, 0.5)), 1.4, 2.0)
sfx(370, 'liquid_heavy_splash', 0.9); sfx(370, 'mob_blaze_shoot', 1.0); sfx(372, 'mob_enderdragon_growl4', 0.45)
fl2 = point_light('dragon_light', (1.0, 0.5, 0.2), 1.0)
klight(fl2, 369, 0, (2.0, 0, 2.5)); klight(fl2, 372, 1200); klight(fl2, 384, 1500, (0.3, 0, 2.6)); klight(fl2, 386, 6000); klight(fl2, 398, 0)
# the two dragons meet at 384: a white blast of steam
flash(384, (0, -0.6, 2.4), 16, 10); fire_burst(384, (0.3, 0, 2.4), 12, 1.4, life=(10, 15), size=(1.0, 1.6))
smoke_burst(385, (0, 0, 1.4), 22, 3.0, 'steam', 0.8, (1.4, 2.2), (11, 17), spread=(1, 0.8, 0.6))
sparks(384, (0, 0, 2.4), 30, 10)
sfx(384, 'random_explode1', 1.5); sfx(385, 'random_fizz', 1.2); sfx(386, 'liquid_splash', 0.9); sfx(387, 'random_explode2', 0.8)
# hold: both still standing, breathing hard, facing off through the steam
weapon_on(kunai, 392); weapon_on(karam, 392)
for F_, x in ((S, -3.6), (A, 3.6)):
    F_.pose(390, 'stance', root=(x, 0, 0), to=(20, 0, -12))
    for f in range(392, END + 1, 6):
        b = 1 if (f // 6) % 2 else 0
        F_.P(f, to=(20 + 6 * b, 0, -12), hd=(-10 - 4 * b, 0, 12), hp=('auto', 0), lR=(24, 8), lL=(-18, 8), sR=34 + 8 * b, sL=10 + 6 * b)
kscale(eyesA, 396, 1.0); kscale(eyesA, 399, 1.8); kscale(eyesA, 404, 1.4)
sfx(398, 'item_trident_thunder1', 0.3)

# ------------------------------------------------------------------ cameras
def look(pos, tgt, roll=0.0):
    e = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    if roll:
        e = (e.to_matrix() @ Matrix.Rotation(R(roll), 3, 'Z')).to_euler()
    return e
cams = {}
def cam(name, keys):
    cd = bpy.data.cameras.new(name); cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 2000
    o = bpy.data.objects.new(name, cd); col.objects.link(o)
    prev = None
    for k in keys:
        f, pos, tgt, lens = k[:4]; roll = k[4] if len(k) > 4 else 0
        o.location = pos
        e = look(pos, tgt, roll)
        if prev: e.make_compatible(prev)
        o.rotation_euler = e; prev = e.copy()
        cd.lens = lens
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('lens', frame=f)
    cams[name] = o
    return o
SHOTS = [
    (1,   'c01_standoff', [(1, (0.0, -9.5, 0.8), (0, 0, 1.4), 26), (27, (0.0, -7.8, 1.0), (0, 0, 1.3), 28)]),
    (28,  'c02_dash',     [(28, (0.0, -7.0, 1.2), (0, 0, 1.3), 28), (55, (0.4, -6.0, 1.0), (0.1, 0, 1.6), 28, 3)]),
    (56,  'c03_kick',     [(56, (-2.4, -4.2, 0.45), (0.2, 0, 1.6), 24, -6), (78, (-1.6, -4.4, 0.6), (0.4, 0, 1.4), 26, -3)]),
    (79,  'c04_launch',   [(79, (0.8, -7.6, 1.3), (1.2, 0, 1.3), 26), (96, (0.2, -9.6, 1.6), (0.4, 0, 1.2), 26)]),
    (97,  'c05_signsS',   [(97, (-1.7, -1.4, 1.55), (-3.4, 0, 1.5), 40), (109, (-1.9, -1.2, 1.5), (-3.4, 0, 1.45), 46)]),
    (110, 'c06_signsA',   [(110, (2.9, -1.35, 1.6), (4.6, 0, 1.6), 44), (121, (3.0, -1.3, 1.65), (4.6, 0, 1.62), 50)]),
    (122, 'c07_fireball', [(122, (8.4, -3.0, 2.0), (-1.5, 0, 1.4), 26), (138, (7.8, -2.6, 2.1), (-1.6, 0, 1.6), 28), (156, (7.4, -3.4, 2.6), (-2.0, 0, 2.0), 26)]),
    (157, 'c08_dragon',   [(157, (-7.4, -3.4, 1.0), (1.0, 0, 2.0), 24), (185, (-6.6, -4.6, 1.3), (2.0, 0, 2.2), 24)]),
    (186, 'c09_lightning',[(186, (0.4, -6.4, 1.3), (1.0, 0, 1.5), 26), (206, (-1.2, -6.2, 1.3), (-1.4, 0, 1.4), 28)]),
    (207, 'c10_aerial',   [(207, (-0.4, -8.0, 0.5), (-0.4, 0, 2.6), 24), (236, (-0.6, -8.6, 0.6), (-0.6, 0, 2.0), 24)]),
    (237, 'c11_spikes',   [(237, (7.0, -4.6, 1.8), (-0.5, 0, 1.2), 26), (271, (7.6, -5.4, 2.4), (0, 0, 1.2), 25)]),
    (272, 'c12_summon',   [(272, (0.7, -10.6, 1.4), (0.7, 0, 1.5), 28), (293, (0.7, -10.0, 1.4), (0.7, 0, 1.5), 30)]),
    (294, 'c13_summons',  [(294, (0.5, -18.0, 1.3), (0.5, 0, 3.0), 22), (330, (0.5, -16.0, 1.8), (0.3, 0, 3.4), 22)]),
    (331, 'c14_clash',    [(331, (-2.0, -4.6, 6.0), (0, 0, 7.6), 26), (346, (1.6, -4.4, 6.3), (0, 0, 7.8), 30), (360, (0.6, -9.0, 4.0), (0, 0, 2.6), 24)]),
    (361, 'c15_dragons',  [(361, (0.0, -12.0, 1.6), (0, 0, 2.2), 25), (390, (0.0, -11.4, 1.5), (0, 0, 2.0), 26)]),
    (391, 'c16_end',      [(391, (0.0, -8.6, 1.0), (0, 0, 1.4), 28), (405, (0.0, -7.6, 1.05), (0, 0, 1.4), 30)]),
]
for f0, n, keys in SHOTS:
    cam(n, keys)
def shake(name, f0, n, amp):
    o = cams[name]
    for f in range(f0, f0 + n):
        scn.frame_set(f)
        a = math.exp(-(f - f0) / (n / 3)) * amp
        o.location = Vector(o.location) + Vector((random.uniform(-1, 1), 0, random.uniform(-1, 1))) * a
        e = o.rotation_euler.copy(); e.z += random.uniform(-1, 1) * 0.06 * a; e.x += random.uniform(-1, 1) * 0.06 * a
        o.rotation_euler = e
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
shake('c02_dash', 41, 8, 0.10); shake('c03_kick', 59, 6, 0.08); shake('c03_kick', 72, 5, 0.06); shake('c04_launch', 81, 10, 0.18)
shake('c07_fireball', 139, 16, 0.35); shake('c08_dragon', 165, 8, 0.1); shake('c09_lightning', 186, 8, 0.15); shake('c09_lightning', 200, 6, 0.2)
shake('c10_aerial', 220, 6, 0.12); shake('c10_aerial', 225, 6, 0.1); shake('c11_spikes', 254, 14, 0.12)
shake('c13_summons', 294, 12, 0.4); shake('c13_summons', 318, 12, 0.0001); shake('c14_clash', 331, 10, 0.5); shake('c14_clash', 336, 10, 0.2)
shake('c15_dragons', 384, 18, 0.5)
for f0, n, k in SHOTS:
    mk = scn.timeline_markers.new(n, frame=f0); mk.camera = cams[n]
scn.camera = cams[SHOTS[0][1]]
scn['shots'] = json.dumps([(f0, n) for f0, n, k in SHOTS])
for f in range(1, END + 1):
    scn.frame_set(f)
    cname = [n for s, n, k in SHOTS if s <= f][-1]
    proxy.rotation_euler = cams[cname].matrix_world.to_euler()
    proxy.keyframe_insert('rotation_euler', frame=f)

# ------------------------------------------------------------------ render settings
r = scn.render
r.engine = 'CYCLES'
r.resolution_x, r.resolution_y = RES
cy = scn.cycles
cy.samples = SAMPLES
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
cy.use_denoising = True
cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 1; cy.transmission_bounces = 1; cy.transparent_max_bounces = 16
cy.sample_clamp_indirect = 4.0
cy.caustics_reflective = False; cy.caustics_refractive = False
scn.view_settings.view_transform = 'AgX'; scn.view_settings.exposure = 0.5
try:
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e:
    print('look', e)
r.use_persistent_data = True
json.dump({'events': EVENTS, 'END': END}, open(os.path.join(BUILD, 'events.json'), 'w'))
scn.frame_set(1)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('saved', len(bpy.data.objects), 'objects')
