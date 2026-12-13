"""Build the hurricane lantern's cuboids and UVs from the Lab and game atlases."""
import json
from pathlib import Path

output = Path(__file__).resolve().parents[2] / "src/main/resources/assets/dotopia/models/item/dotium_lantern.json"
textures = dict(iron="anvil", rim="heavy_core", dark="netherite_block",
                brass="copper_block", glass="glass", silver="iron_block")
textures = {name: "minecraft:block/" + value for name, value in textures.items()}
textures.update(ore="dotopia:block/lantern_crystal", spark="dotopia:block/lantern_spark", particle="#iron")
elements = []
sides = ("north", "south", "west", "east", "up", "down")


def box(material, low, high, light=10, faces=sides, rotation=None):
    face = {"texture": "#" + material}
    if material in ("ore", "spark", "glass"):
        face["uv"] = [0, 0, 16, 16]
    else:
        face["uv"] = [2, 2, 14, 10]
    element = {"from": low, "to": high, "light_emission": light,
               "faces": {side: face for side in faces}}
    if rotation:
        element["rotation"] = rotation
    elements.append(element)


def ring(material, width, y, top, light=10):
    box(material, [8-width, y, 8-width], [8+width, top, 8+width], light)


# Stepped foot, copper wick seat, reflector and ventilated chimney.
ring("dark", 3.65, 0, .55)
ring("rim", 3.9, .55, 1)
ring("iron", 3.55, 1, 1.8)
ring("brass", 3.25, 1.8, 2.15, 12)
ring("dark", 2.95, 2.15, 2.5)
ring("silver", 2.45, 2.5, 2.8, 13)
ring("brass", 1.65, 2.8, 3.2, 13)
ring("brass", 3.15, 8.9, 9.25, 12)
ring("dark", 3.6, 9.25, 9.65)
ring("rim", 3.7, 9.65, 10)
ring("iron", 3.05, 10, 10.65)
ring("dark", 2.65, 10.65, 11.4)
ring("brass", 2.85, 11.4, 11.7)
ring("iron", 2.5, 11.7, 12.05)
ring("rim", 1.55, 12.05, 12.45)

# Folded frame, guard tubes, bail and pivot pins on both sides.
for sign in (-1, 1):
    def post(material, x, w, y, h, depth, light=10):
        c = 8 + x * sign
        box(material, [c-w, y, 8-depth], [c+w, h, 8+depth], light)
    post("iron", 4, .8, .94, 2.25, .69)
    post("rim", 4.65, .48, 2, 9.9, .5)
    post("iron", 4.25, .67, 9.8, 10.75, .6)
    post("iron", 3.25, .8, 10.35, 11.12, .53)
    post("brass", 4.6, .6, 1.75, 2.5, .63)
    post("dark", 3.48, .27, 10.65, 14.45, .34)
    post("rim", 3, .62, 14.25, 15.1, .39)
    # Keep the copper cap proud of the iron bracket (outer edge at 4.05).
    post("brass", 3.5, .63, 10.18, 11.19, .8)
    post("silver", 3.5, .24, 10.45, 10.92, .86)
    for x in (6.1, 7.75, 9.4):
        z = 8 + sign * 2.66
        box("silver", [x, 10.74, z-.03], [x+.5, 11.25, z+.03], 12)
box("iron", [5.3, 14.85, 7.58], [10.7, 15.65, 8.42])
box("brass", [6, 15, 7.42], [10, 16, 8.58], 11)

# Transparent panes and two intersecting animated raw Dotium facets.
box("glass", [5.1, 2.63, 5.1], [10.9, 8.91, 10.9], 12, sides[:4])
box("ore", [5.14, 2.96, 8], [10.86, 8.68, 8], 1, sides[:2])
box("ore", [8, 3.1, 5.55], [8, 8, 10.45], 1, sides[2:4])
for z in (5.06, 10.94):
    box("spark", [8.4, 6.5, z], [10.4, 8.5, z], 1, sides[:2])
    for tilt in (-45, 45):
        depth = .06 if tilt < 0 else .09
        box("iron", [7.89, 1.95, z-depth], [8.11, 9.53, z+depth], 11, sides,
            {"angle": tilt, "axis": "z", "origin": [8, 5.74, z]})


def transform(rotation, translation, scale):
    return dict(rotation=rotation, translation=translation, scale=[scale]*3)


display = dict(gui=transform([12, -24, 0], [0, 0, 0], .96),
               ground=transform([0, 0, 0], [0, 3, 0], .42),
               fixed=transform([0, 180, 0], [0, 0, 0], .9),
               firstperson_righthand=transform([0, 14, 0], [1.15, 6.18, -2.88], .48),
               thirdperson_righthand=transform([90, 0, 0], [0, 0, -4.5], .6))
header = json.dumps(dict(textures=textures, display=display), indent=2)
output.write_text(header[:-2] + ',\n  "elements": [\n    ' +
                  ',\n    '.join(json.dumps(part, separators=(',', ':')) for part in elements) +
                  '\n  ]\n}\n', encoding='utf-8')
