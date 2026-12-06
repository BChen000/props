"""Frames + soundtrack -> build/out/wax_keyboard_squishy.mp4, and a no-text thumbnail build/out/thumb.png."""
import os, sys, subprocess
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings as C

os.makedirs(C.OUT, exist_ok=True)
final = os.path.join(C.OUT, 'wax_keyboard_squishy.mp4')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(C.FPS), '-i', os.path.join(C.FRAMES, 'f_%04d.png'),
                '-i', os.path.join(C.OUT, 'audio.wav'), '-map', '0:v', '-map', '1:a',
                '-vf', 'vignette=angle=0.35:mode=forward,format=yuv420p', '-c:v', 'libx264', '-crf', '17',
                '-preset', 'veryfast', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', final],
               check=True)
Image.open(os.path.join(C.FRAMES, f'f_{min(C.THUMB_FRAME, C.N_FRAMES - 1):04d}.png')).convert('RGB').save(
    os.path.join(C.OUT, 'thumb.png'))
print('wrote', final)
