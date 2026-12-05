"""The static set rendered once at full size: a sharp plate and a shallow-focus plate, blended by depth so
only things behind the butter go soft (the fairy lights turn into bokeh). Writes build/plates/base.npy (linear RGB).
Run:  python3 plates.py [spp]   (~10 min at 128 spp on 2 cores)"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, OpenEXR
import settings as C
import scene as S

spp = int(sys.argv[1]) if len(sys.argv) > 1 else 128
os.makedirs(C.PLATES, exist_ok=True)


def read_exr(path):
    with OpenEXR.File(path, separate_channels=True) as f:
        out = {}
        for prt in f.parts:
            for k, ch in prt.channels.items():
                out[k] = np.array(ch.pixels, np.float32)
    return out


def render(dof, path):
    sc = bpy.context.scene
    sc.camera.data.dof.use_dof = dof
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print('plate', 'dof' if dof else 'sharp', round(time.time() - t, 1), 's', flush=True)
    return read_exr(path)


sc = S.reset()
static, but, cam = S.build(None)
S.setup_cycles(sc, C.WIDTH, C.HEIGHT, spp=spp)
sc.cycles.adaptive_threshold = 0.01
sc.render.dither_intensity = 0.0
sc.view_layers[0].use_pass_z = True
sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
sc.render.image_settings.color_depth = '32'
a = render(False, os.path.join(C.PLATES, 'sharp.exr'))
b = render(True, os.path.join(C.PLATES, 'dof.exr'))


def rgb(d):
    ks = sorted(d.keys())
    pick = lambda c: [k for k in ks if k.endswith('Combined.' + c) or k.endswith('.' + c) and 'Combined' in k][0]
    return np.stack([d[pick(c)] for c in 'RGB'], -1)


def depth(d):
    k = [k for k in d if k.endswith('Depth.Z') or k.endswith('.Z')][0]
    return d[k]


A, B = rgb(a), rgb(b)
Z = depth(a)
m = np.clip((Z - (C.CAM_DIST + 0.07)) / 0.16, 0, 1)
m = m * m * (3 - 2 * m)
base = A * (1 - m[..., None]) + B * m[..., None]
np.save(os.path.join(C.PLATES, 'base.npy'), base.astype(np.float32))
np.save(os.path.join(C.PLATES, 'depth.npy'), Z.astype(np.float32))
print('saved base', base.shape, float(base.min()), float(base.max()))
