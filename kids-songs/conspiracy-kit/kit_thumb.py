"""Thumbnail helper for the 3D conspiracy episodes: renders chosen moments at full size with less grain and no glitch,
and writes build/thumb_<k>.png plus a side-by-side build/thumb_sheet.png. Used by each episode's thumb.py."""
import os
import numpy as np
from PIL import Image


class Thumbs:
    def __init__(self):
        import make_video as mv
        import shots, post
        self.mv, self.shots, self.post = mv, shots, post
        self.R, self.tl = mv.setup()
        self.spans = {s['scene']: s for s in mv.spans_of(self.tl)}

    def dur(self, scene):
        sp = self.spans[scene]
        return sp['end'] - sp['start']

    def ctx(self, scene):
        return self.mv.Ctx(self.spans[scene])

    def shot(self, scene, lt, post_over=None, camera=None):
        sp = self.spans[scene]
        fd = self.shots.SCENES[scene]['fn'](lt, self.mv.Ctx(sp), sp['start'] + lt)
        if camera is not None:
            fd['cam'] = camera
        img = self.R.render(fd['items'], fd['cam'], fd['lights'], fd['env'], fd.get('adds', []))
        p = dict(fd.get('post', {})); p.update(post_over or {}); p['grain'] = 0.012; p['glitch'] = 0
        return self.post.finish(img, p, 0)

    def save(self, variants):
        B = self.mv.BUILD
        for k, im in variants.items():
            Image.fromarray(np.asarray(im)).save(os.path.join(B, f'thumb_{k}.png'))
        sheet = Image.new('RGB', (360 * len(variants), 640))
        for i, k in enumerate(variants):
            sheet.paste(Image.open(os.path.join(B, f'thumb_{k}.png')).resize((360, 640)), (i * 360, 0))
        sheet.save(os.path.join(B, 'thumb_sheet.png'))
        print('ok')
