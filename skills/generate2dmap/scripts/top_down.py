#!/usr/bin/env python3
"""A living map seen from above, as role-playing games show it, out of paintings: ground, trees, houses and plants are painted by an image
model, read to true cells and put together by one map file. What grows bends in one wind and gives way to whoever walks through it, water
runs, lamps light what is near them, and one can walk through the map in a browser.

  plan     the map file -> the plan of the land and, for every painting that can be made now, its words and its references
  things   painted sheets -> single things on true cells
  ground   the painted pieces of the land -> one ground
  pack     all of it -> the data of a page; says which places nobody can reach
  bundle   the same map as data for an engine (map_bundle.v2: map_nav.py, Tiled, Godot, LDtk)
  build    the data of one or more maps and a script -> one HTML file that needs nothing else
  play     let the page walk by itself to every place, then wander about: pictures, faults, speed
  film     film the page, 60 pictures a second, with its own sound

A map is one JSON file, its paths relative to itself. x goes right, y down, z up, all in cells (one cell = one pixel of the pixel art);
a thing stands with its foot at (x, y). There is no ready look: "manner" and the words of every kind of ground and every sheet are yours.
references/top-down.md explains every part. The smallest map that has a bit of everything:

  {"name": "saltworks", "title": "Salt works", "size": [640, 400], "start": [60, 300],
   "manner": {"words": "how this world is drawn, in your own words", "picture": "gen/manner/generated.png"},
   "kinds": {"crust": {"plan": "#rrggbb", "words": "..."}, "scrub": {"plan": "#rrggbb", "words": "...", "sways": true},
             "wall": {"plan": "#rrggbb", "words": "...", "walk": false}, "brine": {"liquid": true}},
   "base": "crust",
   "land": [{"kind": "scrub", "area": [[380, 40], [600, 60], [620, 220], [420, 200]], "rough": 6},
            {"kind": "brine", "area": [[120, 90], [300, 90], [300, 190], [120, 190]], "smooth": false, "bank": [8, "wall"]}],
   "sheets": {"hut": {"what": "...", "names": "hut", "key": "blue"},
              "scrub": {"what": "...", "names": "thistle0-9 rake basket", "rows": 3, "px": 4}},
   "things": {"hut": {"deep": 60, "glow": ["#rrggbb"]}, "thistle*": {"kind": "tuft"}},
   "put": [["hut", 200, 330], ["rake", 262, 336]],
   "fields": [{"of": "thistle*", "on": "scrub", "step": [16, 10], "share": 0.8}],
   "water": {"what": "...", "deep": ["#rrggbb", "#rrggbb"]},
   "light": {"sun": {"colour": "#rrggbb", "shadow": [0.3, 0.2]}},
   "figures": {"hero": {"walk": {"front": "hero/walk_front", "back": "hero/walk_back", "side": "hero/walk_side"}}},
   "places": {"hut": [200, 344]}}

Success prints one ASCII JSON line; errors print "error: ..." and exit 1; without a browser play and film exit 3; what was published with
faults to be looked at exits 4.
"""
from __future__ import annotations

import argparse
import fnmatch
import html
import json
import math
import re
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
import forge_pixelgrid as grid  # noqa: E402
import hd2d_page  # noqa: E402
import hd2d_pictures as pictures  # noqa: E402
import hd2d_stage  # noqa: E402
import scene_words  # noqa: E402
import side_view  # noqa: E402

SCHEMA = "generate2dmap.top_down.v1"
TOOL = {"name": "top_down", "version": forge_core.FORGE_PACKAGE_VERSION}
ASSETS = Path(__file__).resolve().parent.parent / "assets"
PIECE, PIECE_PX, OVER = (400, 240), 4, (100, 60)        # cells of one painted piece of land, px a cell, cells that two neighbours share
WATER = (0, 0, 255)                                     # what is liquid on every plan and stays so in the painting
KINDS = {"still": 0, "tree": 1, "tuft": 2, "cloth": 3, "sign": 4, "bush": 5, "flat": 6, "float": 7, "boat": 8, "wheel": 9}
SWAYS, LIQUID, FALL = 16, 32, 1                         # bits of a cell of the ground
MOST_COLOURS = 96
HEAD = .7                                               # of the hero's height: so far from the upper edge he is stopped
BODY = (7, 5)                                           # cells: half as wide, and as deep, as the place a figure needs to stand
GROUND_NOT_PROVEN = ["That the painter kept to the plan: look at compare.png, where the borders of the plan lie on the painting."]
PACK_NOT_PROVEN = ["That a foot stops where the eye expects it: look at walk.png, then walk there yourself.",
                   "That the light flatters the place: look at pictures of the page (play)."]
PLAY_NOT_PROVEN = ["That it is nice to walk through: do it yourself with keys and with a finger.",
                   "How fast it is on another computer: a slow one gets a smaller picture (speed is of this one).",
                   "What it sounds like: somebody has to listen."]

GRID_WORDS = ("Real pixel art: every pixel is one clearly visible flat square, all squares equally big and on ONE regular grid, about {px} by {px} image pixels each "
              "(\"cells\" above are these squares). No blur, no glow, no smooth gradients, no half-transparent pixels.")
SQUARES_WORDS = ("Whatever this manner is, the painting is pixel art: every pixel is one clearly visible flat square, all squares equally big and on ONE regular grid, about {px} by {px} image "
                 "pixels each (\"cells\" above are these squares), and every one of them can be counted. Every line, every edge and every mark of the manner is made of these squares, and nothing is finer "
                 "than one of them: no blur, no glow, no noise, no smooth gradients, no smooth curve, no half-transparent pixels, no texture of paper, cloth or paint.")          # last in the order: four sheets of four were read better
VIEW_WORDS = ("Camera: straight, steep three-quarter view from above without any perspective: one sees the front of a thing at its full height and its top from above; "
              "whatever is farther away stands higher in the picture and is just as big.")
GROUND_WORDS = """Create exactly ONE image of {wide} x {high} pixels.

The first attached picture is the plan of a piece of land for a game seen from above, drawn in flat colours. Paint this land over the plan. Every border between two colours of the plan stays exactly where it is; nothing is moved, turned, added or left out, and the picture shows exactly the same piece of land.

What the colours of the plan mean:
{legend}

Only the ground itself is painted. NOTHING stands on it: nothing that is higher than a hand, no plants that stand up, no buildings, no people, no animals, and no shadow of any such thing. The light is even over the whole picture.

{grid}
{view}
Manner of drawing: {manner}
The second attached picture shows a place of the same world: take the manner and the colours of the ground from it, not its things and not its places.{without} No text, no frame.{more}"""
GROUND_LIKE = "\nThe third attached picture is a piece of the same land, already finished: every kind of ground looks exactly like there, with the same colours, the same light and dark and the same size of its details."
GROUND_JOINS = "\nParts of the plan along its edges are already painted in the final manner. They stay exactly as they are, pixel for pixel; the new painting continues them without any visible seam."
LIQUID_WORDS = "it stays ONE single flat pure blue (0, 0, 255) with a hard edge and nothing on it: no waves, no stones, no reflections."
THINGS_WORDS = """Create exactly ONE image of {wide} x {high} pixels.

{what}

{alone} The background is one single flat colour, pure {key}, everywhere the same, with nothing on it: no ground, no shadow, no text, no numbers, no frame. {note}

{view} Where this manner shows a lit side at all, the light comes softly from {side}; nothing throws a shadow on the background.
Manner of drawing: {manner}
The attached picture shows a place of the same world: take the manner from it, and the design of a thing only where these words say so; do not copy the place.{without}

{grid}"""
PATTERN_WORDS = """Create exactly ONE square image of 1024 x 1024 pixels: a seamless texture for a game. It shows ONLY {what}, {seen}, filling the whole square: no bank, no stones, no plants, no foam ring, no animals.

Evenly spread over the whole square: no big light or dark place, no border. The texture repeats: its left edge goes on exactly at its right edge, its upper edge goes on exactly at its lower edge.

{grid} Six flat tones only: two dark, two middle, one light, one nearly white. No text, no frame.
Manner of drawing: {manner}
The attached picture shows a place of the same world: take only the manner from it."""
KEYS = scene_words.KEYS


# ------------------------------------------------------------------ the map file
KNOWN = {"kit", "name", "title", "size", "start", "face", "seed", "view", "body", "paintings", "colors", "manner", "kinds", "base", "land", "sheets", "things", "put", "fields",
         "water", "light", "wind", "air", "look", "lamps", "figures", "people", "places", "exits", "game"}
OWN_PARTS = {"kit", "name", "title", "size", "start", "face", "land", "put", "people", "places", "exits"}
PARTS = {
    "kinds": (set(), {"plan", "words", "walk", "sways", "liquid", "step", "dust"}),
    "sheets": ({"what", "names"}, {"rows", "size", "px", "key", "colors", "cell", "pitch", "high", "painting", "like"}),
    "things": (set(), {"kind", "foot", "ax", "bend", "nod", "clump", "leaves", "round", "thick", "deep", "shade", "glow", "glowIn", "stops", "box", "wet", "turn", "deck",
                       "front", "tone", "file"}),
    "figures": (set(), {"walk", "stand", "speed", "feet", "sideLooks", "set"}),
}
LISTS = {
    "land": ({"kind"}, {"line", "area", "below", "smooth", "rough", "size", "bank", "high", "name", "fall"}),
    "fields": ({"of", "step"}, {"on", "inside", "outside", "share", "away", "jitter", "patches", "patch", "keeps", "covers", "clear", "seed"}),
    "lamps": ({"x", "y", "z", "reach", "colour"}, {"power", "flicker"}),
    "air": ({"colours"}, {"frames", "count", "fall", "drift", "swing", "every", "glow", "lies", "around", "wide", "high", "speed", "blinks", "smoke", "grows", "power"}),
    "exits": ({"to", "box", "at"}, {"face"}),
}
LIGHT = {"sun": {"colour": "#ffffff", "power": 1.0, "shadow": [.5, .3]}, "sky": {"colour": "#ffffff", "power": 1.0}, "glow": None, "clouds": 0.0,
         "haze": {"colour": "#ffffff", "air": 0.0, "beams": 0.0}}
WIND = {"strength": 1.0, "speed": 1.0, "to": "right"}
LOOK = {"corners": 0.0, "soft": .6, "saturation": 1.0, "contrast": 0.0, "round": 1.0, "foot": 1.0}
WATER_KEYS = {"what", "pattern", "deep", "thin", "foam", "glint", "shines", "speed", "flow", "fall", "mirror", "waves", "overhang", "smooth"}


def _keys(what: str, entry: Any, needed: set[str], more: set[str]) -> dict[str, Any]:
    if not isinstance(entry, dict) or not needed <= set(entry) or set(entry) - needed - more:
        have = set(entry) if isinstance(entry, dict) else set()
        wrong = f"does not know {', '.join(sorted(have - needed - more))}" if have - needed - more else f"needs {', '.join(sorted(needed - have))}"
        raise ValueError(f"{what} {wrong}")
    return entry


def rgb(colour: Any, what: str = "colour") -> tuple[int, int, int]:
    if not isinstance(colour, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        raise ValueError(f"{what}: a colour is written \"#rrggbb\", not {json.dumps(colour)}")
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def listed(names: Any) -> list[str]:
    """"oak lime thistle0-3" -> oak, lime, thistle0, thistle1, thistle2, thistle3"""
    out = []
    for name in names.split() if isinstance(names, str) else list(names):
        found = re.fullmatch(r"(.*?)(\d+)-(\d+)", name)
        out += [f"{found[1]}{k}" for k in range(int(found[2]), int(found[3]) + 1)] if found else [name]
    return out


def read_map(path: Path) -> dict[str, Any]:
    """The map, checked, with all defaults filled in; "home" is the folder its paths start from. What several maps of a game share (manner, kinds,
    sheets, things, figures, water ...) lies in the file they name as "kit"; what the map itself says wins."""
    data = forge_core.read_json(path, strict=True)
    if isinstance(data, dict) and data.get("kit"):
        shared = forge_core.read_json(path.parent / data["kit"], strict=True)
        if not isinstance(shared, dict) or set(shared) - (KNOWN - OWN_PARTS):
            raise ValueError(f"{data['kit']}: a kit has only what several maps share: {', '.join(sorted(KNOWN - OWN_PARTS))}")
        data = {**shared, **data, **{part: {**shared[part], **data[part]} for part in shared if isinstance(shared[part], dict) and isinstance(data.get(part), dict)}}
    _keys(path.name, data, {"name", "size", "start", "manner", "kinds", "base"}, KNOWN)
    data["home"] = path.resolve().parent
    if not re.fullmatch(r"[a-z][a-z0-9_]*", data["name"]):
        raise ValueError("name: small letters, digits and _, for example \"harbour_east\"")
    for part, (needed, more) in PARTS.items():
        for name, entry in data.setdefault(part, {}).items():
            _keys(f"{part} {name!r}", entry, needed, more)
    for part, (needed, more) in LISTS.items():
        for number, entry in enumerate(data.setdefault(part, []), 1):
            _keys(f"{part} number {number}", entry, needed, more)
    _keys("manner", data["manner"], {"words", "picture"}, {"without"})
    data["manner"]["without"] = scene_words.without_words("manner: without", data["manner"].get("without"))
    if len(data["manner"]["words"].split()) < 12 and len(data["manner"]["words"]) < 40:
        raise ValueError("manner: say in your own words how this world is drawn (outline, number of tones, colours, how much detail): there is no ready look")
    wide, high = data["size"]
    view = data.setdefault("view", 270)
    least = max(round(view * 16 / 9), PIECE[0]), max(view, PIECE[1])
    if wide < least[0] or high < least[1]:
        raise ValueError(f"size: a map has at least {least[0]} x {least[1]} cells (what one painted piece covers and what the picture shows)")
    colours = {}
    for name, kind in data["kinds"].items():
        if kind.get("liquid"):
            kind.update(plan="#0000ff", words=LIQUID_WORDS)
        elif not kind.get("plan") or not kind.get("words"):
            raise ValueError(f"kinds {name!r} needs plan (a flat colour) and words (what the painter paints there)")
        colours[name] = np.array(rgb(kind["plan"], f"kinds {name!r}"), float)
    for name, own in colours.items():
        for other, its in colours.items():
            if other != name and not (data["kinds"][name].get("liquid") and data["kinds"][other].get("liquid")) and np.linalg.norm(own - its) < 40:
                raise ValueError(f"kinds {name!r} and {other!r}: their plan colours are too much alike to be told apart")
    for what, kind in [("base", data["base"]), *((f"land number {n}", shape["kind"]) for n, shape in enumerate(data["land"], 1))]:
        if kind not in colours:
            raise ValueError(f"{what}: no kind {kind!r}; there are {', '.join(colours)}")
    for number, shape in enumerate(data["land"], 1):
        if sum(key in shape for key in ("line", "area", "below")) != 1:
            raise ValueError(f"land number {number} needs one of line, area, below")
    liquid = any(data["kinds"][kind].get("liquid") for kind in [data["base"], *(shape["kind"] for shape in data["land"])])
    if liquid:
        _keys("water", data.get("water"), {"deep"}, WATER_KEYS)
        if not isinstance(data["water"].get("smooth", False), bool):
            raise ValueError("water smooth needs true or false")
        if not data["water"].get("what") and not data["water"].get("pattern"):
            raise ValueError("water needs what (words for the painter: what its surface looks like) or pattern (a painting that repeats)")
    data["light"] = {**LIGHT, **_keys("light", data.get("light", {}), set(), set(LIGHT))}
    for key in ("sun", "sky", "haze"):
        data["light"][key] = {**LIGHT[key], **_keys(f"light {key}", data["light"][key], set(), set(LIGHT[key]))}
    data["wind"] = {**WIND, **_keys("wind", data.get("wind", {}), set(), set(WIND))}
    data["look"] = {**LOOK, **_keys("look", data.get("look", {}), set(), set(LOOK))}
    names = [name for name in sheet_names(data) if name != "-"]
    twice = [name for name in names if names.count(name) > 1]
    if twice:
        raise ValueError(f"sheets: {twice[0]!r} is there twice")
    known = {*names, *(name for name, how in data["things"].items() if how.get("file"))}
    for number, entry in enumerate(data.setdefault("put", []), 1):
        if not (isinstance(entry, list) and len(entry) in (3, 4) and isinstance(entry[0], str)):
            raise ValueError(f"put number {number}: [name, x, y] or [name, x, y, {{\"turned\": true, \"z\": 0}}]")
        if entry[0] not in known:
            raise ValueError(f"put number {number}: no thing {entry[0]!r}; the sheets have {', '.join(sorted(known)) or 'none'}")
        if len(entry) == 4:
            _keys(f"put number {number}", entry[3], set(), {"turned", "z"})
    for name in data["things"]:
        if not any(fnmatch.fnmatchcase(own, name) for own in known):
            raise ValueError(f"things {name!r}: no sheet has a thing with this name")
    for name, how in data["things"].items():
        if how.get("kind", "still") not in KINDS:
            raise ValueError(f"things {name!r}: kind is one of {', '.join(KINDS)}")
    for number, field in enumerate(data["fields"], 1):
        if not matching(field["of"], known):
            raise ValueError(f"fields number {number}: no sheet has {field['of']!r}")
    for what, points in (("places", data.setdefault("places", {})), ("start", {"start": data["start"]})):
        for name, (x, y) in points.items():
            if not (0 <= x < wide and 0 <= y < high):
                raise ValueError(f"{what} {name!r} lies outside the map")
    for number, exit_ in enumerate(data["exits"], 1):
        if not (isinstance(exit_["box"], list) and len(exit_["box"]) == 4 and exit_["box"][0] < exit_["box"][2] and exit_["box"][1] < exit_["box"][3]):
            raise ValueError(f"exits number {number}: box is [left, top, right, bottom] in cells")
        left, top, right, bottom = exit_["box"]                                         # at the rim of the map it reaches as far in as a foot can come
        half, deep = data.get("body", BODY)
        exit_["box"] = [min(left, wide - half - 7) if right >= wide - 3 else left, min(top, high - 7) if bottom >= high - 3 else top,
                        max(right, half + 6) if left <= 2 else right, max(bottom, deep + 10) if top <= 6 else bottom]
    for person in data.setdefault("people", []):
        if not (isinstance(person, list) and len(person) in (3, 4) and person[0] in data["figures"]):
            raise ValueError(f"people: [figure, x, y, \"front\"], the figure one of {', '.join(data['figures']) or 'figures (none yet)'}")
    return data


def sheet_names(data: dict[str, Any]) -> list[str]:
    return [name for sheet in data["sheets"].values() for name in listed(sheet["names"])]


def matching(patterns: Any, names: Any) -> list[str]:
    wanted = patterns.split() if isinstance(patterns, str) else list(patterns)
    return [name for name in names if any(fnmatch.fnmatchcase(name, pattern) for pattern in wanted)]


def painting(data: dict[str, Any], name: str, named: str | None = None) -> Path:
    """Where a painting is: the file the map names, or where route_media.py puts it with --out-dir PAINTINGS/NAME."""
    return data["home"] / named if named else data["home"] / data.get("paintings", "gen") / name / "generated.png"


def _open(path: Path, what: str) -> Image.Image:
    try:
        with Image.open(path) as opened:
            opened.load()
            return opened.convert("RGB")
    except OSError as error:
        raise ValueError(f"{what}: cannot read {path} ({error})") from None


# ------------------------------------------------------------------ the land
def curve(points: Sequence[Sequence[float]], step: float = 2.0) -> np.ndarray:
    """A smooth line through points (x, y) or (x, y, width)."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        count = max(2, int(np.hypot(*(p[i + 1] - p[i])[:2]) / step))
        t = np.linspace(0, 1, count, endpoint=False)[:, None]
        out.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2
                         + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return np.vstack([*out, p[-2][None]])


def noise(shape: tuple[int, int], size: float, seed: int) -> np.ndarray:
    """Soft noise, about -1 .. 1, with spots of the given size."""
    from scipy import ndimage
    values = ndimage.gaussian_filter(np.random.default_rng(seed).normal(size=shape), size, mode="wrap")
    return values / (np.abs(values).max() + 1e-9)


class Land:
    """The kinds of ground as one number a cell, and every named shape as a mask."""

    def __init__(self, data: dict[str, Any]):
        self.data, (self.wide, self.high) = data, data["size"]
        self.names = list(data["kinds"])
        self.kind = np.full((self.high, self.wide), self.names.index(data["base"]), np.uint8)
        self.masks: dict[str, np.ndarray] = {}
        self.fall = np.zeros((self.high, self.wide), bool)
        for number, shape in enumerate(data["land"], 1):
            self._put(shape, data.get("seed", 1) * 100 + number)

    def shape(self, shape: dict[str, Any], seed: int = 0) -> np.ndarray:
        from scipy import ndimage
        image = Image.new("L", (self.wide, self.high), 0)
        pen, smooth = ImageDraw.Draw(image), shape.get("smooth", True)
        if "line" in shape:
            points = curve(shape["line"]) if smooth and len(shape["line"]) > 1 else np.array(shape["line"], float)
            if points.shape[1] != 3:
                raise ValueError("a line of the land has points [x, y, width]")
            for (x0, y0, r0), (x1, y1, r1) in zip(points, [*points[1:], points[-1]]):
                pen.line([x0, y0, x1, y1], fill=255, width=max(1, round((r0 + r1) / 2)))
                if smooth:
                    pen.ellipse([x0 - r0 / 2, y0 - r0 / 2, x0 + r0 / 2, y0 + r0 / 2], fill=255)
        else:
            points = shape.get("area") or shape["below"]
            around = curve([*points, points[0]])[:, :2] if smooth else np.array(points, float)
            pen.polygon([tuple(point) for point in around], fill=255)
        mask = np.asarray(image) > 0
        if shape.get("rough"):                                                    # an uneven rim, never a ruler's line
            far = ndimage.distance_transform_edt(mask) - ndimage.distance_transform_edt(~mask)
            mask = far + noise(mask.shape, shape.get("size", 7), seed) * shape["rough"] > 0
        return mask

    def _put(self, shape: dict[str, Any], seed: int) -> None:
        mask, number = self.shape(shape, seed), self.names.index(shape["kind"])
        if "below" in shape:                                                      # the face below a rise: seen where the rise ends towards the viewer
            face = np.zeros_like(mask)
            tall = int(shape.get("high", 24))
            face[tall:] = mask[:-tall]
            self.masks[shape.get("name", "") + ".top"] = mask
            mask = face & ~mask
        elif shape.get("bank"):                                                   # a hollow: of its far side one sees the face, so many cells high
            tall, face = shape["bank"]
            if face not in self.names:
                raise ValueError(f"land: bank names the kind {face!r}, which is not there")
            low = np.zeros_like(mask)
            low[tall:] = mask[:-tall]
            self.kind[mask & ~low] = self.names.index(face)
            mask = mask & low
        self.kind[mask] = number
        if shape.get("fall"):
            self.fall |= mask
        if shape.get("name"):
            self.masks[shape["name"]] = mask

    def of(self, *names: str) -> np.ndarray:
        return np.isin(self.kind, [self.names.index(name) for name in names if name in self.names])

    def having(self, key: str, unless: Any = None) -> np.ndarray:
        return self.of(*(name for name, kind in self.data["kinds"].items() if kind.get(key, unless)))

    def colours(self) -> np.ndarray:
        return np.array([rgb(self.data["kinds"][name]["plan"]) for name in self.names], np.uint8)[self.kind]


def spots(wide: int, high: int) -> list[tuple[int, int, int]]:
    """Where the painted pieces of the land lie: (x, y, 0 = painted first or 1 = between finished ones)."""
    across, down = -(-(wide - OVER[0]) // (PIECE[0] - OVER[0])), -(-(high - OVER[1]) // (PIECE[1] - OVER[1]))
    return [(round(i * (wide - PIECE[0]) / max(1, across - 1)), round(j * (high - PIECE[1]) / max(1, down - 1)), (i + j) % 2) for j in range(down) for i in range(across)]


def piece_cells(image: Image.Image) -> np.ndarray:
    """A painted piece on the cells of the map: the middle of each cell, whatever size the painter chose."""
    pixels = np.asarray(image).astype(float)
    high, wide = pixels.shape[:2]
    rows = ((np.arange(PIECE[1]) + .5) * high / PIECE[1]).astype(int)
    columns = ((np.arange(PIECE[0]) + .5) * wide / PIECE[0]).astype(int)
    near = [pixels[np.clip(rows + y, 0, high - 1)][:, np.clip(columns + x, 0, wide - 1)] for y in (-1, 0) for x in (-1, 0)]
    return np.median(np.stack(near), 0)


# ------------------------------------------------------------------ what has to be painted
COLOUR_NAMES = {"black": (20, 20, 20), "dark grey": (80, 80, 80), "grey": (128, 128, 128), "light grey": (190, 190, 190), "white": (245, 245, 245), "red": (200, 40, 40),
                "orange": (235, 130, 40), "brown": (120, 75, 45), "tan": (215, 170, 115), "yellow": (240, 210, 60), "green": (90, 165, 70), "dark green": (45, 85, 50),
                "teal": (40, 140, 140), "sky blue": (120, 180, 230), "violet": (130, 80, 180), "pink": (235, 150, 180), "cream": (235, 225, 200)}


def colour_name(colour: Sequence[int]) -> str:
    own = pictures.oklab(np.array(colour, float))
    return min(COLOUR_NAMES, key=lambda name: float((((pictures.oklab(np.array(COLOUR_NAMES[name], float)) - own) * (.6, 1.7, 1.7)) ** 2).sum()))


def light_side(data: dict[str, Any]) -> str:
    x, y = data["light"]["sun"]["shadow"]
    return "above" if abs(x) < .2 else ("the upper " if y >= 0 else "the lower ") + ("left" if x > 0 else "right")


def nowhere(data: dict[str, Any]) -> str:
    without = data["manner"]["without"]
    return " " + scene_words.WITHOUT.format(without=without) if without else ""


def ground_words(data: dict[str, Any], kinds: Sequence[str], more: str) -> str:
    legend = "\n".join(f"- {'pure blue' if data['kinds'][name].get('liquid') else colour_name(rgb(data['kinds'][name]['plan']))} {rgb(data['kinds'][name]['plan'])}: "
                       f"{data['kinds'][name]['words']}" for name in kinds)
    return GROUND_WORDS.format(wide=PIECE[0] * PIECE_PX, high=PIECE[1] * PIECE_PX, legend=legend, grid=GRID_WORDS.format(px=PIECE_PX), view=VIEW_WORDS,
                               manner=data["manner"]["words"], without=nowhere(data), more=more)


def sheet_words(data: dict[str, Any], sheet: dict[str, Any]) -> tuple[str, str]:
    names, rows = listed(sheet["names"]), int(sheet.get("rows", 1))
    size = sheet.get("size", "1254x1254" if len(names) == 1 else "1672x940")
    wide, high = size.split("x")
    if sheet.get("key", "magenta") not in KEYS:
        raise ValueError(f"key is one of {', '.join(KEYS)}")
    key, note = KEYS[sheet.get("key", "magenta")]
    alone = "It is alone, complete and big in the middle of the picture; nothing is cut off." if len(names) == 1 else (
        f"These are {len(names)} single things in {rows} straight row{'s' if rows > 1 else ''}, each alone and complete, with empty space all round; none touches another or "
        "the edge of the picture. All are drawn at the same scale.")
    return size, THINGS_WORDS.format(wide=wide, high=high, what=sheet["what"].strip(), alone=alone, key=key, note=note, grid=SQUARES_WORDS.format(px=sheet.get("px", 5)),
                                     view=VIEW_WORDS, side=light_side(data), manner=data["manner"]["words"], without=nowhere(data))


def wanted(data: dict[str, Any]) -> list[tuple[str, Path]]:
    """Every painting of the map and the file it is expected in."""
    out = [(name, painting(data, name, sheet.get("painting"))) for name, sheet in data["sheets"].items()]
    if data.get("water"):
        out += [("water", painting(data, "water", data["water"].get("pattern")))]
        if data["water"].get("fall"):
            out += [("fall", painting(data, "fall", data["water"]["fall"].get("pattern")))]
    return out


def piece_name(data: dict[str, Any], x: int, y: int) -> str:
    return f"ground_{data['name']}_{x}_{y}"


def plan(map_file: Path, output_dir: Path) -> dict[str, Any]:
    """The plan of the land, and what can be painted now."""
    forge_core.require_modules(["scipy"])
    data = read_map(map_file)
    land, manner = Land(data), data["home"] / data["manner"]["picture"]
    if not manner.is_file():
        raise ValueError(f"manner: no picture {data['manner']['picture']}: first one picture of a place of this world, chosen by the user out of three or four manners")
    colours, warnings = land.colours(), []
    with forge_core.staged_output(output_dir, prefix=".top-plan-") as folder:
        todo, later = [], []

        def ask(name: str, words: str, size: str, references: Sequence[Path]) -> None:
            (folder / f"{name}.txt").write_text(words, encoding="utf-8", newline="\n")
            todo.append({"name": name, "prompt": f"{name}.txt", "size": size, "references": [path.as_posix() for path in references],
                         "outDir": (data["home"] / data.get("paintings", "gen") / name).as_posix()})
        pieces = [(x, y, turn, painting(data, piece_name(data, x, y))) for x, y, turn in spots(*data["size"])]
        done = [entry for entry in pieces if entry[3].is_file()]
        first = [entry for entry in pieces if entry[2] == 0]
        if not done:                                                              # the piece with the most kinds goes first: all others are painted after it
            now = [max(first, key=lambda p: len(np.unique(land.kind[p[1]:p[1] + PIECE[1], p[0]:p[0] + PIECE[0]])))]
        else:
            now = [entry for entry in first if not entry[3].is_file()] or [entry for entry in pieces if not entry[3].is_file()]
        seen = colours.copy()
        for x, y, _, file in done:
            seen[y:y + PIECE[1], x:x + PIECE[0]] = np.uint8(np.round(piece_cells(_open(file, piece_name(data, x, y)))))
        for x, y, turn, _ in now:
            name, there = piece_name(data, x, y), (slice(y, y + PIECE[1]), slice(x, x + PIECE[0]))
            sketch = (seen if turn else colours)[there]
            Image.fromarray(sketch).resize((PIECE[0] * PIECE_PX, PIECE[1] * PIECE_PX), Image.Resampling.NEAREST).save(folder / f"{name}_plan.png")
            kinds = [land.names[k] for k in np.unique(land.kind[there])]
            like = [min(done, key=lambda entry: (entry[0] - x) ** 2 + (entry[1] - y) ** 2)[3]] if done else []
            ask(name, ground_words(data, kinds, (GROUND_LIKE if like else "") + (GROUND_JOINS if turn else "")), f"{PIECE[0] * PIECE_PX}x{PIECE[1] * PIECE_PX}",
                [output_dir / f"{name}_plan.png", manner, *like])
        later += [piece_name(data, x, y) for x, y, _, file in pieces if not file.is_file() and not any((x, y) == entry[:2] for entry in now)]
        for name, file in wanted(data):
            if file.is_file():
                continue
            if name in data["sheets"]:
                sheet = data["sheets"][name]
                try:
                    size, words = sheet_words(data, sheet)
                except ValueError as error:
                    raise ValueError(f"sheets {name!r}: {error}") from None
                key = sheet.get("key", "magenta")
                if eaten := scene_words.clash(f"{sheet['what']} {data['manner']['words']}", key):
                    warnings.append(f"sheets {name!r}: its words or those of the manner name {', '.join(eaten)}, which the {key} ground would eat: take another \"key\"")
                like = [painting(data, other, data["sheets"].get(other, {}).get("painting")) for other in [sheet.get("like")] if other]
                if like and not like[0].is_file():
                    later.append(name)
                    continue
                ask(name, words + ("\nThe second attached picture shows things of the same world, already finished: take from it only how big the pixels are and how fine "
                                   "the details." if like else ""), size, [manner, *like])
            else:
                entry = data["water"] if name == "water" else data["water"]["fall"]
                seen_how = "seen by the camera described below" if name == "water" else "falling straight down, seen from the front"
                ask(name, PATTERN_WORDS.format(what=entry["what"].strip().rstrip("."), seen=seen_how, grid=GRID_WORDS.format(px=5),
                                               manner=data["manner"]["words"]) + ("\n" + VIEW_WORDS if name == "water" else ""), "1024x1024", [manner])
        Image.fromarray(colours).save(folder / "plan.png")
        _places(data, land, folder / "places.png")
        for shape_kind in {shape["kind"] for shape in data["land"]}:
            if not land.of(shape_kind).any():
                warnings.append(f"no cell of the map is {shape_kind!r}")
        forge_core.write_json(folder / "todo.json", {
            "schema": SCHEMA, "tool": TOOL, "map": forge_core.file_ref(map_file, output_dir.parent), "todo": todo, "later": later,
            "next": "route_media.py image --prompt-file PROMPT --size SIZE --reference FIRST --reference SECOND ... --out-dir OUTDIR for every entry of todo (several at the "
                    "same time), then plan again into a new folder until nothing is left. Look at every painting before you go on."})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "todo": [entry["name"] for entry in todo], "later": later, "warnings": warnings}


def _places(data: dict[str, Any], land: Land, target: Path) -> None:
    """The plan twice as big, with the names of what is put, the places and the pieces that are painted."""
    image = Image.fromarray(land.colours()).resize((land.wide * 2, land.high * 2), Image.Resampling.NEAREST)
    pen = ImageDraw.Draw(image)
    for x, y, _ in spots(land.wide, land.high):
        pen.rectangle([x * 2, y * 2, (x + PIECE[0]) * 2 - 1, (y + PIECE[1]) * 2 - 1], outline=(255, 255, 255))
    marks = [(entry[0], entry[1], entry[2], (30, 20, 20)) for entry in data["put"]] + [(f"[{name}]", x, y, (180, 0, 0)) for name, (x, y) in data["places"].items()]
    for name, x, y, colour in [*marks, ("[start]", *data["start"], (180, 0, 0))]:
        pen.ellipse([x * 2 - 3, y * 2 - 3, x * 2 + 3, y * 2 + 3], fill=colour)
        pen.text((x * 2 + 5, y * 2 - 6), name, fill=colour, stroke_width=1, stroke_fill=(255, 255, 255))
    for number, field in enumerate(data["fields"], 1):
        if isinstance(field.get("inside"), list):
            points = [(x * 2, y * 2) for x, y in field["inside"]]
            pen.polygon(points, outline=(60, 0, 90))
            pen.text(points[0], f"field {number}", fill=(60, 0, 90), stroke_width=1, stroke_fill=(255, 255, 255))
    image.save(target)


# ------------------------------------------------------------------ painted sheets -> single things on cells
def own_cell(pixels: np.ndarray, box: tuple[int, int, int, int], lo: float = 3.0, hi: float = 13.0) -> tuple[float, float]:
    """The size of the painter's own squares in px, and how sure that is (SURE and more is sure). Both axes are asked together, strip by strip,
    how alike their edges are to themselves one, two and three squares further on, and how unlike half way: a grid that drifts across the
    picture is still a grid in a strip."""
    top, bottom, left, right = box
    sizes = np.arange(lo, hi, .02)
    total, weight = np.zeros(len(sizes)), 0
    for axis, (a, b), (c, d) in ((1, (top, bottom), (left, right)), (0, (left, right), (top, bottom))):
        cuts = np.linspace(a, b, max(1, round((b - a) / 260)) + 1).astype(int)
        for start, stop in zip(cuts, cuts[1:]):
            edges = grid._detrend(grid.change_profile(pixels, axis, start, stop)[max(0, c - 2):d + 2])
            edges = np.clip(edges, 0, np.quantile(edges, .995))
            edges = (edges - edges.mean()) / (edges.std() + 1e-9)
            far = min(int(hi * 3) + 2, len(edges) - 2)
            alike = np.array([0.] + [float((edges[:-k] * edges[k:]).mean()) for k in range(1, far)])
            at = lambda times: np.interp(sizes * times, np.arange(len(alike)), alike)  # noqa: E731,B023
            total += (at(1) + at(2) + at(3) - at(.5) - at(1.5) - at(2.5)) * (stop - start)
            weight += stop - start
    best = int(total.argmax())
    return round(float(sizes[best]), 2), round(float(total[best] / max(weight, 1)), 2)


SURE, VERY_SURE = .3, .6
SIZES = .15                # so far a thing may be from the height the sheet names before the painting is read coarser


def _few(colours: np.ndarray, count: int, gap: float = 0) -> tuple[np.ndarray, np.ndarray]:
    """merge_palette for a whole sheet: pair by pair takes minutes there."""
    few = pictures.few_colours(np.asarray(colours, np.uint8).reshape(-1, 3).astype(float), count)
    palette, index = np.unique(few, axis=0, return_inverse=True)
    return palette.astype(np.uint8), index.reshape(-1)


def _key_share(rgb255: np.ndarray, key: np.ndarray) -> np.ndarray:
    """How much of the flat key colour is mixed into a colour: 0 none, 1 the key itself."""
    low = np.asarray(key, float) < 128
    values = rgb255.astype(float) / 255
    return values[..., ~low].min(-1) - values[..., low].max(-1)


def without_key(drawing: np.ndarray, key: np.ndarray) -> np.ndarray:
    """What the key colour did to a drawing: cells of the rim, and single tinged cells inside, take the colour of the darkest clean neighbour; loose bits go."""
    from scipy import ndimage
    drawing, square = drawing.copy(), np.ones((3, 3), bool)
    for _ in range(3):
        solid, share = drawing[..., 3] > 0, _key_share(drawing[..., :3], key)
        rim, tinged = solid & ~ndimage.binary_erosion(solid, square, border_value=0), solid & (share > .10)
        crowd = ndimage.uniform_filter(tinged.astype(float), 7) / np.maximum(ndimage.uniform_filter(solid.astype(float), 7), 1e-6)      # many together are meant: a pink flower
        bad = tinged & (rim | (share > .45) | (crowd < .3))
        if not bad.any():
            break
        light = pictures.oklab(drawing[..., :3])[..., 0]
        light = np.pad(np.where(solid & ~bad, light, np.inf), 1, constant_values=np.inf)
        rows, columns = np.nonzero(bad)
        near = np.stack([light[rows + 1 + dy, columns + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], -1)
        best = near.argmin(-1)
        dy, dx = best // 3 - 1, best % 3 - 1
        clean = np.isfinite(near.min(-1)) & (share[rows, columns] <= .8)
        new = np.zeros((len(rows), 4), np.uint8)
        new[clean] = drawing[(rows + dy)[clean], (columns + dx)[clean]]
        drawing[rows, columns] = new
    if (np.asarray(key) < 128).sum() == 1:                                             # magenta: thin tips keep a tinge; they take the clean neighbour of about their lightness
        solid = drawing[..., 3] > 0
        rim, values = solid & ~ndimage.binary_erosion(solid, square, border_value=0), drawing[..., :3].astype(int)
        tinge, light = rim & (np.minimum(values[..., 0], values[..., 2]) - values[..., 1] > 12), pictures.oklab(drawing[..., :3])[..., 0]
        rows, columns = np.nonzero(tinge)
        least, take = np.full(len(rows), np.inf), values[rows, columns]
        take[:, [0, 2]] = np.minimum(take[:, [0, 2]], take[:, 1:2] + 8)                               # without such a neighbour red and blue go down to what green allows
        for dy, dx in ((dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)):
            y, x = np.clip(rows + dy, 0, len(solid) - 1), np.clip(columns + dx, 0, solid.shape[1] - 1)
            far = np.where(solid[y, x] & ~tinge[y, x], np.abs(light[y, x] - light[rows, columns]), np.inf)
            better = far < least
            least[better], take[better] = far[better], values[y[better], x[better]]
        drawing[rows, columns, :3] = np.clip(take, 0, 255)
    label, count = ndimage.label(drawing[..., 3] > 0, square)
    if count > 1:
        drawing[np.isin(label, np.flatnonzero(np.bincount(label.ravel())[1:] < 6) + 1)] = 0
    return drawing


def at_pitch(pixels: np.ndarray, pitch: float, colours: int, key: np.ndarray) -> np.ndarray:
    """A painting whose own squares are finer than the cells of the game: every cell takes the colour that covers most of it."""
    rows, columns = pixels.shape[:2]
    solid = _key_share(pixels, key) < .22
    palette, index = _few(pixels[solid], colours)
    high, wide = int(rows / pitch), int(columns / pitch)
    y, x = np.arange(rows) / pitch, np.arange(columns) / pitch
    cell = (np.minimum(y.astype(int), high - 1)[:, None] * wide + np.minimum(x.astype(int), wide - 1)[None])
    near = 1.6 - 2 * np.maximum(np.abs(y % 1 - .5)[:, None], np.abs(x % 1 - .5)[None])               # the middle of a cell counts more
    votes = np.zeros((high * wide, len(palette)))
    np.add.at(votes, (cell[solid], index), near[solid])
    there = votes.sum(1) > np.bincount(cell.ravel(), near.ravel(), high * wide) * .5
    out = np.zeros((high * wide, 4), np.uint8)
    out[there, :3], out[there, 3] = palette[votes[there].argmax(1)], 255
    return out.reshape(high, wide, 4)


def read_sheet(job: dict[str, Any]) -> dict[str, Any]:
    """One painted sheet -> its things as drawings of whole cells, in reading order."""
    pixels = np.asarray(_open(Path(job["file"]), f"sheets {job['name']!r}"))
    values, names, warnings = pixels.astype(np.float32), job["names"], []
    key = np.round(grid.measure_key(values))
    if _key_share(key[None], np.array(KEYS_RGB[job["key"]]))[0] < .55:
        raise ValueError(f"sheets {job['name']!r}: its ground is {tuple(int(v) for v in key)}, not {job['key']}: paint it again, or give the sheet the right \"key\"")
    painted = _key_share(values, np.array(KEYS_RGB[job["key"]])) < .5
    if painted.sum() < 100:
        raise ValueError(f"sheets {job['name']!r}: nothing is painted on the ground")
    rows, columns = np.flatnonzero(painted.any(1)), np.flatnonzero(painted.any(0))
    cell, sure = own_cell(values, (rows[0], rows[-1] + 1, columns[0], columns[-1] + 1))
    ground = np.array(KEYS_RGB[job["key"]])
    if job["pitch"]:
        drawing, used = at_pitch(pixels, job["pitch"], job["colors"], ground), job["pitch"]
    else:
        used = job["cell"] or (cell if sure >= SURE else job["px"])
        if not job["cell"] and SURE <= sure < VERY_SURE and not .7 < cell / job["px"] < 1.45:
            warnings.append(f"{job['name']}: the painter's squares look like {cell} px, not very sure, and {job['px']} were asked: look at the overview, and give the sheet \"cell\" "
                            "(px of one square) if a thing looks torn or half as fine as it should")
        if not job["cell"] and sure < SURE:
            warnings.append(f"{job['name']}: how big the painter's squares are is not sure ({cell} px?), {job['px']} px as asked are taken: look at the overview, and give the "
                            "sheet \"cell\" (px of one square) if its lines look broken")
        try:
            drawing = grid.snap_picture(pixels, colors=job["colors"], period=float(used), merge=_few)["sprite"]
        except ValueError as error:
            raise ValueError(f"sheets {job['name']!r}: {error}") from None
    alone = lambda sheet: [sheet] if len(names) == 1 else pictures.single_objects(sheet, job["rows"], 12)  # noqa: E731
    drawing = without_key(drawing, ground)
    found = alone(drawing)
    if job["high"] and len(found) == len(names):
        size = lambda name, parts: np.ptp(np.flatnonzero(parts[names.index(name)][..., 3].any(1))) + 1  # noqa: E731
        times = float(np.median([size(name, found) / high for name, high in job["high"].items()]))
        if times < 1 - SIZES:
            warnings.append(f"{job['name']}: painted {1 / times:.1f} times too small for the heights in \"high\"; coarser can be read, finer cannot: paint it again, larger or on two sheets")
        elif times > 1 + SIZES:                                                                      # painters fill the picture: the same painting in fewer, larger cells
            coarser = without_key(at_pitch(pixels, used * times, job["colors"], ground), ground)
            if len(alone(coarser)) == len(names):
                drawing, used, found = coarser, used * times, alone(coarser)
            else:
                warnings.append(f"{job['name']}: {times:.1f} times larger than \"high\" says, and read that much coarser its things run into each other: paint it again, with more room")
    if len(found) != len(names):
        warnings.append(f"{job['name']}: {len(names)} names, but {len(found)} things stand alone in the painting: things that touch are one, a thing in two parts is two; look at "
                        "the overview, then change \"names\" (\"-\" leaves one out) or paint the sheet again")
    out = {}
    for name, thing in zip([*names, *(f"{job['name']}_more{k}" for k in range(len(found) - len(names)))], found):
        solid = thing[..., 3] > 0
        if name == "-" or not solid.any():
            continue
        rows, columns = np.flatnonzero(solid.any(1)), np.flatnonzero(solid.any(0))
        out[name] = thing[rows[0]:rows[-1] + 1, columns[0]:columns[-1] + 1]
    return {"name": job["name"], "cell": round(float(used), 2), "found": [cell, sure], "things": out, "warnings": warnings}


KEYS_RGB = pictures.KEYS


def things(map_files: Sequence[Path], output_dir: Path, *, only: Sequence[str] = (), workers: int = 0) -> dict[str, Any]:
    """All painted sheets of the maps -> NAME.png for every thing, one pixel a cell."""
    forge_core.require_modules(["scipy"])
    began, jobs, missing, warnings = time.monotonic(), {}, [], []
    for file in map_files:
        data = read_map(file)
        for name, sheet in data["sheets"].items():
            source, names = painting(data, name, sheet.get("painting")), listed(sheet["names"])
            if only and name not in only:
                continue
            if not source.is_file():
                missing.append(name)
                continue
            job = {"name": name, "file": str(source), "names": names, "rows": int(sheet.get("rows", 1)), "px": float(sheet.get("px", 5)), "key": sheet.get("key", "magenta"),
                   "colors": int(sheet.get("colors", min(110, 44 + 4 * len(names)))), "cell": sheet.get("cell"), "pitch": sheet.get("pitch"), "high": sheet.get("high") or {}}
            if job["pitch"] and job["high"]:
                raise ValueError(f"sheets {name!r}: either pitch (px of a cell) or high (how many cells a thing is high)")
            if not set(job["high"]) <= set(names):
                raise ValueError(f"sheets {name!r}: high names {', '.join(sorted(set(job['high']) - set(names)))}, but the sheet has {', '.join(names)}")
            if jobs.setdefault(name, job) != job:
                raise ValueError(f"sheets {name!r} is not the same in all maps: call one of them something else")
    if not jobs:
        raise ValueError("no sheet is painted yet: plan says what to paint" if missing else "the map has no such sheet")
    if missing:
        warnings.append(f"not painted yet: {', '.join(dict.fromkeys(missing))}")
    with forge_core.worker_pool(min(len(jobs), workers or 8)) as pool:
        sheets = list(pool.map(read_sheet, jobs.values()))
    all_things = {name: (thing, sheet["name"]) for sheet in sheets for name, thing in sheet["things"].items()}
    if not all_things:
        raise ValueError("the sheets show nothing")
    with forge_core.staged_output(output_dir, prefix=".top-things-") as folder:
        for name, (thing, _) in all_things.items():
            Image.fromarray(thing).save(folder / f"{name}.png")
        _overview({name: thing for name, (thing, _) in all_things.items()}, folder / "overview.png", read_map(map_files[0]))
        warnings += [text for sheet in sheets for text in sheet["warnings"]]
        forge_core.write_json(folder / "things.json", {
            "schema": SCHEMA, "tool": TOOL, "things": {name: {"size": [thing.shape[1], thing.shape[0]], "sheet": sheet} for name, (thing, sheet) in all_things.items()},
            "sheets": {sheet["name"]: {"painting": forge_core.file_ref(Path(jobs[sheet["name"]]["file"]), output_dir.parent), "cell": sheet["cell"], "found": sheet["found"]}
                       for sheet in sheets},
            "qa": {"status": "warn" if warnings else "pass", "warnings": warnings,
                   "notProven": ["That every thing is whole, as big as it should be beside the hero and not smeared: look at overview.png."]}})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "things": len(all_things), "overview": "overview.png", "warnings": warnings,
            "seconds": round(time.monotonic() - began, 1)}


def _overview(all_things: dict[str, np.ndarray], target: Path, data: dict[str, Any]) -> None:
    """Every thing twice as big with its name and its size, beside the hero (or a bar as high as one would be)."""
    hero = np.zeros((56, 14, 4), np.uint8)
    hero[:] = (70, 70, 80, 255)
    if "hero" in data["figures"]:
        try:
            hero = next(iter(figure_drawings(data, "hero")[0].values()))[0]
        except ValueError:
            pass                                                                                    # not made yet
    parts = {"(the hero)": hero, **all_things}
    places, (wide, high) = hd2d_page.shelves([(max(thing.shape[1] * 2, 96), thing.shape[0] * 2 + 16) for thing in parts.values()], 1500, 6)
    page = Image.new("RGB", (wide, high), (196, 200, 190))
    pen = ImageDraw.Draw(page)
    for (name, thing), (x, y) in zip(parts.items(), places):
        big = Image.fromarray(thing).resize((thing.shape[1] * 2, thing.shape[0] * 2), Image.Resampling.NEAREST)
        page.paste(big, (x, y), big)
        pen.text((x, y + big.height + 2), f"{name} {thing.shape[1]}x{thing.shape[0]}", fill=(30, 30, 30))
    page.save(target)


# ------------------------------------------------------------------ the painted pieces of land -> one ground
def seam(cost: np.ndarray) -> np.ndarray:
    """The cheapest way from top to bottom: for every row the column where the new piece begins."""
    total, (rows, _) = cost.copy(), cost.shape
    for y in range(1, rows):
        above = np.pad(total[y - 1], 1, constant_values=1e9)
        total[y] += np.minimum(np.minimum(above[:-2], above[1:-1]), above[2:])
    at = np.zeros(rows, int)
    at[-1] = total[-1].argmin()
    for y in range(rows - 2, -1, -1):
        low = max(0, at[y + 1] - 1)
        at[y] = low + total[y, low:at[y + 1] + 2].argmin()
    return at


FLAT = .04                 # OKLab lightness between the darkest and the lightest tenth: less is no texture


def join(land: Land, pieces: Sequence[tuple[int, int, np.ndarray]], colours: int = MOST_COLOURS) -> np.ndarray:
    """All pieces in one tone and without seams. The same ground gets the same tone everywhere, a base with a texture also the same spread; a base
    of one flat colour keeps it (what lies on it would turn black). What is liquid is where the painter left it blue, not where the plan had it:
    the bank belongs to the painting."""
    out, have, base = np.zeros((land.high, land.wide, 3)), np.zeros((land.high, land.wide), bool), land.names.index(land.data["base"])
    lab, wet = [pictures.oklab(cells) for _, _, cells in pieces], np.zeros((land.high, land.wide), bool)
    blue = [blue_of(np.uint8(cells)) if land.having("liquid").any() else np.zeros(PIECE[::-1], bool) for _, _, cells in pieces]
    parts = []
    for (x, y, _), values, own in zip(pieces, lab, blue):
        kind = np.where(own, 255, land.kind[y:y + PIECE[1], x:x + PIECE[0]])
        parts.append({int(k): values[kind == k] for k in np.unique(kind) if (kind == k).sum() > (400 if k == base else 1200)})
    wide = {k: np.mean([np.ptp(np.percentile(part[k][:, 0], (10, 90))) for part in parts if k in part]) for k in {k for part in parts for k in part}}
    flat = {k for k, value in wide.items() if value < FLAT}                                                     # one colour: its commonest cell is its tone
    tone = [{k: ((np.median if k in flat else np.mean)(values, 0), values.std(0) + 1e-6) for k, values in part.items()} for part in parts]
    middle = {k: tuple(np.mean([own[k][n] for own in tone if k in own], 0) for n in (0, 1)) for k in wide}
    for (x, y, _), values, own, liquid in zip(pieces, lab, tone, blue):
        kind, values, there = np.where(liquid, 255, land.kind[y:y + PIECE[1], x:x + PIECE[0]]), values.copy(), (slice(y, y + PIECE[1]), slice(x, x + PIECE[0]))
        shift = middle[base][0] - own[base][0] if base in own else np.zeros(3)
        for k in np.unique(kind):
            on = kind == k
            if k in own and k in flat:
                values[on] += middle[k][0] - own[k][0]
            elif k == base and k in own:
                values[on] = (values[on] - own[k][0]) * (1 + (middle[k][1] / own[k][1] - 1) * .7) + own[k][0] + shift * .85
            else:
                values[on] += (middle[k][0] - own[k][0]) * .5 if k in own else shift * .4
        cells, old, take = np.clip(pictures.from_oklab(values), 0, 255), have[there], np.ones(PIECE[::-1], bool)
        if old.any():
            cost = np.sqrt(((pictures.oklab(out[there]) - values) ** 2).sum(-1))
            cost[~old] = 0
            left, above = (int(old[-1].sum()) if old[-1, 0] else 0), (int(old[:, -1].sum()) if old[0, -1] else 0)
            if left > 3:
                take &= np.arange(PIECE[0])[None] >= seam(cost[:, :left])[:, None]
            if above > 3:
                take &= np.arange(PIECE[1])[:, None] >= seam(cost[:above].T)[None]
        new = take | ~old
        out[there][new], wet[there][new] = cells[new], liquid[new]
        have[there] = True
    out[~wet] = pictures.few_colours(out[~wet], colours)
    out[wet] = WATER
    return np.uint8(out.round())


def ground(map_file: Path, output_dir: Path) -> dict[str, Any]:
    forge_core.require_modules(["scipy"])
    from scipy import ndimage
    data, began, warnings = read_map(map_file), time.monotonic(), []
    land = Land(data)
    files = [(x, y, painting(data, piece_name(data, x, y))) for x, y, _ in spots(*data["size"])]
    missing = [piece_name(data, x, y) for x, y, file in files if not file.is_file()]
    if missing:
        raise ValueError(f"not painted yet: {', '.join(missing)} (plan writes the words)")
    pieces = []
    for x, y, file in files:
        image = _open(file, piece_name(data, x, y))
        if abs(image.width / image.height / (PIECE[0] / PIECE[1]) - 1) > .03:
            raise ValueError(f"{piece_name(data, x, y)} is {image.width}x{image.height}: it must have the shape of its plan ({PIECE[0] * PIECE_PX}x{PIECE[1] * PIECE_PX})")
        cells = piece_cells(image)
        wet, blue = land.having("liquid")[y:y + PIECE[1], x:x + PIECE[0]], _key_share(cells, np.array(WATER)) > .4
        if wet.sum() > 400 and (wet & blue).sum() < .85 * (wet | blue).sum():
            warnings.append(f"{piece_name(data, x, y)}: what should stay pure blue does not lie where the plan has it, or something is painted on it: look at compare.png, paint it again")
        flat = (ndimage.maximum_filter(cells.astype(int), (5, 5, 1)) - ndimage.minimum_filter(cells.astype(int), (5, 5, 1))).max(-1) <= 6
        for number, kind in enumerate(land.names):
            if not data["kinds"][kind].get("liquid") and (land.kind[y:y + PIECE[1], x:x + PIECE[0]] == number).any():
                rows, columns = np.nonzero(flat & (np.abs(cells.astype(int) - rgb(data["kinds"][kind]["plan"])).max(-1) <= 10))
                if len(rows) > 60:
                    warnings.append(f"{piece_name(data, x, y)}: round {round(float(np.median(columns))) + x}, {round(float(np.median(rows))) + y} it still has the flat colour that stands for "
                                    f"{kind!r} on the plan: paint it again, unless this ground is to look like that")
        pieces.append((x, y, cells))
    whole = join(land, pieces, int(data.get("colors", MOST_COLOURS)))
    with forge_core.staged_output(output_dir, prefix=".top-ground-") as folder:
        Image.fromarray(whole).save(folder / "ground.png")
        borders = np.zeros(land.kind.shape, bool)
        borders[:, 1:] |= land.kind[:, 1:] != land.kind[:, :-1]
        borders[1:] |= land.kind[1:] != land.kind[:-1]
        shown = whole.copy()
        shown[borders] = (255, 0, 255)
        Image.fromarray(shown).save(folder / "compare.png")
        forge_core.write_json(folder / "ground.json", {"schema": SCHEMA, "tool": TOOL, "map": forge_core.file_ref(map_file, output_dir.parent), "size": data["size"],
                                                       "pieces": [forge_core.file_ref(file, output_dir.parent) for _, _, file in files],
                                                       "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": GROUND_NOT_PROVEN}})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "size": data["size"], "pieces": len(pieces), "warnings": warnings,
            "seconds": round(time.monotonic() - began, 1)}


# ------------------------------------------------------------------ what every thing is
def _base_column(solid: np.ndarray, foot: int) -> float:
    """The middle of what touches the ground: a trunk, a stem, two feet."""
    row = len(solid) - foot
    columns = np.flatnonzero(solid[max(0, row - 5):row + 1].any(0))
    return float(columns[0] + columns[-1] + 1) / 2 if len(columns) else solid.shape[1] / 2


def settled(data: dict[str, Any], name: str, drawing: np.ndarray) -> dict[str, Any]:
    """What the map says about a thing (all patterns that fit, later ones win), and what its drawing tells where the map says nothing."""
    how: dict[str, Any] = {}
    for pattern, more in data["things"].items():
        if fnmatch.fnmatchcase(name, pattern):
            how.update(more)
    solid, kind = drawing[..., 3] > 0, how.setdefault("kind", "still")
    high, wide = solid.shape
    how.setdefault("foot", {"still": min(6, round(.10 * high)), "tree": min(10, round(.06 * high)), "tuft": min(2, high // 4), "bush": min(5, round(.15 * high)), "wheel": high // 2}.get(kind, 0))
    how.setdefault("ax", _base_column(solid, how["foot"]) if kind in ("tree", "tuft") else wide / 2)
    how.setdefault("bend", {"tree": 2.4, "bush": 1.2, "tuft": round(1 + .16 * high, 1), "cloth": 5, "wheel": 1}.get(kind, 0))
    how.setdefault("nod", {"tree": 1.3, "bush": 1.2}.get(kind, 0))
    how.setdefault("clump", {"tree": 3.8, "bush": 2.4}.get(kind, 4))
    how.setdefault("shade", kind not in ("flat", "float", "cloth", "boat") and not (kind == "tuft" and high < 18))
    if "stops" not in how and "box" not in how:
        if kind == "still" and how.get("deep"):
            how["box"] = [round(.46 * wide), round(.46 * how["deep"])]
        elif kind in ("still", "tree", "bush", "boat"):
            row = high - how["foot"]
            broad = np.flatnonzero(solid[max(0, row - max(4, high // 5)):].any(0))
            across = (broad[-1] - broad[0] + 1) / 2 if len(broad) else wide / 2
            how["stops"] = [round(min(across, .2 * wide) + 3 if kind == "tree" else .85 * across + 1), 4 if kind == "tree" else max(3, min(9, how["foot"] + 2))]
    return how


def leaves(drawing: np.ndarray, how: dict[str, Any]) -> np.ndarray:
    """The cells of a crown that move in the wind: those near the named colours; without any, the colours that belong to the crown and not to the trunk."""
    from scipy import ndimage
    solid = drawing[..., 3] > 0
    high, wide = solid.shape
    if how.get("leaves"):
        named = np.array([rgb(colour, "leaves") for colour in how["leaves"]], float)
        leaf = solid & (np.sqrt(((pictures.oklab(drawing[..., :3])[..., None, :] - pictures.oklab(named)) ** 2).sum(-1)).min(-1) < .09)
    elif how["kind"] == "bush":
        leaf = solid
    else:
        code = drawing[..., :3].astype(int) @ (65536, 256, 1)
        _, index = np.unique(code, return_inverse=True)
        index = index.reshape(code.shape)
        crown, trunk = solid.copy(), solid.copy()
        crown[int(.62 * high):] = False
        trunk[:int(.78 * high)] = False
        trunk[:, :max(0, int(how["ax"] - .14 * wide))] = trunk[:, int(how["ax"] + .14 * wide) + 1:] = False
        count = lambda where: np.bincount(index[where], minlength=index.max() + 1) / max(1, where.sum())  # noqa: E731
        leaf = (count(crown) > .8 * count(trunk))[index] & solid
    leaf = ndimage.binary_closing(np.pad(leaf, 3), np.ones((3, 3)), iterations=2)[3:-3, 3:-3] & solid
    label, _ = ndimage.label(leaf)
    size = np.bincount(label.ravel())
    return leaf & (size[label] > min(60, .03 * solid.sum()))


def _one_cushion(basin: np.ndarray, soft: np.ndarray, share: float) -> np.ndarray:
    """Basins without a dark gap between them are one cushion: joined when the way from one top to the other hardly gets darker."""
    from scipy import ndimage
    top = {i: soft[box][basin[box] == i].max() for i, box in enumerate(ndimage.find_objects(basin), 1) if box is not None}
    best: dict[tuple[int, int], float] = {}
    for a, b, low in ((basin[:, :-1], basin[:, 1:], np.minimum(soft[:, :-1], soft[:, 1:])), (basin[:-1], basin[1:], np.minimum(soft[:-1], soft[1:]))):
        beside = (a != b) & (a > 0) & (b > 0)
        for i, j, v in zip(a[beside], b[beside], low[beside]):
            pair = (min(i, j), max(i, j))
            best[pair] = max(best.get(pair, 0), v)
    up, size = {i: i for i in top}, np.bincount(basin.ravel(), minlength=max(top, default=0) + 1).astype(float)

    def root(i: int) -> int:
        while up[i] != i:
            i = up[i]
        return i
    for (i, j), v in sorted(best.items(), key=lambda item: -item[1]):
        a, b = root(i), root(j)
        if a != b and v > share * min(top[a], top[b]) and size[a] + size[b] < 900:
            up[b], top[a] = a, max(top[a], top[b])
            size[a] += size[b]
    to = np.zeros(max(int(basin.max()), 0) + 1, int)
    for i in up:
        to[i] = root(i)
    return to[basin]


def clumps(light: np.ndarray, inside: np.ndarray, size: float, gap: float, share: float = 0) -> np.ndarray:
    """Cushions of leaves, tufts of grass: basins round the light spots -> the number of its clump for every cell, 0 = the dark between."""
    from scipy import ndimage
    if not inside.any():
        return np.zeros(light.shape, int)
    soft = ndimage.gaussian_filter(light * inside, size) / (ndimage.gaussian_filter(inside.astype(float), size) + 1e-6)
    low = min(.3, float(np.quantile(soft[inside], .3)))
    peak = (soft == ndimage.maximum_filter(soft, int(size * 3) | 1)) & inside & (soft >= low)
    mark, _ = ndimage.label(peak, np.ones((3, 3)))
    level = np.uint8(np.clip((1 - soft / (soft.max() + 1e-6)) * 255, 0, 255))
    level[~inside] = 255
    mark[~inside & (mark == 0)] = -1
    basin = ndimage.watershed_ift(level, mark.astype(np.int32))
    basin[(basin < 1) | ~inside] = 0
    if share:
        basin = _one_cushion(basin, soft, share)
    basin[light < soft - gap] = 0
    return basin


def moving(drawing: np.ndarray, how: dict[str, Any]) -> np.ndarray:
    """R = 255 where a cell moves with its clump, G = the clump's own time, B = 255 well inside the outline (behind it there is more of the thing)."""
    from scipy import ndimage
    solid = drawing[..., 3] > 0
    out = np.zeros((*solid.shape, 3), np.uint8)
    out[..., 2] = 255 * ndimage.binary_erosion(solid, np.ones((3, 3)), iterations=2, border_value=0)
    if how["kind"] in ("tree", "bush"):
        number = clumps(pictures.oklab(drawing[..., :3])[..., 0], leaves(drawing, how), how["clump"] * .62, .07, .955)
        times = np.random.default_rng(3).integers(8, 250, number.max() + 1)
        out[..., 0], out[..., 1] = 255 * (number > 0), np.where(number > 0, times[number], 0)
    return out


def shining(drawing: np.ndarray, how: dict[str, Any]) -> np.ndarray:
    """What is light itself: the cells near the colours named in "glow", inside the boxes of "glowIn" when there are any. Boxes alone: what is
    clearly brighter than the rest of its box, so the panes of a window and not their bars."""
    solid, glow = drawing[..., 3] > 0, np.zeros(drawing.shape[:2], np.uint8)
    if how.get("glow"):
        glow = pictures.glowing_cells(drawing, how["glow"], .07, 3)
    if not how.get("glowIn"):
        return glow
    inside, light = np.zeros(solid.shape, bool), pictures.oklab(drawing[..., :3])[..., 0]
    for left, top, right, bottom in how["glowIn"]:
        box = (slice(top, bottom), slice(left, right))
        inside[box] = True
        if not how.get("glow") and solid[box].any():
            known, best = light[box][solid[box]], (-1.0, 0.0)
            for cut in np.linspace(known.min(), known.max(), 24)[1:-1]:                # the cut that parts bright from dark best
                above = known > cut
                if above.any() and not above.all():
                    best = max(best, (float(above.mean() * (1 - above.mean()) * (known[above].mean() - known[~above].mean()) ** 2), float(cut)))
            shines = solid[box] & (light[box] > best[1])
            glow[box] = np.maximum(glow[box], np.where(shines, 255 * (.35 + .65 * (drawing[box][..., :3].max(-1) / 255) ** 2), 0).round().astype(np.uint8))
    return np.where(inside, glow, 0).astype(np.uint8)


def footprint(drawing: np.ndarray, how: dict[str, Any], sun: Sequence[float]) -> tuple[np.ndarray, int, int]:
    """Where the thing shades the ground, and how high it is that does so. -> the stamp and its corner, counted from the thing's own foot."""
    from scipy import ndimage
    solid = drawing[..., 3] > 0
    rows, columns = np.nonzero(solid)
    up = len(solid) - how["foot"] - rows
    rows, columns, up = rows[up > 0], columns[up > 0], up[up > 0]
    if not len(up) or not how["shade"] or how["kind"] == "flat":
        return np.zeros((1, 1), np.uint8), 0, 0
    if how.get("deep"):                                                                # a house: a block that goes back from its front
        back, front = np.full(len(up), int(how["deep"])), np.zeros(len(up), int)
    else:                                                                              # everything else is about as deep as it is thick
        thick = ndimage.distance_transform_edt(np.pad(solid, 1))[1:-1, 1:-1][rows, columns]
        half = np.minimum(thick * how.get("round", .8), how.get("thick", 34))
        back, front = np.ceil(half).astype(int), np.floor(half * .7).astype(int)
    xs, ys, zs = [], [], []
    for deep in range(-int(back.max()), int(front.max()) + 1):
        on = (deep >= -back) & (deep <= front)
        xs.append(np.round(columns[on] - how["ax"] + up[on] * sun[0]))
        ys.append(np.round(deep + up[on] * sun[1]))
        zs.append(up[on])
    x, y, z = np.concatenate(xs).astype(int), np.concatenate(ys).astype(int), np.concatenate(zs)
    out = np.zeros((y.max() - y.min() + 1, x.max() - x.min() + 1), np.uint8)
    np.maximum.at(out, (y - y.min(), x - x.min()), np.clip(z, 1, 250).astype(np.uint8))
    return np.where(out == 0, ndimage.grey_closing(out, (3, 3)), out), int(x.min()), int(y.min())


# ------------------------------------------------------------------ figures
def _frames(data: dict[str, Any], what: str, source: Any) -> tuple[list[tuple[np.ndarray, float, int]], list[int]]:
    """The drawings of one walk or stand, each with the column and the row of its foot, and how long each is seen (ms)."""
    ms: list[int] = []
    anchor = None
    if isinstance(source, dict):
        source, anchor, ms = source["files"], source["anchor"], source["ms"]
    paths = [data["home"] / one for one in ([source] if isinstance(source, str) else source)]
    if len(paths) == 1 and paths[0].is_dir():
        if not (paths[0] / "motion.json").is_file():
            raise ValueError(f"{what}: no motion.json in {source} (pixel_motion.py finish, walk4 or breath writes such a folder)")
        motion = forge_core.read_json(paths[0] / "motion.json", strict=True)
        anchor, ms = motion["anchor"], [int(value) for value in motion["durationsMs"]]
        paths = sorted((paths[0] / "clean").rglob("*.png"),            # numbers by value: frame_1000 after frame_999
                       key=lambda path: [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.as_posix())])
    frames = []
    for path in paths:
        try:
            with Image.open(path) as opened:
                drawing = np.array(opened.convert("RGBA"))
        except OSError as error:
            raise ValueError(f"{what}: cannot read {path} ({error})") from None
        drawing[drawing[..., 3] < 128] = 0
        drawing[drawing[..., 3] > 0, 3] = 255
        solid = drawing[..., 3] > 0
        if not solid.any():
            raise ValueError(f"{what}: {path.name} is empty")
        if anchor:
            frames.append((drawing, float(anchor[0]), len(drawing) - round(anchor[1])))
        else:
            low = np.flatnonzero(solid.any(1))[-1]
            frames.append((drawing, _base_column(solid[:low + 1], 1), len(drawing) - int(low)))
    if not frames:
        raise ValueError(f"{what}: no drawings")
    return frames, ms if len(ms) == len(frames) else [600 if "stand" in what else 125] * len(frames)


LOOKS = ("front", "back", "left", "right", "front_left", "front_right", "back_left", "back_right")
FACES = ("front", "back", "side", "front_side", "back_side")                                # "side" and the two slanting ones look right (sideLooks), mirrored they look left
OF_SET = {"front": "s", "front_side": "se", "side": "e", "back_side": "ne", "back": "n"}
OF_SET_LEFT = {"front_side_left": "sw", "side_left": "w", "back_side_left": "nw"}


def _ways_of(data: dict[str, Any], name: str, folder: str, speed: float | None = None) -> dict[str, Any]:
    """Stand, walk and speed of a figure that eight_ways.py of generate2dsprite joined, as this file writes them. With a speed of
    the map's own the drawings follow each other faster or slower, so that the feet still do not slide."""
    home = data["home"] / folder
    try:
        made = forge_core.read_json(home / "set.json", strict=True)
        moves, sides = made["moves"], dict(OF_SET if made.get("mirrored", True) else {**OF_SET, **OF_SET_LEFT})
        out = {action: {face: {"files": [f"{folder}/frames/{action}_{side}_{k}.png" for k in range(moves[action]["columns"])], "anchor": made["anchor"],
                               "ms": [round(t * 1000 / 60) for t in moves[action]["ticks"]]} for face, side in sides.items()} for action in ("stand", "walk") if action in moves}
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise ValueError(f"figures {name!r}: {folder} is no folder of eight_ways.py join ({type(error).__name__} {error})") from None
    if "walk" in moves and moves["walk"].get("step"):
        own = moves["walk"]["step"] * 60 * len(moves["walk"]["ticks"]) / sum(moves["walk"]["ticks"])
        out["speed"] = speed or own
        for face in sides:
            out["walk"][face]["ms"] = [max(17, round(t * 1000 / 60 * own / out["speed"])) for t in moves["walk"]["ticks"]]
        steps = sorted({at for event, at in moves["walk"].get("events", {}).items() if event.startswith("step")})
        out["feet"] = {face: steps for face in sides} if steps else {}
    return out


def figure_drawings(data: dict[str, Any], name: str) -> tuple[dict[str, tuple[np.ndarray, float, int]], dict[str, Any]]:
    how, drawings = data["figures"][name], {}
    if how.get("set"):
        how = {**_ways_of(data, name, how["set"], how.get("speed")), **{key: value for key, value in how.items() if key != "set"}}
    record: dict[str, Any] = {"speed": float(how.get("speed", 90)), "sideLooks": how.get("sideLooks", "right"), "walk": {}, "stand": {}}
    for action in ("walk", "stand"):
        ways = how.get(action, {})
        for side, source in (ways if isinstance(ways, dict) else {"front": ways}).items():
            if side not in FACES and side not in OF_SET_LEFT:
                raise ValueError(f"figures {name!r}: {action} has {', '.join(FACES)} (and _left for a side with drawings of its own), not {side!r}")
            frames, ms = _frames(data, f"figures {name!r} {action} {side}", source)
            drawings.update({f"{name}.{action}_{side}.{k}": frame for k, frame in enumerate(frames)})
            record[action][side] = {"ms": ms, "feet": how.get("feet", {}).get(side) or [0, len(frames) // 2]}
    if not drawings:
        raise ValueError(f"figures {name!r}: needs walk or stand: {{\"front\": FOLDER, \"back\": FOLDER, \"side\": FOLDER}}, or set: a folder of eight_ways.py join")
    return drawings, record


# ------------------------------------------------------------------ what stands where
class Stock(dict):
    """Every drawing by its name -> (its cells, what it is)."""

    def add(self, name: str, drawing: np.ndarray, how: dict[str, Any]) -> None:
        if name in self and not (self[name][0].shape == drawing.shape and (self[name][0] == drawing).all()):
            raise ValueError(f"{name!r} is another drawing in another map: call one of them something else")
        if name in self and self[name][1] != how:
            raise ValueError(f"{name!r} has other settings in another map: a thing is the same on all maps of a game (what they share belongs into their kit)")
        self.setdefault(name, (drawing, how))


def stock_of(data: dict[str, Any], folder: Path) -> tuple[Stock, list[str]]:
    """The things of one map as `things` read them; and the names of those that are not there."""
    stock, missing = Stock(), []
    files = {name: folder / f"{name}.png" for name in sheet_names(data) if name != "-"}
    files.update({name: data["home"] / how["file"] for name, how in data["things"].items() if how.get("file")})
    for name, file in files.items():
        if not file.is_file():
            missing.append(name)
            continue
        with Image.open(file) as opened:
            drawing = np.array(opened.convert("RGBA"))
        drawing[drawing[..., 3] < 128] = 0
        drawing[drawing[..., 3] > 0, 3] = 255
        how = settled(data, name, drawing)
        stock.add(name, drawing, how)
        if how.get("front"):                                                           # a railing: the lowest rows stand in front of whoever is on the bridge
            rows, foot = how["front"]
            only = {key: value for key, value in how.items() if key not in ("deck", "box", "wet", "front")}
            stock.add(name + ".front", drawing[len(drawing) - rows:], {**only, "kind": "still", "foot": foot, "shade": False, "stops": False})
    return stock, missing


def region(data: dict[str, Any], land: Land, value: Any) -> np.ndarray:
    """A polygon, or names of shapes of the land and of kinds of ground -> its cells."""
    if isinstance(value, list) and value and isinstance(value[0], list):
        return land.shape({"area": value, "smooth": False})
    out = np.zeros(land.kind.shape, bool)
    for name in value.split() if isinstance(value, str) else value:
        if name not in land.masks and name not in land.names:
            raise ValueError(f"no shape of the land and no kind of ground is called {name!r}")
        out |= land.masks[name] if name in land.masks else land.of(name)
    return out


def posts(how: dict[str, Any], turned: Any = False) -> list[tuple[float, float, float, float]]:
    """What stops a foot at a thing: [across, down, half wide, deep] from its foot, for each of its posts."""
    stops = how.get("stops") or []
    each = [entry if len(entry) == 4 else [0, 0, *entry] for entry in (stops if stops and isinstance(stops[0], list) else [stops] if stops else [])]
    return [(-x if turned else x, y, rx, ry) for x, y, rx, ry in each]


def room_of(drawing: np.ndarray, how: dict[str, Any]) -> tuple[float, float, float]:
    """The place a thing keeps free of others: half as wide, half as deep, and how far its middle lies behind the foot."""
    high, wide = drawing.shape[:2]
    if how.get("box"):
        return how["box"][0] + 8, how["box"][1] / 2 + 8, how["box"][1] / 2
    if how["kind"] == "flat":
        return wide / 2, high / 2, high / 2
    if how.get("stops"):
        return max(abs(x) + rx for x, _, rx, _ in posts(how)) + 5, max(abs(y) + ry for _, y, _, ry in posts(how)) + 3, max(ry for *_, ry in posts(how)) * .5
    return max(3., wide * .3), 3., 0


def place(data: dict[str, Any], land: Land, stock: Stock) -> tuple[list[dict[str, Any]], list[str]]:
    """What is put by hand, then the fields one after the other: each fills what the ones before left free."""
    from scipy import ndimage
    high, wide = land.kind.shape
    rows, columns = np.ogrid[:high, :wide]
    taken, calm, out, warnings = np.zeros((high, wide), bool), np.zeros((high, wide), bool), [], []

    def take(x: float, y: float, rx: float, ry: float) -> None:
        nonlocal taken
        taken |= ((columns - x) / max(rx, 1)) ** 2 + ((rows - y) / max(ry, 1)) ** 2 < 1

    def add(name: str, x: float, y: float, turned: bool = False, z: float = 0) -> None:
        if name not in stock:
            raise ValueError(f"{name!r} is put on the map, but its drawing is not there (things)")
        out.append({"s": name, "x": round(float(x), 1), "y": round(float(y), 1), **({"f": 1} if turned else {}), **({"z": z} if z else {})})
        if name + ".front" in stock:
            out.append({**out[-1], "s": name + ".front", "y": round(float(y) - stock[name + ".front"][1]["foot"], 1)})
    for x, y in [data["start"], *data["places"].values(), *(((left + right) / 2, (top + bottom) / 2) for left, top, right, bottom in (way["box"] for way in data["exits"]))]:
        calm |= ((columns - x) / 20) ** 2 + ((rows - y) / 13) ** 2 < 1
    for name, x, y, *more in data["put"]:
        more = more[0] if more else {}
        add(name, x, y, bool(more.get("turned")), more.get("z", 0))
        if not more.get("z"):
            rx, ry, back = room_of(*stock[name])
            take(x, y - back, rx, ry)
    for number, field in enumerate(data["fields"], 1):
        names = matching(field["of"], [name for name in stock if not name.endswith(".front")])
        if not names:
            warnings.append(f"fields number {number}: no drawing is there yet for {field['of']!r}")
            continue
        random = np.random.default_rng(int(field.get("seed", data.get("seed", 1) * 1000 + number)))
        on = field.get("on")
        where = land.of(*(on.split() if isinstance(on, str) else on)) if on else land.having("walk", True) & ~land.having("liquid")
        if on and not where.any():
            warnings.append(f"fields number {number}: no ground is {on!r}")
        for key, there in (("inside", True), ("outside", False)):
            if field.get(key):
                where = where & (region(data, land, field[key]) == there)
        solid = any(stock[name][1].get("stops") or stock[name][1].get("box") for name in names)
        free = where & ~taken & (~calm if solid else True)
        if field.get("away"):
            free = ndimage.distance_transform_edt(np.pad(free, 1, mode="edge"))[1:-1, 1:-1] > field["away"]
        if field.get("patches"):
            spots_ = noise(free.shape, field.get("patch", 26), 77 + number)
            free &= spots_ > np.quantile(spots_, 1 - field["patches"])
        across, down = field["step"]
        turns = [stock[name][1].get("turn", True) for name in names]
        keeps = field.get("keeps")

        def keep(name: str, x: float, y: float) -> None:
            if keeps:
                take(x, y, *keeps)
            elif keeps is None and stock[name][1]["kind"] not in ("tuft", "float", "flat"):
                rx, ry, back = room_of(*stock[name])
                take(x, y - back, rx, ry)
        before = len(out)
        if field.get("clear"):                                                          # trees round a way: a crown may hide only so much of what must stay in sight
            seen, limit = region(data, land, field["clear"]), field.get("covers", 130)
            ys, xs = np.nonzero(free)
            feet = [(t["x"], t["y"]) for t in out if stock[t["s"]][1]["kind"] == "tree"]
            for _ in range(min(9000, 16 * len(xs) // max(1, int(across * down)) + 200) if len(xs) else 0):
                pick = random.integers(len(xs))
                x, y, name = int(xs[pick]), int(ys[pick]), names[random.integers(len(names))]
                if taken[y, x] or any(abs(x - a) / across + abs(y - b) / down < 1 for a, b in feet):
                    continue
                drawing, how = stock[name]
                h, w = drawing.shape[:2]
                y0, x0 = y + how["foot"] - h, int(x - how["ax"])
                part_y, part_x = slice(max(0, y0), min(high, y0 + h)), slice(max(0, x0), min(wide, x0 + w))
                if (seen[part_y, part_x] & (drawing[part_y.start - y0:part_y.stop - y0, part_x.start - x0:part_x.stop - x0, 3] > 0)).sum() > limit:
                    continue
                feet.append((x, y))
                add(name, x, y, random.random() < .5)
                keep(name, x, y)
        else:
            jitter, share = field.get("jitter", .45) * .5, field.get("share", 1)
            for k, y0 in enumerate(np.arange(down / 2, high, down)):
                for x0 in np.arange(across * (.25 + .5 * (k % 2)), wide, across):
                    x, y = x0 + random.normal() * across * jitter, y0 + random.normal() * down * jitter
                    if not (0 <= x < wide and 0 <= y < high) or not free[int(y), int(x)] or taken[int(y), int(x)] or random.random() > share:      # taken: by the ones of this very field
                        continue
                    pick = random.integers(len(names))
                    add(names[pick], x, y, bool(turns[pick] and random.random() < .5))
                    keep(names[pick], x, y)
        if len(out) == before:
            warnings.append(f"fields number {number} ({field['of']}): found no free place")
    return out, warnings


def standable(data: dict[str, Any], land: Land, placed: Sequence[dict[str, Any]], stock: Stock, tall: float = 0, people: bool = True) -> np.ndarray:
    """Where a foot can be: ground one may walk on, not where a thing or (``people``) somebody stands; on a deck also over water. At the upper edge
    only as far up as a hero of ``tall`` cells stays in the picture, except where an exit is."""
    high, wide = land.kind.shape
    ok = np.isin(land.kind, [k for k, name in enumerate(land.names) if data["kinds"][name].get("walk", not data["kinds"][name].get("liquid"))])
    rows, columns = np.ogrid[:high, :wide]
    decks = []
    for thing in placed:
        drawing, how = stock[thing["s"]]
        x, y = thing["x"], thing["y"]
        if thing.get("z"):
            continue
        if how.get("deck"):
            left, top, right, bottom = how["deck"]
            left, right = (left - how["ax"], right - how["ax"]) if not thing.get("f") else (how["ax"] - right, how["ax"] - left)
            corner = y + how["foot"] - len(drawing)
            decks.append((slice(max(0, int(corner + top)), max(0, int(corner + bottom))), slice(max(0, int(x + left)), max(0, int(x + right)))))
        if how.get("box"):
            half, back = how["box"]
            ok[max(0, int(y - back)):max(0, int(y)), max(0, int(x - half)):max(0, int(x + half))] = False
        for across, down, rx, ry in posts(how, thing.get("f")) if not how.get("box") else ():
            ok &= ~(((columns - x - across) / max(rx, 1)) ** 2 + ((rows - y - down + ry * .5) / max(ry, 1)) ** 2 < 1)
    for deck in decks:
        ok[deck] = True
    for _, x, y, *_ in data["people"] if people else ():
        ok[max(0, int(y) - 5):max(0, int(y) + 1), max(0, int(x) - 6):max(0, int(x) + 7)] = False
    ok[:, :2] = ok[:, -2:] = False
    ok[:6] = ok[-2:] = False
    leaves = np.zeros(wide, bool)
    for left, top, right, _ in (exit_["box"] for exit_ in data["exits"]):
        if top < 12:
            leaves[max(0, int(left) - 24):int(right) + 24] = True
    ok[:round(tall * HEAD), ~leaves] = False
    return ok


def reached(ok: np.ndarray, start: Sequence[float], body: Sequence[int] = BODY) -> tuple[np.ndarray, np.ndarray]:
    """Where the hero can stand with his whole foot, and which of it he can walk to from the start."""
    from scipy import ndimage
    ok = np.repeat(np.repeat(ok[::2, ::2], 2, 0), 2, 1)[:ok.shape[0], :ok.shape[1]]                    # as coarse as the page keeps it
    half, deep = body
    padded = np.pad(ok, ((deep, 0), (half, half)))
    rows, columns = ok.shape
    stand = np.ones_like(ok)
    for dy in (0, -deep):
        for dx in (-half, 0, half):
            stand &= padded[deep + dy:deep + dy + rows, half + dx:half + dx + columns]
    label, _ = ndimage.label(stand)
    x, y = int(start[0]), int(start[1])
    near = label[max(0, y - 6):y + 7, max(0, x - 6):x + 7]
    own = np.unique(near[near > 0])
    return stand, np.isin(label, own) & stand if len(own) else np.zeros_like(stand)


def _near(mask: np.ndarray, x: float, y: float, far: int = 10) -> bool:
    return bool(mask[max(0, int(y) - far):int(y) + far + 1, max(0, int(x) - far):int(x) + far + 1].any())


def faults(data: dict[str, Any], stand: np.ndarray, way: np.ndarray) -> tuple[list[str], list[str]]:
    """What nobody can walk to."""
    if not way.any():
        return [f"nobody can stand at the start {data['start']}: water, a wall or a thing is there"], []
    problems = [f"place {name!r} ({x}, {y}) cannot be reached from the start" for name, (x, y) in data["places"].items() if not _near(way, x, y)]
    for number, exit_ in enumerate(data["exits"], 1):
        left, top, right, bottom = (int(v) for v in exit_["box"])
        if not way[max(0, top):bottom + 1, max(0, left):right + 1].any():
            problems.append(f"exit {number} to {exit_['to']!r} cannot be reached from the start")
    cut = float((stand & ~way).sum() / max(1, stand.sum()))
    return problems, [f"{cut:.0%} of the ground one could stand on cannot be reached (red in walk.png)"] if cut > .04 else []


# ------------------------------------------------------------------ the data of a page
def _save(values: np.ndarray, target: Path) -> None:
    if max(values.shape[:2]) > 8192:
        raise ValueError(f"{target.name} would be {values.shape[1]}x{values.shape[0]}: more drawings than one page can hold; use fewer frames, or make two pages")
    Image.fromarray(values).save(target, lossless=True, quality=75, method=4, exact=True)


def _part(colour: str, what: str, times: float = 1.0) -> list[float]:
    return [round(c / 255 * times, 4) for c in rgb(colour, what)]


def ramp(colours: Sequence[str], what: str, lighter: float = 0) -> list[list[float]]:
    """2 to 6 colours from dark to light -> the six steps of a liquid."""
    if not 2 <= len(colours) <= 6:
        raise ValueError(f"{what}: 2 to 6 colours from dark to light")
    lab = pictures.oklab(np.array([rgb(colour, what) for colour in colours], float))
    at = np.linspace(0, len(colours) - 1, 6)
    steps = np.stack([np.interp(at, np.arange(len(colours)), lab[:, k]) for k in range(3)], -1)
    steps[:, 0] += lighter * (1 - steps[:, 0])
    steps[:, 1:] *= 1 - .35 * lighter
    return [[round(float(c) / 255, 4) for c in colour] for colour in pictures.from_oklab(steps)]


def water_record(data: dict[str, Any]) -> dict[str, Any]:
    how = data.get("water") or {"deep": ["#204060", "#80a0c0"]}
    deep = ramp(how["deep"], "water deep")
    fall = how.get("fall") or {}
    top = max(max(deep[3]), .01)
    return {"deep": deep, "thin": ramp(how["thin"], "water thin") if how.get("thin") else ramp(how["deep"], "water deep", .28),
            "drop": ramp(fall["colours"], "water fall colours") if fall.get("colours") else deep, "foam": _part(how["foam"], "water foam") if how.get("foam") else [round(.5 + .5 * c, 4) for c in deep[5]],
            "smooth": how.get("smooth", False),
            "glint": float(how.get("glint", .6)), "shines": float(how.get("shines", 0)), "speed": float(how.get("speed", 1)), "mirror": float(how.get("mirror", 1)), "waves": float(how.get("waves", 1)),
            "tint": [round(.4 + .5 * c / top, 4) for c in deep[3]]}


def light_record(data: dict[str, Any]) -> dict[str, Any]:
    """Sun and sky so that flat ground in the open shows exactly its painted colours when both are white with power 1."""
    light, wind = data["light"], data["wind"]
    sun, sky, haze = light["sun"], light["sky"], light["haze"]
    x, y = (float(v) for v in sun["shadow"])
    if y <= -.9 or max(abs(x), abs(y)) > 2:
        raise ValueError("light sun: shadow is [right, down] in cells for one cell of height, for example [0.5, 0.3]; down is more than -0.9")
    source = np.array([-x, -.42 + .26 * y, .70])
    source /= np.linalg.norm(source)
    own = [_part(sun["colour"], "light sun", .45 * sun["power"]), _part(sky["colour"], "light sky", .55 * sky["power"])]
    bright = float(np.dot(np.add(*own), (.30, .55, .15)))
    return {"sun": own[0], "sky": own[1], "from": [round(float(v), 4) for v in source], "slope": [x, y], "bright": round(bright, 3),
            "glow": round(float(light["glow"] if light["glow"] is not None else np.clip(1.2 - bright, .2, 1)), 3), "clouds": float(light["clouds"]),
            "haze": _part(haze["colour"], "light haze"), "air": float(haze["air"]), "beams": float(haze["beams"]),
            "wind": [float(wind["strength"]), float(wind["speed"]), -1 if wind["to"] == "left" else 1]}


def air_record(data: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for number, entry in enumerate(data["air"], 1):
        what, frames = f"air number {number}", []
        for frame in entry.get("frames", ["#"]):
            lines = [frame] if isinstance(frame, str) else frame
            wide = max(len(line) for line in lines)
            if wide * len(lines) > 24:
                raise ValueError(f"{what}: one of its drawings has {wide} x {len(lines)} cells; 24 cells are the most")
            frames.append([wide, len(lines), sum(1 << (y * wide + x) for y, line in enumerate(lines) for x, cell in enumerate(line) if cell not in " .")])
        out.append({**{key: value for key, value in entry.items() if key not in ("colours", "frames")}, "frames": frames, "colours": [_part(colour, what) for colour in entry["colours"]]})
    return out


SAME_TONE = .015          # OKLab lightness


def painted_steps(image: Image.Image, shares: Sequence[float]) -> tuple[np.ndarray, float]:
    """A painted texture that repeats -> its brightness in six steps, 256 x 256 cells; and how much its joint shows.
    Tones nobody can tell apart get one step: a calm painting stays calm instead of showing its grain."""
    cells, shows = pictures.close_square(pictures.to_cells(image, 200, 200))
    light = pictures.oklab(cells)[..., 0]
    order = np.sort(light, axis=None)
    place = (np.searchsorted(order, light - SAME_TONE) + np.searchsorted(order, light + SAME_TONE)) / (2 * order.size)
    steps = sum((place > share).astype(np.uint8) for share in shares)
    at = (np.arange(256) * light.shape[0] / 256).astype(int)
    return steps[at][:, at], round(float(shows), 2)


def flow_of(data: dict[str, Any]) -> np.ndarray:
    """Where the liquid drifts, at every cell: one direction, or along the nearest piece of a line."""
    from scipy import ndimage
    wide, high = data["size"]
    flow = (data.get("water") or {}).get("flow")
    if not flow:                                                                       # still water: it drifts a little with the wind
        return np.tile(np.array([-.12 if data["wind"]["to"] == "left" else .12, .03]), (high, wide, 1))
    if not isinstance(flow[0], list):
        return np.tile(np.array(flow, float) / max(1, np.linalg.norm(flow)), (high, wide, 1))
    line = curve(flow)[:, :2]
    way = np.gradient(line, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True) + 1e-9
    at, inside = np.full((high, wide), -1), (line >= 0).all(1) & (line < (wide, high)).all(1)
    at[line[inside, 1].astype(int), line[inside, 0].astype(int)] = np.flatnonzero(inside)
    if not inside.any():
        raise ValueError("water flow: the line lies outside the map")
    near = ndimage.distance_transform_edt(at < 0, return_distances=False, return_indices=True)
    return way[at[near[0], near[1]]]


def blue_of(painted: np.ndarray) -> np.ndarray:
    """What the painter left pure blue, with the mixed cells of its rim; specks and pinholes closed."""
    from scipy import ndimage
    share = _key_share(painted, np.array(WATER)) * 255
    core = share > 110
    wet = core | ndimage.binary_dilation(core, iterations=2) & (share > 26)
    wet = ndimage.binary_closing(np.pad(wet, 4, mode="edge"), np.ones((3, 3)))[4:-4, 4:-4]
    label, _ = ndimage.label(wet)
    wet &= np.bincount(label.ravel())[label] > 40
    label, _ = ndimage.label(~wet)
    return wet | (label > 0) & (np.bincount(label.ravel())[label] < 14)


def _hang_over(painted: np.ndarray, wet: np.ndarray, kind: np.ndarray, sways: np.ndarray, near: np.ndarray, cells: float, spare: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """An uneven shore: what grows there hangs over the liquid here and there, with a dark lip below."""
    from scipy import ndimage
    high, wide = wet.shape
    a, b = noise(wet.shape, 5, 21), noise(wet.shape, 2.2, 22)
    reach = np.clip(cells * (.4 + .4 * a / (a.std() + 1e-6) + .3 * b / (b.std() + 1e-6)), 0, cells * 1.4)
    grown = sways[near[0], near[1]]
    more = wet & (ndimage.distance_transform_edt(wet) <= reach) & grown & ~spare
    jump = np.random.default_rng(2).integers(-3, 4, (2, high, wide))
    source = np.clip(near[0] + jump[0], 0, high - 1), np.clip(near[1] + jump[1], 0, wide - 1)
    painted, wet, kind = painted.copy(), wet & ~more, kind.copy()
    good = more & sways[source] & ~wet[source]
    painted[good] = painted[source][good]
    kind[more] = kind[near[0], near[1]][more]
    lip = ~wet & ndimage.binary_dilation(wet, np.ones((3, 3))) & (sways | more) & ~spare
    painted[lip] = (painted[lip] * .47).astype(np.uint8)
    second = ~wet & ~lip & ndimage.binary_dilation(lip) & more
    painted[second] = (painted[second] * .78).astype(np.uint8)
    return painted, wet, kind


def _own_colours(painted: np.ndarray, own: np.ndarray, others: np.ndarray) -> np.ndarray:
    """How much more often a cell's colour is seen on `own` ground than on the others."""
    code = painted.astype(int) @ (65536, 256, 1)
    _, index = np.unique(code, return_inverse=True)
    index = index.reshape(code.shape)
    count = lambda where: np.bincount(index[where], minlength=index.max() + 1) / max(1, where.sum())  # noqa: E731
    return ((count(own) + 1e-7) / (count(others) + 1e-7))[index]


def pack_ground(data: dict[str, Any], land: Land, painted: np.ndarray, placed: list[dict[str, Any]], stock: Stock, folder: Path, later: Any) -> tuple[np.ndarray, list[str], dict[str, Any]]:
    """The ground of one map with all that light, wind and water need to know about each cell. -> the ground as it is shown, warnings, record."""
    from scipy import ndimage
    high, wide = land.kind.shape
    name, water, warnings, joints = data["name"], data.get("water") or {}, [], {}
    liquid = land.having("liquid")
    wet = blue_of(painted) if liquid.any() else np.zeros((high, wide), bool)
    kind = land.kind.copy()
    dry = ndimage.distance_transform_edt(wet | liquid, return_distances=False, return_indices=True) if liquid.any() else np.indices((high, wide))
    kind[liquid & ~wet] = kind[dry[0], dry[1]][liquid & ~wet]
    if wet.any():
        nearest = ndimage.distance_transform_edt(~liquid, return_distances=False, return_indices=True)
        kind[wet & ~liquid] = land.kind[nearest[0], nearest[1]][wet & ~liquid]
        near = ndimage.distance_transform_edt(wet, return_distances=False, return_indices=True)
        painted = painted.copy()
        painted[wet] = painted[near[0], near[1]][wet]
        spare = np.zeros((high, wide), bool)
        for thing in placed:
            if stock[thing["s"]][1].get("deck"):
                half = stock[thing["s"]][0].shape[1] // 2 + 6
                spare[max(0, int(thing["y"]) - stock[thing["s"]][0].shape[0] - 4):int(thing["y"]) + 5, max(0, int(thing["x"]) - half):int(thing["x"]) + half] = True
        if water.get("overhang", 3):
            painted, wet, kind = _hang_over(painted, wet, kind, land.having("sways"), near, float(water.get("overhang", 3)), spare)
    sways = np.isin(kind, [k for k, own in enumerate(land.names) if data["kinds"][own].get("sways")]) & ~wet

    # tufts: which cells move together, and how far each of them (its foot stays, its tip goes)
    weight, phase = np.zeros((high, wide)), np.zeros((high, wide), np.uint8)
    if sways.any():
        rim = ndimage.binary_dilation(sways, iterations=5) & ~wet
        often = _own_colours(painted, sways, ~sways & ~wet)
        number = clumps(pictures.oklab(painted)[..., 0], rim, 1.9, .03)
        for i, box in enumerate(ndimage.find_objects(number), 1):
            if box is None:
                continue
            own = number[box] == i
            rows = np.arange(own.shape[0])[:, None]
            lowest = np.where(own, rows, -1).max()
            if own.sum() > 5:
                weight[box][own] = np.broadcast_to(np.clip((lowest - rows + 1.) / max(5., min(own.shape[0], 9)), 0, 1), own.shape)[own]
        weight[~np.where(sways, often > .5, often > 1.5) | ~rim] = 0
        phase = np.where(number > 0, np.random.default_rng(5).integers(1, 255, number.max() + 1)[number], 0).astype(np.uint8)
    slope = pictures.normals_of_height(pictures.height_map(painted), 2.6)[..., :2]
    slope = np.uint8(np.clip(np.round((slope.astype(float) - 128) / 12) * 12 + 128, 0, 255))
    slope[wet] = 128
    shown = np.dstack([slope, np.uint8(np.round(weight * 7) / 7 * 255)])

    # the liquid: how far it is to the bank (a stone in it counts as one), where a fall comes down, what stands above it
    solid = ~wet
    rows, columns = np.ogrid[:high, :wide]
    for thing in placed:
        drawing, how = stock[thing["s"]]
        x, y = thing["x"], thing["y"]
        ring = how.get("wet")
        if ring is None and how["kind"] in ("still", "tree", "boat") and how.get("stops") and 0 <= y < high and 0 <= x < wide and wet[int(y), int(x)]:
            ring = [room_of(drawing, how)[0] - 5, max(4, posts(how)[0][3])]
        if ring:
            solid |= ((columns - x) / ring[0]) ** 2 + ((rows - y + ring[1] * .6) / ring[1]) ** 2 < 1
        part = wet[max(0, int(y) - 4):int(y) + drawing.shape[0], max(0, int(x) - drawing.shape[1] // 2):int(x) + drawing.shape[1] // 2 + 1]
        if how["kind"] not in ("flat", "float") and part.any():
            thing["m"] = 1                                                             # what stands near the water is seen again in it
    far = np.where(wet, np.minimum(ndimage.distance_transform_edt(wet & ~solid), 60), 0)
    fall, splash = land.fall & wet, np.zeros((high, wide))
    if fall.any():
        foot = np.zeros((high, wide), bool)
        foot[1:] = fall[:-1] & ~fall[1:]
        foot[-1] = False
        if foot.any():
            to = ndimage.distance_transform_edt(~foot, return_distances=False, return_indices=True) - np.indices((high, wide))
            splash = np.exp(-np.hypot(to[1] * .75, to[0] * 1.25) / 9.) * wet
    above = np.zeros((high, wide))
    for y in range(1, high):
        above[y] = np.where(wet[y], above[y - 1] + 1, 0)
    flow = np.dstack([np.round(flow_of(data) * 100 + 128), np.minimum(above, 255)]).astype(np.uint8)
    cells = np.dstack([sways * SWAYS + wet * LIQUID + fall * FALL, np.where(wet, splash * 255, phase), far * 4]).astype(np.uint8)
    steps = np.zeros((256, 256, 3), np.uint8)
    for channel, key, how, shares in ((0, "water", water, (.34, .62, .80, .915, .985)), (1, "fall", water.get("fall"), (.22, .45, .66, .84, .95))):
        if how and (wet if channel == 0 else fall).any():
            values, joints[key] = painted_steps(_open(painting(data, key, how.get("pattern")), key), shares)
            steps[..., channel] = values * 40
            if joints[key] > pictures.SEAM_SHOWS:
                warnings.append(f"{key}: the painted pattern does not repeat well (its joint shows): paint it again")
    for picture, part in ((painted, "ground"), (shown, "ground_n"), (cells, "ground_k"), (flow[::4, ::4], "flow"), (steps, "water")):
        later(_save, np.uint8(picture), folder / f"{name}-{part}.webp")
    (folder / f"{name}-kinds.z").write_bytes(zlib.compress(np.ascontiguousarray(kind[::4, ::4]).tobytes(), 9))
    seen = painted.copy()
    seen[wet] = np.uint8(np.array(water_record(data)["deep"][2]) * 255)
    return seen, warnings, {"joints": joints}


def _seen(data: dict[str, Any], painted: np.ndarray, placed: Sequence[dict[str, Any]], stock: Stock) -> Image.Image:
    """The map as one picture, without light and movement: enough to see what stands where."""
    page = Image.fromarray(painted)
    for thing in sorted(placed, key=lambda t: (stock[t["s"]][1]["kind"] not in ("flat", "float"), t["y"])):
        drawing, how = stock[thing["s"]]
        ax = drawing.shape[1] - how["ax"] if thing.get("f") else how["ax"]
        own = Image.fromarray(drawing[:, ::-1] if thing.get("f") else drawing)
        page.paste(own, (int(round(thing["x"] - ax)), int(round(thing["y"] + how["foot"] - len(drawing) - thing.get("z", 0)))), own)
    return page


def pack(map_files: Sequence[Path], grounds: Sequence[Path], things_dir: Path, output_dir: Path) -> dict[str, Any]:
    """Everything a page needs of one or more maps, in one folder."""
    forge_core.require_modules(["scipy"])
    if len(map_files) != len(grounds):
        raise ValueError(f"{len(map_files)} maps and {len(grounds)} grounds: one --ground for every --map, in the same order")
    began, maps, stock = time.monotonic(), [], Stock()
    problems, warnings, facts = [], [], {}
    for file, folder in zip(map_files, grounds):
        data = read_map(file)
        if any(data["name"] == other["name"] for other, *_ in maps):
            raise ValueError(f"two maps are called {data['name']!r}")
        painted = np.asarray(_open(folder / "ground.png", "ground")).copy()
        if painted.shape[1::-1] != tuple(data["size"]):
            raise ValueError(f"{folder}: this ground is {painted.shape[1]}x{painted.shape[0]}, the map {data['size'][0]}x{data['size'][1]}: make the ground again")
        own, missing = stock_of(data, things_dir)
        if missing:
            warnings.append(f"{data['name']}: no drawing yet of {', '.join(missing)}")
        land = Land(data)
        placed, more = place(data, land, own)
        warnings += [f"{data['name']}: {text}" for text in more]
        if data["light"] == {**LIGHT} and len(data["light"]) == len(LIGHT):
            warnings.append(f"{data['name']}: no light is chosen: plain white daylight (\"light\")")
        for name in {thing["s"] for thing in placed}:
            stock.add(name, *own[name])
        maps.append((data, land, painted, placed, own))
    names = {data["name"] for data, *_ in maps}
    figures: dict[str, Any] = {}
    for data, *_ in maps:
        for name in data["figures"]:
            drawings, record = figure_drawings(data, name)
            if figures.setdefault(name, record) != record:
                raise ValueError(f"figures {name!r} is not the same in all maps")
            for key, (drawing, ax, foot) in drawings.items():
                stock.add(key, drawing, {"kind": "still", "ax": ax, "foot": foot, "bend": 0, "nod": 0, "shade": True, "thick": 9, "person": True})
    if "hero" not in figures:
        warnings.append("there is no figure \"hero\" yet: a plain bar walks in his place")
        bar = np.full((44, 14, 4), (120, 120, 128, 255), np.uint8)
        stock.add("hero.walk_front.0", bar, {"kind": "still", "ax": 7., "foot": 1, "bend": 0, "nod": 0, "shade": True, "thick": 9, "person": True})
        figures["hero"] = {"speed": 90., "sideLooks": "right", "walk": {"front": {"ms": [125], "feet": [0]}}, "stand": {}}
    tall = max(drawing.shape[0] for key, (drawing, _) in stock.items() if key.startswith("hero."))
    if len(stock) > 4000:
        raise ValueError(f"{len(stock)} drawings are too many for one page")

    with forge_core.staged_output(output_dir, prefix=".top-pack-") as folder, ThreadPoolExecutor(8) as pool:
        written: list[Any] = []

        def later(work: Any, *told: Any) -> None:
            written.append(pool.submit(work, *told))

        def of_light(item: tuple[str, tuple[np.ndarray, dict[str, Any]]]) -> tuple[str, np.ndarray, np.ndarray, np.ndarray, dict[str, Any]]:
            name, (drawing, how) = item
            h, w = drawing.shape[:2]
            soft = 8 if how.get("person") else 5 if how["kind"] == "tuft" else 9 if how.get("deep") else min(18, max(5, min(w, h) / 3.2))
            slope = pictures.light_normals(drawing, soft, how.get("tone", 1.1))[..., :2]
            slope = np.uint8(np.clip(np.round((slope.astype(float) - 128) / 9) * 9 + 128, 0, 255))
            slope[drawing[..., 3] == 0] = 128
            return name, drawing, np.dstack([slope, shining(drawing, how)]), moving(drawing, how), {
                "k": KINDS[how["kind"]], "foot": how["foot"], "ax": round(float(how["ax"]), 1), "w": w, "h": h, "bend": how["bend"], "nod": how["nod"]}
        made = list(pool.map(of_light, stock.items()))
        places, (wide, high) = hd2d_page.shelves([drawing.shape[1::-1] for _, drawing, *_ in made], 2048, 2)
        sheets, sprites = [np.zeros((high, wide, channels), np.uint8) for channels in (4, 3, 3)], {}
        sheets[1][..., :2] = 128
        for (name, drawing, slope, moves, record), (x, y) in zip(made, places):
            there = (slice(y, y + drawing.shape[0]), slice(x, x + drawing.shape[1]))
            for sheet, part in zip(sheets, (drawing, slope, moves)):
                sheet[there] = part
            sprites[name] = {**record, "at": [int(x), int(y)]}
        for sheet, file in zip(sheets, ("atlas", "atlas_n", "atlas_m")):
            later(_save, sheet, folder / f"{file}.webp")
        random, layers = np.random.default_rng(8), []
        for size in (13, 5, 2.2):
            from scipy import ndimage
            values = ndimage.gaussian_filter(random.normal(size=(256, 256)), size, mode="wrap")
            layers.append(np.uint8(np.argsort(np.argsort(values.ravel())).reshape(256, 256) / 65535 * 255))
        later(_save, np.dstack(layers), folder / "noise.webp")
        for data, land, painted, placed, own in maps:
            name, light = data["name"], light_record(data)
            seen, more, record = pack_ground(data, land, painted, placed, own, folder, later)
            warnings += [f"{name}: {text}" for text in more]
            ok = standable(data, land, placed, own, tall)
            stand, way = reached(ok, data["start"], data.get("body", BODY))
            wrong, more = faults(data, stand, way)
            for exit_ in data["exits"]:
                if exit_["to"] not in names:
                    more.append(f"an exit leads to {exit_['to']!r}, which is not packed with it")
            problems += [f"{name}: {text}" for text in wrong]
            warnings += [f"{name}: {text}" for text in more]
            ok = standable(data, land, placed, own, tall, people=False)                                   # the page knows where they stand
            bits = np.packbits(ok[::2, ::2].astype(np.uint8), axis=1)
            (folder / f"{name}-walk.z").write_bytes(zlib.compress(bits.tobytes(), 9))
            used = [key for key in stock if key in {thing["s"] for thing in placed} or stock[key][1].get("person")]
            stamps = list(pool.map(lambda key: [footprint(stock[key][0], stock[key][1], light["slope"]),
                                                footprint(stock[key][0][:, ::-1], {**stock[key][1], "ax": stock[key][0].shape[1] - stock[key][1]["ax"]}, light["slope"])], used))
            flat = [stamp for both in stamps for stamp in both]
            spots_, (across, down) = hd2d_page.shelves([stamp.shape[1::-1] for stamp, *_ in flat], 2048, 1)
            shade, told = np.zeros((down, across), np.uint8), []
            for (stamp, x0, y0), (x, y) in zip(flat, spots_):
                shade[y:y + stamp.shape[0], x:x + stamp.shape[1]] = stamp
                told.append([int(x), int(y), stamp.shape[1], stamp.shape[0], x0, y0])
            later(_save, shade, folder / f"{name}-shade.webp")
            for lamp in data["lamps"]:
                lamp["colour"] = _part(lamp["colour"], "lamps")
            forge_core.write_json(folder / f"{name}-map.json", {
                "name": name, "title": data.get("title", ""), "size": data["size"], "start": data["start"], "face": data.get("face", "front"), "view": data["view"],
                "body": data.get("body", list(BODY)), "light": light, "look": data["look"], "water": water_record(data), "lamps": data["lamps"], "places": data["places"],
                "exits": data["exits"], "people": data["people"], "air": air_record(data),
                "kinds": [{"step": how.get("step", kind), **({"dust": _part(how["dust"], f"kinds {kind!r} dust")} if how.get("dust") else {})} for kind, how in data["kinds"].items()],
                "shades": {key: told[2 * k:2 * k + 2] for k, key in enumerate(used)}, "things": placed, "game": data.get("game", {})})
            picture = _seen(data, seen, placed, own)
            picture.save(folder / f"{name}-map.png")
            walk = np.asarray(picture.convert("RGB")).astype(float) * .62
            walk[way] = walk[way] * .6 + np.array([90., 220., 120.]) * .4
            walk[stand & ~way] = walk[stand & ~way] * .4 + np.array([230., 50., 50.]) * .6
            walk = Image.fromarray(np.uint8(np.clip(walk, 0, 255)))
            pen = ImageDraw.Draw(walk)
            for spot, (x, y) in {"start": data["start"], **data["places"]}.items():
                pen.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(255, 255, 255), outline=(0, 0, 0))
                pen.text((x + 5, y - 6), spot, fill=(255, 255, 255), stroke_width=1, stroke_fill=(0, 0, 0))
            for exit_ in data["exits"]:
                pen.rectangle(exit_["box"], outline=(255, 255, 0))
            walk.save(folder / f"{name}-walk.png")
            facts[name] = {"things": len(placed), "stand": round(float(stand.mean()), 3), **record}
        for part in written:
            part.result()
        forge_core.write_json(folder / "sprites.json", sprites)
        forge_core.write_json(folder / "maps.json", {"first": maps[0][0]["name"], "maps": [data["name"] for data, *_ in maps], "figures": figures})
        status = "fail" if problems else "warn" if warnings else "pass"
        forge_core.write_json(folder / "pack.report", {"schema": SCHEMA, "tool": TOOL, "maps": facts, "drawings": len(stock), "atlas": [wide, high],
                                                       "qa": {"status": status, "problems": problems, "warnings": warnings, "notProven": PACK_NOT_PROVEN}})
    return {"status": "fail" if problems else "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "maps": facts, "drawings": len(stock), "atlas": [wide, high],
            "look": [f"{name}-{what}.png" for name in facts for what in ("map", "walk")], "bytes": sum(f.stat().st_size for f in output_dir.iterdir() if f.suffix != ".png"),
            "problems": problems, "warnings": warnings, "seconds": round(time.monotonic() - began, 1)}


# ------------------------------------------------------------------ the same map for an engine
def bundle(map_file: Path, ground_dir: Path, things_dir: Path, output_dir: Path) -> dict[str, Any]:
    """The map as data (map_bundle.v2): the ground as one image layer, every thing as an object with its foot, what blocks, places, exits."""
    forge_core.require_modules(["scipy"])
    from scipy import ndimage
    data = read_map(map_file)
    stock, missing = stock_of(data, things_dir)
    land = Land(data)
    placed, warnings = place(data, land, stock)
    painted = np.asarray(_open(ground_dir / "ground.png", "ground")).copy()
    if painted.shape[1::-1] != tuple(data["size"]):
        raise ValueError(f"{ground_dir}: this ground is not of the size of the map: make the ground again")
    if missing:
        warnings.append(f"no drawing yet of {', '.join(missing)}")
    wet = blue_of(painted) if land.having("liquid").any() else np.zeros(land.kind.shape, bool)
    painted[wet] = np.uint8(np.array(water_record(data)["deep"][2]) * 255)
    wide, high = data["size"]
    half, deep = data.get("body", BODY)
    ok = standable(data, land, [thing for thing in placed if stock[thing["s"]][1].get("deck")], stock)             # things block by their own feet
    blocks = np.where(ok, 0, np.where(land.having("liquid"), 1, 2))
    tall = max([len(drawing) for drawing, *_ in figure_drawings(data, "hero")[0].values()], default=0) if "hero" in data["figures"] else 0
    _, way = reached(standable(data, land, placed, stock, tall), data["start"], (half, deep))
    rows, columns = np.nonzero(ndimage.binary_erosion(way, np.ones((7, 7))))                                      # where one can walk with some room to spare

    def near(x: float, y: float) -> dict[str, Any]:
        far = np.hypot(columns - x, rows - y)
        return {"approach": [int(columns[far.argmin()]), int(rows[far.argmin()])]} if len(far) and far.min() < 24 else {}
    colours = np.array([(64, 64, 64), (0, 0, 255), (255, 0, 0)], np.uint8)
    with forge_core.staged_output(output_dir, prefix=".top-bundle-") as folder:
        Image.fromarray(painted).save(folder / "ground.png")
        Image.fromarray(colours[blocks]).save(folder / "blocks.png")
        (folder / "props").mkdir()
        props, objects = {}, []
        for name in dict.fromkeys(thing["s"] for thing in placed):
            drawing, how = stock[name]
            Image.fromarray(drawing).save(folder / "props" / f"{name}.png")
            foot = {"shape": "none"}
            if how.get("box"):
                foot = {"shape": "rect", "width": 2 * how["box"][0], "depth": how["box"][1], "offset": [0, -how["box"][1] / 2]}
            elif how.get("stops"):
                across, down, rx, ry = posts(how)[0]
                foot = {"shape": "ellipse", "width": 2 * rx, "depth": 2 * ry, "offset": [across, down - ry * .5]}
                if len(posts(how)) > 1:
                    warnings.append(f"{name}: an engine gets one foot for each thing, and this has {len(posts(how))}: the others have to be put there by hand")
            props[name] = {"image": f"props/{name}.png", "anchor_px": [round(float(how["ax"]), 1), len(drawing) - how["foot"]], "size": [drawing.shape[1], drawing.shape[0]],
                           "footprint": foot, "solid": foot["shape"] != "none"}
        for number, thing in enumerate(placed, 1):
            under = stock[thing["s"]][1]["kind"] in ("flat", "float")
            objects.append({"id": f"{thing['s']}-{number}", "prop": thing["s"], "x": thing["x"], "y": round(thing["y"] - thing.get("z", 0), 1), "anchor_px": props[thing["s"]]["anchor_px"],
                            "layer": "things", "sortY": thing["y"] - (10000 if under else 0), **({"flip_x": True} if thing.get("f") else {})})
        forge_core.write_json(folder / "map-bundle.json", {
            "schema": "generate2dmap.map_bundle.v2", "id": data["name"], "name": data.get("title") or data["name"], "world": {"width": wide, "height": high, "unit": "px"},
            "layers": [{"name": "ground", "kind": "image", "image": "ground.png"}, {"name": "things", "kind": "objects"}], "props": props, "objects": objects,
            "collision": {"actorRadius": half, "ySquash": round(deep / 2 / half, 3)},
            "material_map": {"image": "blocks.png", "materials": {"open": {"class": "decor", "color": "#404040"}, "liquid": {"class": "liquid", "color": "#0000ff"},
                                                                  "wall": {"class": "solid", "color": "#ff0000"}}},
            "nav": {"cell": 4}, "spawns": [{"id": "start", "x": data["start"][0], "y": data["start"][1], "facing": data.get("face", "front")}],
            "anchors": {name: {"point": [x, y], **near(x, y)} for name, (x, y) in data["places"].items()},
            "portals": [{"id": f"exit-{number}", "rect": [exit_["box"][0], exit_["box"][1], exit_["box"][2] - exit_["box"][0], exit_["box"][3] - exit_["box"][1]], "to": exit_["to"]}
                        for number, exit_ in enumerate(data["exits"], 1)]})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "bundle": "map-bundle.json", "objects": len(objects), "warnings": warnings,
            "stays": "wind, light, lamps and the moving water are the page's: an engine gets the still pictures and what blocks"}


# ------------------------------------------------------------------ the page
PAGE, SHARED = ASSETS / "top-page", ASSETS / "hd2d-page"
SCRIPTS = (SHARED / "load.js", PAGE / "shaders.js", PAGE / "draw.js", PAGE / "world.js", SHARED / "sound.js", "GAME", PAGE / "main.js")


def page_files(folders: Sequence[Path]) -> dict[str, bytes]:
    files: dict[str, bytes] = {}
    for folder in folders:
        if not folder.is_dir():
            raise ValueError(f"no folder {folder}")
        for file in sorted(folder.iterdir()):
            if file.suffix in (".webp", ".avif", ".z", ".json", ".mp3"):
                if file.name in files:
                    raise ValueError(f"{file.name} is in two of the --data folders")
                files[file.name] = file.read_bytes()
    if "maps.json" not in files or "atlas.webp" not in files:
        raise ValueError("no maps.json in the --data folders (pack writes it)")
    return files


def with_pilot(page: str) -> bytes:
    if 'id="d-maps.json"' not in page:
        raise ValueError("this is not a page of top_down.py build")
    return hd2d_page.driven(page, [SHARED / "record.js", PAGE / "pilot.js"])


def course(text: str | None, places: Sequence[str] = ()) -> dict[str, Any]:
    """How the page is played: nothing = to every place of every map; a JSON file or text says where to go, or which keys are pressed."""
    if not text:
        return {"tour": True}
    how = json.loads(Path(text).read_text(encoding="utf-8-sig") if not text.lstrip().startswith(("{", "[")) else text)
    how = {"go": how} if isinstance(how, list) else how
    _keys("--go", how, set(), {"go", "keys", "map", "at", "face", "game", "wander"})
    if "at" in how:
        how["place"] = how.pop("at")
    for key in how.get("keys", []):
        if not (isinstance(key, list) and len(key) == 3 and isinstance(key[1], str)):
            raise ValueError(f"--go keys: {json.dumps(key)} is not [when, key, 1 or 0]; when = a step (60 a second) or \"+20\" after the last")
    for goal in how.get("go", []):
        two = goal if isinstance(goal, list) and len(goal) == 2 else [None, None]
        number = [isinstance(value, (int, float)) and not isinstance(value, bool) for value in two]
        if not (isinstance(goal, str) or all(number) or two[0] == "wait" and number[1] or two[0] == "look" and two[1] in LOOKS):
            raise ValueError(f'--go: {json.dumps(goal)} is not a place\'s name, [x, y], ["wait", seconds] or ["look", {", ".join(LOOKS)}]')
        if isinstance(goal, str) and places and goal not in places:
            raise ValueError(f"--go: no place {goal!r}; the maps have {', '.join(sorted(places))}")
    return how


def _run(ready: bytes, job: dict[str, Any], program: Path, size: tuple[int, int], timeout: float, on_frame: Any, errors: list[str]) -> dict[str, Any]:
    end: dict[str, Any] = {}
    with hd2d_page.Running(ready, job, program, size=size) as run:
        run.on_frame = on_frame
        for message in run.messages(timeout):
            if message["kind"] == "error":
                errors.append(message["text"])
            elif message["kind"] == "played":
                end.update(message)
            elif message["kind"] == "done":
                end["graphics"] = message.get("graphics") or ""  # null when the page lost its WebGL context
    return end


def _every_place(page: str) -> set[str]:
    return {place for name in hd2d_page.page_data(page, "maps.json")["maps"] for place in hd2d_page.page_data(page, f"{name}-map.json")["places"]}


def play(page_file: Path, output_dir: Path, *, go: str | None = None, seconds: float | None = None, size=(960, 540), every=2.0, at: Sequence[float] = (), whole: bool = False,
         browser: Path | None = None, timeout=600.0) -> dict[str, Any]:
    """The page playing by itself -> a sheet of pictures and a report; whole: one picture of each map as it is seen, all of it."""
    page = page_file.read_text(encoding="utf-8")
    ready, program = with_pilot(page), hd2d_page.find_browser(browser)
    names = hd2d_page.page_data(page, "maps.json")["maps"]
    errors: list[str] = []
    with forge_core.staged_output(output_dir, prefix=".top-play-") as folder:
        if whole:
            runs = []
            for name in names:
                own = tuple(hd2d_page.page_data(page, f"{name}-map.json")["size"])
                fit = (own[0] // 4 * 4, own[1] // 2 * 2)
                runs.append((name, fit, {"what": "whole", "size": list(fit), "map": name}))
        else:
            told = course(go, _every_place(page))
            job = {"what": "play", "size": list(size), **told, "to": round((seconds or (240 if told.get("tour") else 60)) * 60), "speed": True, "sound": True,
                   **({"at": [round(t * 60) for t in at]} if at else {"every": max(1, round(every * 60))})}
            runs = [("", size, job)]
        shots: list[tuple[str, Image.Image]] = []
        end: dict[str, Any] = {}
        for name, fit, job in runs:
            got: list[tuple[str, Image.Image]] = []
            end = _run(ready, job, program, fit, timeout, lambda key, body, got=got, fit=fit: None if key == "sound" else got.append((key, hd2d_page.upright(body, fit))), errors)
            got.sort(key=lambda item: item[0])
            if name and got:
                got[0][1].save(folder / f"{name}.png")
            shots += got if name else list(zip(side_view.moments([key for key, _ in got]), [picture for _, picture in got]))
        if at and not whole:
            for name, picture in shots:
                picture.save(folder / f"{name}.png")
        if shots:
            hd2d_page.contact_sheet(shots, folder / "sheet.png")
        problems = [*dict.fromkeys(errors), *(f"no drawing {name}" for name in end.get("missing", [])),
                    *(f"walking to {name!r} on {where!r} the hero did not get there" for where, name in end.get("lost", []))]
        warnings = [f"no sound {name}" for name in end.get("quiet", [])]
        if end.get("outside"):
            problems.append(f"the hero got to {end['outside'][1:]} on {end['outside'][0]!r}, where nobody can stand")
        if end.get("still", 0) > 1500:
            warnings.append(f"somebody who presses any key did not get away from one place for {end['still'] // 60} seconds")
        if end.get("late"):
            warnings.append(f"the time was over before {len(end['late'])} of the places were reached ({', '.join(end['late'][:6])}): give more --seconds")
        speed = end.get("speed")
        if speed and speed > 14 and "SwiftShader" not in end.get("graphics", ""):
            warnings.append(f"a picture of 1920x1080 takes {speed} ms on {end['graphics']}")
        record = {"seconds": round(end.get("steps", 0) / 60, 1), "visited": end.get("visited"), "maps": end.get("maps"), "hero": end.get("hero"), "peak": end.get("peak"), "speed": speed,
                  "graphics": end.get("graphics")}
        status = "fail" if problems else "warn" if warnings else "pass"
        forge_core.write_json(folder / "play.json", {"schema": SCHEMA, "tool": TOOL, "page": forge_core.file_ref(page_file, output_dir.parent), "job": runs[-1][2], **record,
                                                     "qa": {"status": status, "problems": problems, "warnings": warnings, "notProven": PLAY_NOT_PROVEN}})
    return {"status": status, "outputDir": output_dir.as_posix(), "pictures": len(shots), **record, "problems": problems, "warnings": warnings}


def film(page_file: Path, output_dir: Path, *, go: str | None = None, seconds=20.0, start=0.0, size=(1920, 1080), crf=16, browsers=3, browser: Path | None = None,
         timeout=1800.0) -> dict[str, Any]:
    """The page playing, 60 pictures a second. It goes the same way every time, so several browsers film a piece each."""
    if size[0] % 4 or size[1] % 2:
        raise ValueError("--size must be in steps of four, for example 1920x1080")
    page = page_file.read_text(encoding="utf-8")
    ready, program = with_pilot(page), hd2d_page.find_browser(browser)
    skip, frames, began = round(start * 60), round(seconds * 60), time.monotonic()
    base, errors = {"what": "play", **course(go, _every_place(page)), "size": list(size)}, []
    count = max(1, min(browsers, math.ceil(frames / 120)))
    cuts = [skip + round(frames * k / count) for k in range(count + 1)]
    with forge_core.staged_output(output_dir, prefix=".top-film-") as folder, tempfile.TemporaryDirectory(prefix="top-down-", ignore_cleanup_errors=True) as work:
        sound = Path(work) / "sound.pcm"

        def piece(k: int) -> None:
            if k < 0:
                _run(ready, {**base, "size": [480, 270], "to": skip + frames, "sound": True}, program, (480, 270), timeout,
                     lambda name, body: sound.write_bytes(body) if name == "sound" else None, errors)
                return
            reel = hd2d_page._Reel(Path(work) / f"piece{k}.mp4", size, 60, crf)
            _run(ready, {**base, "from": cuts[k], "to": cuts[k + 1], "film": True}, program, size, timeout, reel, errors)
            if (got := reel.close()) != cuts[k + 1] - cuts[k]:
                raise ValueError(f"piece {k + 1} of the film has {got} pictures instead of {cuts[k + 1] - cuts[k]}")
        with ThreadPoolExecutor(count + 1) as pool:
            list(pool.map(piece, range(-1, count)))
        (Path(work) / "pieces.txt").write_text("".join(f"file 'piece{k}.mp4'\n" for k in range(count)), encoding="utf-8")
        command = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(Path(work) / "pieces.txt")]
        if sound.is_file():
            command += ["-f", "s16le", "-ar", str(hd2d_page.RATE), "-ac", "2", "-ss", f"{skip / 60:.4f}", "-t", f"{frames / 60:.4f}", "-i", str(sound), "-map", "0:v", "-map", "1:a",
                        "-af", hd2d_stage.QUIET_PEAKS + f",afade=t=out:st={max(0, frames / 60 - .5):.3f}:d=0.5", "-c:a", "aac", "-b:a", "224k"]
        forge_av.run([*command, "-c:v", "copy", "-movflags", "+faststart", str(folder / "film.mp4")], timeout=600)
        hd2d_page.contact_sheet([(f"{float(name) / 30:g}s", picture) for name, picture in hd2d_page._seen_in(folder / "film.mp4", frames / 60, 0)], folder / "sheet.png")
        problems = list(dict.fromkeys(errors))
        forge_core.write_json(folder / "film.json", {"schema": SCHEMA, "tool": TOOL, "page": forge_core.file_ref(page_file, output_dir.parent), "job": base, "frames": frames, "fps": 60,
                                                     "qa": {"problems": problems, "notProven": PLAY_NOT_PROVEN}})
    return {"status": "fail" if problems else "ok", "outputDir": output_dir.as_posix(), "film": "film.mp4", "filmSeconds": round(frames / 60, 1), "problems": problems,
            "bytes": (output_dir / "film.mp4").stat().st_size, "seconds": round(time.monotonic() - began)}


# ------------------------------------------------------------------ the command line
def cmd_build(o: argparse.Namespace) -> dict[str, Any]:
    if o.output.exists() and not o.overwrite:
        raise FileExistsError(f"Refusing to replace {o.output} (--overwrite)")
    if not o.game.is_file():
        raise ValueError(f"no game script at {o.game}")
    frame = (PAGE / "index.html").read_text(encoding="utf-8").replace("{{title}}", html.escape(o.title))
    page = hd2d_page.filled(frame, page_files(o.data), [(o.game if script == "GAME" else script).read_text(encoding="utf-8-sig") for script in SCRIPTS])
    o.output.parent.mkdir(parents=True, exist_ok=True)
    o.output.write_text(page, encoding="utf-8", newline="\n")
    return {"status": "ok", "output": o.output.as_posix(), "bytes": o.output.stat().st_size}


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def verb(name: str, text: str, run: Any) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=text)
        sub.set_defaults(run=run)
        return sub

    def takes(sub: argparse.ArgumentParser, *names: str) -> None:
        known = {"map": dict(type=Path, required=True, help="the map file (see above)"),
                 "maps": dict(type=Path, required=True, action="append", dest="map", help="the map file; once more for every further map of the same game"),
                 "ground": dict(type=Path, required=True, help="the folder ground wrote"),
                 "grounds": dict(type=Path, required=True, action="append", dest="ground", help="the folder ground wrote; one for every --map, in the same order"),
                 "things": dict(type=Path, required=True, help="the folder things wrote"),
                 "output-dir": dict(type=Path, required=True, help="a new folder")}
        for name in names:
            sub.add_argument("--" + name.rstrip("s") if name in ("maps", "grounds") else "--" + name, **known[name])
    takes(verb("plan", "the plan of the land, and the words for all that can be painted now", lambda o: plan(o.map, o.output_dir)), "map", "output-dir")
    sub = verb("things", "painted sheets -> single things on true cells", lambda o: things(o.map, o.output_dir, only=o.sheet, workers=o.workers))
    takes(sub, "maps", "output-dir")
    sub.add_argument("--sheet", action="append", default=[], help="only this sheet (repeatable)")
    sub.add_argument("--workers", type=int, default=0, help="sheets at the same time (default 8)")
    takes(verb("ground", "the painted pieces of the land -> one ground", lambda o: ground(o.map, o.output_dir)), "map", "output-dir")
    takes(verb("pack", "the data of a page; says which places nobody can reach", lambda o: pack(o.map, o.ground, o.things, o.output_dir)), "maps", "grounds", "things", "output-dir")
    takes(verb("bundle", "the map as data for an engine (map_bundle.v2)", lambda o: bundle(o.map, o.ground, o.things, o.output_dir)), "map", "ground", "things", "output-dir")
    sub = verb("build", "one HTML file", cmd_build)
    sub.add_argument("--data", type=Path, action="append", required=True, help="the folder pack wrote; once more for hd2d_page.py sounds")
    sub.add_argument("--game", type=Path, default=PAGE / "example-walk.js", help="the game's own script (default: a walk through the maps)")
    sub.add_argument("--title", default="Map", help="the title of the browser's tab")
    sub.add_argument("--output", type=Path, required=True, help="the page, for example game.html")
    sub.add_argument("--overwrite", action="store_true", help="replace the page that is there")
    for name, text, run in (("play", "let the page walk by itself and check it", lambda o: play(o.page, o.output_dir, go=o.go, seconds=o.seconds, size=o.size, every=o.every, at=o.at,
                                                                                              whole=o.whole, browser=o.browser, timeout=o.timeout)),
                            ("film", "film the page", lambda o: film(o.page, o.output_dir, go=o.go, seconds=o.seconds, start=o.start, size=o.size, crf=o.crf,
                                                                     browsers=max(1, o.browsers), browser=o.browser, timeout=o.timeout))):
        sub = verb(name, text, run)
        sub.add_argument("--page", type=Path, required=True, help="the page build wrote")
        sub.add_argument("--output-dir", type=Path, required=True, help="a new folder")
        sub.add_argument("--go", help="JSON (a file or the text): where the hero goes, a list of place names, [x, y], [\"wait\", seconds] and [\"look\", \"back\"]; or {\"map\": NAME, "
                                      "\"at\": [x, y], \"go\": [...], \"keys\": [[step, key, 1 or 0], ...]}. Without it he goes to every place of every map")
        sub.add_argument("--seconds", type=float, default=None if name == "play" else 20, help="how long (default " + ("240, or until every place was reached" if name == "play" else "20") + ")")
        sub.add_argument("--size", type=hd2d_stage._size, default=(960, 540) if name == "play" else (1920, 1080), help=f"of the picture (default {'960x540' if name == 'play' else '1920x1080'})")
        sub.add_argument("--browser", type=Path, help="Chrome, Chromium or Edge (default: found by itself)")
        sub.add_argument("--timeout", type=float, default=600 if name == "play" else 1800, help="seconds")
        if name == "play":
            sub.add_argument("--every", type=float, default=2, help="a picture every so many seconds (default 2)")
            sub.add_argument("--at", type=side_view._numbers, default=(), help="only the pictures at these seconds, each as a file of its own")
            sub.add_argument("--whole", action="store_true", help="no walking: every map in one picture, lit, one pixel a cell")
        else:
            sub.add_argument("--start", type=float, default=0, help="seconds of the walk that are left out before the film begins")
            sub.add_argument("--crf", type=int, default=16, help="quality (default 16; higher is smaller: 21 gives about a third of the size, good for sending)")
            sub.add_argument("--browsers", type=int, default=3, help="side by side, a piece of the film each (default 3)")
    options = parser.parse_args(argv)
    if getattr(options, "page", None) and not options.page.is_file():
        raise ValueError(f"no page at {options.page}")
    for file in getattr(options, "map", None) if isinstance(getattr(options, "map", None), list) else [getattr(options, "map", None)]:
        if file is not None and not file.is_file():
            raise ValueError(f"no map file at {file}")
    try:
        result = options.run(options)
    except hd2d_page.NoBrowser as error:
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
