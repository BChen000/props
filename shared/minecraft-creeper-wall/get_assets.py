"""Copies the textures and sounds this scene needs out of GJ's Minecraft files into build/ (never committed).
python3 get_assets.py <client.jar> <objects.zip or objects folder> <asset index .json>
Textures come from the jar; sounds are looked up by name in the asset index and read by hash from objects."""
import os, sys, re, json, zipfile, io
from PIL import Image, ImageChops

# ------------------------------------------------------------------ settings (shipped values)
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get('BUILD', os.path.join(HERE, 'build'))
GRASS = (124, 189, 75)      # tint for the grayscale grass textures
LEAF = (88, 160, 48)        # tint for oak leaves
SOUNDS = r'sounds/(random/(explode|fuse|pop|levelup)|step/grass|dig/stone|dig/grass|damage/hit)'

if len(sys.argv) < 4:
    sys.exit(__doc__)
JAR, OBJECTS, INDEX = sys.argv[1:4]
TEXOUT = os.path.join(BUILD, 'tex'); SND = os.path.join(BUILD, 'snd')
os.makedirs(TEXOUT, exist_ok=True); os.makedirs(SND, exist_ok=True)
jar = zipfile.ZipFile(JAR)
SRC = 'assets/minecraft/textures/'

idx = json.load(open(INDEX))['objects']
want = {k: v['hash'] for k, v in idx.items() if re.search(SOUNDS, k)}
nsnd = 0
if os.path.isdir(OBJECTS):
    for k, h in want.items():
        d = os.path.join(OBJECTS, h[:2])
        hit = [f for f in (os.listdir(d) if os.path.isdir(d) else []) if f.split('.')[0] == h]
        if hit:
            open(os.path.join(SND, k.split('sounds/')[1].replace('/', '_')), 'wb').write(open(os.path.join(d, hit[0]), 'rb').read()); nsnd += 1
else:
    z = zipfile.ZipFile(OBJECTS)
    names = {n.split('/')[-1].split('.')[0]: n for n in z.namelist() if '__MACOSX' not in n and not n.endswith('/')}
    for k, h in want.items():
        if h in names:
            open(os.path.join(SND, k.split('sounds/')[1].replace('/', '_')), 'wb').write(z.read(names[h])); nsnd += 1
if nsnd < len(want):
    print(f'warning: {len(want) - nsnd} of {len(want)} sounds missing from {OBJECTS}')

def L(p):
    return Image.open(io.BytesIO(jar.read(SRC + p))).convert('RGBA')
def tint(im, col):
    r, g, b, a = im.split()
    t = Image.new('RGB', im.size, col)
    rgb = ImageChops.multiply(Image.merge('RGB', (r, g, b)), t)
    return Image.merge('RGBA', (*rgb.split(), a))

GRASS = (124, 189, 75)
LEAF = (88, 160, 48)
L('entity/player/wide/steve.png').save(f'{TEXOUT}/steve.png')
L('entity/creeper/creeper.png').save(f'{TEXOUT}/creeper.png')
for n in ['dirt', 'cobblestone', 'stone', 'oak_log', 'oak_log_top', 'poppy', 'dandelion']:
    L(f'block/{n}.png').save(f'{TEXOUT}/{n}.png')
tint(L('block/grass_block_top.png'), GRASS).save(f'{TEXOUT}/grass_top.png')
side = L('block/grass_block_side.png')
ov = tint(L('block/grass_block_side_overlay.png'), GRASS)
side.alpha_composite(ov)
side.save(f'{TEXOUT}/grass_side.png')
tint(L('block/short_grass.png'), GRASS).save(f'{TEXOUT}/short_grass.png')
lv = L('block/oak_leaves.png')
lv = lv.crop((0, 0, 16, 16))
tint(lv, LEAF).save(f'{TEXOUT}/leaves.png')

def atlas(pattern, n, name):
    fr = [L(pattern % i) for i in range(n)]
    w, h = fr[0].size
    at = Image.new('RGBA', (w * n, h), (0, 0, 0, 0))
    for i, f in enumerate(fr):
        at.paste(f, (i * w, 0))
    at.save(f'{TEXOUT}/{name}.png')
atlas('particle/explosion_%d.png', 16, 'explosion')
atlas('particle/big_smoke_%d.png', 12, 'smoke')
L('particle/flash.png').save(f'{TEXOUT}/flash.png')
sun = L('environment/celestial/sun.png')
r, g, b, a = sun.split()
lum = sun.convert('L')
Image.merge('RGBA', (r, g, b, lum)).save(f'{TEXOUT}/sun.png')
cl = L('environment/clouds.png')
cl.save(f'{TEXOUT}/clouds.png')

st = L('entity/player/wide/steve.png')
base = st.crop((8, 8, 16, 16))
W = (255, 255, 255, 255); I = (82, 61, 137, 255); S = (170, 114, 89, 255); D = (106, 64, 48, 255)
K = (30, 10, 8, 255); T = (140, 50, 50, 255); C = (66, 29, 10, 255); TE = (245, 245, 240, 255)
def var(name, px):
    im = base.copy()
    for (x, y), c in px.items():
        im.putpixel((x, y), c)
    im.save(f'{TEXOUT}/face_{name}.png')
wide = {(1, 3): W, (2, 3): W, (1, 4): W, (2, 4): I, (5, 3): W, (6, 3): W, (5, 4): I, (6, 4): W}
var('normal', {})
var('alert', {**wide, (2, 6): S, (5, 6): S, (3, 6): K, (4, 6): K})
var('panic', {**wide, (2, 4): W, (5, 4): W, (2, 3): I, (5, 3): I,
              (3, 6): K, (4, 6): K, (3, 7): T, (4, 7): T, (2, 6): K, (5, 6): K})
var('blink', {(1, 4): D, (2, 4): D, (5, 4): D, (6, 4): D})
var('lookA', {**wide, (1, 4): I, (2, 4): W, (5, 4): I, (6, 4): W})
var('lookB', {**wide, (1, 4): W, (2, 4): I, (5, 4): W, (6, 4): I})
var('happy', {(2, 5): C, (5, 5): C, (2, 6): TE, (3, 6): TE, (4, 6): TE, (5, 6): TE})
var('wink', {(5, 4): D, (6, 4): D, (2, 5): C, (5, 5): C, (2, 6): TE, (3, 6): TE, (4, 6): TE, (5, 6): TE})


im = Image.open(f'{TEXOUT}/flash.png').convert('RGBA'); w, h = im.size; px = im.load()
for y in range(h):
    for x in range(w):
        r = (((x + .5) / w - .5) ** 2 + ((y + .5) / h - .5) ** 2) ** .5 * 2
        a = max(0, min(1, (1 - r) * 1.6))
        p = px[x, y]; px[x, y] = (255, 255, 255, int(max(p[3], 120) * a * a))
im.save(f'{TEXOUT}/flash.png')
print('textures ->', TEXOUT, '| sounds ->', SND, f'({nsnd} files)')
