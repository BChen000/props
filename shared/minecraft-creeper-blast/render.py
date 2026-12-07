import os, sys, bpy
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.environ.get('RES', '960x540')
SAMPLES = int(os.environ.get('SAMPLES', '10'))
STILL = os.environ.get('STILL')
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'build', 'creeper_scene.blend'))
S = bpy.context.scene
S.render.resolution_x, S.render.resolution_y = map(int, RES.split('x'))
S.cycles.samples = SAMPLES
S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 94
if STILL:
    S.frame_set(int(STILL)); S.render.filepath = os.path.join(HERE, 'out', 'still.jpg')
    bpy.ops.render.render(write_still=True)
else:
    a, b = map(int, os.environ.get('FRAMES', '1-390').split('-'))
    S.frame_start, S.frame_end = a, b
    S.render.filepath = os.path.join(HERE, 'build', 'frames') + '/'
    S.render.use_overwrite = False
    bpy.ops.render.render(animation=True)
