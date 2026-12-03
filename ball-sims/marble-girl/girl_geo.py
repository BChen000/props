"""girl_geo: meshes every part of the marble girl, decimates it, and works out skin weights, ambient occlusion,
base colours (skin with blush) and the extra attributes the materials need (the face decals' UVs, hair tangent).
No Blender needed; build_girl.py (run in Blender) assembles the result.

  python girl_geo.py        -> build/geo/<part>.npz + build/geo/manifest.json  (~1.5 min on 2 cores)
"""
import json
import os
import sys
import time

import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meshes as M  # noqa: E402
import parts  # noqa: E402
from sdf import laplacian_smooth, sdf_ao, smooth_weights, vertex_normals  # noqa: E402
from settings import HEAD_LIFT, HEAD_PIVOT, HEAD_SCALE, PAL  # noqa: E402

OUT = os.environ.get('GEO_DIR', os.path.join(HERE, 'build', 'geo'))
# decimation: the fraction of marching-cubes triangles kept per part
KEEP = dict(head=0.15, hair=0.11, hoodie=0.16, pants=0.10, hand=0.16, shoe=0.10)


def to_head_space(v):
    return HEAD_PIVOT + (np.asarray(v, float) - HEAD_PIVOT) * HEAD_SCALE + HEAD_LIFT


def from_head_space(v):
    return HEAD_PIVOT + (np.asarray(v, float) - HEAD_LIFT - HEAD_PIVOT) / HEAD_SCALE


def head_field(f):
    return lambda P: f(from_head_space(P)) * HEAD_SCALE


def decimate(v, f, keep):
    import fast_simplification as fs
    v2, f2 = fs.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=1.0 - keep)
    return v2.astype(np.float64), f2.astype(np.int64)


def weights_array(wd, bones):
    n = len(next(iter(wd.values())))
    return np.stack([wd.get(b, np.zeros(n)) for b in bones], 1)


def sdf_part(shape, keep, smooth=2, wsmooth=3, head_space=False):
    m = shape.mesh()
    v, f = decimate(m['v'], m['f'], keep)
    v = laplacian_smooth(v, f, iters=smooth, lam=0.35)
    wd = shape.weights(v)
    bones = sorted(wd)
    W = weights_array(wd, bones)
    if len(bones) > 1 and wsmooth:
        W = smooth_weights(f, len(v), W, iters=wsmooth)
    if head_space:
        v = to_head_space(v)
    return dict(v=v, f=f, bones=bones, W=W)


def rigid(v, f, bone, head_space=False):
    v = np.asarray(v, float)
    if head_space:
        v = to_head_space(v)
    return dict(v=v, f=np.asarray(f, np.int64), bones=[bone], W=np.ones((len(v), 1)))


def transfer(part, donor, k=4):
    """Copy skin weights from the nearest donor vertices (inverse-distance blend of k)."""
    tree = cKDTree(donor['v'])
    d, idx = tree.query(part['v'], k=k)
    w = 1.0 / np.maximum(d, 1e-5) ** 2
    w /= w.sum(1, keepdims=True)
    W = np.einsum('nk,nkb->nb', w, donor['W'][idx])
    part['bones'] = list(donor['bones'])
    part['W'] = W / W.sum(1, keepdims=True)
    return part


def build():
    t0 = time.time()
    P = {}
    log = lambda s: print(f'{time.time() - t0:6.1f}s  {s}', flush=True)

    # ---------------------------------------------------------------- head (smooth; the features are painted on)
    hs, hr = parts.head_shape(), parts.hair_shape()
    P['head'] = sdf_part(hs, KEEP['head'], smooth=1, wsmooth=2)
    vh = P['head']['v']
    P['head']['uvs'] = parts.face_uvs(vh)
    P['head']['blush'] = parts.face_blush(vh)
    P['head']['v'] = to_head_space(vh)
    log(f"head {len(P['head']['f'])} tris")
    hm = sdf_part(hr, KEEP['hair'], smooth=1, head_space=True)
    hm['bones'], hm['W'] = ['head'], np.ones((len(hm['v']), 1))
    hm['tangent'] = parts.hair_tangent(from_head_space(hm['v']))
    P['hair'] = hm
    tv, tf = parts.hair_tie()
    P['hair_tie'] = rigid(tv, tf, 'head', head_space=True)
    log(f"hair {len(hm['f'])} tris")

    hp = parts.headphones(hr.eval)
    groups = dict(phones=['band', 'yoke_L', 'yoke_R', 'shell_L', 'shell_R'], phones_cushions=['cushion_L', 'cushion_R'],
                  phones_caps=['cap_L', 'cap_R'])
    for name, keys in groups.items():
        v, f = M.merge(*[hp[k] for k in keys])
        P[name] = rigid(v, f, 'head', head_space=True)

    # ---------------------------------------------------------------- body
    hd = parts.hoodie_shape()
    P['hoodie'] = sdf_part(hd, KEEP['hoodie'], smooth=2)
    log(f"hoodie {len(P['hoodie']['f'])} tris")
    for k, (v, f) in parts.cuffs_and_band().items():
        P[k] = transfer(dict(v=v, f=f), P['hoodie'])
    for k, (v, f) in parts.drawstrings(hd.eval).items():
        P[k] = transfer(dict(v=v, f=f), P['hoodie'])
    pv, pf, _, _ = parts.patch()
    P['patch'] = transfer(dict(v=pv, f=pf), P['hoodie'])
    hand_bones = {}
    for sd in 'LR':
        b, s = parts.hand_world(sd)
        hand_bones.update(b)
        P['hand_' + sd] = sdf_part(s, KEEP['hand'], smooth=1, wsmooth=2)
        log(f"hand {sd} {len(P['hand_' + sd]['f'])} tris")
    P['pants'] = sdf_part(parts.pants_shape(), KEEP['pants'])
    for sd in 'LR':
        P['shoe_' + sd] = sdf_part(parts.shoe_shape(sd), KEEP['shoe'], wsmooth=1)
    log('pants and shoes')

    # ---------------------------------------------------------------- material kinds and base colours
    kinds = dict(head='skin', hand_L='skin', hand_R='skin', hair='hair', hair_tie='plastic', phones='plastic',
                 phones_cushions='cushion', phones_caps='plastic', hoodie='fabric', cuff_L='rib', cuff_R='rib',
                 waistband='rib', string_L='string', string_R='string', aglet_L='metal', aglet_R='metal',
                 grommet_L='metal', grommet_R='metal', patch='marble', pants='fabric', shoe_L='shoe', shoe_R='shoe')
    colors = dict(head='skin', hand_L='skin', hand_R='skin', hair='hair', hair_tie='hair_tie', phones='phones',
                  phones_cushions='phones_dark', phones_caps='phones_pink', hoodie='hoodie', cuff_L='hoodie_rib',
                  cuff_R='hoodie_rib', waistband='hoodie_rib', string_L='string', string_R='string', aglet_L='aglet',
                  aglet_R='aglet', grommet_L='grommet', grommet_R='grommet', patch='patch', pants='pants',
                  shoe_L='shoe', shoe_R='shoe')
    rgb = lambda k: np.array(PAL[k], float) / 255.0
    for k, p in P.items():
        p['kind'] = kinds[k]
        c = rgb(colors[k])
        p['color'] = np.tile(c, (len(p['v']), 1))
        if k == 'head':
            bl = p['blush'][:, None] * 0.45
            p['color'] = p['color'] * (1 - bl) + rgb('blush') * bl
        if k.startswith('shoe'):
            z = p['v'][:, 2]
            p['color'][(z < 0.030)] = rgb('shoe') * 0.96
            p['color'][(z > 0.022) & (z < 0.031)] = rgb('sole')

    # ---------------------------------------------------------------- ambient occlusion from the union field
    fields = [head_field(hs.eval), head_field(hr.eval), hd.eval, parts.pants_shape().eval]
    for sd in 'LR':
        fields.append(parts.hand_world(sd)[1].eval)
        fields.append(parts.shoe_shape(sd).eval)

    def union(Pts):
        d = fields[0](Pts)
        for fn in fields[1:]:
            d = np.minimum(d, fn(Pts))
        return d
    for k, p in P.items():
        n = vertex_normals(p['v'], p['f'])
        p['ao'] = sdf_ao(union, p['v'] + n * 0.0012, n)
    log('ambient occlusion')

    # ---------------------------------------------------------------- write (npz per part: numpy-version proof)
    os.makedirs(OUT, exist_ok=True)
    man = dict(parts={}, hand_bones={k: [list(map(float, x)) for x in vv] for k, vv in hand_bones.items()})
    for k, p in P.items():
        arrs = dict(v=p['v'].astype(np.float32), f=p['f'].astype(np.int32), W=p['W'].astype(np.float32),
                    color=p['color'].astype(np.float32), ao=p['ao'].astype(np.float32))
        if 'tangent' in p:
            arrs['tangent'] = np.asarray(p['tangent'], np.float32)
        for nm, uv in p.get('uvs', {}).items():
            arrs['uv_' + nm] = np.asarray(uv, np.float32)
        np.savez(os.path.join(OUT, k + '.npz'), **arrs)
        man['parts'][k] = dict(kind=p['kind'], bones=list(p['bones']))
    man['crown'] = list(map(float, to_head_space(parts.CROWN)))
    man['bun'] = list(map(float, to_head_space(parts.BUN_C)))
    json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    log(f'wrote {OUT}: {sum(len(p["f"]) for p in P.values())} tris in {len(P)} parts')


if __name__ == '__main__':
    build()
