"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: his hat floating on the flooded room (the ending)
  b: the liner going down at night, lights still on
  c: '401' on the propeller at the bottom of the ocean
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
th.save({'a': th.shot('end', th.dur('end') - 1.2, dict(exposure=1.15)),
         'b': th.shot('ice', th.dur('ice') * 0.5, dict(exposure=1.4)),
         'c': th.shot('prop', th.dur('prop') - 0.3, dict(exposure=1.2))})
