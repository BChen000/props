#!/usr/bin/env python3
"""python3 make_video.py NAME [preview]
NAME is one of the Shorts (presents, spiral, gingerbread, peppermint, globe, advent, skaters, tree, merry) or a long video (backrooms, ski, all8: the first eight Shorts re-rendered in 16:9 and joined)."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); S = HERE + '/scenes'; B = os.environ.get('XMAS_BUILD', HERE + '/build')
SHORTS = dict(presents='s01', spiral='s02', gingerbread='s03', peppermint='s04', globe='s05', advent='s06', skaters='s07', tree='s08', merry='s09')
LONGS = dict(backrooms=('backrooms.py', range(1, 10), 'L1{}', 'backrooms_sound.py', 'L1'), ski=('ski.py', range(1, 13), 'L2{:02d}', 'ski_sound.py', 'L2'))
WIDE = dict(s05='.97,0,0', s01='1,0,0', s04='.82,0,0', s06='1,0,0', s02='1,0,0', s03='1,0,0', s07='.92,0,0', s08='1,0,0')      # distance, lift, extra field of view for the 16:9 cut
def run(*a): print('>', *a, flush=True); subprocess.run([sys.executable, *map(str, a)], cwd=S, check=True)
def main():
    if len(sys.argv) < 2 or sys.argv[1] not in {**SHORTS, **LONGS, 'all8': 1}: sys.exit(__doc__)
    n, pv = sys.argv[1], 'preview' in sys.argv
    if not os.path.exists(HERE + '/engine/xr'): subprocess.run(['bash', HERE + '/build.sh'], check=True)
    if n == 'all8':
        for f, w in WIDE.items():
            os.environ['WIDE'] = w
            if pv: run(f + '.py', 'pv', '90,480,800'); continue
            if not os.path.exists(f'{B}/out/audio/{f[1:]}.wav'): run(f + '.py', 'audio')
            if not os.path.exists(f'{B}/out/wide/{f[1:]}.mp4'): run(f + '.py', 'render')
        return None if pv else run('all_eight.py')
    if n in SHORTS:
        f = SHORTS[n] + '.py'
        if pv: return run(f, 'pv', '60,300,600,840')
        run(f, 'audio'); return run(f, 'render')
    f, parts, name, sound, tag = LONGS[n]
    if pv: return [run(f, k, 'pv', '60,300,600' if n == 'backrooms' else '.15,.5,.85') for k in parts]
    for k in parts:
        if n == 'backrooms': run(f, k, 'ev')
        if not os.path.exists(f'{B}/out/{name.format(k)}.mp4'): run(f, k, 'render')
    run(sound); lst = f'{B}/tmp/{tag}.txt'; open(lst, 'w').write(''.join(f"file '{B}/out/{name.format(k)}.mp4'\n" for k in parts))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', f'{B}/out/audio/{tag}.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '320k', '-shortest', '-movflags', '+faststart', f'{B}/out/final/{tag}.mp4'], check=True); print('DONE', f'{B}/out/final/{tag}.mp4')
main()
