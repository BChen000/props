"""Renders every frame with two single-thread workers (even and odd frames), one per CPU core.
Blender restarts every CHUNK frames so its memory doesn't grow; finished frames are skipped, so a stopped
render resumes. HANDS=1 renders the hands version into build/frames_hands.
Run:  HANDS=0 python3 run_render.py     (~85 min for 630 frames on 2 cores; the hands version ~40% longer)"""
import os, sys, subprocess, threading
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as C

N = int(os.environ.get('N_FRAMES', C.N_FRAMES))
os.makedirs(C.FRAMES_DIR, exist_ok=True)


def worker(off):
    log = open(os.path.join(C.BUILD, f'render_log_{"hands" if C.HANDS else "nohands"}{off}.txt'), 'a')
    for c in range(0, N, C.CHUNK):
        e = min(N, c + C.CHUNK)
        if all(os.path.exists(os.path.join(C.FRAMES_DIR, f'f_{g:04d}.png')) for g in range(c + off, e, 2)):
            continue
        cmd = [sys.executable, os.path.join(HERE, 'render.py'), '--', '--start', str(c + off), '--end', str(e),
               '--stride', '2', '--threads', '1']
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT)


ts = [threading.Thread(target=worker, args=(o,)) for o in (0, 1)]
for t in ts:
    t.start()
for t in ts:
    t.join()
missing = [g for g in range(N) if not os.path.exists(os.path.join(C.FRAMES_DIR, f'f_{g:04d}.png'))]
print('missing frames:', missing if missing else 'none')
