"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: the Hat Man leaning over your bed, lit from below (the ending)
  b: the Hat Man standing in the corner of the dark bedroom (the POV)
  c: over his shoulder: the sleeper in bed under the moonlit window
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
x_end = th.ctx('end')
th.save({'a': th.shot('end', x_end.E[3] + 0.3, dict(exposure=1.45)),
         'b': th.shot('pov', th.dur('pov') - 0.2, dict(exposure=1.45)),
         'c': th.shot('bed', 1.2, dict(exposure=1.4))})
