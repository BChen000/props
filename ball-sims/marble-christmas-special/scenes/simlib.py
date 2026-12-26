import os, subprocess, tempfile
import numpy as np
from paths import *
HD = np.dtype([('M', 'i4'), ('P', 'i4'), ('NM', 'i4'), ('F', 'i4'), ('sub', 'i4'), ('hx', 'i4'), ('hy', 'i4'), ('nth', 'i4'), ('g', 'f8', 3), ('fps', 'f8'), ('k', 'f8'), ('visc', 'f8'), ('wdamp', 'f8'), ('vdamp', 'f8'), ('hf', 'f8', 6), ('box', 'f8', 6), ('evmin', 'f8'), ('mbmu', 'f8'), ('mbe', 'f8')])
PR = np.dtype([('type', 'i4'), ('mat', 'i4'), ('mov', 'i4'), ('pad', 'i4'), ('p', 'f8', 16), ('mu', 'f8'), ('e', 'f8'), ('roll', 'f8'), ('pad2', 'f8')])
MB = np.dtype([('t0', 'f8'), ('x', 'f8', 3), ('v', 'f8', 3), ('r', 'f8'), ('tdie', 'f8'), ('zdie', 'f8'), ('w', 'f8', 3), ('pad', 'f8')])
TY = dict(box=0, capsule=1, ball=2, inball=3, disc=4, tube=5, cone=6)


class Sim:
    """mat: 1 wood, 2 metal, 3 glass, 4 wall, 5 soft/snow, 6 plastic; 7 is marble on marble and 9 the height field."""
    def __init__(s, F, fps=30, g=(0, 0, -9.81)):
        s.F, s.fps, s.g, s.pr, s.mb, s.mv = F, fps, g, [], [], []; s.hf = None

    def prim(s, kind, c, dims, R=None, mat=1, mu=.35, e=.35, roll=.3, mover=-1):
        R = np.eye(3) if R is None else np.asarray(R, float); p = np.zeros(16); p[:len(dims)] = dims; p[4:7] = c; p[7:16] = R.ravel(); s.pr.append((TY[kind], mat, mover, 0, p, mu, e, roll, 0))

    def capsule(s, a, b, r, **k):
        a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); z = d / max(L, 1e-9); u = np.array([0, 0, 1.]) if abs(z[2]) < .9 else np.array([1., 0, 0]); x = np.cross(u, z); x /= np.linalg.norm(x); s.prim('capsule', (a + b) / 2, (L / 2, r), np.stack([x, np.cross(z, x), z], 1), **k)

    def mover(s, pos, R=None, spin=None):
        """pos (F+1,3), R (F+1,3,3), spin (F+1,) turns the surface about z without moving the shape. Returns the mover's index."""
        n = s.F + 1; a = np.zeros((n, 13), np.float32); a[:, :3] = pos; a[:, 3:12] = np.eye(3).ravel() if R is None else np.asarray(R).reshape(n, 9); a[:, 12] = 0 if spin is None else spin; s.mv.append(a); return len(s.mv) - 1

    def add(s, x, r, t0=0, v=(0, 0, 0), tdie=1e9, zdie=-1e9, w=(0, 0, 0)):
        s.mb.append((t0, x, v, r, tdie, zdie, w, 0)); return len(s.mb) - 1

    def field(s, z, x0, y0, d, mu=.4, e=.2, roll=.5):
        s.hf = (np.asarray(z, np.float32), (x0, y0, d, mu, e, roll))

    def run(s, sub=100, k=None, visc=60, wdamp=.15, vdamp=.02, box=None, evmin=.35, mbmu=.2, mbe=.45, rot=True):
        d = tempfile.mkdtemp(prefix='sim', dir=BUILD + '/tmp'); h = np.zeros(1, HD); r = max(m[3] for m in s.mb); dt = 1 / (s.fps * sub); h['M'], h['P'], h['NM'], h['F'], h['sub'], h['nth'] = len(s.mb), len(s.pr), len(s.mv), s.F, sub, 1
        h['g'], h['fps'], h['k'], h['visc'], h['wdamp'], h['vdamp'], h['evmin'], h['mbmu'], h['mbe'] = s.g, s.fps, k or (0.17 / dt) ** 2, visc if visc < .3 / dt else .3 / dt, wdamp, vdamp, evmin, mbmu, mbe
        P = np.array(s.pr, PR); M = np.array(s.mb, MB)
        if box is None:
            c = P['p'][P['mov'] < 0][:, 4:7]; e = np.abs(P['p'][P['mov'] < 0][:, :3]).max(1)[:, None]; lo = np.minimum((c - e).min(0), M['x'].min(0)) - .5; hi = np.maximum((c + e).max(0), M['x'].max(0)) + .5; box = (*lo, *hi)
        h['box'] = box; hz = np.zeros((0, 0), np.float32)
        if s.hf: hz, h['hf'][0] = s.hf[0], s.hf[1]; h['hy'], h['hx'] = hz.shape
        with open(d + '/j', 'wb') as f:
            f.write(h.tobytes()); f.write(P.tobytes()); f.write(M.tobytes()); f.write((np.stack(s.mv, 1) if s.mv else np.zeros(0, np.float32)).astype(np.float32).tobytes()); f.write(hz.astype(np.float32).tobytes())
        import hashlib
        key = hashlib.sha256(open(d + '/j', 'rb').read() + open(HERE + '/sim.c', 'rb').read()).hexdigest()[:20]; cd = BUILD + f'/simcache/{key}'
        if not os.path.exists(cd):
            subprocess.run([HERE + '/sim', d + '/j', d + '/p', d + '/q', d + '/e'], check=True, env=dict(os.environ, OMP_NUM_THREADS=os.environ.get('SIMTH', '1'))); os.makedirs(BUILD + '/simcache', exist_ok=True); os.rename(d, cd)
        else: subprocess.run(['rm', '-r', d])
        d = cd; pos = np.fromfile(d + '/p', np.float32).reshape(s.F, -1, 3); q = np.fromfile(d + '/q', np.int16).reshape(s.F, -1, 4) / 32767.; ev = np.fromfile(d + '/e', np.float32).reshape(-1, 7)
        return (pos, q2m(q) if rot else None, ev)


def q2m(q):
    q = q / np.maximum(1e-9, np.linalg.norm(q, axis=-1, keepdims=True)); x, y, z, w = np.moveaxis(q, -1, 0)
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3)).astype(np.float32)
