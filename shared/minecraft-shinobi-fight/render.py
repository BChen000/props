"""Renders frames of build/scene.blend to build/frames/fNNNN.png, skipping finished ones (so a stopped render resumes).
python3 render.py [first-last] [step]   step -1 walks backwards, so two copies can share the work.
Env: SCALE (percent of 1280x720, default 100), SAMPLES (default: the scene's 8)."""
import bpy, sys, json, os, time
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get('BUILD', os.path.join(HERE, 'build'))
SCALE = int(os.environ.get('SCALE', '100'))
a = sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=os.path.join(BUILD, 'scene.blend'))
scn = bpy.context.scene
rng = a[0] if a else f'{scn.frame_start}-{scn.frame_end}'
frames = []
for tok in rng.split(','):
    if '-' in tok:
        s, e = tok.split('-'); frames += list(range(int(s), int(e) + 1))
    else:
        frames.append(int(tok))
step = int(a[1]) if len(a) > 1 else 1
frames = frames[::step] if step > 0 else frames[::-1]
shots = json.loads(scn['shots'])
scn.render.resolution_percentage = SCALE
if os.environ.get('SAMPLES'):
    scn.cycles.samples = int(os.environ['SAMPLES'])
scn.render.image_settings.file_format = 'PNG'
scn.render.image_settings.color_mode = 'RGB'
outdir = os.path.join(BUILD, 'frames')
os.makedirs(outdir, exist_ok=True)
t00 = time.time()
for f in frames:
    fp = os.path.join(outdir, f'f{f:04d}.png')
    if os.path.exists(fp):
        continue
    scn.frame_set(f)
    scn.camera = bpy.data.objects[[n for s, n in shots if s <= f][-1]]
    tmp = os.path.join(outdir, f'tmp{os.getpid()}_{f:04d}.png')
    scn.render.filepath = tmp
    t = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, fp)
    print(f'FRAME {f} {time.time()-t:.1f}s total {time.time()-t00:.0f}s', flush=True)
