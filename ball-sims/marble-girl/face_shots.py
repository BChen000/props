"""face_shots: close-ups of the marble girl's face in a row, one per expression (face.EXPRESSIONS) or painted state,
to check the face atlas and the head after a change. Blender 4.0 EEVEE (needs a display: xvfb-run).

  xvfb-run -a blender -b -P face_shots.py -- [neutral,happy,curious] [out.png] [size] [samples]
      -> build/face_shots.png (one size x size close-up per expression, side by side)
An item can also be eye/mouth state names joined by '+', e.g. wide+gasp or closed+grin.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lofi_room as LR  # noqa: E402
import poses as PZ  # noqa: E402

ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
EXPR = (ARGV[0] if len(ARGV) > 0 else 'neutral,happy,curious').split(',')
OUT = ARGV[1] if len(ARGV) > 1 else os.path.join(HERE, 'build', 'face_shots.png')
SIZE = int(ARGV[2]) if len(ARGV) > 2 else 720
SAMPLES = int(ARGV[3]) if len(ARGV) > 3 else 16
CAM = dict(lens=85, loc=(0.0, -0.95, 1.42), target=(0.0, 0.0, 1.40))     # standing rest pose, face height


def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'build', 'marble_girl.blend'))
    sc = bpy.context.scene
    rig = bpy.data.objects['MarbleGirl_rig']
    LR.lights(sc, 0.0)
    LR.render_settings(sc, samples=SAMPLES, res=(SIZE, SIZE))
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0.5, 1.4), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(LR.mat('room_wall', LR.PAL['wall'], rough=0.9))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = CAM['lens']
    cam.location = Vector(CAM['loc'])
    cam.rotation_euler = (Vector(CAM['target']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    tiles = []
    for i, e in enumerate(EXPR):
        if '+' in e:
            eye, mouth = e.split('+')
            PZ.face(rig, eye_L=eye, eye_R=eye, mouth=mouth)
        else:
            PZ.expression(rig, e)
        bpy.context.view_layer.update()
        path = OUT[:-4] + f'_{i}.png'
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path)
        tiles.append(np.array(im.pixels[:], np.float32).reshape(SIZE, SIZE, 4))
        print('face', e, flush=True)
    row = np.concatenate(tiles, axis=1)
    out = bpy.data.images.new('face_shots', row.shape[1], row.shape[0], alpha=True)
    out.pixels = row.ravel()
    out.filepath_raw = OUT
    out.file_format = 'PNG'
    out.save()
    for i in range(len(EXPR)):
        os.remove(OUT[:-4] + f'_{i}.png')
    print('wrote', OUT)


main()
