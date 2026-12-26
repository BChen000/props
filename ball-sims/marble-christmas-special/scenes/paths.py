"""Where everything lives. BUILD holds previews, bakes, chunks, sound and the finished videos (override with XMAS_BUILD)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); PROP = os.path.dirname(HERE); REPO = os.path.dirname(PROP); ENG = PROP + '/engine'; BUILD = os.environ.get('XMAS_BUILD', PROP + '/build')
for d in ('tmp', 'jobs', 'simcache', 'out/audio', 'out/final'): os.makedirs(f'{BUILD}/{d}', exist_ok=True)
