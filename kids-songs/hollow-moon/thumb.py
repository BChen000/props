"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: the Moon cut open, hollow and glowing inside
  b: the hatch opening on the Moon (the ending)
  c: the lander's ascent stage lifting off
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
th.save({'a': th.shot('cut', 3.0, dict(exposure=1.2)),
         'b': th.shot('end', th.dur('end') - 0.4, dict(exposure=1.2)),
         'c': th.shot('lm', 1.6, dict(exposure=1.1))})
