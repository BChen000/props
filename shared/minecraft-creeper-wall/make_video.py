"""One command for the whole video: assets -> scene -> frames (two workers, resumable) -> sound -> build/steve-vs-creeper.mp4
python3 make_video.py <client.jar> <objects.zip or folder> <asset index .json>
Env: SCALE=50 (half size), SAMPLES=4 (draft), STILLS=40,180,218,404 (only those frames, no video)."""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get('BUILD', os.path.join(HERE, 'build'))
STILLS = os.environ.get('STILLS', '')
WORKERS = int(os.environ.get('WORKERS', '2'))

if len(sys.argv) < 4:
    sys.exit(__doc__)
py = sys.executable
run = lambda *a: subprocess.run([py, os.path.join(HERE, a[0]), *a[1:]], check=True)
run('get_assets.py', *sys.argv[1:4])
run('build_scene.py')
if STILLS:
    run('render.py', STILLS)
    sys.exit(print('stills in', os.path.join(BUILD, 'frames')))
ps = [subprocess.Popen([py, os.path.join(HERE, 'render.py'), '1-405', '1' if i == 0 else '-1'], stdout=subprocess.DEVNULL) for i in range(min(WORKERS, 2))]
if any(p.wait() for p in ps):
    sys.exit('render failed; run again to resume')
run('mix_audio.py')
tmp = os.path.join(BUILD, 'tmp_out.mp4'); out = os.path.join(BUILD, 'steve-vs-creeper.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-start_number', '1', '-i', os.path.join(BUILD, 'frames', 'f%04d.png'),
                '-i', os.path.join(BUILD, 'audio.wav'), '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow',
                '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp], check=True)
os.replace(tmp, out)
print('wrote', out)
