"""Named PBR materials shared by every model, so a set built from several packs matches.

Colours are sRGB hex, as you would pick them; the GLB writer turns them into linear glTF factors. A material is
plain data (colour, roughness, metalness, emission, glass), which glTF, Blender and ../../lowpoly-gl all understand.
Use mat('name') for a library material and mat('base', color='#...', name='new') for a variant.
"""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Material:
    name: str
    color: str = "#cccccc"
    rough: float = 0.5
    metal: float = 0.0
    emit: float = 0.0            # emission strength (0 = none); the emitted colour is `color`
    glass: float = 0.0           # transmission 0..1 (clear glass and plastic)
    ior: float = 1.5
    double: bool = False         # two-sided (thin sheets: paper, flags, tape)

    def rgb(self):
        h = self.color.lstrip("#")
        return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def linear(self):
        return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in self.rgb())


# ================================================================================ SETTINGS (shipped values)
# Marble Pop's colours, from ../../../ball-sims: the eight team colours of marble-funnel-drain (its linear PALETTE
# turned to sRGB), the rainbow tiles of marble-stairs-song and the crown of crown-icon.
TEAM = {
    "red": "#f33027", "blue": "#3073f9", "green": "#38dd45", "yellow": "#fddd27",
    "purple": "#9530ed", "orange": "#f98619", "pink": "#f959aa", "cyan": "#27cbe7",
}
RAINBOW = ["#ee3434", "#fa8a1c", "#face26", "#96d630", "#24be60", "#1cc4cc", "#2c76ee", "#9852e4"]
CROWN_GOLD, CROWN_RED, CROWN_BLUE = "#ffd646", "#ff505a", "#50aaff"

LIBRARY = [
    # wood
    Material("wood_pine", "#e0c8a6", 0.55),          # the pale pine of marble-run-picture's blocks
    Material("wood_maple", "#dcb47e", 0.5),
    Material("wood_oak", "#b88a55", 0.55),
    Material("wood_walnut", "#6e4a30", 0.5),
    Material("wood_mahogany", "#5a2a1e", 0.4),
    Material("wood_dark", "#3d2a1f", 0.5),
    Material("wood_painted_white", "#ece8e0", 0.6),
    # metal
    Material("brass", "#d4a94a", 0.28, 1.0),
    Material("gold", CROWN_GOLD, 0.22, 1.0),
    Material("chrome", "#e8eaee", 0.06, 1.0),
    Material("steel", "#b8bcc2", 0.3, 1.0),
    Material("steel_brushed", "#a8adb4", 0.45, 1.0),
    Material("iron_dark", "#3a3c40", 0.5, 1.0),
    Material("copper", "#c87850", 0.3, 1.0),
    Material("silver", "#d8dce2", 0.18, 1.0),
    Material("metal_painted_green", "#2f5d45", 0.45, 0.3),
    Material("metal_painted_red", "#b8262a", 0.4, 0.3),
    Material("metal_painted_grey", "#7d8288", 0.5, 0.3),
    Material("metal_painted_black", "#1d1f22", 0.45, 0.3),
    # plastic and rubber
    Material("plastic_white", "#f2f2f0", 0.35),
    Material("plastic_black", "#1c1c1e", 0.35),
    Material("plastic_red", TEAM["red"], 0.3),
    Material("plastic_blue", TEAM["blue"], 0.3),
    Material("plastic_green", TEAM["green"], 0.3),
    Material("plastic_yellow", TEAM["yellow"], 0.3),
    Material("rubber_black", "#18181a", 0.85),
    Material("bakelite_black", "#141414", 0.25),
    # glass
    Material("glass_clear", "#ffffff", 0.02, glass=1.0, ior=1.5),
    Material("glass_frosted", "#eef3f6", 0.35, glass=0.9, ior=1.5),
    Material("glass_green", "#3f8f5a", 0.05, glass=0.85, ior=1.5),
    Material("plastic_clear", "#f4f8ff", 0.08, glass=0.95, ior=1.45, double=True),
    # fabric, felt, paper, leather
    Material("felt_green", "#2f7a46", 0.95),
    Material("felt_red", "#9c2228", 0.95),
    Material("felt_blue", "#284c8c", 0.95),
    Material("fabric_grey", "#6e6e70", 0.9),
    Material("fabric_beige", "#b9a888", 0.9),
    Material("fabric_trench", "#a8875a", 0.85),       # trench-coat khaki
    Material("fabric_navy", "#26304a", 0.9),
    Material("fabric_red", "#a8302e", 0.85),
    Material("leather_brown", "#6a3f24", 0.55),
    Material("leather_black", "#1e1a18", 0.5),
    Material("paper", "#f4f1e8", 0.8, double=True),
    Material("paper_manila", "#e3c98f", 0.75, double=True),
    Material("cardboard", "#b88b58", 0.85),
    Material("cork", "#b98d5a", 0.9),
    Material("photo", "#7f8a96", 0.35, double=True),   # photo face: UVs 0..1, put a picture on it
    Material("chalk", "#f2f2ee", 0.95, double=True),
    Material("tape_yellow", "#f2c81e", 0.5, double=True),
    Material("string_red", "#c8191e", 0.7),
    Material("leather_green", "#2f5a3e", 0.5),
    Material("leather_red", "#7a2420", 0.5),
    Material("felt_charcoal", "#3a3b3f", 0.9),
    Material("fabric_black", "#151517", 0.8),
    Material("paint_yellow", "#f2c230", 0.4),
    Material("rubber_pink", "#e88a9a", 0.8),
    Material("ink_black", "#121214", 0.6, double=True),
    Material("ink_red", "#b81e24", 0.6, double=True),
    Material("ink_gold", "#d9b04a", 0.3, 0.8, double=True),
    Material("sticky_yellow", "#f7e26b", 0.8, double=True),
    Material("mud", "#3b2a20", 0.95),
    Material("metal_painted_olive", "#5d6b4a", 0.45, 0.3),
    Material("enamel_black", "#141416", 0.15, 0.2),
    Material("enamel_cream", "#ece3cc", 0.2),
    # stone, ground, nature
    Material("stone_grey", "#8a8a86", 0.85),
    Material("concrete", "#a4a29c", 0.9),
    Material("brick", "#9a4a36", 0.85),
    Material("mortar", "#c9c2b4", 0.9),
    Material("asphalt", "#3c3d40", 0.95),
    Material("bark", "#5e4430", 0.9),
    Material("leaf_green", "#4f9a3e", 0.7),
    Material("leaf_dark", "#2f6b34", 0.7),
    Material("pine_needles", "#2c5e3a", 0.75),
    Material("grass", "#64aa48", 0.8),
    Material("soil", "#5a4030", 0.95),
    Material("petal_red", "#e8484c", 0.6),
    Material("petal_yellow", "#ffd23c", 0.6),
    Material("cloud_white", "#f6f8fb", 0.9),
    Material("mushroom_red", "#d63a30", 0.5),
    # food and party
    Material("ceramic_white", "#f3f1ec", 0.25),
    Material("ceramic_black", "#202022", 0.25),
    Material("coffee", "#3a2216", 0.15),
    Material("cake_sponge", "#e9c88a", 0.85),
    Material("frosting_pink", "#f6a6c4", 0.45),
    Material("frosting_white", "#fbf6ee", 0.45),
    Material("cherry_red", "#c8102e", 0.2),
    Material("wax_white", "#f6efe0", 0.6),
    Material("ribbon_gold", CROWN_GOLD, 0.35, 0.6),
    Material("ribbon_red", "#d42a32", 0.4),
    Material("wrap_red", "#d42a32", 0.45),
    Material("wrap_blue", TEAM["blue"], 0.45),
    Material("balloon_red", TEAM["red"], 0.2),
    Material("gem_red", CROWN_RED, 0.05, glass=0.6, ior=1.76),
    Material("gem_blue", CROWN_BLUE, 0.05, glass=0.6, ior=1.76),
    Material("gem_green", "#2ecf7a", 0.05, glass=0.6, ior=1.76),
    # light
    Material("bulb_warm", "#ffd9a0", 0.3, emit=6.0),
    Material("bulb_white", "#ffffff", 0.3, emit=6.0),
    Material("lamp_glow", "#ffe2b0", 0.4, emit=2.0),
    Material("screen_glow", "#8fc8ff", 0.2, emit=1.5),
    Material("led_red", "#ff2a2a", 0.3, emit=4.0),
    # dark bits
    Material("black_matte", "#101012", 0.9),
    Material("white_matte", "#f4f4f2", 0.9),
    Material("eye_white", "#fbfbfb", 0.15),
    Material("eye_black", "#0c0c0e", 0.1),
]
# ================================================================================ END SETTINGS

LIB = {m.name: m for m in LIBRARY}
for _k, _c in TEAM.items():
    LIB[f"marble_{_k}"] = Material(f"marble_{_k}", _c, 0.08)
    LIB[f"glossy_{_k}"] = Material(f"glossy_{_k}", _c, 0.22)
for _i, _c in enumerate(RAINBOW):
    LIB[f"rainbow_{_i}"] = Material(f"rainbow_{_i}", _c, 0.22)


def mat(base, **changes):
    """A library material, or a variant of one: mat('glossy_red'), mat('plastic_red', color='#ff8800', name='x')."""
    if isinstance(base, Material):
        m = base
    elif base in LIB:
        m = LIB[base]
    else:
        raise KeyError(f"unknown material {base!r}; library: {sorted(LIB)}")
    if not changes:
        return m
    new = replace(m, **changes)
    if "name" not in changes:
        tag = "_".join(f"{k}{v}" for k, v in sorted(changes.items())).replace("#", "")
        new = replace(new, name=f"{m.name}_{tag}")
    return new


def color_of(name_or_hex):
    """'red' (team colour), '#rrggbb' or a material name -> '#rrggbb'."""
    if name_or_hex in TEAM:
        return TEAM[name_or_hex]
    if isinstance(name_or_hex, str) and name_or_hex.startswith("#"):
        return name_or_hex
    return mat(name_or_hex).color
