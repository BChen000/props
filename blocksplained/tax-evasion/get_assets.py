"""Copies the textures, font, skins and sounds this Short needs out of GJ's own Minecraft files into tex/ and snd/
(gitignored: they're Mojang's, so they're never committed), and three.js r170 into three.module.js and jsm/.
It also takes ../block-buster-slam's list, for the Block Buster's sticky piston.
It takes the lists of ../minecraft-inflation (village, trade screen), ../minecraft-gdp (chest screen, toast) and
../fence-two-sum (Sussy Steve, Blockrates, struggle effects), plus the cherry village, the iron golem, the chest,
the book and quill, iron bars and a few sounds.

  python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
"""
import argparse, importlib.util, json, os, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
T = 'assets/minecraft/textures/'


def sibling(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), os.path.join(HERE, '..', name, 'get_assets.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


SIB = [sibling(n) for n in ('minecraft-inflation', 'minecraft-gdp', 'block-buster-slam', 'fence-two-sum')]
EXTRA_BLOCKS = ['cherry_log', 'cherry_log_top', 'cherry_planks', 'cherry_leaves', 'pink_petals', 'pink_petals_stem', 'stripped_cherry_log',
                'dirt_path_top', 'dirt_path_side', 'lantern', 'oak_trapdoor', 'iron_bars', 'lectern_top', 'lectern_sides', 'lectern_front',
                'lectern_base', 'glass', 'white_wool', 'smooth_stone', 'stone_bricks', 'cobblestone', 'cherry_door_top', 'cherry_door_bottom',
                'iron_block', 'bell_bottom', 'bell_side', 'hay_block_side', 'hay_block_top', 'barrel_side', 'barrel_top', 'grass_block_top',
                'grass_block_side', 'dirt', 'short_grass', 'poppy', 'dandelion', 'oak_log', 'oak_log_top', 'oak_planks']
FILES = [p for s in SIB for p in s.FILES.items()] + [(f'block/{b}.png', f'{b}.png') for b in EXTRA_BLOCKS] + [
    ('entity/iron_golem/iron_golem.png', 'iron_golem.png'), ('entity/chest/normal.png', 'chest.png'), ('gui/book.png', 'gui_book.png'),
    ('item/writable_book.png', 'writable_book.png'), ('item/diamond.png', 'diamond.png'), ('item/emerald.png', 'emerald.png'),
    ('item/paper.png', 'paper.png'), ('item/iron_ingot.png', 'iron_ingot.png'), ('item/gold_ingot.png', 'gold_ingot.png'),
    ('gui/container/villager.png', 'gui_villager.png'), ('gui/sprites/toast/advancement.png', 'gui_toast.png'), ('entity/bell/bell_body.png', 'bell_body.png')]
DIRS = {k: v for s in SIB for k, v in getattr(s, 'DIRS', {}).items()}
SOUNDS = {k: v for s in SIB for k, v in s.SOUNDS.items()}
SOUNDS.update({'chest_open': 'block/chest/open', 'chest_close': 'block/chest/close', 'page': 'block/chiseled_bookshelf/insert1',
               'golem_step': 'mob/irongolem/walk', 'golem_hit': 'mob/irongolem/hit', 'golem_repair': 'mob/irongolem/repair',
               'vyes': 'mob/villager/yes', 'vhaggle': 'mob/villager/haggle', 'trapdoor_open': 'block/wooden_trapdoor/open',
               'trapdoor_close': 'block/wooden_trapdoor/close', 'bell': 'block/bell/bell_use01', 'orb': 'random/orb', 'pop2': 'random/pop',
               'anvil_land': 'random/anvil_land', 'chain': 'block/chain/break1', 'metal': 'mob/zombie/metal1', 'sprint': 'step/stone', 'pistonout': 'tile/piston/out'})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jar', required=True); ap.add_argument('--index', required=True); ap.add_argument('--objects', required=True)
    a = ap.parse_args()
    tex, snd = os.path.join(HERE, 'tex'), os.path.join(HERE, 'snd')
    os.makedirs(tex, exist_ok=True); os.makedirs(snd, exist_ok=True)
    sfx = os.path.join(HERE, '..', 'fence-two-sum', 'assets', 'sfx')   # GJ's own ElevenLabs struggle grunts and moans
    for f in os.listdir(sfx):
        shutil.copy(os.path.join(sfx, f), os.path.join(snd, f))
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
    for src, dst in (('../mascots/assets/sussy_steve.png', 'sussy.png'), ('../mascots/assets/blockrates.png', 'blockrates.png')):
        shutil.copy(os.path.join(HERE, src), os.path.join(tex, dst))
    print('assets ok:', len(os.listdir(tex)), 'textures,', len(os.listdir(snd)), 'sounds')


if __name__ == '__main__':
    main()
