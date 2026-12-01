"""Thumbnail candidates (1080x1920, no text): python3 thumb.py -> build/thumb_*.png and build/thumb_sheet.png

  a: him beside the calendar that now says 1729 (the ending)
  b: Charlemagne's statue shattering
  c: Halley's comet over the medieval town
"""
import paths  # noqa: F401  (../conspiracy-kit on sys.path)
from kit_thumb import Thumbs

th = Thumbs()
th.save({'a': th.shot('end', th.dur('end') - 0.8, dict(exposure=1.15)),
         'b': th.shot('statue', th.dur('statue') - 0.6, dict(exposure=1.05)),
         'c': th.shot('sky', th.dur('sky') - 0.3, dict(exposure=1.4))})
