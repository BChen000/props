"""Writes a Model as binary glTF 2.0 (.glb), the format Blender, three.js, Godot and Unity import directly.

The models are built Z-up (Blender's axes); glTF is Y-up with the front facing +Z, so every position and normal goes
out as (x, z, -y). Blender's importer turns that back into the original Z-up coordinates. Each Part becomes a node
at its pivot with its own mesh (one primitive per material), so a drawer or a lid can be animated by moving its
node. Anchors and sockets become empty nodes named anchor_<name> / socket_<name>, and the model's catalog entry is in
the root node's extras. Materials are metallic-roughness PBR, plus KHR_materials_emissive_strength for lights and
KHR_materials_transmission / KHR_materials_ior for glass. Only surfaces meant for a picture (photos, labels, screens,
posters) carry UVs (TEXCOORD_0, 0..1); for the rest, use generated or object coordinates in Blender.
"""
import json
import struct

import numpy as np

from .model import indexed

GENERATOR = "BChen000/props shared/3d-models"


def _yup(a):
    a = np.asarray(a, np.float64)
    return np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return _clean(o.tolist())
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, float):
        return round(o, 6)
    return o


def _material_json(m, used):
    lin = list(m.linear())
    d = {"name": m.name,
         "pbrMetallicRoughness": {"baseColorFactor": [round(c, 6) for c in lin] + [1.0],
                                  "metallicFactor": float(m.metal), "roughnessFactor": float(m.rough)}}
    ext = {}
    if m.emit > 0:
        d["emissiveFactor"] = [round(c, 6) for c in lin]
        if m.emit != 1.0:
            ext["KHR_materials_emissive_strength"] = {"emissiveStrength": float(m.emit)}
    if m.glass > 0:
        ext["KHR_materials_transmission"] = {"transmissionFactor": float(m.glass)}
        ext["KHR_materials_ior"] = {"ior": float(m.ior)}
    if m.double:
        d["doubleSided"] = True
    if ext:
        d["extensions"] = ext
        used.update(ext)
    return d


def to_gltf(model):
    """(json dict, binary buffer) for a Model."""
    blob = bytearray()
    views, accessors, meshes, materials, nodes = [], [], [], [], []
    mat_index, used_ext = {}, set()

    def view(arr, target):
        while len(blob) % 4:
            blob.append(0)
        b = arr.tobytes()
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(b), "target": target})
        blob.extend(b)
        return len(views) - 1

    def accessor(arr, ctype, atype, target, minmax=False):
        a = {"bufferView": view(arr, target), "componentType": ctype, "count": int(len(arr)), "type": atype}
        if minmax:
            a["min"] = [float(x) for x in arr.min(0)]
            a["max"] = [float(x) for x in arr.max(0)]
        accessors.append(a)
        return len(accessors) - 1

    node_of = {}
    for pname in model.part_order():
        part = model.parts[pname]
        smooth = model.smooth if part.smooth is None else part.smooth
        prims = []
        for mesh, m in part.prims:
            arrs = indexed(mesh.moved(-part.pivot), smooth, with_uv=mesh.uv is not None)
            if arrs is None:
                continue
            pos, nrm, uv, idx = arrs
            pos32 = np.ascontiguousarray(_yup(pos), np.float32)
            nrm32 = _yup(nrm)
            nrm32 = np.ascontiguousarray(nrm32 / np.linalg.norm(nrm32, axis=1, keepdims=True), np.float32)
            if m.name not in mat_index:
                mat_index[m.name] = len(materials)
                materials.append(_material_json(m, used_ext))
            if idx.max() < 65535:
                ind, ctype = np.ascontiguousarray(idx, np.uint16), 5123
            else:
                ind, ctype = np.ascontiguousarray(idx, np.uint32), 5125
            attrs = {"POSITION": accessor(pos32, 5126, "VEC3", 34962, True), "NORMAL": accessor(nrm32, 5126, "VEC3", 34962)}
            if mesh.uv is not None:
                uv32 = np.ascontiguousarray(np.c_[uv[:, 0], 1.0 - uv[:, 1]], np.float32)
                attrs["TEXCOORD_0"] = accessor(uv32, 5126, "VEC2", 34962)
            prims.append({"attributes": attrs, "indices": accessor(ind, ctype, "SCALAR", 34963),
                          "material": mat_index[m.name], "mode": 4})
        parent = model.parts.get(part.parent) if part.parent else None
        rel = part.pivot - (parent.pivot if parent is not None else 0.0)
        node = {"name": pname}
        if np.any(np.abs(rel) > 0):
            node["translation"] = [float(x) for x in _yup(rel)]
        if prims:
            meshes.append({"name": pname, "primitives": prims})
            node["mesh"] = len(meshes) - 1
        if part.motion:
            mo = dict(part.motion)
            if "axis" in mo:
                mo["axis_zup"] = [float(x) for x in mo.pop("axis")]
            node["extras"] = _clean({"motion": mo})
        nodes.append(node)
        node_of[pname] = len(nodes) - 1
    roots = []
    for pname in model.part_order():
        part = model.parts[pname]
        if part.parent and part.parent in node_of:
            nodes[node_of[part.parent]].setdefault("children", []).append(node_of[pname])
        else:
            roots.append(node_of[pname])
    for k, p in model.anchors.items():
        nodes.append({"name": f"anchor_{k}", "translation": [float(x) for x in _yup(p)]})
        roots.append(len(nodes) - 1)
    for s in model.sockets:
        nodes.append({"name": f"socket_{s['name']}", "translation": [float(x) for x in _yup(s["pos"])],
                      "extras": {"dir_zup": [round(float(x), 6) for x in s["dir"]]}})
        roots.append(len(nodes) - 1)
    info = model.info()
    if model.path is not None:
        info["path_zup"] = [[round(float(x), 5) for x in p] for p in np.asarray(model.path)]
    nodes.append({"name": model.name, "children": roots, "extras": _clean(info)})
    while len(blob) % 4:
        blob.append(0)
    gl = {"asset": {"version": "2.0", "generator": GENERATOR},
          "scene": 0, "scenes": [{"name": model.name, "nodes": [len(nodes) - 1]}],
          "nodes": nodes, "meshes": meshes, "materials": materials, "accessors": accessors,
          "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    if used_ext:
        gl["extensionsUsed"] = sorted(used_ext)
    return gl, bytes(blob)


def write_glb(model, path):
    gl, blob = to_gltf(model)
    js = json.dumps(gl, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    js += b" " * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(blob)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(js), b"JSON"))
        f.write(js)
        f.write(struct.pack("<I4s", len(blob), b"BIN\x00"))
        f.write(blob)
    return total


def read_glb(path):
    """(json dict, binary buffer) of a .glb, for checks and tools."""
    data = open(path, "rb").read()
    magic, ver, total = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and ver == 2 and total == len(data), "not a glTF 2.0 binary"
    jl, jt = struct.unpack_from("<I4s", data, 12)
    gl = json.loads(data[20:20 + jl])
    off = 20 + jl
    bl, bt = struct.unpack_from("<I4s", data, off)
    return gl, data[off + 8:off + 8 + bl]


def accessor_array(gl, blob, i):
    a = gl["accessors"][i]
    v = gl["bufferViews"][a["bufferView"]]
    dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32}[a["componentType"]]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
    arr = np.frombuffer(blob, dt, a["count"] * n, v["byteOffset"] + a.get("byteOffset", 0))
    return arr.reshape(-1, n) if n > 1 else arr
