"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: the slashed tent alone on the moonlit slope
  b: the wall ripped open behind him, snow blowing in (the ending)
  c: the footprints running downhill to the dark forest
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
th.save({'a': th.shot('tent', 3.2, dict(exposure=1.25)),
         'b': th.shot('end', th.dur('end') - 0.9, dict(exposure=1.2)),
         'c': th.shot('tracks', 2.0, dict(exposure=1.2))})
