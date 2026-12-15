"""Dotium torch: floor, wall and item models plus their animated textures.

Run "python tools/dotium/dotium-torch.py" from the repository root. The beam reference and the
previews are in tools/dotium/dotium-torch-preview.py. Coordinates are model units (1/16 block).
"""
import json
import math
from pathlib import Path

from PIL import Image

A = Path(__file__).resolve().parents[2] / "src/main/resources/assets/dotopia"
FRAMES = 24
SIDES = ("north", "south", "west", "east")
FACES = SIDES + ("up", "down")

# Palette of DotiumSprites.java, DotiumTotem.java and the sword hilt in dotium-pulse.py.
WHITE, ICE, AQUA, DEEP = 0xffffff, 0xb9f8ff, 0x5fe6f5, 0x429ab9
LILAC, LIGHT, PEARL, SHADE, MID = 0xede1ff, 0xd8dcf8, 0xf6f7ff, 0x8184ac, 0xb4bbda
HILT_EDGE, HILT_DARK, HILT, HILT_LIGHT = 0x2c2b3e, 0x393850, 0x56516e, 0x887ca3
GUARD_SHADE, GUARD, GUARD_LIGHT = 0x8277a1, 0xcdb5ef, 0xe2ceff
SPARK_EDGE = 0xaffbff

# Side faces sample a vertical strip by model height (V = top - y), so the glint climbs every
# crystal box together. Caps sample a square around a fixed centre. Values are UV units (0-16).
STRIP = {"crystal": (2, 14.4), "ice": (6, 14.4), "metal": (10, 16), "alloy": (14, 16)}
CAP = {"crystal": (10, 2), "metal": (2, 10), "alloy": (6, 10)}
# Visual centre of the crystal: the beam starts and ends here.
ANCHOR = (8, 11, 8)
# Vanilla template_torch_wall: shift the floor torch into the west wall, then lean it east.
WALL_SHIFT, WALL_PIVOT, WALL_TILT = (-8, 3.5, 0), (0, 3.5, 8), -22.5

parts = []


def box(material, lo, hi, light=0, rot=(0, 0, 0), origin=None, faces=FACES, glow=False):
    origin = origin or [(a + b) / 2 for a, b in zip(lo, hi)]
    parts.append(dict(material=material, lo=list(lo), hi=list(hi), light=light, rot=list(rot),
                      origin=list(origin), faces=faces, glow=glow or material in ("crystal", "twinkle")))


# Wrapped shaft on a flared foot, like the sword hilt, with two lilac Dotium bands.
box("metal", [6.75, 0, 6.75], [9.25, .75, 9.25])
box("metal", [7.1, .75, 7.1], [8.9, 7.5, 8.9], faces=SIDES)
box("alloy", [6.85, 2.25, 6.85], [9.15, 3, 9.15])
box("alloy", [6.85, 4.5, 6.85], [9.15, 5, 9.15])
# Socket and four prongs leaning out of its corners.
box("metal", [6.4, 7.5, 6.4], [9.6, 8.6, 9.6], light=6)
for x, z, yaw in ((9.25, 9.25, 45), (6.75, 9.25, -45), (9.25, 6.75, 135), (6.75, 6.75, -135)):
    box("alloy", [x - .35, 8.1, z - .35], [x + .35, 10.2, z + .35], 9, (22, yaw, 0), (x, 8.1, z))
# Raw Dotium spire turned 45 degrees, with two smaller fragments leaning out of the cluster.
box("crystal", [6.95, 8.2, 6.95], [9.05, 12.4, 9.05], 15, (0, 45, 0), (8, 10, 8))
box("crystal", [7.35, 12.4, 7.35], [8.65, 13.6, 8.65], 15, (0, 45, 0), (8, 13, 8))
box("crystal", [7.75, 13.6, 7.75], [8.25, 14.2, 8.25], 15, (0, 45, 0), (8, 14, 8))
box("crystal", [8.3, 8.3, 7.5], [9.3, 10.8, 8.5], 15, (0, 20, -26), (8.8, 8.3, 8))
box("crystal", [6.9, 8.3, 7.55], [7.8, 10.1, 8.45], 15, (-16, -30, 22), (7.35, 8.3, 8))
# Twinkling stars on two crossed planes, animated by their own texture.
box("twinkle", [4, 8, 8], [12, 16, 8], 15, faces=("north", "south"))
box("twinkle", [8, 8, 4], [8, 16, 12], 15, faces=("west", "east"))


def face_uv(part, face):
    part = part.get("floor", part)          # the wall torch keeps the floor torch's mapping
    lo, hi, material = part["lo"], part["hi"], part["material"]
    if material == "twinkle":
        return [0, 0, 16, 16]
    across = hi[2] - lo[2] if face in ("west", "east") else hi[0] - lo[0]
    if face in ("up", "down"):
        u, v = CAP[material]
        deep = hi[2] - lo[2]
        uv = [u - across / 2, v - deep / 2, u + across / 2, v + deep / 2]
    else:
        # Alternate light and icy facets so every view of the turned spire shows both.
        if material == "crystal" and face in ("west", "east"):
            material = "ice"
        u, top = STRIP[material]
        uv = [u - across / 2, top - hi[1], u + across / 2, top - lo[1]]
    assert all(0 <= value <= 16 for value in uv), (part, face, uv)
    return [round(value, 4) for value in uv]


def rotate_z(point, pivot, degrees):
    a = math.radians(degrees)
    x, y = point[0] - pivot[0], point[1] - pivot[1]
    return [pivot[0] + x * math.cos(a) - y * math.sin(a), pivot[1] + x * math.sin(a) + y * math.cos(a), point[2]]


def on_wall(point):
    return rotate_z([p + s for p, s in zip(point, WALL_SHIFT)], WALL_PIVOT, WALL_TILT)


def to_wall(part):
    # Elements rotate as Rz * Ry * Rx about one origin, so the wall lean is added to z and the
    # element is moved so its own origin lands where the leaned floor torch puts it.
    moved = on_wall(part["origin"])
    shift = [m - o for m, o in zip(moved, part["origin"])]
    x, y, z = part["rot"]
    return dict(part, floor=part, lo=[a + s for a, s in zip(part["lo"], shift)], hi=[a + s for a, s in zip(part["hi"], shift)],
                origin=moved, rot=[x, y, z + WALL_TILT])


def element(part, floor):
    out = {"from": [round(v, 4) for v in part["lo"]], "to": [round(v, 4) for v in part["hi"]]}
    turned = [(axis, angle) for axis, angle in zip("xyz", part["rot"]) if angle]
    if turned:
        rotation = {"origin": [round(v, 4) for v in part["origin"]]}
        if len(turned) == 1:
            rotation.update(axis=turned[0][0], angle=turned[0][1])
        else:
            rotation.update(zip("xyz", part["rot"]))
        out["rotation"] = rotation
    if part["glow"]:
        out["shade_direction_override"] = "up"
    if part["light"]:
        out["light_emission"] = part["light"]
    faces = {}
    for face in part["faces"]:
        faces[face] = {"uv": face_uv(part, face), "texture": "#twinkle" if part["material"] == "twinkle" else "#torch"}
        if floor and face == "down" and part["lo"][1] == 0:
            faces[face]["cullface"] = "down"
    out["faces"] = faces
    return out


def write_json(path, data, elements=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2)
    if elements:
        text = text[:-2] + ',\n  "elements": [\n    ' + ',\n    '.join(
            json.dumps(e, separators=(",", ":")) for e in elements) + "\n  ]\n}"
    path.write_text(text + "\n", encoding="utf-8")


def transform(rotation, translation, scale):
    return dict(rotation=rotation, translation=translation, scale=[scale] * 3)


def models():
    textures = {"torch": "dotopia:block/dotium_torch", "twinkle": "dotopia:block/dotium_torch_twinkle",
                "particle": "#torch"}
    header = {"ambientocclusion": False, "textures": textures}
    write_json(A / "models/block/dotium_torch.json", header, [element(p, True) for p in parts])
    write_json(A / "models/block/dotium_wall_torch.json", header, [element(to_wall(p), False) for p in parts])
    # Starting values only: tune them in HeldItemScenes once the item is registered.
    display = dict(gui=transform([18, -38, 0], [0, -.5, 0], 1.0),
                   ground=transform([0, 0, 0], [0, 2.5, 0], .6),
                   fixed=transform([0, 180, 0], [0, 0, 0], .9),
                   firstperson_righthand=transform([0, -24, 8], [-1, 3.5, 0], .72),
                   firstperson_lefthand=transform([0, -24, 8], [-1, 3.5, 0], .72),
                   thirdperson_righthand=transform([85, 30, 0], [0, 2.5, 2], .68),
                   thirdperson_lefthand=transform([85, 30, 0], [0, 2.5, 2], .68))
    write_json(A / "models/item/dotium_torch.json", {"parent": "dotopia:block/dotium_torch", "display": display})
    write_json(A / "items/dotium_torch.json", {"model": {"type": "minecraft:model", "model": "dotopia:item/dotium_torch"}})
    write_json(A / "blockstates/dotium_torch.json", {"variants": {"": {"model": "dotopia:block/dotium_torch"}}})
    facing = {"east": 0, "south": 90, "west": 180, "north": 270}
    write_json(A / "blockstates/dotium_wall_torch.json", {"variants": {
        f"facing={side}": dict(model="dotopia:block/dotium_wall_torch", **({"y": y} if y else {}))
        for side, y in facing.items()}})


def mix(a, b, t):
    t = min(1.0, max(0.0, t))
    return tuple(round((a >> s & 255) + ((b >> s & 255) - (a >> s & 255)) * t) for s in (16, 8, 0))


def pack(rgb):
    return rgb[0] << 16 | rgb[1] << 8 | rgb[2]


def smooth(edge0, edge1, x):
    t = min(1.0, max(0.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def crystal(px, py, frame, icy):
    across = (px % 8 + .5) / 2 - 2        # units from the strip centre
    height = 14.4 - (py + .5) / 2           # model height sampled by this row
    rise = smooth(8.2, 14.2, height)
    if icy:
        color = pack(mix(DEEP, AQUA, rise * 1.6))
        color = pack(mix(color, ICE, rise * 1.6 - .9))
        if across * .9 - (height - 11) * .4 > .15:
            color = pack(mix(color, LIGHT, .55))
        if abs(across + .35 - (height - 11) * .28) < .28:
            color = WHITE
    else:
        color = pack(mix(MID, PEARL, rise * 2.2))
        if across * .8 + (height - 11) * .35 > 0:
            color = pack(mix(color, LILAC, .8))
        if abs(across - .2 + (height - 11) * .3) < .3:
            color = AQUA if abs(across - .2 + (height - 11) * .3) > .12 else ICE
        color = pack(mix(color, WHITE, rise * 2 - 1.4))
    return glint(color, height + .45 * across, frame)


def glint(color, height, frame):
    # One sweep climbs the spire per 2.4 s cycle; the whole crystal breathes on the same cycle.
    phase = frame / FRAMES
    pulse = .5 + .5 * math.cos(2 * math.pi * phase)
    if (color & 255) - (color >> 16) > 60:
        color = pack(mix(color, ICE, .3 * pulse))
    d = height - (6.2 + 9.5 * phase)
    return pack(mix(color, WHITE, .7 * math.exp(-d * d / .35) + .14 * math.exp(-d * d / 3) + .1 * pulse))


def metal(px, py):
    across = (px + .5) / 2 - 10
    height = 16 - (py + .5) / 2
    if height > 8.05:                       # socket rim
        return GUARD_SHADE if across < .4 else HILT
    if height > 7.5:                        # socket wall
        return HILT_LIGHT if -.9 < across < -.4 else HILT_DARK
    if height < .75:                        # foot
        return HILT if across < 0 else HILT_DARK
    wrap = ((px + py) // 3) % 2             # the sword's crossed grip wrap
    color = HILT_LIGHT if wrap else HILT
    if across > .35:
        color = HILT_DARK if wrap else HILT_EDGE
    elif -.55 < across < -.1 and wrap:
        color = pack(mix(HILT_LIGHT, GUARD, .45))
    return color


def alloy(px, py):
    across = (px + .5) / 2 - 14
    height = 16 - (py + .5) / 2
    color = GUARD_SHADE if across > .4 else GUARD_LIGHT if -.5 < across < 0 else GUARD
    if height > 9.4:                        # prong tips catch the crystal light
        color = pack(mix(color, PEARL, .6))
    elif int(height * 2) % 2:
        color = pack(mix(color, GUARD_SHADE, .35))
    return color


def ring(px, py, centre, colors, steps):
    r = max(abs(px + .5 - centre[0]), abs(py + .5 - centre[1])) / 2
    return next(c for c, limit in zip(colors, steps) if r <= limit)


def torch_texture():
    sheet = Image.new("RGBA", (32, 32 * FRAMES))
    for frame in range(FRAMES):
        for py in range(32):
            for px in range(32):
                if py < 16 and px < 16:
                    color = crystal(px, py, frame, px >= 8)
                elif py < 8 and px < 24:
                    color = glint(ring(px, py, (20, 4), (WHITE, ICE, PEARL, LILAC), (.45, .8, 1.2, 9)), 14.2, frame)
                elif 16 <= px < 24:
                    color = metal(px, py)
                elif px >= 24:
                    color = alloy(px, py)
                elif 16 <= py < 24:
                    color = (ring(px, py, (4, 20), (HILT_EDGE, GUARD_SHADE, HILT), (.9, 1.25, 9)) if px < 8 else
                             ring(px, py, (12, 20), (GUARD_LIGHT, GUARD, GUARD_SHADE), (.6, 1.0, 9)))
                else:
                    continue
                sheet.putpixel((px, py + frame * 32), (color >> 16, color >> 8 & 255, color & 255, 255))
    return sheet


def twinkle_texture():
    # Three stars beside and above the spire, each lit for 6 of 24 frames, in turn.
    stars = ((12, 4, 0), (3, 9, 8), (9, 1, 16))
    sheet = Image.new("RGBA", (16, 16 * FRAMES))
    for frame in range(FRAMES):
        for x0, y0, start in stars:
            size = (0, 1, 2, 3, 2, 1)[(frame - start) % FRAMES] if (frame - start) % FRAMES < 6 else -1
            pixels = {(0, 0): WHITE} if size >= 0 else {}
            for d in range(1, size + 1):
                for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                    pixels[dx, dy] = WHITE if d == 1 and size > 1 else SPARK_EDGE
            if size == 3:
                pixels.update({(dx, dy): SPARK_EDGE for dx in (-1, 1) for dy in (-1, 1)})
            for (dx, dy), c in pixels.items():
                if 0 <= x0 + dx < 16 and 0 <= y0 + dy < 16:
                    sheet.putpixel((x0 + dx, y0 + dy + frame * 16), (c >> 16, c >> 8 & 255, c & 255, 255))
    return sheet


def textures():
    out = A / "textures/block"
    out.mkdir(parents=True, exist_ok=True)
    torch_texture().save(out / "dotium_torch.png")
    write_json(out / "dotium_torch.png.mcmeta", {"animation": {"frametime": 2, "interpolate": True}})
    twinkle_texture().save(out / "dotium_torch_twinkle.png")
    write_json(out / "dotium_torch_twinkle.png.mcmeta", {"animation": {"frametime": 2}})


def anchors():
    """Beam anchors in block coordinates, for the floor torch and each wall facing."""
    floor = [v / 16 for v in ANCHOR]
    x, y, z = (v / 16 for v in on_wall(ANCHOR))
    # Blockstate y rotation turns east (+x) towards south (+z), clockwise seen from above.
    walls = {"east": (x, y, z), "south": (1 - z, y, x), "west": (1 - x, y, 1 - z), "north": (z, y, 1 - x)}
    return floor, walls


if __name__ == "__main__":
    models()
    textures()
    floor, walls = anchors()
    print("floor anchor", [round(v, 4) for v in floor])
    for side, point in walls.items():
        print(f"wall {side} anchor", [round(v, 4) for v in point])
