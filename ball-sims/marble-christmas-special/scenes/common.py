import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import *
from xlib import *
import cr as bl, hop
import xaud as aud
from simlib import Sim, q2m
FPS = 30
WIDE = bool(os.environ.get('WIDE')); EX = 16 if WIDE else 0          # the 16:9 cut shows more ground at the sides
OUT = BUILD + '/out'
def papers(m, hit=0.0):
    for sfx, h in (('', 0.0), ('_h', hit or 1.5)):
        m.mat('p_red' + sfx, lin('#d10f22'), .06, tex=8, p=(.20,), c2=WHITE, hit=h); m.mat('p_green' + sfx, lin('#0a7d33'), .06, tex=7, p=(.13, .20), c2=WHITE, hit=h)
        m.mat('p_candy' + sfx, lin('#f6f2ea'), .06, tex=1, p=(4.2, 4.2), c2=lin('#d3121f'), hit=h); m.mat('p_plaid' + sfx, lin('#b30f1d'), .06, tex=9, p=(.26,), c2=lin('#0b5a27'), hit=h)
        m.mat('p_gold' + sfx, lin('#f2a917'), .06, tex=8, p=(.20,), c2=WHITE, hit=h); m.mat('p_white' + sfx, lin('#f4f1ea'), .06, tex=7, p=(.13, .22), c2=lin('#d3121f'), hit=h)
        m.mat('p_mint' + sfx, lin('#f4f1ea'), .06, tex=1, p=(4.2, 4.2), c2=lin('#0c8a35'), hit=h); m.mat('p_blue' + sfx, lin('#1b4fa8'), .06, tex=8, p=(.20,), c2=WHITE, hit=h)
PAPERS = [('p_red', 'goldm'), ('p_green', 'redm'), ('p_candy', 'greenm'), ('p_plaid', 'goldm'), ('p_gold', 'redm'), ('p_white', 'redm'), ('p_mint', 'goldm')]
MCOL = {'red': lin('#e0101f'), 'green': lin('#0c9a3b'), 'gold': lin('#ffb51f'), 'white': lin('#f5f3ee'), 'silver': lin('#dfe5ec'), 'blue': lin('#1f6fe0'), 'pink': lin('#ff5fa2'), 'ice': lin('#8fd3ff')}
STYLES = [('mint', 'white', 'red'), ('metal', 'gold', 'gold'), ('plastic', 'green', 'green'), ('stripe', 'white', 'green'), ('metal', 'red', 'red'), ('dots', 'red', 'white'), ('band', 'gold', 'white'), ('metal', 'silver', 'silver'), ('dots', 'green', 'white'), ('mint', 'white', 'green'), ('plastic', 'red', 'red'), ('metal', 'green', 'green')]
def hills(m, x0, x1, y0, y1, fn, seg=.25, mat='snow'):
    m.quad((x0, y0, 0), (x1 - x0, 0, 0), (0, y1 - y0, 0), mat, seg, fn=fn)
def upload(jobname, wav=None):
    pass
def bulb_lights(m, n, energy=2.0, reach=2.6, size=.05):
    return
def _old(m, n, energy=2.0, reach=2.6, size=.05):
    """Real lamps for a spread-out subset of the string bulbs."""
    b = np.array(m.bulbs).reshape(-1, 8)
    if not len(b): return
    n = min(n, len(b)); pick = [0]; d = np.full(len(b), 1e9)
    for _ in range(n - 1): d = np.minimum(d, np.linalg.norm(b[:, :3] - b[pick[-1], :3], axis=1)); pick.append(int(d.argmax()))
    for i in pick:
        c = b[i, 4:7] / max(1e-6, b[i, 4:7].max()); bl.light('POINT', b[i, :3], energy=energy * (3 if b[i, 4:7].max() > .5 else 1), col=tuple(c), size=size, shadow=False, reach=reach)

def finish(n):
    """Renders the frames and joins them with the sound."""
    import subprocess
    if os.environ.get('WIDE'): os.makedirs(OUT + '/wide', exist_ok=True); bl.render(f'{OUT}/wide/{n}.mp4'); print('DONE wide', n, flush=True); return
    os.makedirs(OUT + '/final', exist_ok=True); bl.render(f'{OUT}/{n}_silent.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/{n}_silent.mp4', '-i', f'{OUT}/audio/{n}.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', f'{OUT}/final/{n}.mp4'], check=True); print('DONE', n, flush=True)
