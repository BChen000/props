"""Copies the Minecraft textures this scene uses out of YOUR client jar.

Textures are Mojang's and are not committed. Point MC_JAR at your own
Minecraft client .jar (for example 26_3.jar or versions/<ver>/<ver>.jar).
Run once; scene.py reads from assets/textures.
"""
import os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
JAR = os.environ.get('MC_JAR')
if not JAR or not os.path.exists(JAR):
    sys.exit('Set MC_JAR to your Minecraft client .jar, e.g. MC_JAR=/path/26_3.jar python3 get_assets.py')
NEED = [
    'assets/minecraft/textures/entity/player/wide/steve.png',
    'assets/minecraft/textures/entity/creeper/creeper.png',
    'assets/minecraft/textures/block/grass_block_top.png',
    'assets/minecraft/textures/block/grass_block_side.png',
    'assets/minecraft/textures/block/cobblestone.png',
    'assets/minecraft/textures/block/dirt.png',
]
dest = os.path.join(HERE, 'assets', 'textures')
with zipfile.ZipFile(JAR) as z:
    for name in NEED:
        out = os.path.join(dest, name.split('textures/', 1)[1])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, 'wb') as f:
            f.write(z.read(name))
        print('copied', os.path.relpath(out, HERE))

# Sounds: optional. Set MC_INDEX to the asset index JSON and MC_OBJECTS_ZIP to
# the objects.zip that holds the hashed files. Converts to WAV for encode.sh.
import subprocess, json
INDEX = os.environ.get('MC_INDEX')
ZIP = os.environ.get('MC_OBJECTS_ZIP')
if INDEX and ZIP and os.path.exists(INDEX) and os.path.exists(ZIP):
    objs = json.load(open(INDEX))['objects']
    snd = os.path.join(HERE, 'assets', 'sounds')
    os.makedirs(snd, exist_ok=True)
    want = {'minecraft/sounds/random/explode1.ogg': 'explode',
            'minecraft/sounds/mob/creeper/say1.ogg': 'hiss'}
    with zipfile.ZipFile(ZIP) as z:
        for key, name in want.items():
            h = objs[key]['hash']
            member = f'objects/{h[:2]}/{h}.ogx'
            tmp = os.path.join(snd, name + '.ogx')
            with open(tmp, 'wb') as f:
                f.write(z.read(member))
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp,
                            os.path.join(snd, name + '.wav')], check=True)
            os.remove(tmp)
            print('sound', name + '.wav')
