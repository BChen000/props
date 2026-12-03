"""shared/3d-models: reusable 3D props for any channel, built in numpy and exported as glTF (.glb).

    import sys; sys.path.insert(0, "props/shared/3d-models")
    import models3d as M3
    M3.names("detective")                    # what's there
    lamp = M3.build("bankers_lamp")          # a Model: parts with pivots, materials, anchors
    lamp.save_glb("build/lamp.glb")          # for Blender / three.js
    run = M3.marble.assemble(["start_hopper", "straight", ("curve", dict(turn=90)), "spiral", "finish_cup"])

Packs: marble (Marble Pop's marble-run kit and game pieces; marble_sets.py adds sets from the game Shorts),
detective, street, home, nature, rewards.
"""
from . import core, materials
from .core import Mesh, join
from .materials import Material, mat, TEAM, RAINBOW
from .model import Model, Part, REGISTRY, build, names, packs, model
from .gltf import write_glb, read_glb, to_gltf
from . import adapters
from . import marble, detective, street, home, nature, rewards
from . import marble_sets

__all__ = ["core", "materials", "Mesh", "join", "Material", "mat", "TEAM", "RAINBOW", "Model", "Part", "REGISTRY",
           "build", "names", "packs", "model", "write_glb", "read_glb", "to_gltf", "adapters",
           "marble", "marble_sets", "detective", "street", "home", "nature", "rewards"]


def _save_glb(self, path):
    import os
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    return write_glb(self, path)


Model.save_glb = _save_glb
