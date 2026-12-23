"""The light of a stage, ready for a page that puts it together anew in every frame. Runs inside Blender (hd2d_page.py
starts it), on the same stage script that makes pictures and films.

A film renders everything again for every picture; a game cannot. What stands still is therefore rendered once for each
group of lamps, and in layers, so that a page can let lamps flicker, move the camera and let new light fall on the stage:

  the ground      the land, the walls along the sides and the far painting, with their depth
  things          everything that stands, each a layer of its own with a soft edge (they move against each other)
  near            what stands before the lens
  light           how much light reaches a figure, for every slope of its cells, at places all over the stage
  mirror, air     what the ground reflects; the light in the air before the figures

A script may say more in GAME (all of it optional):

  GAME = {"key": "sun",                                  the lamp that throws the figures' shadows (else the strongest
                                                         sun or spot)
          "sky": "sky",                                  the soft lamp over the stage: the shadow under their feet (else
                                                         the strongest other lamp before or above them)
          "lamps": {"candles": ["candle*", "flame*"]},   up to four groups that flicker, dim or go out (names of lamps
                                                         and of glow materials)
          "hide": ["film*"],                             what belongs to the film only
          "ground": ["steps*"],                          things that stay part of the ground
          "sway": {"cloth*": "hang", "grass*": "root"},  things that move in the wind: from the top or from the root
          "lanes": (-1.6, 0, 1.6),                       the depths figures walk in
          "wider": 1.25,                                 how much more than the view is rendered around it (else 1.10): the
                                                         room for the game's camera to step back, up and aside
          "cast": {"spirit": {"cells": 52, "light": {}}, sets of drawings only the page uses, beside those of the script:
                   "spark": {"cells": 32, "power": 3}}}  figures with the options of figure_material, effects with a power
"""
from __future__ import annotations

import fnmatch
import json
import math
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

from hd2d_kit import Stage, open_script, report

WIDER = 1.10            # the plates show at least this much more than the view: room for the game's camera
NEAR_WIDER = 1.5        # what is close to the lens runs out of the picture much sooner
NEAR = -2.0             # things nearer than this stand before the figures
FLAT = 1.7              # a thing deeper than this is no flat layer
TOGETHER = .4           # things this close behind each other can share one
SLOPES = 8              # so many slopes across and up are measured at every place
STEP = .5               # a place every half unit
PATCH = .42              # the size of a measuring patch
FINE = 128              # its pixels to a unit
GROUND = ("floor", "wall", "distance")
MOST_LAMPS = 4


# ------------------------------------------------------------------ rendering
def _scene():
    return bpy.context.scene


def _file(multi: bool, alpha: bool = False) -> None:
    settings = _scene().render.image_settings
    if hasattr(settings, "media_type"):                  # Blender 5
        settings.media_type = "MULTI_LAYER_IMAGE" if multi else "IMAGE"
    settings.file_format = "OPEN_EXR_MULTILAYER" if multi else "OPEN_EXR"
    settings.color_depth = "32" if multi else "16"
    if not multi:
        settings.color_mode = "RGBA" if alpha else "RGB"


def _read(exr: Path) -> dict[str, np.ndarray]:
    """Every channel of a render by its name, rows from the top."""
    import OpenImageIO as oiio
    channels: dict[str, np.ndarray] = {}
    buffer = oiio.ImageBuf(str(exr))
    for part in range(max(1, buffer.nsubimages)):
        layer = oiio.ImageBuf(str(exr), part, 0)
        values = layer.get_pixels(oiio.FLOAT)
        for index, name in enumerate(layer.spec().channelnames):
            channels[name] = values[..., index]
    return channels


def _pick(channels: dict[str, np.ndarray], words, ends: str) -> np.ndarray:
    found = []
    for end in ends:
        names = [name for name in channels if name.split(".")[-1].upper() == end
                 and (not words or any(word in name.lower().replace(" ", "") for word in words))]
        if not names:
            raise ValueError(f"Blender gave no {words or 'colour'} channel {end}: {', '.join(channels)}")
        found.append(channels[names[0]])
    return np.nan_to_num(np.stack(found, -1))


class Baker:
    def __init__(self, script, stage: Stage, job: dict):
        self.stage, self.job, self.out = stage, job, Path(job["out"])
        plan = dict(getattr(script, "GAME", {}) or {})
        unknown = set(plan) - {"key", "sky", "lamps", "hide", "ground", "sway", "lanes", "wider", "cast"}
        if unknown:
            raise ValueError(f"GAME has no {', '.join(sorted(unknown))}")
        self.plan = plan
        self.groups = {name: [names] if isinstance(names, str) else list(names) for name, names in (plan.get("lamps") or {}).items()}
        if len(self.groups) > MOST_LAMPS:
            raise ValueError(f"GAME: at most {MOST_LAMPS} groups of lamps, there are {len(self.groups)}")
        if {"rest", "key", "sky", "others", "none"} & set(self.groups):
            raise ValueError("GAME: a group of lamps cannot be called rest, key, sky, others or none")
        self.lanes = [float(y) for y in plan.get("lanes", (-1.6, 0.0, 1.6))]
        if len(self.lanes) < 2 or np.ptp(np.diff(self.lanes)) > 1e-3 or self.lanes[1] <= self.lanes[0]:
            raise ValueError(f"GAME lanes: at least two depths, from the front to the back in even steps, not {self.lanes}")
        self.wider = float(plan.get("wider", WIDER))
        if not 1.05 <= self.wider <= 1.5:
            raise ValueError(f"GAME wider: 1.05 to 1.5 times the view, not {self.wider}")
        for name, how in (plan.get("cast") or {}).items():
            if not isinstance(how, dict) or not how.get("cells") or set(how) - {"cells", "power", "light"}:
                raise ValueError(f'GAME cast {name!r}: {{"cells": cells a unit, "light": {{...}}}} for a figure, {{"cells": ..., "power": ...}} for an effect')
        self.layer = bpy.context.view_layer
        if hasattr(script, "moment"):
            script.moment(stage, "page")
        self.layer.update()
        self._sort_lamps()
        self._sort_things()

    # -------------------------------------------------------------- what is what
    def _match(self, name: str, patterns) -> bool:
        return any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns or ())

    def _sort_lamps(self):
        stage, hidden = self.stage, self.plan.get("hide")
        self.lamps = {name: lamp for name, lamp in stage.lights.items() if lamp.data.energy > 0 and not self._match(name, hidden)}
        for name, lamp in stage.lights.items():
            if name not in self.lamps:
                lamp.data.energy = 0
        self.watts = {name: lamp.data.energy for name, lamp in self.lamps.items()}
        self.glows = {name: pair for name, pair in stage.glows.items() if pair[1] > 0}
        self.group_of = {}
        for group, names in self.groups.items():
            found = [name for name in (*self.lamps, *self.glows) if self._match(name, names)]
            if not found:
                raise ValueError(f"GAME lamps {group!r}: nothing is called {', '.join(names)}; lamps: {', '.join(self.lamps)}")
            self.group_of.update({name: group for name in found})
        free = {name: self._strength(lamp) for name, lamp in self.lamps.items() if name not in self.group_of}
        far = [name for name in free if self.lamps[name].data.type in ("SUN", "SPOT")]
        self.key = self.plan.get("key") or (max(far, key=free.get) if far else None)
        above = [name for name in free if name != self.key and self.lamps[name].data.type != "SUN" and self.lamps[name].location.y < 3]
        self.over = self.plan.get("sky") or (max(above, key=free.get) if above else None)
        for word, name in (("key", self.key), ("sky", self.over)):
            if name is not None and name not in free:
                raise ValueError(f"GAME {word}: no lamp {name!r} outside the groups; there are {', '.join(free)}")
        world = _scene().world
        self.world = next((node for node in world.node_tree.nodes if node.type == "BACKGROUND"), None) if world and world.node_tree else None
        self.sky = self.world.inputs[1].default_value if self.world else 0.0

    @staticmethod
    def _strength(lamp) -> float:
        """The light a lamp throws on the middle of the stage."""
        if lamp.data.type == "SUN":
            return lamp.data.energy * 4 * math.pi ** 2 / math.pi
        return lamp.data.energy / max(1.0, (Vector(lamp.location) - Vector((0, 0, 1))).length_squared)

    def light(self, state: str) -> None:
        """rest: everything; key, sky or a group's name: only that; others: what is left; none."""
        def on(name):
            group = self.group_of.get(name) or {self.key: "key", self.over: "sky"}.get(name, "others")
            return state == "rest" or state == group
        for name, lamp in self.lamps.items():
            lamp.data.energy = self.watts[name] if on(name) else 0.0
        for name, (node, power) in self.glows.items():
            node.inputs[1].default_value = power if on(name) else 0.0
        if self.world:
            self.world.inputs[1].default_value = self.sky if state in ("rest", "others") else 0.0

    @property
    def parts(self) -> list[str]:
        """The lights a page can change by themselves; it knows of each only its share of the light at rest."""
        return [*(["key"] if self.key else []), *(["sky"] if self.over else []), *self.groups]

    def _sort_things(self):
        stage, hidden = self.stage, self.plan.get("hide")
        self.air = [thing for thing in bpy.data.objects if thing.type == "MESH" and thing.get("kind") == "air"]
        self.meshes = []
        for thing in bpy.data.objects:
            if thing.type != "MESH" or thing.get("kind") in ("air", "cutter"):
                continue
            if thing.get("kind") == "cast" or thing.hide_render or self._match(thing.name, hidden) or self._match(thing.get("thing", ""), hidden):
                thing.hide_render = True
                continue
            self.meshes.append(thing)
        loose: dict[str, list] = {}
        self.ground, self.near = [], []
        for thing in self.meshes:
            name = thing.get("thing", thing.name)
            if thing.get("kind") in GROUND or self._match(name, self.plan.get("ground")) or self._match(thing.name, self.plan.get("ground")):
                self.ground.append(thing)
            else:
                loose.setdefault(name, []).append(thing)
        boxes = {name: self._box(things) for name, things in loose.items()}
        for name in [name for name, (low, high) in boxes.items() if high[1] - low[1] > FLAT and loose[name][0].get("kind") not in ("stand", "painted wall")]:
            self.ground += loose.pop(name)                                   # too deep to be a flat layer
            boxes.pop(name)
        depths = {name: self._depth(things) for name, things in loose.items()}
        group = {name: [name] for name in loose}
        pairs = []
        names = list(loose)
        for i, a in enumerate(names):                                        # a flame belongs to its lantern, a book to its pile
            for b in names[i + 1:]:
                (la, ha), (lb, hb) = boxes[a], boxes[b]
                if "painted wall" in (loose[a][0].get("kind"), loose[b][0].get("kind")) or self._wind(a) != self._wind(b):
                    continue
                if abs(depths[a] - depths[b]) < TOGETHER and all(la[k] < hb[k] + .05 and lb[k] < ha[k] + .05 for k in (0, 2)):
                    pairs.append((abs(depths[a] - depths[b]), a, b))
        for _, a, b in sorted(pairs):                                        # but one layer has one depth
            both = [depths[name] for name in {*group[a], *group[b]}]
            if group[a] is not group[b] and max(both) - min(both) < TOGETHER:
                group[a] += group[b]
                for name in group[b]:
                    group[name] = group[a]
        together: dict[str, list] = {}
        for name in names:
            if name == group[name][0]:
                together[name] = [thing for one in group[name] for thing in loose[one]]
        self.things = []
        for name, things in together.items():
            depth = self._depth(things)
            if depth < NEAR:
                self.near += things
                continue
            low, high = self._box(things)
            self.things.append({"name": name, "objects": things, "y": round(depth, 3), "lean": int(all(o.get("kind") == "stand" for o in things)),
                                "foot": round(float(low[2]), 3), "top": round(float(high[2]), 3), "wall": any(o.get("kind") == "painted wall" for o in things),
                                "wind": self._wind(name), "rect": self._rect(things)})
        self.things = [thing for thing in self.things if thing["rect"]]
        self.things.sort(key=lambda thing: -thing["y"])

    def _wind(self, name: str) -> str:
        for pattern, how in (self.plan.get("sway") or {}).items():
            if fnmatch.fnmatchcase(name, pattern):
                if how not in ("hang", "root"):
                    raise ValueError(f"GAME sway {pattern!r}: \"hang\" or \"root\", not {how!r}")
                return how
        return ""

    @staticmethod
    def _corners(thing) -> np.ndarray:
        return np.array([thing.matrix_world @ Vector(corner) for corner in thing.bound_box])

    def _box(self, things):
        corners = np.concatenate([self._corners(thing) for thing in things])
        return corners.min(0), corners.max(0)

    @staticmethod
    def _depth(things) -> float:
        """Where a thing stands: standing pictures at their foot, others at the front of their middle."""
        flat = [thing.matrix_world.translation.y for thing in things if thing.get("kind") in ("stand", "upright")]
        if flat:
            return float(np.mean(flat))
        corners = np.concatenate([Baker._corners(thing) for thing in things])
        low, high = corners[:, 1].min(), corners[:, 1].max()
        return float(low + .35 * (high - low))

    def _rect(self, things, wider: float | None = None):
        """Its place on the plate (left, top, right, bottom in 0..1), with room for a soft edge."""
        points = []
        for thing in things:
            count = len(thing.data.vertices)
            values = np.empty(count * 3, np.float32)
            thing.data.vertices.foreach_get("co", values)
            points.append(values.reshape(-1, 3)[:: max(1, count // 4000)] @ np.array(thing.matrix_world.to_3x3()).T + np.array(thing.matrix_world.translation))
        x, y, _ = self.seen_at(np.concatenate(points), wider)
        soft = .012
        rect = [max(0.0, float(x.min()) - soft), max(0.0, float(y.min()) - soft), min(1.0, float(x.max()) + soft), min(1.0, float(y.max()) + soft)]
        return rect if rect[2] - rect[0] > .003 and rect[3] - rect[1] > .003 else None

    def seen_at(self, points, wider: float | None = None):
        """World -> place in the picture of the resting camera (0..1 from the upper left) and depth."""
        stage, wide = self.stage, self.job["width"] / self.job["height"]
        away = np.asarray(points, float) - np.asarray(stage.eye, float)
        s, c = math.sin(stage.pitch), math.cos(stage.pitch)
        depth = np.maximum(away[:, 1] * c - away[:, 2] * s, 1e-3)
        up = away[:, 1] * s + away[:, 2] * c
        half = math.tan(stage.view / 2) * (wider or self.wider)
        return .5 + .5 * away[:, 0] / (depth * half * wide), .5 - .5 * up / (depth * half), depth

    # -------------------------------------------------------------- rendering
    def shoot(self, name: str, *, size=1.0, samples=1.0, passes=(), alpha=False, clean=True, sharp=False):
        """One render -> its channels. size and samples are shares of the job's own."""
        scene, cycles = _scene(), _scene().cycles
        began = time.time()
        scene.render.resolution_x = round(self.job["width"] * size)
        scene.render.resolution_y = round(self.job["height"] * size)
        cycles.samples = max(1, round(self.job["samples"] * samples))
        cycles.use_denoising = clean and not passes
        cycles.use_adaptive_sampling = not passes
        scene.render.film_transparent = alpha
        for one in ("diffuse_color", "normal", "position"):
            setattr(self.layer, f"use_pass_{one}", one in passes)
        scene.camera.data.dof.use_dof = not sharp and self.blur
        _file(bool(passes), alpha)
        exr = self.out / f"{name}.exr"
        scene.render.filepath = str(exr)
        bpy.ops.render.render(write_still=True)
        channels = _read(exr)
        exr.unlink()
        scene.render.film_transparent = False
        report(baked=name, size=[scene.render.resolution_x, scene.render.resolution_y], seconds=round(time.time() - began, 1))
        return channels

    def keep(self, name: str, values: np.ndarray) -> None:
        part = self.out / f"{name}.part"
        with part.open("wb") as file:
            np.save(file, np.asarray(values, np.float16 if name not in ("depth",) else np.float32))
        part.replace(self.out / f"{name}.npy")

    @staticmethod
    def seen(things, on: bool) -> None:
        for thing in things:
            thing.visible_camera = on

    def clear_air(self, clear: bool) -> None:
        for thing in self.air:
            thing.hide_render = clear

    def colour(self, channels) -> np.ndarray:
        plain = {name: values for name, values in channels.items() if "." not in name or "combined" in name.lower()} or channels
        return _pick(plain, (), "RGB")

    def run(self, tasks) -> None:
        self.stage.camera(wider=self.wider)
        self.blur = bool(_scene().camera.data.dof.use_dof)
        standing = [thing for one in self.things for thing in one["objects"]]
        self.standing = standing
        self.seen(self.near, False)
        for task in tasks:
            kind, _, what = task.partition(":")
            getattr(self, f"do_{kind}")(what)

    def do_ground(self, what: str) -> None:
        """The land without the things on it; they still throw their shadows."""
        self.seen(self.standing, False)
        if what == "form":
            self.clear_air(True)
            self.light("none")
            channels = self.shoot("ground_form", samples=.3, passes=("diffuse_color", "normal"))
            self.keep("ground_colour", _pick(channels, ("diffcol", "diffusecolor"), "RGB"))
            self.keep("ground_slope", _pick(channels, ("normal",), "XYZ"))
            channels = self.shoot("ground_place", size=.5, samples=0, passes=("position",), sharp=True)
            self.keep("depth", _pick(channels, ("position",), "XYZ"))
            self.clear_air(False)
        else:
            self.light(what)
            size, samples = (1, 1) if what == "rest" else (.5, .6)
            self.keep(f"ground_{what}", self.colour(self.shoot(f"ground_{what}", size=size, samples=samples)))
        self.seen(self.standing, True)

    def do_things(self, what: str) -> None:
        """One set of things that do not cover each other: with the ground behind them, and alone."""
        chosen = [self.things[int(index)] for index in what.split(",")]
        objects = [thing for one in chosen for thing in one["objects"]]
        tag = "things_" + what.replace(",", "-")
        self.seen(self.standing, False)
        self.seen(objects, True)
        self.light("rest")
        self.keep(f"{tag}_rest", self.colour(self.shoot(f"{tag}_rest", samples=.8)))
        for thing in self.ground:                        # what is sunk into the ground is no part of the thing's shape
            thing.is_holdout = True
        self.clear_air(True)
        self.light("none")
        channels = self.shoot(f"{tag}_form", samples=.9, passes=("diffuse_color", "normal"), alpha=True)
        alpha = next(values for name, values in channels.items() if name.split(".")[-1].upper() == "A")
        self.keep(f"{tag}_cover", np.nan_to_num(alpha))
        self.keep(f"{tag}_colour", _pick(channels, ("diffcol", "diffusecolor"), "RGB"))
        self.keep(f"{tag}_slope", _pick(channels, ("normal",), "XYZ"))
        self.clear_air(False)
        for thing in self.ground:
            thing.is_holdout = False
        self.seen(self.standing, True)

    def do_all(self, what: str) -> None:
        """One light alone on everything, and everything at rest: what share of a thing's light it is."""
        self.light(what)
        self.keep(f"all_{what}", self.colour(self.shoot(f"all_{what}", size=.5, samples=.6)))

    def do_near(self, _: str) -> None:
        if not self.near:
            return
        camera = _scene().camera
        angle = camera.data.angle
        others = [thing for thing in self.meshes if thing not in self.near and thing.visible_camera]
        self.seen(others, False)
        self.seen(self.near, True)
        self.clear_air(True)
        camera.data.angle = 2 * math.atan(NEAR_WIDER * math.tan(self.stage.view / 2))
        self.light("rest")
        channels = self.shoot("near", size=.5, samples=1.2, alpha=True)
        self.keep("near", np.concatenate([self.colour(channels), _pick(channels, (), "A")], -1))
        camera.data.angle = angle
        self.clear_air(False)
        self.seen(self.near, False)
        self.seen(others, True)

    def do_mirror(self, _: str) -> None:
        """How much of a figure is seen again in the ground: a white wall that only shiny surfaces can see."""
        self.light("none")
        self.clear_air(True)
        self.seen(self.standing, False)
        node = self.stage.glow("mirror wall", "ffffff", 1.0)
        wall = self.stage.mesh("mirror wall", [(-30, .4, -.2), (30, .4, -.2), (30, .4, 9), (-30, .4, 9)], [(0, 1, 2, 3)], None, node)
        wall.visible_camera = wall.visible_diffuse = wall.visible_shadow = wall.visible_volume_scatter = False
        self.keep("mirror", self.colour(self.shoot("mirror", size=.5, samples=.7)))
        bpy.data.objects.remove(wall)
        self.seen(self.standing, True)
        self.clear_air(False)

    # -------------------------------------------------------------- how much light reaches a figure
    def _slopes(self) -> np.ndarray:
        """The slopes that are measured: across and up, from the upper left."""
        axis = np.linspace(-.92, .92, SLOPES)
        up, across = np.meshgrid(-axis, axis, indexing="ij")
        long = np.maximum(np.hypot(across, up) / .95, 1)
        return np.stack([across / long, up / long], -1)

    def _patches(self):
        """The materials of a measuring patch: SLOPES x SLOPES slopes, and one that shows the light from behind."""
        slopes = self._slopes()
        image = bpy.data.images.new("slopes", SLOPES, SLOPES, alpha=False, float_buffer=True, is_data=True)
        image.colorspace_settings.name = "Non-Color"
        values = np.ones((SLOPES, SLOPES, 4), np.float32)
        values[..., :2] = slopes * .5 + .5
        values[..., 2] = np.sqrt(1 - (slopes ** 2).sum(-1)) * .5 + .5
        image.pixels.foreach_set(values[::-1].ravel())
        front, tree, out = self.stage._tree("measure front")
        surface, normal, picture = (tree.nodes.new(f"ShaderNode{kind}") for kind in ("BsdfDiffuse", "NormalMap", "TexImage"))
        picture.image, picture.interpolation, picture.extension = image, "Closest", "EXTEND"
        surface.inputs[0].default_value = (1, 1, 1, 1)
        tree.links.new(picture.outputs[0], normal.inputs["Color"])
        tree.links.new(normal.outputs[0], surface.inputs["Normal"])
        tree.links.new(surface.outputs[0], out.inputs[0])
        behind, tree, out = self.stage._tree("measure behind")
        surface = tree.nodes.new("ShaderNodeBsdfTranslucent")
        surface.inputs[0].default_value = (1, 1, 1, 1)
        tree.links.new(surface.outputs[0], out.inputs[0])
        return front, behind

    def do_light(self, _: str) -> None:
        """At every place of every lane: what a white cell of each slope sends back to the camera."""
        stage = self.stage
        wide = [-9.5, 9.5]
        columns, rows = round((wide[1] - wide[0]) / STEP) + 1, 14
        s, c = math.sin(stage.pitch), math.cos(stage.pitch)
        front, behind = self._patches()
        lean = Euler((-stage.pitch, 0, 0)).to_matrix()
        points, quads, uv, which = [], [], [], []
        for row in range(rows):
            for column in range(columns):
                x, h = wide[0] + column * STEP, .25 + row * STEP
                for kind, (low, high) in enumerate(((h - PATCH / 2, h + PATCH / 2 - .07), (h + PATCH / 2 - .055, h + PATCH / 2))):
                    first = len(points)
                    points += [(x - PATCH / 2, 0, low), (x + PATCH / 2, 0, low), (x + PATCH / 2, 0, high), (x - PATCH / 2, 0, high)]
                    quads.append((first, first + 1, first + 2, first + 3))
                    uv.append([(0, 0), (1, 0), (1, 1), (0, 1)])
                    which.append(kind)
        patches = stage.mesh("measure", points, quads, uv, front)
        patches.data.materials.append(behind)
        patches.data.polygons.foreach_set("material_index", np.array(which, np.int32))
        patches.visible_shadow = patches.visible_diffuse = patches.visible_glossy = False
        patches.visible_transmission = patches.visible_volume_scatter = False
        hidden = [thing for thing in self.meshes if thing.visible_camera]
        self.seen(hidden, False)
        scene, camera = _scene(), _scene().camera
        before = (camera.data.type, tuple(camera.location), tuple(camera.rotation_euler), camera.data.clip_start, self.blur)
        across, up = (wide[1] - wide[0]) + 2 * STEP, rows * STEP + .5
        camera.data.type, camera.data.clip_start, self.blur = "ORTHO", .002, False
        camera.data.sensor_fit = "HORIZONTAL"
        camera.data.ortho_scale = across
        size = (self.job["width"], self.job["height"], self.job["samples"])
        self.job["width"], self.job["height"], self.job["samples"] = round(across * FINE), round(up * FINE), max(16, size[2] // 3)
        states = ["others", *self.parts]
        measured = np.zeros((len(states), len(self.lanes), rows, columns, SLOPES * SLOPES + 1, 3), np.float32)
        for lane, y in enumerate(self.lanes):
            patches.matrix_world = (lean.to_4x4())
            patches.matrix_world.translation = Vector((0, y, 0))
            middle = Vector((0, y, 0)) + Vector((0, s, c)) * (up / 2) + Vector((0, -c, s)) * .03
            camera.location, camera.rotation_euler = middle, (math.pi / 2 - stage.pitch, 0, 0)
            for index, state in enumerate(states):
                self.light(state)
                picture = self.colour(self.shoot(f"light_{lane}_{state}", clean=False))
                high = picture.shape[0]

                def mean(x, h, reach):
                    i, j = round((x + across / 2) * FINE), round(high - h * FINE)
                    return picture[max(0, j - reach):j + reach, max(0, i - reach):i + reach].mean((0, 1))
                patch = PATCH / SLOPES
                patch_high = (PATCH - .07) / SLOPES
                for row in range(rows):
                    for column in range(columns):
                        x, h = wide[0] + column * STEP, .25 + row * STEP
                        for k in range(SLOPES * SLOPES):
                            measured[index, lane, row, column, k] = mean(x - PATCH / 2 + (k % SLOPES + .5) * patch, h + PATCH / 2 - .07 - (k // SLOPES + .5) * patch_high, 2)
                        measured[index, lane, row, column, -1] = mean(x, h + PATCH / 2 - .0275, 2)
        np.savez_compressed(self.out / "light.npz", measured=measured.astype(np.float32), states=np.array(states), lanes=np.array(self.lanes),
                            place=np.array([wide[0], .25, STEP]), slopes=self._slopes())
        self.job["width"], self.job["height"], self.job["samples"] = size
        camera.data.type, camera.location, camera.rotation_euler, camera.data.clip_start, self.blur = before
        camera.data.sensor_fit = "VERTICAL"
        bpy.data.objects.remove(patches)
        self.seen(hidden, True)

    def do_air(self, _: str) -> None:
        """The light in the air between the camera and the figures. Every surface turns black: this comes last."""
        if not self.air:
            return
        black = self.stage.glow("black", "000000", 0)
        for thing in self.meshes:
            for slot in range(len(thing.data.materials)):
                thing.data.materials[slot] = black
        wall = self.stage.mesh("black wall", [(-40, .2, -20), (40, .2, -20), (40, .2, 40), (-40, .2, 40)], [(0, 1, 2, 3)], None, black)
        wall.visible_shadow = wall.visible_diffuse = wall.visible_glossy = wall.visible_volume_scatter = False
        self.seen(self.near, False)
        self.light("rest")
        self.keep("air", self.colour(self.shoot("air", size=.125, samples=3)))
        bpy.data.objects.remove(wall)

    # -------------------------------------------------------------- the record
    def sets(self) -> list[str]:
        """Things that do not touch in the picture are rendered together: "0,3,5"."""
        sets: list[list[int]] = []
        for index, thing in enumerate(self.things):
            left, top, right, bottom = thing["rect"]
            for one in sets:
                if all(right < r[0] or r[2] < left or bottom < r[1] or r[3] < top for r in (self.things[k]["rect"] for k in one)):
                    one.append(index)
                    break
            else:
                sets.append([index])
        return [",".join(map(str, one)) for one in sets]

    def tasks(self) -> list[tuple[str, float]]:
        """Everything there is to render, and about how long each takes next to the others."""
        parts = self.parts
        return [("ground:form", .5), ("ground:rest", 1.2), *((f"ground:{part}", .3) for part in parts),
                *((f"things:{one}", 1.6) for one in self.sets()), *((f"all:{part}", .3) for part in ("rest", *parts)),
                *([("near:", .4)] if self.near else []), ("mirror:", .25), ("light:", .5 * len(self.lanes) * (1 + len(parts))),
                *([("air:", .2)] if self.air else [])]

    def record(self) -> dict:
        stage = self.stage
        lamps = []
        for group in self.groups:
            own = [lamp for name, lamp in self.lamps.items() if self.group_of.get(name) == group]
            total = sum(lamp.data.energy for lamp in own) or 1.0
            wide = max([(Vector(a.location) - Vector(b.location)).length for a in own for b in own] or [99])
            lamps.append({"name": group, "watts": round(sum(lamp.data.energy for lamp in own), 3),
                          "at": [round(float(sum(lamp.location[k] * lamp.data.energy for lamp in own) / total), 3) for k in range(3)] if wide < 1.2 else None,
                          "size": round(float(max([getattr(lamp.data, "shadow_soft_size", .1) for lamp in own] or [.1])), 3),
                          "colour": [round(float(sum(lamp.data.color[k] * lamp.data.energy for lamp in own) / total), 4) for k in range(3)] if own else [1, 1, 1]})
        def source(name):                                                    # where a shadow comes from, and how soft it is
            if not name:
                return None
            lamp = self.lamps[name]
            if lamp.data.type == "SUN":
                towards = lamp.matrix_world.to_3x3() @ Vector((0, 0, 1))
                towards.normalize()
                at, size = towards * 200, 2 * 200 * math.tan(lamp.data.angle / 2)
            elif lamp.data.type == "AREA":
                at, size = Vector(lamp.location), (lamp.data.size + (lamp.data.size_y if lamp.data.shape in ("RECTANGLE", "ELLIPSE") else lamp.data.size)) / 2
            else:
                at, size = Vector(lamp.location), 2 * lamp.data.shadow_soft_size
            return {"name": name, "at": [round(float(v), 3) for v in at], "size": round(float(size), 3)}
        thin = 0.0                                                           # how much the air takes away on the way to the figures
        for thing in self.air:
            corners = self._corners(thing)
            low, high = corners.min(0), corners.max(0)
            if low[2] < 2 < high[2] and low[1] < stage.eye[1] + 14:
                thin += thing["density"] * min(1.0, max(0.0, (0 - max(low[1], stage.eye[1])) / -stage.eye[1]))
        things = [{key_: value for key_, value in thing.items() if key_ != "objects"} for thing in self.things]
        near = float(np.mean([self._depth([thing]) for thing in self.near])) if self.near else None
        return _plain({"camera": {"eye": list(stage.eye), "pitch": round(math.degrees(stage.pitch), 4), "view": round(math.degrees(stage.view), 4),
                           "wider": self.wider, "nearWider": NEAR_WIDER},
                "key": source(self.key), "sky": source(self.over), "wet": stage.wet, "lamps": lamps, "things": things, "near": None if near is None else round(near, 3), "thin": round(thin, 5),
                "parts": self.parts, "cast": {**stage.cast, **(self.plan.get("cast") or {})}, "sets": self.sets(), "ground": sorted({thing.get("thing", thing.name) for thing in self.ground})})


def _plain(value):
    """Numbers of Blender and numpy as plain numbers, for JSON."""
    if isinstance(value, dict):
        return {key: _plain(one) for key, one in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(one) for one in value]
    return value.item() if hasattr(value, "item") else value


def main(job_file: str) -> None:
    job = json.loads(Path(job_file).read_text(encoding="utf-8"))
    script, stage = open_script(job)
    baker = Baker(script, stage, job)
    if job.get("look"):                                                      # first a look: what is there, how it falls into layers
        report(stage={**baker.record(), "tasks": baker.tasks()})
        return
    baker.run(job["tasks"])
