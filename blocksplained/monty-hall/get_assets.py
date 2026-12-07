"""Copies the textures, font, skins and sounds of "The Monty Hall Problem in Minecraft" out of GJ's own Minecraft files into tex/
and snd/ (gitignored: they're Mojang's, so they're never committed), and three.js r170 into three.module.js and jsm/.
It takes the lists of ../minecraft-inflation, ../minecraft-gdp, ../block-buster-slam (the Block Buster's piston) and
../fence-two-sum (Sussy Steve, Blockrates, GJ's own struggle sounds), plus the Nether game-show stage: crimson and warped
doors, magma, blackstone, glowstone, lava, the lever and the creeper.

  python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
"""
import argparse, importlib.util, json, os, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
T = 'assets/minecraft/textures/'


def sibling(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), os.path.join(HERE, '..', name, 'get_assets.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


SIB = [sibling(n) for n in ('minecraft-inflation', 'minecraft-gdp', 'block-buster-slam', 'fence-two-sum')]
EXTRA_BLOCKS = ['crimson_door_top', 'crimson_door_bottom', 'warped_door_top', 'warped_door_bottom', 'magma', 'netherrack', 'blackstone', 'blackstone_top',
                'polished_blackstone_bricks', 'polished_blackstone', 'chiseled_polished_blackstone', 'gilded_blackstone', 'glowstone', 'shroomlight',
                'lava_still', 'lava_flow', 'lever', 'soul_lantern', 'lantern', 'crimson_nylium', 'crying_obsidian', 'obsidian', 'nether_bricks', 'red_nether_bricks',
                'gold_block', 'crimson_planks', 'warped_planks', 'crimson_stem', 'warped_stem', 'basalt_side', 'basalt_top', 'cobblestone', 'stone', 'iron_block']
FILES = [p for s in SIB for p in s.FILES.items()] + [(f'block/{b}.png', f'{b}.png') for b in EXTRA_BLOCKS] + [
    ('entity/creeper/creeper.png', 'creeper.png'), ('gui/sprites/toast/advancement.png', 'gui_toast.png')]
DIRS = {k: v for s in SIB for k, v in getattr(s, 'DIRS', {}).items()}
SOUNDS = {k: v for s in SIB for k, v in s.SOUNDS.items()}
SOUNDS.update({'fizz': 'random/fizz', 'lavapop': 'liquid/lavapop', 'lava': 'liquid/lava', 'fuse': 'random/fuse', 'creeper': 'mob/creeper/say',
               'ndoor': 'block/nether_wood_door/toggle', 'door_open': 'block/wooden_door/open', 'door_close': 'block/wooden_door/close',
               'ghast': 'mob/ghast/moan', 'nether': 'ambient/nether/nether_wastes/mood', 'pop2': 'random/pop', 'explode': 'random/explode',
               'deltas': 'ambient/nether/basalt_deltas/active'})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jar', required=True); ap.add_argument('--index', required=True); ap.add_argument('--objects', required=True)
    a = ap.parse_args()
    tex, snd = os.path.join(HERE, 'tex'), os.path.join(HERE, 'snd')
    os.makedirs(tex, exist_ok=True); os.makedirs(snd, exist_ok=True)
    sfx = os.path.join(HERE, '..', 'fence-two-sum', 'assets', 'sfx')   # GJ's own ElevenLabs struggle grunts and moans
    for f in os.listdir(sfx):
        shutil.copy(os.path.join(sfx, f), os.path.join(snd, f))
    own = os.path.join(HERE, 'assets', 'sfx')   # GJ's low blocky groan (ElevenLabs sound effect, Dec 6), whole and split in two
    for f in os.listdir(own):
        shutil.copy(os.path.join(own, f), os.path.join(snd, f))
    with zipfile.ZipFile(a.jar) as z:
        names = set(z.namelist())
        for src, dst in FILES:
            os.makedirs(os.path.dirname(os.path.join(tex, dst)), exist_ok=True)
            open(os.path.join(tex, dst), 'wb').write(z.read(T + src))
        for src, dst in DIRS.items():
            for n in names:
                if n.startswith(T + src) and n.endswith('.png'):
                    out = os.path.join(tex, dst, n[len(T + src):]); os.makedirs(os.path.dirname(out), exist_ok=True)
                    open(out, 'wb').write(z.read(n))
    idx = json.load(open(a.index))['objects']
    zo = zipfile.ZipFile(a.objects) if a.objects.endswith('.zip') else None
    zn = set(zo.namelist()) if zo else set()
    for name, key in SOUNDS.items():
        k = f'minecraft/sounds/{key}.ogg'
        if k not in idx:
            k = f'minecraft/sounds/{key}1.ogg'
        h = idx[k]['hash']
        for cand in (f'objects/{h[:2]}/{h}', f'objects/{h[:2]}/{h}.ogx', f'{h[:2]}/{h}', f'{h[:2]}/{h}.ogx'):
            if zo and cand in zn:
                data = zo.read(cand); break
            if not zo and os.path.exists(os.path.join(a.objects, cand.split('objects/')[-1])):
                data = open(os.path.join(a.objects, cand.split('objects/')[-1]), 'rb').read(); break
        else:
            raise SystemExit(f'sound {key} ({h}) not found in {a.objects}')
        open(os.path.join(snd, name + '.ogg'), 'wb').write(data)
    npm = os.path.join(HERE, 'out', 'npm', 'node_modules', 'three')
    if not os.path.exists(os.path.join(HERE, 'three.module.js')) or not os.path.exists(os.path.join(HERE, 'jsm')):
        if not os.path.exists(npm):
            subprocess.run(['npm', 'install', '--silent', '--prefix', os.path.join(HERE, 'out', 'npm'), 'three@0.170.0'], check=True)
        shutil.copy(os.path.join(npm, 'build', 'three.module.js'), HERE)
        for d in ('postprocessing', 'shaders'):
            shutil.copytree(os.path.join(npm, 'examples', 'jsm', d), os.path.join(HERE, 'jsm', d), dirs_exist_ok=True)
    for src, dst in (('sussy_steve.png', 'sussy.png'), ('blockrates.png', 'blockrates.png')):
        shutil.copy(os.path.join(HERE, '..', 'mascots', 'assets', src), os.path.join(tex, dst))
    print('assets ok:', len(os.listdir(tex)), 'textures,', len(os.listdir(snd)), 'sounds')


if __name__ == '__main__':
    main()
