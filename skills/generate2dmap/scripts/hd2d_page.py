#!/usr/bin/env python3
"""Turn an HD-2D stage into a fight that is played in a browser: the scene of the film, drawn anew in every frame.

  layers    the light of a stage script as layers (Blender, minutes, once a stage)
  figures   every drawing the fight uses, on sheets (again after a new pose)
  sounds    a folder of sounds as one file
  places    drawings with a grid of cells: where is the horn, the eye, the hand
  build     all of it and the fight's own script -> one HTML file that needs nothing else
  play      let the page play by itself, well, badly and not at all, and say what is wrong
  film      film the page playing, 60 pictures a second, with its own sound

The words and boards of the page come from hd2d_boards.py. T in fight.js, play and film counts 30 a second.
"""
from __future__ import annotations

import argparse
import base64
import html
import http.server
import json
import math
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw, features

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_av  # noqa: E402  (this skill's vendored copies)
import forge_core  # noqa: E402
import hd2d_stage  # noqa: E402

SCHEMA = "generate2dmap.hd2d_page.v1"
TOOL = {"name": "hd2d_page", "version": forge_core.FORGE_PACKAGE_VERSION}
ASSETS = Path(__file__).resolve().parent.parent / "assets" / "hd2d-page"
PLATE = (1920, 1080)            # the size of the layers in the page, when they show 1.10 times the view
EXIT_NO_PROGRAM = 3             # no Blender (layers, figures) or no browser (play, film)
LAYERS_NOT_PROVEN = [
    "That the page looks like the film: compare its picture at rest with hd2d_stage.py render.",
    "That nothing tears when the camera moves: play it with the widest moves of the fight.",
]


# ------------------------------------------------------------------ light in 8 bits
def encode(light: np.ndarray) -> np.ndarray:
    """0 to about 16 in 8 bits, with the finest steps in the darks (the page decodes it again)."""
    light = np.maximum(np.nan_to_num(light.astype(np.float32)), 0)
    return (light / (light + .5)) ** (1 / 2.4)


def decode(value: np.ndarray) -> np.ndarray:
    part = np.minimum(value.astype(np.float32) ** 2.4, .985)
    return .5 * part / (1 - part)


def sized(values: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Another size (width, height), area by area: nothing rings beside a bright cell."""
    if values.shape[1::-1] == size:
        return values.astype(np.float32)
    if values.ndim == 2:
        return np.asarray(Image.fromarray(values.astype(np.float32), "F").resize(size, Image.Resampling.HAMMING))
    return np.stack([sized(values[..., channel], size) for channel in range(values.shape[2])], -1)


def picture_format() -> str:
    return "avif" if features.check("avif") else "webp"


def save(values: np.ndarray, target: Path, quality: int = 84) -> str:
    """0..1 -> an 8 bit picture in the smallest format there is."""
    values = np.repeat(values[..., None], 3, -1) if values.ndim == 2 else values
    picture = Image.fromarray((np.clip(values, 0, 1) * 255 + .5).astype(np.uint8), "RGB")
    target = target.with_suffix("." + picture_format())
    if target.suffix == ".avif":
        picture.save(target, quality=quality, subsampling="4:4:4", speed=6)
    else:
        picture.save(target, quality=quality + 6, method=6)
    return target.name


def blurred(values: np.ndarray, size: float) -> np.ndarray:
    from scipy import ndimage
    return ndimage.gaussian_filter(values, (size, size, 0)[:values.ndim], mode="nearest")


# ------------------------------------------------------------------ packing
def pack_depth(place: np.ndarray, camera: dict[str, Any], target: Path) -> dict[str, Any]:
    """1 / depth in 16 bits, second differences, high bytes first: what is far away needs no precision."""
    import zlib
    eye, pitch = np.array(camera["eye"], np.float32), math.radians(camera["pitch"])
    away = place - eye
    depth = away[..., 1] * math.cos(pitch) - away[..., 2] * math.sin(pitch)
    empty = (np.abs(place).sum(-1) < 1e-6) | (depth <= .1)
    depth = np.where(empty, depth[~empty].max(initial=100.0), depth)
    near, far = 1 / float(depth.min()) * 1.001, 1 / float(depth.max()) * .999
    steps = np.round(np.clip((1 / depth - far) / (near - far), 0, 1) * 65535).astype(np.int64)
    down = np.diff(steps, axis=0, prepend=0)
    both = (np.diff(down, axis=1, prepend=0) & 0xffff).astype(np.uint16)
    target.write_bytes(zlib.compress(b"".join([(both >> 8).astype(np.uint8).tobytes(), (both & 255).astype(np.uint8).tobytes()]), 9))
    return {"size": [depth.shape[1], depth.shape[0]], "near": near, "far": far}


def own_rim(light: np.ndarray, cover: np.ndarray) -> np.ndarray:
    """The soft rim of a thing in the thing's own colour: there the difference of two renders is mostly noise."""
    solid = np.clip((cover - .6) / .35, 0, 1)[..., None]
    own = light / np.maximum(cover, .05)[..., None]
    weight = blurred(solid[..., 0], 2.5)[..., None]
    filled = blurred(own * solid, 2.5) / np.maximum(weight, 1e-4)
    trust = np.clip(weight / .02, 0, 1) * (1 - solid)
    return light * (1 - trust) + filled * cover[..., None] * trust


def shelves(sizes: list[tuple[int, int]], width: int = 2048, gap: int = 2) -> tuple[list[tuple[int, int]], tuple[int, int]]:
    """Places for boxes on one sheet, the high ones first -> (x, y) of each, the size of the sheet."""
    places: list[tuple[int, int]] = [(0, 0)] * len(sizes)
    x = y = high = 0
    widest = max([width, *(w + 2 * gap for w, _ in sizes)])
    for index in sorted(range(len(sizes)), key=lambda k: (-sizes[k][1], -sizes[k][0], k)):
        w, h = sizes[index]
        if x + w + 2 * gap > widest:
            x, y, high = 0, y + high, 0
        places[index] = (x + gap, y + gap)
        x, high = x + w + 2 * gap, max(high, h + 2 * gap)
    return places, (widest, y + high)


def pack_things(raw: Path, stage: dict[str, Any], folder: Path, plate: tuple[int, int], ground: np.ndarray) -> dict[str, Any]:
    """Every thing cut out of its render: the light it sends without the ground behind it, its shape, colour and slopes."""
    if not stage["things"]:
        return {"size": [4, 4]}
    boxes = []
    for thing in stage["things"]:
        left, top, right, bottom = thing["rect"]
        boxes.append((math.floor(left * plate[0]), math.floor(top * plate[1]), min(plate[0], math.ceil(right * plate[0])),
                      min(plate[1], math.ceil(bottom * plate[1]))))
    places, size = shelves([(right - left, bottom - top) for left, top, right, bottom in boxes])
    sheets = {name: np.zeros((size[1], size[0], 3), np.float32) for name in ("light", "colour", "slope")}
    sheets["slope"][:] = .5
    cover_sheet = np.zeros((size[1], size[0]), np.float32)
    for one in stage["sets"]:
        tag = "things_" + one.replace(",", "-")
        rest, cover, colour, slope = (sized(np.load(raw / f"{tag}_{name}.npy"), plate) for name in ("rest", "cover", "colour", "slope"))
        cover = np.clip(cover, 0, 1)
        light = own_rim(np.maximum(rest - (1 - cover[..., None]) * ground, 0) * (cover[..., None] > .002), cover)
        solid = np.maximum(cover, .02)[..., None]
        colour, slope = colour / solid, slope / np.maximum(np.linalg.norm(slope, axis=-1, keepdims=True), 1e-3)
        for index in map(int, one.split(",")):
            left, top, right, bottom = boxes[index]
            x, y = places[index]
            there = (slice(y, y + bottom - top), slice(x, x + right - left))
            here = (slice(top, bottom), slice(left, right))
            sheets["light"][there] = light[here]
            sheets["colour"][there] = np.clip(colour[here], 0, 1) ** (1 / 2.2)
            sheets["slope"][there] = slope[here] * .5 + .5
            cover_sheet[there] = cover[here]
    for thing, box, place in zip(stage["things"], boxes, places):
        thing["box"], thing["at"] = list(box), list(place)
        thing.pop("rect")
    save(encode(sheets["light"]), folder / "things_light", 86)
    save(sheets["colour"], folder / "things_colour", 80)
    save(sheets["slope"], folder / "things_slope", 80)
    save(cover_sheet, folder / "things_cover", 88)
    return {"size": list(size)}


def pack_shares(raw: Path, name: str, rest: np.ndarray, parts: list[str], tile: tuple[int, int]) -> np.ndarray:
    """What share of the light at rest each lamp has, as tiles two abreast (the page can only take away or add shares)."""
    rows = max(1, math.ceil(len(parts) / 2))
    sheet = np.zeros((rows * tile[1], 2 * tile[0], 3), np.float32)
    rest = sized(rest, tile)
    for index, part in enumerate(parts):
        own = sized(np.load(raw / f"{name}_{part}.npy"), tile)
        x, y = index % 2 * tile[0], index // 2 * tile[1]
        sheet[y:y + tile[1], x:x + tile[0]] = np.sqrt(np.clip((own + 1e-4) / (rest + 2e-4), 0, 1))
    return sheet


def fit_light(measured: np.ndarray, slopes: np.ndarray, directions: int = 900) -> tuple[np.ndarray, float]:
    """What reaches a white cell of any slope at every place, as three colours: light from everywhere, light from one
    side (with that side) and light from behind -> (..., 3, 4) and the mean error as a share of the light."""
    from scipy import ndimage
    values = ndimage.gaussian_filter(measured, (0, 0, .6, .6, 0, 0), mode="nearest").astype(np.float64)
    front, behind = values[..., :-1, :], values[..., -1, :]
    shape = front.shape[:-2]
    flat = front.reshape(-1, front.shape[-2], 3)
    normals = np.concatenate([slopes.reshape(-1, 2), np.sqrt(1 - (slopes.reshape(-1, 2) ** 2).sum(-1, keepdims=True))], -1)
    k = np.arange(directions) + .5                                          # even over the ball, towards the camera and to the sides
    z = 1 - k / directions * 1.55
    turn = math.pi * (1 + 5 ** .5) * k
    sides = np.stack([np.sqrt(1 - z * z) * np.cos(turn), np.sqrt(1 - z * z) * np.sin(turn), z], -1)

    def solve(lit: np.ndarray, seen: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """lit (..., slopes), seen (..., slopes, 3) -> ambient, strength, error."""
        mean, middle = lit.mean(-1)[..., None], seen.mean(-2)
        spread = np.maximum(((lit - mean) ** 2).sum(-1), 1e-9)[..., None]
        strength = np.maximum(((lit - mean)[..., None] * seen).sum(-2) / spread, 0)
        ambient = middle - strength * mean
        low = ambient < 0                                                    # nothing gives less than no light
        alone = (lit[..., None] * seen).sum(-2) / np.maximum((lit ** 2).sum(-1), 1e-9)[..., None]
        strength, ambient = np.where(low, alone, strength), np.maximum(ambient, 0)
        error = ((ambient[..., None, :] + strength[..., None, :] * lit[..., None] - seen) ** 2).sum((-1, -2))
        return ambient, strength, error
    lit = np.maximum(normals @ sides.T, 0).T                                 # direction x slope
    best = np.empty(len(flat), np.int64)
    centred = lit - lit.mean(-1, keepdims=True)
    centred /= np.sqrt(np.maximum((centred ** 2).sum(-1, keepdims=True), 1e-9))
    for start in range(0, len(flat), 1024):
        part = flat[start:start + 1024]
        gain = np.maximum(centred @ part.transpose(1, 0, 2).reshape(part.shape[1], -1), 0).reshape(len(centred), -1, 3)
        best[start:start + 1024] = (gain ** 2).sum(-1).argmax(0)
    side = sides[best]
    ambient, strength, _ = solve(np.maximum((side[:, None] * normals[None]).sum(-1), 0), flat)
    pull = (side * strength.sum(-1, keepdims=True)).reshape(*shape, 3)       # neighbours agree on where the light comes from
    pull = ndimage.gaussian_filter(pull, (0, .35, .8, .8, 0), mode="nearest").reshape(-1, 3)
    side = pull / np.maximum(np.linalg.norm(pull, axis=-1, keepdims=True), 1e-9)
    side[np.linalg.norm(pull, axis=-1) < 1e-7] = (0, 0, 1)
    ambient, strength, error = solve(np.maximum((side[:, None] * normals[None]).sum(-1), 0), flat)
    out = np.zeros((len(flat), 3, 4), np.float32)
    out[:, 0, :3], out[:, 1, :3], out[:, 2, :3] = ambient, strength, behind.reshape(-1, 3)
    out[:, :, 3] = side
    miss = float(np.sqrt(error.sum() / flat.shape[1] / 3 / len(flat)) / max(flat.mean(), 1e-9))
    return out.reshape(*shape, 3, 4), miss


def pack_light(raw: Path, target: Path) -> dict[str, Any]:
    """The light for the figures as one small picture of half floats: a row of places for every height, then the next lane,
    then the next of the three colours, then the next lamp."""
    with np.load(raw / "light.npz") as light:
        measured, states, lanes, place, slopes = (light[name] for name in ("measured", "states", "lanes", "place", "slopes"))
    fitted, miss = fit_light(measured, slopes)
    lamps, count, rows, columns = fitted.shape[:4]
    sheet = np.moveaxis(fitted, 4, 1).reshape(lamps * 3 * count * rows, columns, 4)
    target.write_bytes(np.minimum(sheet, 6e4).astype("<f2").tobytes())
    return {"lamps": [str(name) for name in states], "lanes": [float(lanes[0]), float(lanes[1] - lanes[0]), count], "rows": rows,
            "columns": columns, "x": float(place[0]), "low": float(place[1]), "step": float(place[2]), "miss": round(miss, 3)}


def pack(raw: Path, stage: dict[str, Any], look: dict[str, Any], folder: Path) -> dict[str, Any]:
    """The renders of hd2d_bake.py -> the pictures and numbers a page needs."""
    rest = np.load(raw / "ground_rest.npy").astype(np.float32)
    fine = max(1.0, stage["camera"]["wider"] / 1.10)                         # more to see: more cells, as fine as before
    plate = (min(round(PLATE[0] * fine / 16) * 16, rest.shape[1]), min(round(PLATE[1] * fine / 18) * 18, rest.shape[0]))
    ground, tile = sized(rest, plate), (plate[0] // 2, plate[1] // 2)
    slope = sized(np.load(raw / "ground_slope.npy"), plate)
    colour = sized(np.load(raw / "ground_colour.npy"), plate)
    out = {"plate": list(plate), "camera": stage["camera"], "look": {**hd2d_stage.LOOK_DEFAULT, **look}, "parts": stage["parts"],
           "lamps": stage["lamps"], "key": stage["key"], "sky": stage["sky"], "wet": stage["wet"], "thin": stage["thin"], "near": None, "mirror": 0.0}
    out["depth"] = pack_depth(np.load(raw / "depth.npy"), stage["camera"], folder / "depth.z")
    out["atlas"] = pack_things(raw, stage, folder, plate, ground)["size"]
    out["things"] = stage["things"]
    save(encode(ground), folder / "ground_light", 86)
    save(np.clip(colour, 0, 1) ** (1 / 2.2), folder / "ground_colour", 82)
    save(slope / np.maximum(np.linalg.norm(slope, axis=-1, keepdims=True), 1e-3) * .5 + .5, folder / "ground_slope", 80)
    if stage["parts"]:
        save(pack_shares(raw, "ground", rest, stage["parts"], tile), folder / "ground_share", 80)
        save(pack_shares(raw, "all", np.load(raw / "all_rest.npy"), stage["parts"], tile), folder / "things_share", 80)
    if (raw / "near.npy").is_file():
        near = sized(np.load(raw / "near.npy"), tile)
        save(encode(near[..., :3]), folder / "near_light", 80)
        save(near[..., 3], folder / "near_cover", 84)
        out["near"] = stage["near"]
    mirror = sized(np.load(raw / "mirror.npy"), tile)
    if float(np.percentile(mirror, 99)) > .01:
        out["mirror"] = float(max(mirror.max(), 1e-3))
        save(np.sqrt(np.clip(mirror.mean(-1) / out["mirror"], 0, 1)), folder / "mirror", 74)
    if (raw / "air.npy").is_file():
        save(encode(blurred(np.load(raw / "air.npy").astype(np.float32), 1.2) * 4), folder / "air", 90)      # it is faint: four times as bright
    out["light"] = pack_light(raw, folder / "light.bin")
    return out


# ------------------------------------------------------------------ the drawings
FIGURE_LIGHT = {"own_light": .1, "sides": (.5, .5, 1.0), "back": .9, "rim": (1, 1, 1), "tint": (1, 1, 1), "saturation": 1.0,
                "value": 1.0, "glow_power": 0.0, "glow_tint": (1, 1, 1)}       # hd2d_kit.figure_material


def _srgb(light: np.ndarray) -> np.ndarray:
    light = np.clip(light, 0, 1)
    return np.where(light <= .0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - .055)


def _linear(value: np.ndarray) -> np.ndarray:
    return np.where(value <= .04045, value / 12.92, ((value + .055) / 1.055) ** 2.4)


def pack_cast(pictures: Path, cast: dict[str, Any], folder: Path) -> dict[str, Any]:
    """Every drawing of every set on two sheets: figures with their slopes, rims and cells that are light, and effects."""
    records = json.loads((pictures / "pictures.json").read_text(encoding="utf-8"))["pictures"]
    lit, light, names = [], [], list(cast)
    for index, name in enumerate(names):
        own = [(key, record) for key, record in records.items() if record.get("set") == name]
        if not own:
            raise ValueError(f"the page needs the set {name!r}, {pictures / 'pictures.json'} has none; it has: "
                             + ", ".join(sorted({record["set"] for record in records.values() if record.get("set")})))
        (light if cast[name].get("power") else lit).extend((key, record, index) for key, record in own)
    at: dict[str, list] = {}
    sheet_sizes = {}
    for page, chosen in ((0, lit), (1, light)):
        if not chosen:
            continue
        places, size = shelves([tuple(record["size"]) for _, record, _ in chosen], gap=1)
        colours = np.zeros((size[1], size[0], 4), np.uint8)
        maps = np.zeros((size[1], size[0], 3), np.uint8)
        maps[..., :2] = 128
        for (key, record, index), (x, y) in zip(chosen, places):
            with Image.open(pictures / f"{key}.png") as opened:
                drawing = np.asarray(opened.convert("RGBA"))
            high, wide = drawing.shape[:2]
            there = (slice(y, y + high), slice(x, x + wide))
            kind = record["kind"]
            middle, foot = (record["middle"] if kind == "effects" else (record.get("foot"), record.get("ground")))
            at[key] = [page, x, y, wide, high, wide / 2 if middle is None else middle, high if foot is None else foot, index]
            if page:
                colours[there] = drawing
                continue
            how = {**FIGURE_LIGHT, **cast[names[index]].get("light", {})}
            values = {}
            for part in "nre":
                file = pictures / f"{key}_{part}.png"
                if file.is_file():
                    with Image.open(file) as opened:
                        values[part] = np.asarray(opened.convert("RGB" if part != "e" else "L"), np.float32) / 255
            tone = _linear(drawing[..., :3] / 255)
            grey = (tone @ np.array([.2126, .7152, .0722]))[..., None]
            own_colour = np.clip((grey + (tone - grey) * how["saturation"]) * how["value"] * np.array(how["tint"]), 0, 1)
            glow = values["e"] > .5 if "e" in values and how["glow_power"] else np.zeros((high, wide), bool)
            own_colour[glow] = np.clip(tone[glow] * np.array(how["glow_tint"]), 0, 1)
            colours[there] = np.dstack([(_srgb(own_colour) * 255 + .5).astype(np.uint8), drawing[..., 3]])
            if "n" in values:                                               # steps of eight: a cell needs no finer slope
                maps[there][..., :2] = np.clip(np.round(values["n"][..., :2] * 255 / 8) * 8, 0, 255).astype(np.uint8)
            if "r" in values:
                rim = np.clip(values["r"] @ np.array(how["sides"], np.float32) * how["back"], 0, 1)
                maps[there][..., 2] = (rim * 127 + .5).astype(np.uint8)
            maps[there][..., 2][glow] = 255
        sheet_sizes[page] = list(size)
        Image.fromarray(colours, "RGBA").save(folder / ("effects.webp" if page else "figures.webp"), lossless=True, quality=60, method=4, exact=False)
        if not page:
            Image.fromarray(maps, "RGB").save(folder / "figures_maps.webp", lossless=True, quality=60, method=4)
    if 0 not in sheet_sizes:
        raise ValueError("a page needs at least one figure (stage.figure in the stage script)")
    sets = [{"name": name, "cells": cast[name]["cells"], **({"power": cast[name]["power"]} if cast[name].get("power") else
             {"light": {key: ([round(float(v), 4) for v in value] if isinstance(value, (list, tuple)) else value)
                        for key, value in cast[name].get("light", {}).items() if key in ("own_light", "rim", "glow_power")}})} for name in names]
    return {"figures": sheet_sizes[0], "effects": sheet_sizes.get(1), "sets": sets, "at": at}


def places(pictures: Path, names: Sequence[str], target: Path) -> dict[str, Any]:
    """Drawings with a grid of cells counted from their feet, to read off where an eye, a horn or a lantern is (spots in fight.js)."""
    records = json.loads((pictures / "pictures.json").read_text(encoding="utf-8"))["pictures"]
    shown = []
    for asked in names:
        name = asked if asked in records else f"{asked}_0"                       # a pose that moves: its first drawing
        record = records.get(name)
        if not record or record.get("foot") is None:
            near = [key for key, one in records.items() if one.get("foot") is not None and key.split("_")[0] == asked.split("_")[0]]
            raise ValueError(f"no standing drawing {asked!r} in {pictures / 'pictures.json'}" + (f"; there are {', '.join(near[:12])}" if near else ""))
        with Image.open(pictures / f"{name}.png") as opened:
            drawing = opened.convert("RGBA")
        zoom = max(1, min(4, 620 // max(drawing.size)))
        wide, high = drawing.width * zoom, drawing.height * zoom
        tile = Image.new("RGB", (wide + 44, high + 40), (52, 48, 64))
        tile.paste(big := drawing.resize((wide, high), Image.Resampling.NEAREST), (40, 18), big)
        pen = ImageDraw.Draw(tile, "RGBA")
        foot, ground = record["foot"], record["ground"]
        for cells in range(-600, 601, 10):
            x, y, line = 40 + (foot + cells) * zoom, 18 + (ground - cells) * zoom, (255, 255, 255, 90 if cells % 50 == 0 else 34)
            if 40 <= x < 40 + wide:
                pen.line([(x, 18), (x, 18 + high)], line)
                if cells % 20 == 0:
                    pen.text((x - 8, 20 + high), str(cells), fill=(255, 220, 140))
            if 18 <= y < 18 + high:
                pen.line([(40, y), (40 + wide, y)], line)
                if cells % 20 == 0:
                    pen.text((6, y - 6), str(cells), fill=(255, 220, 140))
        pen.text((40, 3), name, fill=(255, 255, 255))
        shown.append(tile)
    across = max(1, min(3, 1900 // max(tile.width for tile in shown)))
    rows = [shown[i:i + across] for i in range(0, len(shown), across)]
    sheet = Image.new("RGB", (max(sum(t.width for t in row) for row in rows), sum(max(t.height for t in row) for row in rows)), (30, 28, 38))
    y = 0
    for row in rows:
        x = 0
        for tile in row:
            sheet.paste(tile, (x, y))
            x += tile.width
        y += max(tile.height for tile in row)
    sheet.save(target)
    return {"picture": str(target), "names": list(names)}


# ------------------------------------------------------------------ sounds
SOUND_FILES = (".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aif", ".aiff", ".opus")
RATE = 48000


def pack_sounds(sounds: Path, folder: Path) -> dict[str, Any]:
    """A folder of sounds (hit.wav, hit.big.wav, music.fight.wav, air.wind.wav ...) -> one file and where each one is in it.
    sounds.json beside them, optional: {"loops": ["music.menu", "music.fight"], "loud": {"hit": .8}, "duck": {"slam": [.5, .45]},
    "instead": {"music.ready": "music.fight"}, "vary": {"hit": .05}}: which pieces run side by side, how loud a file is played, how far (and for how
    many seconds) the music steps back for a sound, which piece stands in for a missing one, which sounds come a little higher or lower
    each time (a row of blows that are all the same is a machine)."""
    plan = json.loads((sounds / "sounds.json").read_text(encoding="utf-8-sig")) if (sounds / "sounds.json").is_file() else {}
    unknown = set(plan) - {"loops", "loud", "duck", "instead", "vary"}
    if unknown:
        raise ValueError(f"sounds.json has no {', '.join(sorted(unknown))}")
    files = {file.stem: file for file in sorted(sounds.iterdir()) if file.suffix.lower() in SOUND_FILES}
    if not files:
        raise ValueError(f"no sounds in {sounds}")
    if "instead" in plan:                                                       # moods, with or without the "music." of their files
        plan["instead"] = {mood.removeprefix("music."): track.removeprefix("music.") for mood, track in plan["instead"].items()}
    lost = [name for name in [*plan.get("loops", []), *plan.get("loud", {}), *(f"music.{track}" for track in plan.get("instead", {}).values())] if name not in files]
    if lost:
        raise ValueError(f"sounds.json names {', '.join(sorted(set(lost)))}: no such sound in {sounds}")
    plan.setdefault("loops", [name for name in files if name.startswith("music.") and name[6:] not in ("title", "intro", "finish", "lose")])
    turning = {*plan["loops"], *(name for name in files if name == "music.title" or name.startswith("air."))}

    def read(file: Path) -> np.ndarray:
        told = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", str(file)], capture_output=True, text=True, check=False)
        one = told.stdout.strip().rstrip(",") == "1"                             # ffmpeg would play a sound of one channel 3 dB softer on two
        done = subprocess.run(["ffmpeg", "-v", "error", "-i", str(file), "-ac", "1" if one else "2", "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True, check=False)
        if done.returncode or not done.stdout:
            raise ValueError(f"ffmpeg cannot read {file.name}: {done.stderr.decode(errors='replace').strip()[-200:]}")
        wave = np.frombuffer(done.stdout, "<f4")
        return np.stack([wave, wave], 1) if one else wave.reshape(-1, 2)
    with ThreadPoolExecutor(8) as pool:
        read_in = dict(zip(files, pool.map(read, files.values())))
    click, gap, pad = .1, np.zeros((RATE * 6 // 100, 2), np.float32), RATE * 9 // 100
    start = np.zeros((RATE * 16 // 100, 2), np.float32)                         # every decoder adds its own few milliseconds: the click tells how many
    start[round(click * RATE):round(click * RATE) + 24] = .9
    pieces, at, here = [start], {}, len(start)
    for name, wave in read_in.items():
        peak = max(float(np.abs(wave).max()), .05)                             # every sound as loud as the file allows; its own loudness goes into the list
        wave = wave * (.92 / peak)
        lead = 0
        if name in turning:                                                     # a loop carries its neighbours on both sides, so that nothing ticks at the seam
            wave, lead = np.concatenate([wave[-pad:], wave, wave[:pad]]), pad
        at[name] = [round((here + lead) / RATE, 5), round((len(wave) - 2 * lead) / RATE, 5), round(peak / .92 * plan.get("loud", {}).get(name, 1), 4)]
        pieces += [wave, gap]
        here += len(wave) + len(gap)
    everything = np.concatenate(pieces).astype("<f4")
    done = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-", "-c:a", "libmp3lame", "-b:a", "144k", "-id3v2_version", "0",
                           "-write_xing", "0", str(folder / "sound.mp3")], input=everything.tobytes(), capture_output=True, check=False)
    if done.returncode:
        raise ValueError("ffmpeg could not write the sounds: " + done.stderr.decode(errors="replace").strip()[-200:])
    record = {"click": click, "at": at, "plan": {key: plan[key] for key in ("loops", "duck", "instead", "vary") if key in plan}}
    record["plan"]["loops"] = [name[6:] if name.startswith("music.") else name for name in plan["loops"]]
    (folder / "sounds.json").write_text(json.dumps(record, separators=(",", ":")), encoding="utf-8")
    return {"sounds": len(at), "seconds": round(here / RATE, 1), "bytes": (folder / "sound.mp3").stat().st_size}


# ------------------------------------------------------------------ a browser without a window
SILENT = 90                     # seconds; a running page says something every three


class NoBrowser(RuntimeError):
    """There is no usable browser on this computer."""


def browser_places() -> list[Path]:
    places = [shutil.which(name) for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge")]
    if os.name == "nt":
        for root in filter(None, (os.environ.get(name) for name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"))):
            places += [Path(root) / "Google/Chrome/Application/chrome.exe", Path(root) / "Microsoft/Edge/Application/msedge.exe"]
    elif sys.platform == "darwin":
        places += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    return [Path(place) for place in places if place and Path(place).is_file()]


def find_browser(asked: Path | None) -> Path:
    named = asked or (Path(os.environ["FORGE_BROWSER"]) if os.environ.get("FORGE_BROWSER") else None)
    places = [named] if named else browser_places()
    if not places or not places[0].is_file():
        raise NoBrowser(f"no browser at {named}" if named else "no Chrome, Chromium or Edge found (needed only to look at the page, "
                        "to play it by itself and to film it); name one with --browser or FORGE_BROWSER, or open the page by hand")
    return places[0]


class Running:
    """A page in a browser without a window. The page is served from this computer to this computer only; a script beside it
    (assets/hd2d-page/pilot.js, never part of the page itself) does the job and tells what happened."""

    def __init__(self, page: bytes, job: dict[str, Any], browser: Path, *, size=(1920, 1080), headers: dict[str, str] | None = None):
        self.page, self.job, self.browser, self.size, self.headers = page, job, browser, size, headers or {}
        self.heard: queue.Queue = queue.Queue()
        self.sign = time.monotonic()                                         # when the page last let hear of itself
        self.asked = False                                                   # the browser came for the page
        self.on_frame: Any = None

    def __enter__(self) -> "Running":
        running = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            disable_nagle_algorithm = True                                   # else a short answer waits 40 ms for the one before it

            def answer(self, body: bytes, kind: str, code: int = 200) -> None:
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                for name, value in running.headers.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:
                running.sign, running.asked = time.monotonic(), True
                if self.path == "/":
                    self.answer(running.page, "text/html; charset=utf-8")
                elif self.path == "/job.json":
                    self.answer(json.dumps(running.job).encode(), "application/json")
                else:
                    self.answer(b"", "text/plain", 404)

            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                running.sign = time.monotonic()
                try:
                    if self.path.startswith("/frame/") and running.on_frame:
                        running.on_frame(self.path[7:], body)
                    elif self.path == "/say":
                        running.heard.put(json.loads(body))
                except Exception as problem:  # noqa: BLE001  (told to the one who waits)
                    running.heard.put({"kind": "error", "text": f"{type(problem).__name__}: {problem}"})
                self.answer(b"ok", "text/plain")

            def log_message(self, *_: Any) -> None:
                pass

        class Server(http.server.ThreadingHTTPServer):
            daemon_threads = True

            def handle_error(self, *_: Any) -> None:                         # a browser closes connections as it likes
                pass
        self.server = Server(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.profile = tempfile.mkdtemp(prefix="hd2d-browser-")
        graphics = ["--use-angle=d3d11"] if os.name == "nt" else []
        low = {"creationflags": subprocess.BELOW_NORMAL_PRIORITY_CLASS} if os.name == "nt" else {"start_new_session": True}
        self.process = subprocess.Popen(
            [str(self.browser), "--headless=new", f"--user-data-dir={self.profile}", f"--window-size={self.size[0]},{self.size[1]}", "--no-first-run",
             "--no-default-browser-check", "--disable-extensions", "--ignore-gpu-blocklist", "--enable-gpu", *graphics, "--mute-audio",
             "--autoplay-policy=no-user-gesture-required", "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
             "--hide-scrollbars", f"http://127.0.0.1:{self.server.server_address[1]}/"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **low)
        return self

    def messages(self, timeout: float):
        """What the page says, until it says that it is done."""
        end = time.monotonic() + timeout
        while True:
            try:
                message = self.heard.get(timeout=max(.1, min(5, end - time.monotonic())))
            except queue.Empty:
                if self.process.poll() is not None and self.heard.empty():
                    raise ValueError(f"{self.browser.name} stopped by itself (exit {self.process.returncode})" + ("" if self.asked else
                                     " before it opened the page; an agent's sandbox may forbid it: run this command outside the sandbox, or open the page by hand"))
                if time.monotonic() > end:
                    raise ValueError(f"the page was not done in {timeout:.0f} s (--timeout)")
                if time.monotonic() - self.sign > SILENT:
                    raise ValueError(f"the page has not answered for {SILENT} s: its tab crashed, or it hangs")
                continue
            if message.get("kind") == "failed":
                raise ValueError("the page stopped: " + str(message.get("text")))
            yield message
            if message.get("kind") == "done":
                return

    def __exit__(self, *_: Any) -> None:
        if self.process.poll() is None:                                     # this browser and its own children, nothing else
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(self.process.pid), "/T", "/F"], capture_output=True, check=False)
            else:
                os.killpg(self.process.pid, signal.SIGTERM)
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()
        self.server.shutdown()
        self.server.server_close()
        for _try in range(20):
            shutil.rmtree(self.profile, ignore_errors=True)
            if not Path(self.profile).exists():
                break
            time.sleep(.25)


# ------------------------------------------------------------------ one page
PAGE_SCRIPTS = ("load.js", "picture.js", "rules.js", "boards.js", "sound.js", "FIGHT", "main.js")          # FIGHT: the fight's own file
PAGE_DATA = {"stage.json": "layers", "ground_light": "layers", "ground_colour": "layers", "ground_slope": "layers", "ground_share": "", "depth.z": "layers",
             "light.bin": "layers", "things_light": "", "things_colour": "", "things_slope": "", "things_share": "", "things_cover": "",
             "near_light": "", "near_cover": "", "mirror": "", "air": "", "art.json": "figures", "figures.webp": "figures",
             "figures_maps.webp": "figures", "effects.webp": "", "boards.json": "hd2d_boards.py words", "words.webp": "hd2d_boards.py words",
             "sounds.json": "", "sound.mp3": ""}                              # what a page is made of, and which command makes it ("": may be missing)


def page_files(folders: Sequence[Path]) -> dict[str, bytes]:
    """The page's data out of the folders of layers, figures, sounds and words."""
    files: dict[str, bytes] = {}
    for folder in folders:
        if not folder.is_dir():
            raise ValueError(f"no folder {folder}")
        for file in sorted(folder.iterdir()):
            known = file.name if file.name in PAGE_DATA else file.stem if file.stem in PAGE_DATA and file.suffix in (".avif", ".webp") else None
            if not known:
                continue
            if any(name == known or Path(name).stem == known for name in files):
                raise ValueError(f"{known} is in two of the --data folders")
            body = file.read_bytes()
            if file.name == "stage.json":                                    # where it was made is nobody's business
                body = json.dumps({"stage": json.loads(body)["stage"]}, separators=(",", ":")).encode()
            files[file.name] = body
    have = set(files) | {Path(name).stem for name in files}
    lost = [(name, maker) for name, maker in PAGE_DATA.items() if maker and name not in have]
    if lost:
        raise ValueError("the --data folders lack " + ", ".join(f"{name} ({maker})" for name, maker in lost))
    if ("sounds.json" in files) != ("sound.mp3" in files):
        raise ValueError("sound.mp3 and sounds.json belong together (sounds)")
    return files


def filled(frame: str, files: dict[str, bytes], scripts: Sequence[str]) -> str:
    """Everything in one HTML file: the data as text, then the scripts (also for the pages of side_view.py)."""
    parts, whole, sofar = [], sum(map(len, files.values())) or 1, 0
    for name, body in files.items():
        parts.append(f'<script type="text/plain" id="d-{name}">{base64.b64encode(body).decode()}</script>')
        sofar += len(body)
        if 'id="progress"' in frame:                                                   # how much of the page has come in; unpacking is the rest
            parts.append(f"<script>progress.style.width='{round(80 * sofar / whole)}%'</script>")
    data = "\n".join(parts)
    for script in scripts:
        if "</script" in script.lower() or "<!--" in script:
            raise ValueError("a script of the page contains </script or <!--")
    return frame.replace("{{data}}", data).replace("{{scripts}}", "\n".join(f"<script>\n{script}\n</script>" for script in scripts))


def page_of(files: dict[str, bytes], fight: str, title: str) -> str:
    frame = (ASSETS / "index.html").read_text(encoding="utf-8").replace("{{title}}", html.escape(title))
    return filled(frame, files, [fight if name == "FIGHT" else (ASSETS / name).read_text(encoding="utf-8") for name in PAGE_SCRIPTS])


def page_data(page: str, name: str) -> Any:
    """One JSON file out of a finished page."""
    found = re.search(rf'<script type="text/plain" id="d-{re.escape(name)}">([^<]*)</script>', page)
    return json.loads(base64.b64decode(found.group(1))) if found else None


def driven(page: str, pilots: Sequence[Path]) -> bytes:
    """The page with the scripts that drive it, while it runs without a window; they are never part of the page itself."""
    head, body = page.replace("<html ", '<html data-driven="1" ', 1), "</body>"
    if 'data-driven="1"' not in head or body not in head:
        raise ValueError("this is not a page of these tools")
    at = head.rindex(body)
    return (head[:at] + "".join(f"<script>\n{pilot.read_text(encoding='utf-8')}\n</script>\n" for pilot in pilots) + head[at:]).encode("utf-8")


def with_pilot(page: str) -> bytes:
    if 'id="d-stage.json"' not in page:
        raise ValueError("this is not a page of hd2d_page.py build")
    return driven(page, [ASSETS / "record.js", ASSETS / "pilot.js"])


# ------------------------------------------------------------------ from the stage script
def _sources(script: Path, pictures: Path) -> None:
    for path, what in ((script, "stage script"), (pictures / "pictures.json", "picture folder (hd2d_pictures.py)")):
        if not path.is_file():
            raise ValueError(f"no {what} at {path}")


def layers(script: Path, pictures: Path, output_dir: Path, *, size=(2560, 1440), samples=256, workers=3, blender: Path | None = None,
           timeout=7200.0, keep_raw: Path | None = None) -> dict[str, Any]:
    """Render the light of a stage into layers."""
    forge_core.require_modules(["scipy"])
    _sources(script, pictures)
    if abs(size[0] / size[1] - 16 / 9) > .01 or size[0] % 8 or size[1] % 8:
        raise ValueError(f"--size must be 16:9 in steps of eight, not {size[0]}x{size[1]}")
    if keep_raw and keep_raw.exists() and any(keep_raw.iterdir()):
        raise ValueError(f"--keep-raw needs a new folder, there is something in {keep_raw}")
    look = hd2d_stage.script_look(script) or {}
    program, version = hd2d_stage.find_blender(blender)
    began = time.monotonic()
    job = {"module": "hd2d_bake", "script": str(script.resolve()), "pictures": str(pictures.resolve()), "width": size[0],
           "height": size[1], "samples": samples}
    with forge_core.staged_output(output_dir, prefix=".hd2d-layers-") as folder, tempfile.TemporaryDirectory(prefix="hd2d-", ignore_cleanup_errors=True) as work:
        raw = keep_raw or Path(work) / "raw"
        raw.mkdir(parents=True, exist_ok=True)
        seen = hd2d_stage.run_blender(program, {**job, "out": str(raw), "look": True}, Path(work), 600)
        stage = next(part["stage"] for part in seen if "stage" in part)
        shares: list[tuple[list[float], list[str]]] = [([0.0], []) for _ in range(max(1, workers))]
        tasks = stage.pop("tasks")
        for name, cost in sorted(tasks, key=lambda task: -task[1]):
            least = min(shares, key=lambda share: share[0][0])
            least[0][0] += cost
            least[1].append(name)
        jobs = [{**job, "out": str(raw), "tasks": sorted(names, key=lambda name: name.startswith("air"))} for _, names in shares if names]
        baked = 0
        for part in hd2d_stage.many_blenders(program, jobs, Path(work), timeout):
            if "baked" in part:
                baked += 1
                print(f"{baked} pictures, {time.monotonic() - began:.0f} s: {part['baked']}", file=sys.stderr, flush=True)
        if keep_raw:
            forge_core.write_json(raw / "stage.json", stage)
        page = pack(raw, stage, look, folder)
        weight = sum(file.stat().st_size for file in folder.iterdir())
        forge_core.write_json(folder / "stage.json", {
            "schema": SCHEMA, "tool": TOOL, "blender": version, "script": forge_core.file_ref(script, output_dir.parent),
            "size": list(size), "samples": samples, "stage": page, "bytes": weight, "qa": {"notProven": LAYERS_NOT_PROVEN}})
    return {"status": "ok", "outputDir": output_dir.as_posix(), "renders": baked, "things": len(page["things"]), "lamps": page["parts"],
            "bytes": weight, "figureLightMiss": page["light"]["miss"], "seconds": round(time.monotonic() - began)}


def figures(script: Path, pictures: Path, output_dir: Path, *, blender: Path | None = None) -> dict[str, Any]:
    """Every set the stage script shows, and those of GAME["cast"], on sheets. Blender only reads the script here."""
    _sources(script, pictures)
    program, _ = hd2d_stage.find_blender(blender)
    began = time.monotonic()
    with forge_core.staged_output(output_dir, prefix=".hd2d-figures-") as folder, tempfile.TemporaryDirectory(prefix="hd2d-", ignore_cleanup_errors=True) as work:
        job = {"module": "hd2d_bake", "script": str(script.resolve()), "pictures": str(pictures.resolve()), "width": 640, "height": 360,
               "samples": 1, "out": work, "look": True}
        seen = hd2d_stage.run_blender(program, job, Path(work), 600)
        art = pack_cast(pictures, next(part["stage"] for part in seen if "stage" in part)["cast"], folder)
        forge_core.write_json(folder / "art.json", art)
    return {"status": "ok", "outputDir": output_dir.as_posix(), "sets": {own["name"]: own["cells"] for own in art["sets"]}, "pictures": len(art["at"]),
            "bytes": sum(file.stat().st_size for file in output_dir.iterdir()), "seconds": round(time.monotonic() - began)}


# ------------------------------------------------------------------ the page plays by itself
PLAYERS: dict[str, dict[str, Any]] = {
    "good": {"skill": 1.5},                                                  # presses at the right moment, blocks and dodges in turn
    "late": {"skill": 5, "miss": 3, "think": 40, "answers": ["away", "hold"]},     # presses early, and every third time not at all
    "asleep": {"miss": 1, "skip": True},                                     # chooses, and presses nothing in the blows
    "show": {"skill": 1.5, "think": 36, "title": 84, "answers": ["hold", "away"]},     # for a film: the title and each choice can be read
}
PLAY_NOT_PROVEN = [
    "That it is fun, fair and readable: play it yourself with keys and with a finger.",
    "How fast it is on another computer: the page takes a smaller picture when it is too slow (speed is of this one).",
    "What it sounds like: somebody has to listen.",
]


def player_of(text: str) -> tuple[str, dict[str, Any]]:
    """A name out of PLAYERS, a JSON file, or JSON: {"skill": 1.5, "plan": [["horn", "fire"]], "answers": ["hold"], "miss": 4 ...}"""
    if text in PLAYERS:
        return text, PLAYERS[text]
    try:
        how = json.loads(text if text.lstrip().startswith("{") else Path(text).read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        raise ValueError(f"--player is one of {', '.join(PLAYERS)}, a JSON file or JSON, not {text!r}") from None
    unknown = set(how) - {"skill", "plan", "miss", "think", "answers", "skip", "title", "again"} if isinstance(how, dict) else {"that"}
    if unknown:
        raise ValueError(f"a player has no {', '.join(sorted(unknown))}; it has skill, plan, miss, think, answers, skip, title, again")
    return "own" if text.lstrip().startswith("{") else Path(text).stem, how


def upright(body: bytes, size: tuple[int, int]) -> Image.Image:
    return Image.fromarray(np.frombuffer(body, np.uint8).reshape(size[1], size[0], 4)[::-1, :, :3].copy())


def played(page: bytes, job: dict[str, Any], browser: Path, timeout: float, on_frame: Any = None) -> dict[str, Any]:
    """One run of the page -> what it said at the end, with the errors it met."""
    errors, end = [], {}
    with Running(page, {"what": "play", **job}, browser) as run:
        run.on_frame = on_frame
        for message in run.messages(timeout):
            if message["kind"] == "error":
                errors.append(message["text"])
            elif message["kind"] == "played":
                end = message
            elif message["kind"] == "done":
                end["graphics"] = message.get("graphics") or ""  # null when the page lost its WebGL context
    return {**end, "errors": errors}


def judged(name: str, run: dict[str, Any]) -> tuple[list[str], list[str]]:
    """What must be mended, and what should be looked at."""
    states = [state for _, state in run["states"]]
    problems = [f"{name}: {text}" for text in run["missing"]]
    problems += [f"{name}: no drawing {text}" for text in run["pictures"]]
    known = {*run["missing"], *(f"no drawing {text}" for text in run["pictures"])}
    problems += [f"{name}: {text}" for text in dict.fromkeys(run["errors"]) if text not in known]
    if "win" not in states and "lose" not in states:
        problems.append(f"{name}: after {run['time'] / 30:.0f} s the fight is neither won nor lost, it stands in {states[-1]!r}")
    warnings = [f"{name}: no sound {text}" for text in run["quiet"]] if run["sounded"] else []
    warnings += [f"{name}: camera {camera!r} sees past the plates at T {at:g} ({share:.1%} of the picture): step back or lower it, "
                 "never higher than the camera at rest" for camera, (share, at) in run["past"].items()]
    return problems, warnings


def contact_sheet(pictures: list[tuple[str, Image.Image]], target: Path, wide: int = 384) -> None:
    across = min(5, max(1, len(pictures)))
    high = round(wide * pictures[0][1].height / pictures[0][1].width)
    sheet = Image.new("RGB", (across * wide, math.ceil(len(pictures) / across) * high))
    pen = ImageDraw.Draw(sheet)
    for k, (label, picture) in enumerate(pictures):
        x, y = k % across * wide, k // across * high
        sheet.paste(picture.resize((wide, high), Image.Resampling.LANCZOS), (x, y))
        pen.text((x + 5, y + 4), label, fill=(255, 255, 120), stroke_width=2, stroke_fill=(0, 0, 0))
    sheet.save(target)


def play(page_file: Path, output_dir: Path, *, players: Sequence[str] = ("good", "late", "asleep"), language: str | None = None, size=(640, 360),
         every=30.0, moments: Sequence[float] = (), browser: Path | None = None, timeout=300.0) -> dict[str, Any]:
    """Let the page play by itself, one browser a player, side by side; a contact sheet of each and one report."""
    page = page_file.read_text(encoding="utf-8")
    ready = with_pilot(page)
    languages = list((page_data(page, "boards.json") or {}).get("languages", {})) or [""]
    if language and language not in languages:
        raise ValueError(f"the page speaks {', '.join(languages)}, not {language}")
    program = find_browser(browser)
    chosen = [player_of(text) for text in players]
    if len({name for name, _ in chosen}) < len(chosen):
        raise ValueError("every player needs a name of its own")

    def one(index: int) -> tuple[dict[str, Any], list[tuple[str, Image.Image]]]:
        seen: list[tuple[str, Image.Image]] = []
        job = {"player": chosen[index][1], "size": list(size), "edges": True, "sound": index == 0, "speed": index == 0, "language": language or languages[index % len(languages)],
               **({"at": list(moments), "to": max(moments) + 1} if moments else {"every": every})}
        run = played(ready, job, program, timeout, lambda name, body: None if name == "sound" else seen.append((name, upright(body, size))))
        return {**run, "language": job["language"]}, [(name.split("_")[1], picture) for name, picture in sorted(seen, key=lambda item: item[0])]
    with forge_core.staged_output(output_dir, prefix=".hd2d-play-") as folder:
        with ThreadPoolExecutor(min(3, len(chosen))) as pool:
            runs = list(pool.map(one, range(len(chosen))))
        problems, warnings, record = [], [], {}
        for (name, how), (run, pictures) in zip(chosen, runs):
            if moments:
                for label, picture in pictures:
                    picture.save(folder / f"{name}-{float(label):06.1f}.png")
            elif pictures:
                contact_sheet(pictures, folder / f"{name}.png")
            mended = judged(name, run) if not moments else ([], [])
            problems += mended[0]
            warnings += mended[1]
            states = [state for _, state in run["states"]]
            record[name] = {"player": how, "language": run["language"], "result": next((state for state in reversed(states) if state in ("win", "lose")), states[-1]),
                            "seconds": round(run["time"] / 30, 1), "states": run["states"], "stats": run["stats"], "heroLeft": run["hp"], "sounds": run["sounds"],
                            "missing": run["missing"], "missingDrawings": run["pictures"], "missingSounds": run["quiet"], "pastThePlates": run["past"], "errors": run["errors"]}
        speed = {"graphics": runs[0][0].get("graphics", ""), "millisecondsAPicture": runs[0][0].get("speed")}
        if speed["millisecondsAPicture"] and speed["millisecondsAPicture"]["2"][0] > 14 and "SwiftShader" not in speed["graphics"]:
            warnings.append(f"a picture of 1920x1080 takes {speed['millisecondsAPicture']['2'][0]} ms on {speed['graphics']}")
        status = "fail" if problems else "warn" if warnings else "pass"
        forge_core.write_json(folder / "play.json", {
            "schema": SCHEMA, "tool": TOOL, "page": forge_core.file_ref(page_file, output_dir.parent), "players": record, "speed": speed,
            "qa": {"status": status, "problems": problems, "warnings": warnings, "notProven": PLAY_NOT_PROVEN}})
    return {"status": status, "outputDir": output_dir.as_posix(), "results": {name: [own["result"], own["seconds"], own["stats"]] for name, own in record.items()},
            "problems": problems, "warnings": warnings, "speed": speed["millisecondsAPicture"]}


class _Reel:
    """Frames that arrive in any order -> one piece of the film, encoded in the right order."""

    def __init__(self, target: Path, size: tuple[int, int], fps: int, crf: int):
        self.early: dict[int, bytes] = {}
        self.next, self.lock = 0, threading.Lock()
        self.bytes = size[0] * size[1] * 3 // 2
        self.encoder = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "nv12", "-s", f"{size[0]}x{size[1]}", "-framerate", str(fps), "-colorspace", "bt709",
             "-color_range", "tv", "-i", "-", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-g", str(fps * 2),
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", str(target)], stdin=subprocess.PIPE, stderr=subprocess.PIPE,
            **({"creationflags": subprocess.BELOW_NORMAL_PRIORITY_CLASS} if os.name == "nt" else {}))

    def __call__(self, name: str, body: bytes) -> None:
        if len(body) != self.bytes:
            raise ValueError(f"a picture of {len(body)} bytes, not {self.bytes}")
        with self.lock:
            self.early[int(name.split("_")[0])] = body
            while self.next in self.early:
                self.encoder.stdin.write(self.early.pop(self.next))
                self.next += 1

    def close(self) -> int:
        """-> how many pictures the piece has"""
        with self.lock:
            self.encoder.stdin.close()
        told = self.encoder.stderr.read().decode(errors="replace").strip()
        if self.encoder.wait() or self.early:
            raise ValueError("ffmpeg could not write the film: " + (told[-300:] or "pictures are missing"))
        return self.next


PIECE = 720                     # pictures that one browser films before a fresh one goes on: a tab that lives long grows, and may crash


def _seen_in(film_file: Path, seconds: float, start: float) -> list[tuple[str, Image.Image]]:
    """At most 40 small pictures of a finished film, each with its T."""
    every = max(1, math.ceil(seconds / 40))
    done = subprocess.run(["ffmpeg", "-v", "error", "-i", str(film_file), "-vf", f"fps=1/{every}:start_time=0:round=up,scale=384:216:flags=area", "-pix_fmt", "rgb24",
                           "-f", "rawvideo", "-"], capture_output=True, check=False, timeout=600)
    if done.returncode or not done.stdout:
        raise ValueError("ffmpeg cannot read the finished film: " + done.stderr.decode(errors="replace").strip()[-300:])
    shots = np.frombuffer(done.stdout, np.uint8).reshape(-1, 216, 384, 3)
    return [(f"{start + 30 * every * k:g}", Image.fromarray(shot)) for k, shot in enumerate(shots)]


def film(page_file: Path, output_dir: Path, *, player="show", language: str | None = None, size=(1920, 1080), span: tuple[float, float] | None = None,
         after=4.0, crf=16, browsers=3, browser: Path | None = None, timeout=1800.0) -> dict[str, Any]:
    """The page playing, 60 pictures a second. The fight is the same every time, so several browsers film a piece each."""
    page = page_file.read_text(encoding="utf-8")
    ready = with_pilot(page)
    program = find_browser(browser)
    if size[0] % 4 or size[1] % 2 or abs(size[0] / size[1] - 16 / 9) > .01:
        raise ValueError("--size must be 16:9 in steps of four, for example 1920x1080")
    name, how = player_of(player)
    base = {"player": how, "language": language, "after": round(after * 30)}
    began = time.monotonic()
    with forge_core.staged_output(output_dir, prefix=".hd2d-film-") as folder, tempfile.TemporaryDirectory(prefix="hd2d-", ignore_cleanup_errors=True) as work:
        sound = Path(work) / "sound.pcm"
        first = played(ready, {**base, "size": [480, 270], "sound": True, "log": True}, program, timeout, lambda _, body: sound.write_bytes(body))   # once without pictures: how long it is, what is heard
        problems, _ = judged(name, {**first, "past": {}})
        start, end = (span[0] * 30, min(span[1] * 30, first["time"])) if span else (.5, first["time"])
        if end <= start:
            raise ValueError(f"--span begins after the end of the fight ({first['time'] / 30:.1f} s)")
        steps = round((end - start) * 2)
        count = math.ceil(steps / PIECE)
        cuts = [start + round(steps * k / count) / 2 for k in range(count + 1)]

        def piece(k: int) -> None:
            wanted, job = round((cuts[k + 1] - cuts[k]) * 2), {**base, "size": list(size), "film": 60, "from": cuts[k], "to": cuts[k + 1] - .5}
            for once_more in (True, False):
                reel = _Reel(Path(work) / f"piece{k}.mp4", size, 60, crf)
                try:
                    played(ready, job, program, timeout, reel)
                    if (got := reel.close()) != wanted:
                        raise ValueError(f"{got} pictures instead of {wanted}")
                    return
                except ValueError as trouble:
                    reel.encoder.kill()
                    if not once_more:
                        raise ValueError(f"piece {k + 1} of the film: {trouble}") from None
                    print(f"piece {k + 1} once more: {trouble}", file=sys.stderr, flush=True)
        with ThreadPoolExecutor(min(browsers, count)) as pool:
            jobs = [pool.submit(piece, k) for k in range(count)]
            try:
                for number, done in enumerate(as_completed(jobs), 1):
                    done.result()
                    print(f"{number} of {count} pieces, {time.monotonic() - began:.0f} s", file=sys.stderr, flush=True)
            except BaseException:
                pool.shutdown(wait=False, cancel_futures=True)
                raise
        (Path(work) / "pieces.txt").write_text("".join(f"file 'piece{k}.mp4'\n" for k in range(count)), encoding="utf-8")
        command = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(Path(work) / "pieces.txt")]
        if sound.is_file():
            command += ["-f", "s16le", "-ar", str(RATE), "-ac", "2", "-ss", f"{(start - .5) / 30:.4f}", "-t", f"{steps / 60:.4f}", "-i", str(sound), "-map", "0:v", "-map", "1:a",
                        "-af", hd2d_stage.QUIET_PEAKS + f",afade=t=out:st={max(0, steps / 60 - .5):.3f}:d=0.5", "-c:a", "aac", "-b:a", "224k"]
        forge_av.run([*command, "-c:v", "copy", "-movflags", "+faststart", str(folder / "film.mp4")], timeout=600)
        contact_sheet(_seen_in(folder / "film.mp4", steps / 60, start), folder / "sheet.png")
        forge_core.write_json(folder / "film.json", {
            "schema": SCHEMA, "tool": TOOL, "page": forge_core.file_ref(page_file, output_dir.parent), "player": how, "size": list(size), "fps": 60, "span": [round(start / 30, 2), round(end / 30, 2)],
            "frames": steps, "states": first["states"], "loudestSample": first.get("peak"), "qa": {"problems": problems, "notProven": PLAY_NOT_PROVEN}})
    return {"status": "fail" if problems else "ok", "outputDir": output_dir.as_posix(), "film": "film.mp4", "filmSeconds": round(steps / 60, 1), "problems": problems,
            "bytes": (output_dir / "film.mp4").stat().st_size, "seconds": round(time.monotonic() - began)}


# ------------------------------------------------------------------ the command line
def cmd_layers(args: argparse.Namespace) -> dict[str, Any]:
    return layers(args.script, args.pictures, args.output_dir, size=args.size, samples=args.samples, workers=max(1, args.blenders), blender=args.blender,
                  timeout=args.timeout, keep_raw=args.keep_raw)


def cmd_figures(args: argparse.Namespace) -> dict[str, Any]:
    return figures(args.script, args.pictures, args.output_dir, blender=args.blender)


def cmd_sounds(args: argparse.Namespace) -> dict[str, Any]:
    if not args.sounds.is_dir():
        raise ValueError(f"no folder {args.sounds}")
    with forge_core.staged_output(args.output_dir, prefix=".hd2d-sounds-") as folder:
        facts = pack_sounds(args.sounds, folder)
    return {"status": "ok", "outputDir": args.output_dir.as_posix(), **facts}


def cmd_places(args: argparse.Namespace) -> dict[str, Any]:
    if args.output.exists():
        raise FileExistsError(f"Refusing to replace {args.output}")
    return {"status": "ok", **places(args.pictures, [name for name in args.names.split(",") if name], args.output)}


def cmd_build(args: argparse.Namespace) -> dict[str, Any]:
    if args.output.exists() and not args.overwrite:
        raise FileExistsError(f"Refusing to replace {args.output} (--overwrite)")
    if not args.fight.is_file():
        raise ValueError(f"no fight script at {args.fight}")
    page = page_of(page_files(args.data), args.fight.read_text(encoding="utf-8-sig"), args.title)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    waiting = args.output.with_name(f".{args.output.name}.{os.getpid()}")
    waiting.write_text(page, encoding="utf-8", newline="\n")
    waiting.replace(args.output)
    return {"status": "ok", "output": args.output.as_posix(), "bytes": args.output.stat().st_size}


def cmd_play(args: argparse.Namespace) -> dict[str, Any]:
    return play(args.page, args.output_dir, players=args.player or ("good", "late", "asleep"), language=args.language, size=args.size, every=args.every,
                moments=args.at, browser=args.browser, timeout=args.timeout)


def cmd_film(args: argparse.Namespace) -> dict[str, Any]:
    return film(args.page, args.output_dir, player=args.player, language=args.language, size=args.size, span=args.span, after=args.after, crf=args.crf,
                browsers=max(1, args.browsers), browser=args.browser, timeout=args.timeout)


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, run, text in (("layers", cmd_layers, "the light of a stage as layers"), ("figures", cmd_figures, "the drawings of the fight on sheets")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--script", type=Path, required=True, help="the stage script, with GAME")
        sub.add_argument("--pictures", type=Path, required=True, help="the folder hd2d_pictures.py wrote")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
        sub.add_argument("--blender", type=Path, help="the Blender program (default: found by itself)")
        if name == "layers":
            sub.add_argument("--size", type=hd2d_stage._size, default=(2560, 1440), help="default 2560x1440; 1280x720 for a draft")
            sub.add_argument("--samples", type=int, default=256, help="light samples (default 256; 32 for a draft)")
            sub.add_argument("--blenders", type=int, default=3, help="programs side by side (default 3)")
            sub.add_argument("--timeout", type=float, default=7200, help="seconds")
            sub.add_argument("--keep-raw", type=Path, help="keep the renders in this new folder")
        sub.set_defaults(run=run)
    sub = commands.add_parser("sounds", help="a folder of sounds as one file")
    sub.add_argument("--sounds", type=Path, required=True, help="hit.wav, music.fight.wav, air.wind.wav ..., sounds.json")
    sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    sub.set_defaults(run=cmd_sounds)
    sub = commands.add_parser("places", help="drawings with a grid of cells counted from the feet")
    sub.add_argument("--pictures", type=Path, required=True, help="the folder hd2d_pictures.py wrote")
    sub.add_argument("--names", required=True, help="names of drawings, with commas")
    sub.add_argument("--output", type=Path, required=True, help="a new PNG file")
    sub.set_defaults(run=cmd_places)
    sub = commands.add_parser("build", help="one HTML file")
    sub.add_argument("--data", type=Path, action="append", required=True, help="a folder of layers, figures, sounds or hd2d_boards.py words; once for each")
    sub.add_argument("--fight", type=Path, required=True, help="the fight's own script (fight.js)")
    sub.add_argument("--title", default="HD-2D", help="the title of the browser's tab")
    sub.add_argument("--output", type=Path, required=True, help="the page, for example game.html")
    sub.add_argument("--overwrite", action="store_true", help="replace the page that is there")
    sub.set_defaults(run=cmd_build)
    for name, run, text in (("play", cmd_play, "let the page play by itself and check it"), ("film", cmd_film, "film the page")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--page", type=Path, required=True, help="the page build wrote")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
        sub.add_argument("--language", help="for example zh or en (default: the page's first; play takes turns)")
        sub.add_argument("--browser", type=Path, help="Chrome, Chromium or Edge (default: found by itself)")
        if name == "play":
            sub.add_argument("--player", action="append", help=f"{', '.join(PLAYERS)}, or JSON (a file or the text); once for each (default good, late and asleep)")
            sub.add_argument("--size", type=hd2d_stage._size, default=(640, 360), help="default 640x360")
            sub.add_argument("--every", type=float, default=30, help="a picture every so many steps of T (default 30: one a second)")
            sub.add_argument("--at", type=hd2d_stage._moments, default=(), help="only the pictures at these T, with commas, each as a file of its own")
            sub.add_argument("--timeout", type=float, default=300, help="seconds")
        else:
            sub.add_argument("--player", default="show", help=f"{', '.join(PLAYERS)}, or JSON (a file or the text); default show")
            sub.add_argument("--size", type=hd2d_stage._size, default=(1920, 1080), help="default 1920x1080")
            sub.add_argument("--span", type=hd2d_stage._span, help="only these seconds, for example 3.5-20")
            sub.add_argument("--after", type=float, default=4, help="seconds that the result is seen (default 4)")
            sub.add_argument("--crf", type=int, default=16, help="quality of the film (default 16; higher is smaller)")
            sub.add_argument("--browsers", type=int, default=3, help="side by side, a piece of the film each (default 3)")
            sub.add_argument("--timeout", type=float, default=1800, help="seconds")
        sub.set_defaults(run=run)
    args = parser.parse_args(argv)
    if getattr(args, "page", None) and not args.page.is_file():
        raise ValueError(f"no page at {args.page}")
    try:
        result = args.run(args)
    except (hd2d_stage.NoBlender, NoBrowser) as error:
        print("error: " + forge_core.ascii_text(str(error)), file=sys.stderr)
        return EXIT_NO_PROGRAM
    for text in result.get("problems", []):
        print("warning: " + forge_core.ascii_text(text), file=sys.stderr)
    for text in result.get("warnings", []):
        print("warning: " + forge_core.ascii_text(text), file=sys.stderr)
    print(json.dumps(result, ensure_ascii=True))
    return forge_core.EXIT_PUBLISHED_FAIL if result["status"] == "fail" else 0


def main(argv: Sequence[str] | None = None) -> int:
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())
