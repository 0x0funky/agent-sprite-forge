#!/usr/bin/env python3
"""A long lit street for a side-scrolling game out of painted fronts: every front is one painting, its depth and its lights are painted
by the same painter, so that balconies, eaves and lamps really stand out, throw shadows and pass each other when the camera goes by.

  ask     the words for the two maps of a finished painting: its depth and its lights (also for the back wall of an HD-2D stage)
  cut     the paintings of a level and their maps -> pieces of true cells with flat faces and sides
  bake    the light of the whole street, a value for every cell (Blender, a minute or two)
  pack    pieces, light, far view, figures and effects as the data of a page
  build   the data and the game's own script -> one HTML file that needs nothing else
  play    let the page play by itself with given keys: pictures, faults, speed
  film    film the page playing, 60 pictures a second, with its own sound

A level is one JSON file, its paths relative to itself. x goes right, y away from the camera, z up; one unit is 36 cells ("cells") and
the hero walks at y = 0. There is no ready look: without "light" and "look" it is a plain white day in which every painting shows its own
colours; time, weather and colours are yours. references/side-view.md explains every part; the form of a level with everything:

  {"title": "...", "end": 60,
   "pieces": {"front_a": {"painting": "gen/front_a/generated.png", "depth": "gen/front_a_depth/generated.png",
                          "light": "gen/front_a_light/generated.png", "wide": 640, "key": "green"},
              "things":  {"painting": "gen/things/generated.png", "depth": "gen/things_depth/generated.png", "wide": 640, "rows": 2,
                          "names": ["thing_a", "thing_b", "thing_c", "thing_d"]}},
   "tiles":  {"ground": {"painting": "gen/ground/generated.png", "wide": 256}},
   "floors": {"way": {"x": [-14, 68], "y": [-2.6, 4.3], "z": 0, "tile": "ground"}},
   "put":    [{"name": "a", "piece": "front_a", "x": 2, "y": 4.3, "z": 0}, {"name": "a again", "piece": "front_a", "x": 40, "y": 4.3, "z": 0, "turned": true}],
   "stands": [{"x": [28.7, 30.6], "z": 1.95, "through": true}],
   "water": -2.95,
   "light":  {"sky": ["#rrggbb", 0.6], "sun": {"colour": "#rrggbb", "power": 1.9, "from": [-0.55, -0.75, 0.95], "soft": 5}},
   "sky":    {"painting": "gen/sky/generated.png", "wide": 640},
   "far":    [{"painting": "gen/far_a/generated.png", "wide": 905, "cells": 13.5, "y": 38, "z": -9.5}],
   "hang":   {"painting": "gen/lines/generated.png", "wide": 640, "lines": [{"line": 0, "x": 12.4, "y": 2.6, "z": 9.3}]},
   "near":   {"painting": "gen/near/generated.png", "wide": 640, "things": [{"thing": 1, "x": 25.5, "share": 0.25, "from": "above"}]},
   "figures": {"hero": {"from": "hero/poses.json"}},
   "effects": {"dust": {"painting": "gen/dust/generated.png", "cell": 4}},
   "look":   {"fog": [0.2, 0.2, 0.2], "thin": 0.004},
   "air":    [{"colours": ["#rrggbb"], "count": 200, "fall": 1.2, "drift": 0.5}],
   "game":   {}}

Success prints one ASCII JSON line; errors print "error: ..." and exit 1; without Blender (bake) or a browser (play, film) exit 3.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import re
import subprocess
import sys
import tempfile
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_av  # noqa: E402  (this skill's vendored copies)
import forge_core  # noqa: E402
import hd2d_page  # noqa: E402
import hd2d_pictures as pictures  # noqa: E402
import hd2d_stage  # noqa: E402

SCHEMA = "generate2dmap.side_view.v1"
TOOL = {"name": "side_view", "version": forge_core.FORGE_PACKAGE_VERSION}
ASSETS = Path(__file__).resolve().parent.parent / "assets"
CELLS = 36
BEHIND = 5              # cells: so far behind the deepest level the wall goes on where a painting is open
FREE_THICK, LAMP_THICK = 5, 9       # cells: how thick a rope, a rail or a lamp is that hangs free before a wall
EDGE = 4                # cells of its own edge around every piece on a sheet, so that nothing of its neighbour shows
LAMP = 14               # cells: what shines and stands out at least so far is a lamp, not a window
SMALLEST_LAMP = 90      # cells
NORMALS = ("front", "right", "left", "top", "bottom")
CUT_NOT_PROVEN = [
    "That the painted depth is right: look at overview.png, where every piece is seen a little from the side.",
    "That a front joins its neighbour: look at the whole street from far away once (play --view 60).",
]
PLAY_NOT_PROVEN = [
    "That it is fun and fair: play it yourself with keys and with a finger.",
    "How fast it is on another computer: the page takes a smaller picture when it is too slow (speed is of this one).",
    "What it sounds like: somebody has to listen.",
]

DEPTHS = {                                                     # the greys of a depth map and what each means, whatever the painting shows
    25: "openings, and what is seen inside them: deeper than the main surface",
    60: "the plain main surface behind everything",
    97: "what lies flat on that surface: frames, bands, beams, ribs",
    136: "what stands out about as far as a hand is long",
    182: "what stands out about as far as an arm is long",
    225: "what sticks out farthest of all, and whatever hangs free before the rest",
}
DEPTH_WORDS = """The attached image is a finished painting, seen exactly from the front. Make its DEPTH MAP: exactly the same picture in the same size, every outline of every part in exactly the same place, but painted in flat greys instead of colours.

Bright means near to the viewer, dark means far away. Use only these six greys, in flat, clean steps without any texture, shading, gradient or outline:
{steps}
What slopes towards the viewer runs in five or six level steps from the grey of its far edge to the grey of its near edge.

Everything that is {key} in the painting stays the same flat pure {colour}. No other colours, no letters.
"""
LIGHT_WORDS = """The attached image is a finished painting, seen exactly from the front, in even light. Make its LIGHT MAP: exactly the same picture in the same size, every outline in exactly the same place, but everything that is not itself a source of light is pure black (0, 0, 0).

Only this shines by itself and keeps its colours: {shines}. Whatever stands before it (bars, frames, posts) stays black. No glow around it, no light on the surfaces, no other parts, no letters. Everything that is {key} in the painting is pure black as well.
"""
SHINES = "whatever in the painting is itself a source of light"


# ------------------------------------------------------------------ the level
KNOWN = {"title", "cells", "end", "pieces", "tiles", "floors", "put", "stands", "water", "light", "sky", "far", "hang", "near", "figures",
         "effects", "look", "air", "game"}
PARTS = {
    "pieces": ({"painting"}, {"depth", "light", "wide", "colors", "box", "names", "rows", "panes", "deep", "key"}),
    "tiles": ({"painting"}, {"wide", "colors"}),
    "floors": ({"x", "y", "z", "tile"}, {"wet"}),
    "figures": ({"from"}, {"round", "rim", "glow", "reach", "cells"}),
    "effects": ({"painting"}, {"cell", "colors", "rows", "columns", "at", "twice", "key"}),
}
LISTS = {
    "put": ({"name", "piece", "x", "y", "z"}, {"turned", "like"}),
    "stands": ({"x", "z"}, {"through"}),
    "far": ({"painting", "cells", "y", "z"}, {"wide", "colors", "x", "strength", "tint", "warm", "key"}),
    "air": ({"colours"}, {"count", "fall", "drift", "swing", "size", "round", "power", "fade", "y", "smoke", "high"}),
}
AIR = {
    "sky": ({"painting"}, {"wide", "colors"}, {}),
    "hang": ({"painting", "lines"}, {"wide", "colors", "key"}, {"lines": ({"line", "x", "y", "z"}, {"wind", "glow", "cells", "turned"})}),
    "near": ({"painting", "things"}, {"wide", "colors", "key", "strength", "tint"}, {"things": ({"thing", "x", "share"}, {"from", "turned", "both"})}),
}
# what is not said is a plain white day: a painting shows about the colours it was painted in, and nothing is tinted
LIGHT = {"sky": ["#ffffff", .6], "sun": {"colour": "#ffffff", "power": 1.9, "from": [-.55, -.75, .95], "soft": 5},
         "window": 5.2, "lamp": 15.0, "sign": .5, "lamps": 1.0, "flash": None}
SUN = {"colour", "power", "from", "soft"}
LOOK = {"exposure": 1.0, "fog": None, "thin": .004, "glow": .5, "keep_hue": .6, "saturation": 1.0, "shadows": [0, 0, 0],
        "lights": [0, 0, 0], "corners": 0.0, "grain": 0.0, "ambient": [.035, .035, .035], "own": 1.55, "flicker": 0.0,
        "sky": 1.0, "rain": 0.0, "wet": 0.0, "water": "#23282a", "front": 1.6, "rim": 1.0}
AIR_LIGHT = .35         # the colour of the air, when none is given: so much of what the sky sends down
SHOWN = -7.5            # the camera sees the ground from this y on


def _keys(what: str, entry: Any, needed: set[str], more: set[str]) -> dict[str, Any]:
    if not isinstance(entry, dict) or not needed <= set(entry) or set(entry) - needed - more:
        have = set(entry) if isinstance(entry, dict) else set()
        wrong = f"does not know {', '.join(sorted(have - needed - more))}" if have - needed - more else f"needs {', '.join(sorted(needed - have))}"
        raise ValueError(f"{what} {wrong}")
    return entry


def _rgb(what: str, colour: Any) -> np.ndarray:
    if not isinstance(colour, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        raise ValueError(f"{what}: a colour is written \"#rrggbb\", not {json.dumps(colour)}")
    return np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], float)


def read_level(path: Path) -> dict[str, Any]:
    """The level, checked, with all defaults filled in; "base" is the folder its paths start from."""
    level = forge_core.read_json(path, strict=True)
    _keys(path.name, level, {"pieces", "put", "end"}, KNOWN)
    for part, (needed, more) in PARTS.items():
        for name, entry in level.setdefault(part, {}).items():
            _keys(f"{part} {name!r}", entry, needed, more)
    for part, (needed, more) in LISTS.items():
        for number, entry in enumerate(level.setdefault(part, []), 1):
            _keys(f"{part} number {number}", entry, needed, more)
    level["light"] = {**LIGHT, **_keys("light", level.get("light", {}), set(), set(LIGHT))}
    for key in ("sun", "flash"):
        if level["light"][key]:
            _keys(f"light {key}", level["light"][key], set(), SUN | ({"sky"} if key == "flash" else set()))
    look = level["look"] = {**LOOK, **_keys("look", level.get("look", {}), set(), set(LOOK))}
    if look["fog"] is None:
        look["fog"] = [round(float(v) * level["light"]["sky"][1] * AIR_LIGHT, 4) for v in pictures.linear(_rgb("light sky", level["light"]["sky"][0]))]
    look["water"] = [round(float(v), 4) for v in pictures.linear(_rgb("look water", look["water"]))]
    level["cells"] = int(level.get("cells", CELLS))
    names = [entry["name"] for entry in level["put"]]
    if len(set(names)) < len(names):
        raise ValueError(f"put: {next(n for n in names if names.count(n) > 1)!r} is there twice")
    known = piece_names(level)
    for entry in level["put"]:
        if entry["piece"] not in known:
            raise ValueError(f"put {entry['name']!r}: no piece {entry['piece']!r}; there are {', '.join(known)}")
        if entry.get("like") and (entry["like"] not in names or next(e for e in level["put"] if e["name"] == entry["like"])["piece"] != entry["piece"]):
            raise ValueError(f"put {entry['name']!r}: \"like\" names another place of the same piece, whose light it takes")
    for name, floor in level["floors"].items():
        if floor["tile"] not in level["tiles"]:
            raise ValueError(f"floors {name!r}: no tile {floor['tile']!r}")
    for key, (needed, more, inside) in AIR.items():
        if level.get(key):
            _keys(key, level[key], needed, more)
            for part, (needed, more) in inside.items():
                for number, entry in enumerate(level[key][part], 1):
                    _keys(f"{key} {part[:-1]} {number}", entry, needed, more)
    level["base"] = path.resolve().parent
    pictures_of = [("sky", level.get("sky")), ("hang", level.get("hang")), ("near", level.get("near"))]
    pictures_of += [(f"{part} {name!r}", entry) for part in PARTS for name, entry in level[part].items()] + [(f"far number {n}", entry) for n, entry in enumerate(level["far"], 1)]
    for what, entry in pictures_of:                                                      # say at once what is missing, not after the first long step
        for key in ("painting", "depth", "light", "from"):
            for name in [entry[key]] if entry and isinstance(entry.get(key), str) else (entry or {}).get(key) or []:
                if not (level["base"] / name).is_file():
                    raise ValueError(f"{what}: no file {name}")
    return level


def bare_front(level: dict[str, Any]) -> list[str]:
    """Where the camera would look over the front edge of the street into nothing."""
    if level.get("water") is not None or any(entry["z"] < 0 and entry["y"] < 0 for entry in level["put"]):
        return []
    if any(floor["y"][0] <= SHOWN for floor in level["floors"].values()):
        return []
    return [f"nothing covers the lower edge of the picture: let a floor begin at y = {SHOWN}, put a front strip there (a piece at y < 0 with its top just under the floor, "
            "which must reach farther to the front than the strip), or give the level \"water\""]


def bare_end(level: dict[str, Any]) -> list[str]:
    """Where the last picture would show the ground stop beside the hero: his way ends at "end", the picture reaches 8 units farther."""
    if not level["floors"]:
        return []
    last = max(floor["x"][1] for floor in level["floors"].values())
    if not level["end"] - 1 <= last < level["end"] + 7:
        return []
    return [f"the ground ends at x = {last:g}, where the hero's way ends too (\"end\"): the picture reaches 8 units farther; let floors, front strip and houses go on that far"]


def places_of(level: dict[str, Any]) -> dict[str, list[Any]]:
    """Where everything stands that has light of its own: light belongs to a place."""
    out = {entry["name"]: [entry["piece"], *(float(entry[axis]) for axis in "xyz"), bool(entry.get("turned"))] for entry in level["put"] if not entry.get("like")}
    out.update({f"floor {name}": [floor["tile"], *map(float, floor["x"]), *map(float, floor["y"]), float(floor["z"])] for name, floor in level["floors"].items()})
    return out


def piece_names(level: dict[str, Any]) -> list[str]:
    return [own for name, entry in level["pieces"].items() for own in entry.get("names") or [name]]


def _open(level: dict[str, Any], what: str, file: str) -> Image.Image:
    try:
        with Image.open(level["base"] / file) as opened:
            opened.load()
            return opened.convert("RGBA" if opened.mode == "RGBA" else "RGB")
    except OSError as error:
        raise ValueError(f"{what}: cannot read {file} ({error})") from None


# ------------------------------------------------------------------ a painting -> cells
def _solid(image: Image.Image, wide: int, high: int, colours: int, key: str) -> tuple[np.ndarray, np.ndarray]:
    """What is painted on the flat ground colour -> its cells (behind the open ones the nearest painted colour goes on) and which cells are open."""
    from scipy import ndimage
    pixels = np.asarray(image.convert("RGB"))
    pixels, pink = pictures.without_spill(pixels, pictures.is_ground(pixels, key), key)
    gone = np.asarray(Image.fromarray(np.uint8(pink * 255)).resize((wide, high), Image.Resampling.BOX)) > 127
    if gone.all():
        raise ValueError("nothing is painted there")
    wider = ndimage.binary_dilation(pink, iterations=2)
    near = ndimage.distance_transform_edt(wider, return_distances=False, return_indices=True)
    cells = np.asarray(pictures.to_cells(Image.fromarray(np.where(wider[..., None], pixels[near[0], near[1]], pixels)), wide, high))
    few = np.zeros((high, wide, 3), np.uint8)
    few[~gone] = pictures.few_colours(cells[~gone], colours)
    near = ndimage.distance_transform_edt(gone, return_distances=False, return_indices=True)
    return few[near[0], near[1]], gone


def even_panes(piece: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Windows with thin bars: every pane at one depth, its bars two cells nearer (a painted depth map is rough on bars of one or two cells)."""
    from scipy import ndimage
    lit = (piece["glow"] > .3) & (piece["deep"] < LAMP)
    whole = ndimage.binary_closing(np.pad(lit, 6), np.ones((5, 5)))[6:-6, 6:-6] & ~piece["open"]
    label, _ = ndimage.label(whole)
    deep = piece["deep"].copy()
    for number, box in enumerate(ndimage.find_objects(label), 1):
        own = label[box] == number
        if own.sum() > 60:
            base = int(np.median(deep[box][own & lit[box]]))
            deep[box] = np.where(own, np.where(lit[box], base, base + 2), deep[box])
    return {**piece, "deep": deep}


def not_on_it(gone: np.ndarray, pink: np.ndarray) -> str:
    """What is wrong when a map does not lie on its painting: judged by what is open in the one and in the other."""
    from scipy import ndimage
    if not gone.any():
        return ""
    beside = ndimage.binary_dilation(gone, iterations=3) & ndimage.binary_dilation(~gone, iterations=3)       # an outline may be a cell or two off
    if ((pink != gone) & ~beside).mean() > .02:
        return "shows other openings than its painting"
    apart = {(axis, step): int((np.roll(pink, step, axis) != gone).sum()) for axis in (0, 1) for step in (-6, -4, -3, -2, 0, 2, 3, 4, 6)}
    axis, step = min(apart, key=apart.get)
    if step and apart[axis, step] < .6 * apart[0, 0] and apart[0, 0] > .002 * gone.size:
        return f"lies about {abs(step)} cells too far {(('down', 'up'), ('right', 'left'))[axis][step > 0]}"
    return ""


def read_painting(level: dict[str, Any], name: str) -> tuple[dict[str, dict[str, np.ndarray]], list[str]]:
    """One painting of the level with its maps -> its piece, or one piece for each of its "names"; and what looks wrong."""
    from scipy import ndimage
    entry, what, warnings = level["pieces"][name], f"pieces {name!r}", []
    image = _open(level, what, entry["painting"])
    box = entry.get("box") or [0, 0, image.width, image.height]
    if not (0 <= box[0] < box[2] <= image.width and 0 <= box[1] < box[3] <= image.height):
        raise ValueError(f"{what}: box is [left, top, right, bottom] in px of a painting of {image.width}x{image.height}")
    wide = int(entry.get("wide", 640))
    high = max(1, round((box[3] - box[1]) * wide / (box[2] - box[0])))
    if (box[2] - box[0]) / wide < 1.5:
        raise ValueError(f"{what}: {wide} cells across are too many for {box[2] - box[0]} px of painting")
    try:
        ground = pictures.key_of(entry)
        colour, gone = _solid(image.crop(box), wide, high, int(entry.get("colors", 120)), ground)
        piece = {"colour": colour, "open": gone, "deep": np.zeros((high, wide), int), "glow": np.zeros((high, wide))}
        maps = {}
        for key in ("depth", "light"):
            if entry.get(key):
                maps[key] = pictures.same_size(_open(level, what, entry[key]), image.size, key)[box[1]:box[3], box[0]:box[2]]
        if "depth" in maps:
            deep, used = pictures.painted_depth(maps["depth"], wide, high, ground)
            piece["deep"] = np.round(deep * float(entry.get("deep", 1))).astype(int)
            if len(used) < 2:
                warnings.append(f"{name}: its depth map has only one grey: if this really is one flat face, leave \"depth\" away; otherwise ask for the map again")
            pink = np.asarray(Image.fromarray(np.uint8(pictures.is_ground(maps["depth"], ground) * 255)).resize((wide, high), Image.Resampling.BOX)) > 127
            if (text := not_on_it(gone, pink)):
                warnings.append(f"{name}: its depth map {text}; ask for it again")
        if "light" in maps:
            piece["glow"] = np.where(gone, 0, pictures.painted_light(maps["light"], wide, high, ground))
    except ValueError as error:
        raise ValueError(f"{what}: {error}") from None
    if entry.get("panes", "light" in maps):
        piece = even_panes(piece)
    names = entry.get("names")
    if not names:
        return {name: piece}, warnings
    label, _ = ndimage.label(ndimage.binary_dilation(~gone, iterations=2))
    found = [(i, slot) for i, slot in enumerate(ndimage.find_objects(label), 1) if ((label[slot] == i) & ~gone[slot]).sum() > 300]
    if len(found) != len(names):
        raise ValueError(f"{what}: {len(names)} names, but {len(found)} things stand alone in the painting")
    found = [found[i] for i in pictures.reading_order([slot[0].stop for _, slot in found], [slot[1].start for _, slot in found], int(entry.get("rows", 1)))]
    out = {}
    for own_name, (i, slot) in zip(names, found):
        own = (label[slot] == i) & ~gone[slot]
        rows, columns = np.nonzero(own.any(1))[0], np.nonzero(own.any(0))[0]
        there = (slice(rows[0], rows[-1] + 1), slice(columns[0], columns[-1] + 1))
        part = {key: value[slot][there] for key, value in piece.items()}
        part["open"] = ~own[there]
        part["glow"] = np.where(own[there], part["glow"], 0)
        out[own_name] = part
    return out, warnings


# ------------------------------------------------------------------ cells -> faces
def lamps_of(piece: dict[str, np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """The lamps of a piece: middle from its lower left corner, how far they stand out, radius (cells), colour (0..1); and their cells."""
    from scipy import ndimage
    high, wide = piece["open"].shape
    lit = piece["glow"] > .3
    label, _ = ndimage.label(ndimage.binary_closing(np.pad(lit & (piece["deep"] >= LAMP), 3), iterations=2)[3:-3, 3:-3] & ~piece["open"])
    lamps, cells = [], np.zeros((high, wide), bool)
    for number, box in enumerate(ndimage.find_objects(label), 1):
        own = label[box] == number
        if own.sum() < SMALLEST_LAMP:
            continue
        cells[box] |= own
        rows, columns = np.nonzero(own)
        shining = own & lit[box]
        colour = piece["colour"][box][shining].mean(0) / 255 if shining.any() else np.array([1, .7, .4])
        lamps.append([box[1].start + columns.mean() + .5, high - box[0].start - rows.mean() - .5, float(np.median(piece["deep"][box][own])),
                      math.sqrt(own.sum() / math.pi), *colour])
    return np.array(lamps, np.float32).reshape(-1, 7), cells


def free_cells(deep: np.ndarray, gone: np.ndarray, lamps: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """What hangs or stands free before the wall: ropes, bars, rails (thinner than nine cells) and lamps -> how thick each cell of it
    is (0 = part of the wall), and for each such cell the cell of the wall whose colour goes on behind it."""
    from scipy import ndimage
    high, wide = deep.shape
    own = np.arange(high * wide).reshape(high, wide)
    free, behind = np.zeros(deep.shape, int), own.copy()
    for level in np.unique(deep[~gone]):
        if level < 9:
            continue
        there = np.pad(~gone & (deep >= level), 5)
        thin = (there & ~ndimage.binary_opening(there, np.ones((9, 9))))[5:-5, 5:-5] & (deep == level)
        label, count = ndimage.label(thin, np.ones((3, 3)))
        if count:
            thin &= np.r_[0, ndimage.sum(thin, label, range(1, count + 1))][label] >= 14
        free[thin] = FREE_THICK
    label, _ = ndimage.label(~gone & (deep >= LAMP) & ndimage.binary_dilation(lamps, iterations=3))
    numbers = np.unique(label[lamps & ~gone])
    free[np.isin(label, numbers[numbers > 0])] = LAMP_THICK
    for _ in range(3):                                      # only what stands well out of a wall close behind it: a bar of a window lies on its pane
        far = np.zeros(deep.shape)
        for level in np.unique(deep[free > 0]):
            wall, here = (free == 0) & (gone | (deep <= level - 8)), (free > 0) & (deep == level)
            if not wall.any():
                far[here] = 999
                continue
            away, (rows, columns) = ndimage.distance_transform_edt(~wall, return_indices=True)
            far[here] = away[here]
            behind[here] = (rows * wide + columns)[here]
        label, count = ndimage.label(free > 0, np.ones((3, 3)))
        if not count:
            break
        middle = np.r_[0, ndimage.median(far, label, range(1, count + 1))][label]
        lost = (free > 0) & ((middle > 16) & (free < LAMP_THICK) | (far > 60))
        free[lost] = 0
        if not lost.any():
            break
    behind[free == 0] = own[free == 0]
    return free, behind


NONE = -999


def _runs(row: np.ndarray):
    cut = np.flatnonzero(np.diff(row)) + 1
    for a, b in zip(np.r_[0, cut], np.r_[cut, len(row)]):
        if row[a] != NONE:
            yield int(a), int(b), int(row[a])


def rectangles(value: np.ndarray, skip: np.ndarray) -> list[tuple[int, int, int, int, int]]:
    """Equal cells as few rectangles (left, right, top, bottom, value): the runs of a row, joined downward while they stay the same."""
    value, done, alive = np.where(skip, NONE, value), [], {}
    for row in range(value.shape[0] + 1):
        runs = set(_runs(value[row])) if row < value.shape[0] else set()
        for run in [run for run in alive if run not in runs]:
            done.append((run[0], run[1], alive.pop(run), row, run[2]))
        for run in runs:
            alive.setdefault(run, row)
    return done


def faces_of(deep: np.ndarray, gone: np.ndarray, free: np.ndarray, behind: np.ndarray, back: int = -BEHIND) -> np.ndarray:
    """A piece as flat faces, int16 rows of 24: four corners of (x, how near, z, u * 2, v * 2, side * 256 + shade), x and z in cells from
    the lower left corner. A front face for every step, sides between two steps; behind what is free the wall goes on."""
    high, wide = deep.shape
    loose, out = free > 0, []
    wall_gone = gone.ravel()[behind]
    wall = np.where(wall_gone, back, deep.ravel()[behind])

    def quad(points, places, side, shades):
        out.append([v for (x, near, z), (u, w), s in zip(points, places, shades) for v in (x, near, z, round(u * 2), round(w * 2), side * 256 + round(s * 255))])

    def fronts(boxes, one=None):
        for left, right, top, bottom, near in boxes:
            places = [one(left, top)] * 4 if one else [(left, bottom), (right, bottom), (right, top), (left, top)]
            quad([(left, near, high - bottom), (right, near, high - bottom), (right, near, high - top), (left, near, high - top)], places, 0, (1, 1, 1, 1))

    def seen(x, row):                                       # the middle of the wall's cell that goes on behind this one
        return behind[row, x] % wide + .5, behind[row, x] // wide + .5
    fronts(rectangles(wall, wall_gone | loose))
    fronts([(a, b, c, d, v % 64 + back) for a, b, c, d, v in rectangles(behind * 64 + (wall - back), wall_gone | ~loose)], seen)
    fronts(rectangles(deep, ~loose))

    def sides(near, there, around, thick=None, hidden=False):
        wider = np.pad(around, 1, constant_values=back)
        marks = np.where(loose, behind + 1, 0) * 10000 if hidden else 0
        for side, (down, right) in ((1, (0, 1)), (2, (0, -1)), (3, (-1, 0)), (4, (1, 0))):
            low = wider[1 + down:high + 1 + down, 1 + right:wide + 1 + right]
            low = low if thick is None else np.maximum(low, near - thick)
            code = np.where(there & (low < near), marks + near * 100 + low - back, NONE)
            if side < 3:
                for column in range(wide):
                    for top, bottom, value in _runs(code[:, column]):
                        front, end = value % 10000 // 100, value % 100 + back
                        x = column + 1 if side == 1 else column
                        places = [seen(column, top)] * 4 if hidden and loose[top, column] else [(column + .5, bottom)] * 2 + [(column + .5, top)] * 2
                        quad([(x, front, high - bottom), (x, end, high - bottom), (x, end, high - top), (x, front, high - top)], places, side, (1, .45, .45, 1))
            else:
                for row in range(high):
                    for left, end_, value in _runs(code[row]):
                        front, end = value % 10000 // 100, value % 100 + back
                        z = high - row if side == 3 else high - row - 1
                        places = [seen(left, row)] * 4 if hidden and loose[row, left] else [(left, row + .5), (end_, row + .5), (end_, row + .5), (left, row + .5)]
                        quad([(left, front, z), (end_, front, z), (end_, end, z), (left, end, z)], places, side, (1, 1, .45, .45))
    sides(wall, ~wall_gone, wall, hidden=True)
    sides(deep, loose, np.where(gone, back, deep), free)
    return np.array(out, np.int16).reshape(-1, 24)


def _cut(job: tuple[dict[str, Any], str, str]) -> tuple[dict[str, Any], list[str]]:
    level, name, folder = job
    records, warnings = {}, []
    found, warnings = read_painting(level, name)
    for own, piece in found.items():
        lamps, cells = lamps_of(piece)
        free, behind = free_cells(piece["deep"], piece["open"], cells)
        faces = faces_of(piece["deep"], piece["open"], free, behind)
        slope = pictures.normals_of_height(pictures.height_map(piece["colour"]), 3.2)
        np.savez_compressed(Path(folder) / f"{own}.npz", colour=piece["colour"], open=piece["open"], deep=piece["deep"].astype(np.int16), free=free.astype(np.int8), lamp=cells,
                            glow=np.uint8(np.round(piece["glow"] * 255)), slope=slope, faces=faces, lamps=lamps)
        high, wide = piece["open"].shape
        records[own] = {"size": [wide, high], "faces": len(faces), "levels": [int(v) for v in np.unique(piece["deep"][~piece["open"]])], "lamps": len(lamps),
                        "shines": round(float((piece["glow"] > .3).mean()), 4), "painting": name}
    return records, warnings


def seen_from_the_side(piece: dict[str, np.ndarray], across: float = .45, up: float = .22) -> np.ndarray:
    """A piece as from a little to the right and above, without a renderer: shows at once whether the painted depth is right."""
    colour, gone, deep = piece["colour"], piece["open"], piece["deep"]
    high, wide = gone.shape
    most = int(deep.max()) + BEHIND
    room = (round(most * up) + 2, round(most * across) + 2)
    page = np.full((high + room[0], wide + room[1], 3), (30, 34, 44), np.uint8)
    for near in range(-BEHIND, int(deep.max()) + 1):
        y, x = room[0] - round((near + BEHIND) * up), room[1] - round((near + BEHIND) * across)
        solid = ~gone & (deep >= near)
        view = page[y:y + high, x:x + wide]
        front = solid & (deep == near)
        view[solid & ~front[:view.shape[0], :view.shape[1]]] = (colour[solid & ~front] * .42).astype(np.uint8)
        view[front] = colour[front]
    return page


def overview(folder: Path, names: Sequence[str], cells: int = CELLS) -> None:
    """Every piece twice, with its name and size: its lights over its cells, and seen from the side."""
    shots = []
    for name in names:
        with np.load(folder / f"{name}.npz") as file:
            piece = {key: file[key] for key in ("colour", "open", "deep", "glow")}
        plain = np.where(piece["open"][..., None], np.array([30, 34, 44], np.uint8), np.uint8(piece["colour"] * (.35 + .65 * (piece["glow"][..., None] > 76))))
        side = seen_from_the_side(piece)
        both = np.full((max(plain.shape[0], side.shape[0]), plain.shape[1] + side.shape[1] + 8, 3), (30, 34, 44), np.uint8)
        both[-plain.shape[0]:, :plain.shape[1]] = plain
        both[-side.shape[0]:, plain.shape[1] + 8:] = side
        both = np.pad(both, ((14, 0), (0, 0), (0, 0)))
        page = Image.fromarray(both)
        ImageDraw.Draw(page).text((2, 1), f"{name}  {plain.shape[1] / cells:.1f} x {plain.shape[0] / cells:.1f} units ({plain.shape[1]} x {plain.shape[0]} cells)", fill=(240, 240, 240))
        shots.append(np.asarray(page))
    places, size = hd2d_page.shelves([shot.shape[1::-1] for shot in shots], 1920, 8)
    sheet = np.full((size[1], size[0], 3), (30, 34, 44), np.uint8)
    for shot, (x, y) in zip(shots, places):
        sheet[y:y + shot.shape[0], x:x + shot.shape[1]] = shot
    Image.fromarray(sheet).save(folder / "overview.png")


def cut(level_file: Path, output_dir: Path, workers: int = 0) -> dict[str, Any]:
    forge_core.require_modules(["scipy"])
    level, began = read_level(level_file), time.monotonic()
    names = list(level["pieces"])
    with forge_core.staged_output(output_dir, prefix=".side-cut-") as folder:
        jobs = [(level, name, str(folder)) for name in names]
        count = min(workers or 8, len(jobs))
        if count > 1:
            with forge_core.worker_pool(count) as pool:
                results = list(pool.map(_cut, jobs))
        else:
            results = [_cut(job) for job in jobs]
        records = {name: record for part, _ in results for name, record in part.items()}
        warnings = [text for _, part in results for text in part] + bare_front(level) + bare_end(level)
        for name, entry in level["tiles"].items():
            image = _open(level, f"tiles {name!r}", entry["painting"])
            wide = int(entry.get("wide", 256))
            cells, shows = pictures.close_square(pictures.to_cells(image, wide, round(wide * image.height / image.width)))    # a floor repeats in squares
            small = pictures.few_colours(cells.reshape(-1, 3), int(entry.get("colors", 32))).reshape(cells.shape)
            if max(image.size) > 1.1 * min(image.size):
                warnings.append(f"tile {name}: its painting is {image.width}x{image.height}; only a square of it is used")
            np.savez_compressed(folder / f"tile_{name}.npz", colour=small, slope=pictures.normals_of_height(pictures.height_map(small), 3.2))
            if shows > pictures.SEAM_SHOWS:
                warnings.append(f"tile {name}: its joint shows ({shows:.1f}); ask for the painting again")
        overview(folder, list(records), level["cells"])
        forge_core.write_json(folder / "pieces.json", {
            "schema": SCHEMA, "tool": TOOL, "level": forge_core.file_ref(level_file, output_dir.parent), "pieces": records, "tiles": list(level["tiles"]),
            "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": CUT_NOT_PROVEN}})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "pieces": {name: record["faces"] for name, record in records.items()},
            "warnings": warnings, "seconds": round(time.monotonic() - began, 1)}


# ------------------------------------------------------------------ light
def bake(level_file: Path, pieces: Path, output_dir: Path, *, samples=384, workers=3, blender: Path | None = None, timeout=3600.0) -> dict[str, Any]:
    """The light of the street: every place of a piece, every floor, and what reaches a figure along the lane."""
    level = read_level(level_file)
    if not (pieces / "pieces.json").is_file():
        raise ValueError(f"no pieces in {pieces} (cut)")
    records = json.loads((pieces / "pieces.json").read_text(encoding="utf-8"))["pieces"]
    program, version = hd2d_stage.find_blender(blender)
    began = time.monotonic()
    cost = {f"piece:{entry['name']}": math.prod(records[entry["piece"]]["size"]) for entry in level["put"] if not entry.get("like")}
    cost.update({f"floor:{name}": (floor["x"][1] - floor["x"][0]) * (floor["y"][1] - floor["y"][0]) * level["cells"] ** 2 / 4 + 60000 for name, floor in level["floors"].items()})
    cost["lane"] = 9000 * float(level["end"]) + 100000
    shares: list[list[Any]] = [[0.0, []] for _ in range(max(1, min(workers, len(cost))))]
    for task in sorted(cost, key=cost.get, reverse=True):
        least = min(shares, key=lambda share: share[0])
        least[0] += cost[task]
        least[1].append(task)
    with forge_core.staged_output(output_dir, prefix=".side-bake-") as folder, tempfile.TemporaryDirectory(prefix="side-view-", ignore_cleanup_errors=True) as work:
        plain = {key: value for key, value in level.items() if key != "base"}
        jobs = [{"module": "side_view_bake", "level": plain, "pieces": str(pieces.resolve()), "out": str(folder), "tasks": tasks, "samples": samples} for _, tasks in shares]
        done, warnings, device = 0, [], ""
        for part in hd2d_stage.many_blenders(program, jobs, Path(work), timeout):
            device = part.get("device", device)
            if "baked" in part:
                done += 1
                print(f"{done} of {len(cost)}, {time.monotonic() - began:.0f} s: {part['baked']}", file=sys.stderr, flush=True)
                if part.get("dark"):
                    warnings.append(f"{part['baked']}: hardly any light reaches it")
        forge_core.write_json(folder / "light.json", {
            "schema": SCHEMA, "tool": TOOL, "blender": version, "device": device, "level": forge_core.file_ref(level_file, output_dir.parent), "samples": samples,
            "light": level["light"], "places": places_of(level), "qa": {"warnings": warnings, "notProven": ["That the light flatters the place: look at it with play --at."]}})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "device": device, "renders": done, "warnings": warnings,
            "seconds": round(time.monotonic() - began)}


# ------------------------------------------------------------------ the data of a page
def _lay(sheets: Sequence[np.ndarray], width: int) -> tuple[np.ndarray, list[tuple[int, int]]]:
    """Pictures on one sheet, each with its own edge repeated round it."""
    places, (wide, high) = hd2d_page.shelves([sheet.shape[1::-1] for sheet in sheets], width, EDGE)
    page = np.zeros((high, wide, sheets[0].shape[2]), sheets[0].dtype)
    for sheet, (x, y) in zip(sheets, places):
        page[y - EDGE:y + sheet.shape[0] + EDGE, x - EDGE:x + sheet.shape[1] + EDGE] = np.pad(sheet, ((EDGE, EDGE), (EDGE, EDGE), (0, 0)), mode="edge")
    return page, places


def _arriving(seen: np.ndarray, own: np.ndarray, borrow: np.ndarray) -> np.ndarray:
    """What arrives at a cell = what was seen of it / its own colour; cells that shine or are open borrow from beside them."""
    from scipy import ndimage
    light = np.clip(seen.astype(float) / np.maximum(own, .012), 0, 15)
    if not borrow.any() or borrow.all():
        return light.astype(np.float32)
    near = ndimage.distance_transform_edt(borrow, return_distances=False, return_indices=True)
    return light[near[0], near[1]].astype(np.float32)


def _picture(values: np.ndarray, target: Path, quality: int = 70) -> None:
    Image.fromarray(values, "RGBA" if values.shape[2] == 4 else "RGB").save(target, lossless=True, quality=quality, method=4, exact=values.shape[2] == 4)


def pack_town(level: dict[str, Any], pieces: Path, light: Path, folder: Path, later: Any) -> dict[str, Any]:
    from scipy import ndimage
    cells = level["cells"]
    own = {name: dict(np.load(pieces / f"{name}.npz")) for name in dict.fromkeys(entry["piece"] for entry in level["put"])}
    sheet, at = _lay([np.dstack([piece["colour"], piece["glow"]]) for piece in own.values()], 2048)
    # what shines has a picture of its own, never the alpha of the colours: Safari, so every browser of an iPhone, turns the colour of a fully clear dot to black
    later(_picture, sheet[..., :3], folder / "town_colour.webp")
    later(_picture, np.repeat(sheet[..., 3:], 3, 2), folder / "town_glow.webp")
    where = dict(zip(own, at))
    names, rest, flash = [], [], []
    for entry in level["put"]:
        if entry.get("like"):
            continue
        piece = own[entry["piece"]]
        with np.load(light / f"{entry['name']}.npz") as baked:
            borrow = piece["open"] | (piece["glow"] > 5) | piece["lamp"] | (piece["free"] == LAMP_THICK)
            colour = pictures.linear(piece["colour"].astype(float))
            names.append(entry["name"])
            rest.append(_arriving(baked["rest"], colour, borrow))
            if "flash" in baked:
                flash.append(_arriving(baked["flash"], colour, borrow))
    tiles, floors = {}, {}
    for name, floor in level["floors"].items():
        with np.load(pieces / f"tile_{floor['tile']}.npz") as file:
            tile = file["colour"]
        tiles[floor["tile"]], side = tile, tile.shape[0]
        with np.load(light / f"floor_{name}.npz") as baked:
            seen = {key: baked[key] for key in baked.files}
        high, wide = seen["rest"].shape[:2]
        x, y = np.meshgrid(floor["x"][0] + (np.arange(wide) + .5) * 2 / cells, floor["y"][1] - (np.arange(high) + .5) * 2 / cells)
        lit, colour = pictures.linear(tile.astype(float)), np.zeros((high, wide, 3))
        for i in (-.5, .5):
            for j in (-.5, .5):
                colour += lit[(side - 1 - np.floor(y * cells + i).astype(int)) % side, np.floor(x * cells + j).astype(int) % side] / 4
        none = np.zeros((high, wide), bool)
        names.append(f"floor_{name}")
        rest.append(ndimage.gaussian_filter(_arriving(seen["rest"], colour, none), (.7, .7, 0)))
        if "flash" in seen:
            flash.append(_arriving(seen["flash"], colour, none))
        floors[name] = {"box": [*map(float, floor["x"]), *map(float, floor["y"]), float(floor["z"])], "tile": floor["tile"], "wet": float(floor.get("wet", 1)),
                        "size": [wide, high]}
    lit_sheet, at = _lay(rest, 2048)
    later(lambda: hd2d_page.save(hd2d_page.encode(lit_sheet), folder / "town_light", 88))
    lit_at = {name: [int(v) for v in place] for name, place in zip(names, at)}
    if flash:
        later(lambda: hd2d_page.save(hd2d_page.encode(_lay(flash, 2048)[0]), folder / "town_flash", 78))
    for name, tile in tiles.items():
        later(_picture, tile, folder / f"tile_{name}.webp", 80)
    for name in floors:
        floors[name]["light"] = lit_at[f"floor_{name}"]
    faces, records, start = [], {}, 0
    for name, piece in own.items():
        high, wide = piece["open"].shape
        records[name] = {"at": [int(v) for v in where[name]], "size": [wide, high], "first": start, "count": len(piece["faces"])}
        start += len(piece["faces"])
        faces.append(piece["faces"].astype(np.int16))
    planes = np.concatenate(faces).reshape(-1, 4, 6).transpose(2, 1, 0).reshape(24, -1)
    later(lambda: (folder / "town_faces.z").write_bytes(zlib.compress(np.diff(planes, axis=1, prepend=0).astype("<i2").tobytes(), 9)))    # differences along each number: a third of the size
    put, lamps = [], []
    for entry in level["put"]:
        piece, wide = own[entry["piece"]], records[entry["piece"]]["size"][0]
        put.append({"name": entry["name"], "piece": entry["piece"], "x": entry["x"], "y": entry["y"], "z": entry["z"], "turned": int(bool(entry.get("turned"))),
                    "light": lit_at[entry.get("like") or entry["name"]]})
        for x, z, near, radius, *colour in piece["lamps"]:
            x = wide - x if entry.get("turned") else x
            lamps.append([round(float(v), 3) for v in (entry["x"] + x / cells, entry["y"] - near / cells, entry["z"] + z / cells, radius / cells,
                                                       *pictures.linear(np.array(colour) * 255))])
    with np.load(light / "lane.npz") as file:
        fit, miss = hd2d_page.fit_light(file["measured"], file["slopes"])
        lane = {"x": float(file["x0"]), "z": float(file["z0"]), "step": float(file["step"]), "columns": int(fit.shape[3]), "rows": int(fit.shape[2]), "states": int(fit.shape[0])}
    grid = fit[:, 0].transpose(0, 3, 1, 2, 4).reshape(-1, fit.shape[3], 4).astype("<f2")                  # state and kind of light, row, column, colour and slope
    (folder / "lane.z").write_bytes(zlib.compress(grid.tobytes(), 9))
    return {"faces": start, "sheet": list(sheet.shape[1::-1]), "light": list(lit_sheet.shape[1::-1]), "pieces": records, "put": put, "floors": floors, "lamps": lamps, "lane": lane,
            "tiles": {name: tile.shape[0] for name, tile in tiles.items()},
            "flash": [round(float(v), 4) for v in pictures.linear(_rgb("light flash", (level["light"]["flash"] or {}).get("colour", "#ffffff")))] if flash else None, "miss": round(float(miss), 3)}


def _things(mask: np.ndarray, reach: int, smallest: int) -> list[list[int]]:
    """Separate things on a sheet -> their boxes [x, y, wide, high], row by row."""
    from scipy import ndimage
    label, _ = ndimage.label(ndimage.binary_dilation(mask, iterations=reach))
    boxes = []
    for number, box in enumerate(ndimage.find_objects(label), 1):
        own = (label[box] == number) & mask[box]
        if own.sum() < smallest:
            continue
        rows, columns = np.nonzero(own.any(1))[0], np.nonzero(own.any(0))[0]
        boxes.append([int(box[1].start + columns[0]), int(box[0].start + rows[0]), int(columns[-1] - columns[0] + 1), int(rows[-1] - rows[0] + 1)])
    boxes.sort(key=lambda b: b[1] + b[3] / 2)
    lines: list[list[list[int]]] = []
    for box in boxes:                                                         # a row = everything whose middle lies within the thing before it
        if lines and box[1] + box[3] / 2 < lines[-1][0][1] + lines[-1][0][3]:
            lines[-1].append(box)
        else:
            lines.append([box])
    return [box for line in lines for box in sorted(line)]


def pack_air(level: dict[str, Any], folder: Path, later: Any) -> dict[str, Any]:
    """What is far, near, or hangs on a rope."""
    record: dict[str, Any] = {"far": [], "hang": [], "near": []}

    def cells_of(what: str, entry: dict[str, Any], colours: int) -> np.ndarray:
        image = _open(level, what, entry["painting"])
        wide = int(entry.get("wide", 640))
        colour, gone = _solid(image, wide, round(wide * image.height / image.width), int(entry.get("colors", colours)), pictures.key_of(entry))
        return np.dstack([colour, np.uint8(~gone * 255)])
    if level.get("sky"):
        entry = level["sky"]
        image, wide = _open(level, "sky", entry["painting"]).convert("RGB"), int(entry.get("wide", 768))
        sky = pictures.to_cells(image, wide, round(wide * image.height / image.width))
        later(lambda: _picture(pictures.few_colours(sky.reshape(-1, 3), int(entry.get("colors", 64))).reshape(sky.shape), folder / "sky.webp"))
        record["sky"] = [sky.shape[1], sky.shape[0]]
    done: dict[str, int] = {}
    for number, entry in enumerate(level["far"]):
        key = json.dumps([entry["painting"], entry.get("wide"), entry.get("colors"), entry.get("key")])
        if key not in done:
            done[key] = len(done)
            layer = cells_of(f"far number {number + 1}", entry, 96)
            later(_picture, layer, folder / f"far{done[key]}.webp")
            record.setdefault("farSizes", []).append(list(layer.shape[1::-1]))
        record["far"].append({"picture": done[key], "cells": entry["cells"], "x": entry.get("x", 0), "y": entry["y"], "z": entry["z"], "strength": entry.get("strength", .7),
                              "tint": entry.get("tint", [1, 1, 1]), "warm": entry.get("warm", 0)})
    if level.get("hang"):
        entry = level["hang"]
        sheet = cells_of("hang", entry, 96)
        used = np.flatnonzero((sheet[..., 3] > 0).any(1))
        ends = np.flatnonzero(np.diff(used) > 3)
        lines = [[int(a), int(b)] for a, b in zip(np.r_[used[0], used[ends + 1]], np.r_[used[ends] + 1, used[-1] + 1]) if b - a > 12]
        for number, line in enumerate(entry["lines"], 1):
            if not 0 <= line["line"] < len(lines):
                raise ValueError(f"hang lines, entry {number}: it takes line {line['line']}, but the painting has only the lines 0 to {len(lines) - 1}")
        later(_picture, sheet, folder / "hang.webp")
        record.update(hang=entry["lines"], lines=lines, hangSize=list(sheet.shape[1::-1]))
    if level.get("near"):
        entry = level["near"]
        sheet = cells_of("near", entry, 24)
        boxes = _things(sheet[..., 3] > 0, 4, 1500)
        for number, thing in enumerate(entry["things"], 1):
            if not 0 <= thing["thing"] < len(boxes):
                raise ValueError(f"near things, entry {number}: it takes thing {thing['thing']}, but the painting has only the things 0 to {len(boxes) - 1}")
        later(_picture, sheet, folder / "near.webp")
        record.update(near=entry["things"], things=boxes, nearSize=list(sheet.shape[1::-1]), nearLit=[*entry.get("tint", [1, 1, 1]), float(entry.get("strength", .2))])
    return record


def pack_figures(level: dict[str, Any], folder: Path) -> dict[str, Any]:
    """Every drawing of the figures on one sheet, with the slopes and the rim that light needs; the stages of the effects on another."""
    items = []
    for name, how in level["figures"].items():
        for source in [level["base"] / one for one in ([how["from"]] if isinstance(how["from"], str) else how["from"])]:
            for pose, record in forge_core.read_json(source, strict=True)["poses"].items():      # poses.json of key_poses.py or pixel_motion.py poses
                if any(key == f"{name}.{pose}" for key, *_ in items):
                    raise ValueError(f"figures {name!r}: two of its files have a drawing called {pose!r}")
                with Image.open(source.parent / record["file"]) as opened:
                    items.append((f"{name}.{pose}", np.array(opened.convert("RGBA")), -record["x"], record["y"], how))
    if not items:
        raise ValueError("a page needs at least one figure: \"figures\" of the level")
    places, (wide, high) = hd2d_page.shelves([drawing.shape[1::-1] for _, drawing, *_ in items], 2048, 2)
    colours, maps, at = np.zeros((high, wide, 4), np.uint8), np.zeros((high, wide, 3), np.uint8), {}
    maps[..., :2] = 128
    for (key, drawing, x0, y0, how), (x, y) in zip(items, places):
        rows, columns = drawing.shape[:2]
        there = (slice(y, y + rows), slice(x, x + columns))
        drawing = np.where(drawing[..., 3:] > 127, np.uint8([255, 255, 255, 255]) & drawing | np.uint8([0, 0, 0, 255]), 0).astype(np.uint8)
        colours[there] = drawing
        slope = pictures.light_normals(drawing, float(how.get("round", 7)))
        maps[there][..., :2] = np.clip(np.round(np.asarray(slope)[..., :2] / 8.) * 8, 0, 255)
        rim = np.asarray(pictures.rim_cells(drawing), float).reshape(rows, columns, -1).max(-1)
        maps[there][..., 2] = np.uint8(rim / max(rim.max(), 1) * 127 * float(how.get("rim", 1)))
        if how.get("glow"):
            maps[there][..., 2][np.asarray(pictures.glowing_cells(drawing, how["glow"], float(how.get("reach", .06)))) > 0] = 255
        at[key] = [x, y, columns, rows, round(x0, 2), round(rows + y0, 2)]
    _picture(colours, folder / "figures.webp")
    _picture(maps, folder / "figures_maps.webp")
    record: dict[str, Any] = {"size": [wide, high], "at": at, "cells": {name: how.get("cells", level["cells"]) for name, how in level["figures"].items()}}
    stages = []
    for name, how in level["effects"].items():
        sheet = pictures.off_ground(_open(level, f"effects {name!r}", how["painting"]).convert("RGB"), int(how.get("cell", 8)), int(how.get("colors", 10)), pictures.key_of(how))
        rows, columns = int(how.get("rows", 2)), int(how.get("columns", 3))
        high, wide = sheet.shape[0] // rows, sheet.shape[1] // columns
        fixed = how.get("at", [.5, .5])
        for i in range(rows * columns):
            stage = sheet[i // columns * high:(i // columns + 1) * high, i % columns * wide:(i % columns + 1) * wide]
            stage = twice(stage) if how.get("twice") else stage
            x0, y0 = fixed[0] * stage.shape[1], fixed[1] * stage.shape[0]
            solid = stage[..., 3] > 0
            if not solid.any():
                stages.append((f"{name}.{i}", np.zeros((1, 1, 4), np.uint8), 0., 0.))
                continue
            used_rows, used_columns = np.nonzero(solid.any(1))[0], np.nonzero(solid.any(0))[0]
            top, left = used_rows[0], used_columns[0]
            stages.append((f"{name}.{i}", stage[top:used_rows[-1] + 1, left:used_columns[-1] + 1], x0 - left, y0 - top))
    if stages:
        places, (wide, high) = hd2d_page.shelves([stage.shape[1::-1] for _, stage, *_ in stages], 1024, 2)
        sheet, record["effects"] = np.zeros((high, wide, 4), np.uint8), {}
        for (key, stage, x0, y0), (x, y) in zip(stages, places):
            sheet[y:y + stage.shape[0], x:x + stage.shape[1]] = stage
            record["effects"][key] = [x, y, stage.shape[1], stage.shape[0], round(float(x0), 1), round(float(y0), 1)]
        record["effectsSize"] = [wide, high]
        _picture(sheet, folder / "effects.webp")
    return record


def twice(drawing: np.ndarray) -> np.ndarray:
    """Two cells for every one, slants kept slanting (a corner takes the colour its two neighbours share): brings a coarse effect to the
    cell size of everything else instead of showing cells of two sizes."""
    code = np.where(drawing[..., 3] > 0, (drawing[..., 0].astype(int) << 16) | (drawing[..., 1].astype(int) << 8) | drawing[..., 2], -1)
    wide = np.pad(code, 1, mode="edge")
    above, right, left, below = wide[:-2, 1:-1], wide[1:-1, 2:], wide[1:-1, :-2], wide[2:, 1:-1]
    out = np.repeat(np.repeat(code, 2, 0), 2, 1)
    out[::2, ::2] = np.where((left == above) & (left != below) & (above != right), above, code)
    out[::2, 1::2] = np.where((above == right) & (above != left) & (right != below), right, code)
    out[1::2, ::2] = np.where((below == left) & (below != right) & (left != above), left, code)
    out[1::2, 1::2] = np.where((right == below) & (right != above) & (below != left), below, code)
    solid = out >= 0
    return np.dstack([(out >> 16) & 255, (out >> 8) & 255, out & 255, np.full(out.shape, 255)]).astype(np.uint8) * solid[..., None].astype(np.uint8)


def pack(level_file: Path, pieces: Path, light: Path, output_dir: Path) -> dict[str, Any]:
    forge_core.require_modules(["scipy"])
    level, began = read_level(level_file), time.monotonic()
    for folder, file, verb in ((pieces, "pieces.json", "cut"), (light, "light.json", "bake")):
        if not (folder / file).is_file():
            raise ValueError(f"no {file} in {folder} ({verb})")
    lost = [entry["name"] for entry in level["put"] if not entry.get("like") and not (light / f"{entry['name']}.npz").is_file()]
    lost += [name for name in level["floors"] if not (light / f"floor_{name}.npz").is_file()]
    if lost:
        raise ValueError(f"no light for {', '.join(lost)}: bake the level again")
    record, warnings = light / "light.json", []
    was = json.loads(record.read_text(encoding="utf-8")).get("places") if record.is_file() else None
    if was is not None:
        now = places_of(level)
        moved = [name for name in dict.fromkeys([*now, *was]) if now.get(name) != was.get(name)]
        if moved:
            warnings.append(f"{', '.join(moved)}: not where it stood when the light was made; its light and its shadow are still there: bake again")
    with forge_core.staged_output(output_dir, prefix=".side-pack-") as folder, ThreadPoolExecutor(6) as pool:
        written: list[Any] = []

        def later(work: Any, *told: Any) -> None:
            written.append(pool.submit(work, *told))
        others = pool.submit(pack_air, level, folder, later), pool.submit(pack_figures, level, folder)
        town = pack_town(level, pieces, light, folder, later)
        air, cast = (part.result() for part in others)
        for part in written:
            part.result()
        miss = town.pop("miss")
        town.update(cells=level["cells"], end=level["end"], water=level.get("water"), look=level["look"], air=air, game=level.get("game", {}),
                    weather=[{**entry, "colours": [[round(float(v), 4) for v in pictures.linear(_rgb(f"air number {number}", colour))] for colour in entry["colours"]]}
                             for number, entry in enumerate(level["air"], 1)],
                    stands=[[*stand["x"], stand["z"], int(bool(stand.get("through")))] for stand in level["stands"]])
        (folder / "town.json").write_text(json.dumps(town, separators=(",", ":")), encoding="utf-8")
        (folder / "cast.json").write_text(json.dumps(cast, separators=(",", ":")), encoding="utf-8")
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "faces": town["faces"], "places": len(town["put"]), "drawings": len(cast["at"]),
            "bytes": sum(file.stat().st_size for file in output_dir.iterdir()), "figureLightMiss": miss, "warnings": warnings, "seconds": round(time.monotonic() - began, 1)}


# ------------------------------------------------------------------ the page
PAGE = ASSETS / "side-page"
SHARED = ASSETS / "hd2d-page"
SCRIPTS = (SHARED / "load.js", PAGE / "draw.js", PAGE / "world.js", SHARED / "sound.js", "GAME", PAGE / "main.js")
NEEDED = ("town.json", "town_colour", "town_glow", "town_light", "town_faces.z", "lane.z", "cast.json", "figures", "figures_maps")


def page_files(folders: Sequence[Path]) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for folder in folders:
        if not folder.is_dir():
            raise ValueError(f"no folder {folder}")
        for file in sorted(folder.iterdir()):
            if file.suffix not in (".webp", ".avif", ".png", ".z", ".json", ".mp3"):
                continue
            if file.name in files:
                raise ValueError(f"{file.name} is in two of the --data folders")
            files[file.name] = file.read_bytes()
    have = set(files) | {Path(name).stem for name in files}
    lost = [name for name in NEEDED if name not in have]
    if lost:
        raise ValueError(f"the --data folders lack {', '.join(lost)} (pack)")
    return files


def page_of(files: dict[str, bytes], game: str, title: str) -> str:
    frame = (PAGE / "index.html").read_text(encoding="utf-8").replace("{{title}}", html.escape(title))
    return hd2d_page.filled(frame, files, [game if script == "GAME" else script.read_text(encoding="utf-8") for script in SCRIPTS])


def with_pilot(page: str) -> bytes:
    if 'id="d-town.json"' not in page:
        raise ValueError("this is not a page of side_view.py build")
    return hd2d_page.driven(page, [SHARED / "record.js", PAGE / "pilot.js"])


def course(text: str | None) -> dict[str, Any]:
    """How the page is played: a JSON file or text, or "run" for the runner that goes right and jumps when something is in its way."""
    if not text or text == "run":
        return {"player": "run"}
    how = json.loads(Path(text).read_text(encoding="utf-8-sig") if not text.lstrip().startswith(("{", "[")) else text)
    how = {"keys": how} if isinstance(how, list) else how
    _keys("--keys", how, set(), {"keys", "start", "player", "game"})
    for key in how.get("keys", []):
        if not (isinstance(key, list) and len(key) == 3 and isinstance(key[1], str)):
            raise ValueError(f"--keys: {json.dumps(key)} is not [when, key, 1 or 0]; when = a step (60 a second), \"+20\" after the last, or \">31.5\" when the hero passes x")
    return how


def moments(names: Sequence[str]) -> list[str]:
    """The pilot's names of its pictures (number_step) -> seconds; two pictures never get the same name."""
    seconds = [int(name.split("_")[1]) / 60 for name in names]
    short = [f"{t:.1f}s" for t in seconds]
    return short if len(set(short)) == len(short) else [f"{t:.2f}s" for t in seconds]


def play(page_file: Path, output_dir: Path, *, keys: str | None = None, seconds=60.0, size=(640, 360), every=1.0, at: Sequence[float] = (), places: Sequence[float] = (),
         view: float | None = None, browser: Path | None = None, timeout=300.0) -> dict[str, Any]:
    """The page playing by itself -> a sheet of pictures and a report; with places: only pictures of the street there."""
    ready, program = with_pilot(page_file.read_text(encoding="utf-8")), hd2d_page.find_browser(browser)
    shots: list[tuple[str, Image.Image]] = []
    if places:
        job = {"what": "stills", "size": list(size), "places": list(places), "view": view}
    else:
        job = {"what": "play", "size": list(size), **course(keys), "to": round(seconds * 60), "speed": True, "sound": True,
               **({"at": [round(t * 60) for t in at]} if at else {"every": max(1, round(every * 60))})}
    end: dict[str, Any] = {}
    errors: list[str] = []
    with hd2d_page.Running(ready, job, program, size=size) as run:
        run.on_frame = lambda name, body: None if name == "sound" else shots.append((name, hd2d_page.upright(body, size)))
        for message in run.messages(timeout):
            if message["kind"] == "error":
                errors.append(message["text"])
            elif message["kind"] in ("played", "drawn"):
                end.update(message)
            elif message["kind"] == "done":
                end["graphics"] = message.get("graphics") or ""  # null when the page lost its WebGL context
    shots.sort(key=lambda item: item[0])
    with forge_core.staged_output(output_dir, prefix=".side-play-") as folder:
        labelled = list(zip([name for name, _ in shots] if places else moments([name for name, _ in shots]), [picture for _, picture in shots]))
        if places or at:
            for name, picture in labelled:
                picture.save(folder / f"{name}.png")
        if labelled:
            hd2d_page.contact_sheet(labelled, folder / "sheet.png")
        problems = [*dict.fromkeys(errors), *(f"no drawing {name}" for name in end.get("missing", []))]
        warnings = [f"no sound {name}" for name in end.get("quiet", [])]
        if end.get("falls"):
            warnings.append(f"the runner fell at x = {', '.join(f'{x:g}' for x in end['falls'][:6])}: a gap must be as wide as one jump, or hold something to land on; look at it yourself")
        if end.get("short") and end.get("stuck") is None and seconds >= 30:                         # a short look at the beginning is no fault
            warnings.append(f"when the time was over the runner had come to x = {end['short'][0]:g} of {end['short'][1]:g}: give more --seconds")
        if end.get("stuck") is not None:
            warnings.append(f"the runner does not get past x = {end['stuck']}: a gap or a wall is too much for one jump (or a stand is missing)")
        speed = end.get("speed")
        if speed and speed[0] > 14 and "SwiftShader" not in end.get("graphics", ""):
            warnings.append(f"a picture of 1920x1080 takes {speed[0]} ms on {end['graphics']}")
        record = {"seconds": round(end.get("steps", 0) / 60, 1), "hero": end.get("hero"), "result": end.get("result"), "fell": end.get("fell"), "speed": speed, "graphics": end.get("graphics")}
        status = "fail" if problems else "warn" if warnings else "pass"
        forge_core.write_json(folder / "play.json", {"schema": SCHEMA, "tool": TOOL, "page": forge_core.file_ref(page_file, output_dir.parent), "job": job, **record,
                                                     "qa": {"status": status, "problems": problems, "warnings": warnings, "notProven": PLAY_NOT_PROVEN}})
    return {"status": status, "outputDir": output_dir.as_posix(), "pictures": len(shots), **record, "problems": problems, "warnings": warnings}


def film(page_file: Path, output_dir: Path, *, keys: str | None = None, seconds=20.0, size=(1920, 1080), crf=16, browsers=3, browser: Path | None = None,
         timeout=1800.0) -> dict[str, Any]:
    """The page playing, 60 pictures a second. It goes the same way every time, so several browsers film a piece each."""
    if size[0] % 4 or size[1] % 2:
        raise ValueError("--size must be in steps of four, for example 1920x1080")
    ready, program = with_pilot(page_file.read_text(encoding="utf-8")), hd2d_page.find_browser(browser)
    base, frames, began = {"what": "play", **course(keys), "size": list(size)}, round(seconds * 60), time.monotonic()
    count = max(1, min(browsers, math.ceil(frames / 120)))
    cuts = [round(frames * k / count) for k in range(count + 1)]
    errors: list[str] = []

    def run_page(job: dict[str, Any], on_frame: Any) -> None:
        with hd2d_page.Running(ready, job, program, size=size) as run:
            run.on_frame = on_frame
            for message in run.messages(timeout):
                if message["kind"] == "error":
                    errors.append(message["text"])
    with forge_core.staged_output(output_dir, prefix=".side-film-") as folder, tempfile.TemporaryDirectory(prefix="side-view-", ignore_cleanup_errors=True) as work:
        sound = Path(work) / "sound.pcm"

        def piece(k: int) -> None:
            if k < 0:
                run_page({**base, "size": [480, 270], "to": frames, "sound": True}, lambda name, body: sound.write_bytes(body) if name == "sound" else None)
                return
            reel = hd2d_page._Reel(Path(work) / f"piece{k}.mp4", size, 60, crf)
            run_page({**base, "from": cuts[k], "to": cuts[k + 1], "film": True}, reel)
            if (got := reel.close()) != cuts[k + 1] - cuts[k]:
                raise ValueError(f"piece {k + 1} of the film has {got} pictures instead of {cuts[k + 1] - cuts[k]}")
        with ThreadPoolExecutor(count + 1) as pool:
            list(pool.map(piece, range(-1, count)))
        (Path(work) / "pieces.txt").write_text("".join(f"file 'piece{k}.mp4'\n" for k in range(count)), encoding="utf-8")
        command = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(Path(work) / "pieces.txt")]
        if sound.is_file():
            command += ["-f", "s16le", "-ar", str(hd2d_page.RATE), "-ac", "2", "-t", f"{frames / 60:.4f}", "-i", str(sound), "-map", "0:v", "-map", "1:a",
                        "-af", hd2d_stage.QUIET_PEAKS + f",afade=t=out:st={max(0, frames / 60 - .5):.3f}:d=0.5", "-c:a", "aac", "-b:a", "224k"]
        forge_av.run([*command, "-c:v", "copy", "-movflags", "+faststart", str(folder / "film.mp4")], timeout=600)
        hd2d_page.contact_sheet([(f"{float(name) / 30:g}s", picture) for name, picture in hd2d_page._seen_in(folder / "film.mp4", frames / 60, 0)], folder / "sheet.png")
        problems = list(dict.fromkeys(errors))
        forge_core.write_json(folder / "film.json", {"schema": SCHEMA, "tool": TOOL, "page": forge_core.file_ref(page_file, output_dir.parent), "job": base, "frames": frames, "fps": 60,
                                                     "qa": {"problems": problems, "notProven": PLAY_NOT_PROVEN}})
    return {"status": "fail" if problems else "ok", "outputDir": output_dir.as_posix(), "film": "film.mp4", "filmSeconds": round(frames / 60, 1), "problems": problems,
            "bytes": (output_dir / "film.mp4").stat().st_size, "seconds": round(time.monotonic() - began)}


# ------------------------------------------------------------------ the command line
def cmd_ask(o: argparse.Namespace) -> dict[str, Any]:
    if not o.painting.is_file():
        raise ValueError(f"no painting {o.painting}")
    with Image.open(o.painting) as opened:
        size = "{}x{}".format(*opened.size)
    parts: dict[int, list[str]] = {}
    for grey, text in o.part:
        parts.setdefault(grey, []).append(text)
    steps = "\n".join(f"({grey}, {grey}, {grey}): {means}" + (f"; in this painting: {'; '.join(parts[grey])}" if grey in parts else "") + "." for grey, means in DEPTHS.items())
    colour = "{} ({}, {}, {})".format(o.key, *pictures.KEYS[o.key])
    with forge_core.staged_output(o.output_dir, prefix=".side-ask-") as folder:
        (folder / "depth.txt").write_text(DEPTH_WORDS.format(steps=steps, key=o.key, colour=colour), encoding="utf-8", newline="\n")
        (folder / "light.txt").write_text(LIGHT_WORDS.format(shines=(o.shines or SHINES).strip().rstrip("."), key=o.key), encoding="utf-8", newline="\n")
        forge_core.write_json(folder / "ask.json", {
            "schema": SCHEMA, "tool": TOOL, "painting": forge_core.file_ref(o.painting, o.output_dir.parent), "size": size,
            "next": f"route_media.py image --prompt-file depth.txt --reference PAINTING --size {size} --out-dir NEW, and the same with light.txt when something "
                    "in the painting shines by itself. Look at both maps beside the painting before you go on."})
    unsaid = [] if o.part else ["no --part: the painter has to guess what stands out how far; look at the painting and say it (--part \"182=the two round towers\")"]
    return {"status": "warn" if unsaid else "ok", "outputDir": o.output_dir.as_posix(), "prompts": ["depth.txt", "light.txt"], "size": size, "warnings": unsaid}


def _part(text: str) -> tuple[int, str]:
    grey, sign, words = text.partition("=")
    if not sign or not grey.strip().isdigit() or int(grey) not in DEPTHS or not words.strip():
        raise argparse.ArgumentTypeError(f"GREY=WHAT, the grey one of {', '.join(map(str, DEPTHS))}; not {text!r}")
    return int(grey), words.strip().rstrip(".")


def cmd_build(o: argparse.Namespace) -> dict[str, Any]:
    if o.output.exists() and not o.overwrite:
        raise FileExistsError(f"Refusing to replace {o.output} (--overwrite)")
    if not o.game.is_file():
        raise ValueError(f"no game script at {o.game}")
    page = page_of(page_files(o.data), o.game.read_text(encoding="utf-8-sig"), o.title)
    o.output.parent.mkdir(parents=True, exist_ok=True)
    o.output.write_text(page, encoding="utf-8", newline="\n")
    return {"status": "ok", "output": o.output.as_posix(), "bytes": o.output.stat().st_size}


def _numbers(text: str) -> tuple[float, ...]:
    try:
        return tuple(float(part) for part in text.split(",") if part.strip())
    except ValueError:
        raise argparse.ArgumentTypeError(f"numbers with commas, not {text!r}") from None


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def verb(name: str, text: str, run: Any) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=text)
        sub.set_defaults(run=run)
        return sub
    sub = verb("ask", "the words for the depth map and the light map of a painting", cmd_ask)
    sub.add_argument("--painting", type=Path, required=True, help="the finished painting the maps belong to")
    sub.add_argument("--part", type=_part, action="append", default=[], metavar="GREY=WHAT", help="what of THIS painting has which grey, once or more for each: 25 inside an opening, 60 the plain surface, "
                     "97 flat on it, 136 a hand far out, 182 an arm far out, 225 farthest")
    sub.add_argument("--shines", default="", help="what in this painting is light itself, in words")
    sub.add_argument("--key", choices=sorted(pictures.KEYS), default="magenta", help="the flat ground colour of the painting (default magenta)")
    sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    sub = verb("cut", "paintings and maps -> pieces with depth", lambda o: cut(o.level, o.output_dir, o.workers))
    sub.add_argument("--level", type=Path, required=True, help="the level file (see above)")
    sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    sub.add_argument("--workers", type=int, default=0, help="paintings at the same time (default 8)")
    sub = verb("bake", "the light of the street (Blender)", lambda o: bake(o.level, o.pieces, o.output_dir, samples=o.samples, workers=o.blenders, blender=o.blender, timeout=o.timeout))
    sub.add_argument("--level", type=Path, required=True, help="the level file")
    sub.add_argument("--pieces", type=Path, required=True, help="the folder cut wrote")
    sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    sub.add_argument("--samples", type=int, default=384, help="light samples (default 384; 48 for a draft)")
    sub.add_argument("--blenders", type=int, default=3, help="programs side by side (default 3)")
    sub.add_argument("--blender", type=Path, help="the Blender program (default: found by itself)")
    sub.add_argument("--timeout", type=float, default=3600, help="seconds")
    sub = verb("pack", "the data of a page (figureLightMiss in its answer: how far a figure's light is from the measured one, .05 = 5 %%)", lambda o: pack(o.level, o.pieces, o.light, o.output_dir))
    sub.add_argument("--level", type=Path, required=True, help="the level file")
    sub.add_argument("--pieces", type=Path, required=True, help="the folder cut wrote")
    sub.add_argument("--light", type=Path, required=True, help="the folder bake wrote")
    sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
    sub = verb("build", "one HTML file", cmd_build)
    sub.add_argument("--data", type=Path, action="append", required=True, help="the folder pack wrote; once more for hd2d_page.py sounds")
    sub.add_argument("--game", type=Path, default=PAGE / "example-walk.js", help="the game's own script (default: a walk through the street)")
    sub.add_argument("--title", default="Side view", help="the title of the browser's tab")
    sub.add_argument("--output", type=Path, required=True, help="the page, for example game.html")
    sub.add_argument("--overwrite", action="store_true", help="replace the page that is there")
    for name, text, run in (("play", "let the page play by itself and check it", lambda o: play(o.page, o.output_dir, keys=o.keys, seconds=o.seconds, size=o.size, every=o.every, at=o.at,
                                                                                              places=o.places, view=o.view, browser=o.browser, timeout=o.timeout)),
                            ("film", "film the page", lambda o: film(o.page, o.output_dir, keys=o.keys, seconds=o.seconds, size=o.size, crf=o.crf, browsers=max(1, o.browsers),
                                                                     browser=o.browser, timeout=o.timeout))):
        sub = verb(name, text, run)
        sub.add_argument("--page", type=Path, required=True, help="the page build wrote")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
        sub.add_argument("--keys", help="how it is played: \"run\" (default), or JSON (a file or the text): a list of [when, key, 1 or 0], or {\"start\": {\"x\": 26}, \"keys\": [...]}")
        sub.add_argument("--seconds", type=float, default=60 if name == "play" else 20, help=f"how long (default {60 if name == 'play' else 20}); the runner needs one second for 7.5 units")
        sub.add_argument("--size", type=hd2d_stage._size, default=(640, 360) if name == "play" else (1920, 1080), help=f"of the picture (default {'640x360' if name == 'play' else '1920x1080'})")
        sub.add_argument("--browser", type=Path, help="Chrome, Chromium or Edge (default: found by itself)")
        sub.add_argument("--timeout", type=float, default=300 if name == "play" else 1800, help="seconds")
        if name == "play":
            sub.add_argument("--every", type=float, default=1, help="a picture every so many seconds (default 1)")
            sub.add_argument("--at", type=_numbers, default=(), help="only the pictures at these seconds, each as a file of its own")
            sub.add_argument("--places", type=_numbers, default=(), help="no playing: pictures of the street at these x")
            sub.add_argument("--view", type=float, help="with --places: how many units are seen from top to bottom (default 12.5)")
        else:
            sub.add_argument("--crf", type=int, default=16, help="quality (default 16; higher is smaller: 21 gives about a third of the size, good for sending)")
            sub.add_argument("--browsers", type=int, default=3, help="side by side, a piece of the film each (default 3)")
    options = parser.parse_args(argv)
    if getattr(options, "page", None) and not options.page.is_file():
        raise ValueError(f"no page at {options.page}")
    try:
        result = options.run(options)
    except (hd2d_stage.NoBlender, hd2d_page.NoBrowser) as error:
        print("error: " + forge_core.ascii_text(str(error)), file=sys.stderr)
        return hd2d_page.EXIT_NO_PROGRAM
    for text in [*result.get("problems", []), *result.get("warnings", [])]:
        print("warning: " + forge_core.ascii_text(text), file=sys.stderr)
    print(json.dumps(result, ensure_ascii=True))
    return forge_core.EXIT_PUBLISHED_FAIL if result["status"] == "fail" else 0


def main(argv: Sequence[str] | None = None) -> int:
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())
