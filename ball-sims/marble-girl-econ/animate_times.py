"""animate_times: the sound cues that match animate.py's beats, without Blender (for audio.py)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from layout import POUR, T_OFF, TUBE_DROP  # noqa: E402

_TL = json.load(open(os.path.join(HERE, 'build', 'voice', 'timeline.json')))
_LT = [(l['start'] + T_OFF, l['end'] + T_OFF) for l in _TL['lines']]
SNAP_T = _LT[5][1] - 0.25 + 0.22        # the snap pose lands, then the fingers click
POUR_T = POUR[0]                        # the first new marble appears
PRICE_T = TUBE_DROP[-1] + 0.15          # the last price marble lands
