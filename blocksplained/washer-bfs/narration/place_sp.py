"""Speech spans of GJ's ElevenLabs read, one per phrase of phrases.json (narration-check phrases), for fix_el_endings.py."""
import json, os
SP = [[(p["s"], p["e"] + 0.08)] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "phrases.json")))]
NW = {}
