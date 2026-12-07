import bpy, math, random, sys
from mathutils import Vector

import os
HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'build', 'assets') + '/'
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.frame_start, S.frame_end = 1, 390
S.render.fps = 30
D = bpy.data

def img(name):
    im = D.images.load(A + name)
    return im

def mat_img(name, tex, tint=None, flash=False, alpha=False):
    m = D.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Roughness'].default_value = 0.9
    p.inputs['Specular IOR Level'].default_value = 0.15
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = img(tex)
    t.interpolation = 'Closest'
    col = t.outputs['Color']
    if tint:
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1
        ia=[i for i in mx.inputs if i.identifier=='A_Color'][0]; ib=[i for i in mx.inputs if i.identifier=='B_Color'][0]
        nt.links.new(col, ia); ib.default_value = (*tint, 1)
        col = [o for o in mx.outputs if o.identifier=='Result_Color'][0]
    if flash:
        v = nt.nodes.new('ShaderNodeValue'); v.name = 'flash'; v.outputs[0].default_value = 0
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(v.outputs[0], mx.inputs['Factor']); nt.links.new(col, [i for i in mx.inputs if i.identifier=='A_Color'][0])
        [i for i in mx.inputs if i.identifier=='B_Color'][0].default_value = (1, 1, 1, 1)
        col = [o for o in mx.outputs if o.identifier=='Result_Color'][0]
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 2.5
        nt.links.new(v.outputs[0], mm.inputs[0])
        nt.links.new(mm.outputs[0], p.inputs['Emission Strength'])
        p.inputs['Emission Color'].default_value = (1, 1, 1, 1)
    nt.links.new(col, p.inputs['Base Color'])
    if alpha:
        nt.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
    return m

def mat_col(name, c, em=0):
    m = D.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = 0.9
    if em:
        p.inputs['Emission Color'].default_value = (*c, 1); p.inputs['Emission Strength'].default_value = em
    return m

GT = (0.30, 0.72, 0.16)
M = {
 'top': mat_img('grass_top', 'grass_block_top.png', tint=GT),
 'side': mat_img('grass_side', 'grass_block_side.png'),
 'dirt': mat_img('dirt', 'dirt.png'),
 'cob': mat_img('cobble', 'cobblestone.png'),
 'log': mat_img('log', 'oak_log.png'),
 'leaf': mat_img('leaves', 'oak_leaves.png', tint=(0.35, 0.65, 0.25), alpha=True),
}

def link(o):
    S.collection.objects.link(o); return o

def faces_box(x0, y0, z0, x1, y1, z1):
    return {
     '+z': [(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)],
     '-z': [(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0)],
     '-y': [(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)],
     '+y': [(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)],
     '+x': [(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],
     '-x': [(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)],
    }
UVQ = [(0,0),(1,0),(1,1),(0,1)]

def block_mesh(name, blocks, solid_set=None):
    """blocks: dict (x,y,z)->kind ; cull faces touching solid_set"""
    solid = solid_set if solid_set is not None else set(blocks)
    mats = ['top','side','dirt','cob','log','leaf']
    verts, faces, uvs, mi = [], [], [], []
    nb = {'+z':(0,0,1),'-z':(0,0,-1),'+x':(1,0,0),'-x':(-1,0,0),'+y':(0,1,0),'-y':(0,-1,0)}
    for (x,y,z), k in blocks.items():
        for f, q in faces_box(x,y,z,x+1,y+1,z+1).items():
            n = nb[f]
            if (x+n[0],y+n[1],z+n[2]) in solid and k != 'leaf': continue
            if k == 'grass':
                m = 'top' if f=='+z' else ('dirt' if f=='-z' else 'side')
            else: m = k
            b = len(verts); verts += q; faces.append((b,b+1,b+2,b+3)); uvs += UVQ; mi.append(mats.index(m))
    me = D.meshes.new(name); me.from_pydata(verts, [], faces)
    uvl = me.uv_layers.new()
    for i, l in enumerate(me.loops): uvl.data[i].uv = uvs[l.vertex_index]
    for m in mats: me.materials.append(M[m])
    for p, i in zip(me.polygons, mi): p.material_index = i
    return link(D.objects.new(name, me))

# ---------- terrain ----------
crater = set()
CR = (0.5, -4.5)
for x in range(-4, 5):
    for y in range(-9, 0):
        d = math.hypot(x+0.5-CR[0], y+0.5-CR[1])
        if d < 2.2: crater.add((x, y, -1))
        if d < 1.2: crater.add((x, y, -2))
ground = {}
for x in range(-26, 27):
    for y in range(-26, 40):
        h = 0
        r = math.hypot(x, y-4)
        if r > 13:
            h = int(max(0, (math.sin(x*0.35)+math.cos(y*0.28)+1.2) * min(1, (r-13)/6) * 1.6))
        for z in range(-3, h):
            if (x, y, z) in crater: continue
            ground[(x,y,z)] = 'grass' if z == h-1 else 'dirt'
# crater fill (removed at blast)
fill = {}
for c in crater:
    fill[c] = 'grass' if c[2] == -1 else 'dirt'
solid_all = set(ground) | set(fill)
block_mesh('terrain', ground, solid_all)
fill_obj = block_mesh('craterfill', fill, solid_all)

def heightat(x, y):
    h = 0
    while (x, y, h) in ground: h += 1
    return h

# trees
trees = {}
for (tx, ty) in [(-9,9),(7,14),(-15,-4),(13,-8),(-6,20),(16,6),(-19,13),(4,24),(11,-17),(-12,-15)]:
    hb = heightat(tx, ty)
    th = random.randint(4, 6)
    for z in range(hb, hb+th): trees[(tx,ty,z)] = 'log'
    for dx in range(-2,3):
        for dy in range(-2,3):
            for dz in range(th-2, th+2):
                if abs(dx)+abs(dy) > (3 if dz < th else 1) : continue
                if dx==0 and dy==0 and dz < th: continue
                if random.random() < 0.08: continue
                trees[(tx+dx,ty+dy,hb+dz)] = 'leaf'
block_mesh('trees', trees)

# grass tufts / flowers
def cross_plant(tex, tint, pos, s=1.0):
    m = mat_img('pl_'+tex, tex, tint=tint, alpha=True) if ('pl_'+tex) not in D.materials else D.materials['pl_'+tex]
    verts=[]; faces=[]; uv=[]
    for a in (math.pi/4, -math.pi/4):
        c, si = math.cos(a)*0.5*s, math.sin(a)*0.5*s
        b=len(verts)
        verts += [(-c,-si,0),(c,si,0),(c,si,s),(-c,-si,s)]
        faces.append((b,b+1,b+2,b+3)); uv += UVQ
    me = D.meshes.new('pl'); me.from_pydata(verts,[],faces)
    u = me.uv_layers.new()
    for i,l in enumerate(me.loops): u.data[i].uv = uv[l.vertex_index]
    me.materials.append(m)
    o = link(D.objects.new('plant', me)); o.location = pos
    return o
for i in range(260):
    x = random.randint(-14, 14); y = random.randint(-12, 16)
    if (x, y, -1) in crater or (-2 <= x <= 2 and -3 <= y <= 1): continue
    h = heightat(x, y)
    r = random.random()
    tex, tint = ('short_grass.png', GT) if r < 0.86 else (('poppy.png', None) if r < 0.93 else ('dandelion.png', None))
    cross_plant(tex, tint, (x+0.5, y+0.5, h), 0.9)

# ---------- character builder ----------
P = 1/16
def skin_box(name, mat, W, H, size, uvorg, pivot_off, parent):
    w, h, d = size; u, v = uvorg
    x0, x1 = -w/2*P, w/2*P; y0, y1 = -d/2*P, d/2*P; z0, z1 = 0, h*P
    ox, oy, oz = pivot_off
    fb = faces_box(x0+ox, y0+oy, z0+oz, x1+ox, y1+oy, z1+oz)
    # pixel rects (u0,v0,u1,v1) mapped so quad corner order matches faces_box ordering
    rects = {
     '-y': (u+d, v+d, u+d+w, v+d+h),
     '+x': (u+d+w, v+d, u+2*d+w, v+d+h),
     '+y': (u+2*d+w, v+d, u+2*d+2*w, v+d+h),
     '-x': (u, v+d, u+d, v+d+h),
     '+z': (u+d, v, u+d+w, v+d),
     '-z': (u+d+w, v, u+d+2*w, v+d),
    }
    verts=[]; faces=[]; uv=[]
    for f, q in fb.items():
        a0, b0, a1, b1 = rects[f]
        U0, U1 = a0/W, a1/W; Vt, Vb = 1-b0/H, 1-b1/H
        if f in ('-y','+x','+y','-x'):
            quv = [(U0,Vb),(U1,Vb),(U1,Vt),(U0,Vt)]
        elif f == '+z':
            quv = [(U0,Vb),(U1,Vb),(U1,Vt),(U0,Vt)]
        else:
            quv = [(U0,Vt),(U1,Vt),(U1,Vb),(U0,Vb)]
        b=len(verts); verts += q; faces.append((b,b+1,b+2,b+3)); uv += quv
    me = D.meshes.new(name); me.from_pydata(verts,[],faces)
    ul = me.uv_layers.new()
    for i,l in enumerate(me.loops): ul.data[i].uv = uv[i]
    me.materials.append(mat)
    o = link(D.objects.new(name, me)); o.parent = parent
    return o

def empty(name, loc, parent=None):
    e = link(D.objects.new(name, None)); e.location = loc; e.parent = parent
    e.rotation_mode = 'XYZ'; return e

def K(o, f, **kw):
    for k, v in kw.items():
        if k == 'rz': o.rotation_euler[2] = math.radians(v); o.keyframe_insert('rotation_euler', index=2, frame=f)
        elif k == 'rx': o.rotation_euler[0] = math.radians(v); o.keyframe_insert('rotation_euler', index=0, frame=f)
        elif k == 'ry': o.rotation_euler[1] = math.radians(v); o.keyframe_insert('rotation_euler', index=1, frame=f)
        elif k in ('x','y','z'):
            i = 'xyz'.index(k); o.location[i] = v; o.keyframe_insert('location', index=i, frame=f)
        elif k == 's':
            o.scale = (v, v, v) if not isinstance(v, tuple) else v; o.keyframe_insert('scale', frame=f)

# Steve (faces -Y in local space)
sm = mat_img('steve', 'steve.png')
st = empty('steve', (0.5, 0.5, 0))
hip = empty('st_hip', (0, 0, 12*P), st)
body = empty('st_body', (0, 0, 0), hip)
skin_box('st_torso', sm, 64, 64, (8,12,4), (16,16), (0,0,0), body)
neck = empty('st_neck', (0, 0, 12*P), body)
skin_box('st_head', sm, 64, 64, (8,8,8), (0,0), (0,0,0), neck)
shR = empty('st_armR', (-6*P, 0, 10*P), body)
skin_box('st_armRm', sm, 64, 64, (4,12,4), (40,16), (0,0,-10*P), shR)
shL = empty('st_armL', (6*P, 0, 10*P), body)
skin_box('st_armLm', sm, 64, 64, (4,12,4), (32,48), (0,0,-10*P), shL)
lgR = empty('st_legR', (-2*P, 0, 0), hip)
skin_box('st_legRm', sm, 64, 64, (4,12,4), (0,16), (0,0,-12*P), lgR)
lgL = empty('st_legL', (2*P, 0, 0), hip)
skin_box('st_legLm', sm, 64, 64, (4,12,4), (16,48), (0,0,-12*P), lgL)
thumb_m = mat_col('thumb', (0.5, 0.33, 0.24))
bpy.ops.mesh.primitive_cube_add(size=1)
thumb = bpy.context.object; thumb.data.materials.append(thumb_m)
thumb.parent = shR; thumb.location = (0, -2.6*P, -9*P); thumb.scale = (1.2*P, 1.6*P, 3.0*P)

# Creeper (64x32 tex), faces -Y local
cm = mat_img('creeper', 'creeper.png', flash=True)
flashv = cm.node_tree.nodes['flash'].outputs[0]
cr = empty('creeper', (0.5, -13, 0))
cbody = empty('cr_body', (0, 0, 6*P), cr)
skin_box('cr_torso', cm, 64, 32, (8,12,4), (16,16), (0,0,0), cbody)
cneck = empty('cr_neck', (0,0,12*P), cbody)
skin_box('cr_head', cm, 64, 32, (8,8,8), (0,0), (0,0,0), cneck)
clegs = []
for i,(lx,ly) in enumerate([(-2,-4),(2,-4),(-2,4),(2,4)]):
    e = empty('cr_leg%d'%i, (lx*P, ly*P, 6*P), cr)
    skin_box('cr_legm%d'%i, cm, 64, 32, (4,6,4), (0,16), (0,0,-6*P), e)
    clegs.append(e)

# ---------- animation ----------
F_TURN, F_WALL0, F_BOOM = 98, 132, 206
# Steve idle facing sunset (+Y): rz=180
K(st, 1, rz=180, x=0.5, y=0.5, z=0)
for f in range(1, F_TURN, 30):
    K(body, f, rx=0); K(body, f+15, rx=-1.5)
    K(neck, f+4, rx=-6, rz=4*math.sin(f)); K(neck, f+19, rx=-3, rz=-5*math.sin(f))
    K(shR, f, rx=2, ry=-3); K(shR, f+15, rx=-2, ry=-5)
    K(shL, f, rx=-2, ry=3); K(shL, f+15, rx=2, ry=5)
K(neck, F_TURN-6, rx=-3, rz=0)
K(st, F_TURN-2, rz=180)
# head snaps first
K(neck, F_TURN+3, rz=-70, rx=8)
K(neck, F_TURN+6, rz=-75, rx=10)
K(st, F_TURN+3, rz=170)
K(st, F_TURN+10, rz=-8+360-360)
K(neck, F_TURN+10, rz=10, rx=-8)
K(neck, F_TURN+14, rz=0, rx=-14)
# panic: hop back + arms up + squash
K(st, F_TURN+11, z=0, y=0.5, s=1.0)
K(st, F_TURN+13, s=(1.08,1.08,0.85))
K(st, F_TURN+17, z=0.55, y=1.0, s=(0.94,0.94,1.1))
K(st, F_TURN+22, z=0, y=1.3, s=(1.1,1.1,0.82))
K(st, F_TURN+26, s=1.0)
K(shR, F_TURN+9, rx=0, ry=0); K(shL, F_TURN+9, rx=0, ry=0)
K(shR, F_TURN+15, rx=-160, ry=-25); K(shL, F_TURN+15, rx=-160, ry=25)
K(body, F_TURN+12, rx=0); K(body, F_TURN+16, rx=-12)
for j, f in enumerate(range(F_TURN+16, F_WALL0, 4)):
    a = 1 if j % 2 else -1
    K(neck, f, rz=22*a, rx=-10)
    K(shR, f, rx=-150-12*a); K(shL, f, rx=-150+12*a)
K(neck, F_WALL0-1, rz=0, rx=0)
K(body, F_WALL0-2, rx=0)
K(lgR, F_TURN+16, rx=0); K(lgL, F_TURN+16, rx=0)
for j, f in enumerate(range(F_TURN+18, F_WALL0, 3)):
    a = 1 if j%2 else -1
    K(lgR, f, rx=25*a); K(lgL, f, rx=-25*a)
K(lgR, F_WALL0, rx=0); K(lgL, F_WALL0, rx=0)

# Wall placement: 6 blocks, 2 rows
wall_cells = [(-1,-2,0),(0,-2,0),(1,-2,0),(-1,-2,1),(0,-2,1),(1,-2,1)]
wall_objs = []
for i, c in enumerate(wall_cells):
    o = block_mesh('wall%d'%i, {c: 'cob'}, set())
    for p in o.data.vertices: p.co -= Vector((c[0]+0.5, c[1]+0.5, c[2]+0.5))
    o.location = (c[0]+0.5, c[1]+0.5, c[2]+0.5)
    fp = F_WALL0 + 6 + i*7
    K(o, 1, s=0.0); K(o, fp-1, s=0.0); K(o, fp+2, s=1.25); K(o, fp+5, s=0.92); K(o, fp+8, s=1.0)
    wall_objs.append((o, fp))
    # arm swing
    K(shR, fp-4, rx=-40, ry=0); K(shR, fp, rx=-115, ry=-10*(c[0])); K(shR, fp+3, rx=-70)
    K(neck, fp, rx=8 if c[2]==0 else -10, rz=-14*c[0])
    K(body, fp, rx=4); K(body, fp+3, rx=0)
K(shL, F_WALL0, rx=-35, ry=15)
lastp = wall_objs[-1][1]
K(shR, lastp+8, rx=-10); K(neck, lastp+8, rx=-4, rz=0)
# cower before boom
K(st, F_BOOM-14, z=0, y=1.3, s=1.0)
K(st, F_BOOM-6, z=-0.08, s=(1.06,1.06,0.9))
K(shR, F_BOOM-14, rx=-10, ry=0); K(shR, F_BOOM-5, rx=-170, ry=-30)
K(shL, F_BOOM-14, rx=-35, ry=15); K(shL, F_BOOM-5, rx=-170, ry=30)
K(neck, F_BOOM-5, rx=20)
K(body, F_BOOM-5, rx=10)
# blast knockback
K(st, F_BOOM+3, y=2.1, z=0.35, s=(0.95,0.95,1.06))
K(st, F_BOOM+9, y=2.5, z=0.0, s=(1.1,1.1,0.85))
K(st, F_BOOM+14, y=2.5, s=1.0)
K(body, F_BOOM+3, rx=-20); K(body, F_BOOM+12, rx=12)
K(shR, F_BOOM+3, rx=-200, ry=-50); K(shL, F_BOOM+3, rx=-200, ry=50)
K(shR, F_BOOM+12, rx=-165, ry=-30); K(shL, F_BOOM+12, rx=-165, ry=30)
# crouch hidden behind rubble (cut at 262)
F_PEEK = 266
K(st, 255, y=2.5, z=0)
K(st, 261, y=-0.4, z=-0.95)
K(st, F_PEEK, z=-0.95)
K(body, 261, rx=14); K(neck, 255, rx=20); K(neck, 261, rx=0, rz=0)
K(shR, 261, rx=-60, ry=-5); K(shL, 261, rx=-60, ry=5)
# peek: rise slowly, look left/right
K(st, F_PEEK+10, z=-0.62)
K(st, F_PEEK+20, z=-0.55)
K(neck, F_PEEK+8, rz=0, rx=-5); K(neck, F_PEEK+16, rz=28); K(neck, F_PEEK+26, rz=-28); K(neck, F_PEEK+33, rz=0, rx=0)
K(st, F_PEEK+30, z=-0.5)
K(st, F_PEEK+38, z=0.0, s=(0.95,0.95,1.06))
K(st, F_PEEK+43, z=0.0, s=1.0)
K(body, F_PEEK+36, rx=0)
K(shR, F_PEEK+30, rx=-40, ry=-5); K(shL, F_PEEK+30, rx=-40, ry=5)
K(shL, F_PEEK+40, rx=0, ry=0)
# thumbs up
F_TH = F_PEEK + 46
K(thumb, 1, s=(0,0,0)); K(thumb, F_TH-1, s=(0,0,0))
K(thumb, F_TH+3, s=(1.2*P*1.4, 1.6*P*1.4, 3*P*1.4)); K(thumb, F_TH+7, s=(1.2*P, 1.6*P, 3*P))
K(shR, F_TH-6, rx=-30, ry=0); K(shR, F_TH+2, rx=-92, ry=18); K(shR, F_TH+6, rx=-76, ry=14); K(shR, 390, rx=-80, ry=15)
K(neck, F_TH+2, rx=6, rz=-12); K(neck, F_TH+8, rx=-6, rz=8); K(neck, F_TH+14, rx=4, rz=-6); K(neck, 390, rx=0, rz=-4)
K(body, F_TH+2, rx=-4); K(body, F_TH+8, rx=2); K(body, 390, rx=0)
for f in range(F_TH+20, 391, 24):
    K(shL, f, rx=-3); K(shL, f+12, rx=3)

# creeper walk (rz=180 facing +Y)
K(cr, 1, rz=180, y=-13); K(cr, 84, y=-4.5)
for f in range(1, 86, 6):
    a = 1 if (f//6) % 2 else -1
    for i, e in enumerate(clegs):
        sgn = a if i in (0,3) else -a
        K(e, f, rx=28*sgn)
    K(cneck, f, rz=4*a)
for e in clegs: K(e, 92, rx=0)
K(cneck, 92, rz=0)
K(cneck, 100, rz=-6); K(cneck, 106, rz=6); K(cneck, 112, rz=0)
# flashing, accelerating
flashes = [100, 120, 136, 150, 162, 172, 180, 187, 193, 198, 202]
flashv.default_value = 0; flashv.keyframe_insert('default_value', frame=1)
for f in flashes:
    for ff, v in ((f-1, 0), (f+1, 1), (f+3, 0)):
        flashv.default_value = v; flashv.keyframe_insert('default_value', frame=ff)
flashv.default_value = 1; flashv.keyframe_insert('default_value', frame=F_BOOM-2)
K(cr, 1, s=1.0); K(cr, 178, s=1.0)
K(cr, 192, s=(1.15,1.15,1.05)); K(cr, 198, s=(1.08,1.08,1.12)); K(cr, F_BOOM-2, s=(1.45,1.45,1.3)); K(cr, F_BOOM-1, s=1.5)
K(cr, F_BOOM, s=0.0)
for o in [cr]:
    o.hide_render = False; o.keyframe_insert('hide_render', frame=F_BOOM-1)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=F_BOOM)
for ch in cr.children_recursive:
    ch.hide_render = False; ch.keyframe_insert('hide_render', frame=F_BOOM-1)
    ch.hide_render = True; ch.keyframe_insert('hide_render', frame=F_BOOM)
fill_obj.hide_render = False; fill_obj.keyframe_insert('hide_render', frame=F_BOOM)
fill_obj.hide_render = True; fill_obj.keyframe_insert('hide_render', frame=F_BOOM+1)
# wall: top row + right block blow away; rubble remains (2 bottom blocks, nudged)
for i, (o, fp) in enumerate(wall_objs):
    if i in (0, 1):
        K(o, F_BOOM, rz=0, x=o.location.x, y=o.location.y)
        K(o, F_BOOM+4, rz=(-9 if i==0 else 7), y=o.location.y + 0.15, x=o.location.x + (-0.08 if i==0 else 0.05))
    else:
        o.hide_render = False; o.keyframe_insert('hide_render', frame=F_BOOM)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=F_BOOM+1)

# debris
deb_m = [M['cob'], M['dirt'], M['top'], M['cob']]
G = -22.0
for i in range(70):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.uv.reset(); bpy.ops.object.mode_set(mode='OBJECT')
    from_wall = i < 34
    if from_wall:
        c = wall_cells[random.choice([2,3,4,5])]
        p0 = Vector((c[0]+random.random(), c[1]+random.random(), c[2]+random.random()))
        v = Vector((random.uniform(-2.5, 2.5), random.uniform(2.0, 7), random.uniform(3, 8)))
        o.data.materials.append(M['cob'])
    else:
        p0 = Vector((CR[0]+random.uniform(-1.6,1.6), CR[1]+random.uniform(-1.6,1.6), random.uniform(-1.5,0)))
        dv = (p0.to_2d() - Vector(CR)).normalized() if (p0.to_2d()-Vector(CR)).length > 0.01 else Vector((1,0))
        sp = random.uniform(2, 6)
        v = Vector((dv.x*sp, dv.y*sp, random.uniform(5, 11)))
        o.data.materials.append(random.choice(deb_m[1:3]))
    sz = random.uniform(0.16, 0.34)
    o.location = p0
    K(o, 1, s=0.0); K(o, F_BOOM-1, s=0.0); K(o, F_BOOM, s=sz)
    rv = Vector([random.uniform(-900, 900) for _ in range(3)])
    landed = False
    for k in range(0, 48, 2):
        t = k/30
        p = p0 + v*t + Vector((0,0,0.5*G*t*t))
        if p.z < sz/2 and t > 0.1:
            p.z = sz/2; landed = True
        if not landed:
            o.rotation_euler = (math.radians(rv.x*t), math.radians(rv.y*t), math.radians(rv.z*t))
            o.keyframe_insert('rotation_euler', frame=F_BOOM+k)
            o.location = p; o.keyframe_insert('location', frame=F_BOOM+k)
    K(o, F_BOOM+36, s=sz); K(o, F_BOOM+56, s=0.0)
    if o.animation_data:
        for fc in o.animation_data.action.fcurves if hasattr(o.animation_data.action,'fcurves') else []:
            pass

# smoke puffs (blocky)
smoke_m = mat_col('smoke', (0.62, 0.6, 0.58), em=0.12)
fire_m = mat_col('fireball', (1.0, 0.7, 0.3), em=8)
for i in range(26):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    fire = i < 8
    o.data.materials.append(fire_m if fire else smoke_m)
    d = Vector((random.uniform(-1,1), random.uniform(-1,1), random.uniform(0,1.2))).normalized()
    p0 = Vector((CR[0], CR[1], 0.8)) + d*0.3
    p1 = Vector((CR[0], CR[1], 0.8)) + d*random.uniform(1.6, 3.4) + Vector((0,0,random.uniform(0.3, 1.5)))
    o.location = p0
    s = random.uniform(0.6, 1.3) * (1.2 if fire else 1)
    o.rotation_euler = [random.uniform(0, 6.28) for _ in range(3)]
    K(o, 1, s=0.0); K(o, F_BOOM-1, s=0.0)
    K(o, F_BOOM+1, s=s*0.6)
    o.location = p0; o.keyframe_insert('location', frame=F_BOOM)
    life = 8 if fire else random.randint(30, 55)
    K(o, F_BOOM+4, s=s*1.3)
    o.location = p1; o.keyframe_insert('location', frame=F_BOOM+life)
    o.location = p1 + Vector((0,0,0.8)); o.keyframe_insert('location', frame=F_BOOM+life+10)
    K(o, F_BOOM+life+10, s=0.0)

# ---------- lighting / world ----------
w = D.worlds.new('w'); S.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ')
ramp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs['Z'], ramp.inputs[0])
cr_ = ramp.color_ramp
cr_.elements[0].position = 0.0; cr_.elements[0].color = (1.0, 0.42, 0.14, 1)
cr_.elements[1].position = 0.45; cr_.elements[1].color = (0.10, 0.12, 0.32, 1)
e = cr_.elements.new(0.08); e.color = (0.95, 0.38, 0.30, 1)
e = cr_.elements.new(0.2); e.color = (0.55, 0.28, 0.45, 1)
nt.links.new(ramp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.6

sunpos = Vector((-70, 55, 7))
target0 = empty('origin', (0, 0, 0))
L = D.lights.new('sun', 'SUN'); L.energy = 4.0; L.color = (1.0, 0.62, 0.35); L.angle = math.radians(3)
lo = link(D.objects.new('sun', L)); lo.location = sunpos
c = lo.constraints.new('TRACK_TO'); c.target = target0; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
F2 = D.lights.new('fill', 'SUN'); F2.energy = 1.3; F2.color = (0.8, 0.75, 1.0)
fo = link(D.objects.new('fill', F2)); fo.rotation_euler = (math.radians(50), 0, math.radians(-120))
sd = mat_col('sundisc', (1.0, 0.7, 0.3), em=12)
bpy.ops.mesh.primitive_plane_add(size=9, location=sunpos)
sdo = bpy.context.object; sdo.data.materials.append(sd)
c = sdo.constraints.new('TRACK_TO'); c.target = target0; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
sdo.visible_shadow = False
bl = D.lights.new('blast', 'POINT'); bl.color = (1, 0.8, 0.5); bl.shadow_soft_size = 1
blo = link(D.objects.new('blast', bl)); blo.location = (CR[0], CR[1], 1.2)
for f, en in ((1,0),(F_BOOM-1,0),(F_BOOM,30000),(F_BOOM+3,18000),(F_BOOM+12,2500),(F_BOOM+30,0)):
    bl.energy = en; bl.keyframe_insert('energy', frame=f)
fl = D.lights.new('flashl', 'POINT'); fl.color = (1,1,1); fl.shadow_soft_size = 0.5
flo = link(D.objects.new('flashl', fl)); flo.parent = cbody; flo.location = (0, 0.1, 1.0)
for f in flashes:
    for ff, v in ((f-1,0),(f+1,120),(f+3,0)):
        fl.energy = v; fl.keyframe_insert('energy', frame=ff)
fl.energy = 160; fl.keyframe_insert('energy', frame=F_BOOM-2)
fl.energy = 0; fl.keyframe_insert('energy', frame=F_BOOM)

ka = D.lights.new('key', 'AREA'); ka.size = 3; ka.color = (1.0, 0.8, 0.65)
kao = link(D.objects.new('key', ka)); kao.location = (2.5, -5, 3)
c = kao.constraints.new('TRACK_TO'); c.target = target0; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
for f, en in ((1, 0), (F_BOOM+55, 0), (F_BOOM+56, 350)):
    ka.energy = en; ka.keyframe_insert('energy', frame=f)
# ---------- camera ----------
cd = D.cameras.new('cam'); cam = link(D.objects.new('cam', cd)); S.camera = cam
tgt = empty('camtgt', (0,0,1))
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
def CK(f, pos, look, lens, const=False):
    cam.location = pos; tgt.location = look; cd.lens = lens
    cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f); cd.keyframe_insert('lens', frame=f)
    return f
cuts = []
CK(1, (9.5, -0.5, 3.2), (0.3, -2.5, 1.0), 30)
CK(96, (7.6, -1.8, 2.3), (0.4, -2.0, 1.1), 34)
cuts.append(97)
CK(97, (2.6, -3.6, 1.6), (0.5, 0.7, 1.55), 40)
CK(130, (2.0, -3.0, 1.7), (0.5, 1.2, 1.45), 44)
cuts.append(131)
CK(131, (6.5, 3.6, 3.8), (0.4, -2.5, 0.8), 30)
CK(F_BOOM-1, (5.6, 2.6, 3.0), (0.4, -2.8, 0.9), 33)
cuts.append(F_BOOM)
CK(F_BOOM, (10.5, -0.5, 3.6), (0.3, -3.0, 1.2), 28)
CK(F_BOOM+55, (11.5, 0.5, 4.2), (0.3, -2.4, 1.0), 26)
cuts.append(F_BOOM+56)
CK(F_BOOM+56, (0.4, -6.8, 1.3), (0.5, 0.0, 0.9), 35)
CK(F_TH-4, (0.45, -6.0, 1.4), (0.5, -0.3, 1.2), 37)
CK(F_TH+14, (0.45, -5.6, 1.5), (0.5, -0.3, 1.4), 38)
CK(390, (0.6, -3.0, 1.62), (0.45, -0.4, 1.5), 50)
# cut handling: make segment before each cut constant
for o in (cam, tgt, cd):
    act = o.animation_data.action
    try: fcs = act.fcurves
    except Exception:
        fcs = act.layers[0].strips[0].channelbags[0].fcurves
    for fc in fcs:
        for kp in fc.keyframe_points:
            if int(kp.co.x) + 1 in cuts: kp.interpolation = 'CONSTANT'
# shake
import random as R
for k in range(0, 24):
    f = F_BOOM + k; a = 0.35 * (1 - k/24)**1.5
    cam.delta_location = (R.uniform(-a,a), R.uniform(-a,a), R.uniform(-a,a)); cam.keyframe_insert('delta_location', frame=f)
cam.delta_location = (0,0,0); cam.keyframe_insert('delta_location', frame=F_BOOM-1); cam.keyframe_insert('delta_location', frame=F_BOOM+24)
for k in range(1, 10):
    f = F_BOOM - 20 + 2*k; a = 0.02*k
    cam.delta_location = (R.uniform(-a,a), R.uniform(-a,a), R.uniform(-a,a)); cam.keyframe_insert('delta_location', frame=f)

# ---------- render ----------
r = S.render
r.engine = 'CYCLES'
S.cycles.device = 'CPU'
S.cycles.samples = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 16
S.cycles.use_denoising = True
S.cycles.max_bounces = 3
S.cycles.diffuse_bounces = 2
S.cycles.glossy_bounces = 1
S.cycles.transparent_max_bounces = 8
r.resolution_x, r.resolution_y = 1280, 720
r.resolution_percentage = 100
r.use_motion_blur = True; r.motion_blur_shutter = 0.4
S.view_settings.view_transform = 'AgX'
S.view_settings.look = 'AgX - Punchy'
S.view_settings.exposure = 0.3
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'build', 'creeper_scene.blend'))
print('built')
