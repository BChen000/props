"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: him dancing in front of the board, arms up (the ending)
  b: the square full of dancers at night, torches lit
  c: the woman in red dancing alone in the street
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
th.save({'a': th.shot('end', th.dur('end') - 1.6, dict(exposure=1.2)),
         'b': th.shot('square', th.dur('square') - 0.3, dict(exposure=1.3)),
         'c': th.shot('street', 7.6, dict(exposure=1.1))})
