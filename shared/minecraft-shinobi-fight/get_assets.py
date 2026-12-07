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
SOUNDS = r'sounds/(random/(explode|pop|fizz|anvil_land|splash)|step/(grass|stone)|dig/stone|dig/grass|damage/hit|entity/player/attack/|item/shield/block|ambient/weather/thunder|item/trident/(thunder|riptide|throw|hit)|mob/blaze/(shoot|breathe)|item/firecharge|liquid/(splash|heavy_splash|swim)|mob/evocation_illager/cast|item/mace/smash|mob/breeze/(whirl|jump|land|shoot)|entity/generic/explode|mob/ghast/fireball|block/fire/|mob/frog/|mob/wolf/growl|mob/enderdragon/growl)'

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

# ------------------------------------------------------------------ the two fighters' skins, drawn on Steve's own 64x64 skin
def fill(im, box, c):
    for x in range(box[0], box[2]):
        for y in range(box[1], box[3]):
            im.putpixel((x, y), c)
import random as _r
_r.seed(4)
def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)
def noisy(im, box, c, amt=0.08):
    for x in range(box[0], box[2]):
        for y in range(box[1], box[3]):
            im.putpixel((x, y), shade(c, 1 + _r.uniform(-amt, amt)))
# part rects (wide layout): every side strip of a part, rows from its side top
PARTS = {'body': (16, 16, 8, 12, 4), 'armR': (40, 16, 4, 12, 4), 'armL': (32, 48, 4, 12, 4),
         'legR': (0, 16, 4, 12, 4), 'legL': (16, 48, 4, 12, 4), 'head': (0, 0, 8, 8, 8)}
def band(im, part, r0, r1, c, amt=0.08):
    u, v, w, h, d = PARTS[part]
    noisy(im, (u, v + d + r0, u + 2 * d + 2 * w, v + d + r1), c, amt)
def cap(im, part, c, which='top'):
    u, v, w, h, d = PARTS[part]
    x0 = u + d + (0 if which == 'top' else w)
    noisy(im, (x0, v, x0 + w, v + d), c)
def front(part):
    u, v, w, h, d = PARTS[part]; return u + d, v + d
def back(part):
    u, v, w, h, d = PARTS[part]; return u + 2 * d + w, v + d

GREEN = (88, 112, 78); DGREEN = (58, 76, 52); NAVY = (24, 28, 56); WHITE = (226, 226, 222); GREY = (120, 124, 130)
STEEL = (176, 182, 190); SHOE = (70, 70, 74)
sh = st.copy()
band(sh, 'head', 1, 3, (40, 40, 46))                      # headband cloth
fx, fy = front('head'); fill(sh, (fx + 1, fy + 1, fx + 7, fy + 3), STEEL + (255,))
for x in (fx + 1, fx + 6): sh.putpixel((x, fy + 1), (140, 146, 152, 255))
sh.putpixel((fx + 3, fy + 2), (90, 94, 100, 255)); sh.putpixel((fx + 4, fy + 1), (90, 94, 100, 255))
band(sh, 'body', 0, 12, GREEN)
cap(sh, 'body', GREEN); cap(sh, 'body', NAVY, 'bottom')
fx, fy = front('body')
noisy(sh, (fx, fy, fx + 8, fy + 2), DGREEN)                # high collar
for (x0, y0) in ((fx + 1, fy + 4), (fx + 5, fy + 4), (fx + 1, fy + 7), (fx + 5, fy + 7)):
    noisy(sh, (x0, y0, x0 + 2, y0 + 2), DGREEN)            # scroll pockets
fill(sh, (fx + 3, fy + 2, fx + 5, fy + 11), shade(DGREEN, 0.8))
noisy(sh, (fx, fy + 10, fx + 8, fy + 12), NAVY)            # belt line
bx, by = back('body'); noisy(sh, (bx + 2, by + 3, bx + 6, by + 7), (150, 40, 40), 0.05)   # spiral patch
for part in ('armR', 'armL'):
    band(sh, part, 0, 9, NAVY); band(sh, part, 0, 2, GREEN)
    band(sh, part, 9, 12, (182, 132, 104), 0.05)           # hands
    cap(sh, part, GREEN); cap(sh, part, (170, 120, 95), 'bottom')
for part in ('legR', 'legL'):
    band(sh, part, 0, 12, NAVY)
    band(sh, part, 6, 7, WHITE); band(sh, part, 8, 9, WHITE); band(sh, part, 7, 8, GREY)
    band(sh, part, 10, 12, SHOE); cap(sh, part, SHOE, 'bottom')
sh.save(f'{TEXOUT}/shinobi.png')

BLACK = (22, 20, 24); RED = (196, 30, 36); LINING = (150, 20, 26)
ak = st.copy()
fx, fy = front('head')
band(ak, 'head', 5, 8, BLACK)                              # high collar over the mouth
fill(ak, (fx + 3, fy + 5, fx + 5, fy + 8), RED + (255,))
for part in ('body', 'armR', 'armL'):
    band(ak, part, 0, 12, BLACK, 0.12); cap(ak, part, BLACK)
for part in ('armR', 'armL'):
    band(ak, part, 10, 12, (182, 132, 104), 0.05); cap(ak, part, (170, 120, 95), 'bottom')
fx, fy = front('body')
fill(ak, (fx + 3, fy, fx + 5, fy + 12), LINING + (255,))   # red seam down the cloak
for part in ('legR', 'legL'):
    band(ak, part, 0, 7, BLACK, 0.12); band(ak, part, 7, 10, NAVY); band(ak, part, 10, 12, SHOE); cap(ak, part, SHOE, 'bottom')
def cloud(im, x, y):
    pts = [(1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (1, 2), (2, 2), (3, 2)]
    S = set((x + a, y + b) for a, b in pts)
    for (a, b) in S:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (a + dx, b + dy)
            if q not in S and 0 <= q[0] < 64 and 0 <= q[1] < 64:
                im.putpixel(q, (236, 236, 236, 255))
    for (a, b) in S:
        im.putpixel((a, b), RED + (255,))
bx, by = back('body')
for (x, y) in ((fx - 1, fy + 5), (fx + 4, fy + 8), (bx + 1, by + 2), (bx + 2, by + 7)):
    cloud(ak, x, y)
for part in ('armR', 'armL'):
    u, v, w, h, d = PARTS[part]; cloud(ak, u + d - 1, v + d + 4)
for part in ('legR', 'legL'):
    u, v, w, h, d = PARTS[part]; cloud(ak, u + d - 1, v + d + 2)
ak.save(f'{TEXOUT}/akatsuki.png')
print('skins -> shinobi.png, akatsuki.png')
