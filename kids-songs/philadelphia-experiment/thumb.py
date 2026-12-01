"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: him stuck half-way out of the evidence board (the ending)
  b: the warship wrapped in green fog
  c: the sailor stuck waist-deep in the deck
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
th.save({'a': th.shot('end', th.dur('end') - 0.6, dict(exposure=1.2)),
         'b': th.shot('fog', 2.0, dict(exposure=1.25)),
         'c': th.shot('crew', th.dur('crew') - 0.3, dict(exposure=1.3))})
