"""Joins the eight widescreen Shorts into one long video with half-second crossfades. Prints the chapter times."""
import json, os, subprocess, sys
from paths import *
B = BUILD + '/out'; X = .5
ORDER = [('05', 'How Many Fit in the Snow Globe?'), ('01', 'A Mountain of Presents'), ('04', 'Last Color Left on the Peppermint'), ('06', 'Twelve Doors, Twice the Marbles'), ('02', 'The Candy Cane Spiral'), ('03', 'Gingerbread Rooftops'), ('07', 'The Snowflake Skaters'), ('08', 'Decorating the Tree')]
dur = lambda f: float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)
D = [dur(f'{B}/wide/{n}.mp4') for n, _ in ORDER] if '--times' not in sys.argv else [33.0, 27.7, 31.0, 30.5, 31.0, 30.6, 32.5, 32.0]
t, ch = 0.0, []
for (n, name), d in zip(ORDER, D): ch.append((t + (X / 2 if t else 0), name)); t += d - X
total = t + X; print('total', round(total, 2)); print('\n'.join(f'{int(a // 60)}:{int(a % 60):02d} {b}' for a, b in ch))
if '--times' in sys.argv: sys.exit()
inp = []; [inp.extend(['-i', f'{B}/wide/{n}.mp4']) for n, _ in ORDER]; [inp.extend(['-i', f'{B}/audio/{n}.wav']) for n, _ in ORDER]; f = []; off = 0.0; N = len(ORDER)
for i in range(N): f.append(f'[{i}:v]settb=AVTB,fps=30,format=yuv420p[v{i}]'); f.append(f'[{N + i}:a]aresample=48000,atrim=0:{D[i]:.4f},apad=whole_dur={D[i]:.4f},loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a{i}]')
pv, pa = 'v0', 'a0'
for i in range(1, N): off += D[i - 1] - X; f.append(f'[{pv}][v{i}]xfade=transition=fade:duration={X}:offset={off:.4f}[x{i}]'); f.append(f'[{pa}][a{i}]acrossfade=d={X}:c1=qsin:c2=qsin[y{i}]'); pv, pa = f'x{i}', f'y{i}'
f.append(f'[{pv}]fade=t=in:d=0.4,fade=t=out:st={total - .8:.3f}:d=0.8[v]'); f.append(f'[{pa}]afade=t=out:st={total - .8:.3f}:d=0.8[a]')
subprocess.run(['ffmpeg', '-v', 'error', '-stats', '-y', *inp, '-filter_complex', ';'.join(f), '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '17', '-preset', 'faster', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', f'{B}/final/L3.mp4'], check=True); print('DONE', dur(f'{B}/final/L3.mp4'))
