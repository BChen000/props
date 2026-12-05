"""Renders frames of the butter squishy in two passes like ../glass-shatter: a low-res shadow-catcher pass
whose shadows multiply the static plate, then a 0.8-scale Cycles render of only the box around the butter,
the shards (and the hands, HANDS=1), pasted in wherever it differs from the plate.
Run:  python3 render.py -- --list 100,300     or  --start 0 --end 630 --stride 2 --threads 1"""
import sys, time, os, math, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy, OpenEXR
from PIL import Image, ImageFilter
import settings as C
import scene as S
import bgemit as BG

ap = argparse.ArgumentParser()
ap.add_argument('--start', type=int, default=0)
ap.add_argument('--end', type=int, default=C.N_FRAMES)
ap.add_argument('--stride', type=int, default=1)
ap.add_argument('--list', default='')
ap.add_argument('--spp', type=int, default=C.SPP)
ap.add_argument('--cspp', type=int, default=C.CATCHER_SPP)
ap.add_argument('--cdiv', type=int, default=C.CATCHER_DIV)
ap.add_argument('--mscale', type=float, default=C.MAIN_SCALE)
ap.add_argument('--threads', type=int, default=0)
ap.add_argument('--out', default=C.FRAMES_DIR)
ap.add_argument('--sim', default=C.SIM)
ap.add_argument('--skip', type=int, default=1)
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])

W, H = C.WIDTH, C.HEIGHT
CW, CH = W // a.cdiv, H // a.cdiv
MW, MH = int(round(W * a.mscale)), int(round(H * a.mscale))
SNAP = 4 if abs(a.mscale - 0.8) < 1e-6 else 1
os.makedirs(a.out, exist_ok=True)


def rs(x, w, h, mode=Image.BILINEAR):
    if x.shape[0] == h and x.shape[1] == w:
        return x
    return np.stack([np.asarray(Image.fromarray(x[..., c].astype(np.float32)).resize((w, h), mode), np.float32) for c in range(x.shape[2])], -1)


sc = S.reset()
sc.render.dither_intensity = 0.0
sc.render.filter_size = 1.0
sim = S.load_sim(a.sim)
static, but, cam = S.build(sim)
hands = None
if C.HANDS:
    import handmesh as HM
    hands = HM.Hands()
catchers = [o for o in static if o.name in ('Board', 'Table')]
# plain proxies for the wood: the plate already has the grain; bounce light and shadows don't need it
for o, col, rough, spec in ((catchers[0], (0.55, 0.40, 0.24), 0.45, 0.35), (catchers[1], (0.13, 0.07, 0.04), 0.6, 0.08)):
    pm = bpy.data.materials.new(o.name + "Proxy")
    pm.use_nodes = True
    pb = pm.node_tree.nodes["Principled BSDF"]
    pb.inputs['Base Color'].default_value = (*S.srgb2lin(col), 1)
    pb.inputs['Roughness'].default_value = rough
    pb.inputs['Specular IOR Level'].default_value = spec
    o.data.materials.clear()
    o.data.materials.append(pm)
for o in static:
    o['bgmix'] = 1.0
img = BG.bg_image("BG", MW, MH, world=False)
done = set()
for o in static:
    for m in o.data.materials:
        if m.name not in done:
            BG.wrap_with_bg(m.node_tree)
            done.add(m.name)
BG.no_emission_sampling()
S.setup_cycles(sc, W, H, spp=a.spp)
sc.render.use_persistent_data = True
if a.threads:
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = a.threads
sc.render.film_transparent = False
sc.view_layers[0].cycles.use_pass_shadow_catcher = True
base = np.load(os.path.join(C.PLATES, 'base.npy'))
dyn = [but.ob, but.sob] + (hands.objects if hands else [])

# camera projection (static camera)
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
sc.render.resolution_x, sc.render.resolution_y = W, H
bpy.context.view_layer.update()
Mw = np.array(cam.matrix_world.inverted())
cd = cam.data
fl = cd.lens / cd.sensor_height


def project(P):
    q = P @ Mw[:3, :3].T + Mw[:3, 3]
    z = -q[:, 2]
    x = q[:, 0] / z * fl * (H / W) / (1.0) + 0.5
    y = q[:, 1] / z * fl + 0.5
    return x * 1.0, y


def check_projection():
    pts = [Vector((0.08, 0.0, 0.04)), Vector((-0.07, -0.02, 0.0))]
    for p in pts:
        v = world_to_camera_view(sc, cam, p)
        x, y = project(np.array([[p.x, p.y, p.z]]))
        assert abs(v.x - x[0]) < 1e-3 and abs(v.y - y[0]) < 1e-3, (v, x, y)


check_projection()


def read_catcher(path):
    with OpenEXR.File(path, separate_channels=True) as fexr:
        for prt in fexr.parts:
            if prt.name().endswith('.Shadow Catcher'):
                ch = prt.channels
                pre = prt.name()
                return np.stack([np.array(ch[f'{pre}.{c}'].pixels, dtype=np.float32) for c in 'RGB'], -1)
    raise RuntimeError('no catcher pass')


def set_mode(catcher):
    for o in catchers:
        o.is_shadow_catcher = catcher
    for o in static:
        o['bgmix'] = 0.0 if catcher else 1.0
    for ob in dyn:
        ob.visible_camera = not catcher
    if catcher:
        sc.render.use_border = False
        sc.render.resolution_x, sc.render.resolution_y = CW, CH
        sc.cycles.samples = a.cspp
        sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
        sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
        sc.render.image_settings.color_depth = '16'
    else:
        sc.render.resolution_x, sc.render.resolution_y = MW, MH
        sc.cycles.samples = a.spp
        sc.render.image_settings.media_type = 'IMAGE'
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_mode = 'RGBA'
        sc.render.image_settings.color_depth = '8'


def region(V, Psh, hand_pts):
    pts = [V[::7]]
    vis = Psh[:, 2] > -1
    if vis.any():
        pts.append(Psh[vis][::5])
    if hand_pts is not None and len(hand_pts):
        pts.append(hand_pts[::5])
    P = np.concatenate(pts)
    x, y = project(P)
    m = 0.03
    return max(0, x.min() - m), min(1, x.max() + m), max(0, y.min() - m * 0.6), min(1, y.max() + m * 0.6)


def to_display(lin):
    """Linear plate pixels through the scene's view transform (AgX), via the LUT baked by lut.py."""
    return LUT.apply(lin)


class Lut:
    """Blender's AgX view as a 33^3 LUT over log2-encoded linear RGB (see lut.py)."""

    def __init__(self, n=33):
        self.n = n
        path = os.path.join(C.PLATES, f'agx_lut{n}.npy')
        if not os.path.exists(path):
            raise RuntimeError('LUT missing: run lut.py first')
        self.lut = np.load(path)

    def apply(self, lin):
        n = self.n
        u = np.clip((np.log2(np.maximum(lin, 0) + 2 ** -10) + 10) / 14.0, 0, 1) * (n - 1)
        i0 = np.floor(u).astype(np.int32)
        i0 = np.minimum(i0, n - 2)
        f = u - i0
        out = 0
        for dx in (0, 1):
            wx = f[..., 0] if dx else 1 - f[..., 0]
            for dy in (0, 1):
                wy = f[..., 1] if dy else 1 - f[..., 1]
                for dz in (0, 1):
                    wz = f[..., 2] if dz else 1 - f[..., 2]
                    out = out + (wx * wy * wz)[..., None] * self.lut[i0[..., 0] + dx, i0[..., 1] + dy, i0[..., 2] + dz]
        return np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8)


LUT = Lut()

frames = list(range(a.start, a.end, a.stride)) if not a.list else [int(x) for x in a.list.split(',')]
for g in frames:
    outp = os.path.join(a.out, f'f_{g:04d}.png')
    if a.skip and os.path.exists(outp) and not a.list:
        continue
    t0 = time.time()
    V, Psh = but.pose(g)
    hp = hands.pose(g) if hands else None
    set_mode(True)
    cpath = f'/tmp/bcatch_{os.getpid()}.exr'
    sc.render.filepath = cpath
    bpy.ops.render.render(write_still=True)
    t1 = time.time()
    M = np.clip(read_catcher(cpath), 0, 1.5)
    bg = base * rs(M, W, H, Image.BICUBIC)
    bg_low = rs(bg, MW, MH, Image.BOX)
    BG.set_bg_pixels(img, bg_low)
    set_mode(False)
    x0, x1, y0, y1 = region(V, Psh, hp)
    sc.render.use_border = True
    sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_max_x = x0, x1
    sc.render.border_min_y, sc.render.border_max_y = y0, y1
    rpath = f'/tmp/bmain_{os.getpid()}.png'
    sc.render.filepath = rpath
    bpy.ops.render.render(write_still=True)
    t2 = time.time()
    out = to_display(bg)
    rim = np.asarray(Image.open(rpath).convert('RGBA'))
    lx0 = int(math.floor(x0 * MW / SNAP)) * SNAP
    lx1 = min(MW, int(math.ceil(x1 * MW / SNAP)) * SNAP)
    ly0 = int(math.floor((1 - y1) * MH / SNAP)) * SNAP
    ly1 = min(MH, int(math.ceil((1 - y0) * MH / SNAP)) * SNAP)
    Rr = rim[ly0:ly1, lx0:lx1, :3]
    A = np.asarray(Image.fromarray(((rim[ly0:ly1, lx0:lx1, 3] == 255) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7)), np.float32) / 255.0
    B = to_display(bg_low[ly0:ly1, lx0:lx1])
    D = np.abs(Rr.astype(np.int16) - B.astype(np.int16)).max(-1).astype(np.float32)
    mk = np.clip((D - 2.0) / 5.0, 0, 1) * A
    mi = Image.fromarray((mk * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    fx0, fx1 = int(round(lx0 / a.mscale)), int(round(lx1 / a.mscale))
    fy0, fy1 = int(round(ly0 / a.mscale)), int(round(ly1 / a.mscale))
    fw, fh = fx1 - fx0, fy1 - fy0
    Rup = np.asarray(Image.fromarray(Rr).resize((fw, fh), Image.LANCZOS), np.float32)
    mup = (np.asarray(mi.resize((fw, fh), Image.BILINEAR), np.float32) / 255.0)[..., None]
    base_reg = out[fy0:fy1, fx0:fx1].astype(np.float32)
    out[fy0:fy1, fx0:fx1] = np.clip(Rup * mup + base_reg * (1 - mup) + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(out).save(outp)
    print(f"frame {g}: catcher {t1 - t0:.1f}s main {t2 - t1:.1f}s total {time.time() - t0:.1f}s region {x1 - x0:.2f}x{y1 - y0:.2f}", flush=True)
