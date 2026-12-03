"""The look of GJ's dragon-jar reference (Dec 1 2026) on top of ../ballhead-toon: people are 2D drawings with heavy
outlines standing in the 3D world as cut-outs (CUTOUTS=1, set before stage is imported), the world is soft-shaded with
no outlines, and the captions are white Montserrat ExtraBold in the words' own case at 70% of the height."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('CUTOUTS', '1')
sys.path.insert(0, os.path.join(HERE, '..', 'ballhead-toon'))
import stage  # noqa: E402

# --------------------------------------------------------------------------- settings
CUT_INK = 1.8                          # the reference's drawings have outlines about twice the toon look's
SET = dict(set_ink=0.0, edge_amt=0.0, ramp=(-0.45, 0.85))   # no ink hulls or edge lines on the set, soft shading

stage.CUT_INK = CUT_INK
stage.CAP_LOOK = 'sans'
stage.LOOK_ENV = dict(SET)
