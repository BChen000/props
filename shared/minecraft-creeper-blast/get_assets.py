import json, os, shutil, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'build', 'assets')
JAR, INDEX, OBJECTS = sys.argv[1], sys.argv[2], sys.argv[3]
TEX = ['entity/player/wide/steve.png', 'entity/creeper/creeper.png', 'block/grass_block_top.png', 'block/grass_block_side.png',
       'block/dirt.png', 'block/cobblestone.png', 'block/oak_log.png', 'block/oak_leaves.png', 'block/short_grass.png',
       'block/poppy.png', 'block/dandelion.png']
SND = {'explode': 'random/explode1.ogg', 'fuse': 'random/fuse.ogg', 'stone': 'dig/stone1.ogg', 'pop': 'random/pop.ogg'}
os.makedirs(OUT, exist_ok=True)
with zipfile.ZipFile(JAR) as z:
    for t in TEX:
        open(os.path.join(OUT, os.path.basename(t)), 'wb').write(z.read('assets/minecraft/textures/' + t))
idx = json.load(open(INDEX))['objects']
for name, key in SND.items():
    h = idx['minecraft/sounds/' + key]['hash']
    rel = os.path.join(h[:2], h)
    dst = os.path.join(OUT, name + '.ogg')
    if os.path.isdir(OBJECTS):
        for ext in ('', '.ogx'):
            p = os.path.join(OBJECTS, rel + ext)
            if os.path.exists(p): shutil.copy(p, dst); break
    else:
        with zipfile.ZipFile(OBJECTS) as z:
            names = set(z.namelist())
            n = next(c for c in ('objects/' + rel, 'objects/' + rel + '.ogx') if c in names)
            open(dst, 'wb').write(z.read(n))
print('assets ->', OUT)
