"""Fast low-res Cycles looks at the sim: python3 quickview.py --frames 0,60,120 --out build/qv.png [--sim build/sim.npz]
[--res 270] [--spp 12] [--caps 1 shows the fingers as red capsules]"""
import os, sys, argparse, time, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from PIL import Image
import settings as C
import scene as S

ap = argparse.ArgumentParser()
ap.add_argument('--frames', default='0')
ap.add_argument('--out', default=os.path.join(C.BUILD, 'qv.png'))
ap.add_argument('--sim', default=C.SIM)
ap.add_argument('--res', type=int, default=270)
ap.add_argument('--spp', type=int, default=12)
ap.add_argument('--caps', type=int, default=0)
ap.add_argument('--cols', type=int, default=6)
ap.add_argument('--dof', type=int, default=0)
ap.add_argument('--hands', type=int, default=0)
a = ap.parse_args()

sc = S.reset()
sim = S.load_sim(a.sim)
static, but, cam = S.build(sim)
S.setup_cycles(sc, a.res, int(round(a.res * 16 / 9)), spp=a.spp)
cam.data.dof.use_dof = bool(a.dof)
caps_obs = []
hands = None
if a.hands:
    import handmesh as HM
    hands = HM.Hands()
if a.caps:
    m = bpy.data.materials.new("Cap")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs['Base Color'].default_value = (0.9, 0.1, 0.1, 1)
    for k in range(6):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1, depth=1)
        o = bpy.context.object
        o.data.materials.append(m)
        caps_obs.append(o)
frames = [int(x) for x in a.frames.split(',')]
ims = []
for f in frames:
    t = time.time()
    but.pose(f)
    if hands:
        hands.pose(f)
    if a.caps:
        from mathutils import Vector
        for k, o in enumerate(caps_obs):
            c = sim['caps'][f][k]
            p0, p1, r = Vector(c[:3]), Vector(c[3:6]), float(c[6])
            d = p1 - p0
            o.location = (p0 + p1) / 2
            o.scale = (r, r, d.length)
            o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    sc.render.filepath = f'/tmp/qv_{f}.png'
    bpy.ops.render.render(write_still=True)
    ims.append(Image.open(sc.render.filepath).convert('RGB'))
    print('frame', f, round(time.time() - t, 1), 's', flush=True)
w, h = ims[0].size
cols = min(a.cols, len(ims))
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (w * cols, h * rows), (0, 0, 0))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(a.out)
print('saved', a.out)
