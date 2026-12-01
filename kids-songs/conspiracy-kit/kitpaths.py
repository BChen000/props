"""Puts the props the kit uses on sys.path: ../hooded-man, ../lowpoly-sets, ../../shared/lowpoly-gl and the Story Time
with Kenji kit, music and narrator."""
import os
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
for p in ('.', '../hooded-man', '../lowpoly-sets', '../../shared/lowpoly-gl', '../storytime-kit', '../storytime-music',
          '../storytime-narrator'):
    q = os.path.normpath(os.path.join(KIT, p))
    if q not in sys.path:
        sys.path.insert(0, q)
FONTS = os.environ.get('CK_FONTS', os.path.join(KIT, 'fonts'))
