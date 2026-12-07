import bpy, bmesh, math, random, os, sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.environ.get('OUT', os.path.join(HERE, 'out')) + '/'
TEX = W + 'tex/'
S = 1 / 16
FPS = 24
F_END = 312
E_FRAME = 168
random.seed(11)
D2R = math.radians

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = F_END
COL = scene.collection

PREF = bpy.context.preferences.edit


def interp(kind):
    PREF.keyframe_new_interpolation_type = kind


interp('BEZIER')

_imgs = {}


def img(name):
    if name not in _imgs:
        im = bpy.data.images.load(TEX + name + '.png')
        im.colorspace_settings.name = 'sRGB'
        im.pack()
        _imgs[name] = im
    return _imgs[name]


def mat_tex(name, tex, alpha=False, rough=0.95, emit_white=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = img(tex)
    tx.interpolation = 'Closest'
    nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    try:
        bs.inputs['Specular IOR Level'].default_value = 0.15
    except Exception:
        pass
    if alpha:
        nt.links.new(tx.outputs['Alpha'], bs.inputs['Alpha'])
    bs.inputs['Emission Color'].default_value = (1, 1, 1, 1)
    bs.inputs['Emission Strength'].default_value = 0.0
    nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m


def mat_col(name, col, rough=0.9, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bs.inputs['Base Color'].default_value = (col[0], col[1], col[2], 1)
    bs.inputs['Roughness'].default_value = rough
    if emit > 0:
        bs.inputs['Emission Color'].default_value = (col[0], col[1], col[2], 1)
        bs.inputs['Emission Strength'].default_value = emit
    nt.links.new(bs.outputs['BSDF'], out.inputs['Surface'])
    return m


def empty(name, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.empty_display_size = 0.1
    COL.objects.link(o)
    o.parent = parent
    o.location = loc
    return o


def obj(name, mesh, mat=None, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, mesh)
    COL.objects.link(o)
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                mesh.materials.append(m)
        else:
            mesh.materials.append(mat)
    o.parent = parent
    o.location = loc
    return o


class MB:
    def __init__(self):
        self.v = []
        self.f = []
        self.uv = []
        self.mi = []

    def quad(self, p0, p1, p2, p3, uv, mi=0):
        b = len(self.v)
        self.v += [tuple(p0), tuple(p1), tuple(p2), tuple(p3)]
        self.f.append((b, b + 1, b + 2, b + 3))
        self.uv += uv
        self.mi.append(mi)

    def build(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.update()
        layer = me.uv_layers.new(name='UV')
        for i, uv in enumerate(self.uv):
            layer.data[i].uv = uv
        for i, p in enumerate(me.polygons):
            p.material_index = self.mi[i]
            p.use_smooth = False
        return me


def box_mesh(name, size, uv0, tw, th, inflate=0.0):
    w, d, h = size
    u, v = uv0
    hw, hd, hh = w / 2 + inflate, d / 2 + inflate, h / 2 + inflate
    faces = [
        ((0, -1, 0), (1, 0, 0), (0, 0, 1), hw, hh, (u + d, v + d, w, h), hd),
        ((0, 1, 0), (-1, 0, 0), (0, 0, 1), hw, hh, (u + 2 * d + w, v + d, w, h), hd),
        ((-1, 0, 0), (0, -1, 0), (0, 0, 1), hd, hh, (u, v + d, d, h), hw),
        ((1, 0, 0), (0, 1, 0), (0, 0, 1), hd, hh, (u + d + w, v + d, d, h), hw),
        ((0, 0, 1), (1, 0, 0), (0, 1, 0), hw, hd, (u + d, v, w, d), hh),
        ((0, 0, -1), (1, 0, 0), (0, -1, 0), hw, hd, (u + d + w, v, w, d), hh),
    ]
    mb = MB()
    for n, R, U, hr, hu, rect, hn in faces:
        c = Vector(n) * hn
        R = Vector(R)
        U = Vector(U)
        bl = c - R * hr - U * hu
        br = c + R * hr - U * hu
        tr = c + R * hr + U * hu
        tl = c - R * hr + U * hu
        x0, y0, rw, rh = rect
        x1, y1 = x0 + rw, y0 + rh
        uv = [(x0 / tw, 1 - y1 / th), (x1 / tw, 1 - y1 / th), (x1 / tw, 1 - y0 / th), (x0 / tw, 1 - y0 / th)]
        mb.quad([a * S for a in bl], [a * S for a in br], [a * S for a in tr], [a * S for a in tl], uv)
    return mb.build(name)


def cube_mesh(name, size=1.0, window=None, center=(0, 0, 0)):
    h = size / 2
    mb = MB()
    cx, cy, cz = center
    P = lambda x, y, z: (x + cx, y + cy, z + cz)
    quads = [
        ((-h, -h, -h), (h, -h, -h), (h, -h, h), (-h, -h, h)),
        ((h, h, -h), (-h, h, -h), (-h, h, h), (h, h, h)),
        ((-h, h, -h), (-h, -h, -h), (-h, -h, h), (-h, h, h)),
        ((h, -h, -h), (h, h, -h), (h, h, h), (h, -h, h)),
        ((-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)),
        ((h, -h, -h), (-h, -h, -h), (-h, h, -h), (h, h, -h)),
    ]
    for q in quads:
        if window:
            ws = window
            ox = random.randint(0, 16 - ws)
            oy = random.randint(0, 16 - ws)
            u0, u1 = ox / 16, (ox + ws) / 16
            v0, v1 = oy / 16, (oy + ws) / 16
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        else:
            uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        mb.quad(P(*q[0]), P(*q[1]), P(*q[2]), P(*q[3]), uv)
    return mb.build(name)


def grass_block_mesh(name):
    mb = MB()
    h = 0.5
    sides = [
        ((-h, -h, -h), (h, -h, -h), (h, -h, h), (-h, -h, h)),
        ((h, h, -h), (-h, h, -h), (-h, h, h), (h, h, h)),
        ((-h, h, -h), (-h, -h, -h), (-h, -h, h), (-h, h, h)),
        ((h, -h, -h), (h, h, -h), (h, h, h), (h, -h, h)),
    ]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for q in sides:
        mb.quad(*q, uv, 1)
    mb.quad((-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h), uv, 0)
    mb.quad((h, -h, -h), (-h, -h, -h), (-h, h, -h), (h, h, -h), uv, 2)
    return mb.build(name)


# ---------------------------------------------------------------- materials
M = {}
M['grass_top'] = mat_tex('grass_top', 'grass_top')
M['grass_side'] = mat_tex('grass_side', 'grass_side')
M['dirt'] = mat_tex('dirt', 'dirt')
M['coarse'] = mat_tex('coarse', 'coarse_dirt')
M['cobble'] = mat_tex('cobble', 'cobblestone')
M['log'] = mat_tex('log', 'oak_log')
M['logtop'] = mat_tex('logtop', 'oak_log_top')
M['leaves'] = mat_tex('leaves', 'leaves', alpha=True)
M['tuft'] = mat_tex('tuft', 'short_grass', alpha=True)
M['dandelion'] = mat_tex('dandelion', 'dandelion', alpha=True)
M['poppy'] = mat_tex('poppy', 'poppy', alpha=True)
M['steve'] = mat_tex('steve', 'steve', rough=0.85, alpha=True)
M['creeper'] = mat_tex('creeper', 'creeper', rough=0.9)
M['white'] = mat_col('white', (0.95, 0.95, 0.95))
M['black'] = mat_col('black', (0.01, 0.01, 0.015))
M['mouth'] = mat_col('mouth', (0.06, 0.025, 0.02))
M['brow'] = mat_col('brow', (0.11, 0.06, 0.03))
M['skin'] = mat_col('skin', (0.60, 0.38, 0.29))
M['scorch'] = mat_col('scorch', (0.015, 0.013, 0.012), rough=1.0)
M['fire1'] = mat_col('fire1', (1.0, 0.45, 0.05), emit=7)
M['fire2'] = mat_col('fire2', (1.0, 0.75, 0.2), emit=9)
M['spark'] = mat_col('spark', (1.0, 0.8, 0.3), emit=14)
M['flash'] = mat_col('flash', (1.0, 0.93, 0.75), emit=30)
M['smoke'] = [mat_col('smoke%d' % i, (c, c * 0.97, c * 0.95), rough=1.0) for i, c in enumerate([0.22, 0.32, 0.42])]
M['cloud'] = [mat_col('cloud%d' % i, c, emit=e) for i, (c, e) in enumerate([((1.0, 0.55, 0.42), 1.2), ((1.0, 0.72, 0.52), 1.6), ((0.85, 0.45, 0.45), 0.9)])]

# ---------------------------------------------------------------- terrain
def smooth(t):
    return t * t * (3 - 2 * t)


def noise(x, y):
    return (math.sin(x * 0.23 + 1.3) * math.cos(y * 0.19 - 0.4) + math.sin((x + y) * 0.11) * 0.8 + math.cos(x * 0.07 - y * 0.13) * 0.6) / 2.4


NH = 58
H = {}
for i in range(-NH, NH):
    for j in range(-NH, NH):
        cx, cy = i + .5, j + .5
        r = math.hypot(cx + 1, cy + 0.5)
        taper = 1.0 - smooth(min(1, max(0, (r - 38) / 18.0)))
        h = 0
        H[(i, j)] = h
CRATER_CENTER = (-5, -1)
CRATER_RING = [(-6, -1), (-5, -2), (-5, 0), (-4, -1)]
H[CRATER_CENTER] = -2
for c in CRATER_RING:
    H[c] = -1

mb_top, mb_crater, mb_side, mb_dirt = MB(), MB(), MB(), MB()
UVQ = [(0, 0), (1, 0), (1, 1), (0, 1)]
for (i, j), h in H.items():
    rot = random.randint(0, 3)
    uvr = UVQ[rot:] + UVQ[:rot]
    tgt = mb_crater if (i, j) == CRATER_CENTER or (i, j) in CRATER_RING else mb_top
    tgt.quad((i, j, h), (i + 1, j, h), (i + 1, j + 1, h), (i, j + 1, h), uvr)
    for (di, dj) in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        nh = H.get((i + di, j + dj), -3)
        for k in range(nh, h):
            if di == 1:
                q = ((i + 1, j, k), (i + 1, j + 1, k), (i + 1, j + 1, k + 1), (i + 1, j, k + 1))
            elif di == -1:
                q = ((i, j + 1, k), (i, j, k), (i, j, k + 1), (i, j + 1, k + 1))
            elif dj == 1:
                q = ((i + 1, j + 1, k), (i, j + 1, k), (i, j + 1, k + 1), (i + 1, j + 1, k + 1))
            else:
                q = ((i, j, k), (i + 1, j, k), (i + 1, j, k + 1), (i, j, k + 1))
            (mb_side if (k == h - 1 and h >= 0) else mb_dirt).quad(*q, UVQ)

obj('terrain_top', mb_top.build('terrain_top'), M['grass_top'])
obj('terrain_crater', mb_crater.build('terrain_crater'), M['coarse'])
obj('terrain_side', mb_side.build('terrain_side'), M['grass_side'])
obj('terrain_dirt', mb_dirt.build('terrain_dirt'), M['dirt'])

# far ground to hide the edge
far = MB()
far.quad((-600, -600, -0.02), (600, -600, -0.02), (600, 600, -0.02), (-600, 600, -0.02), UVQ)
_fm = mat_col('far', (0.09, 0.13, 0.04), rough=1.0)
_fm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0.0
far_ob = obj('far_ground', far.build('far'), _fm)

# plugs (blocks that vanish in the blast)
gbm = grass_block_mesh('grass_block')
dbm = cube_mesh('dirt_cube')
plugs = []
for c in [CRATER_CENTER] + CRATER_RING:
    o = obj('plug_grass_%d_%d' % c, gbm, [M['grass_top'], M['grass_side'], M['dirt']] if not plugs else None, loc=(c[0] + .5, c[1] + .5, -0.5))
    if plugs:
        pass
    plugs.append(o)
o = obj('plug_dirt', dbm, M['dirt'], loc=(CRATER_CENTER[0] + .5, CRATER_CENTER[1] + .5, -1.5))
plugs.append(o)

# ---------------------------------------------------------------- plants / trees / clouds
tuft = MB()
fl_d = MB()
fl_p = MB()
for (i, j), h in H.items():
    cx, cy = i + .5, j + .5
    if h != 0:
        continue
    r = math.hypot(cx + 1, cy + 0.5)
    if r > 21:
        continue
    if -7.5 < cx < 3.2 and -4.2 < cy < 3.2:
        continue
    t = random.random()
    if t < 0.27:
        s = random.uniform(0.75, 1.05)
        ox, oy = random.uniform(-.25, .25), random.uniform(-.25, .25)
        ang = random.uniform(0, math.pi)
        for a in (ang, ang + math.pi / 2):
            dx, dy = math.cos(a) * 0.45 * s, math.sin(a) * 0.45 * s
            tuft.quad((cx + ox - dx, cy + oy - dy, 0), (cx + ox + dx, cy + oy + dy, 0), (cx + ox + dx, cy + oy + dy, 0.9 * s), (cx + ox - dx, cy + oy - dy, 0.9 * s), UVQ)
    elif t < 0.30:
        tg = fl_d if random.random() < 0.5 else fl_p
        ang = random.uniform(0, math.pi)
        for a in (ang, ang + math.pi / 2):
            dx, dy = math.cos(a) * 0.4, math.sin(a) * 0.4
            tg.quad((cx - dx, cy - dy, 0), (cx + dx, cy + dy, 0), (cx + dx, cy + dy, 0.8), (cx - dx, cy - dy, 0.8), UVQ)
obj('tufts', tuft.build('tufts'), M['tuft'])
obj('dandelions', fl_d.build('fl_d'), M['dandelion'])
obj('poppies', fl_p.build('fl_p'), M['poppy'])


def voxel_faces(cells, mb, mat_idx_fn):
    for (x, y, z) in cells:
        for (dx, dy, dz) in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]:
            if (x + dx, y + dy, z + dz) in cells:
                continue
            if dx == 1:
                q = ((x + 1, y, z), (x + 1, y + 1, z), (x + 1, y + 1, z + 1), (x + 1, y, z + 1))
            elif dx == -1:
                q = ((x, y + 1, z), (x, y, z), (x, y, z + 1), (x, y + 1, z + 1))
            elif dy == 1:
                q = ((x + 1, y + 1, z), (x, y + 1, z), (x, y + 1, z + 1), (x + 1, y + 1, z + 1))
            elif dy == -1:
                q = ((x, y, z), (x + 1, y, z), (x + 1, y, z + 1), (x, y, z + 1))
            elif dz == 1:
                q = ((x, y, z + 1), (x + 1, y, z + 1), (x + 1, y + 1, z + 1), (x, y + 1, z + 1))
            else:
                q = ((x + 1, y, z), (x, y, z), (x, y + 1, z), (x + 1, y + 1, z))
            mb.quad(*q, UVQ, mat_idx_fn(dz))


logs = MB()
leaves = MB()
tree_spots = [(9, 17), (14, 12), (4, 22), (20, 6), (22, 17), (12, 27), (-6, 22), (27, 26), (-24, 4), (-27, -9), (16, -14)]
logcells = set()
leafcells = set()
for (tx, ty) in tree_spots:
    h0 = H.get((tx, ty), 0)
    th = random.randint(4, 5)
    for k in range(th):
        logcells.add((tx, ty, h0 + k))
    top = h0 + th
    for dz, rad in [(-2, 2), (-1, 2), (0, 1), (1, 1)]:
        for dx in range(-rad, rad + 1):
            for dy in range(-rad, rad + 1):
                if rad == 2 and abs(dx) == 2 and abs(dy) == 2 and random.random() < 0.6:
                    continue
                if (dx, dy, dz) == (0, 0, -2) or (dx, dy) == (0, 0) and dz < 0:
                    continue
                leafcells.add((tx + dx, ty + dy, top + dz))
voxel_faces(logcells, logs, lambda dz: 1 if dz else 0)
voxel_faces(leafcells, leaves, lambda dz: 0)
obj('trunks', logs.build('trunks'), [M['log'], M['logtop']])
obj('leaves', leaves.build('leaves'), M['leaves'])

rnd = random.Random(5)
for k in range(16):
    cl = cube_mesh('cloud%d' % k, 1.0)
    o = obj('cloud%d' % k, cl, M['cloud'][k % 3])
    ang = rnd.uniform(-0.2, 2.2)
    dist = rnd.uniform(70, 150)
    o.location = (-8 + math.cos(ang) * dist * 0.9 - 30, 60 + math.sin(ang) * dist, rnd.uniform(22, 38))
    o.scale = (rnd.uniform(14, 30), rnd.uniform(8, 14), 1.8)

# ---------------------------------------------------------------- Steve
def build_steve():
    steve = {}
    root = empty('steve_root')
    hip = empty('steve_hip', root, (0, 0, 12 * S))
    lean = empty('steve_lean', hip)
    steve.update(root=root, hip=hip, lean=lean)
    sz = (64, 64)
    obj('steve_body', box_mesh('s_body', (8, 4, 12), (16, 16), 64, 64), M['steve'], lean, (0, 0, 6 * S))
    head = empty('steve_head', lean, (0, 0, 12 * S))
    obj('steve_headbox', box_mesh('s_head', (8, 8, 8), (0, 0), 64, 64), M['steve'], head, (0, 0, 4 * S))
    armR = empty('steve_armR', lean, (-6 * S, 0, 10 * S))
    armL = empty('steve_armL', lean, (6 * S, 0, 10 * S))
    obj('steve_armRbox', box_mesh('s_armR', (4, 4, 12), (40, 16), 64, 64), M['steve'], armR, (0, 0, -4 * S))
    obj('steve_armLbox', box_mesh('s_armL', (4, 4, 12), (32, 48), 64, 64), M['steve'], armL, (0, 0, -4 * S))
    legR = empty('steve_legR', hip, (-2 * S, 0, 0))
    legL = empty('steve_legL', hip, (2 * S, 0, 0))
    obj('steve_legRbox', box_mesh('s_legR', (4, 4, 12), (0, 16), 64, 64), M['steve'], legR, (0, 0, -6 * S))
    obj('steve_legLbox', box_mesh('s_legL', (4, 4, 12), (16, 48), 64, 64), M['steve'], legL, (0, 0, -6 * S))
    steve.update(head=head, armR=armR, armL=armL, legR=legR, legL=legL)
    # face overlays (scale 0 until needed)
    def part(name, mat, size, pos, parent, rotY=0):
        me = cube_mesh(name + '_m', 1.0)
        o = obj(name, me, mat, parent, tuple(p * S for p in pos))
        o.scale = (0.0001, 0.0001, 0.0001)
        o.rotation_euler = (0, D2R(rotY), 0)
        o['base'] = tuple(s * S for s in size)
        return o
    eyes, pupils, brows = [], [], []
    for sx in (-1, 1):
        eyes.append(part('eyeW%d' % sx, M['white'], (2.7, 0.3, 3.3), (sx * 2, -4.15, 4), head))
        pupils.append(part('eyeP%d' % sx, M['black'], (1.2, 0.3, 1.5), (sx * 2 + sx * -0.1, -4.4, 4), head))
        brows.append(part('brow%d' % sx, M['brow'], (3.4, 0.4, 0.8), (sx * 2, -4.15, 6.3), head, rotY=sx * -1 * -19))
    mouthO = part('mouthO', M['mouth'], (2.4, 0.3, 3.0), (0, -4.15, 0.9), head)
    smile = [part('smile0', M['mouth'], (3.6, 0.3, 0.6), (0, -4.15, 0.3), head),
             part('smile1', M['mouth'], (0.7, 0.3, 0.7), (-2.1, -4.15, 0.95), head),
             part('smile2', M['mouth'], (0.7, 0.3, 0.7), (2.1, -4.15, 0.95), head)]
    thumb = part('thumb', M['skin'], (1.7, 3.6, 1.7), (0, -3.8, -8.6), armR)
    steve.update(eyes=eyes, pupils=pupils, brows=brows, mouthO=mouthO, smile=smile, thumb=thumb)
    return steve


STEVE = build_steve()
for o in bpy.data.objects:
    if 'base' in o.keys():
        b = o['base']
        o.data.transform(__import__('mathutils').Matrix.Diagonal((b[0], b[1], b[2], 1)))
        o['unit'] = 1.0


# ---------------------------------------------------------------- Creeper
def build_creeper():
    c = {}
    root = empty('creeper_root')
    body = box_mesh('c_body', (8, 4, 12), (16, 16), 64, 32)
    obj('creeper_body', body, M['creeper'], root, (0, 0, 12 * S))
    head = empty('creeper_head', root, (0, 0, 18 * S))
    obj('creeper_headbox', box_mesh('c_head', (8, 8, 8), (0, 0), 64, 32), M['creeper'], head, (0, 0, 4 * S))
    legs = []
    for k, (lx, ly) in enumerate([(-2, -4), (2, -4), (-2, 4), (2, 4)]):
        p = empty('creeper_leg%d' % k, root, (lx * S, ly * S, 6 * S))
        obj('creeper_legbox%d' % k, box_mesh('c_leg%d' % k, (4, 4, 6), (0, 16), 64, 32), M['creeper'], p, (0, 0, -3 * S))
        legs.append(p)
    c.update(root=root, head=head, legs=legs)
    return c


CREEPER = build_creeper()

# ---------------------------------------------------------------- wall blocks
cobble_mesh = cube_mesh('cobble_block', 1.0)
WALL = []
for j in range(3):
    for k in range(2):
        o = obj('wall_%d_%d' % (j, k), cobble_mesh, M['cobble'] if not WALL else None, loc=(-2.5, -1.5 + j, 0.5 + k))
        o.scale = (0.0001, 0.0001, 0.0001)
        WALL.append((j, k, o))

# ---------------------------------------------------------------- world / lights / camera
world = bpy.data.worlds.new('sunset')
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
tc_ = nt.nodes.new('ShaderNodeTexCoord')
sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(tc_.outputs['Generated'], sep.inputs['Vector'])
ramp = nt.nodes.new('ShaderNodeValToRGB')
cr_ = ramp.color_ramp
cr_.interpolation = 'LINEAR'
stops = [(0.0, (1.0, 0.8, 0.36)), (0.02, (1.0, 0.56, 0.15)), (0.06, (1.0, 0.31, 0.14)), (0.12, (0.9, 0.2, 0.34)), (0.22, (0.55, 0.2, 0.55)), (0.42, (0.22, 0.18, 0.5)), (1.0, (0.06, 0.1, 0.32))]
while len(cr_.elements) < len(stops):
    cr_.elements.new(0.5)
for el, (p, c) in zip(cr_.elements, stops):
    el.position = p
    el.color = (c[0], c[1], c[2], 1)
nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
bg = nt.nodes.new('ShaderNodeBackground')
lp = nt.nodes.new('ShaderNodeLightPath')
mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs['To Min'].default_value = float(os.environ.get('WSTR', '2.0'))
mr.inputs['To Max'].default_value = float(os.environ.get('WCAM', '1.3'))
nt.links.new(lp.outputs['Is Camera Ray'], mr.inputs['Value'])
nt.links.new(mr.outputs['Result'], bg.inputs['Strength'])
wo = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
nt.links.new(bg.outputs['Background'], wo.inputs['Surface'])
scene.world = world

SUN_AZ = D2R(float(os.environ.get('SUNAZ', '140')))
SUN_EL = D2R(float(os.environ.get('SUNEL', '5')))
sdir = Vector((math.cos(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_AZ) * math.cos(SUN_EL), math.sin(SUN_EL)))
sun_l = bpy.data.lights.new('sun', 'SUN')
sun_l.energy = float(os.environ.get('SUNE', '9'))
sun_l.color = (1.0, 0.58, 0.28)
sun_l.angle = D2R(1.2)
sun_o = bpy.data.objects.new('sun', sun_l)
COL.objects.link(sun_o)
sun_o.rotation_euler = (math.pi / 2 - SUN_EL, 0, SUN_AZ - math.pi / 2) if False else (0, 0, 0)
sun_o.rotation_mode = 'QUATERNION'
sun_o.rotation_quaternion = (-sdir).to_track_quat('-Z', 'Y')
sq = cube_mesh('sunsq', 1.0)
sun_vis = obj('sun_square', sq, mat_col('sunmat', (1.0, 0.72, 0.3), emit=float(os.environ.get('SUNEM', '4'))))
sun_vis.location = sdir * 320
ux, uy = -sdir.x, -sdir.y
sun_vis.rotation_euler = (0, 0, math.atan2(ux, -uy))
sun_vis.scale = (float(os.environ.get('SUNSZ', '30')), 6, float(os.environ.get('SUNSZ', '30')))
for _a in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow', 'visible_volume_scatter'):
    setattr(sun_vis, _a, False)

fill = bpy.data.lights.new('fill', 'AREA')
fill.energy = float(os.environ.get('FILL', '3500'))
fill.color = (1.0, 0.72, 0.5)
fill.size = 12
fo = bpy.data.objects.new('fill', fill)
COL.objects.link(fo)
fo.location = (4, -11, 5)
trk = fo.constraints.new('TRACK_TO')
fill_t = empty('fill_target', loc=(-1.5, -0.5, 1.0))
trk.target = fill_t
trk.track_axis = 'TRACK_NEGATIVE_Z'
trk.up_axis = 'UP_Y'

blast_l = bpy.data.lights.new('blast', 'POINT')
blast_l.energy = 0
blast_l.color = (1.0, 0.8, 0.5)
blast_l.shadow_soft_size = 0.8
blast_o = bpy.data.objects.new('blast', blast_l)
COL.objects.link(blast_o)
CX, CY, CZ = -4.6, -0.5, 0.7
blast_o.location = (CX, CY, CZ + 0.6)

cam_d = bpy.data.cameras.new('cam')
cam_d.sensor_width = 36
cam_d.lens = 32
cam_d.clip_end = 1000
cam = bpy.data.objects.new('camera', cam_d)
COL.objects.link(cam)
scene.camera = cam
cam_t = empty('cam_target')
tc = cam.constraints.new('TRACK_TO')
tc.target = cam_t
tc.track_axis = 'TRACK_NEGATIVE_Z'
tc.up_axis = 'UP_Y'
cam_d.dof.use_dof = True
cam_d.dof.focus_object = cam_t
cam_d.dof.aperture_fstop = 5.0

# ---------------------------------------------------------------- keyframe helpers
def smooth(t):
    return t * t * (3 - 2 * t)


def seq(keys, f):
    """piecewise smoothstep interpolation of [(frame, value)] (value number or tuple)"""
    if f <= keys[0][0]:
        return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= f <= b[0]:
            t = smooth((f - a[0]) / (b[0] - a[0])) if b[0] > a[0] else 1
            if isinstance(a[1], tuple):
                return tuple(x + (y - x) * t for x, y in zip(a[1], b[1]))
            return a[1] + (b[1] - a[1]) * t
    return keys[-1][1]


def KR(o, f, v):
    o.rotation_euler = (D2R(v[0]), D2R(v[1]), D2R(v[2]))
    o.keyframe_insert('rotation_euler', frame=f)


def KL(o, f, v):
    o.location = v
    o.keyframe_insert('location', frame=f)


def KS(o, f, v):
    if not isinstance(v, (tuple, list)):
        v = (v, v, v)
    o.scale = v
    o.keyframe_insert('scale', frame=f)


def rots(o, keys):
    for f, v in keys:
        KR(o, f, v)


def leg_a(dz):
    px = abs(dz) * 16
    return math.degrees(math.acos(max(-1, min(1, (12 - px) / 12))))


# ================================================================= STEVE ANIMATION
st = STEVE
r = st['root']
base_loc = lambda x, y, z: (x, y, z)
STEVE_Y = -0.5
xkeys = [(1, -1.4), (88, -1.4), (103, -0.8), (132, -0.8), (140, -0.55), (167, -0.55), (170, -0.15), (178, 0.15), (190, 0.1), (400, 0.1)]
zkeys = [(1, 0), (87, 0), (95, 0.58), (102, 0)]
for f in (108, 111, 114, 118, 121, 124):
    zkeys += [(f - 1, 0), (f + 1, 0.07), (f + 3, 0)]
zkeys += [(167, 0), (172, 0.42), (178, 0), (253, 0), (257, 0.16), (261, 0)]
zkeys = sorted(set(zkeys))
# dedupe by frame (keep later)
zd = {}
for f, v in zkeys:
    zd[f] = v
zkeys = sorted(zd.items())
for f in sorted(set([k[0] for k in xkeys] + [k[0] for k in zkeys])):
    KL(r, f, (seq(xkeys, f), STEVE_Y, seq(zkeys, f)))
yaw = [(1, 90), (78, 90), (82, 100), (86, 100), (91, 40), (95, -93), (98, -104), (103, -88), (106, -90), (134, -90), (146, -70), (168, -70),
       (170, -55), (180, -78), (200, -82), (226, -90), (240, -90), (245, -100), (258, 20), (264, 4), (270, 7), (330, 7)]
for f, v in yaw:
    KR(r, f, (0, 0, v))
sq = [(1, (1, 1, 1)), (88, (1, 1, 1)), (91, (0.9, 0.9, 1.14)), (94, (1, 1, 1)), (101, (1, 1, 1)), (103, (1.13, 1.13, 0.84)), (107, (1, 1, 1)),
      (167, (1, 1, 1)), (169, (1.16, 1.16, 0.78)), (173, (0.92, 0.92, 1.1)), (178, (1, 1, 1)), (254, (1, 1, 1)), (256, (1.08, 1.08, 0.9)), (258, (0.94, 0.94, 1.1)), (262, (1, 1, 1))]
for f, v in sq:
    KS(r, f, v)

# hip drop + legs
dzk = [(1, 0), (80, 0), (84, -0.14), (88, 0), (102, -0.16), (107, 0), (134, 0), (146, -0.34), (168, -0.34), (174, -0.1), (180, -0.34), (200, -0.34),
       (224, -0.12), (232, -0.12), (240, 0), (330, 0)]
for f, v in dzk:
    KL(st['hip'], f, (0, 0, 12 * S + v))
    a = leg_a(v)
    KR(st['legR'], f, (-a, 0, 0))
    KR(st['legL'], f, (a, 0, 0))
# jump scissor / idle leg sway overrides
for f, a, b in [(88, 0, 0), (94, -42, 32), (99, -12, 14)]:
    KR(st['legR'], f, (a, 0, 0))
    KR(st['legL'], f, (b, 0, 0))
KR(st['legR'], 21, (4, 0, 0)); KR(st['legL'], 21, (-4, 0, 0))
KR(st['legR'], 45, (-4, 0, 0)); KR(st['legL'], 45, (4, 0, 0))
KR(st['legR'], 70, (0, 0, 0)); KR(st['legL'], 70, (0, 0, 0))

lean = [(1, 0), (30, 1.5), (60, 0), (78, 0), (82, -10), (88, -10), (92, 18), (98, 8), (103, 10), (106, 12), (126, 10), (132, 0), (134, 0), (146, 38), (168, 40), (170, -28),
        (176, -10), (182, 40), (200, 38), (212, 20), (224, 10), (232, 8), (240, 0), (262, -3), (312, 0)]
for f, v in lean:
    KR(st['lean'], f, (v, 0, 0))
interp('LINEAR')
rnd = random.Random(3)
for f in range(102, 109):
    KR(st['lean'], f, (seq(lean, f), 0, rnd.uniform(-3, 3)))
for f in range(147, 168):
    amp = 2 + (f - 147) * 0.17
    KR(st['lean'], f, (seq(lean, f), 0, rnd.uniform(-amp, amp)))
for f in range(168, 172):
    KR(st['lean'], f, (seq(lean, f), -22 if f < 171 else 8, 0))
for f in range(183, 201):
    amp = 4.5 - (f - 183) * 0.22
    KR(st['lean'], f, (seq(lean, f), 0, rnd.uniform(-amp, amp)))
KR(st['lean'], 176, (seq(lean, 176), 6, 0))
KR(st['lean'], 180, (seq(lean, 180), 0, 0))
KR(st['lean'], 203, (seq(lean, 203), 0, 0))
interp('BEZIER')

head = [(1, (0, 0, 0)), (18, (0, 0, -12)), (40, (0, 0, 9)), (60, (0, 0, -5)), (74, (-8, 0, 0)), (79, (-8, 0, 0)), (84, (0, 0, -5)), (88, (0, 0, -5)),
        (90, (-5, 0, -58)), (95, (0, 0, -10)), (98, (0, 0, 14)), (103, (0, 0, 0)), (106, (0, 0, -10)), (110, (0, 0, 8)), (114, (0, 0, -8)), (118, (5, 0, 8)),
        (122, (5, 0, -8)), (126, (0, 0, 6)), (130, (0, 0, 0)), (134, (0, 0, 0)), (146, (30, 0, 0)), (168, (35, 0, 0)), (171, (-20, 0, 0)), (176, (20, 0, 0)),
        (182, (35, 0, 10)), (200, (30, 0, 0)), (206, (10, 0, 0)), (212, (-8, 0, 0)), (220, (-5, 0, -22)), (227, (-5, 0, 18)), (234, (0, 0, 0)),
        (240, (0, 0, 0)), (242, (0, 0, -14)), (244, (0, 0, 14)), (246, (0, 0, -9)), (248, (0, 0, 0)), (254, (0, 0, 10)), (266, (0, 0, 0)), (272, (8, 0, 0)),
        (278, (-2, 0, 0)), (284, (8, 0, 0)), (290, (0, 0, 0)), (330, (0, 0, 0))]
rots(st['head'], head)

armR = [(1, (5, 0, 0)), (20, (-5, 0, 0)), (40, (5, 0, 0)), (60, (-3, 0, 0)), (74, (-8, 0, 0)), (80, (-8, 0, 0)), (88, (-10, 0, 0)), (92, (-140, -35, 0)),
        (95, (-170, -30, 0)), (97, (-130, -30, 0)), (99, (-175, -30, 0)), (101, (-135, -30, 0)), (104, (-110, -20, 0)), (105, (-55, 0, 0)), (108, (-100, 0, 0)),
        (109.5, (-60, 0, 0)), (111, (-100, 0, 0)), (112.5, (-60, 0, 0)), (114, (-100, 0, 0)), (116, (-60, 0, 0)), (118, (-120, 0, 0)), (119.5, (-75, 0, 0)),
        (121, (-120, 0, 0)), (122.5, (-75, 0, 0)), (124, (-120, 0, 0)), (128, (-70, -10, 0)), (130, (-70, -10, 0)), (134, (-70, -10, 0)), (146, (-150, 25, 0)),
        (168, (-155, 25, 0)), (171, (-40, -20, 0)), (177, (-120, 15, 0)), (184, (-155, 25, 0)), (200, (-155, 25, 0)), (208, (-90, 10, 0)), (216, (-30, 5, 0)),
        (226, (0, 0, 0)), (232, (0, 0, 0)), (240, (10, 0, 0)), (244, (-10, 0, 0)), (248, (5, 0, 0)), (252, (0, 0, 0)), (256, (-20, 0, 0)), (260, (-112, 0, 0)),
        (264, (-86, 0, 0)), (268, (-92, 0, 0)), (273, (-90, 0, 0)), (277, (-104, 0, 0)), (281, (-88, 0, 0)), (286, (-104, 0, 0)), (290, (-90, 0, 0)), (330, (-90, 0, 0))]
rots(st['armR'], armR)
armL = [(1, (-5, 0, 0)), (20, (5, 0, 0)), (40, (-5, 0, 0)), (60, (3, 0, 0)), (74, (-8, 0, 0)), (80, (-8, 0, 0)), (88, (-10, 0, 0)), (92, (-140, 35, 0)),
        (95, (-150, 30, 0)), (97, (-175, 30, 0)), (99, (-130, 30, 0)), (101, (-170, 30, 0)), (104, (-100, 20, 0)), (106, (-50, 10, 0)), (112, (-80, 0, 0)),
        (120, (-90, 0, 0)), (126, (-60, 5, 0)), (130, (-70, 10, 0)), (134, (-70, 10, 0)), (146, (-150, -25, 0)), (168, (-155, -25, 0)), (171, (-40, 20, 0)),
        (177, (-120, -15, 0)), (184, (-155, -25, 0)), (200, (-155, -25, 0)), (208, (-90, -10, 0)), (216, (-30, -5, 0)), (226, (0, 0, 0)), (240, (-10, 0, 0)),
        (244, (10, 0, 0)), (248, (-5, 0, 0)), (252, (0, 0, 0)), (262, (8, 0, 0)), (270, (-6, 0, 0)), (285, (6, 0, 0)), (330, (0, 0, 0))]
rots(st['armL'], armL)


def pop(objs, keys):
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        for f, v in keys:
            o.scale = (max(v, 0.0001),) * 3
            o.keyframe_insert('scale', frame=f)


pop(st['eyes'] + st['pupils'], [(1, 0), (88, 0), (91, 1.35), (93, 1.15), (230, 1.1), (236, 0)])
pop(st['brows'], [(1, 0), (88, 0), (91, 1), (230, 1), (236, 0)])
pop(st['mouthO'], [(1, 0), (88, 0), (94, 1.25), (104, 1.0), (112, 1.35), (130, 1.0), (146, 0.5), (168, 0.7), (171, 1.45), (182, 0.5), (205, 0.5), (215, 0.95), (232, 0.9), (238, 0)])
pop(st['smile'], [(1, 0), (240, 0), (250, 1.25), (254, 1.0), (330, 1.0)])
pop(st['thumb'], [(1, 0), (256, 0), (261, 1.35), (264, 1.0), (330, 1.0)])

# ================================================================= CREEPER ANIMATION
cr = CREEPER
cx_keys = [(1, -12.5), (30, -8.6), (36, -8.5), (50, -7.6), (56, -7.55), (70, -6.5), (80, -5.9), (100, -5.8), (131, -4.6), (500, -4.6)]
interp('LINEAR')
rnd = random.Random(9)
prev_x = seq(cx_keys, 1)
phase = 0.0
for f in range(1, F_END + 1):
    x = seq(cx_keys, f)
    v = x - prev_x
    prev_x = x
    phase += v * 1.25
    amp = min(1.0, abs(v) / 0.04) * 30
    bob = abs(math.sin(phase * math.pi)) * 0.025 * min(1, abs(v) / 0.04)
    z = bob
    sxy, szz = 1.0, 0.97 if f < 128 else 1.0
    jit = (0, 0)
    flash = 0.0
    if 128 <= f < 132:
        szz = 0.97 - 0.07 * smooth((f - 128) / 4)
        sxy = 1.0 + 0.04 * smooth((f - 128) / 4)
    if f >= 132:
        u = min(1.0, (f - 132) / 36.0)
        sxy = 1 + 0.42 * u ** 1.25 + 0.05 * math.sin(u * 55) * u
        szz = 0.93 + 0.30 * u ** 1.25 + 0.04 * math.sin(u * 55) * u
        a = 0.012 + 0.03 * u
        jit = (rnd.uniform(-a, a), rnd.uniform(-a, a))
    ang = 0
    for leg, sgn in zip(cr['legs'], (1, -1, -1, 1)):
        KR(leg, f, (sgn * amp * math.sin(phase * math.pi * 2) * (0 if f >= 130 else 1), 0, 0))
    KL(cr['root'], f, (x + jit[0], -0.5 + jit[1], z))
    KR(cr['root'], f, (0, 0, 90))
    if f >= E_FRAME:
        KS(cr['root'], f, 0.0001)
    else:
        KS(cr['root'], f, (sxy, sxy, szz))
interp('BEZIER')
rots(cr['head'], [(1, (0, 0, 0)), (20, (0, 0, 10)), (40, (0, 0, -10)), (60, (0, 0, 8)), (84, (-10, 0, 0)), (100, (6, 0, 0)), (116, (0, 0, 6)), (126, (-6, 0, 0)), (133, (-14, 0, 0)), (150, (-8, 0, 0)), (167, (-4, 0, 0))])

# flash pulses on the creeper material (emission)
bsdf = M['creeper'].node_tree.nodes['Principled BSDF']
es = bsdf.inputs['Emission Strength']
pulses = []
t = 133
on, off = 3, 4
while t < 165:
    pulses.append((t, t + on))
    t += on + off
    on = max(1, on - (1 if len(pulses) % 2 == 0 else 0))
    off = max(1, off - (1 if len(pulses) % 2 == 1 else 0))
pulses.append((163, 168))
interp('LINEAR')
for f in range(1, F_END + 1):
    val = 0.0
    for a, b in pulses:
        if a <= f < b:
            val = 4.0
    es.default_value = val
    es.keyframe_insert('default_value', frame=f)
interp('BEZIER')

# ================================================================= WALL animation
place_t = {(0, 0): 108, (1, 0): 111, (2, 0): 114, (0, 1): 118, (1, 1): 121, (2, 1): 124}
for j, k, o in WALL:
    tp = place_t[(j, k)]
    keys = [(1, 0.0001), (tp - 1, 0.0001), (tp + 2, 1.28), (tp + 5, 0.93), (tp + 8, 1.0), (E_FRAME - 1, 1.0), (E_FRAME, 0.0001)]
    interp('BEZIER')
    for f, v in keys[:-2]:
        o.scale = (v, v, v)
        o.keyframe_insert('scale', frame=f)
    interp('LINEAR')
    for f, v in keys[-2:]:
        o.scale = (v, v, v)
        o.keyframe_insert('scale', frame=f)
    interp('BEZIER')
    # tiny rotation wobble as it lands
    for f, v in [(tp - 1, 12), (tp + 3, -5), (tp + 7, 0)]:
        o.rotation_euler = (0, 0, D2R(v))
        o.keyframe_insert('rotation_euler', frame=f)

# plugs vanish
for p in plugs:
    p.hide_render = False
    p.keyframe_insert('hide_render', frame=E_FRAME - 1)
    p.hide_render = True
    p.keyframe_insert('hide_render', frame=E_FRAME)

# ================================================================= EXPLOSION FX
C = Vector((CX, CY, CZ))
interp('LINEAR')


def key_pose(o, f, loc=None, rot=None, scale=None):
    if loc is not None:
        o.location = loc
        o.keyframe_insert('location', frame=f)
    if rot is not None:
        o.rotation_euler = rot
        o.keyframe_insert('rotation_euler', frame=f)
    if scale is not None:
        o.scale = (scale,) * 3 if not isinstance(scale, tuple) else scale
        o.keyframe_insert('scale', frame=f)


# flash sphere
bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
fme = bpy.data.meshes.new('flash')
bm.to_mesh(fme)
bm.free()
fl = obj('flash', fme, M['flash'], loc=C)
for f, s_ in [(1, 0.0001), (E_FRAME - 1, 0.0001), (E_FRAME, 1.2), (E_FRAME + 2, 2.8), (E_FRAME + 4, 3.2), (E_FRAME + 6, 2.2), (E_FRAME + 9, 1.0), (E_FRAME + 12, 0.0001)]:
    key_pose(fl, f, scale=s_)

# blast light
for f in range(E_FRAME - 2, E_FRAME + 26):
    d = f - E_FRAME
    e = 0 if d < 0 else 120000 * math.exp(-d / 3.5)
    blast_l.energy = e
    blast_l.keyframe_insert('energy', frame=f)
blast_l.energy = 0
blast_l.keyframe_insert('energy', frame=1)
blast_l.keyframe_insert('energy', frame=E_FRAME + 28)

rnd = random.Random(21)
fire_mesh = cube_mesh('fire_cube')
smoke_mesh = cube_mesh('smoke_cube')
spark_mesh = cube_mesh('spark_cube')
FX = []
for i in range(16):
    o = obj('fire%d' % i, fire_mesh, M['fire1'] if i % 2 else M['fire2'])
    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.3, 1))).normalized()
    rad = rnd.uniform(0.1, 1.3)
    life = rnd.randint(14, 24)
    mx = rnd.uniform(0.5, 1.3)
    for f in range(E_FRAME - 1, E_FRAME + life + 1):
        t = (f - E_FRAME) / life
        if f < E_FRAME:
            key_pose(o, f, loc=C, scale=0.0001)
            continue
        pos = C + d * rad * (1 - math.exp(-t * 4)) + Vector((0, 0, 0.6 * t))
        sc = mx * (math.sin(min(1, t * 1.6) * math.pi / 2)) * (1 - smooth(max(0, t - 0.55) / 0.45)) + 0.0001
        key_pose(o, f, loc=pos, rot=(t * 2, t * 3, t * 4), scale=sc)
for i in range(30):
    o = obj('smoke%d' % i, smoke_mesh, M['smoke'][i % 3])  # smoke puffs
    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.0, 0.6))).normalized()
    rad = rnd.uniform(0.6, 2.4)
    life = rnd.randint(26, 46)
    mx = rnd.uniform(0.35, 0.85)
    t0 = rnd.randint(1, 8)
    for f in range(E_FRAME - 1, E_FRAME + t0 + life + 1):
        t = (f - E_FRAME - t0) / life
        if t < 0:
            key_pose(o, f, loc=C, scale=0.0001)
            continue
        pos = C + d * rad * (1 - math.exp(-t * 3.5)) + Vector((0, 0, 0.4 + 3.4 * t))
        sc = mx * 0.7 * smooth(min(1, t * 3)) * (1 - smooth(max(0, t - 0.55) / 0.45)) + 0.0001
        key_pose(o, f, loc=pos, rot=(t, t * 1.5, t * 0.7), scale=sc)
for i in range(46):
    o = obj('spark%d' % i, spark_mesh, M['spark'])
    d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.1, 1.2))).normalized()
    sp = rnd.uniform(0.25, 0.75)
    life = rnd.randint(22, 44)
    sz_ = rnd.uniform(0.07, 0.13)
    for f in range(E_FRAME - 1, E_FRAME + life + 1):
        t = f - E_FRAME
        if t < 0:
            key_pose(o, f, loc=C, scale=0.0001)
            continue
        pos = C + d * sp * t + Vector((0, 0, -0.5 * 0.035 * t * t))
        if pos.z < 0.05:
            pos.z = 0.05
        key_pose(o, f, loc=pos, scale=sz_ * (1 - smooth(max(0, t / life - 0.5) / 0.5)) + 0.0001)

# ---- debris shards
SH = [cube_mesh('shard%d' % i, 0.5, window=6) for i in range(5)]
for _m in SH:
    _m.materials.append(M['cobble'])
steve_xy = Vector((0.1, -0.5))
camxy = Vector((0.5, -8.6))


def ground_tilt(rnd_):
    return (D2R(rnd_.choice([0, 90, 180, 270]) + rnd_.uniform(-9, 9)), D2R(rnd_.choice([0, 90, 180, 270]) + rnd_.uniform(-9, 9)), D2R(rnd_.uniform(0, 360)))


def shard_flight(o, start, rest, rot_final, t_start, T, h, rnd_):
    d = rest - start
    L0 = rest - Vector((d.x, d.y, 0)) * 0.16
    L1 = rest - Vector((d.x, d.y, 0)) * 0.05
    L0.z = rest.z
    L1.z = rest.z
    segs = [(start, L0, T, h), (L0, L1, max(3, int(T * 0.34)), h * 0.2), (L1, rest, max(2, int(T * 0.2)), h * 0.06)]
    f = t_start
    spin = Vector((rnd_.choice([-2, -1, 1, 2]) * math.tau, rnd_.choice([-2, -1, 0, 1, 2]) * math.tau, rnd_.choice([-2, -1, 1, 2]) * math.tau))
    total = sum(s_[2] for s_ in segs)
    key_pose(o, t_start - 1, loc=start, scale=0.0001)
    key_pose(o, t_start, loc=start, rot=(0, 0, 0), scale=1.0)
    elapsed = 0
    for a, b, dur, hh in segs:
        for k in range(1, dur + 1):
            s_ = k / dur
            p = a.lerp(b, s_)
            p.z = a.z + (b.z - a.z) * s_ + 4 * hh * s_ * (1 - s_)
            elapsed += 1
            tt = elapsed / total
            e = 1 - (1 - tt) ** 2.2
            rot = ((spin.x + rot_final[0]) * e, (spin.y + rot_final[1]) * e, (spin.z + rot_final[2]) * e)
            # snap spin to multiples of 2pi at the end so the rest pose equals rot_final
            if tt >= 1:
                rot = rot_final
            key_pose(o, t_start + elapsed, loc=p, rot=rot, scale=1.0)
    return t_start + elapsed


mound1 = [Vector((-2.75 + ix * 0.5, -1.75 + iy * 0.5, 0.25)) for ix in range(2) for iy in range(6)]
layer2 = [Vector((-2.75 + ix * 0.5, -1.75 + iy * 0.5, 0.75)) for ix in range(2) for iy in (2, 3)]
scatter = [Vector((rnd.uniform(-3.0, -1.5), rnd.uniform(-2.4, 1.4), 0.25)) for _ in range(24 - 12 - 4)]
mound_targets = mound1 + layer2 + scatter
lower_starts = []
upper_starts = []
for j in range(3):
    for k in range(2):
        for sx in (-0.25, 0.25):
            for sy in (-0.25, 0.25):
                for sz in (-0.25, 0.25):
                    p = Vector((-2.5 + sx, -1.5 + j + sy, 0.5 + k + sz))
                    (lower_starts if k == 0 else upper_starts).append(p)
rnd.shuffle(mound_targets)
SHARDS = []
for idx, p in enumerate(lower_starts):
    o = obj('shard_low%d' % idx, SH[idx % 5])
    tgt = mound_targets[idx] + Vector((rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0))
    h_ = rnd.uniform(0.9, 2.0)
    T = rnd.randint(11, 17) + (4 if tgt.z > 0.5 else 0)
    shard_flight(o, p, tgt, ground_tilt(rnd), E_FRAME + rnd.randint(0, 1), T, h_, rnd)
fly_targets = []
for idx in range(len(upper_starts)):
    for _ in range(60):
        if rnd.random() < 0.62:
            ang = rnd.uniform(-1.0, 1.0)
            dist = rnd.uniform(3.2, 9.0)
        else:
            ang = rnd.choice([-1, 1]) * rnd.uniform(1.2, 2.9) + (0 if rnd.random() < 0.8 else math.pi)
            dist = rnd.uniform(2.0, 7.0)
        tx_ = CX + math.cos(ang) * dist
        ty_ = CY + math.sin(ang) * dist
        if (Vector((tx_, ty_)) - steve_xy).length < 1.1:
            continue
        if (Vector((tx_, ty_)) - camxy).length < 4.5:
            continue
        if -3.1 < tx_ < -2.0 and -2.1 < ty_ < 0.1:
            continue
        break
    fly_targets.append(Vector((tx_, ty_, 0.25)))
for idx, p in enumerate(upper_starts):
    o = obj('shard_up%d' % idx, SH[idx % 5])
    tgt = fly_targets[idx]
    dist = (tgt - p).length
    T = int(10 + dist * 2.4)
    h_ = rnd.uniform(1.8, 4.2) + dist * 0.18
    shard_flight(o, p, tgt, ground_tilt(rnd), E_FRAME + rnd.randint(0, 2), T, h_, rnd)

# ---- crater dirt chunks
dirt_chunks = [cube_mesh('dchunk%d' % i, 0.34, window=6) for i in range(3)]
grass_chunks = [cube_mesh('gchunk%d' % i, 0.34, window=6) for i in range(3)]
for _m in dirt_chunks:
    _m.materials.append(M['dirt'])
for _m in grass_chunks:
    _m.materials.append(M['grass_top'])
cells = [(CRATER_CENTER, 8), ((-6, -1), 3), ((-5, -2), 3), ((-5, 0), 3), ((-4, -1), 3)]
ci = 0
for (cc, n) in cells:
    for _ in range(n):
        s_ = Vector((cc[0] + rnd.uniform(0.2, 0.8), cc[1] + rnd.uniform(0.2, 0.8), rnd.uniform(-0.6, -0.2)))
        ang = rnd.uniform(0, math.tau)
        dist = rnd.uniform(1.5, 5.5)
        tgt = Vector((CX + math.cos(ang) * dist, CY + math.sin(ang) * dist, 0.17))
        if (Vector((tgt.x, tgt.y)) - steve_xy).length < 0.9 or (Vector((tgt.x, tgt.y)) - camxy).length < 3.5:
            tgt = Vector((CX - rnd.uniform(1.5, 4), CY + rnd.uniform(-3, 3), 0.17))
        o = obj('chunk%d' % ci, (dirt_chunks if rnd.random() < 0.7 else grass_chunks)[ci % 3])
        ci += 1
        shard_flight(o, s_, tgt, ground_tilt(rnd), E_FRAME + rnd.randint(0, 2), int(8 + (tgt - s_).length * 2.2), rnd.uniform(1.8, 4.2), rnd)

# scorch marks near the crater (appear in the blast)
scm = cube_mesh('scorch', 1.0)
for i in range(11):
    o = obj('scorch%d' % i, scm, M['scorch'])
    ang = rnd.uniform(0, math.tau)
    rr = rnd.uniform(1.1, 2.4)
    px, py = CX + math.cos(ang) * rr, CY + math.sin(ang) * rr
    if -3.1 < px < -1.9 and -2.1 < py < 0.1:
        px = CX - abs(px - CX)
    sz_ = rnd.uniform(0.45, 0.95)
    o.location = (px, py, 0.012)
    key_pose(o, E_FRAME - 1, scale=(0.0001, 0.0001, 0.0001))
    key_pose(o, E_FRAME, scale=(sz_, sz_, 0.012))
    o.rotation_euler = (0, 0, rnd.uniform(0, 3))
interp('BEZIER')

# ================================================================= CAMERA
cam_keys = [(1, (2.4, -9.8, 2.3)), (80, (1.6, -9.2, 2.1)), (150, (0.5, -8.6, 1.9)), (167, (0.3, -8.4, 1.85)), (176, (0.8, -9.2, 2.2)), (222, (0.2, -7.8, 1.9)),
            (246, (0.2, -6.6, 1.8)), (312, (0.5, -3.7, 1.72))]
tgt_keys = [(1, (-3.4, -0.4, 1.5)), (100, (-2.9, -0.4, 1.4)), (168, (-2.9, -0.5, 1.2)), (215, (-2.4, -0.5, 1.2)), (245, (-0.6, -0.5, 1.2)), (312, (0.1, -0.5, 1.5))]
lens_keys = [(1, 34), (110, 38), (168, 40), (246, 42), (312, 55)]
interp('LINEAR')
rnd = random.Random(77)
for f in range(1, F_END + 1):
    p = list(seq(cam_keys, f))
    tg = list(seq(tgt_keys, f))
    d = f - E_FRAME
    if d >= 0:
        a = 0.34 * math.exp(-d / 7.0)
        for i in range(3):
            p[i] += rnd.uniform(-a, a) * (0.6 if i == 2 else 1)
            tg[i] += rnd.uniform(-a, a) * 0.5
    elif d >= -12:
        a = 0.012
        for i in range(3):
            p[i] += rnd.uniform(-a, a)
    cam.location = p
    cam.keyframe_insert('location', frame=f)
    cam_t.location = tg
    cam_t.keyframe_insert('location', frame=f)
    cam_d.lens = seq(lens_keys, f)
    cam_d.keyframe_insert('lens', frame=f)
interp('BEZIER')

# ================================================================= render settings
s = scene
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = int(os.environ.get('SAMPLES', '14'))
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = 0.07
s.cycles.use_denoising = True
try:
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
s.cycles.max_bounces = 4
s.cycles.diffuse_bounces = 3
s.cycles.glossy_bounces = 2
s.cycles.transmission_bounces = 2
s.cycles.transparent_max_bounces = 5
s.cycles.sample_clamp_indirect = 8
s.render.resolution_x = int(os.environ.get('RX', '960'))
s.render.resolution_y = int(os.environ.get('RY', '540'))
s.render.resolution_percentage = 100
s.render.use_motion_blur = True
s.render.motion_blur_shutter = 0.45
try:
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
s.view_settings.exposure = float(os.environ.get('EXPO', '0.2'))
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
bpy.ops.wm.save_as_mainfile(filepath=W + 'scene.blend')
print('SAVED')
