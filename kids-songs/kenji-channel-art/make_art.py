"""make_art: the Story Time with Kenji channel art, in the look of the Dec 2026 ball-head Shorts: Kenji drawn flat
with heavy outlines (kenji.py) over a Blender library (library.py), and the name in the captions' Montserrat ExtraBold.

  python library.py         the Blender plates, once (out/plates; ~25 min on 2 cores, see README)
  python make_art.py        out/avatar.png        Kenji with his book, for the profile picture (800 x 800)
                            out/avatar_logo.png   the logo: Kenji peeking over his book on a plain disc (800 x 800)
                            out/banner.png        2560 x 1440
                            out/banner_check.png  the banner with YouTube's crops marked, and the avatars as circles
  python make_art.py --preview     also writes preview.png (the README image)
  python make_art.py --title "Fedora|Fables" --tag fedora      another name on the banner (out/banner_fedora.png)
"""
import math
import os
import sys

import cv2
import numpy as np
import skia

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kenji as K  # noqa: E402
import layout as LY  # noqa: E402
import stage  # noqa: E402  (the kit's caption fonts; kenji.py put it on the path)

OUT = os.environ.get('KENJI_OUT', os.path.join(HERE, 'out'))
PLATES = os.path.join(OUT, 'plates')

# --------------------------------------------------------------------------- settings
TITLE = ('Story Time', 'with Kenji')     # the banner's two lines; --title "Fedora|Fables" changes them
TITLE_COL = ('#FFFFFF', '#FFC94A')       # white, then the warm gold of the book's glow
TITLE_SIZE = (190, 165)                  # px on the 2560-wide banner, at most
TITLE_MAX_W = 1000                       # px: a longer line shrinks to fit (the safe area ends at x = 2053)
TITLE_AT = (1452, 720)                   # centre of the two lines (inside the 1546 x 423 safe area)
TITLE_GAP = 0.98                         # line spacing, in line-1 sizes
STROKE = 0.17                            # black outline, as a fraction of the size (the captions' 11 px at 66)
SHADOW = (0.03, 0.05, 0.06, 150)         # soft drop shadow: dx, dy, blur (fractions of the size), alpha
BEHIND_TITLE = 0.42                      # how much the shelves darken behind the name
EXPR = 'smug'                            # Kenji's knowing look (eyes on the viewer)
GAZE = (0.0, 0.0)
GLOW = dict(col=(255, 196, 110), amt=0.4, room=4.5, pages=0.4)   # the book's light: colour, on the room (and its
                                                                  # radius in book half-widths), on the pages
SPARKS = 8                               # little stars rising beside the book
LOGO_BG = ('#1E5566', '#123742')         # the logo disc: centre, edge
LOGO = dict(book_tilt=80.0, hat_turn=8.0, hat_tilt=-10.0, hat_nod=-6.0, hat_scale=0.135, hat_drop=0.7,
            outline=0.016, ring='#E8B850', ring_w=0.035, eye=(0.0, -1.3, 0.38), target=(0.0, 0.0, 0.08), fov=24.0)
SHADOW_UNDER = dict(r=(0.32, 0.2), dark=0.45, blur=0.012)   # Kenji's contact shadow (m), strength, blur (frame w)


def plate(key):
    w, h = LY.CAMS[key]['size']
    img = cv2.imread(os.path.join(PLATES, key + '.png'), cv2.IMREAD_COLOR)
    if img is None:
        sys.exit(f'no plate {key}: run python library.py first')
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    if img.shape[:2] != (h, w):                 # a draft plate (PLATE_SCALE < 1): blown up to size
        img = cv2.resize(img, (w, h), interpolation=cv2.INTER_CUBIC)
    return img


def face_yaw(at, eye):
    return math.atan2(eye[0] - at[0], -(eye[1] - at[1]))


def kenji_layer(key, w=None, h=None, **kw):
    """Kenji drawn from plate `key`'s camera, standing where layout.KENJI puts him."""
    cam = LY.CAMS[key]
    w, h = w or cam['size'][0], h or cam['size'][1]
    lib = K.make_lib(w, h)
    k = LY.KENJI[key]
    yaw = face_yaw(k['at'], cam['eye']) if k.get('yaw') is None else math.radians(k['yaw'])
    kw.setdefault('expr', EXPR)
    kw.setdefault('gaze', GAZE)
    items, an = K.pose(lib, at=k['at'], yaw=yaw, **kw)
    rgb, alpha = K.draw(lib, items, cam)
    return rgb, alpha, an, cam


def contact_shadow(img, cam, at):
    h, w = img.shape[:2]
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    rx, ry = SHADOW_UNDER['r']
    pts = np.c_[at[0] + rx * np.cos(a), at[1] + ry * np.sin(a), np.full(len(a), 0.02)]
    uv, _ = K.project(cam, pts, w, h)
    m = np.zeros((h, w), np.float32)
    cv2.fillPoly(m, [np.round(uv).astype(np.int32)], 1.0, lineType=cv2.LINE_AA)
    k = int(SHADOW_UNDER['blur'] * w) | 1
    m = cv2.GaussianBlur(m, (k, k), 0)
    return (img.astype(np.float32) * (1 - SHADOW_UNDER['dark'] * m[..., None])).astype(np.uint8)


def book_px(cam, an, w, h):
    """The open pages' centre on screen and the book's half-width there (px)."""
    M = an['book_M']
    c = np.asarray(an['book'], float) + M[:3, 2] * 0.03
    edge = c + M[:3, 0] * K.BOOK['w'] / 2
    uv, _ = K.project(cam, np.array([c, edge]), w, h)
    return uv[0], max(4.0, float(np.hypot(*(uv[1] - uv[0]))))


def glow(img, c, R, amt, col=GLOW['col'], lift=0.25):
    """A warm radial glow, screen-blended (it lights what it falls on without hiding it)."""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.exp(-(((x - c[0]) / (R * 1.15)) ** 2 + ((y - c[1] + R * lift) / R) ** 2)) * amt
    f = img.astype(np.float32) / 255.0
    f = 1 - (1 - f) * (1 - g[..., None] * (np.array(col, np.float32) / 255.0))
    return (f * 255).clip(0, 255).astype(np.uint8)


def underlight(img, alpha, c, bw, amt=0.3, col=GLOW['col']):
    """The book lights Kenji from below: warm on his chin and the underside of his head, nowhere else."""
    h, w = img.shape[:2]
    y = np.arange(h, dtype=np.float32)[:, None]
    g = np.exp(-((y - (c[1] - bw * 1.4)) / (bw * 1.9)) ** 2) * (y < c[1])
    x = np.arange(w, dtype=np.float32)[None, :]
    g = g * np.exp(-((x - c[0]) / (bw * 2.6)) ** 2)
    m = (alpha * g * amt)[..., None]
    f = img.astype(np.float32) / 255.0
    f = 1 - (1 - f) * (1 - m * (np.array(col, np.float32) / 255.0))
    return (f * 255).clip(0, 255).astype(np.uint8)


def sparks(img, c, bw, n=None, seed=3):
    """Little four-point stars beside the book, rising off the pages (never over the face)."""
    n = SPARKS if n is None else n
    h, w = img.shape[:2]
    rgba = np.dstack([img, np.full((h, w), 255, np.uint8)])
    surf = skia.Surface(rgba)
    cv = surf.getCanvas()
    rng = np.random.default_rng(seed)
    for i in range(n):
        side = 1 if i % 2 else -1
        x = c[0] + side * bw * rng.uniform(1.15, 2.0)
        y = c[1] - bw * rng.uniform(-0.1, 1.5)
        s = bw * rng.uniform(0.07, 0.16)
        a = int(rng.uniform(170, 255))
        halo = skia.Paint(AntiAlias=True, Color=skia.Color(255, 210, 130, a // 3),
                          MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, s * 0.8))
        cv.drawCircle(x, y, s * 1.1, halo)
        p = skia.Path()
        k = 0.2
        p.moveTo(x, y - s)
        p.quadTo(x + s * k, y - s * k, x + s, y)
        p.quadTo(x + s * k, y + s * k, x, y + s)
        p.quadTo(x - s * k, y + s * k, x - s, y)
        p.quadTo(x - s * k, y - s * k, x, y - s)
        cv.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.Color(255, 244, 210, a)))
    return rgba[..., :3].copy()


def lit_kenji(img, key, **kw):
    """Kenji over a plate, with his contact shadow, the book's glow on the room, on him and on its pages, and sparks."""
    rgb, alpha, an, cam = kenji_layer(key, **kw)
    h, w = img.shape[:2]
    c, bw = book_px(cam, an, w, h)
    if key == 'banner':
        img = contact_shadow(img, cam, LY.KENJI[key]['at'])
    img = glow(img, c, bw * GLOW['room'], GLOW['amt'])
    img = K.over(img, rgb, alpha)
    img = underlight(img, alpha, c, bw)
    img = glow(img, c, bw * 1.25, GLOW['pages'], lift=0.0)
    return sparks(img, c, bw), (c, bw)


def title(img, lines=None, at=TITLE_AT, sizes=TITLE_SIZE, cols=TITLE_COL, gap=TITLE_GAP, darken=BEHIND_TITLE):
    """The channel name in the cut-out look's caption style: white Montserrat ExtraBold with a heavy black outline
    and a soft shadow; the second line in gold. The shelves behind it are darkened a little so it reads."""
    lines = lines or TITLE
    h, w = img.shape[:2]
    tf = stage._typeface(800)
    sizes = [min(s, s * TITLE_MAX_W / max(1.0, skia.Font(tf, s).measureText(t))) for s, t in zip(sizes, lines)]
    fonts = [skia.Font(tf, s) for s in sizes]
    widths = [f.measureText(t) for f, t in zip(fonts, lines)]
    y0 = at[1] - (sizes[0] * gap) / 2
    base = [y0 + sizes[0] * 0.36, y0 + sizes[0] * gap + sizes[1] * 0.36]
    if darken > 0:
        m = np.zeros((h, w), np.float32)
        bw, bh = max(widths) * 0.62, sizes[0] * 1.25
        cv2.ellipse(m, (int(at[0]), int(at[1])), (int(bw), int(bh)), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), sizes[0] * 0.5)
        img = (img.astype(np.float32) * (1 - darken * m[..., None])).astype(np.uint8)
    rgba = np.dstack([img, np.full((h, w), 255, np.uint8)])
    surf = skia.Surface(rgba)
    c = surf.getCanvas()
    if not lines[1]:
        base = [at[1] + sizes[0] * 0.36, base[1]]
    for f, t, tw, yb, s, col in zip(fonts, lines, widths, base, sizes, cols):
        if not t:
            continue
        x = at[0] - tw / 2
        dx, dy, bl, al = SHADOW
        sh = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, al), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=STROKE * s * 1.5, StrokeJoin=skia.Paint.kRound_Join,
                        MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, bl * s))
        c.drawString(t, x + dx * s, yb + dy * s, f, sh)
        st = skia.Paint(AntiAlias=True, Color=skia.Color(0, 0, 0, 255), Style=skia.Paint.kStroke_Style,
                        StrokeWidth=STROKE * s, StrokeJoin=skia.Paint.kRound_Join)
        c.drawString(t, x, yb, f, st)
        r, g, b = (int(col[i:i + 2], 16) for i in (1, 3, 5))
        c.drawString(t, x, yb, f, skia.Paint(AntiAlias=True, Color=skia.Color(r, g, b, 255)))
    return rgba[..., :3].copy()


# --------------------------------------------------------------------------- the pieces
def banner():
    img, _ = lit_kenji(plate('banner'), 'banner')
    return title(img)


def avatar():
    """Kenji close up, holding his glowing book, the fire and the shelves soft behind him."""
    img, _ = lit_kenji(plate('avatar'), 'avatar')
    return cv2.resize(img, (LY.AVATAR, LY.AVATAR), interpolation=cv2.INTER_AREA)


def logo():
    """The logo: Kenji's fedora on an open storybook, outlined like a sticker, on a teal disc with a gold ring."""
    import people
    from geo import T, S as Sc, Rx, Ry, Rz, chain
    S = 1200
    lib = K.make_lib(S, S)
    cam = dict(eye=LOGO['eye'], target=LOGO['target'], fov=LOGO['fov'])
    M = chain(T(0, 0, 0), Rx(math.radians(LOGO['book_tilt'])))
    items = K.book(lib, M)
    top = (M @ np.array([0.0, K.BOOK['h'] / 2 + 0.006, 0.0, 1.0]))[:3]
    H = chain(T(*top), Rz(math.radians(LOGO['hat_turn'])), Ry(math.radians(LOGO['hat_tilt'])),
              Rx(math.radians(LOGO['hat_nod'])), Sc(LOGO['hat_scale']), T(0, 0, -LOGO['hat_drop']))
    for i, (mk, col, ex) in enumerate(lib.hat('fedora', K.LOOK['hat_col'], K.LOOK['hat_trim'])):
        mm = dict(tint=people._rgb(col), ink=people.INK_W * 1.2, edges=1.0)
        mm.update(ex)
        items.append((mk, H, mm))
    rgb, alpha = K.draw(lib, items, cam)
    # sticker outline: a thick black edge round the whole mark
    k = int(S * LOGO['outline']) | 1
    ring = cv2.dilate((alpha > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    ring = cv2.GaussianBlur(ring.astype(np.float32), (5, 5), 0)
    y, x = np.mgrid[0:S, 0:S].astype(np.float32)
    r = np.hypot(x - S / 2, y - S / 2) / (S / 2)
    a, b = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) for c in LOGO_BG)
    bg = (a + (b - a) * np.clip(r, 0, 1)[..., None] ** 1.5)
    gold = np.array([int(LOGO['ring'][i:i + 2], 16) for i in (1, 3, 5)], np.float32)
    rw = LOGO['ring_w']
    band = np.clip((r - (1 - rw - 0.02)) / 0.006, 0, 1) * np.clip((0.985 - r) / 0.006, 0, 1)
    bg = bg * (1 - band[..., None]) + gold * band[..., None]
    img = bg.astype(np.uint8)
    img = glow(img, (S / 2, S * 0.52), S * 0.3, 0.35)
    img = K.over(img, np.zeros_like(rgb), ring)
    img = K.over(img, rgb, alpha)
    uv, _ = K.project(cam, np.array([(M @ np.array([0, 0, 0.03, 1.0]))[:3],
                                     (M @ np.array([K.BOOK['w'] / 2, 0, 0.03, 1.0]))[:3]]), S, S)
    c, bw = uv[0], float(np.hypot(*(uv[1] - uv[0])))
    img = glow(img, c, bw * 1.1, 0.3, lift=0.0)
    img = sparks(img, (c[0], c[1] - bw * 0.2), bw * 0.75, n=6, seed=5)
    return cv2.resize(img, (LY.AVATAR, LY.AVATAR), interpolation=cv2.INTER_AREA)


def circle(img, d):
    """The avatar as YouTube shows it: a circle d px across."""
    s = cv2.resize(img, (d, d), interpolation=cv2.INTER_AREA)
    m = np.zeros((d, d), np.float32)
    cv2.circle(m, (d // 2, d // 2), d // 2, 1.0, -1, cv2.LINE_AA)
    return s, m


def check(ban, avs):
    """The banner with the TV frame, the desktop strip and the all-devices safe area marked, the avatars as circles."""
    img = ban.copy()
    W, H = LY.BANNER
    dw, dh = LY.DESKTOP
    sw, sh = LY.SAFE
    dim = img.astype(np.float32)
    y0, y1 = (H - dh) // 2, (H + dh) // 2
    dim[:y0] *= 0.45
    dim[y1:] *= 0.45
    img = dim.astype(np.uint8)
    cv2.rectangle(img, (0, y0), (W - 1, y1), (80, 200, 255), 4)
    cv2.rectangle(img, ((W - sw) // 2, y0), ((W + sw) // 2, y1), (255, 230, 80), 4)
    for (txt, xy) in (('TV: all of it', (30, 70)), ('desktop: 2560 x 423', (30, y0 - 20)),
                      ('every device: 1546 x 423', ((W - sw) // 2 + 10, y1 + 60))):
        cv2.putText(img, txt, xy, cv2.FONT_HERSHEY_SIMPLEX, 1.6, (255, 255, 255), 4, cv2.LINE_AA)
    x = 30
    for av in avs:
        for d in (240, 98, 48):
            s, m = circle(av, d)
            yb = H - d - 40
            sub = img[yb:yb + d, x:x + d].astype(np.float32)
            img[yb:yb + d, x:x + d] = (sub * (1 - m[..., None]) + s * m[..., None]).astype(np.uint8)
            x += d + 30
        x += 60
    return img


def save(name, img):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    cv2.imwrite(p, cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    print('wrote', p)
    return p


def main():
    global TITLE
    args = sys.argv[1:]
    tag = ''
    if '--title' in args:
        TITLE = tuple(args[args.index('--title') + 1].split('|'))[:2]
        if len(TITLE) == 1:
            TITLE = (TITLE[0], '')
    if '--tag' in args:
        tag = '_' + args[args.index('--tag') + 1]
    ban = banner()
    av = avatar()
    lg = logo()
    save(f'banner{tag}.png', ban)
    save('avatar.png', av)
    save('avatar_logo.png', lg)
    save(f'banner_check{tag}.png', check(ban, [av, lg]))
    if '--preview' in sys.argv:
        pv = cv2.resize(ban, (1280, 720), interpolation=cv2.INTER_AREA)
        a = cv2.resize(av, (300, 300), interpolation=cv2.INTER_AREA)
        b = cv2.resize(lg, (300, 300), interpolation=cv2.INTER_AREA)
        for img, x in ((a, 30), (b, 350)):
            s, m = circle(img, 300)
            sub = pv[390:690, x:x + 300].astype(np.float32)
            pv[390:690, x:x + 300] = (sub * (1 - m[..., None]) + s * m[..., None]).astype(np.uint8)
        cv2.imwrite(os.path.join(HERE, 'preview.png'), cv2.cvtColor(pv, cv2.COLOR_RGB2BGR))
        print('wrote preview.png')


if __name__ == '__main__':
    main()
