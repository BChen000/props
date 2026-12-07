"""Copies the textures, font, skins and sounds of "Insider Trading in Minecraft" out of GJ's own Minecraft files into tex/ and snd/
(gitignored: they're Mojang's, so they're never committed), and three.js r170 into three.module.js and jsm/.
It takes the lists of ../minecraft-inflation, ../minecraft-gdp and ../fence-two-sum (font, GUI, villagers, note blocks,
GJ's own sfx), plus the trading hall, the deepslate mine, the council chamber, the golf green and the cell, and draws the
two politicians' skins with make_skins.py.

  python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
"""
import argparse, importlib.util, json, os, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
T = 'assets/minecraft/textures/'


def sibling(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), os.path.join(HERE, '..', name, 'get_assets.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


SIB = [sibling(n) for n in ('minecraft-inflation', 'minecraft-gdp', 'fence-two-sum')]
EXTRA_BLOCKS = ['deepslate', 'deepslate_top', 'deepslate_diamond_ore', 'deepslate_bricks', 'deepslate_tiles', 'polished_deepslate',
                'cobbled_deepslate', 'rail', 'torch', 'quartz_block_side', 'quartz_block_top', 'chiseled_quartz_block', 'chiseled_quartz_block_top',
                'gold_block', 'dark_oak_planks', 'dark_oak_log', 'dark_oak_log_top', 'red_wool', 'white_wool', 'iron_door_top', 'iron_door_bottom',
                'redstone_lamp', 'redstone_lamp_on', 'sea_lantern', 'glass', 'black_concrete', 'gray_concrete', 'sand', 'stone', 'iron_bars',
                'bookshelf', 'lectern_top', 'lectern_sides', 'lectern_front', 'lectern_base', 'stone_bricks', 'lantern', 'grass_block_top',
                'grass_block_side', 'dirt', 'short_grass', 'poppy', 'dandelion', 'oak_log', 'oak_log_top', 'oak_planks', 'oak_leaves',
                'polished_blackstone', 'gilded_blackstone', 'iron_block', 'lime_wool', 'smooth_stone', 'cobblestone', 'emerald_block', 'diamond_block']
FILES = [p for s in SIB for p in s.FILES.items()] + [(f'block/{b}.png', f'{b}.png') for b in EXTRA_BLOCKS] + [
    ('gui/book.png', 'gui_book.png'), ('item/writable_book.png', 'writable_book.png'), ('item/written_book.png', 'written_book.png'),
    ('item/diamond.png', 'diamond.png'), ('item/paper.png', 'paper.png'), ('item/map.png', 'map.png'), ('item/gold_ingot.png', 'gold_ingot.png'),
    ('item/gold_nugget.png', 'gold_nugget.png'), ('item/spyglass.png', 'spyglass.png'), ('item/diamond_pickaxe.png', 'diamond_pickaxe.png'),
    ('item/iron_pickaxe.png', 'iron_pickaxe.png'), ('item/name_tag.png', 'name_tag.png'), ('item/clock_00.png', 'clock.png'),
    ('item/stick.png', 'stick.png'), ('gui/sprites/toast/advancement.png', 'gui_toast.png')]
DIRS = {k: v for s in SIB for k, v in getattr(s, 'DIRS', {}).items()}
DIRS['entity/villager/'] = 'villager/'
SOUNDS = {k: v for s in SIB for k, v in s.SOUNDS.items()}
SOUNDS.update({'chest_open': 'block/chest/open', 'chest_close': 'block/chest/close', 'page': 'block/chiseled_bookshelf/insert1',
               'door_open': 'block/iron_door/open', 'door_close': 'block/iron_door/close', 'vyes': 'mob/villager/yes', 'vno': 'mob/villager/no',
               'vhaggle': 'mob/villager/haggle', 'vidle': 'mob/villager/idle', 'spyglass': 'item/spyglass/use', 'spyglass_stop': 'item/spyglass/stop',
               'deepslate': 'block/deepslate/break', 'minecart': 'minecart/base', 'anvil_land': 'random/anvil_land', 'pop2': 'random/pop',
               'metal': 'mob/zombie/metal', 'chain': 'block/chain/break', 'vault': 'block/vault/open_shutter', 'grassstep': 'step/grass',
               'sweep': 'entity/player/attack/sweep', 'bellring': 'block/bell/bell_use01'})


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
    shutil.copy(os.path.join(HERE, '..', 'mascots', 'assets', 'blockrates.png'), os.path.join(tex, 'blockrates.png'))
    subprocess.run(['python3', os.path.join(HERE, 'make_skins.py')], check=True, env=dict(os.environ, SKIN_OUT=tex))
    print('assets ok:', len(os.listdir(tex)), 'textures,', len(os.listdir(snd)), 'sounds')


if __name__ == '__main__':
    main()
