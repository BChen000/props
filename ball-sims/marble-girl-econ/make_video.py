"""make_video: Marble Girl explains inflation, start to finish. Each step skips what's already built (delete its
output in build/ to redo it); every step can also be run on its own.

  python3 make_video.py                 -> out/marble_girl_inflation.mp4, build/thumb.png, out/youtube.txt
  python3 make_video.py --stills 6,15.6,24.2      # half-size stills of those moments (build/stills/) and stop
  python3 make_video.py --preview       # an mp4 of what has rendered so far (out/preview.mp4)

Steps: the rig (../marble-girl: face atlas, meshes, rigged .blend), her voice (voice_girl.py), the marbles' physics
(sim.py), the frames (animate.py in Blender 4.0 EEVEE, the long step: ~1 h 40 min on 2 cores), the soundtrack
(audio.py), the mp4 (assemble.py), the thumbnail (animate.py --thumb).
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GIRL = os.path.join(HERE, '..', 'marble-girl')
BLENDER = os.environ.get('BLENDER', 'blender')       # Blender 4.0 or 4.1 (EEVEE Legacy)
PY = sys.executable


def blender(script, *args, cwd=HERE):
    cmd = [BLENDER, '-b', '-P', script, '--', *args]
    if sys.platform.startswith('linux') and not os.environ.get('DISPLAY') and shutil.which('xvfb-run'):
        cmd = ['xvfb-run', '-a', '-s', '-screen 0 1280x1024x24'] + cmd      # EEVEE needs a display
    print('$', ' '.join(cmd), flush=True)
    subprocess.run(cmd, check=True, cwd=cwd)


def py(script, *args, cwd=HERE):
    print('$ python3', script, *args, flush=True)
    subprocess.run([PY, script, *args], check=True, cwd=cwd)


def have(*parts):
    return os.path.exists(os.path.join(*parts))


def main():
    a = sys.argv[1:]
    if not have(GIRL, 'build', 'face', 'eyes.png'):
        py('face_atlas.py', cwd=GIRL)
    if not have(GIRL, 'build', 'geo', 'manifest.json'):
        py('girl_geo.py', cwd=GIRL)
    if not have(GIRL, 'build', 'marble_girl.blend'):
        blender('build_girl.py', cwd=GIRL)
    if not have(HERE, 'build', 'voice', 'timeline.json'):
        py('voice_girl.py')
    if not have(HERE, 'build', 'sim.npz'):
        py('sim.py')
    if '--stills' in a:
        os.environ.setdefault('RES', '432x768')
        blender('animate.py', '--stills', a[a.index('--stills') + 1])
        return
    if '--preview' in a:
        py('audio.py')
        os.environ['OUT'] = os.path.join(HERE, 'out', 'preview.mp4')
        py('assemble.py', '--partial')
        return
    blender('animate.py', '--render')                 # skips frames already rendered
    py('audio.py')
    py('assemble.py')
    if not have(HERE, 'build', 'thumb.png'):
        blender('animate.py', '--thumb')
    sys.path.insert(0, HERE)
    from episode import YOUTUBE
    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
    with open(os.path.join(HERE, 'out', 'youtube.txt'), 'w') as fh:
        fh.write(YOUTUBE['title'] + '\n\n' + YOUTUBE['description'] + '\n')
    print('done: out/marble_girl_inflation.mp4, build/thumb.png, out/youtube.txt')


if __name__ == '__main__':
    main()
