"""export_models.py: build the repo's 3D props and write each one as a .glb next to its prop, in <prop>/3d/.

    python3 export_models.py                 # every model that bpy 5.3 (or numpy alone) can build
    python3 export_models.py pigeon griffin-adult
    python3 export_models.py --list
    xvfb-run -a blender -b --python export_models.py -- robin      # the robin needs Blender 4.0

Low-poly props (meshkit / lowpoly-gl, the marble box sets) are written with glb.py and numpy. Blender props are
baked to vertex colours with bake.py (Cycles on the CPU) and simplified with gltfpack when it's installed
(npm i -g gltfpack). Every model gets its own process, so scenes and memory don't leak between them.
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
LOWPOLY = os.path.join(REPO, 'shared', 'lowpoly-gl')
sys.path.insert(0, HERE)

# ------------------------------------------------------------------ settings
OUT_ROOT = os.environ.get('GLB_OUT_ROOT', REPO)      # models go to OUT_ROOT/<channel>/<prop>/3d/<name>.glb
MAX_TRIS = int(os.environ.get('GLB_MAX_TRIS', '60000'))   # per Blender model, after gltfpack (about 0.85 MB)
YAW = 30.0                                           # degrees the creatures turn from facing the camera
WING_FOLD = 0.8                                      # the adult griffin's wings, 0 open .. 1 folded
CHUTE_KEEP = 14.0                                    # units of the marble sets' feeder chute to keep


def out_path(prop, name):
    d = os.path.join(OUT_ROOT, prop, '3d')                  # not models/: many props gitignore that for voice weights
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name + '.glb')


# ------------------------------------------------------------------ numpy models
def hooded_man(name, prop):
    import numpy as np
    d = os.path.join(REPO, prop)
    sys.path[:0] = [d, LOWPOLY]
    npz = os.path.join(d, 'out', 'man.npz')
    if not os.path.exists(npz):
        subprocess.run([sys.executable, 'build_man.py'], cwd=d, check=True)
    import glb, man, meshkit
    from poses import G
    pose = dict(G['rest'])
    return glb.write(out_path(prop, name), glb.from_items(meshkit.load(npz), man.items(pose)), name=name)


LOWPOLY_PIECES = {
    'pigeon': ['pg_body', 'pg_beak', 'pg_legs', 'pg_eyes', 'pg_led', 'pg_wing_L', 'pg_wing_R'],
    'saucer': ['saucer_body', 'saucer_dome', 'saucer_lights'],
    'jet': ['jet_body', 'jet_stripe'],
    'car': ['car_body', 'car_glass', 'car_wheels', 'car_lights'],
    'protesters': ['person', 'person_up', 'sign_board', 'sign_stick'],
}
GLOW = {'pg_led': (1.0, 0.1, 0.05), 'saucer_lights': (0.6, 0.95, 1.0), 'car_lights': (0.9, 0.9, 0.85)}
WING_DROOP = 0.35                                    # radians the pigeon's wings fold down
SHINY = {'saucer_body': (0.3, 0.6), 'saucer_dome': (0.15, 0.0), 'car_body': (0.35, 0.0), 'car_glass': (0.1, 0.0),
         'jet_body': (0.4, 0.0), 'pg_eyes': (0.2, 0.0)}


def lowpoly_piece(name, prop):
    d = os.path.join(REPO, prop)
    sys.path[:0] = [d, LOWPOLY]
    import glb, preview
    import sets as S
    import numpy as np
    preview.pieces()
    items = []
    for nm in LOWPOLY_PIECES[name]:
        M = np.eye(4)
        if nm.startswith('pg_wing'):
            # the wing parts are stored relative to their pivot twice over (sets.pigeon() already builds them
            # around the pivot), so put them back at the shoulder and fold them down a little
            piv = np.asarray(S.WING_PIVOT[nm[3:]], float)
            a = (1 if nm.endswith('L') else -1) * WING_DROOP
            R = np.eye(4); R[0, 0] = R[2, 2] = math.cos(a); R[0, 2] = math.sin(a); R[2, 0] = -math.sin(a)
            T1 = np.eye(4); T1[:3, 3] = piv
            M = T1 @ R @ T1
        items.append((nm, M, {}))
    meshes = glb.from_items(preview.mk.PARTS, items)
    for m in meshes:
        if m['name'] in GLOW:
            m['emit'] = GLOW[m['name']]
        if m['name'] in SHINY:
            m['rough'], m['metal'] = SHINY[m['name']]
    return glb.write(out_path(prop, name), meshes, name=name)


def _box(mn, mx):
    import numpy as np
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    v = np.array([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    q = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)]
    tri = [(a, b, c) for a, b, c, e in q] + [(a, c, e) for a, b, c, e in q]
    return v[np.array(tri).reshape(-1)]


def marble_box_set(name, prop):
    """The marble music sets are lists of boxes for the C path tracer (Y up): tiles, pillars, tray and chute."""
    import numpy as np
    sys.path.insert(0, os.path.join(REPO, prop))
    import glb, scene
    meshes = []
    for b in scene.boxes():
        mn, mx = list(b['mn']), list(b['mx'])
        if b['oid'] == getattr(scene, 'OID_POST', None) and mn[0] < -CHUTE_KEEP:
            continue
        if b['oid'] == getattr(scene, 'OID_CHUTE', None):
            mn[0] = max(mn[0], -CHUTE_KEEP)               # the feeder chute is 60 units long: keep its last stretch
        P = _box(mn, mx)
        if b.get('rot'):
            c, s = math.cos(b['rot']), math.sin(b['rot'])
            piv = np.asarray(b['piv'], float)              # rotated boxes are given relative to their pivot
            P = np.stack([c * P[:, 0] - s * P[:, 1], s * P[:, 0] + c * P[:, 1], P[:, 2]], 1) + piv
        meshes.append(dict(name='box', pos=P, col=b['alb'], rough=max(0.15, float(b['rough'])), metal=0.0))
    return glb.write(out_path(prop, name), meshes, up='y', name=name)


STAIR_DESIGNS = {'spiral-staircase': 'spiral_ring', 'zigzag-staircase': 'zigzag', 'wide-staircase': 'wide',
                 'thin-staircase': 'thin'}


def marble_mesh_set(name, prop):
    """The marble-stair-designs sets are triangle meshes for the mesh path tracer (Y up), one material per tile:
    tiles in their first round's gradient, pillars, the catcher (glass see-through) and a short stretch of the feeder."""
    import importlib
    import numpy as np
    sys.path[:0] = [os.path.join(REPO, prop), os.path.join(REPO, 'ball-sims', 'marble-raytrace-kit')]
    import glb
    D = importlib.import_module('designs.' + STAIR_DESIGNS[name])
    for k in ('FEED_LEN', 'TUBE_LEN'):
        if hasattr(D, k):
            setattr(D, k, CHUTE_KEEP * 0.6)          # the feeder runs off the frame: keep its last stretch
    M = D.build_mesh()
    tris = np.array(M.tris, np.float64)
    meshes = []
    for mi, (r, g, b, gloss, rough, oid, glass) in enumerate(M.mats):
        t = tris[tris[:, 18] == mi]
        if not len(t):
            continue
        pos = t[:, 0:9].reshape(-1, 3)
        nrm = t[:, 9:18].reshape(-1, 3)
        m = dict(name='part', pos=pos, nrm=nrm, col=(r, g, b), rough=max(0.15, float(rough)), metal=0.0)
        if glass > 0.5:
            m.update(col=(0.85, 0.92, 1.0), alpha=0.25, rough=0.05)
        meshes.append(m)
    return glb.write(out_path(prop, name), meshes, up='y', name=name)


VEHICLES = {
    # name: (parts to keep or None for all, colours for kit_vehicles parts, glowing parts)
    'liner': (None, None, {'ln_win': (0.95, 0.8, 0.45)}),
    'warship': (['de_hull', 'de_red', 'de_sup', 'de_funnel', 'de_mast', 'de_guns', 'de_lights', 'de_coil'], None,
                {'de_lights': (1.0, 0.85, 0.6), 'de_coil': (1.0, 0.55, 0.15)}),
    'avenger': (None, {'body': (0.16, 0.22, 0.32), 'canopy': (0.05, 0.07, 0.09), 'prop': (0.06, 0.06, 0.06)}, {}),
}


def kit_vehicle(name, prop):
    """Ships and planes from ../../kids-songs/conspiracy-kit/kit_vehicles.py, coloured the way their episode does."""
    sys.path[:0] = [os.path.join(REPO, prop), os.path.join(REPO, 'kids-songs', 'conspiracy-kit'), LOWPOLY]
    import glb
    import meshkit as mk
    keep, cols, glow = VEHICLES[name]
    mk.PARTS.clear()
    if name == 'liner':
        import build_sets
        for k, (m, col) in build_sets.liner_parts().items():
            if k not in ('smoke', 'gash'):                   # the funnel smoke and the iceberg gash are the story's
                mk.add('ln_' + k, m, col)
    elif name == 'warship':
        import build_sets
        build_sets.ship()
    else:
        import kit_vehicles as V
        for k, m in getattr(V, name)().items():
            mk.add(k, m, cols[k])
    meshes = glb.from_parts(mk.PARTS, keep)
    for m in meshes:
        if m['name'] in glow:
            m['emit'] = glow[m['name']]
    return glb.write(out_path(prop, name), meshes, name=name)


# ------------------------------------------------------------------ Blender models
def griffin(name, prop):
    sys.path.insert(0, os.path.join(REPO, prop))
    import bake, blib, anim
    from anim import obj_matrix, key_object
    blib.reset()
    if name == 'griffin-chick':
        from chick import Chick
        ch = Chick(hair=False)
        M = obj_matrix((0, 0, 0.004), yaw=YAW)
        key_object(ch.arm, 1, M)
        feet = anim.rest_feet_world(ch.rig, M, anim.CHICK_LEGS)
        for k in feet:
            feet[k].z = 0.012
        rots = anim.chick_rots(0.0, head=(6, 0, 0), wings=(12, 12), tail=(10, 12), seed=3)
        anim.pose_creature(ch.rig, 1, M, rots, feet=feet, legs=anim.CHICK_LEGS)
        ch.key_lids(1, 0.0)
    else:
        from adult import Griffin
        g = Griffin('adult', variant='adult', tuft_hair=False)
        M = obj_matrix((0, 0, -0.02), yaw=YAW)
        key_object(g.arm, 1, M)
        feet = anim.rest_feet_world(g.rig, M, anim.ADULT_LEGS)
        for k in feet:
            feet[k].z = 0.06
        rots = anim.perch_rots(0.0, wing_spread=0.0, wing_raise=0.0, head=(-6, 0, 0), seed=2, fold=WING_FOLD)
        anim.pose_creature(g.rig, 1, M, rots, feet=feet, legs=anim.ADULT_LEGS)
        g.key_feathers(1, WING_FOLD)
        g.key_toes(1, 0.35)
        g.key_lids(1, 0.0)
    import bpy
    bpy.context.scene.frame_set(1)
    return bake.export(bake.renderable(), out_path(prop, name), max_tris=MAX_TRIS)


def dragon(name, prop):
    sys.path.insert(0, os.path.join(REPO, prop))
    import bake
    from scene import bl, build_w, w_idle, key_rig, WB, CB
    import bpy
    bl.reset()
    if name == 'western-dragon':
        D = build_w()
        w_idle(D['rig'], 0.0, fold=0.85, lift=0.0)
        WB.pose_neck(D['rig'], pitch=0.25, head_pitch=0.1, jaw=0.0)
        key_rig(D['rig'], 1)
    else:
        lam, A, B = 16.0, 2.2, 1.2                       # an S along the ground, a little up and down
        pts = [(i * lam / 4, A * math.sin(math.pi * i / 2), B * math.sin(math.pi * i / 2 + 1.2)) for i in range(17)]
        C = CB.build('C')
        CB.attach_path(C, CB.make_path('cpath', pts))
        C['root'].location.x = lam
        C['jaw'].rotation_euler = (0, 0.1, 0)
    bpy.context.scene.frame_set(1)
    return bake.export(bake.renderable(skip=('glow', 'Glow')), out_path(prop, name), max_tris=MAX_TRIS)


def robin(name, prop):
    sys.path[:0] = [os.path.join(REPO, prop), os.path.join(REPO, 'animal-docs', 'wildlore-blender-kit')]
    import bake, bird
    import bpy
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    R = bird.build_robin('robin', s=1.0)
    R['root'].rotation_euler = (0, 0, math.radians(180 + 30))    # it faces +Y; turn it toward a glTF camera
    bpy.context.view_layer.update()
    return bake.export(bake.renderable(), out_path(prop, name), max_tris=MAX_TRIS)


SCENE_SETS = {
    # name: (environment for the scene module, arguments for its build_mesh())
    'falling-sort-rack': ({}, (("A", "B"),)),
    'pipe-organ': ({}, ()),
    'bell-cannon': ({}, ()),
    'pythagoras-board': ({}, ()),
    'red-light-green-light-2': ({'EPISODE': 'mountain-king'}, ()),
    'red-light-green-light-3': ({'EPISODE': 'yellow-light'}, ()),
    'calliope': ({}, ()),
    'chords-keyboard': ({}, ()),
    'states-of-matter-tank': ({}, ()),
}


def marble_scene_mesh(name, prop):
    """Marble Pop sets built by a prop's scene.build_mesh() for the mesh path tracer (Y up, one material per part):
    the music machines, the sorting rack, the Pythagoras board, Red Light, Green Light 2 and the states-of-matter
    tank. Glass is see-through."""
    import numpy as np
    env, a = SCENE_SETS[name]
    os.environ.update(env)
    sys.path[:0] = [os.path.join(REPO, prop), os.path.join(REPO, 'ball-sims', 'marble-raytrace-kit')]
    import glb
    import scene
    M = scene.build_mesh(*a)
    tris = np.array(M.tris, np.float64)
    meshes = []
    for mi, (r, g, b, gloss, rough, oid, glass) in enumerate(M.mats):
        t = tris[tris[:, 18] == mi]
        if not len(t):
            continue
        m = dict(name='part', pos=t[:, 0:9].reshape(-1, 3), nrm=t[:, 9:18].reshape(-1, 3), col=(r, g, b),
                 rough=max(0.15, float(rough)), metal=0.0)
        if glass > 0.5:
            m.update(col=(0.85, 0.92, 1.0), alpha=0.25, rough=0.05)
        meshes.append(m)
    return glb.write(out_path(prop, name), meshes, up='y', name=name)


MODELS = {
    'hooded-man': ('kids-songs/hooded-man', hooded_man, 'bpy 5.3 (first build of out/man.npz), numpy'),
    'pigeon': ('kids-songs/lowpoly-sets', lowpoly_piece, 'numpy'),
    'saucer': ('kids-songs/lowpoly-sets', lowpoly_piece, 'numpy'),
    'jet': ('kids-songs/lowpoly-sets', lowpoly_piece, 'numpy'),
    'car': ('kids-songs/lowpoly-sets', lowpoly_piece, 'numpy'),
    'protesters': ('kids-songs/lowpoly-sets', lowpoly_piece, 'numpy'),
    'liner': ('kids-songs/titanic-switch', kit_vehicle, 'numpy'),
    'warship': ('kids-songs/philadelphia-experiment', kit_vehicle, 'numpy'),
    'avenger': ('kids-songs/bermuda-triangle', kit_vehicle, 'numpy'),
    'rainbow-stairs': ('ball-sims/marble-stairs-song', marble_box_set, 'numpy'),
    'twin-stairs': ('ball-sims/marble-twin-stairs', marble_box_set, 'numpy'),
    'triple-stairs': ('ball-sims/marble-triple-stairs', marble_box_set, 'numpy'),
    'spiral-staircase': ('ball-sims/marble-stair-designs', marble_mesh_set, 'numpy'),
    'zigzag-staircase': ('ball-sims/marble-stair-designs', marble_mesh_set, 'numpy'),
    'wide-staircase': ('ball-sims/marble-stair-designs', marble_mesh_set, 'numpy'),
    'thin-staircase': ('ball-sims/marble-stair-designs', marble_mesh_set, 'numpy'),
    'griffin-adult': ('animal-docs/griffin', griffin, 'bpy 5.3'),
    'griffin-chick': ('animal-docs/griffin', griffin, 'bpy 5.3'),
    'western-dragon': ('animal-docs/dragons', dragon, 'bpy 5.3'),
    'chinese-dragon': ('animal-docs/dragons', dragon, 'bpy 5.3'),
    'robin': ('animal-docs/robin', robin, 'Blender 4.0'),
    'falling-sort-rack': ('ball-sims/marble-falling-sort', marble_scene_mesh, 'numpy'),
    'pipe-organ': ('ball-sims/marble-pipe-organ', marble_scene_mesh, 'numpy'),
    'bell-cannon': ('ball-sims/marble-bell-cannon', marble_scene_mesh, 'numpy'),
    'pythagoras-board': ('ball-sims/marble-pythagoras', marble_scene_mesh, 'numpy'),
    'red-light-green-light-2': ('ball-sims/marble-red-light-green-light', marble_scene_mesh, 'numpy'),
    'red-light-green-light-3': ('ball-sims/marble-red-light-green-light', marble_scene_mesh, 'numpy'),
    'calliope': ('ball-sims/marble-calliope', marble_scene_mesh, 'numpy'),
    'chords-keyboard': ('ball-sims/marble-chords', marble_scene_mesh, 'numpy'),
    'states-of-matter-tank': ('ball-sims/marble-states-of-matter', marble_scene_mesh, 'numpy, numba'),
    'black-balls-treadmill': ('ball-sims/marble-black-balls', marble_box_set, 'numpy'),
}


def run_one(name):
    prop, fn, _ = MODELS[name]
    fn(name, prop)
    import glb
    path = out_path(prop, name)
    if fn not in (griffin, dragon, robin):
        glb.pack(path)                                   # bake.export already ran gltfpack on the Blender models
    print('%-16s %8d triangles %8.0f KB  %s' % (name, glb.triangles(path), os.path.getsize(path) / 1024, os.path.relpath(path, REPO)), flush=True)


def main(argv):
    if '--list' in argv:
        for k, (prop, _, needs) in MODELS.items():
            print('%-16s %-30s %s' % (k, prop, needs))
        return
    names = [a for a in argv if not a.startswith('-')]
    if len(names) == 1:
        return run_one(names[0])
    names = names or [k for k, v in MODELS.items() if v[2] != 'Blender 4.0']
    failed = []
    for n in names:
        if n not in MODELS:
            sys.exit('unknown model %r (see --list)' % n)
        r = subprocess.run([sys.executable, os.path.abspath(__file__), n])
        if r.returncode:
            failed.append(n)
    if failed:
        sys.exit('failed: ' + ', '.join(failed))


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(argv)
