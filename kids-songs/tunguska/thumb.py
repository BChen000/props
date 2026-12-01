"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: the fireball over the Siberian forest
  b: the forest falling as the blast arrives
  c: the airburst ring over the taiga
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
x_sky, x_bl, x_tr = th.ctx('sky'), th.ctx('blast'), th.ctx('truth')
th.save({'a': th.shot('sky', x_sky.T[2] + 0.4, dict(exposure=1.1)),
         'b': th.shot('blast', x_bl.T[0] + 0.5, dict(exposure=1.2)),
         'c': th.shot('truth', x_tr.T[1] + 0.9, dict(exposure=1.05))})
