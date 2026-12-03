"""ref_shot: the marble girl at her desk, posed and framed like GJ's lofi stream art (eyes closed, writing), for a
side-by-side check against the art. Blender 4.0 EEVEE (needs a display: xvfb-run).

  xvfb-run -a blender -b -P ref_shot.py -- [out.png] [samples] [width]       -> build/ref_shot.png (1280x720)
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lofi_room as LR  # noqa: E402
import poses as PZ  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else os.path.join(HERE, 'build', 'ref_shot.png')
SAMPLES = int(argv[1]) if len(argv) > 1 else 24
W = int(argv[2]) if len(argv) > 2 else 1280
ROOT_Z = -0.19

bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'build', 'marble_girl.blend'))
sc = bpy.context.scene
rig = bpy.data.objects['MarbleGirl_rig']
pb = rig.pose.bones


def seat(rig, root_z=ROOT_Z):
    """Sit her on a chair behind the desk: lower the root, thighs forward, shins down."""
    pb = rig.pose.bones
    pb['root'].location = (0, 0, root_z)
    for sd in 'LR':
        pb['thigh.' + sd].rotation_mode = 'XYZ'
        pb['thigh.' + sd].rotation_euler = (math.radians(88), 0, 0)
        pb['shin.' + sd].rotation_mode = 'XYZ'
        pb['shin.' + sd].rotation_euler = (math.radians(-92), 0, 0)
    bpy.context.view_layer.update()


seat(rig)
dz = ROOT_Z
PZ.spine(rig, lean=7, twist=-10, side=0)
PZ.head(rig, nod=16, turn=14, tilt=-10)
# her right hand writes in the notebook; her left rests on the desk
PZ.arm(rig, 'R', (-0.075, -0.170, LR.DESK_Z + 0.045), (0.35, -0.85, -0.35), (0.25, 0.25, -1.0))
PZ.elbow(rig, 'R', (-0.42, 0.22, 0.95))
PZ.hand(rig, 'R', 'pinch')
PZ.arm(rig, 'L', (0.115, -0.185, LR.DESK_Z + 0.030), (-0.40, -0.85, -0.25), (0.0, 0.2, -1.0))
PZ.elbow(rig, 'L', (0.42, 0.22, 0.95))
PZ.hand(rig, 'L', 'relaxed')
PZ.expression(rig, 'neutral')
bpy.context.view_layer.update()

LR.build()
LR.lights(sc, ROOT_Z)
LR.render_settings(sc, samples=SAMPLES, res=(W, W * 9 // 16))
# pencil between the right thumb and index fingertips
pen = LR.pencil(rig, 'R')
M = rig.matrix_world
ti = M @ pb['index_03.R'].tail
tt = M @ pb['thumb_03.R'].tail
mid = (ti + tt) / 2
pen.location = mid + Vector((0, 0.01, 0.035))
pen.rotation_euler = Vector((0.25, 0.55, 1.0)).to_track_quat('Z', 'Y').to_euler()

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 50
cam.data.sensor_width = 36
eye = Vector((-0.72, -1.95, 1.42 + dz))
tgt = Vector((0.10, 0.02, 1.22 + dz))
cam.location = eye
cam.rotation_euler = (tgt - eye).to_track_quat('-Z', 'Y').to_euler()
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = (Vector((0, -0.05, 1.12 + dz)) - eye).length
cam.data.dof.aperture_fstop = 2.8
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('wrote', OUT)
