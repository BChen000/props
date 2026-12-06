import os, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
NPM = os.path.join(HERE, 'out', 'npm')
SRC = os.path.join(NPM, 'node_modules', 'three')

if not os.path.exists(SRC):
    subprocess.run(['npm', 'install', '--silent', '--prefix', NPM, 'three@0.170.0'], check=True)
shutil.copy(os.path.join(SRC, 'build', 'three.module.js'), HERE)
for d in ('postprocessing', 'shaders'):
    shutil.copytree(os.path.join(SRC, 'examples', 'jsm', d), os.path.join(HERE, 'jsm', d), dirs_exist_ok=True)
print('three.module.js + jsm ok')
