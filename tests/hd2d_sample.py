"""A stage and a cast made of numbers, for the tests of the playable HD-2D page: what hd2d_bake.py would render of a floor, a
wall and one pillar, plain figures for the poses of example-fight.js, and a few sounds. No Blender and no painter needed."""
from __future__ import annotations

import json
import math
import wave
from pathlib import Path

import numpy as np
from PIL import Image

from forge_testutils import run_cli, script_path

EYE, PITCH, VIEW, WIDER = (0.0, -19.6, 5.9), 11.0, 28.0, 1.10
SIZE = (640, 360)
SLOPES = 8
CAST = {"hero": {"cells": 24, "light": {"own_light": .15}}, "guard": {"cells": 24, "light": {"own_light": .12, "glow_power": 3.0}},
        "spark": {"cells": 20, "power": 3.0}, "dust": {"cells": 20, "power": 1.2}}
HERO = {"idle": 2, "run": 4, "cut": 4, "hold": 1, "jump": 1, "hurt": 1, "down": 1}
GUARD = {"idle": 2, "raise": 1, "strike": 1, "struck": 1, "bare": 1, "dead": 1}


def rays(size=SIZE, wider: float = WIDER) -> np.ndarray:
    """The way every pixel of the plate looks, from the upper left."""
    half = math.tan(math.radians(VIEW) / 2) * wider
    x = (np.arange(size[0]) + .5) / size[0] * 2 - 1
    y = 1 - (np.arange(size[1]) + .5) / size[1] * 2
    across, up = np.meshgrid(x * half * size[0] / size[1], y * half)
    s, c = math.sin(math.radians(PITCH)), math.cos(math.radians(PITCH))
    return np.stack([across, c + up * s, -s + up * c], -1)


def seen_at(x: float, y: float, z: float) -> tuple[float, float]:
    """A place of the world -> 0..1 on the plate."""
    s, c = math.sin(math.radians(PITCH)), math.cos(math.radians(PITCH))
    dx, dy, dz = x - EYE[0], y - EYE[1], z - EYE[2]
    depth, up, half = dy * c - dz * s, dy * s + dz * c, math.tan(math.radians(VIEW) / 2) * WIDER
    return .5 + .5 * dx / (depth * half * SIZE[0] / SIZE[1]), .5 - .5 * up / (depth * half)


def raw_stage(folder: Path) -> dict:
    """The renders of a small stage as numpy files, and the record hd2d_bake.py gives with them."""
    folder.mkdir(parents=True, exist_ok=True)
    way = rays()
    floor = np.where(way[..., 2] < -1e-3, -EYE[2] / np.minimum(way[..., 2], -1e-3), 1e9)
    wall = (7 - EYE[1]) / way[..., 1]
    on_floor = floor < wall
    place = np.array(EYE) + way * np.where(on_floor, floor, wall)[..., None]
    sky = ~on_floor & (place[..., 2] > 7.5)
    checks = (np.floor(place[..., 0]) + np.floor(np.where(on_floor, place[..., 1], place[..., 2]))) % 2
    colour = np.where(on_floor[..., None], (.42, .36, .30), (.30, .28, .36)) * (.8 + .2 * checks[..., None])
    colour[sky] = 0
    slope = np.where(on_floor[..., None], (0., 0, 1), (0., -1, 0))
    key = colour * .9 * np.exp(-((place[..., 0:1] + 2) / 9) ** 2)
    over = colour * .35
    rest = key + over
    rest[sky] = (.9, .6, .7)

    def keep(name: str, values: np.ndarray) -> None:
        np.save(folder / f"{name}.npy", np.asarray(values, np.float32 if name == "depth" else np.float16))
    tile = (slice(None, None, 2), slice(None, None, 2))
    keep("ground_rest", rest), keep("ground_colour", colour), keep("ground_slope", slope)
    keep("depth", np.where(sky[..., None], 0, place)[tile])
    left, top = seen_at(-6.4, 2, 3.0)
    right, bottom = seen_at(-5.4, 2, 0.0)
    y, x = np.mgrid[:SIZE[1], :SIZE[0]]
    inside = (x >= left * SIZE[0]) & (x < right * SIZE[0]) & (y >= top * SIZE[1]) & (y < bottom * SIZE[1])
    cover = inside.astype(np.float32)
    pillar = np.where(inside[..., None], (.5, .42, .3), 0.)
    keep("things_0_rest", np.where(inside[..., None], pillar * 1.1, rest)), keep("things_0_cover", cover)
    keep("things_0_colour", pillar), keep("things_0_slope", np.where(inside[..., None], (0., -1, 0), 0))
    for name, light in (("rest", rest), ("key", key), ("sky", over)):
        whole = np.where(inside[..., None], pillar * {"rest": 1.1, "key": .8, "sky": .3}[name], light)
        keep(f"all_{name}", whole[tile])
        if name != "rest":
            keep(f"ground_{name}", light[tile])
    keep("mirror", np.zeros((SIZE[1] // 2, SIZE[0] // 2, 3)))
    axis = np.linspace(-.92, .92, SLOPES)
    up, across = np.meshgrid(-axis, axis, indexing="ij")
    long = np.maximum(np.hypot(across, up) / .95, 1)
    slopes = np.stack([across / long, up / long], -1)
    normal = np.concatenate([slopes, np.sqrt(1 - (slopes ** 2).sum(-1, keepdims=True))], -1).reshape(-1, 3)
    lanes, rows, columns = np.array([-1.6, 0., 1.6]), 14, 39
    measured = np.zeros((3, 3, rows, columns, SLOPES ** 2 + 1, 3), np.float32)
    for index, (side, ambient, strength) in enumerate((((0, 0, 1), (.04, .04, .06), (0, 0, 0)), ((.5, .3, .81), (.02, .015, .01), (.9, .7, .5)), ((0, .8, .6), (.05, .05, .09), (.2, .2, .4)))):
        lit = np.maximum(normal @ (np.array(side) / np.linalg.norm(side)), 0)
        measured[index, ..., :-1, :] = np.array(ambient) + lit[:, None] * np.array(strength)
        measured[index, ..., -1, :] = np.array(strength) * .4
    np.savez_compressed(folder / "light.npz", measured=measured, states=np.array(["others", "key", "sky"]), lanes=lanes, place=np.array([-9.5, .25, .5]), slopes=slopes)
    return {"camera": {"eye": list(EYE), "pitch": PITCH, "view": VIEW, "wider": WIDER, "nearWider": 1.5}, "key": {"name": "sun", "at": [60., -120., 90.], "size": 4.0},
            "sky": {"name": "sky", "at": [0., -9., 15.], "size": 12.0}, "wet": 0.0, "lamps": [], "near": None, "thin": 0.0, "parts": ["key", "sky"], "cast": CAST, "sets": ["0"],
            "ground": ["floor", "wall"], "things": [{"name": "pillar", "y": 2.0, "lean": 0, "foot": 0.0, "top": 3.0, "wall": False, "wind": "",
                                                     "rect": [left - .01, top - .01, right + .01, bottom + .01]}]}


def _figure(high: int, wide: int, seed: int, colour) -> np.ndarray:
    """A plain body with a head, one lifted arm and a cell of light, different for every pose."""
    cells = np.zeros((high, wide, 4), np.uint8)
    middle, lean = wide // 2, seed % 5 - 2
    cells[high // 3:, middle - wide // 6:middle + wide // 6] = (*colour, 255)
    cells[2:high // 3, middle - wide // 7 + lean:middle + wide // 7 + lean] = (235, 205, 180, 255)
    cells[high // 3:high // 3 + 4, 2 + seed % 4:middle] = (*(np.array(colour) // 2), 255)
    cells[high // 5:high // 5 + 2, middle - 3 + lean:middle - 1 + lean] = (255, 170, 50, 255)
    return cells


def pictures(folder: Path, more: dict | None = None) -> Path:
    """The cast through the real hd2d_pictures.py -> its folder. more: further entries of the plan, their paintings in folder/source."""
    source = folder / "source"
    sets = {}
    for name, poses, high, wide, colour in (("hero", HERO, 40, 30, (150, 60, 70)), ("guard", GUARD, 84, 80, (90, 100, 110))):
        (source / name).mkdir(parents=True, exist_ok=True)
        record = {}
        for number, (pose, count) in enumerate(poses.items()):
            for k in range(count):
                key = f"{pose}_{k}" if count > 1 else pose
                Image.fromarray(_figure(high, wide, 3 * number + k, colour), "RGBA").save(source / name / f"{key}.png")
                record[key] = {"file": f"{key}.png", "x": -wide // 2, "y": 0}
        (source / name / "poses.json").write_text(json.dumps({"poses": record}), encoding="utf-8")
        sets[name] = {"input": f"{name}/poses.json", "glow": ["#ffaa32"], "reach": .05}
    burst = np.full((160, 320, 3), (255, 0, 255), np.uint8)
    y, x = np.mgrid[:160, :320]
    for k in range(4):
        burst[np.hypot(x - 40 - 80 * k, y - 80) < 12 + 6 * k] = (255, 190, 90)
    Image.fromarray(burst).save(source / "burst.png")
    plan = {"sets": sets, "effects": {name: {"input": "burst.png", "cell": 4, "rows": 1, "columns": 4, "colors": 4} for name in ("spark", "dust")}, **(more or {})}
    (source / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    done = run_cli([script_path("generate2dmap", "hd2d_pictures"), "--plan", source / "plan.json", "--output-dir", folder / "pictures"], timeout=60)
    assert done.returncode == 0, done.stderr
    return folder / "pictures"


def sounds(folder: Path, names=("hit", "swing", "dash", "music.fight", "air.wind"), rate: int = 24000) -> Path:
    """Short tones, each at a height of its own, as files."""
    folder.mkdir(parents=True, exist_ok=True)
    for number, name in enumerate(names):
        t = np.arange(round(rate * (.5 if name.startswith(("music", "air")) else .15))) / rate
        tone = np.sin(2 * np.pi * 220 * (number + 1) * t) * (.2 + .15 * number)
        with wave.open(str(folder / f"{name}.wav"), "wb") as file:
            file.setnchannels(1), file.setsampwidth(2), file.setframerate(rate)
            file.writeframes((tone * 32000).astype("<i2").tobytes())
    return folder
