"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: his faceless head as the dose kicks in (the ending)
  b: the dropper over the cocktail glass, the drop falling
  c: the LSD-25 bottle on the lab bench
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
th.save({'a': th.shot('end', th.dur('end') - 1.0, dict(exposure=1.1)),
         'b': th.shot('lsd', 0.85, dict(exposure=1.2)),
         'c': th.shot('start', th.dur('start') - 0.2, dict(exposure=1.15))})
