"""Encodes the rendered frames and muxes the soundtrack: build/out/butter_squishy_{hands,nohands}.mp4
Run:  HANDS=0 python3 encode.py"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings as C

name = 'hands' if C.HANDS else 'nohands'
os.makedirs(C.OUT, exist_ok=True)
vid = os.path.join(C.OUT, f'video_{name}.mp4')
tmp = vid[:-4] + '.part.mp4'
vf = 'vignette=angle=0.42:mode=forward,format=yuv420p'
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(C.FPS), '-i', os.path.join(C.FRAMES_DIR, 'f_%04d.png'),
                '-vf', vf, '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], check=True)
os.replace(tmp, vid)
aud = os.path.join(C.OUT, 'audio.wav')
final = os.path.join(C.OUT, f'butter_squishy_{name}.mp4')
tmp = final[:-4] + '.part.mp4'
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', vid, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp], check=True)
os.replace(tmp, final)
print('wrote', final)
