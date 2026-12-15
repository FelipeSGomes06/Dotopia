"""Previews of the Dotium torch and the reference implementation of its linking beam.

Run "python tools/dotium/dotium-torch-preview.py" from the repository root after dotium-torch.py.
It renders the block models with a small software rasterizer and writes PNG and MP4 files to
build/dotium-preview/tocha/. Cave blocks use the vanilla textures from the Minecraft jar in the
Gradle cache when it exists (local preview only). Nothing here runs in the game.

The "beam reference" section is the specification to port to Java: blocks, game ticks and linear
0-1 emission for an additive pass such as LanternLight.additive().
"""
import json
import math
import zipfile
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "src/main/resources/assets/dotopia"
OUT = ROOT / "build/dotium-preview/tocha"

# ------------------------------------------------------------------------------------------ beam reference
CORE = np.array([232, 252, 255]) / 255      # white-ice core
GLOW = np.array([123, 209, 255]) / 255      # LanternLight shaft colour
FRINGE = np.array([195, 148, 255]) / 255    # totem lilac, only at the rim
ACROSS = (-1, -.6, -.3, -.12, 0, .12, .3, .6, 1)
CYCLE = 48                                  # crystal texture cycle: 24 frames x 2 ticks
GROW, RETRACT = 14, 10                      # link and unlink, in ticks
SPEED, SPACING, MOTE = .12, 3.2, .22        # motes: blocks per tick, blocks apart, gaussian length
END = (.1, .4)                              # the beam fades in between these distances from a crystal


def smooth(edge0, edge1, x):
    t = min(1.0, max(0.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3 - 2 * t)


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def radii(distance):
    """Core and glow half-widths; both grow with camera distance so far links stay >= 1-2 px wide."""
    return max(.025, .001 * distance), max(.09, .0034 * distance)


def profile(u, distance, mote=False):
    """Emission (each channel <= 1) at u in [-1, 1] across the ribbon, and the glow half-width in blocks."""
    core, glow = radii(distance)
    if mote:
        core, glow = core * 1.8, glow * 1.5
    emission = CORE * math.exp(-(u * glow / core) ** 2) * (.78 if mote else .75) + GLOW * (1 - u * u) ** 2 * .22
    if not mote:
        emission = emission + FRINGE * .1 * math.exp(-((abs(u) - .72) / .16) ** 2)
    return emission, glow


def breath(t):
    return .8 + .2 * (.5 + .5 * math.cos(2 * math.pi * t / CYCLE))


def motes(length, t, phase):
    """Mote centres, measured from the older torch: they leave the newer one and flow home."""
    first = length - (SPEED * t + phase) % SPACING
    return [s for s in np.arange(first, 0, -SPACING) if 0 < s < length]


def link(older, newer, eye, t, age=math.inf, removed=None, older_removed=False, phase=0.0):
    """Additive quads (corners 4x3, emission 4x3) for one link, and the light reaching the older crystal.

    age: ticks since the link was made; the beam shoots out of the newer torch towards the older one.
    removed: ticks since one of the two torches was broken (None while both stand); the beam falls
    back into the torch that stays and fades. phase: per-link offset so neighbours are not in step.
    """
    a, b = np.asarray(older, float), np.asarray(newer, float)
    length = float(np.linalg.norm(b - a))
    axis = (b - a) / length
    fade, spark = breath(t), age < GROW
    span = (1 - ease(age / GROW), 1.0)
    if removed is not None:
        gone, spark = ease(removed / RETRACT), False
        span, fade = ((gone, 1.0) if older_removed else (0.0, 1 - gone)), fade * (1 - gone)
    lo, hi = span[0] * length, span[1] * length
    if hi - lo < .05:
        return [], 0.0

    def factor(s):
        f = smooth(*END, s) * smooth(*END, length - s)
        if lo > 0:
            f *= smooth(lo, lo + .3, s)
        if hi < length:
            f *= smooth(hi, hi - .3, s)
        return f

    def ribbon(stations, strength, mote=False):
        quads = []
        rows = []
        for s in stations:
            point = a + axis * s
            side = np.cross(axis, point - eye)
            side /= np.linalg.norm(side) or 1
            distance = float(np.linalg.norm(point - eye))
            row = []
            for u in ACROSS:
                emission, glow = profile(u, distance, mote)
                row.append((point + side * u * glow, emission * strength(s)))
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            for j in range(len(ACROSS) - 1):
                corners = (r0[j], r0[j + 1], r1[j + 1], r1[j])
                quads.append((np.array([c[0] for c in corners]), np.array([c[1] for c in corners])))
        return quads

    stations = {lo, hi, *np.arange(math.ceil(lo), hi, 1.0)}
    for edge in END + (.25,):
        stations |= {edge, length - edge}
    if lo > 0:
        stations |= {lo + .15, lo + .3}
    stations = sorted(s for s in stations if lo <= s <= hi)
    quads = ribbon(stations, lambda s: factor(s) * fade)

    centres = [(s, fade, MOTE) for s in motes(length, t, phase) if lo < s < hi]
    if spark:
        centres.append((lo, 1.0, .3))       # spark at the head of a growing beam
    # The older crystal flashes when the beam first reaches it and as each mote arrives.
    arrival = 1.4 * math.exp(-(age - GROW) / 5) if removed is None and age >= GROW else 0.0
    for centre, amplitude, sigma in centres:
        def strength(s, centre=centre, amplitude=amplitude, sigma=sigma):
            return amplitude * math.exp(-((s - centre) / sigma) ** 2) * smooth(*END, s) * smooth(*END, length - s)
        quads += ribbon([s for s in centre + sigma * np.arange(-3, 3.5) if lo <= s <= hi], strength, True)
        arrival += amplitude * math.exp(-(centre / .45) ** 2)
    return quads, arrival


def node(point, eye, right, up, intensity):
    """A four-pointed Dotium star at a linked crystal (triangles 3x3, emission 3x3)."""
    if intensity <= .01:
        return []
    p = np.asarray(point, float)
    rays = [right * .26, (right + up) * .06, up * .26, (up - right) * .06,
            -right * .26, -(right + up) * .06, -up * .26, (right - up) * .06]
    centre = CORE * min(1.0, intensity)
    return [(np.array([p, p + rays[i], p + rays[(i + 1) % 8]]), np.array([centre, CORE * 0, CORE * 0]))
            for i in range(8)]


# ------------------------------------------------------------------------------------------ models
def rotation_matrix(rotation):
    def turn(axis, degrees):
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]),
                "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
                "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]
    if "axis" in rotation:
        return turn(rotation["axis"], rotation["angle"])
    # CuboidRotation.EulerXYZRotation: Matrix4f.rotationZYX(z, y, x) = Rz * Ry * Rx.
    return turn("z", rotation.get("z", 0)) @ turn("y", rotation.get("y", 0)) @ turn("x", rotation.get("x", 0))


def face_corners(face, lo, hi):
    """Corners from the top-left of the texture window, as vanilla FaceBakery maps default UVs."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    return np.array({
        "south": [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
        "north": [(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)],
        "west": [(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)],
        "east": [(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)],
        "up": [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
        "down": [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)]}[face], float)


SHADE = {"up": 1, "down": .5, "north": .8, "south": .8, "west": .6, "east": .6}


def load_model(name):
    data = json.loads((A / f"models/block/{name}.json").read_text(encoding="utf-8"))
    faces = []
    for element in data["elements"]:
        lo, hi = np.array(element["from"]) / 16, np.array(element["to"]) / 16
        turn, origin = np.eye(3), np.zeros(3)
        if "rotation" in element:
            turn, origin = rotation_matrix(element["rotation"]), np.array(element["rotation"]["origin"]) / 16
        for face, spec in element["faces"].items():
            corners = (face_corners(face, lo, hi) - origin) @ turn.T + origin
            u0, v0, u1, v1 = (v / 16 for v in spec["uv"])
            shade = 1 if element.get("shade_direction_override") == "up" else SHADE[face]
            faces.append((corners, np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), spec["texture"][1:], shade))
    return faces


class Sheet:
    """An animated texture strip: frame(t) blends neighbours like "interpolate": true."""
    def __init__(self, path):
        image = np.asarray(Image.open(path).convert("RGBA"), np.float32) / 255
        self.size = image.shape[1]
        self.frames = image.reshape(-1, self.size, self.size, 4)
        meta = Path(str(path) + ".mcmeta")
        animation = json.loads(meta.read_text())["animation"] if meta.exists() else {}
        self.time, self.blend = animation.get("frametime", 1), animation.get("interpolate", False)

    def frame(self, t):
        f = t / self.time
        i, k = int(f) % len(self.frames), f - int(f)
        if not self.blend or k == 0:
            return self.frames[i]
        mixed = self.frames[i] * (1 - k) + self.frames[(i + 1) % len(self.frames)] * k
        mixed[..., 3] = self.frames[i][..., 3]
        return mixed


TORCH = {"torch": Sheet(A / "textures/block/dotium_torch.png"),
         "twinkle": Sheet(A / "textures/block/dotium_torch_twinkle.png")}
MODELS = {name: load_model(name) for name in ("dotium_torch", "dotium_wall_torch")}
FACING = {"east": 0, "south": 90, "west": 180, "north": 270}


def turn_y(points, facing):
    """Blockstate y rotation about the block centre: east (+x) turns towards south (+z)."""
    turn = math.radians(FACING[facing] if facing else 0)
    c, s = math.cos(turn), math.sin(turn)
    x, z = points[..., 0] - .5, points[..., 2] - .5
    return np.stack([x * c - z * s + .5, points[..., 1], x * s + z * c + .5], -1)


def placed(position, facing=None):
    """Faces of a torch block at an integer position; facing selects the wall model."""
    return [(turn_y(corners, facing) + position, uvs, texture, shade)
            for corners, uvs, texture, shade in MODELS["dotium_wall_torch" if facing else "dotium_torch"]]


def anchor(position, facing=None):
    """Beam end: crystal centre (8, 11, 8) of the floor model, leaned like the wall model."""
    x, y = 0.0, 11.0                        # after the vanilla wall shift, relative to its pivot
    if facing:
        a = math.radians(-22.5)
        x, y = x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
        point = np.array([x, 3.5 + y, 8]) / 16
    else:
        point = np.array([8, 11, 8]) / 16
    return turn_y(point, facing) + np.asarray(position, float)


# ------------------------------------------------------------------------------------------ rasterizer
def vanilla_textures():
    jars = sorted(Path.home().glob(".gradle/caches/fabric-loom/minecraftMaven/net/minecraft/minecraft-merged-deobf/26.4/*.jar"))
    out = {}
    for name in ("deepslate", "stone", "tuff", "cobbled_deepslate"):
        try:
            with zipfile.ZipFile(jars[0]) as jar, jar.open(f"assets/minecraft/textures/block/{name}.png") as f:
                out[name] = np.asarray(Image.open(f).convert("RGBA"), np.float32) / 255
        except (IndexError, KeyError, OSError):
            out[name] = np.full((16, 16, 4), .35, np.float32)
            out[name][..., 3] = 1
    return out


class View:
    def __init__(self, size, eye, target, fov=70):
        self.w, self.h = size
        self.eye = np.asarray(eye, float)
        forward = np.asarray(target, float) - self.eye
        forward /= np.linalg.norm(forward)
        self.right = np.cross(forward, [0, 1, 0])
        self.right /= np.linalg.norm(self.right)
        self.up = np.cross(self.right, forward)
        self.basis = np.stack([self.right, self.up, forward])
        self.focal = self.h / 2 / math.tan(math.radians(fov) / 2)
        self.rgb = np.zeros((self.h, self.w, 3), np.float32)
        self.depth = np.full((self.h, self.w), np.inf, np.float32)
        self.py, self.px = np.mgrid[0:self.h, 0:self.w].astype(np.float32) + .5

    def project(self, points):
        d = (points - self.eye) @ self.basis.T
        return np.stack([self.w / 2 + self.focal * d[:, 0] / d[:, 2], self.h / 2 - self.focal * d[:, 1] / d[:, 2], d[:, 2]], 1)

    def raster(self, triangle, attributes):
        s = self.project(triangle)
        if (s[:, 2] < .05).any():
            return None
        x0, x1 = max(0, int(s[:, 0].min())), min(self.w, int(math.ceil(s[:, 0].max())))
        y0, y1 = max(0, int(s[:, 1].min())), min(self.h, int(math.ceil(s[:, 1].max())))
        if x0 >= x1 or y0 >= y1:
            return None
        X, Y = self.px[y0:y1, x0:x1], self.py[y0:y1, x0:x1]
        (ax, ay), (bx, by), (cx, cy) = s[:, :2]
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-9:
            return None
        wa = ((cx - bx) * (Y - by) - (cy - by) * (X - bx)) / area
        wb = ((ax - cx) * (Y - cy) - (ay - cy) * (X - cx)) / area
        wc = 1 - wa - wb
        inside = (wa >= 0) & (wb >= 0) & (wc >= 0)
        if not inside.any():
            return None
        iz = 1 / s[:, 2]
        z = 1 / (wa * iz[0] + wb * iz[1] + wc * iz[2])
        values = (wa[..., None] * attributes[0] * iz[0] + wb[..., None] * attributes[1] * iz[1]
                  + wc[..., None] * attributes[2] * iz[2]) * z[..., None]
        inside &= z < self.depth[y0:y1, x0:x1]
        return (slice(y0, y1), slice(x0, x1)), inside, z, values

    def quad(self, corners, uvs, texture, light):
        normal = np.cross(corners[3] - corners[0], corners[1] - corners[0])
        if np.dot(normal, corners[0] - self.eye) >= 0:
            return
        attributes = np.concatenate([uvs, corners], 1)
        for tri in ((0, 1, 2), (0, 2, 3)):
            hit = self.raster(corners[list(tri)], attributes[list(tri)])
            if hit is None:
                continue
            region, inside, z, values = hit
            size = texture.shape[0]
            u = np.clip((values[..., 0] * size).astype(int), 0, size - 1)
            v = np.clip((values[..., 1] * size).astype(int), 0, size - 1)
            texel = texture[v, u]
            inside &= texel[..., 3] > .1
            color = texel[..., :3] * light(values[..., 2:5])
            self.rgb[region][inside] = color[inside]
            self.depth[region][inside] = z[inside]

    def glow(self, corners, emission):
        """Additive, depth-tested, no depth write."""
        for tri in ((0, 1, 2), (0, 2, 3)) if len(corners) == 4 else ((0, 1, 2),):
            hit = self.raster(corners[list(tri)], emission[list(tri)])
            if hit is not None:
                region, inside, _, values = hit
                self.rgb[region][inside] += values[inside]

    def image(self):
        return (np.clip(self.rgb, 0, 1) * 255).astype(np.uint8)


# ------------------------------------------------------------------------------------------ scenes
def cave(solid, textures):
    faces = []
    directions = {"up": (0, 1, 0), "down": (0, -1, 0), "north": (0, 0, -1), "south": (0, 0, 1),
                  "west": (-1, 0, 0), "east": (1, 0, 0)}
    for x, y, z in solid:
        patch = (x // 2 * 73856093 ^ z // 2 * 19349663 ^ y * 83492791) % 9
        texture = textures["tuff" if patch == 0 else "cobbled_deepslate" if patch == 1 else "deepslate" if y < 0 else "stone"]
        for face, (dx, dy, dz) in directions.items():
            if (x + dx, y + dy, z + dz) not in solid:
                corners = face_corners(face, (x, y, z), (x + 1, y + 1, z + 1))
                faces.append((corners, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float), texture, SHADE[face]))
    return faces


def lighting(lights):
    def light(points):
        level = np.full(points.shape[:-1], .03, np.float32)
        for p in lights:
            d = np.linalg.norm(points - p, axis=-1)
            level += np.clip(1 - d / 10, 0, 1) ** 2
        return (np.clip(level, 0, 1.1)[..., None] * np.array([.92, .95, 1.05])).astype(np.float32)
    return light


def draw_torches(view, torches, t):
    for position, facing in torches:
        for corners, uvs, texture, shade in placed(position, facing):
            view.quad(corners, uvs, TORCH[texture].frame(t), lambda points, shade=shade: shade)


def render(size, eye, target, solid, torches, links, t, textures, fov=70):
    """torches: [(position, facing)]; links: [(older index, newer index, link() keyword arguments)]."""
    view = View(size, eye, target, fov)
    anchors = [anchor(p, f) for p, f in torches]
    light = lighting(anchors)
    for corners, uvs, texture, shade in cave(solid, textures):
        view.quad(corners, uvs, texture, lambda points, shade=shade: shade * light(points))
    draw_torches(view, torches, t)
    incoming = [0.0] * len(torches)
    for older, newer, state in links:
        quads, arrival = link(anchors[older], anchors[newer], view.eye, t, phase=newer * 1.37 % SPACING, **state)
        for corners, emission in quads:
            view.glow(corners, emission)
        incoming[older] += arrival
    linked = {i for o, n, _ in links for i in (o, n)}
    for i, point in enumerate(anchors):
        if i in linked:
            for corners, emission in node(point, view.eye, view.right, view.up, .3 * breath(t) + .9 * incoming[i]):
                view.glow(corners, emission)
    return view.image()


CAMERA = ((-1.5, 2.8, -9.5), (10, .5, -1))


def write_video(path, frames, fps):
    imageio.mimwrite(path, frames, fps=fps, codec="libx264", quality=8, macro_block_size=1)


def path_scene(textures):
    solid = {(x, y, z) for x in range(-8, 30) for z in range(-16, 7) for y in (-1, 6)}
    solid |= {(x, y, 6) for x in range(-8, 30) for y in range(0, 6)}
    solid |= {(x, 0, z) for x, z in ((3, 2), (4, 2), (4, 3), (11, -6), (12, -6), (18, 3), (19, 3), (19, 4), (-2, -4))}
    solid |= {(x, 1, z) for x, z in ((4, 3), (19, 4))}
    torches = [((0, 0, -5), None), ((4, 0, -2), None), ((8, 0, -4), None), ((12, 0, -1), None),
               ((16, 2, 5), "north"), ((21, 0, 1), None)]
    eye, target = CAMERA
    frames = []
    place = 40          # the last torch is placed at this tick
    for frame in range(150):
        t = frame * 20 / 30
        shown = torches if t >= place else torches[:-1]
        links = [(i - 1, i, {}) for i in range(1, 5)]
        if t >= place:
            links.append((4, 5, {"age": t - place}))
        frames.append(render((960, 540), eye, target, solid, shown, links, t, textures))
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(frames[120]).save(OUT / "caminho.png")
    write_video(OUT / "caminho.mp4", frames, 30)
    return frames


def close_scene(textures):
    solid = {(x, -1, z) for x in range(-3, 4) for z in range(-3, 4)} | {(2, 0, 0), (2, 1, 0), (2, 0, 1), (2, 1, -1), (2, 0, -1)}
    torches = [((0, 0, 0), None), ((1, 1, 0), "west")]
    frames = []
    for frame in range(96):
        t = frame * 20 / 30
        angle = math.radians(200 + 50 * frame / 96)
        eye = (.6 + 2.1 * math.cos(angle), 1.55, .5 + 2.1 * math.sin(angle))
        frames.append(render((720, 720), eye, (.85, .85, .5), solid, torches, [(0, 1, {})], t, textures, 60))
    Image.fromarray(frames[0]).save(OUT / "detalhe.png")
    write_video(OUT / "detalhe.mp4", frames, 30)


def turnaround(textures):
    """Floor torch from four sides and the wall torch, on one sheet."""
    tiles = []
    for yaw, facing in ((200, None), (245, None), (290, None), (335, None), (250, "west")):
        position = (0, 0, 0) if facing is None else (0, 0, 0)
        solid = {(1, -1, 0), (1, 0, 0)} if facing else set()
        a = math.radians(yaw)
        centre = (.45, .62, .5) if facing else (.5, .45, .5)
        eye = (centre[0] + 1.35 * math.cos(a), centre[1] + .45, centre[2] + 1.35 * math.sin(a))
        view = View((360, 480), eye, centre, 50)
        view.rgb[:] = np.array([.08, .07, .11])
        for corners, uvs, texture, shade in cave(solid, textures):
            view.quad(corners, uvs, texture, lambda points, shade=shade: shade * .55)
        draw_torches(view, [(position, facing)], 0)
        tiles.append(view.image())
    sheet = np.concatenate(tiles, 1)
    Image.fromarray(sheet).save(OUT / "tocha.png")


def check():
    eye, older, newer = np.array([0, 2, -4.0]), (0, .7, 0), (6, .7, 0)
    assert link(older, newer, eye, 0, age=2)[0], "a new link starts as a short beam"
    assert link(older, newer, eye, 0, age=GROW)[1] >= 1.4, "the older crystal flashes on arrival"
    assert link(older, newer, eye, 0, removed=RETRACT)[0] == [], "a broken link is gone after retracting"
    half = link(older, newer, eye, 0, removed=RETRACT / 2, older_removed=True)[0]
    assert half and min(c[:, 0].min() for c, _ in half) > 1, "it falls back into the torch that stays"


if __name__ == "__main__":
    check()
    OUT.mkdir(parents=True, exist_ok=True)
    blocks = vanilla_textures()
    turnaround(blocks)
    close_scene(blocks)
    path_scene(blocks)
    print("previews in", OUT)
