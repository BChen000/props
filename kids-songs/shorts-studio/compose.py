"""shorts-studio compositor: a pre-rendered room, outlined character sprites, an optional full-frame overlay, a camera
move, the captions and the hook card -> one H.264 file per shot (1080x1920, 30 fps).

Each room is scaled up 1.22x so the camera can push, pan, tilt, shake or whip without showing an edge. Characters follow
the camera's zoom around the frame centre and move 1.35x its pan for depth, and bob gently unless their sprite name
has "wax" or "stare" in it. Reflections are drawn into the room's mirror rectangle (<room>.json), darkened and tinted
red. Captions are DejaVu Sans Bold 80 px in white with a 9 px black outline, wrapped to two balanced lines when wide.

Used by make_video.py: render() writes the shot files, stills() draws the middle frame of every shot on one sheet.
"""
import json
import math
import os
import subprocess

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

import studio

# --------------------------------------------------------------------------- settings
W, H, FPS = 1080, 1920, 30
OVERSCAN = 1.22                   # rooms are scaled up this much, so camera moves never show an edge
PAN = .8                          # the room moves this fraction of a camera move's dx / dy...
PARALLAX = 1.35                   # ...and the characters this multiple of it
BASE_ZOOM = 1.04                  # every move's zoom starts here; characters are drawn at zoom / BASE_ZOOM
BOB_SPEED, BOB_PHASE, BOB_PX = 3.2, 1.3, 10    # idle bob: |sin(t * speed + k * phase)| * px upwards
NO_BOB = ('wax', 'stare')         # sprites with these in their name stand still
OV_ZOOM, OV_PAN = .04, .5         # overlays push in 4 % over the shot and move half as much as the room
CAP_SIZE, CAP_STROKE, CAP_Y = 80, 9, 1120      # caption font size, outline, default centre y (layout 'capy' overrides)
CAP_WRAP = W - 120                # captions wider than this wrap to two lines
CAP_HALF, CAP_STEP = 48, 96       # two-line captions: first line CAP_HALF above centre, then CAP_STEP down
TITLE_SIZES = (62, 44)            # hook card: white line, yellow line
TITLE_BOX = (110, 290, 30, 80)    # card top, bottom, corner radius, side padding
TITLE_Y = (170, 245)
TITLE_COLORS = ((10, 10, 14), 215, (255, 255, 255), (255, 210, 60))   # card, card alpha, line 1, line 2
TITLE_HOLD, TITLE_END, TITLE_FADE = 3.1, 3.6, .5   # the card is on until 3.1 s and fades out by 3.6 s
MIRROR_DIM, MIRROR_TINT, MIRROR_MIX, MIRROR_ALPHA = .72, (90, 20, 30), .18, .92
SPRITE_W = 600 / 1000             # sprite width per unit of height (sprites are 600x1000)
X264 = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p']

_cache, _fonts = {}, {}


def font(size):
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(studio.font_path('DejaVuSans-Bold.ttf'), size)
    return _fonts[size]


def img(p):
    if p not in _cache:
        _cache[p] = Image.open(p).convert('RGBA')
    return _cache[p]


def sprite(spr_dir, name, h, flip, rot=0):
    k = (spr_dir, name, h, flip, rot)
    if k not in _cache:
        s = img(os.path.join(spr_dir, f'{name}.png'))
        s = s.resize((int(600 * h / 1000), int(h)), Image.LANCZOS)
        if flip:
            s = s.transpose(Image.FLIP_LEFT_RIGHT)
        if rot:
            s = s.rotate(rot, expand=True, resample=Image.BICUBIC)
        _cache[k] = s
    return _cache[k]


def ease(t):
    return t * t * (3 - 2 * t)


def cam(move, t):
    """Camera at shot progress t (0..1) -> zoom, dx, dy, roll in degrees."""
    e = ease(t)
    z, dx, dy, rot = BASE_ZOOM, 0, 0, 0
    if move == 'push':
        z = 1.04 + .08 * e
    elif move == 'push_fast':
        z = 1.04 + .16 * e
    elif move == 'push_slow':
        z = 1.04 + .05 * e
    elif move == 'pan_r':
        dx = -40 + 80 * e
        z = 1.08
    elif move == 'pan_l':
        dx = 40 - 80 * e
        z = 1.08
    elif move == 'tilt_up':
        dy = -50 + 100 * e
        z = 1.08
    elif move == 'shake':
        z = 1.07 + .03 * e
        dx = 9 * math.sin(t * 61)
        dy = 7 * math.sin(t * 47)
        rot = .4 * math.sin(t * 13)
    elif move == 'whip':
        dx = 120 * (1 - e) ** 3
        z = 1.06
        rot = 1.5 * (1 - e) ** 3
    return z, dx, dy, rot


MOVES = ('push', 'push_slow', 'push_fast', 'pan_l', 'pan_r', 'tilt_up', 'shake', 'whip')


def place(frame, s, cx, feet, par, z, dx, dy, bob):
    x = W / 2 + (cx - W / 2) * z + dx * par
    y = H / 2 + (feet - H / 2) * z + dy * par + bob
    sw, sh = int(s.width * z), int(s.height * z)
    s2 = s.resize((sw, sh), Image.BILINEAR) if abs(z - 1) > .002 else s
    frame.alpha_composite(s2, (int(x - sw / 2), int(y - sh)))


def caption(d, txt, capy=CAP_Y):
    w = d.textlength(txt, font=font(CAP_SIZE))
    if w > CAP_WRAP:
        parts = txt.split()
        best = None
        for k in range(1, len(parts)):
            a, b = ' '.join(parts[:k]), ' '.join(parts[k:])
            m = max(d.textlength(a, font=font(CAP_SIZE)), d.textlength(b, font=font(CAP_SIZE)))
            if best is None or m < best[0]:
                best = (m, a, b)
        lines = [best[1], best[2]]
    else:
        lines = [txt]
    y = capy - (len(lines) - 1) * CAP_HALF
    for line in lines:
        d.text((W / 2, y), line, font=font(CAP_SIZE), fill='white', anchor='mm', stroke_width=CAP_STROKE, stroke_fill='black')
        y += CAP_STEP


def title_card(frame, title, t):
    if t > TITLE_END:
        return
    a = 1.0 if t < TITLE_HOLD else max(0, (TITLE_END - t) / TITLE_FADE)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    t1, t2 = title
    f1, f2 = font(TITLE_SIZES[0]), font(TITLE_SIZES[1])
    top, bottom, radius, pad = TITLE_BOX
    card, card_a, c1, c2 = TITLE_COLORS
    w = max(d.textlength(t1, font=f1), d.textlength(t2, font=f2)) + pad
    d.rounded_rectangle(((W - w) / 2, top, (W + w) / 2, bottom), radius, fill=(*card, int(card_a * a)))
    d.text((W / 2, TITLE_Y[0]), t1, font=f1, fill=(*c1, int(255 * a)), anchor='mm')
    d.text((W / 2, TITLE_Y[1]), t2, font=f2, fill=(*c2, int(255 * a)), anchor='mm')
    frame.alpha_composite(ov)


def setup(L, set_dir, spr_dir, ov_dir):
    """Everything a shot's frames share: the scaled room (with reflections drawn in) and the overlay."""
    bg = img(os.path.join(set_dir, f"{L['bg']}.png")).convert('RGB')
    if L.get('gain'):
        bg = ImageEnhance.Brightness(bg).enhance(L['gain'])
    if L.get('dim'):
        bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(6))).enhance(L['dim'])
    bgW, bgH = int(W * OVERSCAN), int(H * OVERSCAN)
    bgb = bg.resize((bgW, bgH), Image.LANCZOS)
    ovl = img(os.path.join(ov_dir, f"{L['overlay']}.png")) if L.get('overlay') else None
    if L.get('mirror'):
        r = json.load(open(os.path.join(set_dir, f"{L['bg']}.json")))
        mir = (r['x0'] * W, r['y0'] * H, r['x1'] * W, r['y1'] * H)
        mw, mh = int(mir[2] - mir[0]), int(mir[3] - mir[1])
        layer = Image.new('RGBA', (mw, mh), (0, 0, 0, 0))
        for name, fx, fy, fh, flip in L['mirror']:
            s = sprite(spr_dir, name, fh * mh, flip)
            layer.alpha_composite(s, (int(fx * mw - s.width / 2), int(fy * mh - s.height)))
        r_, g_, b_, a_ = layer.split()
        rgb = ImageEnhance.Brightness(Image.merge('RGB', (r_, g_, b_))).enhance(MIRROR_DIM)
        rgb = Image.blend(rgb, Image.new('RGB', rgb.size, MIRROR_TINT), MIRROR_MIX)
        mlayer = Image.merge('RGBA', (*rgb.split(), a_))
        mlayer.putalpha(Image.eval(a_, lambda v: int(v * MIRROR_ALPHA)))
        canvas_m = Image.new('RGBA', bg.size, (0, 0, 0, 0))
        sc = bg.width / W
        ml = mlayer.resize((int(mw * sc), int(mh * sc)))
        canvas_m.alpha_composite(ml, (int(mir[0] * sc), int(mir[1] * sc)))
        bg2 = bg.convert('RGBA')
        bg2.alpha_composite(canvas_m)
        bgb = bg2.convert('RGB').resize((bgW, bgH), Image.LANCZOS)
    return dict(bgb=bgb, bgW=bgW, bgH=bgH, ovl=ovl)


def frame(ctx, L, caps, title, spr_dir, f, nf, n0):
    """Frame f (of nf) of a shot that starts at video frame n0 -> RGBA image."""
    bgb, bgW, bgH, ovl = ctx['bgb'], ctx['bgW'], ctx['bgH'], ctx['ovl']
    t = f / max(1, nf - 1)
    gt = (n0 + f) / FPS
    lt = f / FPS
    z, dx, dy, rot = cam(L['move'], t)
    cx = bgW / 2 - dx * PAN * OVERSCAN
    cy = bgH / 2 - dy * PAN * OVERSCAN
    box = (cx - W / (2 * z) * OVERSCAN, cy - H / (2 * z) * OVERSCAN, cx + W / (2 * z) * OVERSCAN, cy + H / (2 * z) * OVERSCAN)
    im = bgb.crop(tuple(int(v) for v in box)).resize((W, H), Image.BILINEAR)
    if rot:
        im = im.rotate(rot, resample=Image.BILINEAR, expand=False, fillcolor=(0, 0, 0))
    im = im.convert('RGBA')
    for k, ch in enumerate(L['chars']):
        name, x, y, h, flip = ch[:5]
        srot = ch[5] if len(ch) > 5 else 0
        bob = 0 if any(s in name for s in NO_BOB) else -abs(math.sin(lt * BOB_SPEED + k * BOB_PHASE)) * BOB_PX
        place(im, sprite(spr_dir, name, h, flip, srot), x, y, PARALLAX, z / BASE_ZOOM, dx, dy, bob)
    if ovl is not None:
        oz = 1 + OV_ZOOM * ease(t)
        o = ovl.resize((int(W * oz), int(H * oz)), Image.BILINEAR)
        im.alpha_composite(o, (int((W - o.width) / 2 + dx * OV_PAN), int((H - o.height) / 2 + dy * OV_PAN)))
    cur = None
    for ct, txt in caps:
        if lt >= ct:
            cur = txt
    if cur:
        caption(ImageDraw.Draw(im), cur, L.get('capy', CAP_Y))
    title_card(im, title, gt)
    return im


def spans(shots):
    """Video frame range [n0, n1) of every shot, from the voice's shot lengths."""
    g = [0]
    for s in shots:
        g.append(g[-1] + s['dur'])
    return [(round(g[i] * FPS), round(g[i + 1] * FPS)) for i in range(len(shots))]


def check(layout, shots, set_dir, spr_dir, ov_dir):
    """Fail early, with every problem listed, if the layout names a shot, room, sprite, overlay or move that isn't there."""
    bad = []
    for s in shots:
        L = layout.get(s['key'])
        if L is None:
            bad.append(f"shot '{s['key']}' has no layout entry")
            continue
        need = [os.path.join(set_dir, f"{L['bg']}.png")]
        need += [os.path.join(spr_dir, f'{c[0]}.png') for c in L['chars'] + L.get('mirror', [])]
        if L.get('mirror'):
            need.append(os.path.join(set_dir, f"{L['bg']}.json"))
        if L.get('overlay'):
            need.append(os.path.join(ov_dir or '?', f"{L['overlay']}.png"))
        bad += [f"shot '{s['key']}': {p} not found" for p in need if not os.path.exists(p)]
        if L['move'] not in MOVES:
            bad.append(f"shot '{s['key']}': unknown move '{L['move']}' (one of {', '.join(MOVES)})")
    if bad:
        raise SystemExit('layout problems:\n  ' + '\n  '.join(bad))


def render(title, layout, shots, set_dir, spr_dir, ov_dir, out_dir, only=None):
    """Encode every shot (or the 0-based indices in only) -> out_dir/s00.mp4, s01.mp4, ..."""
    check(layout, shots, set_dir, spr_dir, ov_dir)
    os.makedirs(out_dir, exist_ok=True)
    sp = spans(shots)
    for i in (only if only is not None else range(len(shots))):
        sh = shots[i]
        L = layout[sh['key']]
        n0, n1 = sp[i]
        nf = n1 - n0
        ctx = setup(L, set_dir, spr_dir, ov_dir)
        tmp = os.path.join(out_dir, f's{i:02d}.tmp.mp4')
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                              '-r', str(FPS), '-i', '-', *X264, tmp], stdin=subprocess.PIPE)
        for f in range(nf):
            p.stdin.write(frame(ctx, L, sh['caps'], title, spr_dir, f, nf, n0).convert('RGB').tobytes())
        p.stdin.close()
        p.wait()
        if p.returncode != 0:
            raise SystemExit(f'ffmpeg failed on shot {i}')
        os.replace(tmp, os.path.join(out_dir, f's{i:02d}.mp4'))
        print('shot', i, sh['key'], nf, flush=True)


def stills(title, layout, shots, set_dir, spr_dir, ov_dir, cols=4, cell_w=180):
    """The middle frame of every shot, labelled with its index and key -> a PIL contact sheet."""
    check(layout, shots, set_dir, spr_dir, ov_dir)
    items = []
    for i, ((n0, n1), sh) in enumerate(zip(spans(shots), shots)):
        L = layout[sh['key']]
        nf = n1 - n0
        im = frame(setup(L, set_dir, spr_dir, ov_dir), L, sh['caps'], title, spr_dir, nf // 2, nf, n0)
        items.append((f"{i} {sh['key']}", im.convert('RGB')))
    return studio.contact_sheet(items, cols, cell_w)
