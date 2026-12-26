"""Copies the textures, font, skins and sounds the Short needs out of GJ's own Minecraft files into tex/ and snd/
(gitignored: they're Mojang's, so they're never committed), three.js r170 into three.module.js and its
postprocessing modules into jsm/. It takes the summon scene's list (../block-buster-slam) and the story Short's list
(../fence-two-sum), plus the few files this Short adds (anvil landing, horse gallops).

  python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
    --jar      the client jar (versions/<v>/<v>.jar)
    --index    the asset index (assets/indexes/<n>.json): maps sound names to hashes
    --objects  assets/objects as a folder or a zip (GJ's zip names objects <hash>.ogx)
"""
import argparse, importlib.util, json, os, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
T = 'assets/minecraft/textures/'


def sibling(name):
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), os.path.join(HERE, '..', name, 'get_assets.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


SLAM, FENCE = sibling('block-buster-slam'), sibling('fence-two-sum')
FILES = list(SLAM.FILES.items()) + list(FENCE.FILES.items()) + list({
         **{f'block/{b}.png': f'{b}.png' for b in ['mossy_stone_bricks', 'cracked_stone_bricks', 'chiseled_stone_bricks', 'coarse_dirt',
                                                    'andesite', 'stone', 'torch', 'redstone_lamp', 'target_side', 'target_top', 'iron_bars', 'lever', 'polished_andesite', 'deepslate_tiles', 'redstone_block', 'glowstone', 'smooth_stone', 'quartz_block_side', 'polished_blackstone_bricks', 'white_concrete', 'light_gray_concrete', 'gray_concrete', 'cyan_terracotta']},
         'item/barrier.png': 'barrier.png'}.items())   # pairs: both lists copy some files under their own names
DIRS = FENCE.DIRS
SOUNDS = {**SLAM.SOUNDS, **FENCE.SOUNDS,
          'anvil_land': 'random/anvil_land', 'gallop2': 'mob/horse/gallop2', 'gallop3': 'mob/horse/gallop3', 'gallop4': 'mob/horse/gallop4',
          'hangry': 'mob/horse/angry1', 'hjump': 'mob/horse/jump', 'stonehit': 'dig/stone2', 'stoneplace': 'dig/stone3',
          'pistonout': 'tile/piston/out', 'whoosh': 'entity/player/attack/sweep1', 'knock': 'entity/player/attack/knockback1',
          'crit': 'entity/player/attack/crit1', 'rewind': 'portal/trigger', 'deplete': 'block/respawn_anchor/deplete', 'beacon': 'block/beacon/activate', 'fizz': 'random/fizz', 'ding': 'random/orb', 'shield': 'item/shield/block1', 'click': 'random/click', 'splash': 'random/splash', 'bubble': 'block/bubble_column/upwards_ambient1', 'leverclick': 'random/wood_click'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jar', required=True); ap.add_argument('--index', required=True); ap.add_argument('--objects', required=True)
    a = ap.parse_args()
    tex, snd = os.path.join(HERE, 'tex'), os.path.join(HERE, 'snd')
    os.makedirs(tex, exist_ok=True); os.makedirs(snd, exist_ok=True)
    sfx = os.path.join(HERE, '..', 'fence-two-sum', 'assets', 'sfx')   # GJ's own ElevenLabs struggle grunts and shouts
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
