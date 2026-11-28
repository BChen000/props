"""Draws preview.png: every room in assets/ with its name, in build_set.py's order (no Blender needed).

  python preview.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'shorts-studio'))
import studio  # noqa: E402

# --------------------------------------------------------------------------- settings
WIDTH, COLS = 720, 5


def rooms():
    """Room names in the order of the SCN table in build_set.py, read without importing bpy."""
    src = open(os.path.join(HERE, 'build_set.py')).read()
    table = src[src.index('SCN = {'):]
    return [k for k in re.findall(r'^\s*"(\w+)":', table, re.M) if os.path.exists(os.path.join(HERE, 'assets', k + '.png'))]


if __name__ == '__main__':
    names = rooms()
    sheet = studio.contact_sheet([(n, os.path.join(HERE, 'assets', n + '.png')) for n in names], COLS, WIDTH // COLS, label_h=24)
    p = os.path.join(HERE, 'preview.png')
    sheet.save(p, optimize=True)
    print('wrote', p, sheet.size, len(names), 'rooms')
