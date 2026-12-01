"""glb.py: write coloured triangle meshes to a binary glTF (.glb) with numpy alone.

    import glb
    glb.write('out/thing.glb', [dict(name='body', pos=P, nrm=N, col=C), ...])

Each mesh is a dict:
    pos   (n, 3) float   vertex positions, Z up and facing -Y (the repo's convention); up='y' skips the conversion
    nrm   (n, 3) float   vertex normals (optional: flat normals are computed from the triangles)
    col   (n, 3|4) or (3,) float   linear RGB(A) in 0..1, per vertex or one colour for the whole mesh
    idx   (m,) int       triangle indices (optional: without them every 3 vertices make a triangle)
    rough, metal         PBR roughness and metalness (defaults 0.7 and 0.0)
    emit  (3,) float     emissive colour (default black)
    alpha float          opacity below 1 makes the material blended (default 1)

Meshes with the same material settings are merged into one primitive, so a model of 200 parts is still a handful
of draw calls. The model is moved so it stands on y = 0 and is centred on x and z, which is what model-viewer and
most 3D apps expect. Colours are stored as 16-bit normalised values, positions and normals as float32.
"""
import json
import os
import shutil
import struct
import subprocess

import numpy as np

# ------------------------------------------------------------------ settings
DEFAULT_ROUGH = 0.7
DEFAULT_METAL = 0.0
DOUBLE_SIDED = True      # low-poly parts (wings, signs, fins) are often single planes
GROUND = True            # move the model so its lowest point is at y = 0 and it is centred on x and z
GENERATOR = 'BChen000/props shared/glb-export'


def _yup(v):
    """Z-up (x, y, z) to glTF's Y-up (x, z, -y). A model facing -Y then faces +Z, toward a glTF viewer's camera."""
    v = np.asarray(v, np.float64)
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)


def flat_normals(pos, idx=None):
    P = pos if idx is None else pos[idx]
    P = P.reshape(-1, 3, 3)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return np.repeat(n, 3, 0)


def _key(m):
    return (round(float(m.get('rough', DEFAULT_ROUGH)), 3), round(float(m.get('metal', DEFAULT_METAL)), 3),
            tuple(round(float(x), 4) for x in m.get('emit', (0, 0, 0))), round(float(m.get('alpha', 1.0)), 3))


def _soup(m, up):
    """One mesh dict -> (pos, nrm, col) as non-indexed float arrays in glTF space."""
    pos = np.asarray(m['pos'], np.float64).reshape(-1, 3)
    idx = None if m.get('idx') is None else np.asarray(m['idx'], np.int64).reshape(-1)
    nrm = m.get('nrm')
    if nrm is None:
        nrm = flat_normals(pos, idx)
        pos = pos if idx is None else pos[idx]
        idx = None
    nrm = np.asarray(nrm, np.float64).reshape(-1, 3)
    col = np.asarray(m.get('col', (0.8, 0.8, 0.8)), np.float64)
    if col.ndim == 1:
        col = np.broadcast_to(col, (len(pos), len(col)))
    col = col.reshape(len(pos), -1)
    if col.shape[1] == 3:
        col = np.concatenate([col, np.ones((len(col), 1))], 1)
    if idx is not None:
        pos, nrm, col = pos[idx], nrm[idx], col[idx]
    if up == 'z':
        pos, nrm = _yup(pos), _yup(nrm)
    nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    return pos, nrm, col


def write(path, meshes, up='z', name=None):
    """Write meshes to path as .glb. Returns dict(triangles, bytes)."""
    groups = {}
    for m in meshes:
        if len(np.asarray(m['pos']).reshape(-1, 3)) == 0:
            continue
        groups.setdefault(_key(m), []).append(_soup(m, up))
    if not groups:
        raise ValueError('no geometry to write')
    allpos = np.concatenate([p for g in groups.values() for p, _, _ in g])
    shift = np.zeros(3)
    if GROUND:
        lo, hi = allpos.min(0), allpos.max(0)
        shift = -np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])

    blob = bytearray()
    views, accessors, materials, prims = [], [], [], []

    def view(data, target):
        while len(blob) % 4:
            blob.append(0)
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data), target=target))
        blob.extend(data)
        return len(views) - 1

    def accessor(arr, ctype, typ, normalized=False, bounds=False):
        a = dict(bufferView=view(arr.tobytes(), 34962), componentType=ctype, count=int(len(arr)), type=typ)
        if normalized:
            a['normalized'] = True
        if bounds:
            a['min'] = arr.min(0).astype(float).tolist()
            a['max'] = arr.max(0).astype(float).tolist()
        accessors.append(a)
        return len(accessors) - 1

    tris = 0
    for (rough, metal, emit, alpha), parts in groups.items():
        P = np.concatenate([p for p, _, _ in parts]) + shift
        N = np.concatenate([n for _, n, _ in parts])
        C = np.concatenate([c for _, _, c in parts])
        tris += len(P) // 3
        mat = dict(name='m%d' % len(materials), doubleSided=DOUBLE_SIDED,
                   pbrMetallicRoughness=dict(baseColorFactor=[1.0, 1.0, 1.0, float(alpha)], metallicFactor=metal, roughnessFactor=rough))
        if any(emit):
            mat['emissiveFactor'] = [min(1.0, float(e)) for e in emit]
        if alpha < 1.0:
            mat['alphaMode'] = 'BLEND'
        materials.append(mat)
        attrs = dict(POSITION=accessor(P.astype(np.float32), 5126, 'VEC3', bounds=True),
                     NORMAL=accessor(N.astype(np.float32), 5126, 'VEC3'),
                     COLOR_0=accessor(np.round(np.clip(C, 0, 1) * 65535).astype(np.uint16), 5123, 'VEC4', normalized=True))
        prims.append(dict(attributes=attrs, material=len(materials) - 1, mode=4))

    doc = dict(asset=dict(version='2.0', generator=GENERATOR), scene=0,
               scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, name=name or 'model')],
               meshes=[dict(name=name or 'model', primitives=prims)], materials=materials,
               accessors=accessors, bufferViews=views)
    while len(blob) % 4:
        blob.append(0)
    doc['buffers'] = [dict(byteLength=len(blob))]
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(blob))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + bytes(blob)
    with open(path, 'wb') as f:
        f.write(out)
    return dict(triangles=int(tris), bytes=len(out))


def from_items(parts, items):
    """lowpoly-gl scenes -> mesh dicts. parts: meshkit parts (name -> pos/nrm/col triangle soups), items: the
    renderer's [(mesh name, 4x4 matrix, material dict)]. Applies each matrix, the 'tint' and the 'emit' of the
    material, and keeps a bit of shine for parts with a high 'spec'."""
    out = []
    for nm, M, mat in items:
        d = parts[nm]
        M = np.asarray(M, np.float64)
        if abs(np.linalg.det(M[:3, :3])) < 1e-12:
            continue
        P = d['pos'] @ M[:3, :3].T + M[:3, 3]
        N = d['nrm'] @ np.linalg.inv(M[:3, :3])
        if np.linalg.det(M[:3, :3]) < 0:
            P = P.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); N = N.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
        C = d['col'] * np.asarray(mat.get('tint', (1, 1, 1)), float)
        spec = float(mat.get('spec', 0.08))
        out.append(dict(name=nm, pos=P, nrm=N, col=C, rough=0.75 if spec < 0.3 else 0.45 if spec < 1.0 else 0.3,
                        emit=tuple(mat.get('emit', (0, 0, 0)))))
    return out


def from_parts(parts, names=None, offsets=None):
    """meshkit parts as they are (no matrices). offsets: name -> (x, y, z) added to that part."""
    out = []
    for nm in names or parts:
        d = parts[nm]
        P = d['pos'] + np.asarray((offsets or {}).get(nm, (0, 0, 0)), float)
        out.append(dict(name=nm, pos=P, nrm=d['nrm'], col=d['col']))
    return out


def triangles(path):
    """Triangle count of a .glb (indexed or not)."""
    with open(path, 'rb') as f:
        data = f.read()
    n = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + n])
    acc = doc['accessors']
    t = 0
    for m in doc['meshes']:
        for p in m['primitives']:
            t += (acc[p['indices']]['count'] if 'indices' in p else acc[p['attributes']['POSITION']]['count']) // 3
    return t


def pack(path, exe=None):
    """Quantise a .glb in place with gltfpack (KHR_mesh_quantization: about a third of the size; three.js, model-viewer
    and Blender read it). Does nothing and returns False when gltfpack isn't installed."""
    exe = exe or os.environ.get('GLTFPACK') or shutil.which('gltfpack')
    if not exe:
        return False
    tmp = path + '.tmp.glb'
    subprocess.run([exe, '-i', path, '-o', tmp], check=True, stdout=subprocess.DEVNULL)
    os.replace(tmp, path)
    return True
