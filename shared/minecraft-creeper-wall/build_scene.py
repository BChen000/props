"""Builds the whole Steve-vs-creeper scene (set, rigs, animation, cameras, lights) and saves build/scene.blend.
Run get_assets.py first. Needs bpy 5.3 (pip install bpy==5.3.0) and Pillow."""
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
SAMPLES = 8                                       # Cycles samples, denoised
# first frame of each shot: sunset, front, side (turn + wall), creeper close-up, explosion, final peek; then the last frame
S1, S2, S3, S4, EXP, S6, END = 1, 71, 129, 204, 215, 293, 405
FUSE = 146                                        # frame the creeper starts flashing
PX = 1 / 16
R = math.radians
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, END
scn.render.fps = FPS
col = scn.collection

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

M = {
    'steve': tex_mat('steve', 'steve', alpha=True),
    'creeper': tex_mat('creeper', 'creeper', flash=True),
    'grass_top': tex_mat('grass_top', 'grass_top'),
    'grass_side': tex_mat('grass_side', 'grass_side'),
    'dirt': tex_mat('dirt', 'dirt'),
    'stone': tex_mat('stone', 'stone'),
    'cobble': tex_mat('cobble', 'cobblestone'),
    'log': tex_mat('log', 'oak_log'),
    'log_top': tex_mat('log_top', 'oak_log_top'),
    'leaves': tex_mat('leaves', 'leaves', alpha=True),
    'tuft': tex_mat('tuft', 'short_grass', alpha=True),
    'poppy': tex_mat('poppy', 'poppy', alpha=True),
    'dandelion': tex_mat('dandelion', 'dandelion', alpha=True),
}
for n in ['normal', 'alert', 'panic', 'blink', 'lookA', 'lookB', 'happy', 'wink']:
    M['face_' + n] = tex_mat('face_' + n, 'face_' + n)
M['explosion'] = sprite_mat('explosion', 'explosion', 16, (0.95, 0.84, 0.74), 0.75)
M['smoke'] = sprite_mat('smoke', 'smoke', 12, (0.36, 0.31, 0.33), 1.0)
M['flash'] = sprite_mat('flash', 'flash', 1, (1.0, 0.85, 0.5), 5.0, 'Linear')
M['sun'] = sprite_mat('sun', 'sun', 1, (1.0, 0.62, 0.25), 3.2)
cm = bpy.data.materials.new('cloud'); cm.use_nodes = True
cb = cm.node_tree.nodes['Principled BSDF']
cb.inputs['Base Color'].default_value = (1, 0.85, 0.85, 1); cb.inputs['Roughness'].default_value = 1
cb.inputs['Emission Color'].default_value = (1, 0.45, 0.4, 1); cb.inputs['Emission Strength'].default_value = 0.35
M['cloud'] = cm
gm = bpy.data.materials.new('farground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.36, 0.07, 1)
gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1
M['far'] = gm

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

# ------------------------------------------------------------------ terrain
CX, CY = 3.3, 0.0
def hsh(ix, iy, k=0):
    random_state = (ix * 73856093) ^ (iy * 19349663) ^ (k * 83492791)
    return ((random_state * 2654435761) & 0xFFFFFFFF) / 0xFFFFFFFF

def hills(ix, iy):
    x, y = ix + 0.5, iy
    r = math.hypot(x - 1, y)
    if r < 21:
        return 0
    n = math.sin(x * 0.21 + 1.3) + math.sin(y * 0.17 + 0.5) + math.sin((x + y) * 0.11) + math.sin((x - y) * 0.07 + 2)
    return int(max(0, min(5, (r - 21) / 7 * (0.9 + 0.55 * n))))

def crater_depth(ix, iy):
    if ix < 2:
        return 0
    d = math.hypot(ix + 0.5 - CX, iy - CY)
    j = hsh(ix, iy) * 0.7
    if d < 1.35:
        return 2
    if d < 2.1 + j:
        return 1
    return 0

def h_before(ix, iy):
    return hills(ix, iy)
def h_after(ix, iy):
    return hills(ix, iy) - crater_depth(ix, iy)
def floor_after(x, y):
    return h_after(math.floor(x), math.floor(y + 0.5))

GX0, GX1, GY0, GY1 = -36, 40, -38, 38
def build_terrain(name, hf, after):
    F = []
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for ix in range(GX0, GX1):
        for iy in range(GY0, GY1):
            H = hf(ix, iy)
            x0, x1, y0, y1 = ix, ix + 1, iy - .5, iy + .5
            crat = after and crater_depth(ix, iy) > 0
            topm = 0
            if crat:
                topm = 3 if (crater_depth(ix, iy) == 2 and hsh(ix, iy, 3) < 0.4) else 2
            F.append(([(x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H)], uv, topm))
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = ix + dx, iy + dy
                if not (GX0 <= nx < GX1 and GY0 <= ny < GY1):
                    continue
                Hn = hf(nx, ny)
                for z in range(Hn, H):
                    mi = 1 if (z == H - 1 and not crat) else (3 if z < hills(ix, iy) - 2 else 2)
                    if dx == 1:
                        q = [(x1, y0, z), (x1, y1, z), (x1, y1, z + 1), (x1, y0, z + 1)]
                    elif dx == -1:
                        q = [(x0, y1, z), (x0, y0, z), (x0, y0, z + 1), (x0, y1, z + 1)]
                    elif dy == 1:
                        q = [(x1, y1, z), (x0, y1, z), (x0, y1, z + 1), (x1, y1, z + 1)]
                    else:
                        q = [(x0, y0, z), (x1, y0, z), (x1, y0, z + 1), (x0, y0, z + 1)]
                    F.append((q, uv, mi))
    return make_obj(name, F, [M['grass_top'], M['grass_side'], M['dirt'], M['stone']])

terr_a = build_terrain('terrain', h_before, False)
terr_b = build_terrain('terrain_crater', h_after, True)
hide(terr_a, EXP)
show(terr_b, EXP)

# far ground ring
B = 900
ring = []
uvq = [(0, 0), (1, 0), (1, 1), (0, 1)]
for (x0, x1, y0, y1) in [(-B, GX0, -B, B), (GX1, B, -B, B), (GX0, GX1, -B, GY0 - .5), (GX0, GX1, GY1 - .5, B)]:
    ring.append(([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], uvq, 0))
make_obj('far_ground', ring, [M['far']])

# trees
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
                if rad == 2 and abs(ax) == 2 and abs(ay) == 2 and hsh(ix + ax, iy + ay, dz) < 0.6:
                    continue
                if rad == 1 and dz == 1 and abs(ax) == 1 and abs(ay) == 1:
                    continue
                if ax == 0 and ay == 0 and dz < 0:
                    continue
                F += cube_faces(ix + ax + .5, iy + ay, top + dz + .5, 1, mis=(2, 2, 2))
    make_obj(f'tree_{ix}_{iy}', F, [M['log'], M['log_top'], M['leaves']])
    for ax in range(-1, 2):
        for ay in range(-1, 2):
            tree_cells.add((ix + ax, iy + ay))
for (tx, ty, th) in [(-15, 8, 5), (-19, -6, 6), (-9, 15, 5), (8, 14, 5), (-3, 18, 6), (20, 7, 5), (22, -9, 6), (14, 17, 5), (-13, -15, 5), (8, -17, 5), (26, 12, 6)]:
    tree(tx, ty, th)

# grass tufts and flowers
def tuft_faces(x, y, z, s=1.0):
    h = 0.5 * s
    uv = [(0, 1), (0, 0), (1, 0), (1, 1)]
    a = 0.42 * s
    return [([(x - a, y - a, z + s), (x - a, y - a, z), (x + a, y + a, z), (x + a, y + a, z + s)], uv, 0),
            ([(x - a, y + a, z + s), (x - a, y + a, z), (x + a, y - a, z), (x + a, y - a, z + s)], uv, 0)]
tf = {'tuft': [], 'poppy': [], 'dandelion': [], 'tuft_blast': []}
for ix in range(-24, 28):
    for iy in range(-24, 25):
        if math.hypot(ix - 1, iy) > 24 or (ix, iy) in tree_cells:
            continue
        if -4 <= ix <= 12 and abs(iy) <= 1:
            continue
        rr = hsh(ix, iy, 11)
        if rr > 0.2:
            continue
        x = ix + .5 + (hsh(ix, iy, 5) - .5) * 0.3
        y = iy + (hsh(ix, iy, 6) - .5) * 0.3
        z = hills(ix, iy)
        kind = 'tuft'
        if rr < 0.012: kind = 'poppy'
        elif rr < 0.024: kind = 'dandelion'
        if math.hypot(x - CX, y - CY) < 4.2 or (2 < x < 6 and -5 < y < 0):
            continue
        tf[kind] += tuft_faces(x, y, z)
for k, F in tf.items():
    if F:
        o = make_obj('plants_' + k, F, [M['tuft' if k == 'tuft_blast' else k]])
        if k == 'tuft_blast':
            hide(o, EXP)

# clouds
cim = Image.open(TEX + 'clouds.png').convert('RGBA')
CS, CZ, CT = 6.0, 46.0, 2.2
def cl(i, j):
    p = cim.getpixel((i % 256, j % 256))
    return p[3] > 0 and p[0] > 128
F = []
N = 56
for i in range(N):
    for j in range(N):
        if not cl(i, j):
            continue
        x0, y0 = (i - N / 2) * CS, (j - N / 2) * CS
        x1, y1, z0, z1 = x0 + CS, y0 + CS, CZ, CZ + CT
        F.append(([(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)], uvq, 0))
        F.append(([(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)], uvq, 0))
        if not cl(i + 1, j): F.append(([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], uvq, 0))
        if not cl(i - 1, j): F.append(([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], uvq, 0))
        if not cl(i, j + 1): F.append(([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], uvq, 0))
        if not cl(i, j - 1): F.append(([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], uvq, 0))
clouds = make_obj('clouds', F, [M['cloud']])
kloc(clouds, 1, (0, 0, 0)); kloc(clouds, END, (0, 6, 0))

# ------------------------------------------------------------------ sky, sun, lights
SUN_VIS = Vector((-1, 0.14, 0.15)).normalized()
SUN_DIR = Vector((-1, -0.62, 0.3)).normalized()
w = bpy.data.worlds.new('World'); scn.world = w; w.use_nodes = True
nt = w.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
tc = nt.nodes.new('ShaderNodeTexCoord')
sep = nt.nodes.new('ShaderNodeSeparateXYZ')
ramp = nt.nodes.new('ShaderNodeValToRGB')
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

sd = bpy.data.lights.new('Sun', 'SUN'); sd.energy = 5.0; sd.color = (1.0, 0.56, 0.27); sd.angle = R(3)
sun = bpy.data.objects.new('Sun', sd); col.objects.link(sun)
sun.rotation_euler = SUN_DIR.to_track_quat('Z', 'Y').to_euler()

hs = 46
sunq = make_obj('sun_disc', [([(-hs, hs, 0), (-hs, -hs, 0), (hs, -hs, 0), (hs, hs, 0)], [(0, 1), (0, 0), (1, 0), (1, 1)], 0)], [M['sun']])
sunq.location = SUN_VIS * 420
sunq.rotation_euler = (-SUN_VIS).to_track_quat('-Z', 'Y').to_euler()
sunq.color = (0, 0, 0, 1)
for a in ('visible_diffuse', 'visible_glossy', 'visible_shadow'):
    setattr(sunq, a, False)

fd = bpy.data.lights.new('Fill', 'AREA'); fd.size = 4; fd.color = (1.0, 0.8, 0.62); fd.energy = 0
fill = bpy.data.objects.new('Fill', fd); col.objects.link(fill)
fill.location = (5.5, -4.0, 3.0)
fill.rotation_euler = (Vector((0.5, -0.4, 1.2)) - Vector(fill.location)).to_track_quat('-Z', 'Y').to_euler()
fd.keyframe_insert('energy', frame=S6 - 1); fd.energy = 420; fd.keyframe_insert('energy', frame=S6)

bd = bpy.data.lights.new('Blast', 'POINT'); bd.color = (1.0, 0.6, 0.25); bd.energy = 0; bd.shadow_soft_size = 0.6
blast = bpy.data.objects.new('Blast', bd); col.objects.link(blast); blast.location = (2.8, 0, 1.4)
for f, e in [(EXP - 1, 0), (EXP, 26000), (EXP + 3, 12000), (EXP + 9, 2000), (EXP + 16, 0)]:
    bd.energy = e; bd.keyframe_insert('energy', frame=f)

# ------------------------------------------------------------------ Steve
sm = [M['steve']]
st_root = empty('steve_root')
st_root.scale = (0.94,) * 3
hips = empty('steve_hips', st_root, (0, 0, 12 * PX))
torso = make_obj('steve_torso', mc_box(-4, -2, 0, 8, 12, 4, 16, 16, 64, 64), sm, hips)
head = make_obj('steve_head', mc_box(-4, -4, 0, 8, 8, 8, 0, 0, 64, 64), sm, torso, (0, 0, 12 * PX))
def limb(name, parent, pivot, u, v, top_first, lower_caps):
    up = make_obj(name, mc_box(-2, -2, -4 if top_first else -6, 4, 12, 4, u, v, 64, 64, rows=(0, 6),
                               top_src='top', bot_src=lower_caps), sm, parent, [c * PX for c in pivot])
    lo = make_obj(name + '_lo', mc_box(-2, -2, -6, 4, 12, 4, u, v, 64, 64, rows=(6, 12),
                                       top_src=lower_caps, bot_src='bottom'), sm, up, (0, 0, (-4 if top_first else -6) * PX))
    return up, lo
armR, foreR = limb('steve_armR', torso, (-6, 0, 10), 40, 16, True, 'bottom')
armL, foreL = limb('steve_armL', torso, (6, 0, 10), 32, 48, True, 'bottom')
legR, shinR = limb('steve_legR', hips, (-2, 0, 0), 0, 16, False, 'top')
legL, shinL = limb('steve_legL', hips, (2, 0, 0), 16, 48, False, 'top')
armR.rotation_mode = 'ZYX'; armL.rotation_mode = 'ZYX'
thumb = make_obj('steve_thumb', mc_box(-0.9, -2.6, -0.2, 1.5, 1.9, 2.6, 0, 0, 64, 64, flat=(45, 30)), sm, foreR, (0.2 * PX, -2 * PX, -5.2 * PX))
kscale(thumb, 1, 0.0001)
held = make_obj('steve_held', cube_faces(0, 0, 0, 5.5 * PX), [M['cobble']], foreR, (0, -3.2 * PX, -6.5 * PX))
held.rotation_euler = (R(20), R(15), R(30))
kscale(held, 1, 0.0001)
faces = {}
for n in ['alert', 'panic', 'blink', 'lookA', 'lookB', 'happy', 'wink']:
    q = [((-4 * PX, -4.04 * PX, 8 * PX), (-4 * PX, -4.04 * PX, 0), (4 * PX, -4.04 * PX, 0), (4 * PX, -4.04 * PX, 8 * PX))]
    faces[n] = make_obj('steve_face_' + n, [(list(q[0]), [(0, 1), (0, 0), (1, 0), (1, 1)], 0)], [M['face_' + n]], head)
    kscale(faces[n], 1, 0.0001)
_face_now = ['normal']
def face(f, name):
    cur = _face_now[0]
    if cur == name:
        return
    if cur != 'normal':
        hide(faces[cur], f)
    if name != 'normal':
        show(faces[name], f)
    _face_now[0] = name

def leg_drop(th, sh):
    return (12 - (6 * math.cos(R(th)) + 6 * math.cos(R(sh - th)))) * PX

def P(f, **k):
    """Steve pose. aR/aL=(fwd,out,twist) fR/fL=bend lR/lL=(fwd,out) sR/sL=bend to=(lean,side,twist)
    hd=(down,tilt,turn) hp=(dz,lean[,side,twist]) root=(x,y,z,rotz)"""
    if 'aR' in k: a = k['aR']; krot(armR, f, (-a[0], a[1], a[2]))
    if 'aL' in k: a = k['aL']; krot(armL, f, (-a[0], -a[1], a[2]))
    if 'fR' in k: krot(foreR, f, (-k['fR'], 0, 0))
    if 'fL' in k: krot(foreL, f, (-k['fL'], 0, 0))
    if 'lR' in k: a = k['lR']; krot(legR, f, (-a[0], a[1], 0))
    if 'lL' in k: a = k['lL']; krot(legL, f, (-a[0], -a[1], 0))
    if 'sR' in k: krot(shinR, f, (k['sR'], 0, 0))
    if 'sL' in k: krot(shinL, f, (k['sL'], 0, 0))
    if 'to' in k: krot(torso, f, k['to'])
    if 'hd' in k: krot(head, f, k['hd'])
    if 'hp' in k:
        a = k['hp']
        dz = a[0]
        if dz == 'auto':
            dz = -min(leg_drop(k['lR'][0], k['sR']), leg_drop(k['lL'][0], k['sL']))
        kloc(hips, f, (0, 0, 12 * PX + dz))
        krot(hips, f, (a[1], a[2] if len(a) > 2 else 0, a[3] if len(a) > 3 else 0))
    if 'root' in k:
        a = k['root']
        kloc(st_root, f, a[:3]); krot(st_root, f, (0, 0, a[3]))

REST = dict(aR=(0, 4, 0), aL=(0, 4, 0), fR=6, fL=6, lR=(0, 0), lL=(0, 0), sR=0, sL=0, to=(0, 0, 0), hd=(-5, 0, 0), hp=(0, 0))
# --- shot 1: relaxed stretch facing the sunset
P(1, root=(0, 0, 0, -90), **REST)
P(10, to=(5, 0, 0), aR=(-8, 8, 0), aL=(-8, 8, 0), hd=(4, 0, 0), hp=(-0.02, 0))
P(24, to=(-9, 0, 0), aR=(168, 22, 0), aL=(168, 22, 0), fR=28, fL=28, hd=(-24, 0, 0), hp=(0.0, 0), root=(0, 0, 0.05, -90))
P(31, to=(-12, 3, 4), aR=(176, 30, 0), aL=(172, 26, 0), fR=14, fL=20, hd=(-28, 4, 6))
P(39, to=(-11, -3, -4), aR=(172, 26, 0), aL=(176, 30, 0), fR=20, fL=14, hd=(-27, -4, -6), root=(0, 0, 0.05, -90))
P(50, to=(7, 0, 0), aR=(-16, 10, 0), aL=(-16, 10, 0), fR=14, fL=14, hd=(9, 0, 0), hp=(-0.03, 0), root=(0, 0, 0, -90))
P(58, to=(1, 0, 0), aR=(2, 4, 0), aL=(2, 4, 0), fR=8, fL=8, hd=(-3, 0, 0), hp=(0, 0))
P(70, hd=(-4, 0, -10), to=(1, 0, -2))
# --- shot 2: hands on hips, creeper sneaks up
P(78, aR=(-12, 38, 80), aL=(-12, 38, -80), fR=88, fL=88, to=(-2, 2, -4), hd=(-6, 0, 12))
P(86, to=(-3, -2, 3), hd=(-6, 0, -10))
P(94, hd=(8, 0, -4), to=(1, -1, 2))
P(100, hd=(-5, 0, 0), to=(-2, 0, 0))
P(110, hd=(-5, 0, 2), to=(-2, 0, 0), aR=(-12, 38, 80), aL=(-12, 38, -80), fR=88, fL=88, hp=(0, 0))
face(112, 'alert')
P(113, hd=(-1, 0, 0), to=(-5, 0, 0), aR=(-6, 26, 40), aL=(-6, 26, -40), fR=50, fL=50, hp=(0.04, 0))
P(118, hd=(-1, 0, 0), to=(-5, 0, 0))
face(117, 'lookA')
P(128, hd=(0, 4, 38), to=(-4, 0, 10), aR=(-6, 16, 0), aL=(-6, 16, 0), fR=30, fL=30, root=(0, 0, 0, -90), hp=(0.04, 0), lR=(0, 0), lL=(0, 0), sR=0, sL=0)
# --- shot 3: whip around, panic
P(132, root=(0, 0, 0, -20), hd=(0, 0, 55), to=(0, 0, 22), aR=(15, 48, 0), aL=(15, 48, 0), fR=15, fL=15, lR=(22, 6), lL=(-16, 6), sR=20, sL=25, hp=(-0.05, 0))
P(136, root=(0, 0, 0, 70), hd=(-4, 0, 22), to=(-4, 0, 8), lR=(-12, 8), lL=(18, 8), sR=20, sL=10)
face(137, 'panic')
P(139, root=(0, 0, 0, 104), hd=(-10, 0, -8), to=(-12, 0, -8), aR=(30, 55, 0), aL=(30, 55, 0), fR=40, fL=40, lR=(4, 10), lL=(4, 10), sR=6, sL=6, hp=(0.03, 0))
P(142, root=(0, 0, 0, 90), hd=(-12, 0, 0), to=(-16, 0, 0), aR=(40, 40, 0), aL=(40, 40, 0), fR=70, fL=70)
P(145, root=(0, 0, 0, 90), hd=(-13, 0, 0), to=(-17, 0, 0), lR=(4, 10), lL=(4, 10), sR=6, sL=6, hp=(0.03, 0))
P(148, root=(0, 0, 0, 90), lR=(42, 10), lL=(42, 10), sR=75, sL=75, hp=('auto', 0), to=(14, 0, 0), aR=(-45, 22, 0), aL=(-45, 22, 0), fR=20, fL=20, hd=(6, 0, 0))
P(153, root=(-0.42, 0, 0.8, 90), lR=(65, 16), lL=(28, 16), sR=95, sL=105, hp=(0, -8), to=(-16, 0, 0), aR=(165, 42, 0), aL=(140, 55, 0), fR=30, fL=45, hd=(-22, 0, 0))
P(158, root=(-0.8, 0, 0, 90), lR=(46, 14), lL=(46, 14), sR=80, sL=80, hp=('auto', 0), to=(18, 0, 0), aR=(70, 60, 0), aL=(80, 60, 0), fR=20, fL=20, hd=(10, 0, 0))
P(161, lR=(14, 12), lL=(14, 12), sR=28, sL=28, hp=('auto', 0), to=(0, 0, 0), aR=(155, 30, 0), aL=(40, 55, 0), fR=35, fL=60, hd=(0, 0, -22))
P(164, aR=(45, 55, 0), aL=(155, 30, 0), fR=60, fL=35, hd=(0, 0, 22), to=(0, 0, 6))
show(held, 165)
# --- rapid wall building
ORDER = [(1, 0), (0, 0), (2, 0), (1, 1), (0, 1), (2, 1), (1, 2), (0, 2), (2, 2)]
T0 = 168
place_frames = []
for i, (j, kz) in enumerate(ORDER):
    t = T0 + 3 * i
    place_frames.append(t)
    y = j - 1
    hit = (58, 84, 122)[kz]
    hop = (0, 0.0, 0.3)[kz]
    P(t - 2, aR=(hit + 55, 10 - 14 * y, 0), fR=55, to=(2, 0, 22 * y), aL=(50 + 35 * (i % 2), 45, 0), fL=55,
      hd=((12, 0, -18)[kz], 0, 14 * y), lR=(20, 14), lL=(-8, 14), sR=34, sL=22, hp=('auto', 0), root=(-0.8, 0, hop * 0.6, 90))
    P(t, aR=(hit, 6 - 18 * y, 0), fR=6, to=((16, 10, 2)[kz], 0, 26 * y), root=(-0.8, 0, hop, 90),
      lR=(28, 14), lL=(-4, 14), sR=48, sL=22, hp=('auto', 0))
TW = place_frames[-1]
hide(held, TW + 2)
P(TW + 3, root=(-0.8, 0, 0, 90), aR=(90, 30, 0), aL=(90, 30, 0), fR=30, fL=30, to=(6, 0, 0), hd=(-10, 0, 0), lR=(10, 12), lL=(10, 12), sR=20, sL=20, hp=('auto', 0))
face(TW + 5, 'blink')
DUCK = dict(lR=(78, 10), lL=(78, 10), sR=118, sL=118, to=(36, 0, 0), hd=(26, 0, 0), aR=(150, 20, 70), aL=(150, 20, -70), fR=112, fL=112)
P(TW + 8, root=(-0.45, 0, 0, 90), hp=('auto', 0), **DUCK)
for f in range(TW + 10, EXP, 2):
    s = 1 if (f // 2) % 2 else -1
    krot(torso, f, (36 + s, 0, 2.5 * s)); krot(head, f, (26, 0, -4 * s))
P(EXP - 1, root=(-0.45, 0, 0, 90), hp=('auto', 0), **DUCK)
# --- blown back
face(EXP + 1, 'panic')
P(EXP + 2, root=(-0.75, 0, 0.35, 90), hp=(-0.2, -32), lR=(62, 12), lL=(50, 12), sR=25, sL=40, to=(12, 0, 0), hd=(22, 0, 0), aR=(85, 32, 0), aL=(85, 32, 0), fR=12, fL=12)
P(EXP + 8, root=(-1.75, 0, 1.0, 90), hp=(-0.4, -78), lR=(84, 16), lL=(52, 16), sR=30, sL=64, to=(6, 0, 0), hd=(14, 0, 0), aR=(125, 44, 0), aL=(125, 44, 0), fR=10, fL=10)
LY = -0.61
P(EXP + 15, root=(-2.6, 0, 0, 90), hp=(LY, -90), lR=(72, 10), lL=(86, 10), sR=22, sL=44, to=(0, 0, 0), hd=(0, 0, 0), aR=(20, 78, 0), aL=(20, 78, 0), fR=10, fL=10)
face(EXP + 16, 'blink')
P(EXP + 18, root=(-2.85, 0, 0.14, 90), lR=(50, 12), lL=(64, 12))
P(EXP + 21, root=(-3.0, 0, 0, 90), hp=(LY, -90))
P(EXP + 29, lR=(0, 12), lL=(4, 16), sR=0, sL=8, aR=(6, 72, 0), aL=(6, 66, 0), hd=(0, 0, 14), hp=(LY, -90), to=(0, 0, 0))
P(EXP + 44, lR=(0, 12), lL=(4, 16), sR=0, sL=8, aR=(6, 72, 0), aL=(6, 66, 0), hd=(0, 0, 14), hp=(LY, -90), to=(0, 0, 0), root=(-3.0, 0, 0, 90))
face(EXP + 47, 'alert')
P(EXP + 57, hp=(LY, -14), lR=(76, 12), lL=(76, 12), sR=4, sL=4, to=(12, 0, 0), hd=(12, 0, 0), aR=(-34, 22, 0), aL=(-34, 22, 0), fR=6, fL=6)
face(EXP + 60, 'blink')
for f, a in [(EXP + 61, 30), (EXP + 64, -30), (EXP + 67, 22), (EXP + 70, -12), (EXP + 73, 0)]:
    krot(head, f, (8, 0, a))
face(EXP + 70, 'alert')
P(S6 - 1, hd=(-6, 0, 0), to=(6, 0, 0), hp=(LY, -14), lR=(76, 12), lL=(76, 12), sR=4, sL=4, aR=(-34, 22, 0), aL=(-34, 22, 0), root=(-3.0, 0, 0, 90))
# --- final shot: peek over the rubble, thumbs up
SX, SY, SR = 0.28, -0.42, 75
KN = dict(lR=(12, 8), lL=(12, 8), sR=100, sL=100)
P(S6, root=(SX, SY, -0.8, SR), hp=(-0.24, 0), to=(25, 0, 0), hd=(-12, 0, 0), aR=(60, 20, 0), aL=(60, 20, 0), fR=60, fL=60, **KN)
P(S6 + 16, root=(SX, SY, -0.8, SR), hp=(-0.24, 0), to=(25, 0, 0), hd=(-12, 0, 0), aL=(60, 20, 0), fL=60)
# left hand grabs the top
P(S6 + 21, aL=(138, 8, 0), fL=30)
P(S6 + 24, aL=(118, 8, 0), fL=22)
P(S6 + 30, root=(SX, SY, -0.2, SR), to=(20, 0, 0), hd=(-10, 0, 0), aL=(112, 8, 0), fL=40)
P(S6 + 36, root=(SX, SY, -0.17, SR), hd=(-8, 0, 0))
face(S6 + 38, 'lookA'); P(S6 + 40, hd=(-8, 0, -24))
P(S6 + 46, hd=(-8, 0, -24))
face(S6 + 48, 'lookB'); P(S6 + 50, hd=(-8, 0, 24))
P(S6 + 56, hd=(-8, 0, 24))
face(S6 + 58, 'alert'); P(S6 + 60, hd=(-6, 0, 0), root=(SX, SY, -0.17, SR), to=(20, 0, 0), aL=(112, 8, 0), fL=40, aR=(60, 20, 0), fR=60, hp=(-0.24, 0), **KN)
face(S6 + 62, 'blink'); face(S6 + 64, 'alert')
P(S6 + 67, root=(SX, SY, -0.3, SR), to=(26, 0, 0), hd=(-2, 0, 0))
face(S6 + 69, 'happy')
P(S6 + 73, root=(SX, SY, 0.16, SR), hp=(-0.03, 0), lR=(14, 8), lL=(14, 8), sR=28, sL=28, to=(8, 0, -6), hd=(-10, 5, 4), aR=(120, 16, 0), fR=4, aL=(-25, 30, -70), fL=80)
P(S6 + 77, root=(SX, SY, 0.02, SR), to=(13, 0, -8), hd=(-7, 6, 6), aR=(92, 16, 0), fR=10)
P(S6 + 82, root=(SX, SY, 0.05, SR), to=(11, 0, -7), hd=(-8, 6, 5), aR=(98, 16, 0), fR=6)
kscale(thumb, S6 + 73, 0.0001); kscale(thumb, S6 + 76, 1.35); kscale(thumb, S6 + 79, 0.92); kscale(thumb, S6 + 82, 1.0)
for f, d in [(S6 + 90, 2), (S6 + 96, -2), (S6 + 102, 1.5), (S6 + 108, 0)]:
    P(f, aR=(98 + d * 2, 16, 0), hd=(-8 + d, 6, 5), to=(11 + d * 0.5, 0, -7))
face(S6 + 98, 'wink'); face(S6 + 105, 'happy')
P(END, aR=(98, 16, 0), hd=(-8, 6, 5), to=(11, 0, -7), root=(SX, SY, 0.05, SR))

# ------------------------------------------------------------------ Creeper
cmats = [M['creeper']]
cr_root = empty('creeper_root')
cbody = make_obj('creeper_body', mc_box(-4, -2, 0, 8, 12, 4, 16, 16, 64, 32), cmats, cr_root, (0, 0, 6 * PX))
chead = make_obj('creeper_head', mc_box(-4, -4, 0, 8, 8, 8, 0, 0, 64, 32), cmats, cbody, (0, 0, 12 * PX))
clegs = []
for nm, lx, ly in [('FR', -2, -4), ('FL', 2, -4), ('BR', -2, 4), ('BL', 2, 4)]:
    clegs.append(make_obj('creeper_leg' + nm, mc_box(-2, -2, -6, 4, 6, 4, 0, 16, 64, 32), cmats, cr_root, (lx * PX, ly * PX, 6 * PX)))

step_frames = []
def cwalk(f0, f1, x0, x1, y0, y1, amp=24, per=5):
    kloc(cr_root, f0, (x0, y0, 0)); kloc(cr_root, f1, (x1, y1, 0))
    f = f0; s = 1
    for lg in clegs: krot(lg, f0, (0, 0, 0))
    krot(cbody, f0, (0, 0, 0))
    while f + per <= f1:
        f += per
        last = f + per > f1
        a = 0 if last else amp * s
        krot(clegs[0], f, (a, 0, 0)); krot(clegs[3], f, (a, 0, 0))
        krot(clegs[1], f, (-a, 0, 0)); krot(clegs[2], f, (-a, 0, 0))
        krot(cbody, f, (0 if last else 5, (0 if last else 3 * s), 0))
        step_frames.append(f)
        s = -s
krot(cr_root, 1, (0, 0, -90))
krot(chead, 1, (0, 0, 0))
cwalk(2, 22, 10.4, 8.8, 0.7, 0.6)
krot(chead, 22, (0, 0, 0)); krot(chead, 25, (0, 6, 28)); krot(chead, 29, (0, -6, -24)); krot(chead, 32, (4, 0, 0))
cwalk(32, 52, 8.8, 6.9, 0.6, 0.45)
krot(chead, 52, (4, 0, 0)); krot(chead, 57, (-4, 0, 30)); krot(chead, 62, (-4, 0, -26)); krot(chead, 67, (-6, 10, 0)); krot(chead, 70, (-6, 10, 0))
cwalk(72, 87, 6.5, 5.0, 0.4, 0.25, per=4)
krot(chead, 87, (0, 0, 0)); krot(chead, 90, (-4, -12, 14)); krot(chead, 95, (-4, -12, 14)); krot(chead, 97, (0, 0, 0))
cwalk(97, 111, 5.0, 3.35, 0.25, 0.05, per=4)
cwalk(113, 123, 3.35, 2.8, 0.05, 0.0, amp=12, per=5)
krot(cbody, 113, (0, 0, 0)); krot(cbody, 123, (11, 0, 0)); krot(cbody, 128, (13, 0, 0))
krot(chead, 113, (0, 0, 0)); krot(chead, 123, (-16, 12, 0)); krot(chead, 139, (-18, 13, 0))
krot(chead, 143, (-14, -16, 0)); krot(chead, FUSE - 1, (-14, -16, 0))
krot(cbody, FUSE - 2, (13, 0, 0)); krot(cbody, FUSE + 3, (-3, 0, 0)); krot(cbody, FUSE + 7, (0, 0, 0))
krot(chead, FUSE + 4, (0, 0, 0))
kloc(cr_root, FUSE, (2.8, 0, 0)); kloc(cr_root, EXP, (2.8, 0, 0))
# fuse: flashing + swelling
fl = M['creeper'].node_tree.nodes['Flash'].outputs[0]
def kflash(f, v):
    fl.default_value = v; fl.keyframe_insert('default_value', frame=f)
kflash(1, 0); kflash(FUSE - 1, 0)
f = FUSE; per = 11.0; flash_on = []
while f < EXP - 5:
    fi = int(round(f))
    kflash(fi - 1, 0); kflash(fi, 1); kflash(fi + int(max(2, per * 0.45)), 1); kflash(fi + int(max(2, per * 0.45)) + 1, 0)
    flash_on.append((fi, fi + int(max(2, per * 0.45))))
    f += per; per = max(4.0, per * 0.84)
kflash(EXP - 4, 1); kflash(EXP, 1)
kscale(cr_root, 1, 1.0); kscale(cr_root, FUSE - 1, 1.0)
for f in range(FUSE, EXP):
    p = (f - FUSE) / (EXP - 1 - FUSE)
    on = any(a <= f <= b for a, b in flash_on) or f >= EXP - 4
    s = 1 + 0.2 * p * p + (0.07 + 0.08 * p) * (1 if on else 0)
    if f >= EXP - 4:
        s = 1.27 + 0.1 * (f - (EXP - 4))
    cr_root.scale = (s * (1.04 if on else 1), s * (1.04 if on else 1), s * (0.97 if on else 1))
    cr_root.keyframe_insert('scale', frame=f)
    if p > 0.55:
        krot(cr_root, f, (random.uniform(-2, 2) * p, random.uniform(-2, 2) * p, -90 + random.uniform(-3, 3) * p))
kscale(cr_root, EXP, 0.0001)

# ------------------------------------------------------------------ wall, rubble, fragments
wall = {}
for i, (j, kz) in enumerate(ORDER):
    b = make_obj(f'wall_{j}_{kz}', cube_faces(0, 0, 0, 1), [M['cobble']])
    c = (1.5, j - 1, kz + .5)
    b.location = c
    t = place_frames[i]
    kscale(b, 1, 0.0001); kscale(b, t - 1, 0.0001); kscale(b, t, 0.6); kscale(b, t + 2, 1.13); kscale(b, t + 4, 0.97); kscale(b, t + 6, 1.0)
    kloc(b, t, (c[0] - 0.25, c[1], c[2])); kloc(b, t + 2, c)
    wall[(j, kz)] = b
KEEP = {(0, 0): ((1.22, -1.06, 0.5), (4, -3, 14)), (1, 0): ((1.3, 0.1, 0.5), (-3, 5, -9))}
for key, b in wall.items():
    c = Vector(b.location)
    if key in KEEP:
        tgt, rot = KEEP[key]
        kloc(b, EXP - 1, c); krot(b, EXP - 1, (0, 0, 0))
        kloc(b, EXP + 3, ((c.x + tgt[0]) / 2 - 0.05, tgt[1], 0.78)); krot(b, EXP + 3, [a * 1.6 for a in rot])
        kloc(b, EXP + 7, tgt); krot(b, EXP + 7, rot)
        kloc(b, EXP + 9, (tgt[0], tgt[1], 0.56)); kloc(b, EXP + 11, tgt)
    else:
        kscale(b, EXP - 1, 1.0); kscale(b, EXP, 0.0001)
# hand placed rubble chunks that fall into place
CH = [((1.75, -1.8, 0.25), (0, 0, 28), 0.5), ((1.36, 0.36, 1.25), (0, 0, -20), 0.5), ((0.62, 0.86, 0.25), (0, 0, 50), 0.5),
      ((1.3, 1.05, 0.25), (0, 0, 38), 0.5), ((0.95, -1.95, 0.25), (0, 0, 12), 0.5), ((1.62, -0.42, 0.19), (0, 0, 65), 0.38)]
for i, (pos, rot, s) in enumerate(CH):
    q = random.choice([(0, 0, .5, .5), (.5, 0, 1, .5), (0, .5, .5, 1), (.5, .5, 1, 1)])
    o = make_obj(f'rubble_{i}', cube_faces(0, 0, 0, s, q), [M['cobble']])
    show(o, EXP + 2)
    t1 = EXP + 12 + i * 2
    kloc(o, EXP + 2, (pos[0] + random.uniform(-.8, .2), pos[1] + random.uniform(-.5, .5), pos[2] + 2.2 + i * 0.3))
    krot(o, EXP + 2, (random.uniform(-200, 200), random.uniform(-200, 200), 0))
    kloc(o, t1 - 5, (pos[0] - 0.1, pos[1], pos[2] + 1.6));
    kloc(o, t1, pos); krot(o, t1, rot)
    kloc(o, t1 + 2, (pos[0], pos[1], pos[2] + 0.1)); kloc(o, t1 + 4, pos)

frag_meshes = {}
def frag_obj(name, matname, s):
    q = random.choice([(0, 0, .5, .5), (.5, 0, 1, .5), (0, .5, .5, 1), (.5, .5, 1, 1)])
    return make_obj(name, cube_faces(0, 0, 0, s, q), [M[matname]])
EC = Vector((2.8, 0, 0.9))
G = 24.0
land_frames = []
def simulate(o, p, v, s, f0):
    p = Vector(p); v = Vector(v)
    rot = Vector((random.uniform(0, 6), random.uniform(0, 6), random.uniform(0, 6)))
    av = Vector((random.uniform(-14, 14), random.uniform(-14, 14), random.uniform(-14, 14)))
    kscale(o, 1, 0.0001); kscale(o, f0 - 1, 0.0001); kscale(o, f0, 1)
    rest = False
    last = f0
    for f in range(f0, min(END, f0 + 85) + 1):
        o.location = p; o.rotation_euler = rot
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        last = f
        if rest:
            break
        for _ in range(2):
            dt = 1 / 60
            v.z -= G * dt
            p = p + v * dt
            rot = rot + av * dt
            fl_ = floor_after(p.x, p.y) + s / 2
            if p.z < fl_:
                p.z = fl_
                if abs(v.z) > 2.0:
                    land_frames.append((f, abs(v.z)))
                v.z = -v.z * 0.32; v.x *= 0.55; v.y *= 0.55; av *= 0.45
                if v.length < 1.1:
                    rest = True; v = Vector((0, 0, 0)); av = Vector((0, 0, 0))
    return last
nfrag = 0
for key, b in wall.items():
    if key in KEEP:
        continue
    c = Vector(b.location)
    for sx in (-.25, .25):
        for sy in (-.25, .25):
            for sz in (-.25, .25):
                p = c + Vector((sx, sy, sz))
                d = (p - EC); d.z *= 0.6
                dist = max(d.length, 0.6)
                dirv = d.normalized()
                sp = random.uniform(5, 12) / (0.6 + 0.35 * dist)
                v = dirv * sp + Vector((random.uniform(-2.2, 0.6), random.uniform(-2.5, 2.5), random.uniform(3.5, 9)))
                if random.random() < 0.22:
                    v.y -= random.uniform(3, 6)   # toward the wide camera
                s = random.choice([0.5, 0.42, 0.34, 0.3])
                o = frag_obj(f'frag_w{nfrag}', 'cobble', s); nfrag += 1
                last = simulate(o, p, v, s, EXP)
                if random.random() < 0.5 or (p.x + v.x * 0.5 > 0.9 and abs(p.y) < 1.6):
                    tv = last + random.randint(4, 30)
                    if tv + 6 < END:
                        kscale(o, tv, 1); kscale(o, tv + 6, 0.0001)
for i in range(46):
    ang = random.uniform(0, 2 * math.pi); rr = random.uniform(0.2, 2.2)
    p = Vector((CX + math.cos(ang) * rr, CY + math.sin(ang) * rr, random.uniform(0.0, 0.5)))
    if p.x < 2.1: p.x = 2.1 + random.uniform(0, 1)
    out = Vector((math.cos(ang), math.sin(ang), 0))
    v = out * random.uniform(1.5, 6.5) + Vector((0, 0, random.uniform(6, 13.5)))
    s = random.choice([0.4, 0.3, 0.25, 0.2])
    o = frag_obj(f'frag_d{i}', random.choice(['dirt', 'dirt', 'dirt', 'grass_top', 'stone']), s)
    last = simulate(o, p, v, s, EXP + random.randint(0, 1))
    if random.random() < 0.6:
        tv = last + random.randint(4, 30)
        if tv + 6 < END:
            kscale(o, tv, 1); kscale(o, tv + 6, 0.0001)

# ------------------------------------------------------------------ cameras
def look(pos, tgt, roll=0.0):
    e = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    if roll:
        m = e.to_matrix() @ Matrix.Rotation(R(roll), 3, 'Z')
        e = m.to_euler()
    return e
cams = {}
def cam(name, keys):
    cd = bpy.data.cameras.new(name); cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 2000
    o = bpy.data.objects.new(name, cd); col.objects.link(o)
    prev = None
    for f, pos, tgt, lens in keys:
        o.location = pos
        e = look(pos, tgt)
        if prev: e.make_compatible(prev)
        o.rotation_euler = e; prev = e.copy()
        cd.lens = lens
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('lens', frame=f)
    cams[name] = o
    return o
c1 = cam('cam1_sunset', [(1, (11.4, -2.3, 2.5), (-3, 0.5, 1.5), 30), (70, (10.4, -2.0, 2.2), (-3, 0.5, 1.45), 32)])
c2 = cam('cam2_front', [(S2, (-4.9, -2.7, 1.2), (0.9, 0.25, 1.35), 38), (112, (-4.3, -2.3, 1.25), (0.9, 0.2, 1.4), 42), (128, (-3.9, -2.1, 1.3), (0.7, 0.1, 1.45), 46)])
c3 = cam('cam3_side', [(S3, (0.6, -7.0, 1.5), (0.9, 0, 1.25), 32), (146, (0.9, -7.2, 1.6), (0.9, 0, 1.3), 31), (158, (1.6, -7.5, 2.3), (0.8, 0, 1.4), 30),
                       (176, (3.5, -7.3, 3.5), (0.9, 0, 1.3), 30), (S4 - 1, (3.9, -6.9, 3.8), (1.0, 0, 1.25), 32)])
c4 = cam('cam4_creeper', [(S4, (4.1, -3.1, 0.4), (2.6, 0.0, 1.2), 24), (EXP - 1, (3.8, -2.6, 0.45), (2.6, 0.0, 1.35), 27)])
c5 = cam('cam5_wide', [(EXP, (0.2, -10.5, 3.2), (0.8, 0, 1.4), 27), (EXP + 40, (-0.6, -11.0, 3.0), (-0.2, 0, 1.2), 28), (S6 - 1, (-1.2, -10.2, 2.6), (-0.8, 0, 1.0), 30)])
c6 = cam('cam6_final', [(S6, (5.0, -1.72, 0.92), (0.6, -0.42, 1.22), 30), (S6 + 66, (4.8, -1.66, 0.98), (0.6, -0.42, 1.25), 31),
                        (S6 + 100, (3.6, -1.62, 1.62), (0.62, -0.62, 1.46), 42), (END, (3.5, -1.6, 1.64), (0.62, -0.62, 1.47), 44)])
# camera shake on the explosion
random.seed(3)
for f in range(EXP, EXP + 34):
    scn.frame_set(f)
    a = math.exp(-(f - EXP) / 9.0)
    c5.location = Vector(c5.location) + Vector((random.uniform(-1, 1), 0, random.uniform(-1, 1))) * 0.28 * a
    e = c5.rotation_euler.copy(); e.z += random.uniform(-1, 1) * 0.02 * a; e.x += random.uniform(-1, 1) * 0.02 * a
    c5.rotation_euler = e
    c5.keyframe_insert('location', frame=f); c5.keyframe_insert('rotation_euler', frame=f)
# little pre-blast rumble on the creeper closeup
for f in range(S4, EXP):
    scn.frame_set(f)
    c4.location = Vector(c4.location) + Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1))) * 0.015 * (f - S4 + 2) / 6
    c4.keyframe_insert('location', frame=f)
SHOTS = [(S1, 'cam1_sunset'), (S2, 'cam2_front'), (S3, 'cam3_side'), (S4, 'cam4_creeper'), (EXP, 'cam5_wide'), (S6, 'cam6_final')]
for f, n in SHOTS:
    mk = scn.timeline_markers.new(n, frame=f); mk.camera = cams[n]
scn.camera = c1
scn['shots'] = json.dumps(SHOTS)

# ------------------------------------------------------------------ sprites (explosion, smoke)
proxy = empty('cam_proxy')
for f in range(EXP - 1, END + 1):
    scn.frame_set(f)
    cname = [n for s, n in SHOTS if s <= f][-1]
    proxy.rotation_euler = cams[cname].matrix_world.to_euler()
    proxy.keyframe_insert('rotation_euler', frame=f)
quad = [([(-.5, .5, 0), (-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0)], [(0, 1), (0, 0), (1, 0), (1, 1)], 0)]
random.seed(11)
def sprite(name, mat, nfr, f0, life, p0, p1, s0, s1, alpha=1.0):
    o = make_obj(name, quad, [M[mat]])
    c = o.constraints.new('COPY_ROTATION'); c.target = proxy
    for a in ('visible_diffuse', 'visible_glossy', 'visible_shadow'):
        setattr(o, a, False)
    kscale(o, 1, 0.0001); kscale(o, f0 - 1, 0.0001); kscale(o, f0, s0); kscale(o, f0 + life - 1, s1); kscale(o, f0 + life, 0.0001)
    kloc(o, f0, p0); kloc(o, f0 + life, p1)
    for f in range(f0, f0 + life):
        idx = min(nfr - 1, int((f - f0) / life * nfr))
        o.color = (idx / nfr, 0, 0, alpha)
        o.keyframe_insert('color', frame=f)
    return o
fo = sprite('flash', 'flash', 1, EXP, 6, (2.8, -0.3, 1.2), (2.8, -0.3, 1.2), 7, 12)
for f, a in [(EXP, 1), (EXP + 2, 0.85), (EXP + 5, 0.0)]:
    fo.color = (0, 0, 0, a); fo.keyframe_insert('color', frame=f)
for i in range(18):
    d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.2, 1))).normalized() * random.uniform(0.2, 2.1)
    p0 = Vector((2.7, -0.2, 1.1)) + d
    sprite(f'expl_{i}', 'explosion', 16, EXP + random.randint(0, 7), random.randint(18, 26), p0, p0 + d * 0.5 + Vector((0, 0, .3)), random.uniform(2.0, 3.2), random.uniform(3.0, 4.6))
for i in range(30):
    p0 = Vector((CX + random.uniform(-2.3, 1.8), CY + random.uniform(-2, 2), random.uniform(0.0, 1.4)))
    sprite(f'smoke_{i}', 'smoke', 12, EXP + random.randint(5, 40), random.randint(30, 58), p0, p0 + Vector((random.uniform(-.6, .2), random.uniform(-.3, .3), random.uniform(1.6, 3.6))), random.uniform(1.0, 1.8), random.uniform(1.8, 3.0), 0.9)
for i in range(16):
    p0 = Vector((CX + random.uniform(-1.3, 1.4), CY + random.uniform(-1.6, 1.8), random.uniform(-1.2, 0.0)))
    sprite(f'wisp_{i}', 'smoke', 12, S6 - 20 + random.randint(0, 95), random.randint(40, 62), p0, p0 + Vector((random.uniform(-.3, .3), random.uniform(0.2, .7), random.uniform(1.6, 3.0))), random.uniform(0.5, 0.9), random.uniform(1.0, 1.6), 0.75)

# ------------------------------------------------------------------ render settings
r = scn.render
r.engine = 'CYCLES'
r.resolution_x, r.resolution_y = RES
r.film_transparent = False
cy = scn.cycles
cy.samples = SAMPLES
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
cy.use_denoising = True
cy.max_bounces = 2; cy.diffuse_bounces = 1; cy.glossy_bounces = 0; cy.transmission_bounces = 0; cy.transparent_max_bounces = 10
cy.sample_clamp_indirect = 4.0
cy.caustics_reflective = False; cy.caustics_refractive = False
scn.view_settings.view_transform = 'AgX'; scn.view_settings.exposure = 0.55
try:
    scn.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e:
    print('look', e)
r.use_persistent_data = True

json.dump({'steps': step_frames, 'place': place_frames, 'lands': land_frames[:400], 'EXP': EXP, 'FUSE': FUSE, 'S6': S6, 'END': END},
          open(os.path.join(BUILD, 'events.json'), 'w'))
scn.frame_set(1)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('saved', len(bpy.data.objects), 'objects')
