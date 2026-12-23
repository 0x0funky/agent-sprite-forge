"""Building kit for HD-2D stages. Runs inside Blender (hd2d_stage.py starts it); nothing here needs an add-on.

The look comes from four rules, and every helper below keeps them:

  1. One cell size. A stage has CELLS texture cells to a unit, and every surface is cut into quads of exactly one
     cell, so stone, sand and wood show square facets of the same size as the figures' pixels, at every angle.
  2. Painted colour, real light. Textures carry colour only (painted in even light); the relief comes from the
     texture's own height map, and all light and shadow comes from lamps.
  3. Figures are flat pictures that stand on their feet, parallel to the picture plane, with a light map: they take
     light from the front by their normals and light from behind only on their rim cells.
  4. Depth is air. Fog, a shallow focus and three planes (dark foreground, lit stage, pale distance) do the rest.

A stage script is plain Python with one function, build(stage). x runs right, y away from the camera, z up.
"""
from __future__ import annotations

import json
import math
import sys
from contextlib import contextmanager
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

CELLS = 32.0
FLASH = 3.0             # light of a figure that is struck
PALE = .22              # how white its colours turn
AWAY = -500.0           # drawings that do not show wait this deep below the stage: hide_render would make Blender set up
                        # the whole scene anew for every change of a drawing, about 1.5 seconds a frame


# ------------------------------------------------------------------ numbers and noise
def linear(colour: str) -> tuple[float, float, float]:
    """#rrggbb (sRGB) as linear light."""
    value = colour.lstrip("#")
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in channels)


def smooth(low: float, high: float, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, y, seed: int = 0):
    """Smooth value noise in 0..1 with one bump a unit."""
    table = np.random.default_rng(seed).random((64, 64))
    x, y = np.asarray(x, float), np.asarray(y, float)
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    at = lambda a, b: table[b % 64, a % 64]  # noqa: E731
    return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v


def outward(points):
    """Normals of a grid of points (rows, columns, 3)."""
    normal = np.cross(np.gradient(points, axis=1), np.gradient(points, axis=0))
    return normal / (np.linalg.norm(normal, axis=-1, keepdims=True) + 1e-9)


def grid(rows: int, columns: int):
    return np.mgrid[:rows + 1, :columns + 1]


def grid_quads(rows: int, columns: int):
    index = np.arange((rows + 1) * (columns + 1)).reshape(rows + 1, columns + 1)
    return np.stack([index[:-1, :-1], index[:-1, 1:], index[1:, 1:], index[1:, :-1]], -1)


def at_corners(cells):
    """A value a cell -> a value a corner (wrapping)."""
    return (cells + np.roll(cells, 1, 0) + np.roll(cells, 1, 1) + np.roll(np.roll(cells, 1, 0), 1, 1)) / 4


def step(steps, second: float):
    """What is on at a moment: step([(0, "crouch"), (.12, "leap"), (.30, "land")], .2) -> "leap"."""
    now = steps[0][1]
    for start, what in steps:
        if second >= start:
            now = what
    return now


def loop(name: str, count: int, second: float, rate: float = 8.0) -> str:
    """The drawing of a loop: loop("idle", 8, second) -> "idle_0" ... "idle_7"."""
    return f"{name}_{int(second * rate) % count}"


def between(second: float, start: float, end: float) -> float:
    """0 before start, 1 after end, soft in between."""
    return float(smooth(start, end, second)) if end > start else float(second >= start)


def along(keys, second: float) -> np.ndarray:
    """A smooth way through keys [(second, (x, y, z)), ...], for the camera: it rests at both ends and never swings past a
    turning point."""
    times = np.array([key[0] for key in keys], float)
    values = np.array([key[1] for key in keys], float)
    last = len(times) - 1
    if second <= times[0] or not last:
        return values[0]
    if second >= times[last]:
        return values[last]

    def slope(k):
        if k in (0, last):
            return np.zeros(values.shape[1])
        before = (values[k] - values[k - 1]) / (times[k] - times[k - 1])
        after = (values[k + 1] - values[k]) / (times[k + 1] - times[k])
        mean = (values[k + 1] - values[k - 1]) / (times[k + 1] - times[k - 1])
        most = 3 * np.minimum(np.abs(before), np.abs(after))                 # steeper, and the way would swing past a key
        return np.where(before * after > 0, np.clip(mean, -most, most), 0)
    i = int(np.searchsorted(times, second, "right")) - 1
    span = times[i + 1] - times[i]
    u = (second - times[i]) / span
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * values[i] + (u ** 3 - 2 * u ** 2 + u) * span * slope(i)
            + (-2 * u ** 3 + 3 * u ** 2) * values[i + 1] + (u ** 3 - u ** 2) * span * slope(i + 1))


def shaken(blows, second: float) -> np.ndarray:
    """What blows [(second, size, how long), ...] do to the camera, to add to its place: a quick tremble that dies away."""
    move = np.zeros(3)
    for start, size, long in blows:
        if start <= second < start + long:
            move += size * (1 - (second - start) / long) ** 2 * np.array([math.sin(second * 97 + start), 0, .8 * math.sin(second * 83 + 1.7)])
    return move


def outlines(gone) -> list[np.ndarray]:
    """The edges between stone and open cells of a painted wall, as lines of corner points (column, row from the top) with
    the stone on their left; a line that ends where it began is closed."""
    rows, columns = gone.shape
    nexts: dict[tuple[int, int], list[tuple[int, int]]] = {}
    stone = ~gone
    for r, c in zip(*np.nonzero(stone[:, :-1] & gone[:, 1:])):              # open on the right: upwards
        nexts.setdefault((c + 1, r + 1), []).append((c + 1, r))
    for r, c in zip(*np.nonzero(gone[:, :-1] & stone[:, 1:])):              # open on the left: downwards
        nexts.setdefault((c + 1, r), []).append((c + 1, r + 1))
    for r, c in zip(*np.nonzero(stone[:-1] & gone[1:])):                    # open below: to the right
        nexts.setdefault((c, r + 1), []).append((c + 1, r + 1))
    for r, c in zip(*np.nonzero(gone[:-1] & stone[1:])):                    # open above: to the left
        nexts.setdefault((c + 1, r + 1), []).append((c, r + 1))
    ends = {end for targets in nexts.values() for end in targets}
    starts = [point for point in nexts if point not in ends]
    lines = []
    while nexts:
        point = next((p for p in starts if p in nexts), None) or next(iter(nexts))
        line = [point]
        while point in nexts:
            targets = nexts[point]
            point = targets.pop()
            if not targets:
                del nexts[line[-1]]
            line.append(point)
            if point == line[0]:
                break
        lines.append(np.array(line, float))
    return lines


class Drawings:
    """All drawings of one figure or effect; one of them shows, or none."""

    def __init__(self, things: dict):
        self.things = things
        self.places = {pose: thing.matrix_world.translation.copy() for pose, thing in things.items()}
        self.shown = None
        for thing in things.values():
            self._put(thing, (0, 0, AWAY))

    @staticmethod
    def _put(thing, at, turned=None):
        place = Matrix.Translation(Vector(at)) @ (turned or thing.matrix_world.to_3x3()).to_4x4()
        if place != thing.matrix_world:
            thing.matrix_world = place

    def __contains__(self, pose) -> bool:
        return str(pose) in self.things

    def show(self, pose, at=None, *, tint=(1, 1, 1), flash: float = 0.0, turn: float | None = None):
        """Show one drawing, at a new place if `at` is given. tint multiplies its colours, flash 0..1 lets it light up white,
        turn lays it on its side (degrees, clockwise): only for effects and loose things, whose cells may stand askew."""
        pose = str(pose)
        if pose not in self.things:
            raise ValueError(f"no drawing {pose!r}; there are {', '.join(sorted(self.things))}")
        if self.shown != pose:
            self.hide()
            self.shown = pose
        thing, turned = self.things[pose], None
        if at is not None:
            self.places[pose] = Vector(at)
        if turn is not None:
            pitch = thing.get("pitch", None)
            if pitch is None:
                pitch = thing["pitch"] = thing.matrix_world.to_euler().x
            turned = Euler((pitch, 0, 0)).to_matrix() @ Euler((0, math.radians(turn), 0)).to_matrix()
        self._put(thing, self.places[pose], turned)
        colour = (*tint, 1 - min(1.0, max(0.0, flash)))
        if any(abs(a - b) > 1e-6 for a, b in zip(thing.color, colour)):
            thing.color = colour
        return thing

    def play(self, second: float, rate: float = 12.0, **place):
        """An effect once, its stages 0, 1, 2 ... from second 0 on; before and after it nothing shows."""
        stage = int(second * rate)
        if second >= 0 and str(stage) in self.things:
            self.show(stage, **place)
        else:
            self.hide()

    def hide(self):
        if self.shown is not None:
            self._put(self.things[self.shown], (0, 0, AWAY))
            self.shown = None


# ------------------------------------------------------------------ the stage
class Stage:
    """Everything a stage script needs. `pictures` is the folder hd2d_pictures.py wrote."""

    def __init__(self, pictures: str | Path, *, pitch: float = 11.0, view: float = 28.0,
                 eye=(0.0, -19.6, 5.9)):
        self.pictures = Path(pictures)
        self.records = json.loads((self.pictures / "pictures.json").read_text(encoding="utf-8"))["pictures"]
        self.pitch = math.radians(pitch)
        self.view = math.radians(view)
        self.eye = eye
        self.lights: dict[str, bpy.types.Object] = {}
        self.standing: list[bpy.types.Object] = []
        self.unseen: set[str] = set()            # air and light cutters: nothing a camera can stand in front of
        self.backdrop: bpy.types.Object | None = None
        self.backdrop_height, self.covered = 1.0, 0.0
        self.ground_height = lambda x, y: 0.0
        self.cast: dict[str, dict] = {}          # the sets and effects that move, with their size and light (for hd2d_page.py)
        self.glows: dict[str, tuple] = {}        # everything that is light itself: (its node, its power)
        self.wet = 0.0                           # the wettest ground of the stage
        self._values: dict[str, np.ndarray] = {}
        self._place = Matrix.Identity(4)
        self._thing: str | None = None

    # -------------------------------------------------------------- pictures and materials
    def picture(self, name: str, data: bool = False):
        key = f"{name}|data" if data else name
        image = bpy.data.images.get(key)
        if image is None:
            image = bpy.data.images.load(str(self.pictures / f"{name}.png"))
            image.name = key
            image.colorspace_settings.name = "Non-Color" if data else "sRGB"
            image.alpha_mode = "CHANNEL_PACKED"
        return image

    def _texture(self, tree, name: str, data: bool = False, edge: str = "REPEAT"):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = self.picture(name, data)
        node.interpolation = "Closest"
        node.extension = edge
        return node

    @staticmethod
    def _tree(name: str):
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        tree = material.node_tree
        tree.nodes.clear()
        return material, tree, tree.nodes.new("ShaderNodeOutputMaterial")

    @staticmethod
    def _tone(tree, socket, tint, saturation: float, value: float):
        hue = tree.nodes.new("ShaderNodeHueSaturation")
        hue.inputs["Saturation"].default_value = saturation
        hue.inputs["Value"].default_value = value
        tree.links.new(socket, hue.inputs["Color"])
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        tree.links.new(hue.outputs[0], mix.inputs[6])
        mix.inputs[7].default_value = (*tint, 1)
        return mix.outputs[2]

    def material(self, name: str, picture: str | None = None, *, rough=.75, shine=.3, bump=.8, tint=(1, 1, 1),
                 saturation=1.0, value=1.0, deep=1.0, wet=0.0, glow_power=0.0, glow_tint=(1, 1, 1)):
        """A painted surface. deep > 1 darkens the darks of the painting (joints, cracks); wet lowers the roughness
        of the high cells, so light runs over them; glow_power lets the cells of its light map (NAME_e) shine."""
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        picture = picture or name
        if glow_power and not (self.pictures / f"{picture}_e.png").is_file():
            raise ValueError(f"{picture} has no cells that are light: give its wall a \"light\" map in the plan of hd2d_pictures.py, "
                             "or leave glow_power out")
        material, tree, out = self._tree(name)
        link = tree.links.new
        surface = tree.nodes.new("ShaderNodeBsdfPrincipled")
        gamma = tree.nodes.new("ShaderNodeGamma")
        gamma.inputs[1].default_value = deep
        link(self._texture(tree, picture).outputs[0], gamma.inputs[0])
        link(self._tone(tree, gamma.outputs[0], tint, saturation, value), surface.inputs["Base Color"])
        surface.inputs["Roughness"].default_value = rough
        surface.inputs["Specular IOR Level"].default_value = shine
        if bump:
            normal = tree.nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value = bump
            link(self._texture(tree, f"{picture}_n", True).outputs[0], normal.inputs["Color"])
            link(normal.outputs[0], surface.inputs["Normal"])
        if wet:
            self.wet = max(self.wet, wet)
            reach = tree.nodes.new("ShaderNodeMapRange")
            reach.inputs["To Min"].default_value = rough + .15
            reach.inputs["To Max"].default_value = rough - wet
            link(self._texture(tree, f"{picture}_h", True).outputs[0], reach.inputs["Value"])
            link(reach.outputs[0], surface.inputs["Roughness"])
        shown = surface.outputs[0]
        if glow_power:
            light, only = tree.nodes.new("ShaderNodeEmission"), tree.nodes.new("ShaderNodeMix")
            only.data_type, only.blend_type = "RGBA", "MULTIPLY"
            only.inputs[0].default_value = 1.0
            link(self._tone(tree, self._texture(tree, picture).outputs[0], glow_tint, 1, 1), only.inputs[6])
            link(self._texture(tree, f"{picture}_e", True).outputs[0], only.inputs[7])
            link(only.outputs[2], light.inputs[0])
            light.inputs[1].default_value = glow_power
            self.glows[name] = (light, glow_power)
            both = tree.nodes.new("ShaderNodeAddShader")
            link(shown, both.inputs[0])
            link(light.outputs[0], both.inputs[1])
            shown = both.outputs[0]
        link(shown, out.inputs[0])
        return material

    def glow(self, name: str, colour: str, power: float):
        """A surface that is light itself."""
        material, tree, out = self._tree(name)
        light = tree.nodes.new("ShaderNodeEmission")
        light.inputs[0].default_value = (*linear(colour), 1)
        light.inputs[1].default_value = power
        self.glows[name] = (light, power)
        tree.links.new(light.outputs[0], out.inputs[0])
        return material

    # -------------------------------------------------------------- shapes, one quad a cell
    @contextmanager
    def placed(self, at=(0, 0, 0), *, turn: float = 0.0, lean: float = 0.0, tip: float = 0.0, scale: float = 1.0):
        """Everything built inside stands at `at`: turn round z, lean to the side, tip forward (degrees)."""
        before = self._place
        rotation = Euler((math.radians(tip), math.radians(lean), math.radians(turn)), "XYZ").to_matrix().to_4x4()
        self._place = before @ Matrix.Translation(Vector(at)) @ rotation @ Matrix.Scale(scale, 4)
        try:
            with self.one_thing(f"placed {len(bpy.data.objects)}"):
                yield self
        finally:
            self._place = before

    @contextmanager
    def one_thing(self, name: str):
        """Everything built inside belongs together (a lantern of post, roof and flame): a page keeps it as one layer.
        placed() does this by itself."""
        before = self._thing
        self._thing = before or name
        try:
            yield self
        finally:
            self._thing = before

    def mesh(self, name: str, points, quads, uv=None, material=None):
        points, quads = np.asarray(points, np.float32), np.asarray(quads, np.int32)
        data = bpy.data.meshes.new(name)
        data.vertices.add(len(points))
        data.vertices.foreach_set("co", points.ravel())
        data.loops.add(quads.size)
        data.loops.foreach_set("vertex_index", quads.ravel())
        data.polygons.add(len(quads))
        data.polygons.foreach_set("loop_start", np.arange(0, quads.size, 4, dtype=np.int32))
        if uv is not None:
            data.uv_layers.new(name="UV").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
        data.polygons.foreach_set("use_smooth", np.zeros(len(quads), bool))
        data.update(calc_edges=True)
        data.validate()
        thing = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(thing)
        thing.matrix_world = self._place.copy()
        thing["thing"], thing["kind"] = self._thing or thing.name, "mesh"
        if material:
            data.materials.append(material)
        return thing

    def values(self, file: str):
        """A map as numbers 0..1, rows from the top: NAME_h heights, NAME_o open cells, NAME_d what stands out."""
        if file not in self._values:
            image = self.picture(file, True)
            width, height = image.size
            values = np.empty(width * height * 4, np.float32)
            image.pixels.foreach_get(values)
            self._values[file] = values.reshape(height, width, 4)[::-1, :, 0]
        return self._values[file]

    def heights(self, picture: str):
        return self.values(f"{picture}_h")

    def surface(self, name: str, points, normals, picture: str, material, *, relief=.05, shift=(0, 0),
                closed=False, holes=None):
        """A grid of points (row 0 = lowest) dressed in a texture: one quad a cell, raised by the height map.
        holes: a mask (rows, columns) of cells that are left open."""
        rows, columns = points.shape[0] - 1, points.shape[1] - 1
        cells = self.heights(picture)
        tall, wide = cells.shape
        row, column = grid(rows, columns)
        lift = at_corners(cells)[(tall - (row + shift[1])) % tall, (column + shift[0]) % wide]
        if closed:
            lift[:, -1] = lift[:, 0]
        points = points + normals * ((lift - .5) * relief)[..., None]
        quads = grid_quads(rows, columns)
        u, v = (column + shift[0]) / wide, (row + shift[1]) / tall
        uv = np.stack([np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1) for k in (u, v)], -1)
        if holes is not None:
            quads, uv = quads[~holes], uv[~holes]
        return self.mesh(name, points.reshape(-1, 3), quads.reshape(-1, 4), uv.reshape(-1, 4, 2), material)

    def floor(self, name: str, x, y, picture: str, material, *, height=0.0, relief=.06, shift=(0, 0)):
        """Level ground from x[0]..x[1], y[0]..y[1]; height = a number or a function of (X, Y)."""
        columns, rows = int((x[1] - x[0]) * CELLS), int((y[1] - y[0]) * CELLS)
        row, column = grid(rows, columns)
        across, away = x[0] + column / CELLS, y[0] + row / CELLS
        up = height(across, away) if callable(height) else np.full(across.shape, float(height))
        points = np.stack([across, away, up], -1)
        normals = np.zeros_like(points)
        normals[..., 2] = 1
        thing = self.surface(name, points, normals, picture, material, relief=relief, shift=shift)
        thing["kind"] = "floor"
        return thing

    def wall(self, name: str, start, end, z, picture: str, material, *, slope=.0, relief=.12, shift=(0, 0),
             opening=None):
        """An upright wall from start to end on the plan (it faces the side that lies right of that direction).
        opening: a function (along, up) -> True where the wall is open, in units along the wall and above z[0]."""
        start, end = np.asarray(start, float), np.asarray(end, float)
        length = np.linalg.norm(end - start)
        way = (end - start) / length
        side = np.array([way[1], -way[0]])
        columns, rows = int(length * CELLS), int((z[1] - z[0]) * CELLS)
        row, column = grid(rows, columns)
        along, up = column / CELLS, row / CELLS
        points = np.stack([start[0] + way[0] * along - side[0] * slope * up,
                           start[1] + way[1] * along - side[1] * slope * up, z[0] + up], -1)
        normals = np.zeros_like(points)
        normals[..., 0], normals[..., 1] = side
        holes = None
        if opening is not None:
            r, c = np.mgrid[:rows, :columns]
            holes = np.asarray(opening((c + .5) / CELLS, (r + .5) / CELLS), bool)
        thing = self.surface(name, points, normals, picture, material, relief=relief, shift=shift, holes=holes)
        thing["kind"] = "wall"
        return thing

    def cells_at(self, y: float, cells: float = CELLS, beside: float = 0.0) -> float:
        """How many cells to a unit look as big at depth y as `cells` do at depth `beside`: the pixels of a wall behind the
        figures stay as fine as theirs."""
        return cells * (beside - self.eye[1]) / (y - self.eye[1])

    def painted_wall(self, name: str, start, end, foot: float, picture: str, material, *, thick=.9, relief=.1, inside=None):
        """A whole wall out of one painting ("walls" in the plan of hd2d_pictures.py) from start to end on the plan, standing
        on height `foot`; it faces the side that lies right of that direction and its height follows from its length.
        Columns, frames and banners stand out as the plan says; openings and the broken upper edge are `thick` deep (inside =
        their material; by itself the same picture without its relief)."""
        gone = self.values(f"{picture}_o") > .5
        out = np.where(gone, 0, self.values(f"{picture}_d") * 255 / 4)
        rows, columns = gone.shape
        start, end = np.asarray(start, float), np.asarray(end, float)
        cell = np.linalg.norm(end - start) / columns
        way = (end - start) / (cell * columns)
        side = np.array([way[1], -way[0]])
        wide = np.pad(out, 1, mode="edge")
        corner = np.maximum(np.maximum(wide[:-1, :-1], wide[1:, :-1]), np.maximum(wide[:-1, 1:], wide[1:, 1:]))
        row, column = grid(rows, columns)

        def at(along, up, forward):
            return np.stack([start[0] + way[0] * along * cell + side[0] * forward * cell,
                             start[1] + way[1] * along * cell + side[1] * forward * cell, foot + up * cell], -1)
        points = at(column, row, corner[rows - row, column])
        normals = np.broadcast_to(np.array([*side, 0.0]), points.shape)
        front = self.surface(name, points, normals, picture, material, relief=relief, holes=gone[::-1])
        inner = inside or self.material(f"{picture} inside", picture, rough=.9, shine=.1, bump=0)
        deep = max(2, round(thick / cell))
        for number, line in enumerate(outlines(gone)):                       # the stone that shows inside the openings
            closed = len(line) > 2 and (line[0] == line[-1]).all()
            for _ in range(4):                                               # curves instead of stairs
                before = np.concatenate([line[-2:-1] if closed else line[:1], line[:-1]])
                after = np.concatenate([line[1:], line[1:2] if closed else line[-1:]])
                line = (before + 2 * line + after) / 4
            ahead = np.gradient(line, axis=0)
            ahead /= np.linalg.norm(ahead, axis=1, keepdims=True) + 1e-9
            into = np.stack([ahead[:, 1], -ahead[:, 0]], 1)                  # the stone lies on the left of the line
            edge = line + into * .6                                          # just behind the painted edge: no gap
            read = lambda values, k: values[np.clip(np.floor(line[:, 1] + into[:, 1] * k).astype(int), 0, rows - 1),  # noqa: E731,B023
                                            np.clip(np.floor(line[:, 0] + into[:, 0] * k).astype(int), 0, columns - 1)]  # noqa: B023
            lip = np.max([read(out, k) for k in (.5, 1.5, 2.5)], 0)
            back, count = np.mgrid[:deep + 1, :len(line)]
            forward = lip[count] - (lip[count] + thick / cell) * back / deep
            points = at(edge[count, 0], rows - edge[count, 1], forward)
            step = np.minimum(np.arange(deep) % 24, 24 - np.arange(deep) % 24) + 1.5     # the stone beside the edge, read inwards
            u = np.stack([np.clip(line[:-1, 0] + into[:-1, 0] * k, 0, columns - 1) for k in step])
            v = np.stack([np.clip(line[:-1, 1] + into[:-1, 1] * k, 0, rows - 1) for k in step])
            uv = np.stack([(np.floor(u) + .5) / columns, 1 - (np.floor(v) + .5) / rows], -1)
            stone = self.mesh(f"{name} inside {number}", points.reshape(-1, 3), grid_quads(deep, len(line) - 1).reshape(-1, 4),
                              np.repeat(uv.reshape(-1, 1, 2), 4, 1), inner)
            stone["thing"], stone["kind"] = front["thing"], "painted wall"
        front["kind"] = "painted wall"
        return front

    def lining(self, name: str, outline, depth: float, picture: str, material, *, relief=.05, shift=(0, 0)):
        """The inside of an opening: an outline of (x, z) points from one foot over the top to the other, `depth` deep
        (away from the camera)."""
        outline = np.asarray(outline, float)
        steps = np.r_[0, np.cumsum(np.linalg.norm(np.diff(outline, axis=0), axis=1))]
        columns, rows = max(2, int(steps[-1] * CELLS)), max(1, int(depth * CELLS))
        along = np.linspace(0, steps[-1], columns + 1)
        x, z = np.interp(along, steps, outline[:, 0]), np.interp(along, steps, outline[:, 1])
        row, column = grid(rows, columns)
        points = np.stack([x[column], row / CELLS, z[column]], -1)
        return self.surface(name, points, outward(points), picture, material, relief=relief, shift=shift)

    def tube(self, name: str, path, radius, picture: str, material, *, relief=.03, sides=None, shift=(0, 0), start=.0):
        """A post, column or trunk. path(v) -> (x, y, z) and radius(v, angle) for v in 0..1; sides = corners of its
        section (None = round)."""
        line = np.array([path(v) for v in np.linspace(0, 1, 200)])
        length = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        mean = np.mean([radius(.5, a) for a in (0., 1.5, 3., 4.5)])
        rows, columns = max(2, round(length * CELLS)), max(6, round(2 * math.pi * mean * CELLS))
        angle = np.linspace(0, 2 * math.pi, columns + 1) + start
        points, normals = np.zeros((rows + 1, columns + 1, 3)), np.zeros((rows + 1, columns + 1, 3))
        corner = np.ones(columns + 1)
        if sides:
            step = 2 * math.pi / sides
            corner = math.cos(step / 2) / np.cos((angle - start + step / 2) % step - step / 2)
        for i in range(rows + 1):
            centre = path(i / rows)
            size = np.array([radius(i / rows, a) for a in angle]) * corner
            points[i] = np.stack([centre[0] + size * np.cos(angle), centre[1] + size * np.sin(angle),
                                  np.full_like(angle, centre[2])], -1)
        normals[..., 0], normals[..., 1] = np.cos(angle), np.sin(angle)
        return self.surface(name, points, normals, picture, material, relief=relief, shift=shift, closed=True)

    def box(self, name: str, low, high, picture: str, material, *, relief=.03, seed=0, along=False):
        """A block with worn edges. along = the texture runs along x (a beam) instead of up the sides."""
        random = np.random.default_rng(seed)
        low, high = np.asarray(low, float), np.asarray(high, float)
        centre = (low + high) / 2
        cells = at_corners(self.heights(picture))
        tall, wide = cells.shape
        move = int(random.integers(wide)), int(random.integers(tall))
        points_all, quads_all, uv_all, count = [], [], [], 0
        for axis, sign in ((1, -1), (0, 1), (0, -1), (2, 1), (1, 1), (2, -1)):
            a, b = {1: (0, 2), 0: (1, 2), 2: (0, 1)}[axis]
            na = max(1, round((high[a] - low[a]) * CELLS))
            nb = max(1, round((high[b] - low[b]) * CELLS))
            row, column = grid(nb, na)
            points = np.zeros((nb + 1, na + 1, 3))
            points[..., a] = low[a] + (high[a] - low[a]) * column / na
            points[..., b] = low[b] + (high[b] - low[b]) * row / nb
            points[..., axis] = high[axis] if sign > 0 else low[axis]
            tu, tv = (row, column) if along and a == 0 else (column, row)
            lift = cells[(tall - (tv + move[1])) % tall, (tu + move[0]) % wide]
            edge = np.minimum(np.minimum(column, na - column), np.minimum(row, nb - row))
            points[..., axis] += sign * relief * (lift - .5) * (edge > 0)
            worn = np.clip(1 - edge / 2, 0, 1) * .035
            points += (centre - points) / (np.abs(centre - points) + 1e-6) * worn[..., None]
            quads = (grid_quads(nb, na) + count).reshape(-1, 4)
            u, v = (tu + move[0]) / wide, (tv + move[1]) / tall
            uv = np.stack([np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1) for k in (u, v)], -1)
            uv = uv.reshape(-1, 4, 2)
            if (axis, sign) in ((1, 1), (0, -1), (2, -1)):
                quads, uv = quads[:, ::-1], uv[:, ::-1]
            points_all.append(points.reshape(-1, 3))
            quads_all.append(quads)
            uv_all.append(uv)
            count += (na + 1) * (nb + 1)
        return self.mesh(name, np.concatenate(points_all), np.concatenate(quads_all), np.concatenate(uv_all), material)

    # -------------------------------------------------------------- flat pictures that take light
    def figure_material(self, name: str, picture: str, *, own_light=.1, sides=(.5, .5, 1.0), back=.9,
                        rim=(1, 1, 1), tint=(1, 1, 1), saturation=1.0, value=1.0, glow_power=0.0, glow_tint=(1, 1, 1)):
        """A drawing under real light: the front by its normals, light from behind only on its rim cells
        (sides = how much of it comes through on the left, the right and the top edge), a little light of its own so
        that it always reads, and cells that are light themselves (NAME_e) when glow_power is set."""
        if glow_power and not (self.pictures / f"{picture}_e.png").is_file():
            raise ValueError(f"{picture} has no cells that are light: name their colours as \"glow\" in the plan of "
                             "hd2d_pictures.py, or leave glow_power out")
        material, tree, out = self._tree(name)
        link, new = tree.links.new, tree.nodes.new
        drawing = self._texture(tree, picture, edge="CLIP")
        colour, calm = self._object_colour(tree, self._tone(tree, drawing.outputs[0], tint, saturation, value))

        front = new("ShaderNodeBsdfDiffuse")
        normal = new("ShaderNodeNormalMap")
        link(self._texture(tree, f"{picture}_n", True, "CLIP").outputs[0], normal.inputs["Color"])
        link(normal.outputs[0], front.inputs["Normal"])
        link(colour, front.inputs[0])

        edge = new("ShaderNodeVectorMath")
        edge.operation = "DOT_PRODUCT"
        edge.inputs[1].default_value = sides
        link(self._texture(tree, f"{picture}_r", True, "CLIP").outputs[0], edge.inputs[0])
        amount = new("ShaderNodeMath")
        amount.operation, amount.use_clamp = "MULTIPLY", True
        amount.inputs[1].default_value = back
        link(edge.outputs["Value"], amount.inputs[0])
        mixed = new("ShaderNodeMix")
        mixed.data_type = "RGBA"
        mixed.inputs[0].default_value = .55
        link(colour, mixed.inputs[6])
        mixed.inputs[7].default_value = (*rim, 1)
        shown = new("ShaderNodeMix")
        shown.data_type = "RGBA"
        link(amount.outputs[0], shown.inputs[0])
        shown.inputs[6].default_value = (0, 0, 0, 1)
        link(mixed.outputs[2], shown.inputs[7])
        behind = new("ShaderNodeBsdfTranslucent")
        link(shown.outputs[2], behind.inputs[0])

        own = new("ShaderNodeEmission")
        link(colour, own.inputs[0])
        own.inputs[1].default_value = own_light
        self.glows[f"{name} own"] = (own, own_light)
        total = front.outputs[0]
        for part in (behind.outputs[0], own.outputs[0]):
            add = new("ShaderNodeAddShader")
            link(total, add.inputs[0])
            link(part, add.inputs[1])
            total = add.outputs[0]
        if glow_power:
            light = new("ShaderNodeEmission")
            link(self._tone(tree, drawing.outputs[0], glow_tint, 1, 1), light.inputs[0])
            light.inputs[1].default_value = glow_power
            self.glows[name] = (light, glow_power)
            mix = new("ShaderNodeMixShader")
            link(self._texture(tree, f"{picture}_e", True, "CLIP").outputs[0], mix.inputs[0])
            link(total, mix.inputs[1])
            link(light.outputs[0], mix.inputs[2])
            total = mix.outputs[0]
        white, struck = new("ShaderNodeEmission"), new("ShaderNodeMixShader")            # the flash of a hit
        pale = new("ShaderNodeMix")                      # not a white hole: the drawing still shows in its own flash
        pale.data_type = "RGBA"
        pale.inputs[0].default_value = PALE
        link(colour, pale.inputs[6])
        pale.inputs[7].default_value = (1, 1, 1, 1)
        link(pale.outputs[2], white.inputs[0])
        white.inputs[1].default_value = FLASH
        link(calm, struck.inputs[0])
        link(white.outputs[0], struck.inputs[1])
        link(total, struck.inputs[2])
        self._cut_out(tree, drawing.outputs[1], struck.outputs[0], out)
        return material

    def light_material(self, name: str, picture: str, power: float):
        """A drawing that is light itself: flames, sparks, blades of light."""
        material, tree, out = self._tree(name)
        drawing = self._texture(tree, picture, edge="CLIP")
        light = tree.nodes.new("ShaderNodeEmission")
        tree.links.new(self._object_colour(tree, drawing.outputs[0])[0], light.inputs[0])
        light.inputs[1].default_value = power
        self.glows[name] = (light, power)
        self._cut_out(tree, drawing.outputs[1], light.outputs[0], out)
        material.cycles.emission_sampling = "NONE"
        return material

    @staticmethod
    def _object_colour(tree, colour):
        """The colour of the thing itself multiplies its drawing (Drawings.show sets it: tint, and its alpha = 1 - flash)."""
        info = tree.nodes.new("ShaderNodeObjectInfo")
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        tree.links.new(colour, mix.inputs[6])
        tree.links.new(info.outputs["Color"], mix.inputs[7])
        return mix.outputs[2], info.outputs["Alpha"]

    @staticmethod
    def _cut_out(tree, alpha, surface, out):
        clear, mix = tree.nodes.new("ShaderNodeBsdfTransparent"), tree.nodes.new("ShaderNodeMixShader")
        tree.links.new(alpha, mix.inputs[0])
        tree.links.new(clear.outputs[0], mix.inputs[1])
        tree.links.new(surface, mix.inputs[2])
        tree.links.new(mix.outputs[0], out.inputs[0])

    def stand(self, name: str, picture: str, at, material, *, foot=None, middle=None, cells=CELLS, scale=1.0,
              flip=False, turn=0.0, upright=False):
        """Put a drawing on its feet at `at`. foot = its ground row, middle = the column that stands on `at`; figures
        know both from their own feet, so every drawing of one figure stands in the same place, effects know the middle
        of their place on the sheet; else it is the bottom and the centre. cells = its pixels to a unit (32 = the
        stage's own cell size)."""
        width, height = self.picture(picture).size
        record = self.records.get(picture, {})
        own = {"figures": (record.get("foot"), record.get("ground")), "sets": (record.get("foot"), record.get("ground")),
               "effects": record.get("middle", (None, None)),
               "sheets": (None, record.get("ground"))}.get(record.get("kind"), (None, None))
        middle = middle if middle is not None else own[0] if own[0] is not None else width / 2
        foot = foot if foot is not None else own[1] if own[1] is not None else height
        left, right = -middle / cells * scale, (width - middle) / cells * scale
        low, high = (foot - height) / cells * scale, foot / cells * scale
        u = (1, 0) if flip else (0, 1)
        if flip:
            left, right = -right, -left
        points = [(left, 0, low), (right, 0, low), (right, 0, high), (left, 0, high)]
        thing = self.mesh(name, points, [(0, 1, 2, 3)], [[(u[0], 0), (u[1], 0), (u[1], 1), (u[0], 1)]], material)
        thing.matrix_world = Matrix.Translation(Vector(at)) @ Euler(
            (0 if upright else -self.pitch, 0, math.radians(turn))).to_matrix().to_4x4()
        thing["kind"] = "upright" if upright else "stand"
        self.standing.append(thing)
        return thing

    def figure(self, name: str, pictures: str, at, *, cells=CELLS, scale=1.0, flip=False, upright=False, only=None, **light):
        """A figure with every drawing of a set ("sets" in the plan of hd2d_pictures.py), all of them on the same anchor;
        also loose things from a sheet (only = some of its drawings). light = the options of figure_material. Nothing
        shows until figure.show(pose)."""
        self.cast.setdefault(pictures, {"cells": cells / scale, "light": light})
        return self._drawings(name, pictures, only, at, lambda picture: self.figure_material(picture, picture, **light)
                              if picture not in bpy.data.materials else bpy.data.materials[picture],
                              cells=cells, scale=scale, flip=flip, upright=upright)

    def effect(self, name: str, pictures: str, at, power: float, *, cells=CELLS, scale=1.0, flip=False, middle=None,
               foot=None, only=None, **light):
        """An effect with every stage of its sheet: effect.show(0), effect.show(1) ... It is light itself; with power 0 the
        lamps shine on it ("lit" in the plan of hd2d_pictures.py: dust, smoke)."""
        def material(picture):
            if picture in bpy.data.materials:
                return bpy.data.materials[picture]
            return self.light_material(picture, picture, power) if power else self.figure_material(picture, picture, **light)
        self.cast.setdefault(pictures, {"cells": cells / scale, "power": power} if power else {"cells": cells / scale, "light": light})
        return self._drawings(name, pictures, only, at, material, cells=cells, scale=scale, flip=flip, middle=middle, foot=foot)

    def _drawings(self, name, pictures, only, at, material, **place):
        found = [key for key, record in self.records.items() if record.get("set") == pictures
                 and (only is None or key[len(pictures) + 1:] in {str(pose) for pose in only})]
        if not found:
            raise ValueError(f"the pictures have no set, sheet or effect {pictures!r}" + (f" with {only}" if only else ""))
        things = {}
        for picture in found:
            pose = picture[len(pictures) + 1:]
            things[pose] = self.stand(f"{name}:{pose}", picture, at, material(picture), **place)
            things[pose]["kind"] = "cast"
        return Drawings(things)

    def distance(self, picture: str, at=None, scale: float | None = None, power=.55, covered=.1, *, horizon=.5, below=6.0,
                 y=40.0, x=0.0, moves=((-2, -5, -1), (2, 5, 2))):
        """The far painting: it gives a little light of its own and nothing shines on it. Without `at` it finds its own
        place: `horizon` (its height in the painting, 0 = lower edge) is seen `below` degrees under eye level, and it fills
        the picture from every place the camera takes (moves). Else at = the middle of its lower edge and scale its size.
        covered = the part of it, from below, that the stage must always hide (the hole check looks at it)."""
        if at is None:
            wide, high = self.picture(picture).size
            far = y - self.eye[1]
            line = self.eye[2] - far * math.tan(math.radians(below))         # the painted horizon stands at this height
            low, top = np.array(moves[0], float), np.array(moves[1], float)
            away = far - low[1]                                              # the camera farthest back sees most
            half = math.tan(self.view / 2) * 16 / 9 / math.cos(self.pitch)
            across = 2 * (away * half + max(abs(low[0] - x), abs(top[0] - x)))
            up = self.eye[2] + top[2] + away * math.tan(self.view / 2 - self.pitch) - line
            scale = max(across / wide, up / (high * (1 - horizon))) * CELLS * 1.02
            at = (x, y, line - horizon * high / CELLS * scale)
        material, tree, out = self._tree("distance")
        light = tree.nodes.new("ShaderNodeEmission")
        tree.links.new(self._texture(tree, picture, edge="EXTEND").outputs[0], light.inputs[0])
        light.inputs[1].default_value = power
        self.glows["distance"] = (light, power)
        tree.links.new(light.outputs[0], out.inputs[0])
        self.backdrop = self.stand("distance", picture, at, material, scale=scale)
        self.backdrop["kind"] = "distance"
        self.backdrop.visible_shadow = False
        self.backdrop_height, self.covered = self.picture(picture).size[1] / CELLS * scale, covered
        return self.backdrop

    def show(self, prefix: str, on: bool = True):
        """Show or hide everything whose name starts with prefix (for moment(stage, view) in the stage script). What
        changes all the time in a film belongs in figure() or effect(): hiding this way is slow."""
        for thing in bpy.data.objects:
            if thing.name.startswith(prefix) and thing.hide_render == bool(on):
                thing.hide_render = not on

    # -------------------------------------------------------------- light, air, camera
    def _lamp(self, name, kind, at, power, colour, air):
        data = bpy.data.lights.new(name, kind)
        data.energy, data.color, data.volume_factor = power, linear(colour), air
        lamp = bpy.data.objects.new(name, data)
        lamp.location = at
        bpy.context.scene.collection.objects.link(lamp)
        self.lights[name] = lamp
        return lamp, data

    @staticmethod
    def _aim(lamp, to):
        lamp.rotation_euler = (Vector(to) - Vector(lamp.location)).to_track_quat("-Z", "Y").to_euler()

    def sun(self, name, at, to, power, colour, *, width=1.0, air=1.0):
        """Parallel light (sun or moon); width in degrees softens its shadows."""
        lamp, data = self._lamp(name, "SUN", at, power, colour, air)
        data.angle = math.radians(width)
        self._aim(lamp, to)
        return lamp

    def spot(self, name, at, to, power, colour, *, cone=40.0, soft=.5, size=.3, air=1.0):
        lamp, data = self._lamp(name, "SPOT", at, power, colour, air)
        data.spot_size, data.spot_blend, data.shadow_soft_size = math.radians(cone), soft, size
        self._aim(lamp, to)
        return lamp

    def point(self, name, at, power, colour, *, size=.12, air=1.0):
        lamp, data = self._lamp(name, "POINT", at, power, colour, air)
        data.shadow_soft_size = size
        return lamp

    def panel(self, name, at, to, power, colour, width, height=None, *, air=.0):
        """A large soft light (sky, light thrown back from a wall)."""
        lamp, data = self._lamp(name, "AREA", at, power, colour, air)
        data.shape, data.size, data.size_y = "RECTANGLE", width, height or width
        self._aim(lamp, to)
        return lamp

    def surroundings(self, colour: str, power: float):
        world = bpy.data.worlds.new("surroundings")
        world.use_nodes = True
        tree = world.node_tree
        back = tree.nodes.get("Background") or tree.nodes.new("ShaderNodeBackground")
        back.inputs[0].default_value, back.inputs[1].default_value = (*linear(colour), 1), power
        bpy.context.scene.world = world

    def air(self, name, low, high, density, colour="ffffff", forward=.35):
        """Fog or dust in a box; forward > 0 brightens it towards the light."""
        material, tree, out = self._tree(name)
        dust = tree.nodes.new("ShaderNodeVolumeScatter")
        dust.inputs["Color"].default_value = (*linear(colour), 1)
        dust.inputs["Density"].default_value = density
        dust.inputs["Anisotropy"].default_value = forward
        tree.links.new(dust.outputs[0], out.inputs["Volume"])
        corners = [(x, y, z) for z in (low[2], high[2]) for y in (low[1], high[1]) for x in (low[0], high[0])]
        faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        self.unseen.add(name)
        thing = self.mesh(name, corners, faces, None, material)
        thing["kind"], thing["density"] = "air", density
        return thing

    def light(self, name: str, power: float, at=None):
        """Change a lamp for this moment; power 0 puts it out."""
        lamp = self.lights[name]
        lamp.data.energy = max(0.0, power)
        if at is not None:
            lamp.location = at

    def light_cutter(self, name, y, x, z, count, *, size=(.25, 1.3), seed=1):
        """Leaves, beams or rubble nobody sees: they only cut a light into shafts."""
        random = np.random.default_rng(seed)
        points, quads = [], []
        for _ in range(count):
            cx, cz = random.uniform(*x), random.uniform(*z)
            w, h, a = random.uniform(*size), random.uniform(*size) * .7, random.uniform(-.6, .6)
            first = len(points)
            for u, v in ((-w, -h), (w, -h), (w, h), (-w, h)):
                points.append((cx + u * math.cos(a) - v * math.sin(a), y, cz + u * math.sin(a) + v * math.cos(a)))
            quads.append((first, first + 1, first + 2, first + 3))
        thing = self.mesh(name, points, quads, None, self.glow(name, "000000", 0))
        self.unseen.add(name)
        thing["kind"] = "cutter"
        thing.visible_camera = thing.visible_glossy = thing.visible_diffuse = False
        thing.visible_transmission = thing.visible_volume_scatter = False
        return thing

    def camera(self, *, focus=None, blur=.26, wider=1.0, move=(0, 0, 0)):
        """The battle camera. blur = f-number at this scale (small = shallow); None = everything sharp."""
        camera = bpy.context.scene.camera
        if camera is None:
            camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
            bpy.context.scene.collection.objects.link(camera)
            bpy.context.scene.camera = camera
        data = camera.data
        data.sensor_fit = "VERTICAL"
        data.angle = 2 * math.atan(wider * math.tan(self.view / 2))
        data.dof.use_dof = blur is not None
        data.dof.focus_distance = focus or -self.eye[1]
        data.dof.aperture_fstop = blur or 8.0
        data.clip_end = 400
        camera.location = [e + m for e, m in zip(self.eye, move)]
        camera.rotation_euler = (math.pi / 2 - self.pitch, 0, 0)
        return camera


# ------------------------------------------------------------------ the renderer
def prepare(width: int, height: int, samples: int) -> str:
    """An empty scene for Cycles on the best device there is; returns its name."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform, scene.view_settings.look = "Raw", "None"
    settings = scene.render.image_settings
    settings.file_format, settings.color_depth, settings.color_mode = "OPEN_EXR", "16", "RGB"
    cycles = scene.cycles
    device = "CPU"
    preferences = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "METAL", "HIP", "ONEAPI"):
        try:
            preferences.compute_device_type = kind
        except TypeError:
            continue
        preferences.get_devices()
        if any(d.type == kind for d in preferences.devices):
            for d in preferences.devices:
                d.use = d.type == kind
            cycles.device, device = "GPU", kind
            break
    cycles.samples, cycles.use_adaptive_sampling, cycles.adaptive_threshold = samples, True, .02
    cycles.use_denoising = True
    cycles.denoiser = "OPTIX" if device == "OPTIX" else "OPENIMAGEDENOISE"
    cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cycles.max_bounces, cycles.diffuse_bounces, cycles.glossy_bounces = 6, 2, 3
    cycles.transparent_max_bounces, cycles.volume_bounces = 24, 0
    cycles.sample_clamp_indirect = 4.0
    cycles.caustics_reflective = cycles.caustics_refractive = False
    cycles.pixel_filter_type, cycles.filter_width = "BLACKMAN_HARRIS", 1.35
    return device


def read_light(exr: Path):
    """A finished render: linear light, rows from the top. It is read past Blender's own list of pictures: one that is
    loaded and removed there makes Blender set up the whole scene anew for the next frame, two seconds at 1920x1080."""
    try:
        import OpenImageIO
        file = OpenImageIO.ImageInput.open(str(exr))
        light = np.asarray(file.read_image(OpenImageIO.HALF))
        file.close()
        return light[:, :, :3].astype(np.float16)
    except Exception:                                    # an older Blender without it: slower, but the same picture
        picture = bpy.data.images.load(str(exr))
        width, height = picture.size
        light = np.empty(width * height * 4, np.float32)
        picture.pixels.foreach_get(light)
        bpy.data.images.remove(picture)
        return light.reshape(height, width, 4)[::-1, :, :3].astype(np.float16)


def render(path: Path) -> None:
    """Render through the camera -> PATH.npy: linear light, rows from the top, half floats."""
    exr = path.with_suffix(".exr")
    bpy.context.scene.render.filepath = str(exr)
    bpy.ops.render.render(write_still=True)
    part = path.with_suffix(".part")
    with part.open("wb") as file:
        np.save(file, read_light(exr))
    part.replace(path.with_suffix(".npy"))
    exr.unlink()


def describe(stage: Stage) -> dict:
    """What stands where, for the record."""
    return {"things": len(bpy.data.objects), "figures": len(stage.standing),
            "quads": int(sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")),
            "lights": {k: [round(v, 3) for v in o.location] for k, o in stage.lights.items()}}


def report(**values) -> None:
    print("STAGE " + json.dumps(values, ensure_ascii=True), flush=True)


# ------------------------------------------------------------------ holes in the stage
def find_holes(stage: Stage, moves, *, across: int = 96, wide: float = 16 / 9) -> list[dict]:
    """Look through the camera at every position it may take. A ray that meets nothing, or the far painting below the
    line the stage has to cover, has found a hole. Standing pictures and air do not count: they hide holes, they do
    not close them."""
    scene, layer = bpy.context.scene, bpy.context.view_layer
    clear = [o for o in bpy.data.objects if o in stage.standing or o.name in stage.unseen]
    clear = [o for o in clear if o is not stage.backdrop]
    for thing in clear:
        thing.hide_viewport = True
    layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    turn = Euler((math.pi / 2 - stage.pitch, 0, 0)).to_matrix()
    half = math.tan(stage.view / 2)
    down = round(across / wide)
    found = []
    for move in moves:
        eye = Vector([e + m for e, m in zip(stage.eye, move)])
        nothing, painted, lowest = [], [], 1.0
        for row in range(down):
            for column in range(across):
                u, v = (column + .5) / across, (row + .5) / down
                ray = turn @ Vector(((2 * u - 1) * half * wide, (1 - 2 * v) * half, -1)).normalized()
                hit, place, _, _, thing, _ = scene.ray_cast(graph, eye, ray, distance=400)
                if not hit:
                    nothing.append((u, v))
                elif stage.backdrop is not None and thing.name == stage.backdrop.name:
                    part = (stage.backdrop.matrix_world.inverted() @ place).z / stage.backdrop_height
                    lowest = min(lowest, part)
                    if part < stage.covered:
                        painted.append((u, v))
        for kind, rays in (("nothing", nothing), ("far painting", painted)):
            if rays:
                spots = np.array(rays)
                found.append({"move": [round(float(m), 2) for m in move], "sees": kind,
                              "share": round(len(rays) / (across * down), 4),
                              "at": [round(float(spots[:, 0].mean()), 3), round(float(spots[:, 1].mean()), 3)],
                              "box": [round(float(k), 3) for k in (*spots.min(0), *spots.max(0))]})
        report(move=[round(float(m), 2) for m in move], lowestPartOfFarPainting=round(lowest, 3))
    for thing in clear:
        thing.hide_viewport = False
    layer.update()
    return found


def open_script(job: dict):
    """An empty scene and the stage of a job's script in it -> the script, the stage."""
    import importlib.util
    import time
    began = time.time()
    device = prepare(job["width"], job["height"], job["samples"])
    sys.path.insert(0, str(Path(job["script"]).parent))
    spec = importlib.util.spec_from_file_location("stage_script", job["script"])
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    stage = Stage(job["pictures"], **getattr(script, "CAMERA", {}))
    script.build(stage)
    report(device=device, built=round(time.time() - began, 1), **describe(stage))
    return script, stage


def main(job_file: str) -> None:
    """Build the stage a job names, look for holes and render its views (called by hd2d_stage.py)."""
    import time
    job = json.loads(Path(job_file).read_text(encoding="utf-8"))
    script, stage = open_script(job)
    if job.get("frames") is not None:
        for index in job["frames"]:
            began = time.time()
            options = dict(script.film(stage, index / job["fps"]) or {})
            look = options.pop("look", None)
            stage.camera(**options)
            render(Path(job["out"]) / f"{index:06d}")
            report(frame=index, rendered=round(time.time() - began, 2), look=look)
        return
    low, high = getattr(script, "MOVES", ((0, 0, 0), (0, 0, 0)))
    corners = {tuple((low, high)[k >> i & 1][i] for i in range(3)) for k in range(8)}
    began = time.time()
    report(holes=find_holes(stage, sorted(corners)), checked=round(time.time() - began, 1))
    views = getattr(script, "VIEWS", {"main": {}})
    for name in (job["views"] or views) if job["render"] else ():
        began = time.time()
        if hasattr(script, "moment"):
            script.moment(stage, name)
        stage.camera(**views[name])
        render(Path(job["out"]) / name)
        report(view=name, rendered=round(time.time() - began, 1))
