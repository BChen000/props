import os, sys, zipfile, shutil, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
jar = sys.argv[sys.argv.index('--jar') + 1] if '--jar' in sys.argv else os.environ.get('MC_JAR', '26_3.jar')
out = os.path.join(HERE, 'out', 'tex'); os.makedirs(out, exist_ok=True)
with zipfile.ZipFile(jar) as z:
    for n in ['piston_side', 'piston_top', 'piston_top_sticky', 'piston_bottom', 'piston_inner', 'end_rod', 'grass_block_top', 'dirt']:
        open(os.path.join(out, n + '.png'), 'wb').write(z.read(f'assets/minecraft/textures/block/{n}.png'))
if not os.path.exists(os.path.join(HERE, 'three.module.js')):
    npm = os.path.join(HERE, 'out', 'npm')
    subprocess.run(['npm', 'install', '--silent', '--prefix', npm, 'three@0.170.0'], check=True)
    for f in ['three.module.js', 'three.core.js']:
        p = os.path.join(npm, 'node_modules', 'three', 'build', f)
        if os.path.exists(p): shutil.copy(p, HERE)
print('assets ok')
