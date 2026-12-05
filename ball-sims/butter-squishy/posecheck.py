"""Draw hand capsules and the butter box in three views to tune poses: python3 posecheck.py OUT.png t1,t2,..."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import settings as C
import choreo as CH

out = sys.argv[1]
ts = [float(x) for x in sys.argv[2].split(',')]
fig, axs = plt.subplots(len(ts), 3, figsize=(15, 4.2 * len(ts)))
axs = np.atleast_2d(axs)
for row, t in enumerate(ts):
    caps = CH.fingers(t)
    for col, (i, j, nm) in enumerate(((0, 2, 'front x-z'), (1, 2, 'side y-z'), (0, 1, 'top x-y'))):
        ax = axs[row, col]
        lo = np.array([-C.BL / 2, -C.BW / 2, 0]); hi = np.array([C.BL / 2, C.BW / 2, C.BH])
        ax.add_patch(plt.Rectangle((lo[i], lo[j]), hi[i] - lo[i], hi[j] - lo[j], fill=True, color=(1, 0.85, 0.4), alpha=0.6))
        for c in caps:
            a, b, r = c[:3], c[3:6], c[6]
            ax.plot([a[i], b[i]], [a[j], b[j]], '-', lw=r * 2 * 700 / 0.3 * 0.7, color=(0.8, 0.3, 0.3), alpha=0.5, solid_capstyle='round')
        ax.set_aspect('equal')
        ax.set_xlim(-0.16, 0.16) if i == 0 else ax.set_xlim(-0.2, 0.12)
        ax.set_ylim(-0.02, 0.2) if j == 2 else ax.set_ylim(-0.2, 0.1)
        ax.axhline(0, color='k', lw=0.5)
        ax.set_title(f"t={t} {nm}")
plt.tight_layout()
plt.savefig(out, dpi=60)
