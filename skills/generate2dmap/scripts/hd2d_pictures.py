#!/usr/bin/env python3
"""Turn paintings and sprites into the pictures an HD-2D stage is built from (hd2d_stage.py uses the folder).

One plan file names every picture; one new --output-dir holds the result. Kinds of pictures:

  tiles     a painted, evenly lit texture -> true cells that repeat, few colours, with a height map (dark joints lie
            low) and a normal map: ground, walls, columns, wood. "size" is the painting's own size in cells; the tile
            may end up to 40 cells smaller, at the period where its ends meet best
  walls     a whole wall, house front or ruin as ONE painting, seen exactly from the front, its openings and the sky in flat
            magenta -> "wide" cells across, height and normal map, the open cells (NAME_o) and how far its parts stand out
            (NAME_d): the kit's painted_wall() gives them real depth, so columns and frames catch light and throw shadows.
            "depth": a depth map the same painter made of its painting (side_view.py ask writes the words), "light": its
            light map (NAME_e: panes and lamps that shine by themselves). Without a depth map "parts" lists what stands out,
            in px of the painting, each "out" px far; a box is [left, top, right, bottom], several boxes are a list:
              {"round": box, "flare": 16}        half a column or capital (flare: px wider on each side at its top)
              {"block": box}                     a ledge, a plinth
              {"frame": 60, "from": 24}          a band round every opening, from 24 to 60 px away from it; "above": row
                                                 ends it there, "in": box takes only openings with their middle in it
              {"colours": ["#a02838"], "in": box, "reach": 0.06}      what is painted in these colours: a banner
  sheets    many objects on flat magenta -> one standing picture each, with light maps: plants, relics, cloths
  figures   a finished sprite with alpha (one pixel = one cell, or "zoom": k) -> its light maps, cropped, with its
            ground row and foot column: heroes, monsters, effects
  sets      all drawings of a figure (poses.json of generate2dsprite's key_poses.py) -> NAME_POSE, one a drawing, each with
            light maps and all on one anchor, so that a pose can follow another without a jump. "only": [names] takes
            some of them ("rest" also takes rest_0, rest_1 ...), when a part of a set needs other glow colours
  effects   stages of one effect on flat magenta, in "rows" and "columns" -> NAME_0, NAME_1 ... on one canvas, so that
            they stay in place; they are light themselves and need no light maps: slashes, bursts, flames. "stands": true
            puts every stage on its own lowest row (dust, a jet out of the ground); "lit": true gives it light maps, so
            that the lamps shine on it (dust, smoke); "from": [[x, y], ...] names the cell every stage starts from (a
            burst out of one point), as counted in the finished pictures
  far       the painted distance -> true cells, no seams, no light maps

Walls, sheets and effects may stand on "key": "green" or "blue" instead of magenta: take a colour the painting itself does not need.

Light maps of a standing picture: NAME_n (normals: a cushion from its outline plus its own tones), NAME_r (rim cells by
the side they face: red left, green right, blue top) and, when "glow" names colours, NAME_e (cells that are light).

Plan, paths relative to the plan file:
  {"tiles":   {"slabs":  {"input": "gen/slabs.png", "size": [384, 256], "colors": 28}},
   "walls":   {"hall":   {"input": "gen/hall.png", "wide": 896, "colors": 44, "depth": "gen/hall_depth.png"},
               "gate":   {"input": "gen/gate.png", "wide": 640, "parts": [
                 {"round": [218, 486, 272, 724], "out": 27}, {"frame": 68, "out": 20, "above": 384}]}},
   "sheets":  {"props":  {"input": "gen/props.png", "cell": 8, "rows": 3, "colors": 48}},
   "figures": {"hero":   {"input": "hero.png", "round": 5, "glow": ["#ffb040"]}},
   "sets":    {"boss":   {"input": "boss/poses.json", "round": 14, "glow": ["#fabf14"], "reach": 0.04}},
   "effects": {"burst":  {"input": "gen/burst.png", "cell": 4, "rows": 2, "columns": 3, "colors": 10}},
   "far":     {"far":    {"input": "gen/far.png", "size": [384, 256], "colors": 40}}}

Success prints one ASCII JSON line; errors print "error: ..." and exit 1. pictures.json lists every picture with its
size, colours, ground row and foot column; overview.png shows them all to look at.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from PIL import Image, ImageDraw

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import forge_core  # noqa: E402  (this skill's vendored copies)
import forge_matte  # noqa: E402

SCHEMA = "generate2dmap.hd2d_pictures.v1"
TOOL = {"name": "hd2d_pictures", "version": forge_core.FORGE_PACKAGE_VERSION}
KINDS = ("tiles", "walls", "sheets", "figures", "sets", "effects", "far")
MOST_OVERLAP = 40       # cells a tile may lose on a side so that its ends meet where they look alike
SEAM_SHOWS = 0.6        # a joint this much rougher than the texture itself is worth a warning
SMALLEST_OPENING = 60   # cells; smaller magenta spots in a painted wall are closed
GLOW_REACH = 0.05       # how near (OKLab) a colour must be to a named one to count as light: wider, and skin or gold glows too
CLOTH_REACH = 0.06      # the same for a part of a wall that is named by its colours
NOT_PROVEN = [
    "That a painting is evenly lit: a painted shadow stays in the texture and fights the lamps (look at overview.png).",
    "That a repeat is not noticed: one striking stone in a tile shows up again every tile width.",
    "That the light maps suit a figure: look at it in the lit stage, from the front and with a light behind it.",
]


# ------------------------------------------------------------------ colour
_TO_LMS = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566],
                    [.0883024619, .2817188376, .6299787005]])
_TO_LAB = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099],
                    [.0259040371, .7827717662, -.8086757660]])


def linear(colour) -> np.ndarray:
    colour = np.asarray(colour)
    if colour.dtype == np.uint8:
        return _LIGHT[colour]
    c = colour.astype(float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


_LIGHT = linear(np.arange(256.))        # a picture has only 256 steps: looked up, not worked out for every pixel


def srgb(light) -> np.ndarray:
    c = np.clip(light, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255


def oklab(colour) -> np.ndarray:
    return np.cbrt(linear(colour) @ _TO_LMS.T) @ _TO_LAB.T


def from_oklab(value) -> np.ndarray:
    return srgb(((value @ np.linalg.inv(_TO_LAB).T) ** 3) @ np.linalg.inv(_TO_LMS).T)


def few_colours(pixels: np.ndarray, count: int, seed: int = 1, rounds: int = 14) -> np.ndarray:
    """The same pixels (n, 3) in `count` colours: k-means in OKLab, starting colours spread over the picture."""
    values = oklab(pixels)
    random = np.random.default_rng(seed)
    sample = values[random.choice(len(values), min(len(values), 14000), replace=False)]
    count = min(count, len(np.unique(pixels.round().astype(np.int64) @ (65536, 256, 1))))
    centres = [sample[sample[:, 0].argmin()]]
    distance = ((sample - centres[0]) ** 2).sum(1)
    for _ in range(count - 1):
        weight = distance ** .8
        centres.append(sample[random.choice(len(sample), p=weight / weight.sum())])
        distance = np.minimum(distance, ((sample - centres[-1]) ** 2).sum(1))
    centres = np.array(centres)

    def nearest(to: np.ndarray) -> np.ndarray:                               # the square of the distance without the part that is the same for all centres
        return (to @ centres.T * 2 - (centres ** 2).sum(1)).argmax(1)
    for _ in range(rounds):
        own = nearest(sample)
        for index in range(count):
            if (own == index).any():
                centres[index] = sample[own == index].mean(0)
    chosen = np.concatenate([nearest(values[i:i + 20000]) for i in range(0, len(values), 20000)])
    return np.round(from_oklab(centres)[chosen]).clip(0, 255).astype(np.uint8)


# ------------------------------------------------------------------ surfaces
def to_cells(image: Image.Image, width: int, height: int) -> np.ndarray:
    """A painting brought down to cells: the mean light of the cell, with its middle counted twice so forms stay crisp."""
    zoom = 6
    big = linear(np.array(image.convert("RGB").resize((width * zoom, height * zoom), Image.Resampling.LANCZOS)))
    blocks = big.reshape(height, zoom, width, zoom, 3)
    middle = slice(zoom // 2 - 1, zoom // 2 + 1)
    return srgb(blocks.mean((1, 3)) * .55 + blocks[:, middle][:, :, :, middle].mean((1, 3)) * .45)


def _cut(cells: np.ndarray, overlap: int) -> tuple[np.ndarray, float]:
    """The two ends of a texture laid over each other by `overlap` columns: the path where they look most alike (a
    column a row, one step at most from row to row) and how much they differ along it."""
    rows, columns = cells.shape[:2]
    cost = ((cells[:, :overlap] - cells[:, columns - overlap:]) ** 2).sum(-1) + 1e-6
    total = cost.copy()
    above = np.full(overlap + 2, 1e9)
    for row in range(1, rows):
        above[1:-1] = total[row - 1]
        total[row] += np.minimum(np.minimum(above[:-2], above[1:-1]), above[2:])
    path = np.zeros(rows, int)
    path[-1] = int(total[-1].argmin())
    for row in range(rows - 1, 0, -1):
        low = max(0, path[row] - 1)
        path[row - 1] = low + int(total[row - 1][low:min(overlap, path[row] + 2)].argmin())
    return path, float(total[-1].min() / rows)


def close_seam(cells: np.ndarray, axis: int) -> tuple[np.ndarray, float]:
    """Make a texture repeat along one axis; returns it and how much its joint shows (0 = not at all).

    A painter asked for a seamless texture often paints one, or one whose pattern repeats a little earlier. So every
    period from the full width down to MOST_OVERLAP cells less is tried and the best kept; the ends are joined along
    the path where they look most alike. The cells themselves never change."""
    if axis == 0:
        result, shows = close_seam(cells.transpose(1, 0, 2), 1)
        return result.transpose(1, 0, 2), shows
    rows, columns = cells.shape[:2]
    lab = oklab(cells)
    inside = float(((lab[:, 1:] - lab[:, :-1]) ** 2).sum(-1).mean())
    best = (max(0., float(((lab[:, 0] - lab[:, -1]) ** 2).sum(-1).mean()) - inside), 0, None)
    for overlap in range(2, min(MOST_OVERLAP, columns // 3) + 1):
        path, cost = _cut(lab, overlap)
        if cost < best[0]:
            best = (cost, overlap, path)
    shows, overlap, path = best
    if not overlap:
        return cells, shows / (inside + 1e-9)
    return _joined(cells, overlap, path), shows / (inside + 1e-9)


def _joined(cells: np.ndarray, overlap: int, path: np.ndarray) -> np.ndarray:
    keep = cells.shape[1] - overlap
    result = cells[:, :keep].copy()
    for row in range(len(cells)):
        result[row, :path[row]] = cells[row, keep:keep + path[row]]
    return result


def close_square(cells: np.ndarray) -> tuple[np.ndarray, float]:
    """A square of a texture that repeats along both axes, and how much its joints show. A painting that is not square is cut
    to one first, and both sides lose the same number of cells: a square cut out afterwards would open a joint again."""
    side = min(cells.shape[:2])
    cells = cells[:side, :side]

    def measured(square: np.ndarray) -> tuple[np.ndarray, float]:                  # its colours, and how much neighbours differ
        lab = oklab(square)
        return lab, float(((lab[:, 1:] - lab[:, :-1]) ** 2).sum(-1).mean()) + 1e-9

    def joint(lab: np.ndarray, inside: float, overlap: int) -> tuple[float, Any]:  # how much it shows, and the path
        if not overlap:
            return max(0., float(((lab[:, 0] - lab[:, -1]) ** 2).sum(-1).mean()) - inside) / inside, None
        path, cost = _cut(lab, overlap)
        return cost / inside, path
    across, down = measured(cells), measured(cells.transpose(1, 0, 2))
    overlap = min([0, *range(2, min(MOST_OVERLAP, side // 3) + 1)], key=lambda n: max(joint(*across, n)[0], joint(*down, n)[0]))
    shows = []
    for _ in range(2):                                                             # one axis, then the other
        much, path = joint(*measured(cells), overlap)
        shows.append(much)
        cells = (_joined(cells, overlap, path) if overlap else cells).transpose(1, 0, 2)
    return cells, max(shows)


def height_map(cells: np.ndarray) -> np.ndarray:
    """How far a cell stands out, 0..1, from its tone alone: dark joints lie low, light faces high."""
    from scipy import ndimage
    blur = lambda values, size: ndimage.gaussian_filter(values, size, mode="wrap")  # noqa: E731
    tone = oklab(cells)[..., 0]
    tone = tone - blur(tone, 26)
    parts = ((blur(tone, 2.2), .55), (blur(tone, .8), .30), (tone, .15))
    height = sum(part / (part.std() + 1e-6) * share for part, share in parts)
    low, high = np.percentile(height, [2, 98])
    return np.clip((height - low) / (high - low + 1e-9), 0, 1)


def normals_of_height(height: np.ndarray, strength: float = 5.0) -> np.ndarray:
    across = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * .5 * strength
    down = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * .5 * strength
    normal = np.stack([-across, down, np.ones_like(height)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return np.round((normal * .5 + .5) * 255).astype(np.uint8)


# ------------------------------------------------------------------ painted walls
KEYS = {"magenta": (255, 0, 255), "green": (0, 255, 0), "blue": (0, 0, 255)}     # the flat colour a painting may stand on


def key_of(entry: dict) -> str:
    key = entry.get("key", "magenta")
    if key not in KEYS:
        raise ValueError(f"key is one of {', '.join(KEYS)}, not {key!r}")
    return key


def _tinge(pixels: np.ndarray, key: str) -> np.ndarray:
    """How far a colour leans to the ground colour: the least of the channels it has minus the most of those it has not."""
    on = [k for k in range(3) if KEYS[key][k]]
    off = [k for k in range(3) if not KEYS[key][k]]
    return pixels[..., on].min(-1) - pixels[..., off].max(-1)


def is_ground(pixels: np.ndarray, key: str = "magenta", apart: int = 80) -> np.ndarray:
    """Where the flat colour behind a painting is seen."""
    values = pixels.astype(int)
    on = [k for k in range(3) if KEYS[key][k]]
    return (_tinge(values, key) > 90) & (np.ptp(values[..., on], axis=-1) < apart)


def openings_of(gone: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Boxes (left, top, right, bottom) of the doors, arches and windows; what touches the upper or a side edge is sky."""
    from scipy import ndimage
    label, _ = ndimage.label(gone)
    boxes = [(box[1].start, box[0].start, box[1].stop, box[0].stop) for box in ndimage.find_objects(label)]
    return sorted(box for box in boxes if box[1] > 0 and box[0] > 0 and box[2] < gone.shape[1])


def standing_out(parts: Sequence[dict], gone: np.ndarray, cells: np.ndarray, px: float) -> np.ndarray:
    """How far every cell of a painted wall stands out, in px of the painting; where parts overlap the farthest counts."""
    from scipy import ndimage
    rows, columns = gone.shape
    y, x = (np.mgrid[:rows, :columns] + .5) * px
    doors = openings_of(gone)

    def away_from_doors(boxes) -> np.ndarray:
        """px from every cell to the nearest opening (whose middle lies in one of the boxes)."""
        near = np.zeros_like(gone)
        for a, b, c, d in doors:
            if boxes is None or any(e[0] <= (a + c) / 2 * px <= e[2] and e[1] <= (b + d) / 2 * px <= e[3] for e in boxes):
                near[b:d, a:c] |= gone[b:d, a:c]
        return ndimage.distance_transform_edt(~near) * px if near.any() else np.full(gone.shape, np.inf)
    out = np.zeros(gone.shape)
    for number, part in enumerate(parts, 1):
        kinds = [kind for kind in ("round", "block", "frame", "colours") if kind in part]
        kind = kinds[0] if len(kinds) == 1 else ""
        boxes = part.get(kind if kind in ("round", "block") else "in")
        boxes = boxes if boxes and isinstance(boxes[0], list) else [boxes] if boxes or kind != "frame" else []
        if not kind or not isinstance(part.get("out"), (int, float)) or not all(
                isinstance(box, list) and len(box) == 4 and box[0] < box[2] and box[1] < box[3] for box in boxes):
            raise ValueError(f"part {number}: give one of round, block, frame or colours, \"out\" in px, and a box "
                             f"[left, top, right, bottom] (for colours in \"in\")")
        far = float(part["out"])
        if kind == "frame":
            away = away_from_doors(boxes or None)
            band = (away > float(part.get("from", 0))) & (away <= float(part["frame"])) & (y < float(part.get("above", np.inf)))
            out = np.maximum(out, far * band)
            continue
        for left, top, right, bottom in boxes:
            inside = (y >= top) & (y < bottom)
            if kind == "round":
                half = (right - left) / 2 + float(part.get("flare", 0)) * np.clip((bottom - y) / (bottom - top), 0, 1) ** 1.6
                shape = np.sqrt(np.clip(1 - ((x - (left + right) / 2) / half) ** 2, 0, None))
            else:
                shape = (x >= left) & (x < right)
            if kind == "colours":
                named = np.array([[int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for c in part["colours"]])
                near = np.sqrt(((oklab(cells)[..., None, :] - oklab(named)) ** 2).sum(-1)).min(-1) < float(part.get("reach", CLOTH_REACH))
                shape = ndimage.binary_opening(ndimage.binary_closing(near & inside & shape, iterations=2))
            out = np.maximum(out, far * inside * shape)
    return out * ~gone


# ------------------------------------------------------------------ depth and light painted by the painter of the wall
GREYS = (25, 60, 97, 136, 182, 225)      # the greys that side_view.py ask names, from the deepest to the nearest ...
CELLS_OUT = (0, 5, 9, 14, 23, 34)        # ... and how many cells each of them lies before the deepest
DARK, LIT = 70, 200                      # brightness in a light map: below the first nothing shines, from the second on all of it does


def same_size(map_: Image.Image, size: tuple[int, int], name: str) -> np.ndarray:
    """A map of a painting in the painting's own size; painters give it back a little larger or smaller."""
    if abs(map_.width / map_.height / (size[0] / size[1]) - 1) > .02:
        raise ValueError(f"{name}: the map is {map_.width}x{map_.height}, its painting {size[0]}x{size[1]}; the two must show the same")
    return np.asarray(map_.convert("RGB").resize(size, Image.Resampling.BILINEAR) if map_.size != size else map_.convert("RGB"))


def greys_used(grey: np.ndarray) -> np.ndarray:
    """The flat greys a depth map is made of: the painter never hits the asked ones exactly. Near an asked grey a thin rail is enough to
    count, elsewhere (often only the soft edge between two greys) it takes more."""
    count = np.bincount(np.clip(np.round(grey), 0, 255).astype(int).ravel(), minlength=256)
    soft = np.convolve(count, np.ones(5), "same")
    asked = np.abs(np.arange(256)[:, None] - np.array(GREYS)).min(1) <= 10
    least = np.where(asked, .003, .0125) * count.sum()
    groups: list[list[int]] = []
    for v in range(2, 254):
        if soft[v] == soft[max(0, v - 6):v + 7].max() and soft[v] > least[v]:
            if groups and v - groups[-1][-1] <= 6:
                groups[-1].append(v)
            else:
                groups.append([v])
    return np.array([round(float(np.average(group, weights=count[group] + 1e-6))) for group in groups] or [int(np.median(grey))])


def calm(levels: np.ndarray, rounds: int = 2) -> np.ndarray:
    """Single stray cells take the depth of their neighbours; a real line, two cells long or more, stays."""
    from scipy import ndimage
    for _ in range(rounds):
        kinds = np.unique(levels)
        votes = np.stack([ndimage.convolve((levels == kind).astype(float), np.ones((3, 3)), mode="nearest") for kind in kinds], -1)
        own = np.take_along_axis(votes, np.searchsorted(kinds, levels)[..., None], -1)[..., 0]
        levels = np.where(own <= 2, kinds[votes.argmax(-1)], levels)
    return levels


def painted_depth(pixels: np.ndarray, wide: int, high: int, key: str = "magenta") -> tuple[np.ndarray, list[int]]:
    """A depth map (px, the size of its painting) -> for every cell how many cells it lies before the deepest; the levels used.
    Every cell takes the grey that covers most of it, so that no step gets a soft slope."""
    from scipy import ndimage
    pink = is_ground(pixels, key)
    grey = pixels.mean(-1)
    if pink.all():
        raise ValueError(f"the depth map is all {key}")
    used = greys_used(grey[~pink])
    levels = np.round(np.interp(used, GREYS, CELLS_OUT)).astype(int)
    nearest = np.abs(grey[..., None] - used).argmin(-1)
    share = np.stack([np.asarray(Image.fromarray(np.uint8(((nearest == k) & ~pink) * 255)).resize((wide, high), Image.Resampling.BOX)) for k in range(len(used))], -1).astype(float)
    deep, empty = levels[share.argmax(-1)], share.max(-1) < 60
    if empty.any() and not empty.all():
        beside = ndimage.distance_transform_edt(empty, return_distances=False, return_indices=True)
        deep = deep[beside[0], beside[1]]
    return calm(deep), sorted({int(v) for v in levels})


def painted_light(pixels: np.ndarray, wide: int, high: int, key: str = "magenta") -> np.ndarray:
    """A light map (px, the size of its painting) -> 0..1 for every cell: how much of its light is its own."""
    bright = np.where(is_ground(pixels, key), 0, pixels.max(-1)).astype(np.uint8)
    cells = np.asarray(Image.fromarray(bright).resize((wide, high), Image.Resampling.BOX)).astype(float)
    return np.clip((cells - DARK) / (LIT - DARK), 0, 1)


def painted_wall(name: str, image: Image.Image, entry: dict, folder: Path) -> dict:
    """A wall painted as one front view -> its cells, relief, open cells, what stands out of it and what shines."""
    from scipy import ndimage
    wide = int(entry.get("wide", 768))
    high = round(wide * image.height / image.width)
    px = image.width / wide
    if px < 1.5:
        raise ValueError(f"{name}: {wide} cells across are {px:.1f} px of the painting each; use at most {int(image.width / 1.5)}")
    pixels, key = np.array(image.convert("RGB")), key_of(entry)
    pink = is_ground(pixels, key)
    near = ndimage.distance_transform_edt(ndimage.binary_dilation(pink, iterations=3), return_distances=False, return_indices=True)
    cells = to_cells(Image.fromarray(pixels[near[0], near[1]]), wide, high)           # an edge takes the stone beside it
    small = few_colours(cells.reshape(-1, 3), int(entry.get("colors", 44))).reshape(high, wide, 3)
    gone = np.array(Image.fromarray(np.uint8(pink * 255)).resize((wide, high), Image.Resampling.BOX)) > 127
    label, count = ndimage.label(gone)
    size = np.bincount(label.ravel(), minlength=count + 1)
    size[0] = 0
    gone = (size >= SMALLEST_OPENING)[label]
    relief = height_map(small) * ~gone
    if entry.get("depth") and entry.get("parts"):
        raise ValueError(f"{name}: give a depth map or parts, not both")
    try:
        if entry.get("depth"):
            with Image.open(entry["depth"]) as map_:
                out = painted_depth(same_size(map_, image.size, "depth"), wide, high, key)[0] * float(entry.get("deep", 1)) * ~gone
        else:
            out = standing_out(entry.get("parts", []), gone, small, px) / px
        if entry.get("light"):
            with Image.open(entry["light"]) as map_:
                shines = painted_light(same_size(map_, image.size, "light"), wide, high, key) * ~gone
            _save(np.round(shines * 255).astype(np.uint8), folder / f"{name}_e.png")
    except ValueError as error:
        raise ValueError(f"{name}: {error}") from None
    _save(small, folder / f"{name}.png")
    _save(np.round(relief * 255).astype(np.uint8), folder / f"{name}_h.png")
    _save(normals_of_height(relief, 4.0), folder / f"{name}_n.png")
    _save(np.uint8(gone * 255), folder / f"{name}_o.png")
    _save(np.round(np.clip(out * 4, 0, 255)).astype(np.uint8), folder / f"{name}_d.png")      # quarters of a cell
    return {"kind": "walls", "size": [wide, high], "colors": int(len(np.unique(small.reshape(-1, 3), axis=0))),
            "openings": [list(map(int, box)) for box in openings_of(gone)], "standsOut": round(float(out.max()), 1),
            "pxPerCell": round(px, 2), "whole": not gone.any()}


# ------------------------------------------------------------------ standing pictures
def light_normals(rgba: np.ndarray, roundness: float, tone: float = 1.2) -> np.ndarray:
    """Normals of a flat drawing: a cushion `roundness` cells wide from its outline, plus its own tones as relief."""
    from scipy import ndimage
    solid = rgba[..., 3] > 0
    depth = ndimage.distance_transform_edt(np.pad(solid, 1))[1:-1, 1:-1]
    height = np.sqrt(np.clip(1 - (1 - np.clip(depth / roundness, 0, 1)) ** 2, 0, 1)) * roundness * .8
    light = (rgba[..., :3].astype(float) @ [.2126, .7152, .0722]) / 255 * solid
    share = lambda size: ndimage.gaussian_filter(solid.astype(float), size) + 1e-6  # noqa: E731
    detail = ndimage.gaussian_filter(light, 1.) / share(1.) - ndimage.gaussian_filter(light, 5.) / share(5.)
    height = ndimage.gaussian_filter(height + tone * 3 * detail * solid, .7)
    down, across = np.gradient(height)
    normal = np.stack([-across, down, np.ones_like(across)], -1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    result = np.zeros((*solid.shape, 4), np.uint8)
    result[..., :3], result[..., 3] = np.round((normal * .5 + .5) * 255), 255
    result[~solid, :3] = (128, 128, 255)
    return result


def rim_cells(rgba: np.ndarray) -> np.ndarray:
    """Outline cells by the side they face: red = open to the left, green = to the right, blue = above; the next cell in
    counts 0.6."""
    pad = 3
    solid = rgba[..., 3] > 0
    wide = np.pad(solid, pad)
    rows, columns = solid.shape
    shifted = lambda dy, dx: wide[pad + dy:pad + dy + rows, pad + dx:pad + dx + columns]  # noqa: E731
    rim = np.zeros((rows, columns, 3))
    for channel, (dy, dx) in enumerate(((0, -1), (0, 1), (-1, 0))):
        rim[solid & ~shifted(dy, dx), channel] = 1.0
        rim[solid & shifted(dy, dx) & ~shifted(2 * dy, 2 * dx), channel] = .6
    return np.round(rim * 255).astype(np.uint8)


def glowing_cells(rgba: np.ndarray, colours: Sequence[str], reach: float = GLOW_REACH, smallest: int = 4) -> np.ndarray:
    """Cells near one of the named colours are light themselves; loose bits below `smallest` cells are not."""
    from scipy import ndimage
    solid = rgba[..., 3] > 0
    named = np.array([[int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] for c in colours])
    distance = np.sqrt(((oklab(rgba[..., :3])[..., None, :] - oklab(named)) ** 2).sum(-1)).min(-1)
    near = solid & (distance < reach)
    label, count = ndimage.label(near, structure=np.ones((3, 3)))
    size = np.bincount(label.ravel(), minlength=count + 1)
    keep = size >= smallest
    keep[0] = False
    light = rgba[..., :3].max(-1) / 255
    return np.round(np.where(keep[label], .35 + .65 * light ** 2, 0) * 255).astype(np.uint8)


def without_spill(pixels: np.ndarray, pink: np.ndarray, key: str = "magenta") -> tuple[np.ndarray, np.ndarray]:
    """Painted edges are soft: some of the ground colour behind them is mixed in, most of all between blades, twigs and ropes. Works out
    how much (from the clean paint beside it) and takes it away; what is mostly ground becomes ground. Broad paint of a like colour stays."""
    from scipy import ndimage
    values = pixels.astype(float)
    tinge = _tinge(values, key)
    tinged = ~pink & (tinge > 14)
    tinged &= ~ndimage.binary_opening(tinged, np.ones((9, 9))) & ndimage.binary_dilation(pink, iterations=10)
    edge = ~pink & ndimage.binary_dilation(pink, iterations=3)
    clean = ~(pink | edge | tinged)
    if not pink.any() or not clean.any():
        return pixels, pink
    ground, at = np.median(values[pink], 0), np.nonzero(tinged | edge)
    near = ndimage.distance_transform_edt(~clean, return_distances=False, return_indices=True)
    paint, seen, thin = values[near[0][at], near[1][at]] + 4, values[at], tinged[at]
    a, b, d = (paint ** 2).sum(-1), paint @ ground, ground @ ground                 # seen = strength * paint + share * ground: least squares
    x, y = (seen * paint).sum(-1), seen @ ground
    under = np.maximum(a * d - b * b, 1e-6)
    strength, share = (x * d - b * y) / under, (a * y - b * x) / under
    miss = np.abs(strength[:, None] * paint + share[:, None] * ground - seen).max(-1)
    mixed = (miss < np.where(thin, 26, 12)) & (share > .02) & (strength > 0)
    part = np.clip(share, 0, .9)[:, None]
    grey = seen - np.maximum(tinge[at] - 10, 0)[:, None] * (np.array(KEYS[key]) > 0)                # another paint than the one beside it: only without the tinge
    new = np.where(mixed[:, None], (seen - part * ground) / (1 - part), np.where(thin[:, None], grey, seen))
    out, gone = pixels.copy(), pink.copy()
    out[at] = np.clip(new, 0, 255).round().astype(np.uint8)
    gone[at] |= mixed & (share > .5)
    return out, gone


def off_ground(image: Image.Image, cell: int, colours: int, key: str = "magenta") -> np.ndarray:
    """A sheet on one flat ground colour as cells with a hard alpha; every cell takes the painted part of its block."""
    columns, rows = image.width // cell, image.height // cell
    if image.size != (columns * cell, rows * cell):
        image = image.resize((columns * cell, rows * cell), Image.Resampling.LANCZOS)
    pixels = np.array(image.convert("RGB"))
    if key == "magenta":                                                            # painted in a duller pink: it gets its pure key back first
        pixels = forge_matte.restore_key_ground(pixels)[0][..., :3]
    pixels, empty = without_spill(pixels, is_ground(pixels, key, 70), key)
    solid = empty.reshape(rows, cell, columns, cell).mean((1, 3)) < .5
    blocks = pixels.reshape(rows, cell, columns, cell, 3).transpose(0, 2, 1, 3, 4).reshape(rows, columns, -1, 3)
    gaps = empty.reshape(rows, cell, columns, cell).transpose(0, 2, 1, 3).reshape(rows, columns, -1)
    y, x = np.mgrid[:cell, :cell] - (cell - 1) / 2
    weight = np.exp(-((y ** 2 + x ** 2) / (2 * (cell * .3) ** 2))).ravel()[None, None] * ~gaps
    mean = srgb((linear(blocks) * weight[..., None]).sum(2) / (weight.sum(2)[..., None] + 1e-6))
    spill = solid & (_tinge(mean, key) > 65) & (np.ptp(mean[..., [k for k in range(3) if KEYS[key][k]]], axis=-1) < 60)
    mean[spill] = mean[spill].min(-1, keepdims=True)
    result = np.zeros((rows, columns, 4), np.uint8)
    result[solid, :3], result[solid, 3] = few_colours(mean[solid], colours), 255
    return result


def reading_order(feet: Sequence[float], lefts: Sequence[float], rows: int) -> list[int]:
    """Row by row from the left: a row is what stands on one line, and the widest gaps between the feet part the rows. (A low thing beside tall ones
    has its middle where the next row begins, but its foot where theirs are.)"""
    order = sorted(range(len(feet)), key=lambda i: feet[i])
    gaps = sorted(range(1, len(order)), key=lambda k: feet[order[k - 1]] - feet[order[k]])[:max(0, rows - 1)]
    row = {i: sum(k >= gap for gap in gaps) for k, i in enumerate(order)}
    return sorted(range(len(feet)), key=lambda i: (row[i], lefts[i]))


def single_objects(sheet: np.ndarray, rows: int, smallest: int = 40) -> list[np.ndarray]:
    """The objects of a sheet in reading order; parts up to two cells apart belong together."""
    from scipy import ndimage
    solid = sheet[..., 3] > 0
    label, _ = ndimage.label(ndimage.binary_dilation(solid, iterations=2))
    label[~solid] = 0
    found = []
    for index, box in enumerate(ndimage.find_objects(label), 1):
        if box is None or (label[box] == index).sum() < smallest:
            continue
        piece = sheet[box].copy()
        piece[label[box] != index] = 0
        found.append((box[0].stop, box[1].start, np.pad(piece, ((1, 1), (1, 1), (0, 0)))))
    return [found[i][2] for i in reading_order([item[0] for item in found], [item[1] for item in found], rows)]


def on_its_foot(stage: np.ndarray) -> np.ndarray:
    """An effect moved so that its lowest cells stand in the middle, two rows above the lower edge."""
    solid = stage[..., 3] > 0
    if not solid.any():
        return stage
    ground, foot = foot_of(stage)
    rows, columns = np.nonzero(solid)
    out = np.zeros_like(stage)
    high, wide = solid.shape
    y, x = rows + high - 2 - ground, columns + round(wide / 2 - foot)
    inside = (y >= 0) & (x >= 0) & (x < wide)
    out[y[inside], x[inside]] = stage[rows[inside], columns[inside]]
    return out


def foot_of(rgba: np.ndarray) -> tuple[int, float]:
    """Ground row (below the lowest cell) and the middle column of what touches it."""
    solid = rgba[..., 3] > 0
    ground = int(np.nonzero(solid.any(1))[0].max()) + 1
    columns = np.nonzero(solid[max(0, ground - 3):ground].any(0))[0]
    return ground, float((columns.min() + columns.max() + 1) / 2)


# ------------------------------------------------------------------ the plan
def _save(array: np.ndarray, path: Path) -> None:
    Image.fromarray(array).save(path)


def _standing(name: str, rgba: np.ndarray, entry: dict, folder: Path, roundness: float) -> dict:
    ground, foot = foot_of(rgba)
    _save(rgba, folder / f"{name}.png")
    _save(light_normals(rgba, float(entry.get("round", roundness))), folder / f"{name}_n.png")
    _save(rim_cells(rgba), folder / f"{name}_r.png")
    record = {"size": [rgba.shape[1], rgba.shape[0]], "ground": ground, "foot": foot,
              "colors": int(len(np.unique(rgba[rgba[..., 3] > 0][:, :3], axis=0)))}
    if entry.get("glow"):
        glow = glowing_cells(rgba, entry["glow"], float(entry.get("reach", GLOW_REACH)))
        _save(glow, folder / f"{name}_e.png")
        record["glowCells"] = int((glow > 0).sum())
    return record


def make(job: tuple[str, str, dict, str, str]) -> dict[str, dict]:
    """One entry of the plan -> its picture files; returns their records."""
    kind, name, entry, source, target = job
    folder = Path(target)
    with Image.open(source) as opened:
        opened.load()
        image = opened.copy()
    if kind == "walls":
        return {name: painted_wall(name, image, entry, folder)}
    if kind in ("tiles", "far"):
        width, height = entry.get("size", [384, 256])
        cells, seams = to_cells(image, width, height), []
        for axis in ((1, 0) if kind == "tiles" else ()):
            cells, shows = close_seam(cells, axis)
            seams.append(round(shows, 2))
        height, width = cells.shape[:2]
        colours = int(entry.get("colors", 26 if kind == "tiles" else 40))
        small = few_colours(cells.reshape(-1, 3), colours).reshape(height, width, 3)
        _save(small, folder / f"{name}.png")
        record = {"kind": kind, "size": [width, height], "colors": int(len(np.unique(small.reshape(-1, 3), axis=0)))}
        if kind == "tiles":
            relief = height_map(small)
            _save(np.round(relief * 255).astype(np.uint8), folder / f"{name}_h.png")
            _save(normals_of_height(relief), folder / f"{name}_n.png")
            record["seam"] = {"across": seams[0], "up": seams[1]}      # 0 = cannot be seen
        return {name: record}
    if kind == "sheets":
        sheet = off_ground(image, int(entry.get("cell", 8)), int(entry.get("colors", 48)), key_of(entry))
        pieces = single_objects(sheet, int(entry.get("rows", 1)))
        return {f"{name}_{i}": {"kind": kind, "set": name, **_standing(f"{name}_{i}", piece, entry, folder, 5.0)}
                for i, piece in enumerate(pieces)}
    if kind == "effects":
        sheet = off_ground(image, int(entry.get("cell", 4)), int(entry.get("colors", 10)), key_of(entry))
        rows, columns = int(entry.get("rows", 1)), int(entry.get("columns", 1))
        high, wide = sheet.shape[0] // rows, sheet.shape[1] // columns
        stages = [sheet[r * high:(r + 1) * high, c * wide:(c + 1) * wide] for r in range(rows) for c in range(columns)]
        cut = [bool(np.concatenate([stage[0], stage[-1], stage[:, 0], stage[:, -1]])[:, 3].any()) for stage in stages]
        if entry.get("stands"):
            stages = [on_its_foot(stage) for stage in stages]
        used = np.any([stage[..., 3] > 0 for stage in stages], 0)
        if not used.any():
            raise ValueError(f"{name}: the sheet is empty")
        points = entry.get("from")
        rows_used, columns_used = np.nonzero(used.any(1))[0], np.nonzero(used.any(0))[0]
        top, bottom = max(0, rows_used[0] - 1), min(high, rows_used[-1] + 2)       # one window for all stages
        left, right = max(0, columns_used[0] - 1), min(wide, columns_used[-1] + 2)
        records = {}
        for index, stage in enumerate(stages):
            stage = stage[top:bottom, left:right]
            _save(stage, folder / f"{name}_{index}.png")
            if entry.get("lit"):
                _save(light_normals(stage, float(entry.get("round", 6))), folder / f"{name}_{index}_n.png")
                _save(rim_cells(stage), folder / f"{name}_{index}_r.png")
            records[f"{name}_{index}"] = {"kind": kind, "set": name, "size": [int(right - left), int(bottom - top)],
                                          "middle": [int(v) for v in points[min(index, len(points) - 1)]] if points else
                                          [int(wide // 2 - left), int((high - 2 if entry.get("stands") else high // 2) - top)],
                                          "cells": int((stage[..., 3] > 0).sum()), "cut": cut[index]}
        return records
    zoom = int(entry.get("zoom", 1))
    rgba = np.array(image.convert("RGBA"))[zoom // 2::zoom, zoom // 2::zoom]
    rgba[rgba[..., 3] < 128] = 0
    rgba[rgba[..., 3] > 0, 3] = 255
    solid = rgba[..., 3] > 0
    if not solid.any():
        raise ValueError(f"{name}: the picture has no solid pixels (a figure needs a clear background)")
    rows, columns = np.nonzero(solid.any(1))[0], np.nonzero(solid.any(0))[0]
    top, left, high = int(rows[0]), int(columns[0]), len(rgba)
    rgba = np.pad(rgba[top:rows[-1] + 1, left:columns[-1] + 1], ((1, 1), (1, 1), (0, 0)))
    record = {"kind": kind, **_standing(name, rgba, entry, folder, 12.0 if len(rgba) > 120 else 5.0)}
    if kind == "sets":                                          # the anchor of the whole set, not this drawing's own feet
        record.update(set=entry["set"], foot=round(1 - left - entry["x"], 2), ground=round(1 - top + high + entry["y"], 2))
    return {name: record}


def overview(folder: Path, records: dict[str, dict]) -> None:
    """Every picture at one scale (2 px a cell), largest first, on a plain dark ground."""
    order = sorted(records, key=lambda name: (KINDS.index(records[name]["kind"]), -records[name]["size"][1], name))
    width, x, y, line, places = 960, 6, 6, 0, []
    for name in order:
        w, h = records[name]["size"]
        width = max(width, w + 12)
        if x + w + 6 > width and x > 6:
            x, y, line = 6, y + line + 18, 0
        places.append((name, x, y))
        x, line = x + w + 10, max(line, h)
    sheet = Image.new("RGB", (width, y + line + 18), (46, 54, 62))
    draw = ImageDraw.Draw(sheet)
    for name, x, y in places:
        with Image.open(folder / f"{name}.png") as picture:
            mask = picture if picture.mode == "RGBA" else None
            if records[name]["kind"] == "walls":
                with Image.open(folder / f"{name}_o.png") as gone:
                    mask = gone.point(lambda value: 255 - value)
            sheet.paste(picture.convert("RGB"), (x, y + 11), mask)
        draw.text((x, y), name, fill=(235, 220, 120))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.Resampling.NEAREST).save(folder / "overview.png")


def read_plan(path: Path) -> list[tuple[str, str, dict, str]]:
    plan = forge_core.read_json(path, strict=True)
    if not isinstance(plan, dict) or not plan or set(plan) - set(KINDS):
        raise ValueError(f"{path.name}: use an object with any of {', '.join(KINDS)}")
    jobs, seen = [], set()
    for kind in KINDS:
        for name, entry in (plan.get(kind) or {}).items():
            if not name.replace("_", "").replace("-", "").isalnum() or not name.isascii():
                raise ValueError(f"{name!r}: use letters, digits, - and _ in picture names")
            if name in seen:
                raise ValueError(f"{name}: two pictures have this name")
            if not isinstance(entry, dict) or not isinstance(entry.get("input"), str):
                raise ValueError(f"{name}: needs an \"input\" file")
            source = path.parent / entry["input"]
            if not source.is_file():
                raise ValueError(f"{name}: no file {entry['input']}")
            if kind == "walls":
                entry = dict(entry)
                for map_ in ("depth", "light"):
                    if entry.get(map_):
                        if not (path.parent / entry[map_]).is_file():
                            raise ValueError(f"{name}: no file {entry[map_]}")
                        entry[map_] = str(path.parent / entry[map_])
            seen.add(name)
            if kind == "sets":
                drawings = forge_core.read_json(source, strict=True).get("poses")
                if not isinstance(drawings, dict) or not drawings:
                    raise ValueError(f"{name}: {entry['input']} lists no poses (use poses.json of key_poses.py)")
                only = entry.get("only")
                chosen = [pose for pose in drawings if not only or pose in only or pose.rsplit("_", 1)[0] in only]
                if not chosen:
                    raise ValueError(f"{name}: \"only\" names no pose of {entry['input']}")
                jobs += [(kind, f"{name}_{pose}", {**entry, "set": name, "x": drawings[pose]["x"], "y": drawings[pose]["y"]},
                          str(source.parent / drawings[pose]["file"])) for pose in chosen]
            else:
                jobs.append((kind, name, entry, str(source)))
    return jobs


def build(plan: Path, output_dir: Path, workers: int = 0) -> dict[str, Any]:
    forge_core.require_modules(["scipy"])
    jobs = read_plan(plan)
    with forge_core.staged_output(output_dir, prefix=".hd2d-pictures-") as stage:
        work = [(*job, str(stage)) for job in jobs]
        records: dict[str, dict] = {}
        count = workers or min(8, len(work))
        if count > 1 and len(work) > 1:
            with forge_core.worker_pool(count) as pool:
                results = list(pool.map(make, work))
        else:
            results = [make(job) for job in work]
        for part in results:
            records.update(part)
        overview(stage, records)
        warnings = [f"{name}: the joint {way} shows ({shows}); ask for the painting again or turn it out of sight"
                    for name, record in records.items() for way, shows in record.get("seam", {}).items()
                    if shows > SEAM_SHOWS]
        warnings += [f"{name}: no opening and no sky was found; are they the pure ground colour (magenta, or what \"key\" says)?" for name, record in
                     records.items() if record.pop("whole", False)]
        warnings += [f"{name}: the drawing reaches the edge of its place and may be cut" for name, record in records.items()
                     if record.get("cut")]
        forge_core.write_json(stage / "pictures.json", {
            "schema": SCHEMA, "tool": TOOL, "pictures": records,
            "sources": {name: forge_core.file_ref(source, output_dir.parent) for _, name, _, source in jobs},
            "qa": {"status": "warn" if warnings else "pass", "warnings": warnings, "notProven": NOT_PROVEN}})
    return {"status": "warn" if warnings else "ok", "outputDir": output_dir.as_posix(), "pictures": len(records),
            "warnings": warnings}


def _cli(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", type=Path, required=True, help="JSON file that names every picture")
    parser.add_argument("--output-dir", type=Path, required=True, help="a new folder for the pictures")
    parser.add_argument("--workers", type=int, default=0, help="processes to use (default: up to 8)")
    args = parser.parse_args(argv)
    result = build(args.plan, args.output_dir, args.workers)
    for warning in result["warnings"]:
        print("warning: " + forge_core.ascii_text(warning), file=sys.stderr)
    print(json.dumps(result, ensure_ascii=True))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    return forge_core.run_cli(_cli, argv)


if __name__ == "__main__":
    raise SystemExit(main())
