"""Hands models to the repo's own renderers: ../../lowpoly-gl (any channel) and the marble raytracer
(../../../ball-sims/marble-raytrace-kit/meshtrace.c, Marble Pop's 3D sets).
"""
import struct

import numpy as np

from .model import corner_arrays


# ------------------------------------------------------------------------------------------- lowpoly-gl
def lowpoly_material(m):
    """A lowpoly-gl material dict for a Material: highlight from roughness, emission for lights. lowpoly-gl has no
    reflections, so metals get a darker body colour (tint) and a stronger highlight to read as metal."""
    gloss = (1.0 - m.rough) ** 2
    d = dict(spec=float(0.08 + (0.9 if m.metal > 0.5 else 0.45) * gloss), shin=float(8 + 220 * gloss ** 1.5))
    if m.metal > 0.5:
        d["tint"] = (0.62, 0.62, 0.62)
        d["spec"] = float(0.25 + 1.1 * gloss)
    if m.emit > 0:
        lin = np.asarray(m.linear())
        d["emit"] = tuple(float(x) for x in lin * min(m.emit, 4.0) * 0.6)
    return d


def lowpoly_parts(model, prefix="", smooth=True):
    """Triangle soups for lowpoly-gl's Renderer.add_meshes: {name: dict(pos, nrm, uv, col)} plus a list of entries
    (mesh name, part name, Material) to draw them with. Positions are relative to each part's pivot, colours linear.
    smooth=False shades every face flat, as the Story Time 3D episodes do."""
    parts, entries = {}, []
    for pname in model.part_order():
        part = model.parts[pname]
        ang = (model.smooth if part.smooth is None else part.smooth) if smooth else 0.0
        for k, (mesh, m) in enumerate(part.prims):
            P, N, UV, tri = corner_arrays(mesh.moved(-part.pivot), ang)
            if not len(tri):
                continue
            name = f"{prefix}{pname}#{k}"
            col = np.broadcast_to(np.asarray(m.linear(), np.float32), (len(tri) * 3, 3))
            parts[name] = dict(pos=P.reshape(-1, 3).astype(np.float32), nrm=N.reshape(-1, 3).astype(np.float32),
                               uv=UV.reshape(-1, 2).astype(np.float32), col=np.ascontiguousarray(col))
            entries.append((name, pname, m))
    return parts, entries


def part_matrices(model, world=None, pose=None):
    """4x4 matrix per part: world @ (parent chain) @ translate(pivot) @ pose[part]. pose: {part: 4x4 local
    transform about the part's pivot}, e.g. a drawer slid out or a lid turned."""
    world = np.eye(4) if world is None else np.asarray(world, float)
    pose = pose or {}
    out = {}
    for n in model.part_order():
        p = model.parts[n]
        parent = model.parts.get(p.parent) if p.parent else None
        base = out[p.parent] if parent is not None else world
        rel = p.pivot - (parent.pivot if parent is not None else 0.0)
        T = np.eye(4)
        T[:3, 3] = rel
        out[n] = base @ T @ np.asarray(pose.get(n, np.eye(4)), float)
    return out


def lowpoly_items(model, entries, world=None, pose=None, skip_glass=False):
    """Render items (mesh name, 4x4, material dict) for lowpoly-gl's Renderer.render."""
    mats = part_matrices(model, world, pose)
    out = []
    for name, pname, m in entries:
        if skip_glass and m.glass > 0.7:
            continue
        out.append((name, mats[pname], lowpoly_material(m)))
    return out


# ------------------------------------------------------------------------------------- marble raytracer
def write_meshtrace(models, path, marble_r=0.008, oid0=1, smooth=True):
    """Writes models as a meshtrace.c mesh file (the format of marble-spiral-round's scene.py): Y up, Z toward the
    camera, the marble radius as the unit. models: [(Model, 4x4 world matrix or None)]. Returns {material: oid}.
    Every material gets its own object id from oid0 up (ids are uint8; 255 is the sky)."""
    tris, mats, oids = [], [], {}
    s = 1.0 / marble_r
    conv = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)       # Z-up metres -> Y-up, front toward +Z
    for model, world in models:
        mm = part_matrices(model, world)
        for pname in model.part_order():
            part = model.parts[pname]
            ang = (model.smooth if part.smooth is None else part.smooth) if smooth else 0.0
            M = mm[pname]
            for mesh, m in part.prims:
                P, N, _, tri = corner_arrays(mesh.moved(-part.pivot), ang)
                if not len(tri):
                    continue
                Pw = (P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) @ conv.T * s
                Nw = N.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]).T @ conv.T
                Nw /= np.linalg.norm(Nw, axis=1, keepdims=True)
                if m.name not in oids:
                    oids[m.name] = oid0 + len(oids)
                    assert oids[m.name] < 255, "too many materials for uint8 object ids"
                    gloss = 1.0 if m.metal > 0.5 else max(0.2, 1.0 - 0.8 * m.rough)
                    mats.append((*m.linear(), gloss, m.rough, float(oids[m.name]), 1.0 if m.glass > 0.5 else 0.0))
                mi = list(oids).index(m.name)
                Pw = Pw.reshape(-1, 3, 3)
                Nw = Nw.reshape(-1, 3, 3)
                for a, n in zip(Pw, Nw):
                    tris.append((*a[0], *a[1], *a[2], *n[0], *n[1], *n[2], float(mi)))
    with open(path, "wb") as f:
        f.write(struct.pack("ii", len(tris), len(mats)))
        f.write(np.array(mats, np.float32).tobytes())
        f.write(np.array(tris, np.float32).tobytes())
    return oids
