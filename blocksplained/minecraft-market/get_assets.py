"""Copies the textures, font, skins and sounds the Short needs out of GJ's own Minecraft files into tex/ and snd/
(gitignored: they're Mojang's, so they're never committed), and three.js r170 into three.module.js.

  python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
    --jar      the client jar (versions/<v>/<v>.jar): block, item, entity, particle and font textures
    --index    the asset index (assets/indexes/<n>.json): maps sound names to hashes
    --objects  assets/objects as a folder or a zip (GJ's zip names objects <hash>.ogx)
"""
import argparse, json, os, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
T = 'assets/minecraft/textures/'
BLOCKS = ['oak_planks', 'oak_log', 'oak_log_top', 'spruce_planks', 'cobblestone', 'red_wool', 'white_wool', 'glass',
          'oak_leaves', 'grass_block_top', 'dirt_path_top', 'barrel_side', 'barrel_top', 'hay_block_side',
          'hay_block_top', 'poppy', 'dandelion', 'cornflower', 'oxeye_daisy', 'short_grass']
FILES = {**{f'block/{b}.png': f'{b}.png' for b in BLOCKS}, 'item/apple.png': 'apple.png', 'item/emerald.png': 'emerald.png',
         'particle/angry.png': 'angry.png', 'particle/heart.png': 'heart.png', 'particle/glint.png': 'glint.png',
         'font/ascii.png': 'ascii.png', 'entity/chicken/chicken_temperate.png': 'chicken_temperate.png'}
DIRS = {'entity/villager/': 'villager/', 'entity/player/wide/': 'wide/'}
SOUNDS = {'dig': 'dig/grass1', 'chicken': 'mob/chicken/say1', 'haggle': 'mob/villager/haggle1', 'idle': 'mob/villager/idle1',
          'no': 'mob/villager/no1', 'yes': 'mob/villager/yes1', 'bell': 'note/bell', 'harp': 'note/harp', 'pling': 'note/pling',
          'burp': 'random/burp', 'eat': 'random/eat1', 'levelup': 'random/levelup', 'orb': 'random/orb', 'pop': 'random/pop',
          'step': 'step/grass1', 'click': 'random/click'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jar', required=True); ap.add_argument('--index', required=True); ap.add_argument('--objects', required=True)
    a = ap.parse_args()
    tex, snd = os.path.join(HERE, 'tex'), os.path.join(HERE, 'snd')
    os.makedirs(tex, exist_ok=True); os.makedirs(snd, exist_ok=True)
    with zipfile.ZipFile(a.jar) as z:
        names = set(z.namelist())
        for src, dst in FILES.items():
            open(os.path.join(tex, dst), 'wb').write(z.read(T + src))
        for src, dst in DIRS.items():
            for n in names:
                if n.startswith(T + src) and n.endswith('.png'):
                    out = os.path.join(tex, dst, n[len(T + src):])
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    open(out, 'wb').write(z.read(n))
    idx = json.load(open(a.index))['objects']
    zo = zipfile.ZipFile(a.objects) if a.objects.endswith('.zip') else None
    zn = set(zo.namelist()) if zo else set()
    for name, key in SOUNDS.items():
        h = idx[f'minecraft/sounds/{key}.ogg']['hash']
        for cand in (f'objects/{h[:2]}/{h}', f'objects/{h[:2]}/{h}.ogx', f'{h[:2]}/{h}', f'{h[:2]}/{h}.ogx'):
            if zo and cand in zn:
                data = zo.read(cand); break
            if not zo and os.path.exists(os.path.join(a.objects, cand.split('objects/')[-1])):
                data = open(os.path.join(a.objects, cand.split('objects/')[-1]), 'rb').read(); break
        else:
            raise SystemExit(f'sound {key} ({h}) not found in {a.objects}')
        open(os.path.join(snd, name + '.ogg'), 'wb').write(data)
    if not os.path.exists(os.path.join(HERE, 'three.module.js')):
        subprocess.run(['npm', 'install', '--silent', '--prefix', os.path.join(HERE, 'out', 'npm'), 'three@0.170.0'], check=True)
        shutil.copy(os.path.join(HERE, 'out', 'npm', 'node_modules', 'three', 'build', 'three.module.js'), HERE)
    print('textures ->', tex, '| sounds ->', snd, '| three.module.js ok')


if __name__ == '__main__':
    main()
