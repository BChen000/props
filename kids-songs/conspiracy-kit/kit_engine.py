"""The video engine of the 3D conspiracy episodes (from ../area-51/make_video.py): narration timeline -> lowpoly-gl frames
-> captions -> one mp4 per scene -> join + mix. An episode's make_video.py makes an Episode and calls main():

  python3 make_video.py narrate                   # the narrator speaks story.py -> build/voice/narration.wav + timeline.json
  python3 make_video.py stills 1.0 12.5 30        # full-size stills at those times -> build/stills/*.png + sheet
  python3 make_video.py render [scene ...]        # render scene files (all, or only the named scenes / indices)
  python3 make_video.py render --part 0/2         # render every other scene (two processes share the work)
  python3 make_audio.py                           # narration with pauses and tail, music, sfx -> build/mix.wav
  python3 make_video.py final                     # join scenes + mix -> build/<name>.mp4 (BT.709, tagged)
  python3 make_video.py all                       # narrate, audio, render, final (assets: python3 build_all.py first)
  python3 make_video.py preview [video.mp4]       # redraws preview.png from the finished video
"""
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
import soundfile as sf
import kitpaths  # noqa: F401

W, H, FPS = 1080, 1920, 30
X264 = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p']


class Ctx:
    def __init__(self, sp):
        self.T = [ln['start'] - sp['start'] for ln in sp['lines']]
        self.E = [ln['end'] - sp['start'] for ln in sp['lines']]
        self.dur = sp['end'] - sp['start']


def speech_env(audio, sr, n_frames):
    if audio.ndim > 1:
        audio = audio.mean(1)
    hop = sr // FPS
    rms = np.array([np.sqrt(np.mean(audio[i * hop:(i + 1) * hop] ** 2)) if i * hop < len(audio) else 0 for i in range(n_frames)])
    rms /= max(np.percentile(rms, 95), 1e-6)
    k = lambda x, n: np.convolve(x, np.ones(n) / n, mode='same')
    fast, slow = k(rms, 3), k(rms, 15)
    return np.clip((fast - slow) * 2.2, 0, 1)


class Episode:
    """name: output file stem; remap: {line index: scene}; pauses: {line index: extra silence (s) before it};
    tail_extra: silence after the last line, for the twist; cut_dip: dip from black at each cut; end_fade: seconds."""

    def __init__(self, here, name, remap=None, pauses=None, tail_extra=0.0, cut_dip=0.12, end_fade=0.7, final_crf=21,
                 cap_hide_tail=0.6):
        self.here, self.name = here, name
        self.build = os.path.join(here, 'build')
        self.voice = os.path.join(self.build, 'voice')
        self.remap = remap or {}
        self.pauses = pauses or {}
        self.tail_extra, self.cut_dip, self.end_fade, self.final_crf = tail_extra, cut_dip, end_fade, final_crf
        self.cap_hide_tail = cap_hide_tail

    # -------------------------------------------------------------- timing
    def timeline(self):
        tl = json.load(open(os.path.join(self.voice, 'timeline.json')))
        shift = 0.0
        for ln in tl['lines']:
            shift += self.pauses.get(ln['i'], 0.0)
            ln['start'] += shift; ln['end'] += shift
            ln['start'] = round(ln['start'], 3); ln['end'] = round(ln['end'], 3)
            if ln['i'] in self.remap:
                ln['scene'] = self.remap[ln['i']]
        tl['duration'] = round(tl['duration'] + shift + self.tail_extra, 3)
        return tl

    def narration_with_pause(self):
        a, sr = sf.read(os.path.join(self.voice, 'narration.wav'))
        tl = json.load(open(os.path.join(self.voice, 'timeline.json')))
        lines = tl['lines']
        pieces, prev = [], 0
        for i in sorted(self.pauses):
            if i <= 0 or i >= len(lines):
                continue
            cut = int(((lines[i - 1]['end'] + lines[i]['start']) / 2) * sr)
            pieces += [a[prev:cut], np.zeros((int(self.pauses[i] * sr),) + a.shape[1:])]
            prev = cut
        pieces += [a[prev:], np.zeros((int(self.tail_extra * sr),) + a.shape[1:])]
        out = np.concatenate(pieces)
        path = os.path.join(self.build, 'narration_paused.wav')
        sf.write(path, out, sr)
        return path, out, sr

    def spans_of(self, tl):
        from storytime_kit import scene_spans
        return scene_spans(tl)

    # -------------------------------------------------------------- frames
    def setup(self):
        import meshkit
        from PIL import Image
        from glr import Renderer
        import shots
        parts = meshkit.load(os.path.join(self.build, 'assets.npz'))
        R = Renderer(W, H)
        R.add_meshes(parts)
        texwh = {}
        for fn in sorted(os.listdir(os.path.join(self.build, 'tex'))):
            name = fn[:-4]
            src = Image.open(os.path.join(self.build, 'tex', fn))
            alpha = src.mode in ('RGBA', 'LA') or (src.mode == 'P' and 'transparency' in src.info)
            im = np.asarray(src.convert('RGBA' if alpha else 'RGB'))      # alpha kept for cut-out textures (tmode 3)
            R.add_texture(name, np.ascontiguousarray(im))
            texwh[name] = (im.shape[1], im.shape[0])
        tl = self.timeline()
        _, audio, sr = self.narration_with_pause()
        n = int(math.ceil(tl['duration'] * FPS))
        shots.GLOBAL.update(R=R, parts=parts, texwh=texwh, env=speech_env(audio, sr, n), tl=tl,
                            spans={s['scene']: s for s in self.spans_of(tl)})
        return R, tl

    def frame(self, R, tl, spans, t, skia_state):
        import shots, post
        from storytime_kit import caption, active_line
        sp = [s for s in spans if s['start'] <= t < s['end']] or [spans[-1]]
        sp = sp[0]
        sc = shots.SCENES[sp['scene']]
        lt = t - sp['start']
        fd = sc['fn'](lt, Ctx(sp), t)
        img = R.render(fd['items'], fd['cam'], fd['lights'], fd['env'], fd.get('adds', []))
        p = dict(fd.get('post', {}))
        fade = 1.0
        if sp['start'] > 0 and lt < self.cut_dip and not sc.get('no_dip'):
            fade = min(fade, 0.25 + 0.75 * lt / self.cut_dip)
        tail = tl['duration'] - t
        if tail < self.end_fade:
            fade = min(fade, max(tail / self.end_fade, 0.0))
        p['fade'] = p.get('fade', 1.0) * fade
        out = post.finish(img, p, int(round(t * FPS)))
        if fd.get('post_fn') is not None:          # a per-frame image effect from the shot (e.g. a hue warp)
            out = fd['post_fn'](out)
        arr, surf = skia_state
        arr[..., :3] = out; arr[..., 3] = 255
        ln = active_line(tl['lines'], t)
        if ln is not None and t < tl['duration'] - self.cap_hide_tail and not fd.get('no_caption'):
            caption(surf.getCanvas(), ln['text'], fd.get('cap_y', sc.get('cap_y', 1420)), t - ln['start'] + 0.05)
        return arr

    def stills(self, times):
        import skia
        from PIL import Image
        R, tl = self.setup()
        spans = self.spans_of(tl)
        os.makedirs(os.path.join(self.build, 'stills'), exist_ok=True)
        arr = np.zeros((H, W, 4), np.uint8); surf = skia.Surface(arr)
        ims = []
        for t in times:
            t0 = time.time()
            a = self.frame(R, tl, spans, t, (arr, surf))
            im = Image.fromarray(a[..., :3].copy())
            im.save(os.path.join(self.build, 'stills', f'{t:06.2f}.png'))
            ims.append(im)
            print(f'{t:6.2f}s  {time.time() - t0:.2f}s/frame', flush=True)
        cols = min(len(ims), 5)
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 324, rows * 576), (20, 20, 24))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((324, 576), Image.LANCZOS), ((i % cols) * 324, (i // cols) * 576))
        sheet.save(os.path.join(self.build, 'stills_sheet.png'))

    def scene_times(self, per=1):
        """Mid-points (and with per=3 also near the start and end) of every scene: handy for stills."""
        tl = self.timeline()
        out = []
        for s in self.spans_of(tl):
            if per == 1:
                out.append((s['start'] + s['end']) / 2)
            else:
                out += [s['start'] + 0.25, (s['start'] + s['end']) / 2, s['end'] - 0.15]
        return out

    def render(self, only=None, part=None):
        import skia
        R, tl = self.setup()
        spans = self.spans_of(tl)
        out_dir = os.path.join(self.build, 'scenes'); os.makedirs(out_dir, exist_ok=True)
        arr = np.zeros((H, W, 4), np.uint8); surf = skia.Surface(arr)
        files = []
        for k, sp in enumerate(spans):
            f0, f1 = int(round(sp['start'] * FPS)), int(round(sp['end'] * FPS))
            fn = os.path.join(out_dir, f's{k:02d}.mp4'); files.append(fn)
            if only and sp['scene'] not in only and str(k) not in only:
                continue
            if part is not None and k % part[1] != part[0]:
                continue
            if not only and os.path.exists(fn):
                continue
            tmp = os.path.join(out_dir, f's{k:02d}.tmp.mp4')
            cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-'] + X264 + [tmp]
            pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            t0 = time.time()
            for f in range(f0, f1):
                a = self.frame(R, tl, spans, f / FPS, (arr, surf))
                pr.stdin.write(a.tobytes())
            pr.stdin.close()
            if pr.wait() == 0:
                os.replace(tmp, fn)
            print(f'scene {k:2d} {sp["scene"]:8s} {f1 - f0:4d} frames  {time.time() - t0:6.1f}s', flush=True)
        with open(os.path.join(out_dir, 'list.txt'), 'w') as fh:
            for fn in files:
                fh.write(f"file '{os.path.basename(fn)}'\n")

    def preview(self, video=None):
        """preview.png (720x1280): one frame from the middle of each scene of the finished video, plus the ending."""
        from PIL import Image
        video = video or os.path.join(self.build, self.name + '.mp4')
        tl = self.timeline()
        ts = [(s['start'] + s['end']) / 2 for s in self.spans_of(tl)] + [tl['duration'] - 2.0, tl['duration'] - 1.0]
        sheet = Image.new('RGB', (720, 1280), (14, 14, 18))
        for i, t in enumerate(ts[:16]):
            raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', '-f', 'rawvideo',
                                  '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
            im = Image.frombuffer('RGB', (W, H), raw).resize((180, 320), Image.LANCZOS)
            sheet.paste(im, ((i % 4) * 180, (i // 4) * 320))
        sheet.save(os.path.join(self.here, 'preview.png'), optimize=True)
        print('wrote preview.png')

    def narrate(self):
        from narrate import narrate
        import story
        os.makedirs(self.voice, exist_ok=True)
        return narrate(story.STORY, self.voice)

    def final(self):
        """Join the scene files, add the mix, and convert the untagged BT.601 picture to tagged BT.709 for YouTube."""
        sc = os.path.join(self.build, 'scenes')
        joined = os.path.join(sc, 'joined.mp4')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', os.path.join(sc, 'list.txt'),
                        '-c', 'copy', joined], check=True)
        out = os.path.join(self.build, self.name + '.mp4')
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', joined, '-i', os.path.join(self.build, 'mix.wav'), '-map', '0:v', '-map', '1:a',
                        '-vf', 'scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=tv:out_range=tv,format=yuv420p',
                        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', str(self.final_crf), '-profile:v', 'high', '-level', '4.2',
                        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
                        '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest', '-movflags', '+faststart', out], check=True)
        print('wrote', out)
        return out

    def main(self, argv):
        cmd = argv[1] if len(argv) > 1 else 'render'
        if cmd == 'stills':
            if len(argv) > 2 and argv[2] == 'scenes':
                self.stills(self.scene_times(int(argv[3]) if len(argv) > 3 else 1))
            else:
                self.stills([float(v) for v in argv[2:]])
        elif cmd == 'render':
            args = argv[2:]
            part = None
            if '--part' in args:
                i = args.index('--part'); a, b = args[i + 1].split('/'); part = (int(a), int(b)); args = args[:i] + args[i + 2:]
            self.render(args or None, part)
        elif cmd == 'final':
            self.final()
        elif cmd == 'narrate':
            self.narrate()
        elif cmd == 'preview':
            self.preview(argv[2] if len(argv) > 2 else None)
        elif cmd == 'times':
            for s in self.spans_of(self.timeline()):
                print(f"{s['scene']:10s} {s['start']:7.2f} {s['end']:7.2f}  " + ' | '.join(ln['text'] for ln in s['lines']))
        elif cmd == 'all':
            if not os.path.exists(os.path.join(self.voice, 'timeline.json')):
                self.narrate()
            subprocess.run([sys.executable, os.path.join(self.here, 'make_audio.py')], check=True)
            self.render()
            self.final()
