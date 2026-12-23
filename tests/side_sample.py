"""A small street without a painter, for the tests of side_view.py: a front with a lit window, a lamp that hangs out, a rail and an
open door, two single things, a floor, what is far, near and hangs on a rope, a hero of a few cells - and light as Blender would give it."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

PX = 3                                      # px of a painting for one cell
MAGENTA = (255, 0, 255)
WALL, WINDOW, LAMP = (150, 110, 80), (250, 200, 110), (255, 170, 80)
LIGHT = (.5, .4, .3)                        # what arrives everywhere in the made-up light


def _save(cells: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.repeat(np.repeat(cells.astype(np.uint8), PX, 0), PX, 1)).save(path)


def _page(high: int, wide: int, colour=MAGENTA) -> np.ndarray:
    return np.tile(np.array(colour, np.uint8), (high, wide, 1))


def paint(folder: Path) -> None:
    """All paintings of the street, as px files."""
    front, depth, light = _page(90, 120, WALL), _page(90, 120, (60, 60, 60)), _page(90, 120, (0, 0, 0))
    front[::6] = front[:, ::15] = (124, 88, 62)                                                       # joints
    parts = {"eave": (slice(10, 22), slice(0, 120), (70, 90, 140), 225), "window": (slice(30, 50), slice(10, 34), WINDOW, 25), "lamp": (slice(28, 44), slice(84, 98), LAMP, 225),
             "rail": (slice(70, 73), slice(4, 44), (110, 70, 40), 182)}
    for name, (rows, columns, colour, grey) in parts.items():
        front[rows, columns], depth[rows, columns] = colour, grey
        if name in ("window", "lamp"):
            light[rows, columns] = colour
    for page in (front, depth):
        page[60:, 50:70] = page[:10, 100:] = MAGENTA                                                  # a door one looks through, sky at the upper right
    _save(front, folder / "gen/front.png"), _save(depth, folder / "gen/front_depth.png"), _save(light, folder / "gen/front_light.png")
    things, near = _page(60, 100), _page(60, 100)
    things[30:54, 6:36], near[30:54, 6:36] = (160, 120, 60), (97, 97, 97)
    things[10:54, 60:72], near[10:54, 60:72] = (90, 90, 100), (136, 136, 136)
    _save(things, folder / "gen/things.png"), _save(near, folder / "gen/things_depth.png")
    planks = _page(48, 48, (120, 84, 56))
    planks[::12], planks[:, ::24] = (84, 56, 40), (90, 60, 42)
    _save(planks, folder / "gen/planks.png")
    sky = np.linspace((40, 60, 120), (220, 180, 160), 54)[:, None].repeat(96, 1)
    _save(sky, folder / "gen/sky.png")
    hills = _page(30, 90)
    hills[12:] = (60, 80, 110)
    _save(hills, folder / "gen/hills.png")
    ropes = _page(60, 90)
    ropes[4:6], ropes[34:36] = (150, 120, 80), (150, 120, 80)
    ropes[6:22, 20:34] = (90, 140, 170)
    _save(ropes, folder / "gen/ropes.png")
    leaf = _page(60, 80)
    leaf[5:55, 10:60] = (20, 24, 30)
    _save(leaf, folder / "gen/near.png")
    y, x = np.mgrid[:20, :30]
    puff = np.where((((y % 10 - 4.5) ** 2 + (x % 10 - 4.5) ** 2) < 12)[..., None], (240, 240, 255), MAGENTA)
    Image.fromarray(np.repeat(np.repeat(puff.astype(np.uint8), 8, 0), 8, 1)).save(folder / "gen/puff.png")
    hero, poses = folder / "hero", {}
    hero.mkdir(exist_ok=True)
    for number, name in enumerate([*(f"run{k}" for k in range(1, 9)), "stand_0", "stand_1", "rise", "top", "fall", "land"]):
        drawing = np.zeros((24, 12, 4), np.uint8)
        drawing[1:, 2 + number % 3:10] = (200 - number * 9, 90 + number * 8, 60, 255)
        drawing[3:7, 4:9] = (240, 200, 170, 255)
        Image.fromarray(drawing).save(hero / f"{name}.png")
        poses[name] = {"file": f"{name}.png", "x": -6, "y": 0}
    (hero / "poses.json").write_text(json.dumps({"poses": poses}), encoding="utf-8")


def level(folder: Path, **more) -> Path:
    """The level file; more = parts that replace the ones here (None takes a part away)."""
    told = {
        "title": "Test street", "end": 40,
        "pieces": {"front": {"painting": "gen/front.png", "depth": "gen/front_depth.png", "light": "gen/front_light.png", "wide": 120, "colors": 24},
                   "things": {"painting": "gen/things.png", "depth": "gen/things_depth.png", "wide": 100, "colors": 12, "names": ["crate", "post"]}},
        "tiles": {"planks": {"painting": "gen/planks.png", "wide": 48, "colors": 8}},
        "floors": {"street": {"x": [-14, 24], "y": [-2, 4], "z": 0, "tile": "planks"}, "pier": {"x": [27, 40], "y": [-2, 3], "z": 1, "tile": "planks", "wet": 0}},
        "put": [{"name": "house", "piece": "front", "x": 2, "y": 4, "z": 0}, {"name": "house 2", "piece": "front", "x": 12, "y": 4, "z": 0, "turned": True},
                {"name": "crate 1", "piece": "crate", "x": 8, "y": 1, "z": 0}, {"name": "crate 2", "piece": "crate", "x": 30, "y": 1, "z": 1, "like": "crate 1"},
                {"name": "post", "piece": "post", "x": 20, "y": 1.5, "z": 0}],
        "stands": [{"x": [8, 9], "z": 1.1}, {"x": [15, 17], "z": 1, "through": True}],
        "water": -2.5,
        "sky": {"painting": "gen/sky.png", "wide": 96, "colors": 16}, "far": [{"painting": "gen/hills.png", "wide": 90, "cells": 12, "y": 30, "z": -4}],
        "hang": {"painting": "gen/ropes.png", "wide": 90, "lines": [{"line": 0, "x": 5, "y": 2, "z": 6}]},
        "near": {"painting": "gen/near.png", "wide": 80, "things": [{"thing": 0, "x": 12, "share": .2, "from": "above"}]},
        "figures": {"hero": {"from": "hero/poses.json"}}, "effects": {"puff": {"painting": "gen/puff.png", "cell": 8}},
        "look": {"rain": 1, "wet": 1}, "game": {}}
    told.update(more)
    path = folder / "level.json"
    path.write_text(json.dumps({key: value for key, value in told.items() if value is not None}), encoding="utf-8")
    return path


def light(level_file: Path, pieces: Path, folder: Path, linear) -> None:
    """The files side_view.py bake would write: LIGHT on everything, and on the lane more of it on slopes that look to the upper left."""
    told = json.loads(level_file.read_text(encoding="utf-8"))
    folder.mkdir()
    for entry in told["put"]:
        if not entry.get("like"):
            with np.load(pieces / f"{entry['piece']}.npz") as piece:
                np.savez(folder / f"{entry['name']}.npz", rest=(linear(piece["colour"]) * LIGHT).astype(np.float16))
    for name, floor in told["floors"].items():
        with np.load(pieces / f"tile_{floor['tile']}.npz") as tile:
            colour, side = linear(tile["colour"]), tile["colour"].shape[0]
        wide, high = (round((floor[axis][1] - floor[axis][0]) * 18) for axis in "xy")
        x, y = np.meshgrid(floor["x"][0] + (np.arange(wide) + .5) / 18, floor["y"][1] - (np.arange(high) + .5) / 18)
        seen = np.mean([colour[(side - 1 - np.floor(y * 36 + i).astype(int)) % side, np.floor(x * 36 + j).astype(int) % side] for i in (-.5, .5) for j in (-.5, .5)], 0)
        np.savez(folder / f"floor_{name}.npz", rest=(seen * LIGHT).astype(np.float16))
    axis = np.linspace(-.8, .8, 5)
    up, across = np.meshgrid(-axis, axis, indexing="ij")
    long = np.maximum(np.hypot(across, up) / .95, 1)
    slopes = np.stack([across / long, up / long], -1)
    normal = np.dstack([slopes, np.sqrt(1 - (slopes ** 2).sum(-1))]).reshape(-1, 3)
    side = np.array([-.5, .5, .707])
    lit = np.r_[.2 + .6 * np.maximum(normal @ (side / np.linalg.norm(side)), 0), .1]
    np.savez(folder / "lane.npz", measured=np.tile((lit[:, None] * (1, .8, .6)).astype(np.float32), (1, 1, 17, 50, 1, 1)), slopes=slopes, x0=-6.0, z0=.3, step=.75)
    (folder / "light.json").write_text("{}", encoding="utf-8")
