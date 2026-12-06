"""Copies the textures and sounds the scene needs out of GJ's own Minecraft files into tex/ and snd/ (gitignored: they're
Mojang's, so they're never committed), three.js r170 into three.module.js and its postprocessing modules into jsm/.

  python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
    --jar      the client jar (versions/<v>/<v>.jar)
    --index    the asset index (assets/indexes/<n>.json): maps sound names to hashes
    --objects  assets/objects as a folder or a zip (GJ's zip names objects <hash>.ogx)
"""
import argparse, json, os, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
T = 'assets/minecraft/textures/'
BLOCKS = ['grass_block_top', 'grass_block_side', 'grass_block_side_overlay', 'dirt', 'short_grass', 'poppy', 'dandelion', 'cornflower',
          'oak_log', 'oak_log_top', 'oak_leaves', 'stone', 'piston_side', 'piston_top', 'piston_top_sticky', 'piston_bottom'] + [f'destroy_stage_{i}' for i in range(10)]
FILES = {**{f'block/{b}.png': f'{b}.png' for b in BLOCKS},
         **{f'particle/sga_{c}.png': f'sga_{c}.png' for c in 'abcdefghijklmnopqrstuvwxyz'},
         **{f'particle/big_smoke_{i}.png': f'smoke_{i}.png' for i in range(12)},
         **{f'particle/gust_{i}.png': f'gust_{i}.png' for i in range(12)},
         **{f'particle/generic_{i}.png': f'generic_{i}.png' for i in range(8)},
         **{f'particle/explosion_{i}.png': f'explosion_{i}.png' for i in range(16)},
         'environment/clouds.png': 'clouds.png', 'environment/celestial/sun.png': 'sun.png',
         'entity/horse/horse_skeleton.png': 'horse_skeleton.png', 'entity/equipment/horse_body/netherite.png': 'horse_armor.png'}
SOUNDS = {'slam': 'item/mace/smash_ground_heavy', 'smash1': 'item/mace/smash_ground1', 'smash2': 'item/mace/smash_ground2',
          'air1': 'item/mace/smash_air1', 'air2': 'item/mace/smash_air2', 'gust1': 'entity/wind_charge/wind_burst1',
          'gust2': 'entity/wind_charge/wind_burst2', 'boom1': 'random/explode1', 'boom2': 'random/explode3',
          'thud1': 'item/trident/ground_impact1', 'thud2': 'item/trident/ground_impact3', 'crunch1': 'block/rooted_dirt/break1',
          'crunch2': 'block/rooted_dirt/break3', 'dirt1': 'dig/grass1', 'dirt2': 'dig/grass2', 'dirt3': 'dig/grass3', 'dirt4': 'dig/grass4',
          'cloth1': 'item/armor/equip_leather1', 'cloth2': 'item/armor/equip_leather2', 'cloth3': 'item/armor/equip_leather3',
          'cloth4': 'item/armor/equip_leather4', 'cloth5': 'item/armor/equip_leather5', 'clap1': 'entity/player/attack/weak1',
          'clap2': 'entity/player/attack/weak2', 'clap3': 'entity/player/attack/weak3', 'clap4': 'entity/player/attack/weak4',
          'hat': 'note/hat', 'bd': 'note/bd', 'snare': 'note/snare', 'charge': 'block/respawn_anchor/charge1',
          'charge2': 'block/respawn_anchor/charge2', 'ominous': 'block/trial_spawner/ominous_activate', 'enchant': 'block/enchantment_table/enchant1',
          'step1': 'step/grass1', 'step2': 'step/grass3', 'sweep': 'entity/player/attack/sweep1',
          'wither': 'mob/wither/spawn', 'neigh1': 'mob/horse/skeleton/idle2', 'neigh2': 'mob/horse/skeleton/death',
          'neigh3': 'mob/horse/skeleton/idle3', 'angry': 'mob/horse/angry1', 'land': 'mob/horse/land', 'gallop1': 'mob/horse/gallop1',
          'gallop2': 'mob/horse/gallop2', 'breathe': 'mob/horse/breathe1', 'armor': 'mob/horse/armor', 'rattle': 'mob/wither_skeleton/idle2'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jar', required=True); ap.add_argument('--index', required=True); ap.add_argument('--objects', required=True)
    a = ap.parse_args()
    tex, snd = os.path.join(HERE, 'tex'), os.path.join(HERE, 'snd')
    os.makedirs(tex, exist_ok=True); os.makedirs(snd, exist_ok=True)
    with zipfile.ZipFile(a.jar) as z:
        for src, dst in FILES.items():
            open(os.path.join(tex, dst), 'wb').write(z.read(T + src))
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
    npm = os.path.join(HERE, 'out', 'npm', 'node_modules', 'three')
    if not os.path.exists(os.path.join(HERE, 'three.module.js')) or not os.path.exists(os.path.join(HERE, 'jsm')):
        if not os.path.exists(npm):
            subprocess.run(['npm', 'install', '--silent', '--prefix', os.path.join(HERE, 'out', 'npm'), 'three@0.170.0'], check=True)
        shutil.copy(os.path.join(npm, 'build', 'three.module.js'), HERE)
        for d in ('postprocessing', 'shaders'):
            shutil.copytree(os.path.join(npm, 'examples', 'jsm', d), os.path.join(HERE, 'jsm', d), dirs_exist_ok=True)
    print('assets ok:', len(os.listdir(tex)), 'textures,', len(os.listdir(snd)), 'sounds')


if __name__ == '__main__':
    main()
