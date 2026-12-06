"""Copies the textures, font, skins and sounds the Short needs out of GJ's own Minecraft files into tex/ and snd/
(gitignored: they're Mojang's, so they're never committed), three.js r170 into three.module.js and its
postprocessing modules into jsm/.

  python get_assets.py --jar 26_3.jar --index 34.json --objects objects.zip
    --jar      the client jar (versions/<v>/<v>.jar): block, item, entity, particle, GUI and font textures
    --index    the asset index (assets/indexes/<n>.json): maps sound names to hashes
    --objects  assets/objects as a folder or a zip (GJ's zip names objects <hash>.ogx)
"""
import argparse, json, os, shutil, subprocess, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
T = 'assets/minecraft/textures/'
BLOCKS = ['sand', 'sandstone', 'sandstone_top', 'sandstone_bottom', 'cut_sandstone', 'chiseled_sandstone',
          'orange_terracotta', 'white_terracotta', 'yellow_terracotta', 'terracotta', 'acacia_planks', 'acacia_log',
          'acacia_log_top', 'stripped_acacia_log', 'acacia_trapdoor', 'cactus_side', 'cactus_top', 'cactus_bottom',
          'dead_bush', 'farmland_moist', 'wheat_stage7', 'wheat_stage5', 'water_still', 'hay_block_side',
          'hay_block_top', 'smoker_front_on', 'smoker_side', 'smoker_top', 'composter_side', 'composter_top', 'torch',
          'stone', 'deepslate', 'deepslate_top', 'tuff', 'gravel', 'coal_ore', 'iron_ore', 'emerald_ore',
          'deepslate_emerald_ore', 'emerald_block', 'gold_block', 'orange_wool', 'yellow_wool', 'white_wool',
          'barrel_side', 'barrel_top', 'cobblestone', 'oak_planks', 'glass',
          'snow', 'spruce_planks', 'spruce_log', 'spruce_log_top', 'stripped_spruce_log_top', 'anvil', 'anvil_top', 'spruce_leaves', 'stripped_spruce_log', 'ice', 'packed_ice',
          'lantern', 'campfire_log_lit', 'campfire_fire', 'sugar_cane', 'piston_side', 'piston_top', 'piston_inner', 'piston_bottom',
          'observer_front', 'observer_side', 'observer_top', 'observer_back', 'hopper_outside', 'hopper_top', 'hopper_inside',
          'redstone_dust_line0', 'redstone_dust_dot', 'redstone_block', 'grass_block_snow', 'dirt', 'stone_bricks', 'bricks',
          'blast_furnace_front_on', 'blast_furnace_side', 'blast_furnace_top', 'anvil', 'anvil_top', 'crafting_table_front',
          'crafting_table_side', 'crafting_table_top', 'spruce_door_bottom', 'spruce_door_top', 'spruce_trapdoor', 'white_wool',
          'red_wool', 'light_blue_wool', 'glass_pane_top', 'water_still', 'oak_log', 'oak_log_top', 'mossy_cobblestone',
          'wheat_stage3', 'wheat_stage0', 'iron_block', 'white_concrete', 'quartz_block_side', 'quartz_block_top', 'light_gray_concrete', 'polished_andesite', 'oak_planks', 'birch_planks', 'iron_door_bottom', 'iron_door_top', 'iron_trapdoor', 'redstone_lamp_on', 'cyan_terracotta', 'blue_concrete', 'fire_0', 'cauldron_side', 'cauldron_top', 'white_concrete_powder', 'light_blue_concrete', 'oak_trapdoor', 'bookshelf', 'flower_pot', 'potted_red_tulip' if False else 'red_tulip', 'composter_side', 'composter_top', 'smooth_stone', 'grass_block_top', 'grass_block_side', 'grass_block_side_overlay', 'oak_leaves', 'short_grass', 'poppy', 'dandelion', 'cornflower', 'birch_log', 'birch_log_top', 'birch_leaves', 'dirt_path_top', 'dirt_path_side', 'piston_top_sticky', 'end_rod', 'redstone_torch', 'lever', 'cobblestone'] + [f'destroy_stage_{i}' for i in range(10)]
FILES = {**{f'block/{b}.png': f'{b}.png' for b in BLOCKS},
         'item/emerald.png': 'emerald.png', 'item/bread.png': 'bread.png', 'item/iron_pickaxe.png': 'iron_pickaxe.png',
         'item/wheat.png': 'wheat.png', 'item/wooden_axe.png': 'wooden_axe.png', 'item/diamond_axe.png': 'diamond_axe.png',
         'item/iron_pickaxe.png': 'iron_pickaxe.png', 'item/cod.png': 'cod.png', 'item/salmon.png': 'salmon.png', 'item/sugar_cane.png': 'sugar_cane_item.png',
         'item/spruce_door.png': 'spruce_door_item.png', 'item/lantern.png': 'lantern_item.png', 'item/paper.png': 'paper.png', 'item/book.png': 'book.png',
         'item/iron_ingot.png': 'iron_ingot.png', 'item/shears.png': 'shears.png', 'item/cake.png': 'cake_item.png', 'item/apple.png': 'apple.png',
         'item/diamond_pickaxe.png': 'diamond_pickaxe.png', 'item/egg.png': 'egg.png', 'item/name_tag.png': 'name_tag.png',
         'entity/chest/normal.png': 'chest_entity.png', 'gui/container/generic_54.png': 'gui_chest.png',
         'gui/sprites/tooltip/background.png': 'tt_bg.png', 'gui/sprites/tooltip/frame.png': 'tt_frame.png',
         'particle/generic_0.png': 'generic0.png', 'misc/enchanted_glint_item.png': 'glint_item.png',
         'entity/experience/experience_orb.png': 'xp_orb.png',
         'particle/angry.png': 'angry.png', 'particle/heart.png': 'heart.png', 'particle/glint.png': 'glint.png',
         'particle/flame.png': 'flame.png', 'particle/big_smoke_0.png': 'smoke0.png', 'particle/big_smoke_4.png': 'smoke4.png',
         'particle/big_smoke_8.png': 'smoke8.png', 'particle/generic_2.png': 'generic2.png',
         'gui/container/villager.png': 'gui_villager.png',
         'gui/sprites/container/villager/out_of_stock.png': 'gui_out_of_stock.png',
         'gui/sprites/container/villager/discount_strikethrough.png': 'gui_strike.png',
         'gui/sprites/container/villager/trade_arrow.png': 'gui_arrow.png',
         'gui/sprites/container/villager/trade_arrow_out_of_stock.png': 'gui_arrow_oos.png',
         'gui/sprites/hud/hotbar.png': 'hud_hotbar.png', 'gui/sprites/hud/hotbar_selection.png': 'hud_hotbar_sel.png',
         'gui/sprites/hud/crosshair.png': 'hud_crosshair.png',
         'gui/sprites/hud/experience_bar_background.png': 'hud_xp_bg.png',
         'gui/sprites/hud/experience_bar_progress.png': 'hud_xp.png',
         'gui/sprites/hud/heart/full.png': 'hud_heart.png', 'gui/sprites/hud/heart/container.png': 'hud_heart_bg.png',
         'gui/sprites/hud/food_full.png': 'hud_food.png', 'gui/sprites/hud/food_empty.png': 'hud_food_bg.png',
         'gui/sprites/toast/advancement.png': 'gui_toast.png',
         'environment/celestial/sun.png': 'sun.png', 'environment/celestial/moon/full_moon.png': 'moon.png',
         'environment/clouds.png': 'clouds.png',
         'font/ascii.png': 'ascii.png', 'gui/book.png': 'gui_book.png', 'item/flint_and_steel.png': 'flint_and_steel.png', 'item/string.png': 'string.png', 'item/writable_book.png': 'writable_book.png', 'item/clock_00.png': 'clock_item.png', 'particle/bubble.png': 'bubble.png', 'particle/bubble_pop_2.png': 'bubble_pop.png', **{f'particle/splash_{i}.png': f'splash{i}.png' for i in range(4)}, 'particle/drip_fall.png': 'drip.png', 'particle/note.png': 'note_p.png',
         **{f'item/clock_{i:02d}.png': f'clock/{i:02d}.png' for i in range(64)}}
DIRS = {'entity/villager/': 'villager/', 'entity/player/wide/': 'wide/'}
SOUNDS = {'dig1': 'dig/stone1', 'dig2': 'dig/stone2', 'dig3': 'dig/stone3', 'dig4': 'dig/stone4',
          'sand1': 'step/sand1', 'sand2': 'step/sand2', 'sand3': 'step/sand3', 'stone1': 'step/stone1', 'stone2': 'step/stone2',
          'cave': 'ambient/cave/cave13', 'smoker': 'block/smoker/smoker1', 'fire': 'fire/fire',
          'toast': 'ui/toast/challenge_complete', 'toastin': 'ui/toast/in', 'anvil': 'random/anvil_use',
          'levelup': 'random/levelup', 'orb': 'random/orb', 'pop': 'random/pop', 'click': 'random/click',
          'haggle': 'mob/villager/haggle1', 'haggle2': 'mob/villager/haggle2', 'idle': 'mob/villager/idle1',
          'idle2': 'mob/villager/idle2', 'idle3': 'mob/villager/idle3', 'no': 'mob/villager/no1', 'no2': 'mob/villager/no2',
          'yes': 'mob/villager/yes1', 'yes2': 'mob/villager/yes2', 'eat': 'random/eat1', 'burp': 'random/burp',
          'bell': 'block/bell/bell_use01', 'place': 'dig/sand1', 'placestone': 'dig/stone1', 'wood': 'random/wood_click',
          'banjo': 'note/banjo', 'bass': 'note/bass', 'hat': 'note/hat', 'bd': 'note/bd', 'snare': 'note/snare',
          'nbell': 'note/bell', 'wood1': 'dig/wood1', 'wood2': 'dig/wood2', 'wood3': 'dig/wood3', 'wood4': 'dig/wood4', 'snow1': 'step/snow1', 'snow2': 'step/snow2', 'snow3': 'step/snow3', 'piston': 'tile/piston/out', 'pistonin': 'tile/piston/in', 'chestopen': 'block/chest/open', 'chestclose': 'block/chest/close1', 'grass1': 'dig/grass1', 'cane': 'dig/grass2', 'xp': 'random/orb', 'flute': 'note/flute', 'chimes': 'note/icechime', 'guitar': 'note/guitar', 'cowbell': 'note/cow_bell', 'didg': 'note/didgeridoo', 'bit': 'note/bit', 'wind': 'liquid/water', 'campfire': 'block/campfire/crackle1', 'enchant': 'block/enchantment_table/enchant1', 'smith': 'block/smithing_table/smithing_table1', 'blast': 'block/blastfurnace/blastfurnace1', 'pickup': 'random/pop', 'baby': 'mob/villager/yes3', 'heart': 'random/levelup', 'trade': 'mob/villager/haggle3', 'xylo': 'note/iron_xylophone', 'pling': 'note/pling', 'harp': 'note/harp', 'chime': 'note/icechime', 'splash': 'liquid/splash', 'hsplash': 'liquid/heavy_splash', 'swim': 'liquid/swim1', 'bubbles': 'block/bubble_column/whirlpool_ambient1', 'bub1': 'block/bubble_column/bubble1', 'ignite': 'fire/ignite', 'irono': 'block/iron_door/open1', 'ironc': 'block/iron_door/close1', 'hit': 'damage/hit1', 'water': 'liquid/water', 'step1': 'step/wood1', 'step2': 'step/wood2', 'drown': 'entity/player/hurt/drown1', 'didgn': 'note/didgeridoo', 'bassn': 'note/bass', 'woodhit': 'dig/wood1', 'break': 'random/break', 'hurt': 'damage/hit2', 'hit3': 'damage/hit3', 'gstep1': 'step/grass1', 'gstep2': 'step/grass2', 'gstep3': 'step/grass3', 'attack': 'entity/player/attack/strong1', 'swoosh': 'entity/player/attack/sweep1', 'fenceo': 'block/fence_gate/open1', 'fencec': 'block/fence_gate/close1'}


def copy_gj_sfx(snd):
    # GJ's own ElevenLabs struggle effects (grunt, fence creak, shout, moans), committed in assets/sfx
    src = os.path.join(HERE, 'assets', 'sfx')
    if os.path.isdir(src):
        for f in os.listdir(src):
            shutil.copy(os.path.join(src, f), os.path.join(snd, f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--jar', required=True); ap.add_argument('--index', required=True); ap.add_argument('--objects', required=True)
    a = ap.parse_args()
    tex, snd = os.path.join(HERE, 'tex'), os.path.join(HERE, 'snd')
    os.makedirs(tex, exist_ok=True); os.makedirs(snd, exist_ok=True)
    copy_gj_sfx(snd)
    with zipfile.ZipFile(a.jar) as z:
        names = set(z.namelist())
        os.makedirs(os.path.join(tex, 'clock'), exist_ok=True)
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
    npm = os.path.join(HERE, 'out', 'npm', 'node_modules', 'three')
    if not os.path.exists(os.path.join(HERE, 'three.module.js')) or not os.path.exists(os.path.join(HERE, 'jsm')):
        if not os.path.exists(npm):
            subprocess.run(['npm', 'install', '--silent', '--prefix', os.path.join(HERE, 'out', 'npm'), 'three@0.170.0'], check=True)
        shutil.copy(os.path.join(npm, 'build', 'three.module.js'), HERE)
        for d in ('postprocessing', 'shaders'):
            shutil.copytree(os.path.join(npm, 'examples', 'jsm', d), os.path.join(HERE, 'jsm', d), dirs_exist_ok=True)
    for src, dst in (('../mascots/assets/sussy_steve.png', 'sussy.png'), ('../mascots/assets/blockrates.png', 'blockrates.png')):
        shutil.copy(os.path.join(HERE, src), os.path.join(tex, dst))
    print('textures ->', tex, '| sounds ->', snd, '| three.module.js + jsm ok')


if __name__ == '__main__':
    main()
