"""Steve vs creeper: a Blender (bpy 5.3, Cycles) scene in the Minecraft look.

Steve turns, panics and places a cobblestone wall; a creeper sneaks up, swells,
flashes white and blows the wall into fragments and a small crater; Steve peeks
over the rubble and gives a thumbs up while the camera zooms in.

Run:  python3 get_assets.py            (once; copies textures from your own jar)
      python3 scene.py -- 960 540 24 test 96,150   (stills)
      python3 scene.py -- 960 540 24 full          (192 frames -> out/frames)
      ./encode.sh                                  (MP4 with sound effects)
"""
import bpy, bmesh, math, random, os, sys
from mathutils import Vector

# ---- settings (shipped values) ----
random.seed(11)
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.environ.get('STEVE_TEX', os.path.join(HERE, 'assets', 'textures'))
OUT = os.environ.get('STEVE_OUT', os.path.join(HERE, 'out'))
END = 192
FPS = 24
PX = 1.0 / 16.0

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
W = int(args[0]) if len(args) > 0 else 960
H = int(args[1]) if len(args) > 1 else 540
SAMPLES = int(args[2]) if len(args) > 2 else 24
MODE = args[3] if len(args) > 3 else 'test'
TEST_FRAMES = [int(x) for x in args[4].split(',')] if len(args) > 4 else [96]

os.makedirs(OUT + '/frames', exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.render.resolution_x = W
sc.render.resolution_y = H
sc.render.resolution_percentage = 100
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = END
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = OUT + '/frames/f_'


def P(t):
    return tuple(c * PX for c in t)


def img(rel):
    return bpy.data.images.load(os.path.join(TEX, rel), check_existing=True)


def mat(name, image=None, color=(0.8, 0.8, 0.8, 1), tint=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.95
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    if image is not None:
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = image
        tn.interpolation = 'Closest'
        src = tn.outputs['Color']
        if tint is not None:
            mx = nt.nodes.new('ShaderNodeMixRGB')
            mx.blend_type = 'MULTIPLY'
            mx.inputs['Fac'].default_value = 1.0
            mx.inputs['Color2'].default_value = (tint[0], tint[1], tint[2], 1)
            nt.links.new(src, mx.inputs['Color1'])
            src = mx.outputs['Color']
        nt.links.new(src, bsdf.inputs['Base Color'])
    else:
        bsdf.inputs['Base Color'].default_value = color
    return m, bsdf


def face_name(n):
    if n.z > 0.5: return 'top'
    if n.z < -0.5: return 'bottom'
    if n.y < -0.5: return 'front'
    if n.y > 0.5: return 'back'
    if n.x < -0.5: return 'right'
    return 'left'


def skin_rects(u, v, w, h, d):
    return {
        'top': (u + d, v, u + d + w, v + d),
        'bottom': (u + d + w, v, u + d + 2 * w, v + d),
        'right': (u, v + d, u + d, v + d + h),
        'front': (u + d, v + d, u + d + w, v + d + h),
        'left': (u + d + w, v + d, u + 2 * d + w, v + d + h),
        'back': (u + 2 * d + w, v + d, u + 2 * d + 2 * w, v + d + h),
    }


def make_mesh(name, mn, mx, rects=None, tw=1, th=1, face_mat=None, mats=(), pivot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    for v in bm.verts:
        v.co = Vector((cx + v.co.x * sx, cy + v.co.y * sy, cz + v.co.z * sz))
    bm.normal_update()
    uvl = bm.loops.layers.uv.verify()

    def ab(fn, p):
        ux = (p.x - x0) / sx
        uy = (p.y - y0) / sy
        uz = (p.z - z0) / sz
        if fn == 'front': return ux, uz
        if fn == 'back': return 1 - ux, uz
        if fn == 'right': return uy, uz
        if fn == 'left': return 1 - uy, uz
        return ux, uy

    for f in bm.faces:
        fn = face_name(f.normal)
        if face_mat is not None:
            f.material_index = face_mat(fn)
        for lp in f.loops:
            a, b = ab(fn, lp.vert.co)
            if rects is None:
                uv = (a, b)
            else:
                rx0, ry0, rx1, ry1 = rects[fn]
                px = rx0 + a * (rx1 - rx0)
                py = ry0 + (1 - b) * (ry1 - ry0)
                uv = (px / tw, 1 - py / th)
            lp[uvl].uv = uv
    for v in bm.verts:
        v.co -= Vector(pivot)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def obj(name, me, loc=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.location = loc
    if parent is not None:
        ob.parent = parent
    return ob


def empty(name, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = 'PLAIN_AXES'
    ob.empty_display_size = 0.3
    sc.collection.objects.link(ob)
    ob.location = loc
    return ob


def kf(ob, prop, f, val):
    setattr(ob, prop, val)
    ob.keyframe_insert(data_path=prop, frame=f)


def sockkf(sock, f, val):
    sock.default_value = val
    sock.keyframe_insert(data_path='default_value', frame=f)


# ---------------- world & light ----------------
world = bpy.data.worlds.new('Sunset')
sc.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
sky = wn.new('ShaderNodeTexSky')
sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_elevation = math.radians(12)
sky.sun_rotation = math.radians(-35)
bg = wn.new('ShaderNodeBackground')
bg.inputs['Strength'].default_value = 1.0
wout = wn.new('ShaderNodeOutputWorld')
wl.new(sky.outputs['Color'], bg.inputs['Color'])
wl.new(bg.outputs['Background'], wout.inputs['Surface'])

# ---------------- materials ----------------
steve_m, _ = mat('steve', img('entity/player/wide/steve.png'))
creeper_m, creeper_bsdf = mat('creeper', img('entity/creeper/creeper.png'))
creeper_bsdf.inputs['Emission Color'].default_value = (1, 1, 1, 1)
creeper_bsdf.inputs['Emission Strength'].default_value = 0.0
grass_top, _ = mat('grass_top', img('block/grass_block_top.png'), tint=(0.36, 0.78, 0.28))
grass_side, _ = mat('grass_side', img('block/grass_block_side.png'))
dirt_m, _ = mat('dirt', img('block/dirt.png'))
cobble_m, _ = mat('cobble', img('block/cobblestone.png'))
boom_m = bpy.data.materials.new('boom')
boom_m.use_nodes = True
bb = boom_m.node_tree.nodes['Principled BSDF']
bb.inputs['Base Color'].default_value = (0.05, 0.02, 0.0, 1)
bb.inputs['Emission Color'].default_value = (1.0, 0.65, 0.25, 1)
bb.inputs['Emission Strength'].default_value = 0.0
boom_bsdf = bb

# ---------------- ground: 17x17 grass blocks, individually movable for crater ----------------
def grass_face(fn):
    return 0 if fn == 'top' else (2 if fn == 'bottom' else 1)


grass_me = make_mesh('grass', (-.5, -.5, -.5), (.5, .5, .5), face_mat=grass_face,
                     mats=[grass_top, grass_side, dirt_m])
blocks = {}
for x in range(-8, 9):
    for y in range(-8, 9):
        blocks[(x, y)] = obj(f'g{x}_{y}', grass_me, (x, y, -0.5))

cobble_me = make_mesh('cobble', (-.5, -.5, -.5), (.5, .5, .5), mats=[cobble_m])

# ---------------- Steve (wide skin, 64x64) ----------------
steve_root = empty('Steve', (0, 0, 0))


def skin_part(name, mn, mx, uv, tw, th, mat_, pivot, parent):
    me = make_mesh(name, P(mn), P(mx), rects=skin_rects(*uv), tw=tw, th=th,
                   mats=[mat_], pivot=P(pivot))
    return obj(name, me, loc=P(pivot), parent=parent)


s_head = skin_part('s_head', (-4, -4, 24), (4, 4, 32), (0, 0, 8, 8, 8), 64, 64, steve_m, (0, 0, 24), steve_root)
s_body = skin_part('s_body', (-4, -2, 12), (4, 2, 24), (16, 16, 8, 12, 4), 64, 64, steve_m, (0, 0, 0), steve_root)
s_ra = skin_part('s_ra', (-8, -2, 10), (-4, 2, 22), (40, 16, 4, 12, 4), 64, 64, steve_m, (-6, 0, 22), steve_root)
s_la = skin_part('s_la', (4, -2, 10), (8, 2, 22), (32, 48, 4, 12, 4), 64, 64, steve_m, (6, 0, 22), steve_root)
s_rl = skin_part('s_rl', (-4, -2, 0), (0, 2, 12), (0, 16, 4, 12, 4), 64, 64, steve_m, (-2, 0, 12), steve_root)
s_ll = skin_part('s_ll', (0, -2, 0), (4, 2, 12), (16, 48, 4, 12, 4), 64, 64, steve_m, (2, 0, 12), steve_root)

# ---------------- Creeper (64x32) ----------------
cr_root = empty('Creeper', (3.4, 4.8, 0))
c_head = skin_part('c_head', (-4, -4, 18), (4, 4, 26), (0, 0, 8, 8, 8), 64, 32, creeper_m, (0, 0, 18), cr_root)
c_body = skin_part('c_body', (-4, -2, 6), (4, 2, 18), (16, 16, 8, 12, 4), 64, 32, creeper_m, (0, 0, 0), cr_root)
c_legs = []
for i, (cx, cy) in enumerate([(-2, -2), (2, -2), (-2, 2), (2, 2)]):
    c_legs.append(skin_part(f'c_leg{i}', (cx - 2, cy - 2, 0), (cx + 2, cy + 2, 6), (0, 16, 4, 6, 4),
                            64, 32, creeper_m, (cx, cy, 6), cr_root))
leg_phase = [0, 1, 1, 0]

# ---------------- wall of cobblestone ----------------
cu = (0.59, 0.81)
cv = (0.81, -0.59)
C0 = (1.2 * cu[0], 1.2 * cu[1])
wall_ang = math.atan2(cu[1], cu[0])
wall_order = [(-1, 0.5, 66), (0, 0.5, 68), (1, 0.5, 70), (-1, 1.5, 72), (0, 1.5, 74), (1, 1.5, 76)]
walls = []
for k, z, f in wall_order:
    px_, py_ = C0[0] + cv[0] * k, C0[1] + cv[1] * k
    b = obj('wall', cobble_me, (px_, py_, z))
    b.rotation_euler = (0, 0, wall_ang)
    kf(b, 'scale', 1, (0.001, 0.001, 0.001))
    kf(b, 'scale', f - 3, (0.001, 0.001, 0.001))
    kf(b, 'scale', f - 1, (1.15, 1.15, 1.15))
    kf(b, 'scale', f, (1, 1, 1))
    kf(b, 'scale', 91, (1, 1, 1))
    kf(b, 'scale', 92, (0.001, 0.001, 0.001))
    base = (px_, py_, z)
    kf(b, 'location', 85, base)
    kf(b, 'location', 87, (base[0] + 0.035, base[1], base[2]))
    kf(b, 'location', 89, (base[0] - 0.035, base[1] + 0.02, base[2]))
    kf(b, 'location', 91, base)
    walls.append((b, base))

# ---------------- explosion glow + light ----------------
bm_ = bmesh.new()
bmesh.ops.create_icosphere(bm_, subdivisions=3, radius=0.5)
boom_me = bpy.data.meshes.new('boom')
bm_.to_mesh(boom_me)
bm_.free()
boom_me.materials.append(boom_m)
boom = obj('boom', boom_me, (1.6, 2.2, 0.9))
kf(boom, 'scale', 1, (0.001, 0.001, 0.001))
kf(boom, 'scale', 91, (0.001, 0.001, 0.001))
kf(boom, 'scale', 94, (1.6, 1.6, 1.6))
kf(boom, 'scale', 100, (2.2, 2.2, 2.2))
kf(boom, 'scale', 112, (0.001, 0.001, 0.001))
sockkf(boom_bsdf.inputs['Emission Strength'], 1, 0.0)
sockkf(boom_bsdf.inputs['Emission Strength'], 91, 0.0)
sockkf(boom_bsdf.inputs['Emission Strength'], 93, 30.0)
sockkf(boom_bsdf.inputs['Emission Strength'], 100, 8.0)
sockkf(boom_bsdf.inputs['Emission Strength'], 112, 0.0)

ld = bpy.data.lights.new('boom_light', 'POINT')
ld.color = (1.0, 0.6, 0.25)
ld.energy = 0.0
lo = bpy.data.objects.new('boom_light', ld)
sc.collection.objects.link(lo)
lo.location = (1.6, 2.2, 1.0)
ld.energy = 0.0
ld.keyframe_insert('energy', frame=1)
ld.energy = 0.0
ld.keyframe_insert('energy', frame=91)
ld.energy = 900.0
ld.keyframe_insert('energy', frame=93)
ld.energy = 0.0
ld.keyframe_insert('energy', frame=112)

# ---------------- Steve keyframes ----------------
TURN = 2.51
kf(steve_root, 'rotation_euler', 1, (0, 0, 0))
kf(steve_root, 'rotation_euler', 40, (0, 0, 0))
kf(steve_root, 'rotation_euler', 52, (0, 0, TURN))
kf(steve_root, 'location', 1, (0, 0, 0))
kf(steve_root, 'location', 52, (0, 0, 0))
kf(steve_root, 'location', 56, (0, 0, 0.35))
kf(steve_root, 'location', 61, (0, 0, 0))
kf(steve_root, 'location', 92, (0, 0, 0))
kf(steve_root, 'location', 96, (0, 0, -0.04))
kf(steve_root, 'location', 120, (0, 0, 0))

kf(s_la, 'rotation_euler', 1, (0, 0, 0))
kf(s_la, 'rotation_euler', 20, (0.1, 0, 0))
kf(s_la, 'rotation_euler', 40, (0, 0, 0))
kf(s_la, 'rotation_euler', 52, (2.8, 0, 0))
kf(s_la, 'rotation_euler', 58, (2.5, 0, 0))
kf(s_la, 'rotation_euler', 63, (2.8, 0, 0))
kf(s_la, 'rotation_euler', 72, (2.5, 0, 0))
kf(s_la, 'rotation_euler', 84, (0, 0, 0))

kf(s_ra, 'rotation_euler', 1, (0, 0, 0))
kf(s_ra, 'rotation_euler', 20, (0.1, 0, 0))
kf(s_ra, 'rotation_euler', 40, (0, 0, 0))
kf(s_ra, 'rotation_euler', 52, (2.8, 0, 0))
kf(s_ra, 'rotation_euler', 62, (2.8, 0, 0))
kf(s_ra, 'rotation_euler', 65, (1.57, 0, 0))
kf(s_ra, 'rotation_euler', 68, (1.9, 0, 0))
kf(s_ra, 'rotation_euler', 71, (1.57, 0, 0))
kf(s_ra, 'rotation_euler', 74, (1.9, 0, 0))
kf(s_ra, 'rotation_euler', 78, (0, 0, 0))
kf(s_ra, 'rotation_euler', 116, (0, 0, 0))
kf(s_ra, 'rotation_euler', 124, (2.9, 0, 0))
kf(s_ra, 'rotation_euler', 192, (2.9, 0, 0))

kf(s_head, 'rotation_euler', 1, (0, 0, 0))
kf(s_head, 'rotation_euler', 52, (-0.25, 0, 0))
kf(s_head, 'rotation_euler', 62, (0, 0, 0))
kf(s_head, 'rotation_euler', 96, (0.5, 0, 0))
kf(s_head, 'rotation_euler', 110, (0.5, 0, 0))
kf(s_head, 'rotation_euler', 120, (-0.2, 0, 0))
kf(s_head, 'rotation_euler', 128, (0, 0, 0))

for leg in (s_rl, s_ll):
    kf(leg, 'rotation_euler', 1, (0, 0, 0))

# ---------------- Creeper keyframes ----------------
def smooth(t):
    return t * t * (3 - 2 * t)


P0 = (3.4, 4.8)
P1 = (1.6, 2.2)
for f in range(1, 52, 2):
    t = min(1.0, (f - 1) / 49.0)
    s = smooth(t)
    x = P0[0] + (P1[0] - P0[0]) * s + 0.05 * math.sin(f * 0.45)
    y = P0[1] + (P1[1] - P0[1]) * s
    th = math.atan2(-x, y)
    kf(cr_root, 'location', f, (x, y, 0.0 + 0.02 * abs(math.sin(f * 0.9))))
    kf(cr_root, 'rotation_euler', f, (0, 0, th))

for i, leg in enumerate(c_legs):
    kf(leg, 'rotation_euler', 1, (0, 0, 0))
    for f in range(1, 52, 3):
        sign = 1 if ((f // 3) + leg_phase[i]) % 2 == 0 else -1
        kf(leg, 'rotation_euler', f, (0.45 * sign, 0, 0))
    kf(leg, 'rotation_euler', 52, (0, 0, 0))

kf(cr_root, 'scale', 1, (1, 1, 1))
kf(cr_root, 'scale', 74, (1, 1, 1))
kf(cr_root, 'scale', 91, (1.18, 1.18, 1.18))
kf(cr_root, 'scale', 92, (0.001, 0.001, 0.001))
kf(cr_root, 'scale', 130, (0.001, 0.001, 0.001))

flicker = [(1, 0), (73, 0), (75, 1), (77, 0), (79, 1), (81, 0), (83, 1), (85, 0.2), (87, 1), (89, 0.4), (91, 1), (92, 0)]
for f, val in flicker:
    sockkf(creeper_bsdf.inputs['Emission Strength'], f, float(val))

# ---------------- Explosion: fragments (ballistic, linear keys) ----------------
prefs = bpy.context.preferences.edit
try:
    prefs.keyframe_new_interpolation_type = 'LINEAR'
except Exception:
    pass

CENTER = Vector((1.6, 2.2, 0.0))
FR_FRAMES = 40
n_frag = 0
for b, base in walls:
    for _ in range(7):
        s = random.uniform(0.12, 0.22)
        p = Vector((base[0] + random.uniform(-0.3, 0.3), base[1] + random.uniform(-0.3, 0.3), base[2] + random.uniform(0, 0.4)))
        d = Vector((base[0] - CENTER.x, base[1] - CENTER.y, 0)).normalized()
        v = d * random.uniform(2.5, 4.5) + Vector((random.uniform(-0.8, 0.8), random.uniform(-0.8, 0.8), random.uniform(3.0, 5.5)))
        w = Vector((random.uniform(-9, 9), random.uniform(-9, 9), random.uniform(-9, 9)))
        fr = obj('frag', cobble_me, tuple(p))
        fr.scale = (0.001, 0.001, 0.001)
        fr.keyframe_insert('scale', frame=1)
        fr.scale = (0.001, 0.001, 0.001)
        fr.keyframe_insert('scale', frame=91)
        fr.scale = (s, s, s)
        fr.keyframe_insert('scale', frame=92)
        dt = 1.0 / 24.0
        sub = 4
        floor = s / 2
        for i in range(FR_FRAMES + 1):
            f = 92 + i
            if i > 0:
                for _ in range(sub):
                    v.z += -9.8 * dt / sub
                    p = p + v * (dt / sub)
                    if p.z < floor:
                        p.z = floor
                        v.z = -v.z * 0.35
                        v.x *= 0.6
                        v.y *= 0.6
            t = i / 24.0
            fr.location = tuple(p)
            fr.keyframe_insert('location', frame=f)
            fr.rotation_euler = (w.x * t, w.y * t, w.z * t)
            fr.keyframe_insert('rotation_euler', frame=f)
        n_frag += 1

# ---------------- back to smooth interpolation ----------------
try:
    prefs.keyframe_new_interpolation_type = 'BEZIER'
except Exception:
    pass

# ---------------- crater: ground dips around the blast ----------------
for (x, y), gb in blocks.items():
    d = math.hypot(x - CENTER.x, y - CENTER.y)
    depth = 0.55 * max(0.0, 1 - d / 2.3)
    if depth > 0.01:
        kf(gb, 'location', 92, (x, y, -0.5))
        kf(gb, 'location', 104, (x, y, -0.5 - depth))

# ---------------- camera rig + camera ----------------
rig = empty('CamRig', (0, 0, 1.0))
kf(rig, 'location', 1, (0, 0, 1.0))
kf(rig, 'location', 91, (0, 0, 1.0))
kf(rig, 'location', 130, (0, 0, 1.0))
kf(rig, 'location', 180, (0, 0, 1.4))
kf(rig, 'location', 192, (0, 0, 1.4))
for f in range(92, 108):
    k = 1 - (f - 92) / 15.0
    kf(rig, 'location', f, (random.uniform(-0.06, 0.06) * k, random.uniform(-0.06, 0.06) * k, 1.0 + random.uniform(-0.05, 0.05) * k))
kf(rig, 'location', 108, (0, 0, 1.0))
kf(rig, 'location', 120, (0, 0, 1.0))

cam_d = bpy.data.cameras.new('cam')
cam_d.lens = 35
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
cam.parent = rig
cam.location = (-5.5, -6.5, 3.0)
cam.keyframe_insert('location', frame=1)
cam.location = (-5.5, -6.5, 3.0)
cam.keyframe_insert('location', frame=130)
cam.location = (1.6, 2.3, 0.2)
cam.keyframe_insert('location', frame=180)
cam.location = (1.6, 2.3, 0.2)
cam.keyframe_insert('location', frame=192)
tc = cam.constraints.new('TRACK_TO')
tc.target = rig
tc.track_axis = 'TRACK_NEGATIVE_Z'
tc.up_axis = 'UP_Y'
sc.camera = cam

# ---------------- render or test ----------------
if MODE == 'test':
    for tf in TEST_FRAMES:
        sc.frame_set(tf)
        sc.render.filepath = f'{OUT}/test_{tf}.png'
        bpy.ops.render.render(write_still=True)
        print('rendered', tf)
else:
    bpy.ops.render.render(animation=True)
print('DONE', n_frag, 'fragments')
