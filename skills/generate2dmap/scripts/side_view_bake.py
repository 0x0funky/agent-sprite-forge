"""The light of a long street, worked out once for a page that shows it in every frame. Runs inside Blender (side_view.py bake
starts it) on the pieces that side_view.py cut wrote.

Every piece stands where the level puts it, in its own painted colours and with its real depth. What shines in the paintings
(windows, lamps, signs) really shines, the sky and one distant lamp (the moon, the sun) do the rest. Three things are measured:

  piece:NAME     what is seen of every cell of that piece from the front
  floor:NAME     what is seen of a floor from above, half as fine
  lane           what reaches a figure that walks at y = 0: a grid of small patches with every slope a cell of a figure can have

Each is measured at rest and, when the level has a "flash" (lightning), once more in its light alone. The page divides what was seen by
the painted colour and has the light; so its lamps, figures and effects can add theirs.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import hd2d_kit as kit

SIGHT = 6.0             # units before a piece the camera stands
STRIP = 40.0            # units of a floor or of the lane in one render: a picture stays small enough for every card
SLOPES = 5              # so many slopes across and up at every place of the lane
STEP, ROWS = .75, 17    # a place every so many units, and so many above each other
PATCH, FINE = .5, 60    # the size of a measuring patch, and its pixels a unit
BAR = .08               # the lower edge of a patch shows the light that comes from behind
WARM = np.array([1., .50, .20])


# ------------------------------------------------------------------ pictures and surfaces
def image(name: str, values: np.ndarray, *, data=False, exact=False):
    """Rows from the top; colours as 0..255, or any numbers with exact."""
    high, wide = values.shape[:2]
    out = bpy.data.images.new(name, wide, high, alpha=not exact, float_buffer=exact, is_data=data or exact)
    out.colorspace_settings.name = "Non-Color" if data or exact else "sRGB"
    pixels = np.ones((high, wide, 4), np.float32)
    pixels[..., :3] = values if exact else values / 255.
    out.pixels.foreach_set(pixels[::-1].ravel())
    out.update()
    out.pack()
    return out


class Town:
    def __init__(self, job: dict, token: str):
        self.token = token                                                               # several of these write into one folder
        self.level, self.pieces, self.out, self.samples = job["level"], Path(job["pieces"]), Path(job["out"]), int(job["samples"])
        self.cells, self.light = float(self.level["cells"]), self.level["light"]
        self.powers, self.bulbs, self.read, self.things, self.places = [], [], {}, {}, {}
        self.device = kit.prepare(640, 360, self.samples)
        self.scene = bpy.context.scene
        self.cycles = cycles = self.scene.cycles
        cycles.pixel_filter_type, cycles.filter_width = "BOX", 1.0                       # one pixel sees its own cell only
        cycles.max_bounces, cycles.diffuse_bounces, cycles.glossy_bounces = 4, 4, 0
        cycles.sample_clamp_indirect, cycles.use_light_tree = 3, True
        for entry in self.level["put"]:
            self._put(entry)
        for name, floor in self.level["floors"].items():
            self._floor(name, floor)
        self._water()
        self._sky()
        self._camera()

    # -------------------------------------------------------------- what stands there
    def material(self, name, colour, slope=None, glow=None, edge="EXTEND"):
        made = bpy.data.materials.new(name)
        made.use_nodes = True
        tree = made.node_tree
        tree.nodes.clear()
        out, link = tree.nodes.new("ShaderNodeOutputMaterial"), tree.links.new

        def picture(of):
            node = tree.nodes.new("ShaderNodeTexImage")
            node.image, node.interpolation, node.extension = of, "Closest", edge
            return node.outputs[0]
        painted, matt = picture(colour), tree.nodes.new("ShaderNodeBsdfDiffuse")
        link(painted, matt.inputs["Color"])
        shader = matt.outputs[0]
        if slope is not None:
            turn = tree.nodes.new("ShaderNodeNormalMap")
            turn.name, turn.inputs["Strength"].default_value = "slope", .8
            link(picture(slope), turn.inputs["Color"])
            link(turn.outputs[0], matt.inputs["Normal"])
        if glow is not None:
            shine, power, both = (tree.nodes.new(kind) for kind in ("ShaderNodeEmission", "ShaderNodeMath", "ShaderNodeAddShader"))
            power.operation = "MULTIPLY"
            power.inputs[1].default_value = 1.
            link(picture(glow), power.inputs[0])
            link(painted, shine.inputs["Color"])
            link(power.outputs[0], shine.inputs["Strength"])
            link(shader, both.inputs[0])
            link(shine.outputs[0], both.inputs[1])
            shader = both.outputs[0]
            self.powers.append(power)
        link(shader, out.inputs["Surface"])
        return made

    def mesh(self, name, points, uv, materials, which=None):
        """Quads, each with corners of its own."""
        points = np.asarray(points, np.float32).reshape(-1, 3)
        count, data = len(points) // 4, bpy.data.meshes.new(name)
        data.vertices.add(count * 4)
        data.vertices.foreach_set("co", points.ravel())
        data.loops.add(count * 4)
        data.loops.foreach_set("vertex_index", np.arange(count * 4, dtype=np.int32))
        data.polygons.add(count)
        data.polygons.foreach_set("loop_start", np.arange(0, count * 4, 4, dtype=np.int32))
        data.uv_layers.new(name="UV").data.foreach_set("uv", np.asarray(uv, np.float32).ravel())
        for material in materials:
            data.materials.append(material)
        if which is not None:
            data.polygons.foreach_set("material_index", np.asarray(which, np.int32))
        data.update(calc_edges=True)
        made = bpy.data.objects.new(name, data)
        self.scene.collection.objects.link(made)
        return made

    def _piece(self, name: str) -> dict:
        if name not in self.read:
            with np.load(self.pieces / f"{name}.npz") as file:
                piece = {key: file[key] for key in file.files}
            shines, colour = piece["glow"].astype(np.float32) / 255, piece["colour"].astype(float)
            warm = colour[..., 0] > colour[..., 2] + 30                                   # a cold light is a sign: it glows, but lights little
            power = np.where(piece["lamp"], self.light["lamp"], np.where(warm, self.light["window"], self.light["sign"]))
            painted, slope = image(name, piece["colour"]), image(name + " slope", piece["slope"], data=True)
            glow = image(name + " glow", np.repeat((shines * power)[..., None], 3, -1).astype(np.float32), exact=True)
            piece["materials"] = [self.material(name + " front", painted, slope, glow), self.material(name + " side", painted, None, glow)]
            self.read[name] = piece
        return self.read[name]

    def _put(self, entry: dict):
        piece, name, turned = self._piece(entry["piece"]), entry["name"], bool(entry.get("turned"))
        high, wide = piece["open"].shape
        faces, x, y, z = piece["faces"].astype(np.float32).reshape(-1, 4, 6), entry["x"], entry["y"], entry["z"]
        across = wide - faces[..., 0] if turned else faces[..., 0]
        points = np.stack([x + across / self.cells, y - faces[..., 1] / self.cells, z + faces[..., 2] / self.cells], -1)
        uv = np.stack([faces[..., 3] / 2 / wide, 1 - faces[..., 4] / 2 / high], -1)
        side = faces[:, 0, 5].astype(int) // 256
        if turned:
            points, uv = points[:, ::-1], uv[:, ::-1]
        self.things[name] = self.mesh(name, points, uv, piece["materials"], side > 0)
        self.places[name] = (x, y, z, wide, high, turned)
        for number, (left, up, near, radius, *colour) in enumerate(piece["lamps"]):       # its own light passes a paper shade only as a soft lamp before it
            left = wide - left if turned else left
            tone = kit_linear(np.array(colour)) * .35 + WARM * .65
            self._bulb(f"{name} lamp {number}", (x + left / self.cells, y - (near + max(radius, 8) + 9) / self.cells, z + up / self.cells), tone / tone.max(),
                       26 * (radius / 14) ** 1.2 * float(self.light["lamps"]))

    def _bulb(self, name, at, colour, watts):
        lamp = bpy.data.lights.new(name, "POINT")
        lamp.color, lamp.energy, lamp.shadow_soft_size = [float(v) for v in colour], float(watts), .16
        lamp["watts"] = float(watts)
        made = bpy.data.objects.new(name, lamp)
        made.location, made.visible_camera = [float(v) for v in at], False
        self.scene.collection.objects.link(made)
        self.bulbs.append(lamp)

    def _floor(self, name: str, floor: dict):
        with np.load(self.pieces / f"tile_{floor['tile']}.npz") as file:
            colour, slope = file["colour"], file["slope"]
        tile = "tile " + floor["tile"]
        ground = bpy.data.materials.get(tile) or self.material(tile, image(tile, colour), image(tile + " slope", slope, data=True), None, "REPEAT")
        (x0, x1), (y0, y1), z, k = floor["x"], floor["y"], floor["z"], self.cells / colour.shape[0]
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.things["floor " + name] = self.mesh("floor " + name, [(x, y, z) for x, y in corners], [(x * k, y * k) for x, y in corners], [ground])

    def _water(self):
        """Something dark lies below everything, so that no light comes from under the ground."""
        low = min([floor["z"] for floor in self.level["floors"].values()] + [entry["z"] for entry in self.level["put"]] + [0]) - .5
        z, end = self.level["water"] if self.level.get("water") is not None else low, float(self.level["end"])
        dark = bpy.data.materials.new("below")
        dark.use_nodes = True
        dark.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.018, .018, .018, 1)
        self.things["below"] = self.mesh("below", [(-60, -30, z), (end + 60, -30, z), (end + 60, 60, z), (-60, 60, z)], [(0, 0)] * 4, [dark])

    # -------------------------------------------------------------- the lights and the camera
    def _sky(self):
        world = bpy.data.worlds.new("sky")
        self.scene.world, world.use_nodes = world, True
        self.sky = world.node_tree.nodes["Background"]
        self.sky.inputs["Color"].default_value = (*kit.linear(self.light["sky"][0]), 1)
        self.suns = {key: self._sun(key, self.light[key]) for key in ("sun", "flash") if self.light.get(key)}

    def _sun(self, name: str, how: dict):
        lamp = bpy.data.lights.new(name, "SUN")
        lamp.color, lamp.energy, lamp.angle = kit.linear(how.get("colour", "#ffffff")), float(how.get("power", 1)), math.radians(float(how.get("soft", 5)))
        made = bpy.data.objects.new(name, lamp)
        made.rotation_euler = (-Vector(how.get("from", (-.5, -.7, 1)))).to_track_quat("-Z", "Y").to_euler()
        self.scene.collection.objects.link(made)
        return lamp

    def state(self, name: str):
        """At rest: everything but the flash. In the flash: its own light and a brighter sky, nothing else."""
        rest = name == "rest"
        self.sky.inputs["Strength"].default_value = float(self.light["sky"][1] if rest else self.light["flash"].get("sky", .9))
        for key, lamp in self.suns.items():
            lamp.energy = float(self.light[key].get("power", 1)) if (key == "sun") == rest else 0.
        for power in self.powers:
            power.inputs[1].default_value = 1. if rest else 0.
        for lamp in self.bulbs:
            lamp.energy = lamp["watts"] if rest else 0.

    @property
    def states(self) -> list[str]:
        return ["rest", "flash"] if self.light.get("flash") else ["rest"]

    def _camera(self):
        data = bpy.data.cameras.new("eye")
        self.eye = bpy.data.objects.new("eye", data)
        self.scene.collection.objects.link(self.eye)
        self.scene.camera = self.eye
        data.type, data.sensor_fit, data.clip_start, data.clip_end = "ORTHO", "HORIZONTAL", .01, 200

    def shoot(self, wide: float, pixels, middle, turn, samples: int) -> np.ndarray:
        render = self.scene.render
        render.resolution_x, render.resolution_y = pixels
        self.eye.data.ortho_scale, self.eye.location, self.eye.rotation_euler = wide, middle, turn
        self.cycles.samples = samples
        target = self.out / f".shot-{self.token}.exr"
        render.filepath = str(target)
        bpy.ops.render.render(write_still=True)
        light = kit.read_light(target).astype(np.float32)
        target.unlink()
        return light

    def show(self, *names):
        for name, thing in self.things.items():
            thing.visible_camera = name in names

    # -------------------------------------------------------------- the three measurements
    def piece(self, name: str) -> dict:
        x, y, z, wide, high, turned = self.places[name]
        self.show(name)
        seen = {}
        for state in self.states:
            self.state(state)
            light = self.shoot(wide / self.cells, (wide, high), (x + wide / self.cells / 2, y - SIGHT, z + high / self.cells / 2), (math.pi / 2, 0, 0),
                               self.samples if state == "rest" else max(16, self.samples // 3))
            seen[state] = (light[:, ::-1] if turned else light).astype(np.float16)
        np.savez_compressed(self.out / f"{name}.npz", **seen)
        return {"dark": bool(seen["rest"].mean() < .0012)}

    def floor(self, name: str) -> dict:
        floor = self.level["floors"][name]
        (x0, x1), (y0, y1), z = floor["x"], floor["y"], floor["z"]
        self.show("floor " + name)
        high, strips = max(1, round((y1 - y0) * self.cells / 2)), {state: [] for state in self.states}
        x = x0
        while x < x1 - 1e-6:
            wide = min(STRIP, x1 - x)
            for state, got in strips.items():
                self.state(state)
                got.append(self.shoot(wide, (max(1, round(wide * self.cells / 2)), high), (x + wide / 2, (y0 + y1) / 2, z + 1.2), (0, 0, 0),
                                      self.samples if state == "rest" else max(16, self.samples // 3)))
            x += wide
        seen = {state: np.concatenate(got, 1).astype(np.float16) for state, got in strips.items()}
        np.savez_compressed(self.out / f"floor_{name}.npz", **seen)
        return {"dark": bool(seen["rest"].mean() < .0012)}

    def lane(self) -> dict:
        """Patches in the way of the figures: each shows how much light every slope takes, and in its lower edge what comes from behind."""
        axis = np.linspace(-.92, .92, SLOPES)
        up, across = np.meshgrid(-axis, axis, indexing="ij")
        long = np.maximum(np.hypot(across, up) / .95, 1)
        slopes = np.stack([across / long, up / long], -1)
        turns = np.dstack([slopes * .5 + .5, np.sqrt(1 - (slopes ** 2).sum(-1)) * .5 + .5]).astype(np.float32)
        white = image("white", np.full((2, 2, 3), 255, np.uint8))
        front = self.material("lane", white, image("turns", turns, exact=True))
        front.node_tree.nodes["slope"].inputs["Strength"].default_value = 1
        behind = bpy.data.materials.new("lane behind")
        behind.use_nodes = True
        tree = behind.node_tree
        tree.nodes.clear()
        out, through = tree.nodes.new("ShaderNodeOutputMaterial"), tree.nodes.new("ShaderNodeBsdfTranslucent")
        through.inputs["Color"].default_value = (1, 1, 1, 1)
        tree.links.new(through.outputs[0], out.inputs["Surface"])
        xs, zs = np.arange(-6, float(self.level["end"]) - 2 + STEP, STEP), .3 + np.arange(ROWS) * STEP
        points, uv, which = [], [], []
        for z in zs:
            for x in xs:
                for kind, (low, top) in enumerate(((z - PATCH / 2, z + PATCH / 2 - BAR - .01), (z + PATCH / 2 - BAR, z + PATCH / 2))):
                    points += [(x - PATCH / 2, 0, low), (x + PATCH / 2, 0, low), (x + PATCH / 2, 0, top), (x - PATCH / 2, 0, top)]
                    uv += [(0, 0), (1, 0), (1, 1), (0, 1)]
                    which.append(kind)
        grid = self.mesh("lane", points, uv, [front, behind], which)
        for ray in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
            setattr(grid, ray, False)                                                    # it only looks, it throws no shadow
        self.show()
        tall, low = ROWS * STEP + .6, zs[0] - .5
        measured = np.zeros((len(self.states), 1, ROWS, len(xs), SLOPES * SLOPES + 1, 3), np.float32)
        self.cycles.use_denoising = False
        cell = PATCH / SLOPES, (PATCH - BAR - .01) / SLOPES
        for number, state in enumerate(self.states):
            self.state(state)
            start, done = xs[0] - .5, 0
            while done < len(xs):
                picture = self.shoot(STRIP, (round(STRIP * FINE), round(tall * FINE)), (start + STRIP / 2, -.6, low + tall / 2), (math.pi / 2, 0, 0), max(32, round(self.samples * .42)))

                def mean(x, z, reach):
                    column, row = round((x - start) * FINE), round((low + tall - z) * FINE)
                    return picture[max(0, row - reach):row + reach + 1, max(0, column - reach):column + reach + 1].mean((0, 1))
                while done < len(xs) and xs[done] + PATCH / 2 <= start + STRIP:
                    x = xs[done]
                    for row, z in enumerate(zs):
                        for slope in range(SLOPES * SLOPES):
                            measured[number, 0, row, done, slope] = mean(x - PATCH / 2 + (slope % SLOPES + .5) * cell[0], z + PATCH / 2 - BAR - .01 - (slope // SLOPES + .5) * cell[1], 2)
                        measured[number, 0, row, done, -1] = mean(x, z + PATCH / 2 - BAR / 2, 1)
                    done += 1
                if done < len(xs):
                    start = xs[done] - .5
        self.cycles.use_denoising = True
        np.savez_compressed(self.out / "lane.npz", measured=measured, slopes=slopes, x0=xs[0], z0=zs[0], step=STEP)
        bpy.data.objects.remove(grid)
        return {}


def kit_linear(colour: np.ndarray) -> np.ndarray:
    """sRGB 0..1 -> linear light."""
    return np.where(colour <= .04045, colour / 12.92, ((colour + .055) / 1.055) ** 2.4)


def main(job_file: str) -> None:
    job = json.loads(Path(job_file).read_text(encoding="utf-8"))
    town = Town(job, Path(job_file).stem)
    kit.report(device=town.device)
    for task in job["tasks"]:
        began, (kind, _, name) = time.monotonic(), task.partition(":")
        result = town.lane() if kind == "lane" else getattr(town, kind)(name)
        kit.report(baked=task, seconds=round(time.monotonic() - began, 1), **result)
