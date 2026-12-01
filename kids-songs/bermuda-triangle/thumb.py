"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: the room floating alone on the stormy sea (the ending)
  b: the compass needle spinning
  c: the bombers flying into the storm
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
th.save({'a': th.shot('end', th.dur('end') - 0.8, dict(exposure=1.3)),
         'b': th.shot('compass', th.dur('compass') - 0.3, dict(exposure=1.2)),
         'c': th.shot('storm', 0.8, dict(exposure=1.1))})
