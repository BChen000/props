from sign import *
import cv2, subprocess
# The community post: twelve glass ornaments under the MERRY CHRISTMAS sign, each holding one of the twelve Christmas videos.
# python3 post.py OUT.png PIC1 ... PIC12   (a picture may carry a crop: file:cx,cy,size as fractions of its width, height and shorter side)
W_ = int(os.environ.get('SIZE', 2160)); RT = np.array([1., 0, 0]); FH = np.array([0, 1., 0]); SC = np.array([0, 0, 6.98]); RB = .66; CY = -9.6; FOVP = 48.4; LK = np.array([0, 0, 4.42]); CAM = np.array([0, CY, 4.42])
XS = np.array([-2.58, -.86, .86, 2.58]); ZS = np.array([4.50, 2.96, 1.42]); B_ = [(x, -.55, z + (.07 if k in (0, 3) else -.04)) for z in ZS for k, x in enumerate(XS)]
def pic(a):
    f, _, c = a.partition(':'); im = cv2.imread(f); h, w = im.shape[:2]; cx, cy, s = [float(v) for v in c.split(',')] if c else (.5, .5, 1.); s = s * min(w, h); x = np.clip(cx * w, s / 2, w - s / 2); y = np.clip(cy * h, s / 2, h - s / 2)
    M = np.float32([[900 / s, 0, 450 - x * 900 / s], [0, 900 / s, 450 - y * 900 / s]]); return cv2.warpAffine(im, M, (900, 900), flags=cv2.INTER_AREA if s > 900 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
if __name__ == '__main__':
    out, pics = sys.argv[1], [pic(a) for a in sys.argv[2:14]]; g = np.random.default_rng(5); m = Mesh(); std_mats(m, 3.0); papers(m); sign_mats(m); bl.start(1, W=W_, H=W_, exposure=0, bloom=.42); LET = letters(SC, RT, FH)
    fn = lambda P: .10 * np.sin(P[..., 0] * .55 + 1) * np.cos(P[..., 1] * .5) + .03 * np.sin(P[..., 0] * 1.7) * np.sin(P[..., 1] * 1.3 + 2) - .06; hz = lambda x, y: float(fn(np.array([x, y, 0.])))
    m.quad((-9, -8, 0), (18, 0, 0), (0, 13, 0), 'snow', .10, fn=fn); m.quad((-30, 5, 0), (60, 0, 0), (0, 40, 0), 'snow', .7, fn=fn); gl, gs = sign(m, SC, RT, FH, LET)
    for z in ZS:            # the wires the ornaments hang from, with string lights
        garland(m, [(x, -.55, z + RB + .25 + .05 * (abs(x) > 2)) for x in (-4.6, -1.72, 0, 1.72, 4.6)], .05, 9, bulb_r=.034)
    for x, y, z in B_:
        m.lathe([(.16, RB - .035), (.16, RB + .085), (.10, RB + .11), (0, RB + .11)], 'goldm', 28, (x, y, z), smooth=False); a = np.linspace(0, 2 * math.pi, 25); m.tube([(x + .055 * math.cos(q), y, z + RB + .16 + .055 * math.sin(q)) for q in a], .014, 'goldm', 8, closed=True, cap=False)
    k = 0
    for i in range(70):
        y = g.uniform(1.6, 5) if i < 14 else g.uniform(4, 34); x = g.uniform(-1, 1) * (4.2 + y * .42); s = g.uniform(3.6, 6.4) if y < 6 else g.uniform(5, 8); tree(m, (x, y, hz(x, y) - .1), s, s * .32, 40 + i, .55, .75, star=False, lights=70 if i % 3 == 0 else 0, bulb_r=.05, power=.09, needles=y < 14)
    for x, y, s, p in ((-2.7, -1.0, .60, 0), (-1.95, -.8, .46, 4), (2.7, -.95, .60, 1), (1.95, -.7, .44, 3), (-.45, -.6, .40, 2), (.35, -.5, .34, 5)): gift(m, (x, y, hz(x, y) - .02), (s, s, s * .8), *PAPERS[p], R=rotz(g.uniform(-.5, .5)), snowtop=.045)
    bl.finish_mesh(m); bl.st['meta'].update(groups=4); bl.st['glow'][:, gl] = .95; bl.st['glow'][:, gs] = .95
    bl.world((.016, .026, .135), (.10, .14, .50), .8, strength=.62); bl.light('SUN', (-4, -8, 8), (0, 0, 2), 1.35, (.95, .92, 1), .10); bl.light('AREA', (3, -8, 5), (0, 0, 2), 60, (1, .80, .62), 4, shadow=False); bl.snowfall((0, -2, 4), (12, 12, 12), 2600, .012)
    pos = np.array(B_, np.float32)[None]; bl.marbles('b', pos, RB, [(.004, .004, .005)] * 12, ['plastic'] * 12); bl.st['ex'] *= 1.06; bl.camera(CAM, LK, FOVP, F=1); bl.save('', 'post'); im = bl.st['job'].still(0, W_, W_, 4).astype(np.float32)
    # put each picture inside its glass ball: bulge it, shade it, and add the ball's own reflections on top
    f = W_ / 2 / math.tan(math.radians(FOVP / 2)); Y, X = np.mgrid[0:W_, 0:W_].astype(np.float32); L = norm(np.array([-.45, -.70, .55])); res = im.copy()
    for i, (x, y, z) in enumerate(B_):
        c = np.array([x, y, z]) - CAM; D_ = np.linalg.norm(c); u0 = W_ / 2 + f * c[0] / c[1]; v0 = W_ / 2 - f * c[2] / c[1]; r = f * RB / c[1] * 1.12; a0, a1, b0, b1 = int(v0 - r - 3), min(W_, int(v0 + r + 4)), int(u0 - r - 3), int(u0 + r + 4)
        V = np.stack([(X[a0:a1, b0:b1] + .5 - W_ / 2) / f, np.ones_like(X[a0:a1, b0:b1]), -(Y[a0:a1, b0:b1] + .5 - W_ / 2) / f], -1); V /= np.linalg.norm(V, axis=-1, keepdims=True); tc_ = V @ c; miss = np.sqrt(np.maximum(0, D_ * D_ - tc_ ** 2)); A = np.clip((RB - miss) * f / c[1] + .5, 0, 1); N_ = (V * (tc_ - np.sqrt(np.maximum(0, RB * RB - miss ** 2)))[..., None] - c) / RB
        w_ = -c / D_; r_ = np.cross(up, -w_); r_ = -r_ / np.linalg.norm(r_); u_ = np.cross(w_, r_); u_ = u_ if u_[2] > 0 else -u_; r_ = r_ if r_[0] > 0 else -r_; px, py, nz = (N_ @ r_).astype(np.float32), -(N_ @ u_).astype(np.float32), np.clip(N_ @ w_, 0, 1).astype(np.float32); q = np.sqrt(px * px + py * py); q1 = np.minimum(q, .9995)
        k = np.arcsin(q1) / np.maximum(q1, 1e-4) / (math.pi / 2); k = .45 * k + .55 * .80; S = cv2.remap(pics[i], (450 + px * k * 450).astype(np.float32), (450 + py * k * 450).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        d = np.clip(N_ @ L, 0, 1); sh = (.66 + .52 * d) * (1 - .55 * np.clip((q - .72) / .28, 0, 1) ** 2); S = 255 * (1 - np.exp(-(S / 255 * sh[..., None]) * 1.55)) / (1 - math.exp(-1.55 * 1.12)); hi = im[a0:a1, b0:b1]; hi = np.clip(hi - 10, 0, 255); C = 255 - (255 - np.clip(S, 0, 255)) * (1 - hi / 255 * .85); C += (np.clip((q - .90) / .10, 0, 1) ** 2 * 46)[..., None] * np.array([1.0, .95, .85]); res[a0:a1, b0:b1] = res[a0:a1, b0:b1] * (1 - A[..., None]) + np.clip(C, 0, 255) * A[..., None]
    # a number tag on every ornament
    from PIL import Image, ImageDraw, ImageFont
    P = Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)[..., ::-1]); D4 = 3; font = ImageFont.truetype(os.environ.get('FONT') or subprocess.run(['fc-match', '-f', '%{file}', 'Poppins:bold'], capture_output=True, text=True).stdout, int(W_ * .031 * D4))
    for i, (x, y, z) in enumerate(B_):
        c = np.array([x, y, z]) - CAM; r = f * RB / c[1]; u0 = W_ / 2 + f * c[0] / c[1]; v0 = W_ / 2 - f * c[2] / c[1] + r * .92; t = int(W_ * .026); T_ = Image.new('RGBA', (t * 2 * D4 + 8, t * 2 * D4 + 8)); dr = ImageDraw.Draw(T_); e = T_.size[0]; dr.ellipse((2, 2, e - 3, e - 3), fill=(255, 214, 92, 255)); o = int(t * D4 * .12); dr.ellipse((2 + o, 2 + o, e - 3 - o, e - 3 - o), fill=(178, 12, 26, 255)); dr.text((e / 2, e / 2), str(i + 1), font=font, fill=(255, 255, 255, 255), anchor='mm'); T_ = T_.resize((t * 2, t * 2), Image.LANCZOS); P.paste(T_, (int(u0 - t), int(v0 - t)), T_)
    P.save(out); print('post', out, P.size)
