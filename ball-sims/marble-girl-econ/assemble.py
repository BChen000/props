"""assemble: the finished Short from the rendered frames and the soundtrack.
Frames rendered on twos are held for two frames (build/frames.json lists which were rendered), scaled up to
1080x1920 and muxed with build/soundtrack.wav.

  python assemble.py      -> out/marble_girl_inflation.mp4
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, 'build', 'frames')
SEQ = os.path.join(HERE, 'build', 'seq')
OUT = os.environ.get('OUT', os.path.join(HERE, 'out', 'marble_girl_inflation.mp4'))
SIZE = (1080, 1920)
CRF = int(os.environ.get('CRF', 18))


def main():
    info = json.load(open(os.path.join(HERE, 'build', 'frames.json')))
    nf, fps = info['nf'], info['fps']
    done = sorted(int(f[1:5]) for f in os.listdir(FRAMES) if f.endswith('.png') and not f.endswith('_tmp.png'))
    missing = sorted(set(info['frames']) - set(done))
    partial = '--partial' in sys.argv                     # a preview of what has rendered so far
    if missing and not partial:
        sys.exit(f'{len(missing)} frames still to render (first {missing[0]}): run animate.py --render')
    if partial and missing:
        nf = missing[0]
    shutil.rmtree(SEQ, ignore_errors=True)
    os.makedirs(SEQ)
    src, j = done[0], 0
    for f in range(nf):
        while j < len(done) and done[j] <= f:
            src = done[j]
            j += 1
        os.symlink(os.path.join(FRAMES, f'f{src:04d}.png'), os.path.join(SEQ, f'f{f:04d}.png'))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT[:-4] + '.part.mp4'
    vf = (f'scale={SIZE[0]}:{SIZE[1]}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p')
    cmd = ['ffmpeg', '-y', '-v', 'error', '-framerate', str(fps), '-i', os.path.join(SEQ, 'f%04d.png'),
           '-i', os.path.join(HERE, 'build', 'soundtrack.wav'), '-map', '0:v', '-map', '1:a', '-vf', vf,
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(CRF), '-pix_fmt', 'yuv420p',
           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
           '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart'] + (['-shortest'] if partial else []) + [tmp]
    subprocess.run(cmd, check=True)
    os.replace(tmp, OUT)
    print('wrote', OUT, f'{nf / fps:.2f}s')


if __name__ == '__main__':
    main()
