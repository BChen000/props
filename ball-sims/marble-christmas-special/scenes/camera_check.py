"""python3 camera_check.py 1 4 6: how fast each stretch's camera turns (keep it under about 5 degrees a frame)."""
import sys, numpy as np, ski, cr
cr.save = lambda *a: None
for k in map(int, sys.argv[1:]):
    s = getattr(ski, f'z{k}')(); p, l, fv = cr.st['cam']; p = np.broadcast_to(p, (s.F, 3)); l = np.broadcast_to(l, (s.F, 3)); f = l - p; f = f / np.linalg.norm(f, axis=1)[:, None]; v = np.diff(p, axis=0); sp = np.linalg.norm(v, axis=1); cuts = np.nonzero(sp > .45)[0]; ang = np.degrees(np.arccos(np.clip((f[1:] * f[:-1]).sum(1), -1, 1))); ang[cuts] = 0; top = np.argsort(-ang)[:3]; g = ski.height(p[:, 0], p[:, 1]); print(k, 'cuts', cuts.tolist(), 'max turn/frame', ang.max().round(2), 'at', top.tolist(), 'lowest above snow', (p[:, 2] - g).min().round(2), flush=True)
