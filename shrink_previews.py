"""Shrinks every prop's preview.png in place with pngquant (256 colours), keeping a file only if it still looks the
same. The previews are about a third of everything a fresh clone downloads, so this keeps sessions quick to start.

  python shrink_previews.py                 every <channel>/<prop>/preview.png
  python shrink_previews.py --check         only report what would change
  python shrink_previews.py path/to/a.png   just these files (any PNG)

A preview is skipped when:
  - it is already a palette PNG (shrunk before);
  - the shrunk copy differs too much from the original (PSNR below MIN_PSNR: soft glows and gradients start to
    show dither speckle below about 36 dB);
  - it would save less than MIN_SAVING;
  - its prop's README says a script redraws the preview byte for byte or pixel for pixel, so that check still holds.

Needs pngquant (apt-get install -y pngquant / brew install pngquant), numpy and Pillow.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ settings
MIN_PSNR = float(os.environ.get('MIN_PSNR', '36'))       # dB between the original and the shrunk copy
MIN_SAVING = float(os.environ.get('MIN_SAVING', '0.15'))  # fraction of the file size
PNGQUANT = os.environ.get('PNGQUANT') or shutil.which('pngquant')
EXACT = re.compile(r'byte[- ]for[- ]byte|byte-identical|pixel[- ]for[- ]pixel|identical', re.I)


def psnr(a, b):
    x = np.asarray(a.convert('RGBA'), np.float64)
    y = np.asarray(b.convert('RGBA'), np.float64)
    mse = ((x - y) ** 2).mean()
    return 99.0 if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


def exact_redraw(png):
    """True if the prop's README promises that a script redraws this preview exactly."""
    readme = os.path.join(os.path.dirname(png), 'README.md')
    if not os.path.exists(readme):
        return False
    for line in open(readme, encoding='utf-8', errors='ignore'):
        if 'preview' in line.lower() and EXACT.search(line):
            return True
    return False


def shrink(path, check=False):
    """Returns (status, old bytes, new bytes, psnr)."""
    old = os.path.getsize(path)
    src = Image.open(path)
    src.load()
    if src.mode == 'P':
        return 'already shrunk', old, old, None
    if exact_redraw(path):
        return 'kept: README promises an exact redraw', old, old, None
    tmp = tempfile.NamedTemporaryFile(suffix='.png', delete=False).name
    try:
        r = subprocess.run([PNGQUANT, '--quality=0-100', '--speed', '1', '--strip', '--force', '--output', tmp, path],
                           capture_output=True)
        if r.returncode != 0:
            return 'kept: pngquant failed (%d)' % r.returncode, old, old, None
        new = os.path.getsize(tmp)
        q = psnr(src, Image.open(tmp))
        if q < MIN_PSNR:
            return 'kept: %.1f dB is below %.0f' % (q, MIN_PSNR), old, old, q
        if new > old * (1 - MIN_SAVING):
            return 'kept: saves too little', old, old, q
        if not check:
            shutil.copyfile(tmp, path)
        return 'shrunk', old, new, q
    finally:
        os.remove(tmp)


def main(argv):
    if not PNGQUANT:
        sys.exit('pngquant not found: apt-get install -y pngquant (or brew install pngquant), or set PNGQUANT')
    check = '--check' in argv
    paths = [a for a in argv if not a.startswith('--')]
    if not paths:
        paths = sorted(p for p in glob.glob(os.path.join(HERE, '*', '*', 'preview.png'))
                       if os.path.relpath(p, HERE).split(os.sep)[0] not in ('docs',))
    before = after = 0
    for p in paths:
        status, old, new, q = shrink(p, check)
        before += old
        after += new
        rel = os.path.relpath(p, HERE)
        print('%-44s %6.0f -> %6.0f KB  %-6s %s' % (rel[-44:], old / 1024, new / 1024, '' if q is None else '%.1f dB' % q, status))
    print('%d files: %.1f MB -> %.1f MB%s' % (len(paths), before / 1048576, after / 1048576, ' (check only)' if check else ''))


if __name__ == '__main__':
    main(sys.argv[1:])
