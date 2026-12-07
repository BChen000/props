import os, sys, zipfile, io
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
JAR = sys.argv[1] if len(sys.argv) > 1 else os.environ['JAR']
OUT = os.environ.get('OUT', HERE + '/out') + '/tex/'
os.makedirs(OUT, exist_ok=True)
z = zipfile.ZipFile(JAR)
T = 'assets/minecraft/textures/'
def L(p): return Image.open(io.BytesIO(z.read(T + p))).convert('RGBA')
def tint(im, c):
    a = np.array(im).astype(float)
    for i in range(3): a[..., i] *= c[i] / 255
    return Image.fromarray(a.clip(0, 255).astype('uint8'))
G = (150, 196, 92)
tint(L('block/grass_block_top.png'), G).save(OUT + 'grass_top.png')
Image.alpha_composite(L('block/grass_block_side.png'), tint(L('block/grass_block_side_overlay.png'), G)).save(OUT + 'grass_side.png')
for n in ['dirt', 'coarse_dirt', 'cobblestone', 'stone', 'oak_log', 'oak_log_top', 'gravel', 'dandelion', 'poppy']:
    L('block/' + n + '.png').save(OUT + n + '.png')
tint(L('block/short_grass.png'), G).save(OUT + 'short_grass.png')
tint(L('block/oak_leaves.png'), (86, 190, 40)).save(OUT + 'leaves.png')
L('entity/player/wide/steve.png').save(OUT + 'steve.png')
L('entity/creeper/creeper.png').save(OUT + 'creeper.png')
print('textures ->', OUT)
